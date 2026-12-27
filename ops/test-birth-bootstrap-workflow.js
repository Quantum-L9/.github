"use strict";

/**
 * Runs the REAL `bootstrap` script from repo-birth-bootstrap.yml against a
 * stubbed GitHub API and proves which token does what:
 *   - labels, reads and the attestation run on the job's own App token;
 *   - the repository settings PATCH, and nothing else, runs on the settings
 *     token (App permission "Administration: Read and write");
 *   - without a settings token the settings are reported NOT applied with the
 *     permission named, everything else still runs, and the birth fails;
 *   - a dry run needs no settings token and writes nothing.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-birth-bootstrap-workflow.js
 */
const assert = require("node:assert");
const path = require("node:path");
const {
	loadScriptModule,
	makeCore,
	makeScopedRequire,
	notFound,
	scriptIndexAfter,
} = require("./workflow-script-harness.js");

const root = path.resolve(__dirname, "..");
const WORKFLOW = path.join(root, ".github/workflows/repo-birth-bootstrap.yml");
const script = loadScriptModule(
	WORKFLOW,
	"birth-bootstrap-",
	scriptIndexAfter(WORKFLOW, "Mint the settings token"),
);
const TARGET = "new-repo";
const FILES = { "README.md": "# new\n", LICENSE: "MIT\n" };

async function run({
	settingsToken = "",
	dry = false,
	updateError = null,
} = {}) {
	const calls = [];
	const client = (who) => {
		const rec = (name, fn) => async (args) => {
			calls.push({ who, name, args });
			return fn(args);
		};
		return {
			rest: {
				repos: {
					get: rec("repos.get", () => ({
						data: { name: TARGET, has_wiki: true, allow_merge_commit: true },
					})),
					getContent: rec("repos.getContent", ({ path: p }) => {
						if (!(p in FILES)) throw notFound("Not Found");
						return {
							data: { content: Buffer.from(FILES[p]).toString("base64") },
						};
					}),
					update: rec("repos.update", () => {
						if (updateError) throw new Error(updateError);
						return {};
					}),
				},
				issues: {
					createLabel: rec("issues.createLabel", () => ({})),
					updateLabel: rec("issues.updateLabel", () => ({})),
				},
			},
		};
	};
	const env = {
		DRY_RUN: String(dry),
		TARGET_REPO: TARGET,
		REPO_CLASS: "",
		SETTINGS_TOKEN: settingsToken,
	};
	const prevEnv = Object.fromEntries(
		Object.keys(env).map((k) => [k, process.env[k]]),
	);
	const prevCwd = process.cwd();
	for (const [k, v] of Object.entries(env)) process.env[k] = v;
	process.chdir(root);
	const core = makeCore();
	const tokens = [];
	try {
		await script(client("job"), core, {}, makeScopedRequire(root), (token) => {
			tokens.push(token);
			return client("settings");
		});
	} finally {
		process.chdir(prevCwd);
		for (const [k, v] of Object.entries(prevEnv)) {
			if (v === undefined) delete process.env[k];
			else process.env[k] = v;
		}
	}
	const row = (name) => core.tables.at(-1).find((r) => r[0] === name);
	const by = (who) => [
		...new Set(calls.filter((c) => c.who === who).map((c) => c.name)),
	];
	return { calls, tokens, failures: core.failures, row, by };
}

(async () => {
	{
		const r = await run({ settingsToken: "settings-token" });
		assert.deepStrictEqual(r.failures, []);
		assert.deepStrictEqual(r.tokens, ["settings-token"]);
		assert.deepStrictEqual(r.by("settings"), ["repos.update"]);
		assert.ok(!r.by("job").includes("repos.update"));
		assert.ok(r.by("job").includes("issues.createLabel"));
		const patch = r.calls.find((c) => c.name === "repos.update").args;
		assert.strictEqual(patch.repo, TARGET);
		assert.strictEqual(patch.has_wiki, false);
		assert.strictEqual(patch.allow_merge_commit, false);
		assert.ok(!("default_branch" in patch));
		assert.strictEqual(r.row("repo_settings")[1], "PASS");
		assert.strictEqual(r.row("labels")[1], "PASS");
		console.log(
			"ok: birth — only the settings PATCH runs on the Administration token; labels and reads run on the job token",
		);
	}
	{
		const r = await run();
		assert.deepStrictEqual(r.tokens, []);
		assert.ok(!r.calls.some((c) => c.name === "repos.update"));
		assert.strictEqual(r.row("repo_settings")[1], "FAIL");
		assert.match(
			r.row("repo_settings")[2],
			/^NOT applied \(.*has_wiki.*\).*"Administration: Read and write"/,
		);
		assert.strictEqual(r.row("labels")[1], "PASS");
		assert.strictEqual(r.row("present:README.md")[1], "PASS");
		assert.strictEqual(r.failures.length, 1, "the birth is not attested");
		console.log(
			"ok: birth — a missing Administration grant is named, fails the birth, and hides no other check",
		);
	}
	{
		const r = await run({
			settingsToken: "settings-token",
			updateError: "Resource not accessible by integration",
		});
		assert.match(r.row("repo_settings")[2], /Resource not accessible/);
		assert.strictEqual(r.failures.length, 1);
		console.log("ok: birth — a refused settings PATCH fails the birth");
	}
	{
		const r = await run({ dry: true });
		assert.deepStrictEqual(r.failures, []);
		assert.deepStrictEqual(r.tokens, []);
		assert.deepStrictEqual(r.by("job"), ["repos.getContent", "repos.get"]);
		assert.match(r.row("repo_settings")[2], /^would fix /);
		console.log(
			"ok: birth — a dry run writes nothing and needs no settings token",
		);
	}
})().catch((err) => {
	console.error(err);
	process.exit(1);
});
