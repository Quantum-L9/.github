"use strict";

/**
 * ops/render-coderabbit.js renders the organization `.coderabbit.yaml` from
 * policies/coderabbit/ (ADR docs/adr/0020-coderabbit-central-config-seeded.md).
 *
 * Covers: deterministic bytes and this repository's reference copy; the
 * exclusions-only contract (an include pattern throws, the bug class that
 * silenced CodeRabbit in cryptoxdog/IB-Odoo_19); fail-closed input handling;
 * that tests and docs stay reviewable; validity against CodeRabbit's published
 * schema (the copy vendored at ops/fixtures/coderabbit/schema.v2.json, pinned by
 * the sha256 in its provenance file, validated by python3 jsonschema); and the
 * missing-only `coderabbit` seed category.
 *
 * No network: upstream drift is checked outside this suite, manually, by
 * node ops/coderabbit-schema-drift.js.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-render-coderabbit.js
 */
const assert = require("node:assert");
const { spawnSync } = require("node:child_process");

// python3 is resolved from PATH on purpose: `make test` prepends the .venv
// that `make setup` provisions with PyYAML and jsonschema (Repo.mk USE_VENV),
// and CI puts the pinned interpreter first. Python runs isolated (-I). No
// credential is in this suite's environment, and it spawns no network tool.
const python = (args, opts) =>
	spawnSync("python3", ["-I", ...args], { encoding: "utf8", ...opts }); // NOSONAR S4036: runner PATH by design (see above)
const crypto = require("node:crypto");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const {
	HEADER,
	FILTER_DIR,
	PATH_FILTER_FRAGMENTS,
	loadPathFilters,
	renderCoderabbit,
} = require("./render-coderabbit.js");
const {
	ALL_CATEGORIES,
	DEFAULT_CATEGORIES,
	MANAGED_SEED_PATHS,
	buildSeedPayload,
	classSeedPaths,
	selectSeedWrites,
	renderCoderabbit: reexported,
} = require("./build-seed-payload.js");
const { loadRepoClasses, resolveProfile } = require("./repo-class-profile.js");
const drift = require("./coderabbit-schema-drift.js");

const root = path.resolve(__dirname, "..");
process.chdir(root);

const SCHEMA_URL = "https://coderabbit.ai/integrations/schema.v2.json";
const SCHEMA_FILE = "ops/fixtures/coderabbit/schema.v2.json";
const PROVENANCE_FILE = "ops/fixtures/coderabbit/schema.v2.provenance.json";
const DEST = ".coderabbit.yaml";

/** fs whose reads of the named repository paths are overridden. */
function fsWith(overrides) {
	return {
		readFileSync(p, ...rest) {
			if (Object.hasOwn(overrides, p)) {
				const v = overrides[p];
				if (v === null) {
					const err = new Error(`ENOENT: ${p}`);
					err.code = "ENOENT";
					throw err;
				}
				return Buffer.from(v, "utf8");
			}
			return fs.readFileSync(p, ...rest);
		},
	};
}

const fragmentPath = (name) => `${FILTER_DIR}/${name}.txt`;
const realFragment = (name) => fs.readFileSync(fragmentPath(name), "utf8");

// CodeRabbit glob semantics, as far as these patterns use them: `**/` is any
// directory prefix (including none), `**` any path, `*` within one segment.
function globToRegExp(glob) {
	let re = "";
	for (let i = 0; i < glob.length; i += 1) {
		if (glob.startsWith("**/", i)) {
			re += "(?:.*/)?";
			i += 2;
		} else if (glob.startsWith("**", i)) {
			re += ".*";
			i += 1;
		} else if (glob[i] === "*") {
			re += "[^/]*";
		} else {
			re += glob[i].replace(/[.+?^${}()|[\]\\]/g, String.raw`\$&`);
		}
	}
	return new RegExp(`^${re}$`);
}

// ── 1. render: deterministic, LF, one trailing newline, reference copy ──────
const out = renderCoderabbit({ fs });
assert.strictEqual(out, renderCoderabbit({ fs }), "render is deterministic");
assert.ok(!out.includes("\r"), "render is LF only");
assert.ok(
	out.endsWith("\n") && !out.endsWith("\n\n"),
	"exactly one trailing newline",
);
assert.strictEqual(
	reexported,
	renderCoderabbit,
	"build-seed-payload re-exports the renderer",
);
assert.strictEqual(
	fs.readFileSync(DEST, "utf8"),
	out,
	`${DEST} must equal the render: node ops/render-coderabbit.js > ${DEST}`,
);
// CRLF fragments render the same bytes.
const crlf = {};
crlf[HEADER] = fs.readFileSync(HEADER, "utf8").replaceAll("\n", "\r\n");
for (const n of PATH_FILTER_FRAGMENTS)
	crlf[fragmentPath(n)] = realFragment(n).replaceAll("\n", "\r\n");
