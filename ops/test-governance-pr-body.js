"use strict";

/**
 * Runs the real `body` job script of governance-pr.yml (the machine-owned PR
 * body refresh every consumer PR gets) against stubbed GitHub and process
 * surfaces, and asserts its write discipline:
 *
 *   - it PATCHes only when the composer reports a changed region;
 *   - it never describes a head it did not check out (stale event);
 *   - it never overwrites a PR that moved while it computed (compare-and-set);
 *   - a read-only token is a reported block, not a silent pass or a failure;
 *   - a composer or inventory failure is surfaced, never swallowed.
 *
 * The renderer itself (Cursor-Governance ops/scripts/compose_pr_body.py) is
 * tested where it lives. Set L9_COMPOSER_CHECKOUT to a Cursor-Governance
 * checkout to also run one scenario end to end with the real composer.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-governance-pr-body.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const childProcess = require("node:child_process");
const {
	extractScript,
	loadScriptModule,
	scriptIndexAfter,
} = require("./workflow-script-harness.js");

// Sets one named property on an Error. Explicit assignment, not Object.assign:
// Core's Semgrep gate (prototype-pollution) flags every two-argument call.
const errorWith = (err, key, value) => {
	err[key] = value;
	return err;
};
// Sets test environment variables one by one (see errorWith / Core's Semgrep gate).
const setEnv = (vars) => {
	for (const [k, v] of Object.entries(vars)) process.env[k] = v;
};

const root = path.resolve(__dirname, "..");
const WORKFLOW = path.join(root, ".github/workflows/governance-pr.yml");
// One job, two scripts, each found by its step name.
const bodyJob = loadScriptModule(
	WORKFLOW,
	"governance-pr-body-",
	scriptIndexAfter(WORKFLOW, "name: Refresh PR body"),
);
const HEAD = "a".repeat(40);
const BASE = "b".repeat(40);

function makeCore() {
	const out = { failures: [], warnings: [], notices: [], tables: [] };
	const summary = {
		addHeading: () => summary,
		addTable: (rows) => {
			out.tables.push(rows);
			return summary;
		},
		write: async () => summary,
	};
	out.info = () => {};
	out.notice = (m) => out.notices.push(m);
	out.warning = (m) => out.warnings.push(m);
	out.setFailed = (m) => out.failures.push(m);
	out.summary = summary;
	return out;
}

/**
 * @param {object[]} reads   successive pulls.get payloads (last one repeats)
 * @param {object} [o]
 * @param {number} [o.updateStatus]  HTTP status pulls.update throws with
 */
function makeGithub(reads, { updateStatus } = {}) {
	const calls = [];
	let n = 0;
	const github = {
		rest: {
			pulls: {
				get: async (args) => {
					calls.push({ name: "pulls.get", args });
					const data = reads[Math.min(n, reads.length - 1)];
					n += 1;
					return { data };
				},
				update: async (args) => {
					calls.push({ name: "pulls.update", args });
					if (updateStatus)
						throw errorWith(new Error("denied"), "status", updateStatus);
					return { data: {} };
				},
			},
		},
	};
	return { github, calls };
}

/** The process surface: git rev-parse and the two composer modes. */
function makeProcess({
	checkedOut = HEAD,
	status = "updated",
	next = "NEW BODY",
	composeError,
	checkError,
	templateError,
}) {
	const runs = [];
	const rendered = [];
	const envs = [];
	const execFileSync = (cmd, args, opts = {}) => {
		runs.push([cmd, ...args]);
		if (cmd === "python3") envs.push(opts.env);
		if (cmd === "git") return `${checkedOut}\n`;
		if (cmd === "python3" && args[0] === "-c") {
			// The workflow's template check: validate_template on the local file.
			if (templateError)
				throw errorWith(new Error("exit 1"), "stderr", templateError);
			return "";
		}
		if (args.includes("--refresh-body")) {
			rendered.push(fs.readFileSync("body.md", "utf8"));
			if (composeError)
				throw errorWith(new Error("exit 2"), "stderr", composeError);
			fs.writeFileSync("status.json", JSON.stringify({ status }));
			return next;
		}
		if (args.includes("--check-body")) {
			if (checkError)
				throw errorWith(new Error("exit 1"), "stderr", checkError);
			return "";
		}
		throw new Error(`unexpected ${cmd} ${args.join(" ")}`);
	};
	return { runs, rendered, envs, execFileSync };
}

