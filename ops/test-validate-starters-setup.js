"use strict";

/**
 * ops/validate-starters.sh is the required test phase's only run, and that
 * phase runs no setup step: `make setup` (Repo.mk repo-setup) fetches the
 * pinned PR-body composer and provides PyYAML and jsonschema. Without them
 * the script names each missing piece, tells the developer to run
 * `make setup`, and fails closed before any suite runs. Its preflight never
 * fetches the composer, downloads or installs.
 *
 * Each case runs the real script in a scratch tree that holds only what it
 * reads before the suites, with git, curl, wget, pip and python3 stubbed as shell
 * functions (BASH_ENV) that record any call.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-validate-starters-setup.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "..");
const copied = [
	"ops/validate-starters.sh",
	"ops/composer-pin.sh",
	"ops/fetch-composer.sh",
	".github/workflows/governance-pr.yml",
];
const pin = /^ *COMPOSER: Quantum-L9\/Cursor-Governance@([0-9a-f]{40}) *$/m.exec(
	fs.readFileSync(path.join(root, ".github/workflows/governance-pr.yml"), "utf8"),
)[1];

// PATH is fixed system directories only; the stubs are shell functions loaded
// through BASH_ENV, so no writable directory is ever on PATH. The preflight needs no node;
// the "ready" case asserts only that no setup message is printed and nothing
// is fetched, whatever the suites after it find.
const SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin";

/**
 * Run validate-starters.sh in a scratch tree.
 * composer: "none" | "fresh" | "stale"; python: "ok" | "no-modules".
 */
function run({ composer, python }) {
	const dir = fs.mkdtempSync(path.join(os.tmpdir(), "validate-starters-setup-"));
	const tree = path.join(dir, "tree");
	const stubs = path.join(dir, "stubs.sh");
	const log = path.join(dir, "calls.log");
	for (const rel of copied) {
		fs.mkdirSync(path.dirname(path.join(tree, rel)), { recursive: true });
		fs.copyFileSync(path.join(root, rel), path.join(tree, rel));
	}
	// Shell functions every non-interactive bash loads through BASH_ENV: the
	// network and install tools record any call and fail; python3 answers only
	// the import probes and records anything else.
	const recorders = ["git", "curl", "wget", "pip", "pip3"].map(
		(tool) =>
			String.raw`${tool}() { printf '${tool} %s\n' "$*" >> "$CALL_LOG"; return 1; }`,
	);
	const imports = python === "ok" ? "return 0" : "return 1";
	const python3 = String.raw`python3() {
  case "$*" in
    "-c import yaml"|"-c import jsonschema") ${imports} ;;
  esac
  printf 'python3 %s\n' "$*" >> "$CALL_LOG"
  return 1
}`;
	fs.writeFileSync(stubs, `${[...recorders, python3].join("\n")}\n`, { mode: 0o600 });
	if (composer !== "none") {
		const dest = path.join(tree, ".cache/composer");
		for (const file of ["ops/scripts/compose_pr_body.py", "ops/scripts/org_dotgithub.py"]) {
			fs.mkdirSync(path.dirname(path.join(dest, file)), { recursive: true });
			fs.writeFileSync(path.join(dest, file), "composer\n");
		}
		fs.writeFileSync(
			path.join(dest, ".pin"),
			`${composer === "fresh" ? pin : "f".repeat(40)}\n`,
		);
	}
	const env = {
		PATH: SYSTEM_PATH,
		BASH_ENV: stubs,
		HOME: process.env.HOME,
		CALL_LOG: log,
	};
	const result = spawnSync("/bin/bash", ["ops/validate-starters.sh"], {
		cwd: tree,
		env,
		encoding: "utf8",
	});
	const calls = fs.existsSync(log) ? fs.readFileSync(log, "utf8") : "";
	const composerEntries = fs.existsSync(path.join(tree, ".cache"))
		? fs.readdirSync(path.join(tree, ".cache/composer")).sort()
		: [];
	fs.rmSync(dir, { recursive: true, force: true });
	return { result, out: result.stdout + result.stderr, calls, composerEntries };
}

const composerMessage =
	"❌ pinned PR-body composer missing or stale in .cache/composer — run `make setup`";
const setupFailed = "run `make setup` before `make test`";

// No composer: one named failure, no fetch, no suite.
const none = run({ composer: "none", python: "ok" });
assert.strictEqual(none.result.status, 1, none.out);
assert.ok(none.out.includes(composerMessage), none.out);
assert.ok(none.out.includes(setupFailed), none.out);
assert.ok(!none.out.includes("✅"), "no suite runs without setup");
assert.strictEqual(none.calls, "", `the test phase fetched or installed: ${none.calls}`);
assert.deepStrictEqual(none.composerEntries, [], "nothing was written to .cache/composer");

// A stale composer fails the same way and is not refreshed.
const stale = run({ composer: "stale", python: "ok" });
assert.strictEqual(stale.result.status, 1, stale.out);
assert.ok(stale.out.includes(composerMessage), stale.out);
assert.match(stale.out, /composer stale/);
assert.strictEqual(stale.calls, "", `the test phase refreshed the composer: ${stale.calls}`);

// PyYAML and jsonschema missing: each named, no pip, no suite.
const modules = run({ composer: "fresh", python: "no-modules" });
assert.strictEqual(modules.result.status, 1, modules.out);
assert.ok(
	modules.out.includes("❌ PyYAML is not importable by python3 — run `make setup`"),
	modules.out,
);
assert.ok(
	modules.out.includes("❌ jsonschema is not importable by python3 — run `make setup`"),
	modules.out,
);
assert.ok(!modules.out.includes(composerMessage), "a fresh composer is not reported");
assert.ok(!modules.out.includes("✅"), "no suite runs without setup");
assert.strictEqual(modules.calls, "", `the test phase installed: ${modules.calls}`);

// Everything missing: both kinds are named in one run.
const both = run({ composer: "none", python: "no-modules" });
assert.strictEqual(both.result.status, 1, both.out);
assert.ok(both.out.includes(composerMessage), both.out);
assert.match(both.out, /PyYAML is not importable/);
assert.strictEqual(both.calls, "");

// Setup done: the preflight passes and the script goes on to the suites
// (which this scratch tree does not hold, so the run itself fails later; the
// point is that no setup message is printed and nothing is fetched).
const ready = run({ composer: "fresh", python: "ok" });
assert.ok(!ready.out.includes(composerMessage), ready.out);
assert.ok(!ready.out.includes(setupFailed), ready.out);
assert.ok(!ready.calls.includes("git "), `the test phase ran git: ${ready.calls}`);
assert.ok(!/^(curl|wget|pip)/m.test(ready.calls), `the test phase downloaded: ${ready.calls}`);

console.log(
	"ok: validate-starters.sh fails closed without `make setup` (composer, PyYAML, jsonschema) and its preflight never fetches the composer or installs",
);