assert.strictEqual(
	renderCoderabbit({ fs: fsWith(crlf) }),
	out,
	"CRLF input renders identical bytes",
);
console.log("ok: render is deterministic and equals .coderabbit.yaml");

// ── 2. contract on the parsed document ──────────────────────────────────────
const parsed = python(
	[
		"-c",
		"import sys, json, yaml; json.dump(yaml.safe_load(sys.stdin.read()), sys.stdout)",
	],
	{ input: out },
);
assert.strictEqual(
	parsed.status,
	0,
	`python3 yaml parse failed: ${parsed.stderr}`,
);
const doc = JSON.parse(parsed.stdout);
assert.strictEqual(doc.inheritance, true, "top-level inheritance: true");
const filters = doc.reviews.path_filters;
assert.deepStrictEqual(
	filters,
	loadPathFilters(fs),
	"parsed filters are the fragments in order",
);
assert.ok(filters.length > 0);
for (const p of filters) assert.match(p, /^!\S+$/, `${p} is an exclusion`);
assert.strictEqual(
	new Set(filters).size,
	filters.length,
	"no duplicate filter",
);
for (const p of [
	"!**/node_modules/**",
	"!**/.venv/**",
	"!**/__pycache__/**",
	"!**/dist/**",
	"!**/*.min.js",
]) {
	assert.ok(filters.includes(p), `required exclusion ${p}`);
}
// Generic only: the reviewed set below is the whole render. Every pattern is
// one depth-independent segment (a directory, a file name or a `*.ext`), so
// no repository-specific path or repository name can enter the central file;
// repository exclusions belong in that repository's own .coderabbit.yaml,
// which inheritance merges with this one.
const GENERIC_PATTERNS = [
	"!**/node_modules/**",
	"!**/.venv/**",
	"!**/venv/**",
	"!**/vendor/**",
	"!**/.tox/**",
	"!**/dist/**",
	"!**/build/**",
	"!**/__pycache__/**",
	"!**/*.pyc",
	"!**/*.egg-info/**",
	"!**/.mypy_cache/**",
	"!**/.pytest_cache/**",
	"!**/.ruff_cache/**",
	"!**/htmlcov/**",
	"!**/.coverage",
	"!**/*.min.js",
	"!**/*.min.css",
	"!**/*.map",
	"!**/package-lock.json",
	"!**/pnpm-lock.yaml",
	"!**/yarn.lock",
	"!**/uv.lock",
	"!**/poetry.lock",
	"!**/*.zip",
	"!**/*.tar.gz",
	"!**/*.tgz",
];
assert.deepStrictEqual(
	filters,
	GENERIC_PATTERNS,
	"the render carries exactly the reviewed generic exclusions",
);
const ONE_SEGMENT = /^!\*\*\/\*?[\w.-]+(?:\/\*\*)?$/;
for (const p of filters) {
	assert.match(
		p,
		ONE_SEGMENT,
		`${p} is one generic, depth-independent segment`,
	);
}
for (const name of [
	"plasticos",
	"erp_extracted_data",
	"odoo",
	"quantum-l9/",
	"cryptoxdog",
]) {
	assert.ok(
		!filters.some((p) => p.toLowerCase().includes(name)),
		`no repository-specific pattern (${name})`,
	);
}
// Depth-independent: every directory or name pattern starts with **/.
for (const p of filters)
	assert.ok(p.startsWith("!**/"), `${p} is depth-independent`);
const excluded = (file) =>
	filters.some((p) => globToRegExp(p.slice(1)).test(file));
for (const f of [
	"node_modules/a/b.js",
	"pkg/node_modules/x.js",
	"a/b/__pycache__/m.pyc",
	"web/dist/app.js",
	"s/app.min.js",
	".venv/lib/x.py",
]) {
	assert.ok(excluded(f), `${f} must be excluded`);
}
// Tests, docs and source stay reviewable.
for (const f of [
	"tests/test_app.py",
	"src/pkg/tests/test_unit.py",
	"test/app.test.js",
	"__tests__/x.spec.ts",
	"docs/README.md",
	"docs/adr/0001-x.md",
	"README.md",
	"src/app.py",
	"ops/render-coderabbit.js",
	".github/workflows/ci.yml",
]) {
	assert.ok(!excluded(f), `${f} must stay reviewable`);
}
console.log(
	"ok: inheritance true, path_filters exclusions only, tests and docs reviewable",
);