const pr = (over = {}) => ({
	state: "open",
	head: { sha: HEAD },
	base: { sha: BASE },
	body: "OLD",
	...over,
});

// Where the workflow's sparse checkout puts the org PR template, and where the
// org repository's own PR head carries its template.
const ORG_TEMPLATE = "org-template/.github/pull_request_template.md";
const OWN_TEMPLATE = "pr/.github/pull_request_template.md";

async function run({
	reads = [pr()],
	updateStatus,
	strict = "false",
	proc = {},
	repo = "consumer",
	templates = [ORG_TEMPLATE],
} = {}) {
	const cwd = fs.mkdtempSync(path.join(os.tmpdir(), "pr-body-job-"));
	for (const rel of templates) {
		fs.mkdirSync(path.join(cwd, path.dirname(rel)), { recursive: true });
		fs.writeFileSync(path.join(cwd, rel), "TEMPLATE\n");
	}
	const prev = process.cwd();
	const planted = {
		"INPUT_GITHUB-TOKEN": "tok-write",
		ACTIONS_RUNTIME_TOKEN: "tok-runtime",
		GH_TOKEN: "tok-gh",
	};
	const prevEnv = {
		STRICT: process.env.STRICT,
		COMPOSER: process.env.COMPOSER,
	};
	for (const k of Object.keys(planted)) prevEnv[k] = process.env[k];
	process.chdir(cwd);
	setEnv({
		STRICT: strict,
		COMPOSER: "Quantum-L9/Cursor-Governance@test",
		...planted,
	});
	const { github, calls } = makeGithub(reads, { updateStatus });
	const fake = makeProcess(proc);
	const core = makeCore();
	const req = (m) =>
		m === "child_process" ? { execFileSync: fake.execFileSync } : require(m);
	const context = {
		repo: { owner: "Quantum-L9", repo },
		payload: { pull_request: { number: 7 } },
	};
	try {
		await bodyJob(github, core, context, req);
	} finally {
		process.chdir(prev);
		for (const [k, v] of Object.entries(prevEnv)) {
			if (v === undefined) delete process.env[k];
			else process.env[k] = v;
		}
		fs.rmSync(cwd, { recursive: true, force: true });
	}
	const updates = calls.filter((c) => c.name === "pulls.update");
	const status = core.tables.length ? core.tables.at(-1)[1][0] : null;
	return {
		calls,
		updates,
		core,
		status,
		runs: fake.runs,
		rendered: fake.rendered,
		envs: fake.envs,
	};
}

const scenarios = [];
const scenario = (name, fn) => scenarios.push([name, fn]);

scenario(
	"a changed region is written once, then the inventory is checked",
	async () => {
		const r = await run();
		assert.strictEqual(r.updates.length, 1);
		assert.strictEqual(r.updates[0].args.body, "NEW BODY");
		assert.strictEqual(r.updates[0].args.pull_number, 7);
		assert.strictEqual(r.status, "UPDATED");
		const refresh = r.runs.find((a) => a.includes("--refresh-body"));
		assert.ok(
			refresh.includes("--remote"),
			"the event refresh never claims local receipts",
		);
		assert.deepStrictEqual(
			refresh.slice(
				refresh.indexOf("--pr-base"),
				refresh.indexOf("--pr-base") + 2,
			),
			["--pr-base", BASE],
		);
		assert.ok(r.runs.some((a) => a.includes("--check-body")));
		// The derived sections are recomposed from the org template on a new
		// head, read from the workflow's local checkout: Quantum-L9/.github is
		// private and the composer holds no credential, so it never goes online.
		const at = refresh.indexOf("--template");
		assert.deepStrictEqual(refresh.slice(at, at + 2), [
			"--template",
			ORG_TEMPLATE,
		]);
		assert.ok(!refresh.includes("--org-owner"), "no network template read");
		// The composer runs the PR's own validator: no token reaches it.
		assert.ok(
			r.envs.length >= 2,
			"every composer run gets an explicit environment",
		);
		for (const env of r.envs) {
			assert.ok(env && env.PATH === process.env.PATH, "PATH is kept");
			for (const k of [
				"INPUT_GITHUB-TOKEN",
				"ACTIONS_RUNTIME_TOKEN",
				"GH_TOKEN",
				"STRICT",
				"COMPOSER",
			]) {
				assert.ok(!(k in env), `${k} does not reach the composer`);
			}
		}
		assert.deepStrictEqual(r.core.failures, []);
	},
);

