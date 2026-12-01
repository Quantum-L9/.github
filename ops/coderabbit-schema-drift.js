"use strict";

/**
 * Upstream drift check for the vendored CodeRabbit schema.
 *
 * ops/test-render-coderabbit.js validates the rendered .coderabbit.yaml
 * against ops/fixtures/coderabbit/schema.v2.json, pinned by the sha256 in
 * schema.v2.provenance.json, and makes no network call. This script is the
 * only place that fetches the live schema. It is manual and non-required: no
 * make phase and no required workflow runs it.
 *
 *   node ops/coderabbit-schema-drift.js                  # fetch with curl -L
 *   node ops/coderabbit-schema-drift.js --live-file F    # compare a local copy
 *
 * Exit 0: upstream bytes equal the vendored copy. Exit 1: drift (the changed
 * JSON paths are printed). Exit 2: the vendored copy fails its own digest, or
 * the live schema cannot be fetched or parsed — drift is then unknown, never
 * reported as "no drift".
 *
 * To refresh after reviewing a drift: replace schema.v2.json with the live
 * bytes, update bytes/sha256/retrieval fields in the provenance file, and run
 * node ops/test-render-coderabbit.js.
 */
const crypto = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const SCHEMA_FILE = "ops/fixtures/coderabbit/schema.v2.json";
const PROVENANCE_FILE = "ops/fixtures/coderabbit/schema.v2.provenance.json";
// The only URL this script fetches. It is a constant, never read from a file:
// the provenance record must name it, and a record naming another URL is
// refused rather than followed.
const SOURCE_URL = "https://coderabbit.ai/integrations/schema.v2.json";

const sha256 = (buf) => crypto.createHash("sha256").update(buf).digest("hex");

/**
 * Read the vendored schema and its provenance under `root`, and verify the
 * bytes against the recorded sha256 and size. Throws on any mismatch.
 */
function loadVendored({ fs: fsImpl = fs, root }) {
	const provenance = JSON.parse(
		fsImpl.readFileSync(path.join(root, PROVENANCE_FILE), "utf8"),
	);
	if (provenance.file !== SCHEMA_FILE)
		throw new Error(
			`${PROVENANCE_FILE} names ${provenance.file}, expected ${SCHEMA_FILE}`,
		);
	if (provenance.source_url !== SOURCE_URL)
		throw new Error(
			`${PROVENANCE_FILE} names source_url ${provenance.source_url}, expected ${SOURCE_URL}`,
		);
	if (!/^[0-9a-f]{64}$/.test(provenance.sha256 ?? ""))
		throw new Error(`${PROVENANCE_FILE} has no valid sha256`);
	const bytes = fsImpl.readFileSync(path.join(root, SCHEMA_FILE));
	const actual = sha256(bytes);
	if (actual !== provenance.sha256)
		throw new Error(
			`${SCHEMA_FILE} sha256 ${actual} does not match the recorded ${provenance.sha256} in ${PROVENANCE_FILE}`,
		);
	if (bytes.length !== provenance.bytes)
		throw new Error(
			`${SCHEMA_FILE} is ${bytes.length} bytes, ${PROVENANCE_FILE} records ${provenance.bytes}`,
		);
	return { bytes, provenance, sha256: actual };
}

/** JSON paths whose values differ between two parsed documents. */
function diffPaths(a, b, at = "$", out = []) {
	const isObj = (v) => v !== null && typeof v === "object";
	if (!isObj(a) || !isObj(b) || Array.isArray(a) !== Array.isArray(b)) {
		if (JSON.stringify(a) !== JSON.stringify(b)) out.push(at);
		return out;
	}
	const keys = new Set([...Object.keys(a), ...Object.keys(b)]);
	// Code-point order (keys are unique): deterministic, locale-independent.
	for (const k of [...keys].sort((x, y) => (x < y ? -1 : 1))) {
		const sub = Array.isArray(a) ? `${at}[${k}]` : `${at}.${k}`;
		if (!Object.hasOwn(a, k)) out.push(`${sub} (added upstream)`);
		else if (!Object.hasOwn(b, k)) out.push(`${sub} (removed upstream)`);
		else diffPaths(a[k], b[k], sub, out);
	}
	return out;
}

/**
 * Compare vendored and live bytes. `same` is byte equality; `paths` lists the
 * semantic differences (empty when only formatting changed).
 */
function compareSchemas(vendoredBytes, liveBytes) {
	const vendoredSha = sha256(vendoredBytes);
	const liveSha = sha256(liveBytes);
	if (vendoredSha === liveSha)
		return { same: true, vendoredSha, liveSha, paths: [] };
	const live = JSON.parse(liveBytes.toString("utf8"));
	const vendored = JSON.parse(vendoredBytes.toString("utf8"));
	return {
		same: false,
		vendoredSha,
		liveSha,
		paths: diffPaths(vendored, live),
	};
}

function fetchLive(url, dest) {
	// curl is resolved from PATH on purpose, as in the ops/test-*.js suites:
	// this is a manual operator script run on the operator's own toolchain,
	// never in a required phase, and it fetches only the constant SOURCE_URL.
	const r = spawnSync(
		"curl",
		["-sSL", "--fail", "--retry", "3", "--max-time", "60", "-o", dest, url],
		{ encoding: "utf8" },
	); // NOSONAR S4036: operator PATH by design (see above)
	if (r.status !== 0)
		throw new Error(
			`could not fetch ${url} (${r.error?.message || r.stderr.trim()})`,
		);
	return fs.readFileSync(dest);
}

function main(argv) {
	const root = path.resolve(__dirname, "..");
	let vendored;
	try {
		vendored = loadVendored({ root });
	} catch (e) {
		console.error(`error: ${e.message}`);
		return 2;
	}
	const i = argv.indexOf("--live-file");
	let live;
	const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "coderabbit-drift-"));
	try {
		live =
			i >= 0
				? fs.readFileSync(argv[i + 1])
				: fetchLive(SOURCE_URL, path.join(tmp, "schema.v2.json"));
	} catch (e) {
		console.error(`error: ${e.message} — drift is unknown`);
		return 2;
	} finally {
		fs.rmSync(tmp, { recursive: true, force: true });
	}
	let result;
	try {
		result = compareSchemas(vendored.bytes, live);
	} catch (e) {
		console.error(`error: live schema is not JSON (${e.message})`);
		return 2;
	}
	if (result.same) {
		console.log(`ok: no drift (sha256 ${result.vendoredSha})`);
		return 0;
	}
	console.log(
		`drift: vendored sha256 ${result.vendoredSha}, live sha256 ${result.liveSha}`,
	);
	if (result.paths.length === 0)
		console.log("  bytes differ; parsed JSON is identical (formatting only)");
	for (const p of result.paths) console.log(`  ${p}`);
	return 1;
}

module.exports = {
	SCHEMA_FILE,
	PROVENANCE_FILE,
	SOURCE_URL,
	compareSchemas,
	diffPaths,
	loadVendored,
	sha256,
};

if (require.main === module) process.exitCode = main(process.argv.slice(2));