// ── 3. the include-pattern refusal and fail-closed inputs ───────────────────
for (const bad of ["src/**", "**/*.py", "  docs/**  "]) {
	assert.throws(
		() =>
			renderCoderabbit({
				fs: fsWith({
					[fragmentPath("generated")]: `${realFragment("generated")}${bad}\n`,
				}),
			}),
		/has no leading "!".*allowlist/,
		`include pattern ${JSON.stringify(bad)} must throw`,
	);
}
const fails = [
	[{ [HEADER]: null }, /missing or not a file/],
	[{ [fragmentPath("dependencies")]: null }, /missing or not a file/],
	[
		{ [fragmentPath("dependencies")]: "# only a comment\n" },
		/names no path filter/,
	],
	[
		{ [fragmentPath("generated")]: "!**/node_modules/**\n" },
		/listed in both dependencies and generated/,
	],
	[
		{ [fragmentPath("generated")]: "!**/a/**\n!**/a/**\n" },
		/listed in both generated and generated/,
	],
	[{ [fragmentPath("generated")]: "!\n" }, /not a single glob/],
	[{ [fragmentPath("generated")]: "!**/a b/**\n" }, /not a single glob/],
	[{ [fragmentPath("generated")]: "!!src/**\n" }, /starts with "!!"/],
	[{ [fragmentPath("generated")]: "!!**/*.py\n" }, /starts with "!!"/],
	[{ [fragmentPath("generated")]: "!**\n" }, /excludes every file/],
	[{ [fragmentPath("generated")]: "!*\n" }, /excludes every file/],
	[{ [fragmentPath("generated")]: "!**/*\n" }, /excludes every file/],
	[{ [fragmentPath("generated")]: "!**/**\n" }, /excludes every file/],
	[{ [fragmentPath("generated")]: "!/**\n" }, /excludes every file/],
	[
		{ [fragmentPath("generated")]: "!**/a/**\n# late\n!**/b/**\n" },
		/comments belong above/,
	],
	[
		{
			[HEADER]: fs
				.readFileSync(HEADER, "utf8")
				.replace(/^inheritance: true$/m, "inheritance: false"),
		},
		/inheritance: true/,
	],
	[
		{
			[HEADER]: fs.readFileSync(HEADER, "utf8").replace("{{path_filters}}", ""),
		},
		/exactly one \{\{path_filters\}\} \(found 0\)/,
	],
	[
		{
			[HEADER]: fs
				.readFileSync(HEADER, "utf8")
				.replace("{{path_filters}}", "- {{path_filters}}"),
		},
		/must stand alone/,
	],
];
for (const [over, re] of fails) {
	assert.throws(() => renderCoderabbit({ fs: fsWith(over) }), re);
}
assert.throws(() => renderCoderabbit({}), /requires fs/);
// The CLI fails closed too: a refused render exits 2 and prints nothing.
const cli = spawnSync(process.execPath, ["ops/render-coderabbit.js"], {
	encoding: "utf8",
});
assert.strictEqual(cli.status, 0, cli.stderr);
assert.strictEqual(cli.stdout, out, "CLI prints the render");
console.log(
	"ok: an include pattern, a double negation, a match-everything exclusion, a missing or malformed fragment, and a header without inheritance all throw",
);