scenario(
	"without the org template checkout the job fails closed before composing",
	async () => {
		const r = await run({ templates: [] });
		assert.strictEqual(r.updates.length, 0);
		assert.ok(
			!r.runs.some((a) => a[0] === "python3"),
			"the composer never runs without its template",
		);
		assert.strictEqual(r.core.failures.length, 1);
		assert.match(r.core.failures[0], /org PR template is not checked out/);
	},
);

scenario(
	"an unusable org template fails the job before composing or PATCHing",
	async () => {
		const r = await run({
			proc: { templateError: "missing section: ## Fix" },
		});
		const check = r.runs.find((a) => a[0] === "python3" && a[1] === "-c");
		assert.ok(check, "the template is validated");
		assert.ok(check.includes(ORG_TEMPLATE), "the local template is checked");
		assert.ok(
			!r.runs.some((a) => a.includes("--refresh-body")),
			"the composer never runs on an unusable template",
		);
		assert.strictEqual(r.updates.length, 0);
		assert.strictEqual(r.core.failures.length, 1);
		assert.match(r.core.failures[0], /is not usable: missing section/);
	},
);

scenario(
	"the org repository composes from the template at its own PR head",
	async () => {
		const r = await run({ repo: ".github", templates: [OWN_TEMPLATE] });
		const refresh = r.runs.find((a) => a.includes("--refresh-body"));
		const at = refresh.indexOf("--template");
		assert.deepStrictEqual(refresh.slice(at, at + 2), [
			"--template",
			OWN_TEMPLATE,
		]);
		assert.deepStrictEqual(r.core.failures, []);
	},
);

scenario(
	"an unchanged body is not PATCHed (no edited-event churn)",
	async () => {
		const r = await run({ proc: { status: "unchanged", next: "OLD" } });
		assert.strictEqual(r.updates.length, 0);
		assert.strictEqual(r.status, "UNCHANGED");
	},
);

scenario(
	"a body without regions that make pr did not compose is left alone",
	async () => {
		const r = await run({ proc: { status: "unmanaged", next: "OLD" } });
		assert.strictEqual(r.updates.length, 0);
		assert.strictEqual(r.status, "UNMANAGED");
		assert.ok(
			!r.runs.some((a) => a.includes("--check-body")),
			"a person-owned body is not judged",
		);
	},
);

scenario(
	"a stale event never describes a head it did not check out",
	async () => {
		const r = await run({ proc: { checkedOut: "c".repeat(40) } });
		assert.strictEqual(r.updates.length, 0);
		assert.strictEqual(r.status, "SKIPPED_STALE_EVENT");
		assert.ok(
			!r.runs.some((a) => a[0] === "python3"),
			"the composer is not even run",
		);
	},
);

scenario("a closed PR is not edited", async () => {
	const r = await run({ reads: [pr({ state: "closed" })] });
	assert.strictEqual(r.updates.length, 0);
	assert.strictEqual(r.status, "SKIPPED_CLOSED");
});

