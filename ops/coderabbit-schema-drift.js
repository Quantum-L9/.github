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

/**
 * One path step: `.key` for identifier keys, `["key"]` (JSON-quoted) for any
 * other key so a literal key such as `language.default` stays distinct from
 * nesting, and `[n]` for an array index.
 */
const step = (k, inArray) => {
	if (inArray) return `[${k}]`;
	return /^[A-Za-z_$][\w$]*$/.test(k) ? `.${k}` : `[${JSON.stringify(k)}]`;
};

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
		const sub = at + step(k, Array.isArray(a));
		if (!Object.hasOwn(a, k)) out.push(`${sub} (added upstream)`);
		else if (!Object.hasOwn(b, k)) out.push(`${sub} (removed upstream)`);
		else diffPaths(a[k], b[k], sub, out);
	}
	return out;
}

/**
 * Compare vendored and live bytes. Both are parsed first, so malformed input
 * throws even when the bytes are equal. `same` is byte equality; `paths`
 * lists the semantic differences (empty when only formatting changed).
 */
function compareSchemas(vendoredBytes, liveBytes) {
	const live = JSON.parse(liveBytes.toString("utf8"));
	const vendored = JSON.parse(vendoredBytes.toString("utf8"));
	const vendoredSha = sha256(vendoredBytes);
	const liveSha = sha256(liveBytes);
	if (vendoredSha === liveSha)
		return { same: true, vendoredSha, liveSha, paths: [] };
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
		"curl", // NOSONAR S4036: operator PATH by design (see above)
		["-sSL", "--fail", "--retry", "3", "--max-time", "60", "-o", dest, url],
		{ encoding: "utf8" },
	);
	if (r.status !== 0)
		throw new Error(
			`could not fetch ${url} (${r.error?.message || r.stderr.trim()})`,
		);
	return fs.readFileSync(dest);
}

const USAGE = "usage: node ops/coderabbit-schema-drift.js [--live-file <path>]";

/**
 * Fetch into a temporary directory and return the bytes in memory. A cleanup
 * failure is reported on stderr and never replaces the fetch outcome.
 */
function fetchToMemory(url) {
	const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "coderabbit-drift-"));
	try {
		return fetchLive(url, path.join(tmp, "schema.v2.json"));
	} finally {
		try {
			fs.rmSync(tmp, { recursive: true, force: true });
		} catch (e) {
			console.error(`warning: could not remove ${tmp} (${e.message})`);
		}
	}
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
	// Exactly two invocations: no arguments (fetch) or `--live-file <path>`.
	// Anything else is refused, so a typo never falls through to the network.
	const local = argv.length === 2 && argv[0] === "--live-file";
	if (argv.length !== 0 && !local) {
		console.error(USAGE);
		return 2;
	}
	let live;
	try {
		live = local ? fs.readFileSync(argv[1]) : fetchToMemory(SOURCE_URL);
	} catch (e) {
		console.error(`error: ${e.message} — drift is unknown`);
		return 2;
	}
	let result;
	try {
		result = compareSchemas(vendored.bytes, live);
	} catch (e) {
		console.error(`error: a schema is not JSON (${e.message})`);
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