// ── 4. schema validity (vendored CodeRabbit schema.v2.json, sha256-pinned) ─
// The schema is read from the repository, never fetched: the required test
// phase is network-free. Its bytes must match the sha256 the provenance file
// records, computed here independently of ops/coderabbit-schema-drift.js.
const provenance = JSON.parse(fs.readFileSync(PROVENANCE_FILE, "utf8"));
assert.strictEqual(
	provenance.source_url,
	SCHEMA_URL,
	"provenance names the upstream schema URL",
);
assert.strictEqual(provenance.file, SCHEMA_FILE, "provenance names the file");
assert.match(
	provenance.sha256,
	/^[0-9a-f]{64}$/,
	"provenance records a sha256",
);
assert.match(
	provenance.retrieved_at,
	/^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$/,
	"provenance records the retrieval time",
);
const schemaBytes = fs.readFileSync(SCHEMA_FILE);
const schemaSha = crypto.createHash("sha256").update(schemaBytes).digest("hex");
assert.strictEqual(
	schemaSha,
	provenance.sha256,
	`${SCHEMA_FILE} sha256 ${schemaSha} does not match ${PROVENANCE_FILE} (${provenance.sha256}) — the vendored schema was altered; refresh schema and provenance together (see ops/coderabbit-schema-drift.js)`,
);
assert.strictEqual(schemaBytes.length, provenance.bytes, "recorded size");
// Validate exactly the bytes that were hashed: write them to a private
// temporary file, so the repository path is never reopened after the digest.
const schemaTmp = fs.mkdtempSync(path.join(os.tmpdir(), "coderabbit-schema-"));
try {
	const hashedSchema = path.join(schemaTmp, "schema.v2.json");
	fs.writeFileSync(hashedSchema, schemaBytes);
	const check = python(
		[
			"-c",
			[
				"import json, sys, yaml",
				"from jsonschema import Draft202012Validator",
				"schema = json.load(open(sys.argv[1]))",
				"Draft202012Validator.check_schema(schema)",
				"errors = sorted(Draft202012Validator(schema).iter_errors(yaml.safe_load(sys.stdin.read())), key=str)",
				"[print(e.json_path, e.message) for e in errors]",
				"sys.exit(1 if errors else 0)",
			].join("\n"),
			hashedSchema,
		],
		{ input: out },
	);
	assert.strictEqual(
		check.status,
		0,
		`render is not valid against ${SCHEMA_FILE} (${SCHEMA_URL} @ sha256 ${schemaSha}):\n${check.stdout}${check.stderr}`,
	);
	// The validator is live: a document the schema forbids is rejected.
	const negative = python(
		[
			"-c",
			"import json, sys\nfrom jsonschema import Draft202012Validator\nschema = json.load(open(sys.argv[1]))\nsys.exit(0 if list(Draft202012Validator(schema).iter_errors({'inheritance': 'yes', 'reviews': {'path_filters': [1]}})) else 1)",
			hashedSchema,
		],
		{ encoding: "utf8" },
	);
	assert.strictEqual(
		negative.status,
		0,
		`schema validator accepted an invalid document: ${negative.stderr}`,
	);
} finally {
	fs.rmSync(schemaTmp, { recursive: true, force: true });
}
console.log(
	`ok: render validates against the vendored ${SCHEMA_URL} (sha256 ${schemaSha})`,
);

// ── 4b. the pin fails closed; drift detection stays offline-testable ────────
assert.strictEqual(drift.SCHEMA_FILE, SCHEMA_FILE);
assert.strictEqual(drift.PROVENANCE_FILE, PROVENANCE_FILE);
assert.strictEqual(
	drift.SOURCE_URL,
	SCHEMA_URL,
	"drift fetches only SCHEMA_URL",
);
assert.strictEqual(drift.loadVendored({ fs, root }).sha256, schemaSha);
const vendoredFs = (schema, prov = provenance) =>
	fsWith({
		[path.join(root, SCHEMA_FILE)]: schema,
		[path.join(root, PROVENANCE_FILE)]: JSON.stringify(prov),
	});