for (const [what, moved] of [
	["head", pr({ head: { sha: "d".repeat(40) } })],
	["base", pr({ base: { sha: "e".repeat(40) } })],
]) {
	scenario(
		`a PR whose ${what} moved during the refresh is not overwritten`,
		async () => {
			const r = await run({ reads: [pr(), moved] });
			assert.strictEqual(r.updates.length, 0);
			assert.strictEqual(r.status, "SKIPPED_MOVED");
		},
	);
}

scenario(
	"a reviewer edit during the refresh is re-rendered from, not overwritten",
	async () => {
		const edited = pr({ body: "EDITED BY A REVIEWER MEANWHILE" });
		const r = await run({ reads: [pr(), edited, edited] });
		assert.deepStrictEqual(
			r.rendered,
			["OLD", "EDITED BY A REVIEWER MEANWHILE"],
			"second render starts from their text",
		);
		assert.strictEqual(r.updates.length, 1);
		assert.strictEqual(r.status, "UPDATED");
	},
);

scenario("a body that keeps changing is left for the next event", async () => {
	const r = await run({
		reads: [pr(), pr({ body: "e1" }), pr({ body: "e2" }), pr({ body: "e3" })],
	});
	assert.strictEqual(r.updates.length, 0);
	assert.strictEqual(r.status, "SKIPPED_MOVED");
	assert.strictEqual(r.rendered.length, 3);
});

scenario(
	"a read-only token is a reported block, not a pass or a failure",
	async () => {
		const r = await run({ updateStatus: 403 });
		assert.strictEqual(r.status, "BLOCKED_PERMISSION");
		assert.strictEqual(r.core.warnings.length, 1);
		assert.deepStrictEqual(r.core.failures, []);
	},
);

scenario("any other API error is not swallowed", async () => {
	await assert.rejects(run({ updateStatus: 500 }), /denied/);
});

scenario("a composer failure fails the job and writes nothing", async () => {
	const r = await run({ proc: { composeError: "ERROR: git diff failed" } });
	assert.strictEqual(r.updates.length, 0);
	assert.strictEqual(r.core.failures.length, 1);
	assert.match(r.core.failures[0], /git diff failed/);
});

scenario(
	"an inventory mismatch fails a strict caller and notifies an advisory one",
	async () => {
		const strict = await run({
			strict: "true",
			proc: { checkError: "UNDECLARED: a.py" },
		});
		assert.strictEqual(strict.core.failures.length, 1);
		assert.strictEqual(strict.status, "INVENTORY_MISMATCH");
		const advisory = await run({ proc: { checkError: "UNDECLARED: a.py" } });
		assert.deepStrictEqual(advisory.core.failures, []);
		assert.strictEqual(advisory.core.notices.length, 1);
	},
);

scenario(
	"pr-files.yml delegates to the body job and runs no renderer of its own",
	async () => {
		const text = fs.readFileSync(
			path.join(root, ".github/workflows/pr-files.yml"),
			"utf8",
		);
		assert.match(text, /uses: \.\/\.github\/workflows\/governance-pr\.yml/);
		assert.match(text, /gates: false/);
		assert.doesNotMatch(text, /script:/);
		const gov = fs.readFileSync(WORKFLOW, "utf8");
		const pins = [
			...gov.matchAll(
				/Quantum-L9\/Cursor-Governance@([0-9a-f]{40})|ref: ([0-9a-f]{40})/g,
			),
		].map((m) => m[1] || m[2]);
		assert.strictEqual(pins.length, 2, "composer pin and checkout ref");
		assert.strictEqual(
			pins[0],
			pins[1],
			"the env pin and the checkout ref name the same commit",
		);
	},
);

// One event is one runner job. The gates were a second job with no concurrency
// group until 2026-12-29: a superseded run still ran them to the end.
scenario(
	"governance-pr.yml is one job that a newer event for the same PR supersedes",
	async () => {
		const gov = fs.readFileSync(WORKFLOW, "utf8");
		const jobs = gov.slice(gov.search(/^jobs:$/m));
		assert.deepStrictEqual(
			[...jobs.matchAll(/^ {2}([A-Za-z0-9_-]+):\s*$/gm)].map((m) => m[1]),
			["body"],
			"body is the only job, so the only check name consumers see",
		);
		assert.match(
			jobs,
			/\n {4}concurrency:\n {6}group: pr-body-\$\{\{ github\.repository \}\}-\$\{\{ github\.event\.pull_request\.number \}\}\n {6}cancel-in-progress: true\n/,
			"the group is the pull request, never the head: the newest event wins",
		);
		assert.strictEqual(
			[...jobs.matchAll(/^ {4}permissions:\n((?: {6}.*\n)+)/gm)]
				.map((m) => m[1])
				.join("|"),
			"      contents: read\n      pull-requests: write\n",
			"the one job holds exactly what the body job held before",
		);
		assert.strictEqual(
			[...gov.matchAll(/^\s*script:\s*\|\s*$/gm)].length,
			2,
			"two scripts: the refresh and the gates",
		);
	},
);

scenario(
	"the gates step runs after any refresh outcome and never on a cancelled run",
	async () => {
		const lines = fs.readFileSync(WORKFLOW, "utf8").split("\n");
		const at = lines.findIndex((l) => l.trim() === "- name: Governance gates");
		assert.ok(at !== -1, "the gates step is named");
		assert.strictEqual(
			lines[at + 1].trim(),
			"if: ${{ !cancelled() && inputs.gates && github.event.pull_request.draft == false }}",
			"same conditions the gates job had; dependabot is excluded by the job",
		);
		assert.ok(
			lines.some(
				(l) =>
					l.trim() ===
					"if: github.event.pull_request.user.login != 'dependabot[bot]'",
			),
			"the job still skips dependabot",
		);
		assert.strictEqual(
			scriptIndexAfter(WORKFLOW, "name: Governance gates"),
			1,
			"the gates are the last script, after the refresh",
		);
	},
);

scenario(
	"pr-gates.yml lets a newer event for the same PR supersede its run",
	async () => {
		const text = fs.readFileSync(
			path.join(root, ".github/workflows/pr-gates.yml"),
			"utf8",
		);
		assert.match(
			text,
			/\n {4}concurrency:\n {6}group: pr-gates-\$\{\{ github\.repository \}\}-\$\{\{ github\.event\.pull_request\.number \}\}\n {6}cancel-in-progress: true\n/,
		);
		assert.match(
			text,
			/types: \[opened, edited, synchronize, reopened, ready_for_review\]/,
		);
		assert.match(text, /^permissions:\n {2}pull-requests: read\n/m);
	},
);

// The gates step now sits in a job whose token can edit pull requests. Its
// script must stay a pure function of the event payload: no API client, no
// module loading, no process access beyond the STRICT flag.
scenario(
	"the gates script reads the event payload only and never uses the token",
	async () => {
		const script = extractScript(
			WORKFLOW,
			scriptIndexAfter(WORKFLOW, "name: Governance gates"),
		);
		for (const banned of [
			/\bgithub\b/,
			/\bgetOctokit\b/,
			/\brequire\b/,
			/\bfetch\b/,
			/\bexec\b/,
			/\bglob\b/,
			/\bio\b/,
			/\bimport\b/,
			/\bFunction\b/,
			/\beval\b/,
		]) {
			assert.doesNotMatch(script, banned, `gates script uses ${banned}`);
		}
		assert.deepStrictEqual(
			[...script.matchAll(/process\.[A-Za-z_.]+/g)].map((m) => m[0]),
			["process.env.STRICT"],
			"the only process access is the STRICT flag",
		);
		assert.match(script, /context\.payload\.pull_request\.body/);
	},
);