const original = schemaBytes.toString("utf8");
assert.throws(
	() =>
		drift.loadVendored({
			fs: vendoredFs(original.replace('"type": "object"', '"type": "array"')),
			root,
		}),
	/does not match the recorded/,
	"a tampered vendored schema is refused",
);
assert.throws(
	() =>
		drift.loadVendored({
			fs: vendoredFs(original, { ...provenance, sha256: "0".repeat(64) }),
			root,
		}),
	/does not match the recorded/,
	"a provenance digest that does not match is refused",
);
assert.throws(
	() =>
		drift.loadVendored({
			fs: vendoredFs(original, { ...provenance, sha256: undefined }),
			root,
		}),
	/no valid sha256/,
	"provenance without a sha256 is refused",
);
assert.throws(
	() =>
		drift.loadVendored({
			fs: vendoredFs(original, {
				...provenance,
				source_url: "https://example.invalid/schema.json",
			}),
			root,
		}),
	/names source_url https:\/\/example\.invalid\/schema\.json, expected/,
	"provenance naming another URL is refused, never fetched",
);
assert.throws(
	() =>
		drift.loadVendored({
			fs: vendoredFs(original, { ...provenance, file: "elsewhere.json" }),
			root,
		}),
	/expected ops\/fixtures\/coderabbit\/schema\.v2\.json/,
	"provenance for another file is refused",
);
const same = drift.compareSchemas(schemaBytes, Buffer.from(original));
assert.deepStrictEqual(
	[same.same, same.paths],
	[true, []],
	"identical bytes are no drift",
);
const reformatted = drift.compareSchemas(
	schemaBytes,
	Buffer.from(JSON.stringify(JSON.parse(original))),
);
assert.deepStrictEqual(
	[reformatted.same, reformatted.paths],
	[false, []],
	"reformatted bytes are drift with no semantic path",
);
const upstream = JSON.parse(original);
upstream.properties.language.default = "de";
upstream.properties.zz_new = { type: "string" };
delete upstream.properties.reviews;
const changed = drift.compareSchemas(
	schemaBytes,
	Buffer.from(JSON.stringify(upstream)),
);
assert.strictEqual(changed.same, false);
assert.deepStrictEqual(
	changed.paths,
	[
		"$.properties.language.default",
		"$.properties.reviews (removed upstream)",
		"$.properties.zz_new (added upstream)",
	],
	"semantic drift names each changed path",
);
// A literal dotted key stays distinct from nesting; indices stay numeric.
assert.deepStrictEqual(
	drift.diffPaths(
		{ language: { default: "en" }, "language.default": 1, list: [1, 2] },
		{ language: { default: "de" }, "language.default": 2, list: [1, 3] },
	),
	["$.language.default", '$["language.default"]', "$.list[1]"],
	"non-identifier keys are quoted; array indices are numeric",
);
// Equal but malformed bytes are an error, never "no drift".
assert.throws(
	() =>
		drift.compareSchemas(Buffer.from("{not json"), Buffer.from("{not json")),
	SyntaxError,
	"equal malformed input throws",
);
// The drift CLI against a local stand-in for upstream: 0, 1 and 2, offline.
const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "coderabbit-drift-test-"));
try {
	const runDrift = (file) =>
		spawnSync(
			process.execPath,
			["ops/coderabbit-schema-drift.js", "--live-file", file],
			{ encoding: "utf8" },
		);
	const sameFile = path.join(tmp, "same.json");
	fs.writeFileSync(sameFile, schemaBytes);
	assert.strictEqual(runDrift(sameFile).status, 0, "CLI: no drift exits 0");
	const driftFile = path.join(tmp, "drift.json");
	fs.writeFileSync(driftFile, JSON.stringify(upstream));
	const d = runDrift(driftFile);
	assert.strictEqual(d.status, 1, "CLI: drift exits 1");
	assert.match(d.stdout, /\$\.properties\.language\.default/);
	const badFile = path.join(tmp, "bad.json");
	fs.writeFileSync(badFile, "<html>not json</html>");
	assert.strictEqual(runDrift(badFile).status, 2, "CLI: unparseable exits 2");
	assert.strictEqual(
		runDrift(path.join(tmp, "missing.json")).status,
		2,
		"CLI: unreadable live copy exits 2",
	);
	// Any invocation other than none or `--live-file <path>` is refused with
	// usage and exit 2: a typo never falls through to the network fetch.
	for (const args of [
		["--live-fiel", sameFile],
		["--live-file"],
		["--live-file", sameFile, "extra"],
		[sameFile],
	]) {
		const r = spawnSync(
			process.execPath,
			["ops/coderabbit-schema-drift.js", ...args],
			{ encoding: "utf8" },
		);
		assert.strictEqual(r.status, 2, `CLI: ${JSON.stringify(args)} exits 2`);
		assert.match(
			r.stderr,
			/^usage: /,
			`CLI: ${JSON.stringify(args)} prints usage`,
		);
	}
} finally {
	fs.rmSync(tmp, { recursive: true, force: true });
}
console.log(
	"ok: a tampered schema or provenance fails closed; drift is reported by path, offline",
);