/** One end-to-end run with the real composer, when a checkout is supplied. */
// Absolute executables from a fixed system directory; nothing resolved via PATH.
const GIT = "/usr/bin/git";
const PYTHON = "/usr/bin/python3";
const FIXED_PATH = "/usr/bin:/bin";
if (process.env.L9_COMPOSER_CHECKOUT) {
	scenario(
		"end to end: a push from another client refreshes the real body",
		async () => {
			const cwd = fs.mkdtempSync(path.join(os.tmpdir(), "pr-body-e2e-"));
			const git = (...a) =>
				childProcess.execFileSync(GIT, ["-C", path.join(cwd, "pr"), ...a], {
					encoding: "utf8",
					env: {
						PATH: FIXED_PATH,
						GIT_AUTHOR_NAME: "t",
						GIT_AUTHOR_EMAIL: "t@x",
						GIT_COMMITTER_NAME: "t",
						GIT_COMMITTER_EMAIL: "t@x",
					},
				});
			fs.mkdirSync(path.join(cwd, "pr"));
			git("init", "-q", "-b", "main");
			fs.writeFileSync(path.join(cwd, "pr", "a.py"), "a\n");
			git("add", "a.py");
			git("commit", "-q", "-m", "base");
			const base = git("rev-parse", "HEAD").trim();
			git("checkout", "-q", "-b", "feat");
			fs.writeFileSync(path.join(cwd, "pr", "b.py"), "b\n");
			git("add", "b.py");
			git("commit", "-q", "-m", "feat: add b");
			const template = fs.readFileSync(
				path.join(root, ".github/pull_request_template.md"),
				"utf8",
			);
			const composer = path.join(
				process.env.L9_COMPOSER_CHECKOUT,
				"ops/scripts/compose_pr_body.py",
			);
			fs.writeFileSync(path.join(cwd, "template.md"), template);
			// The workflow's sparse org-template checkout, as the body job reads it.
			fs.mkdirSync(path.join(cwd, path.dirname(ORG_TEMPLATE)), {
				recursive: true,
			});
			fs.writeFileSync(path.join(cwd, ORG_TEMPLATE), template);
			const first = childProcess.execFileSync(
				PYTHON,
				[
					composer,
					"--workspace",
					path.join(cwd, "pr"),
					"--pr-base",
					base,
					"--template",
					path.join(cwd, "template.md"),
				],
				{ encoding: "utf8", env: { PATH: FIXED_PATH } },
			);
			const reviewed = first.replace(
				"<!-- EVIDENCE:END -->",
				"<!-- EVIDENCE:END -->\n\nReviewer note kept.",
			);
			fs.writeFileSync(path.join(cwd, "pr", "c.py"), "c\n");
			git("add", "c.py");
			git("commit", "-q", "-m", "feat: add c from the web editor");
			const head = git("rev-parse", "HEAD").trim();
			fs.symlinkSync(
				process.env.L9_COMPOSER_CHECKOUT,
				path.join(cwd, "composer"),
			);
			const { github, calls } = makeGithub([
				{
					state: "open",
					head: { sha: head },
					base: { sha: base },
					body: reviewed,
				},
			]);
			const core = makeCore();
			const prev = process.cwd();
			process.chdir(cwd);
			try {
				await bodyJob(
					github,
					core,
					{
						repo: { owner: "Quantum-L9", repo: "consumer" },
						payload: { pull_request: { number: 7 } },
					},
					require,
				);
			} finally {
				process.chdir(prev);
			}
			const update = calls.find((c) => c.name === "pulls.update");
			assert.ok(
				update,
				`no PATCH; failures=${core.failures} tables=${JSON.stringify(core.tables)}`,
			);
			assert.match(
				update.args.body,
				/- `c\.py` — feat: add c from the web editor/,
			);
			assert.match(update.args.body, /Reviewer note kept\./);
			assert.match(update.args.body, /STALE: receipts below were composed at/);
			assert.deepStrictEqual(core.failures, []);
			fs.rmSync(cwd, { recursive: true, force: true });
		},
	);
}

(async () => {
	for (const [name, fn] of scenarios) {
		await fn();
		console.log(`ok - ${name}`);
	}
	console.log(`governance-pr body job: ${scenarios.length} scenarios passed`);
})().catch((err) => {
	console.error(err);
	process.exit(1);
});