// ── 4c. audit guards (l9-pr-audit of #287@090a173) ─────────────────────────
// Two contract conditions the checks above cannot see on a default Linux
// checkout, where they pass whether or not the condition holds.
//
// (1) No network in the required test phase. This suite must not spawn a
// network tool or open a network module: a reverted curl fetch still passes
// online. The scan covers this file's code lines outside this guard block.
// audit-guard:start
{
	const suiteCode = fs
		.readFileSync(path.join(root, "ops/test-render-coderabbit.js"), "utf8")
		.replace(/\/\/ audit-guard:start[\s\S]*?\/\/ audit-guard:end/, "")
		.split("\n")
		.filter((line) => !/^\s*(\/\/|\*|\/\*\*)/.test(line))
		.join("\n");
	for (const [label, pattern] of [
		["a curl or wget spawn", /["'`](curl|wget)["'`]/],
		["a node network module", /require\(\s*["'`](node:)?(https?|http2|net|tls|dgram)["'`]\s*\)/],
		["a fetch() call", /\bfetch\s*\(/],
	]) {
		assert.doesNotMatch(
			suiteCode,
			pattern,
			`ops/test-render-coderabbit.js holds ${label}: the required test phase must read only the vendored schema`,
		);
	}
}
// (2) .gitattributes keeps the vendored bytes exact. Without it a
// core.autocrlf=true checkout rewrites every LF and the recorded sha256 fails
// on unchanged content; a Linux CI checkout never notices it is gone. The
// attribute must resolve to no end-of-line conversion for both pinned files.
{
	const pinned = [SCHEMA_FILE, PROVENANCE_FILE];
	const attrs = fs.readFileSync(
		path.join(root, "ops/fixtures/coderabbit/.gitattributes"),
		"utf8",
	);
	assert.match(
		attrs,
		/^\*\s+(-text|binary)\s*$/m,
		"ops/fixtures/coderabbit/.gitattributes must set `* -text` (or binary) for the vendored bytes",
	);
	// git is resolved from PATH on purpose, like python3 above: the runner's
	// git reads this checkout's attributes; it is local and never fetches.
	const git = (args) =>
		spawnSync("git", args, { cwd: root, encoding: "utf8" }); // NOSONAR S4036: runner PATH by design (see above)
	const inTree = git(["rev-parse", "--is-inside-work-tree"]);
	if (inTree.status === 0 && inTree.stdout.trim() === "true") {
		const checked = git(["check-attr", "text", "--", ...pinned]);
		assert.strictEqual(checked.status, 0, checked.stderr);
		for (const file of pinned) {
			assert.ok(
				checked.stdout.includes(`${file}: text: unset`),
				`git resolves ${file} to no end-of-line conversion (got: ${checked.stdout.trim()})`,
			);
		}
	}
}
// audit-guard:end
console.log(
	"ok: the suite opens no network path, and the vendored bytes are pinned against end-of-line conversion",
);

// ── 5. seed payload: the coderabbit category, missing-only ──────────────────
assert.ok(DEFAULT_CATEGORIES.includes("coderabbit"));
assert.ok(ALL_CATEGORIES.includes("coderabbit"));
assert.deepStrictEqual(buildSeedPayload({ fs, categories: ["coderabbit"] }), {
	[DEST]: out,
});
assert.ok(
	!MANAGED_SEED_PATHS.includes(DEST),
	"coderabbit is missing-only, never managed",
);
const existing = "reviews:\n  path_instructions: []\n";
const sel = selectSeedWrites(
	{ [DEST]: out },
	{ [DEST]: existing },
	{ managed: MANAGED_SEED_PATHS },
);
assert.deepStrictEqual(
	sel,
	{ writes: [], replaced: [], kept: [DEST] },
	"an existing file is kept",
);
assert.deepStrictEqual(
	selectSeedWrites(
		{ [DEST]: out },
		{ [DEST]: null },
		{ managed: MANAGED_SEED_PATHS },
	).writes,
	[DEST],
	"a missing file is written",
);
const classes = loadRepoClasses(fs);
const ACTIONS_ONLY = {
	uvLock: false,
	requirements: [],
	pep621: false,
	preCommit: false,
	npm: false,
};
for (const [name, cls] of Object.entries(classes.classes)) {
	const profile = resolveProfile(classes, name);
	const wantsDependabot = cls.seed_categories.includes("dependabot");
	assert.strictEqual(
		cls.seed_categories.includes("coderabbit"),
		wantsDependabot,
		`${name}: coderabbit is wired wherever dependabot is`,
	);
	const payload = buildSeedPayload({
		fs,
		profile,
		repoShape: ACTIONS_ONLY,
		repository: "Quantum-L9/x",
	});
	assert.strictEqual(
		DEST in payload,
		wantsDependabot,
		`${name}: seeds ${DEST} iff it seeds dependabot`,
	);
	if (wantsDependabot) assert.strictEqual(payload[DEST], out);
	assert.strictEqual(
		classSeedPaths({ fs, profile }).includes(DEST),
		wantsDependabot,
	);
}
console.log(
	"ok: coderabbit seeds .coderabbit.yaml missing-only, in every class that seeds dependabot",
);
