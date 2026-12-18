"use strict";

/**
 * Runs the real `script:` body of both seed workflows against a stubbed GitHub
 * API and asserts neither ever rewrites a seed branch that carries work the
 * seeder did not author.
 *
 * The 2026-08-22 incident: while a consumer seed PR was being remediated, two
 * cron ticks rebuilt `chore/auto-seed-governance` from the default branch and
 * force-updated the ref, discarding the remediation commits. Scenario 1 below
 * is that exact sequence; it fails against the pre-fix workflow.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-seed-workflow-branch-guard.js
 */
const assert = require("node:assert");
const path = require("node:path");
const {
	notFound,
	makeScriptRunner,
	makeBranchStubs,
	loadGovernanceGates,
} = require("./workflow-script-harness.js");

const root = path.resolve(__dirname, "..");

const SEEDER_LOGIN = "seeder-bot";
const SOURCE_SHA = "f".repeat(40);

// Both seeders share the rebuild-then-move-ref shape, so both get the same proof.
const WORKFLOWS = [
	{
		file: ".github/workflows/auto-seed-new-repo.yml",
		branch: "chore/auto-seed-governance",
		seedSubject: "chore(governance): auto-seed 28 org template file(s)",
		env: (dry) => ({
			DRY_RUN: dry ? "true" : "false",
			TARGET_REPO: "",
			GITHUB_SHA: SOURCE_SHA,
		}),
		autoSeed: true,
	},
	{
		file: ".github/workflows/seed-governance.yml",
		branch: "chore/seed-governance",
		seedSubject: "chore(governance): seed 28 org template file(s)",
		env: (dry) => ({
			SEED_MODE: dry ? "dry-run" : "seed",
			SEED_REPO_FILTER: "",
			SEED_CATEGORIES: "all",
			// The org fixtures below are the subject; extra_targets get their own scenario.
			SEED_EXTRA_TARGETS: "false",
			GITHUB_SHA: SOURCE_SHA,
		}),
		explicitCategoriesEnv: (list) => ({ SEED_CATEGORIES: list }),
		extraTargetsEnv: { SEED_EXTRA_TARGETS: "true" },
	},
];

// Successful writes only — a rejected compare-and-swap attempt is not a mutation.
const MUTATIONS = new Set([
	"git.createRef",
	"git.createCommit",
	"pulls.create",
	"graphql.updateRefs",
]);

const MARKER_PATH = ".l9/org-birth-profile.yaml";
const fs = require("node:fs");
const { renderDependabot, shapeFromRoot } = require("./render-dependabot.js");

// Sets one named property on an Error. Explicit assignment, not Object.assign:
// Core's Semgrep gate (prototype-pollution) flags every two-argument call.
const errorWith = (err, key, value) => {
	err[key] = value;
	return err;
};

/** The root listing GitHub returns for a fixture's files: one entry per top-level name. */
const rootEntries = (files) => {
	const top = new Map();
	for (const p of Object.keys(files)) {
		const [head, ...rest] = p.split("/");
		if (top.get(head) !== "dir") top.set(head, rest.length ? "dir" : "file");
	}
	return [...top].map(([name, type]) => ({ name, type }));
};

/**
 * @param {string} BRANCH               seed branch the workflow under test uses
 * @param {null|{sha,aheadBy,commits}} branch  stubbed remote branch state;
 *   commits are `{message, committer, verified}` fixtures, oldest first
 * @param {number[]} openPRs            open PR numbers with head BRANCH
 * @param {{name: string, marker?: string, files?: object, errors?: object}[]} repos
 *   org repos the sweep sees; a repo with `marker` serves it at MARKER_PATH,
 *   `files` serves path -> content, `errors` throws path -> HTTP status, and
 *   every other path is missing
 * @param {object[]} otherPRs  other open PRs (see makeBranchStubs)
 * @param {number} [listError] HTTP status listing all open PRs throws
 */
function makeGithub(
	BRANCH,
	{
		branch = null,
		openPRs = [],
		otherPRs = [],
		listError,
		repos = [{ name: "consumer-repo" }],
		// Readable repositories outside the org (`extra_targets`): served by
		// repos.get, and by every per-repo stub like an org fixture.
		extraRepos = [],
	},
) {
	const calls = [];
	const state = { sha: branch ? branch.sha : null };
	const repoFor = (repo) =>
		repos.find((r) => r.name === repo) ||
		extraRepos.find((r) => r.name === repo) ||
		{};
	// The branch state is one shared `sha`, which is exactly what the
	// single-repo guard scenarios observe. A multi-repo sweep must not let the
	// first repo's createRef make every later repo look like it already has a
	// seed branch, so with several repos the ref stays per-run fresh.
	const sharedBranchState = repos.length === 1;
	const record = (name) => async (args) => {
		calls.push({ name, args });
		if (name === "git.createBlob") return { data: { sha: "blob-sha" } };
		if (name === "git.createTree") return { data: { sha: "tree-sha" } };
		if (name === "git.createCommit") return { data: { sha: "new-commit-sha" } };
		if (name === "pulls.create") return { data: { number: 999 } };
		if (name === "git.createRef" && sharedBranchState) state.sha = args.sha;
		return { data: {} };
	};

	const shared = makeBranchStubs({
		branch: BRANCH,
		state,
		calls,
		openPRs,
		otherPRs,
		listError,
		record,
	});

	const github = {
		paginate: shared.paginateWith(() =>
			repos.map((r) => ({
				name: r.name,
				owner: { login: "Quantum-L9" },
				default_branch: "main",
				archived: false,
				fork: false,
			})),
		),
		request: async (route, args) => {
			calls.push({ name: `request ${route}`, args });
			assert.strictEqual(route, "GET /repos/{owner}/{repo}/compare/{basehead}");
			assert.strictEqual(args.basehead, `main...${BRANCH}`);
			assert.ok(branch, "compare requested for a branch that does not exist");
			return {
				data: {
					ahead_by: branch.aheadBy,
					commits: branch.commits.map((c, i) => ({
						sha: `c${i}`,
						commit: {
							message: c.message,
							verification: { verified: c.verified === true },
						},
						committer: c.committer ? { login: c.committer } : null,
					})),
				},
			};
		},
		graphql: async (doc, vars) => {
			if (!/mutation/.test(doc)) {
				calls.push({ name: "graphql repositoryId", args: vars });
				return { repository: { id: "R_stub" } };
			}
			assert.match(doc, /updateRefs/, "only updateRefs mutations are expected");
			if (state.sha === null || vars.beforeOid !== state.sha) {
				calls.push({ name: "graphql.updateRefs.rejected", args: vars });
				throw new Error(`could not update refs: expected "${vars.beforeOid}"`);
			}
			calls.push({ name: "graphql.updateRefs", args: vars });
			state.sha = vars.afterOid;
			return { updateRefs: { clientMutationId: null } };
		},
		rest: {
			users: {
				getAuthenticated: async () => {
					calls.push({ name: "users.getAuthenticated", args: {} });
					return { data: { login: SEEDER_LOGIN } };
				},
			},
			repos: {
				listTeams: async (args) => {
					calls.push({ name: "repos.listTeams", args });
					const r = repoFor(args.repo);
					if (r.teamsError) {
						const err = new Error(`HTTP ${r.teamsError}`);
						err.status = r.teamsError;
						throw err;
					}
					return {
						data: r.teams || [{ slug: "platform", permission: "push" }],
					};
				},
				// Every seed path is missing on the consumer, so the whole class
				// payload is selected. Only a declared class marker is served.
				getContent: async (args) => {
					calls.push({ name: "repos.getContent", args });
					const r = repoFor(args.repo);
					if (r.errors?.[args.path]) {
						throw errorWith(
							new Error(`HTTP ${r.errors[args.path]}`),
							"status",
							r.errors[args.path],
						);
					}
					// `atBase` is content committed at the pinned base (`base-sha`,
					// what heads/main resolves to) that an unpinned read — one that
					// ran before the pin, against an older tip — does not see.
					const files = {
						...(r.files || {}),
						...(r.marker !== undefined ? { [MARKER_PATH]: r.marker } : {}),
						...(args.ref === "base-sha" ? r.atBase || {} : {}),
					};
					if (args.path !== "" && !(args.path in files)) {
						const prefix = `${args.path}/`;
						const kids = Object.keys(files).filter((p) => p.startsWith(prefix));
						if (kids.length) {
							const top = new Map();
							for (const p of kids) {
								const rest = p.slice(prefix.length);
								const [head, ...tail] = rest.split("/");
								if (top.get(head) !== "dir")
									top.set(head, tail.length ? "dir" : "file");
							}
							return {
								data: [...top].map(([name, type]) => ({ name, type })),
							};
						}
					}
					if (args.path in files) {
						return {
							data: {
								type: "file",
								content: Buffer.from(files[args.path], "utf8").toString(
									"base64",
								),
							},
						};
					}
					// A repository root always lists: what the fixture holds, by its top-level names.
					if (args.path === "") return { data: rootEntries(files) };
					throw notFound("Not Found");
				},
				get: async (args) => {
					calls.push({ name: "repos.get", args });
					const extra = extraRepos.find(
						(r) => r.owner === args.owner && r.name === args.repo,
					);
					if (!extra) throw notFound("Not Found");
					return {
						data: {
							name: extra.name,
							owner: { login: extra.owner },
							default_branch: "main",
							archived: false,
							fork: false,
						},
					};
				},
			},
			pulls: shared.pulls,
			git: {
				getRef: shared.getRef,
				getCommit: async () => ({ data: { tree: { sha: "base-tree-sha" } } }),
				createBlob: record("git.createBlob"),
				createTree: record("git.createTree"),
				createCommit: record("git.createCommit"),
				createRef: record("git.createRef"),
			},
		},
	};
	return { github, calls, state };
}

function makeRunner(wf) {
	return makeScriptRunner({
		file: path.join(root, wf.file),
		root,
		tmpTag: "seed-guard-",
		envFor: wf.env,
		makeGithub: (o) => makeGithub(wf.branch, o),
		mutations: MUTATIONS,
	});
}

const gates = loadGovernanceGates(root);
const WRITES = new Set([...MUTATIONS, "git.createBlob", "git.createTree"]);
const wrote = (r) => r.names.some((n) => WRITES.has(n));
const one = (name, extra = {}) => [{ name, ...extra }];

/**
 * The fixture with `.github/dependabot.yml` already equal to the render for
 * its root (ADR 0019). The weekly sweep restores a drifted managed file, so a
 * placeholder there would read as drift rather than "already present".
 */
const withRenderedDependabot = (files) => {
	const names = rootEntries({ ...files, ".github/dependabot.yml": "" })
		.filter((e) => e.type === "file")
		.map((e) => e.name);
	const text = renderDependabot({
		fs,
		shape: shapeFromRoot({ names, pyprojectText: files["pyproject.toml"] }),
	});
	return { ...files, ".github/dependabot.yml": text };
};

/**
 * dependabot.yml is rendered for the repository's root (ADR 0019). A uv repo
 * is seeded with its uv render; a root that cannot be listed seeds nothing at
 * all rather than a github-actions-only dependabot.yml.
 */
async function dependabotSeedScenarios(run, label) {
	const rowOf = (r, name = "consumer-repo") =>
		r.rows.find((row) => row[0] === name);
	const uvFiles = {
		"uv.lock": "version = 1\n",
		"pyproject.toml": '[project]\nname = "x"\n',
	};
	const prev = process.cwd();
	process.chdir(root);
	const uvRender = renderDependabot({
		fs,
		shape: shapeFromRoot({
			names: Object.keys(uvFiles),
			pyprojectText: uvFiles["pyproject.toml"],
		}),
	});
	process.chdir(prev);

	const r = await run({
		branch: null,
		repos: one("consumer-repo", { files: uvFiles }),
	});
	const tree = r.calls
		.find((c) => c.name === "git.createTree")
		.args.tree.map((t) => t.path);
	assert.ok(
		tree.includes(".github/dependabot.yml"),
		`${label}: uv repo not seeded with dependabot.yml`,
	);
	const blobs = r.calls
		.filter((c) => c.name === "git.createBlob")
		.map((c) => Buffer.from(c.args.content, "base64").toString());
	assert.ok(
		blobs.includes(uvRender),
		`${label}: seeded dependabot.yml is not the uv render`,
	);
	const rootRead = r.calls.find(
		(c) => c.name === "repos.getContent" && c.args.path === "",
	);
	assert.strictEqual(
		rootRead?.args.ref,
		"base-sha",
		`${label}: root listing not read at the pinned base`,
	);

	for (const [what, errors] of [
		["root listing 403", { "": 403 }],
		["root listing 404", { "": 404 }],
		["pyproject.toml 500", { "pyproject.toml": 500 }],
	]) {
		for (const dry of [false, true]) {
			const bad = await run({
				branch: null,
				dry,
				repos: one("consumer-repo", { files: uvFiles, errors }),
			});
			assert.strictEqual(
				wrote(bad),
				false,
				`${label}: ${what} must write nothing (dry=${dry})`,
			);
			assert.strictEqual(
				bad.failures.length,
				1,
				`${label}: ${what} must fail the run (dry=${dry})`,
			);
			assert.match(rowOf(bad)[2], /failed:/);
		}
	}
	console.log(
		`ok: ${label} — dependabot.yml seeded as the root's render; an unlistable root seeds nothing`,
	);
}

/**
 * Reads that fail, competing PRs, a moving base, an empty repository, and the
 * PR body: every case either writes exactly the class payload or nothing.
 */
async function failClosedScenarios(wf, run, label) {
	const rowOf = (r, name = "consumer-repo") =>
		r.rows.find((row) => row[0] === name);

	// V03: an unreadable marker (403) or destination (500) is not "absent".
	for (const [what, errors] of [
		["marker 403", { [MARKER_PATH]: 403 }],
		["destination 500", { "SECURITY.md": 500 }],
		["root CODEOWNERS 409", { CODEOWNERS: 409 }],
	]) {
		const r = await run({
			branch: null,
			repos: one("consumer-repo", { errors }),
		});
		assert.strictEqual(wrote(r), false, `${label}: ${what} must write nothing`);
		assert.ok(
			!r.names.includes("pulls.list"),
			`${label}: ${what} must stop before the branch gate`,
		);
		assert.strictEqual(
			r.failures.length,
			1,
			`${label}: ${what} must fail the run`,
		);
		assert.match(
			rowOf(r)[2],
			/failed:/,
			`${label}: ${what} must be reported, not planned under default`,
		);
	}
	// A directory where a file belongs is not a file.
	{
		const r = await run({
			branch: null,
			repos: one("consumer-repo"),
			mutateGithub: (github) => {
				const real = github.rest.repos.getContent;
				github.rest.repos.getContent = async (args) =>
					args.path === MARKER_PATH ? { data: [{ name: "x" }] } : real(args);
			},
		});
		assert.strictEqual(
			wrote(r),
			false,
			`${label}: a directory marker must write nothing`,
		);
		assert.match(rowOf(r)[2], /is not a readable file/);
	}
	console.log(
		`ok: ${label} — 403/409/5xx and non-file reads fail closed: no default class, no write`,
	);

	// F2: the plan is read at the base it is committed onto. The base sha is
	// pinned before the first policy read, and every getContent — root
	// CODEOWNERS, class marker, each destination, and the second missing-only
	// pass — names that sha. A marker committed between an unpinned plan and
	// the pin would otherwise be planned as `default` and committed onto a base
	// that declares non_constellation_python: a stale-class write that the
	// final BASE_MOVED check cannot see, because the base did not move after
	// the pin.
	for (const dry of [false, true]) {
		const r = await run({
			branch: null,
			dry,
			repos: one("consumer-repo", {
				atBase: { [MARKER_PATH]: "profile: non_constellation_python\n" },
			}),
		});
		const reads = r.calls.filter((c) => c.name === "repos.getContent");
		assert.ok(
			reads.some((c) => c.args.path === "CODEOWNERS"),
			`${label}: root CODEOWNERS was not read`,
		);
		assert.ok(
			reads.some((c) => c.args.path === MARKER_PATH),
			`${label}: class marker was not read`,
		);
		for (const c of reads) {
			assert.strictEqual(
				c.args.ref,
				"base-sha",
				`${label}: ${c.args.path} read off the pinned base (dry=${dry})`,
			);
		}
		const pin = r.calls.findIndex(
			(c) => c.name === "git.getRef" && c.args.ref === "heads/main",
		);
		const firstRead = r.calls.findIndex((c) => c.name === "repos.getContent");
		assert.ok(
			pin !== -1 && pin < firstRead,
			`${label}: base must be pinned before the first policy read (dry=${dry})`,
		);
		assert.strictEqual(
			rowOf(r)[1],
			"non_constellation_python",
			`${label}: planned under a stale class (dry=${dry})`,
		);
		if (dry) {
			assert.match(rowOf(r)[2], /would seed 5/);
			assert.strictEqual(wrote(r), false);
		} else {
			const tree = r.calls
				.find((c) => c.name === "git.createTree")
				.args.tree.map((t) => t.path)
				.sort();
			assert.deepStrictEqual(
				tree,
				[
					".coderabbit.yaml",
					".github/CODEOWNERS",
					".github/dependabot.yml",
					".github/labels.yml",
					"SECURITY.md",
				],
				`${label}: stale-class write`,
			);
			assert.ok(!tree.includes(".github/workflows/governance.yml"));
		}
	}
	// A destination committed at the pinned base is present, not missing.
	{
		const r = await run({
			branch: null,
			repos: one("consumer-repo", {
				atBase: { "SECURITY.md": "# consumer-owned\n" },
			}),
		});
		const tree = r.calls
			.find((c) => c.name === "git.createTree")
			.args.tree.map((t) => t.path);
		assert.ok(
			!tree.includes("SECURITY.md"),
			`${label}: overwrote a file present at the pinned base`,
		);
	}
	// A base that cannot be pinned plans nothing: no policy read, no write.
	for (const status of [403, 500]) {
		const r = await run({
			branch: null,
			mutateGithub: (github) => {
				const real = github.rest.git.getRef;
				github.rest.git.getRef = async (args) => {
					if (args.ref === "heads/main")
						throw errorWith(new Error(`HTTP ${status}`), "status", status);
					return real(args);
				};
			},
		});
		assert.strictEqual(
			r.names.includes("repos.getContent"),
			false,
			`${label}: planned without a pinned base (${status})`,
		);
		assert.strictEqual(wrote(r), false);
		assert.match(rowOf(r)[2], /^failed:/);
		assert.strictEqual(r.failures.length, 1);
	}
	console.log(
		`ok: ${label} — base pinned before planning; every read names it; no stale-class write; unpinnable base fails closed`,
	);

	// V11: a different open PR changes a planned path (directly, or by rename).
	for (const files of [
		[{ filename: "SECURITY.md" }],
		[{ filename: "docs/security.md", previous_filename: "SECURITY.md" }],
	]) {
		const r = await run({
			branch: null,
			otherPRs: [{ number: 77, ref: "feature/sec", files }],
		});
		assert.strictEqual(
			wrote(r),
			false,
			`${label}: seeded over a pending PR's path`,
		);
		assert.match(
			rowOf(r)[2],
			/^BLOCKED_CONFLICT: open PR #77 \(feature\/sec\) also changes SECURITY\.md/,
		);
		assert.deepStrictEqual(
			r.failures,
			[],
			`${label}: a conflict refusal is not a run failure`,
		);
		assert.ok(r.warnings.some((w) => /another open PR/.test(w)));
	}
	// Dry run reports the same refusal.
	{
		const r = await run({
			branch: null,
			dry: true,
			otherPRs: [
				{
					number: 77,
					ref: "feature/sec",
					files: [{ filename: "SECURITY.md" }],
				},
			],
		});
		assert.match(rowOf(r)[2], /^BLOCKED_CONFLICT/);
	}
	console.log(
		`ok: ${label} — a pending PR on a planned path (incl. rename) blocks the seed: BLOCKED_CONFLICT, no write`,
	);

	// V12: a PR on an unrelated path does not block.
	{
		const r = await run({
			branch: null,
			otherPRs: [
				{
					number: 78,
					ref: "feature/readme",
					files: [{ filename: "README.md" }],
				},
			],
		});
		assert.ok(
			r.names.includes("git.createRef") && r.names.includes("pulls.create"),
			`${label}: unrelated PR blocked the seed`,
		);
	}
	console.log(`ok: ${label} — an unrelated open PR does not block`);

	// V13: open PRs or their files cannot be read → named blocker, no write.
	for (const [what, opts, status] of [
		[
			"files 403",
			{ otherPRs: [{ number: 79, ref: "x", filesError: 403 }] },
			"BLOCKED_PERMISSION",
		],
		[
			"files 502",
			{ otherPRs: [{ number: 79, ref: "x", filesError: 502 }] },
			"UNREACHABLE",
		],
		["list 500", { listError: 500 }, "UNREACHABLE"],
	]) {
		const r = await run({ branch: null, ...opts });
		assert.strictEqual(wrote(r), false, `${label}: ${what} must write nothing`);
		assert.match(rowOf(r)[2], new RegExp(`^${status}:`), `${label}: ${what}`);
		assert.strictEqual(
			r.failures.length,
			1,
			`${label}: ${what} must fail the run`,
		);
	}
	console.log(
		`ok: ${label} — unreadable PR listings block with BLOCKED_PERMISSION / UNREACHABLE`,
	);

	// V15: the default branch moves between plan and commit.
	{
		const r = await run({
			branch: null,
			mutateGithub: (github) => {
				const real = github.rest.git.getRef;
				let baseReads = 0;
				github.rest.git.getRef = async (args) => {
					const res = await real(args);
					if (args.ref === "heads/main" && baseReads++ > 0)
						return { data: { object: { sha: "base-moved" } } };
					return res;
				};
			},
		});
		assert.ok(
			!r.names.some((n) =>
				["git.createRef", "graphql.updateRefs", "pulls.create"].includes(n),
			),
			`${label}: published a commit built on a stale base`,
		);
		assert.match(rowOf(r)[2], /^BASE_MOVED:/);
	}
	console.log(
		`ok: ${label} — a base that moves before publication stops the run; no ref or PR`,
	);

	// V16: the seed PR body is the org template composed by the one renderer
	// against the published seed commit — never hand-built. The composed body is
	// proven complete and gate-clean against the real composer in
	// ops/test-seed-pr-body.js; here, what the workflow hands it.
	{
		const r = await run({ branch: null });
		const pr = r.calls.find((c) => c.name === "pulls.create").args;
		assert.strictEqual(r.renders.length, 1, `${label}: one render per seed PR`);
		const [render] = r.renders;
		assert.strictEqual(
			pr.body,
			"<!-- composed seed body for new-commit-sha -->\n",
			`${label}: the PR body is the renderer's output verbatim`,
		);
		assert.strictEqual(
			render.headSha,
			"new-commit-sha",
			`${label}: rendered against the commit just published`,
		);
		assert.strictEqual(render.baseSha, "base-sha");
		assert.strictEqual(render.branch, wf.branch);
		assert.strictEqual(render.composerRoot, "composer");
		assert.doesNotMatch(
			render.remoteUrl,
			/@/,
			`${label}: no credentials in the fetch URL`,
		);
		// The org template goes to the composer unchanged: the seeder writes
		// nothing into it. Every section is the composer's.
		assert.strictEqual(
			render.template,
			require("node:fs").readFileSync(
				path.join(root, ".github/pull_request_template.md"),
				"utf8",
			),
			`${label}: the canonical template, byte for byte`,
		);
		const message = r.calls.find((c) => c.name === "git.createCommit").args
			.message;
		assert.match(
			message,
			new RegExp(`\\n\\n- Source: \`Quantum-L9/\\.github@${SOURCE_SHA}\``),
			`${label}: the commit's Fix details name the source`,
		);
		const [subject, blank, problem] = message.split("\n");
		assert.match(
			subject,
			/^ci\(governance\): (?:auto-)?seed \d+ org template file\(s\)$/,
			`${label}: ci type ticks "CI / governance change"`,
		);
		assert.strictEqual(blank, "");
		assert.match(
			problem,
			/^This repository is missing \d+ file\(s\) that its repo class `default`/,
			`${label}: the commit carries the Problem paragraph`,
		);
		assert.match(
			message,
			/\nSeed-Payload: sha256:[0-9a-f]{64}$/,
			`${label}: the payload trailer stays last`,
		);
		// An incomplete render opens no PR: the failure is the repository's.
		const bad = await run({
			branch: null,
			modules: {
				"./ops/seed-pr-body.js": {
					...require("./seed-pr-body.js"),
					renderSeedPrBody: () => {
						throw new Error("composed body is incomplete: type_of_change");
					},
				},
			},
		});
		assert.ok(
			!bad.calls.some((c) => c.name === "pulls.create"),
			`${label}: an incomplete body must not open a PR`,
		);
		assert.match(rowOf(bad)[2], /failed: .*incomplete/);
	}
	console.log(
		`ok: ${label} — seed PR body is the org template composed against the published commit; incomplete → no PR`,
	);

	// V21: everything eligible is present → no bytes, branch or PR.
	{
		const files = Object.fromEntries(
			[
				// Missing-only (ADR 0020): a consumer's own .coderabbit.yaml,
				// whatever its bytes, is complete and never replaced.
				".coderabbit.yaml",
				".github/CODEOWNERS",
				".github/dependabot.yml",
				".github/workflows/governance.yml",
				"SECURITY.md",
				".github/ISSUE_TEMPLATE/1-bug.yml",
				".github/ISSUE_TEMPLATE/2-feature.yml",
				".github/ISSUE_TEMPLATE/3-task.yml",
				".github/ISSUE_TEMPLATE/4-incident.yml",
				".github/ISSUE_TEMPLATE/ci-failure.yml",
				".github/ISSUE_TEMPLATE/gov-violation.yml",
				".github/ISSUE_TEMPLATE/config.yml",
				".github/pull_request_template.md",
				".github/PULL_REQUEST_TEMPLATE/release.md",
			].map((p) => [p, "local\n"]),
		);
		// Managed files are complete only when they equal the org version.
		files[".github/CODEOWNERS"] = ORG_CODEOWNERS;
		const r = await run({
			branch: null,
			repos: one("consumer-repo", { files: withRenderedDependabot(files) }),
		});
		assert.strictEqual(
			wrote(r),
			false,
			`${label}: re-seed of a complete repo wrote`,
		);
		assert.match(rowOf(r)[2], /already seeded/);
	}
	console.log(
		`ok: ${label} — a repo holding every eligible file gets no write`,
	);

	{
		// V19: an empty repository is UNINITIALIZED_NOT_SEEDED, and the run goes on
		// (both seeders share isEmptyRepoError; seed-governance once failed the run).
		const emptyRepo = (status, message) => (github) => {
			const real = github.rest.git.getRef;
			github.rest.git.getRef = async (args) => {
				if (args.repo === "empty-repo")
					throw errorWith(new Error(message), "status", status);
				return real(args);
			};
		};
		let r = await run({
			branch: null,
			repos: [{ name: "empty-repo" }, { name: "plain-repo" }],
			mutateGithub: emptyRepo(409, "Git Repository is empty."),
		});
		assert.match(rowOf(r, "empty-repo")[2], /^UNINITIALIZED_NOT_SEEDED/);
		// Octokit appends the docs URL to GitHub's message; that is still the empty-repo answer.
		r = await run({
			branch: null,
			repos: [{ name: "empty-repo" }, { name: "plain-repo" }],
			mutateGithub: emptyRepo(
				409,
				"Git Repository is empty. - https://docs.github.com/rest/git/refs#get-a-reference",
			),
		});
		assert.match(rowOf(r, "empty-repo")[2], /^UNINITIALIZED_NOT_SEEDED/);
		assert.ok(
			!r.calls.some(
				(c) => c.args && c.args.repo === "empty-repo" && WRITES.has(c.name),
			),
			`${label}: wrote to an empty repo`,
		);
		assert.ok(
			r.calls.some(
				(c) => c.name === "pulls.create" && c.args.repo === "plain-repo",
			),
			`${label}: sweep stopped at the empty repo`,
		);
		assert.deepStrictEqual(
			r.failures,
			[],
			`${label}: an empty repo is not a failure`,
		);
		assert.ok(
			r.warnings.some((w) =>
				/no commits and were NOT seeded: empty-repo/.test(w),
			),
		);
		// The base pin runs first in a dry run too, so a preview reports the same
		// state rather than "would seed" onto a branch that does not exist.
		r = await run({
			branch: null,
			dry: true,
			repos: [{ name: "empty-repo" }],
			mutateGithub: emptyRepo(409, "Git Repository is empty."),
		});
		assert.match(rowOf(r, "empty-repo")[2], /^UNINITIALIZED_NOT_SEEDED/);
		assert.deepStrictEqual(r.failures, []);
		assert.ok(
			!r.names.includes("repos.getContent"),
			`${label}: planned an empty repo`,
		);
		console.log(
			`ok: ${label} — empty repository reported UNINITIALIZED_NOT_SEEDED; sweep continues`,
		);

		// V20: any other 409, or a 403, at the ref stage is a failure, never seeded.
		for (const [status, message] of [
			[409, "Reference update conflict"],
			[403, "Resource not accessible by integration"],
		]) {
			r = await run({
				branch: null,
				repos: [{ name: "empty-repo" }],
				mutateGithub: emptyRepo(status, message),
			});
			assert.match(
				rowOf(r, "empty-repo")[2],
				/^failed:/,
				`${label}: ${status} ${message} must fail`,
			);
			assert.strictEqual(r.failures.length, 1);
			assert.strictEqual(wrote(r), false);
		}
		console.log(
			`ok: ${label} — other 409s and 403s at the ref stage fail; never reported seeded`,
		);
	}
}

/**
 * V22: both seeders replace a managed file (the rendered dependabot.yml, ADR
 * 0019, and the org .github/CODEOWNERS) that differs from the org version,
 * leave every other existing file alone, and honour .l9/no-sync. A root
 * CODEOWNERS no longer stops .github/CODEOWNERS from being seeded or replaced.
 */
const ORG_CODEOWNERS = fs.readFileSync(
	path.join(__dirname, "..", "policies", "CODEOWNERS"),
	"utf8",
);
async function managedRestoreScenarios(run, label) {
	{
		const base = withRenderedDependabot({
			".github/CODEOWNERS": ORG_CODEOWNERS,
			"SECURITY.md": "local\n",
		});
		const want = base[".github/dependabot.yml"];
		const marker = "profile: non_constellation_python\n";
		let r = await run({
			branch: null,
			repos: one("drifted", {
				marker,
				files: {
					...base,
					".github/dependabot.yml": "version: 2\nupdates: []\n",
				},
			}),
		});
		const tree = new Set(
			r.calls
				.find((c) => c.name === "git.createTree")
				.args.tree.map((t) => t.path),
		);
		assert.ok(
			tree.has(".github/dependabot.yml"),
			`${label}: drifted dependabot.yml not restored`,
		);
		assert.ok(
			!tree.has(".github/CODEOWNERS") && !tree.has("SECURITY.md"),
			`${label}: overwrote an unmanaged file`,
		);
		const blobs = r.calls
			.filter((c) => c.name === "git.createBlob")
			.map((c) => c.args.content);
		assert.ok(
			blobs.some(
				(b) => b === want || Buffer.from(b, "base64").toString("utf8") === want,
			),
			`${label}: restore is not the render`,
		);
		const restoreMessage = r.calls.find((c) => c.name === "git.createCommit")
			.args.message;
		assert.match(
			restoreMessage,
			/`\.github\/dependabot\.yml` differs from the current org version/,
			`${label}: Problem names the restore`,
		);
		assert.match(
			restoreMessage,
			/estores 1 managed file\(s\) to the current org version/,
			`${label}: Fix says what was restored`,
		);
		assert.match(
			restoreMessage,
			/opt the repository out of restores with `\.l9\/no-sync`/,
			`${label}: the opt-out is stated`,
		);

		r = await run({
			branch: null,
			repos: one("opted-out", {
				marker,
				files: {
					...base,
					".github/dependabot.yml": "version: 2\nupdates: []\n",
					".l9/no-sync": "",
				},
			}),
		});
		assert.ok(
			!r.calls.some(
				(c) =>
					c.name === "git.createTree" &&
					c.args.tree.some((t) => t.path === ".github/dependabot.yml"),
			),
			`${label}: restored dependabot.yml despite .l9/no-sync`,
		);

		r = await run({
			branch: null,
			repos: one("in-sync", { marker, files: base }),
		});
		assert.ok(
			!r.calls.some(
				(c) =>
					c.name === "git.createTree" &&
					c.args.tree.some((t) => t.path === ".github/dependabot.yml"),
			),
			`${label}: an in-sync managed file was rewritten`,
		);

		// An older .github/CODEOWNERS is replaced with the org version, even
		// beside a root CODEOWNERS; the root file itself is never touched.
		r = await run({
			branch: null,
			repos: one("old-owners", {
				marker,
				files: {
					...base,
					".github/CODEOWNERS": "* @old-owner\n",
					CODEOWNERS: "* @root-owner\n",
				},
			}),
		});
		const ownTree = r.calls.find((c) => c.name === "git.createTree");
		assert.ok(
			ownTree,
			`${label}: an older .github/CODEOWNERS was not replaced`,
		);
		const ownPaths = ownTree.args.tree.map((t) => t.path);
		assert.ok(
			ownPaths.includes(".github/CODEOWNERS"),
			`${label}: the older .github/CODEOWNERS is replaced`,
		);
		assert.ok(
			!ownPaths.includes("CODEOWNERS") && !ownPaths.includes("SECURITY.md"),
			`${label}: root CODEOWNERS / unmanaged files are never written`,
		);
		const ownIdx = ownPaths.indexOf(".github/CODEOWNERS");
		const ownBlob = r.calls.filter((c) => c.name === "git.createBlob")[ownIdx]
			.args.content;
		assert.strictEqual(
			Buffer.from(ownBlob, "base64").toString("utf8"),
			`* @old-owner\n${ORG_CODEOWNERS.replace(/^\n+/, "")}`,
			`${label}: replacement keeps the repository-specific CODEOWNERS line, before the org rows (last match wins)`,
		);
		assert.match(
			r.calls.find((c) => c.name === "git.createCommit").args.message,
			/GitHub reads `\.github\/CODEOWNERS` first/,
			`${label}: the seed says the root CODEOWNERS is shadowed`,
		);
		r = await run({
			branch: null,
			repos: one("old-owners-opted-out", {
				marker,
				files: {
					...base,
					".github/CODEOWNERS": "* @old-owner\n",
					".l9/no-sync": "",
				},
			}),
		});
		assert.ok(
			!r.calls.some(
				(c) =>
					c.name === "git.createTree" &&
					c.args.tree.some((t) => t.path === ".github/CODEOWNERS"),
			),
			`${label}: replaced .github/CODEOWNERS despite .l9/no-sync`,
		);
	}
	// F-411-1: a team lookup that errors is not "the team is absent". The
	// repository gets no managed CODEOWNERS write at all (the org owner is never
	// stripped on a guess), the row names the failure, the run fails, and the
	// other managed file is still restored.
	{
		const base = withRenderedDependabot({
			".github/CODEOWNERS": "* @old-owner\n",
			"SECURITY.md": "local\n",
		});
		const marker = "profile: non_constellation_python\n";
		for (const status of [403, 500]) {
			const r = await run({
				branch: null,
				repos: one(`teams-${status}`, {
					marker,
					teamsError: status,
					files: {
						...base,
						".github/dependabot.yml": "version: 2\nupdates: []\n",
					},
				}),
			});
			const tree = r.calls.find((c) => c.name === "git.createTree");
			const paths = tree ? tree.args.tree.map((t) => t.path) : [];
			assert.ok(
				!paths.includes(".github/CODEOWNERS"),
				`${label}: listTeams ${status} still wrote .github/CODEOWNERS`,
			);
			assert.ok(
				!r.calls.some(
					(c) =>
						c.name === "git.createBlob" &&
						/@Quantum-L9\/platform|@old-owner/.test(
							Buffer.from(c.args.content, "base64").toString("utf8"),
						),
				),
				`${label}: listTeams ${status} still built a CODEOWNERS blob`,
			);
			assert.ok(
				paths.includes(".github/dependabot.yml"),
				`${label}: listTeams ${status} stopped the other managed restore`,
			);
			assert.ok(
				r.rows.some(
					(row) =>
						row[0] === `teams-${status}` &&
						/TEAM_LOOKUP_FAILED: @Quantum-L9\/platform lookup failed \(\d{3} HTTP \d{3}\)/.test(
							row[2],
						),
				),
				`${label}: listTeams ${status} is not a named failure row`,
			);
			assert.ok(
				r.failures.length > 0,
				`${label}: listTeams ${status} did not fail the run`,
			);
		}

		// A complete listing without the team is a genuine negative: the team is
		// omitted, the remaining owner kept, the repository line kept, and the
		// run fails on the unresolved owner.
		const r = await run({
			branch: null,
			repos: one("teams-absent", {
				marker,
				teams: [{ slug: "other", permission: "push" }],
				files: base,
			}),
		});
		const tree = r.calls.find((c) => c.name === "git.createTree");
		const idx = tree.args.tree.map((t) => t.path).indexOf(".github/CODEOWNERS");
		assert.ok(idx >= 0, `${label}: an absent team still restores CODEOWNERS`);
		const text = Buffer.from(
			r.calls.filter((c) => c.name === "git.createBlob")[idx].args.content,
			"base64",
		).toString("utf8");
		const rules = text
			.split("\n")
			.filter((l) => l.trim() && !l.startsWith("#"));
		assert.ok(!rules.some((l) => /@Quantum-L9\/platform(\s|$)/.test(l)));
		assert.ok(rules.includes("* @old-owner"));
		assert.ok(rules.some((l) => /^\/\.github\/\s+@cryptoxdog$/.test(l)));
		assert.ok(
			r.rows.some((row) =>
				/UNRESOLVED_OWNER: @Quantum-L9\/platform/.test(row[2]),
			),
		);
		assert.ok(r.failures.length > 0);

		// F-420-1: an opted-out repository keeps its CODEOWNERS, so neither an
		// absent team nor a failed lookup fails it: nothing is written.
		for (const variant of [
			{ name: "kept-absent", teams: [{ slug: "other", permission: "push" }] },
			{ name: "kept-403", teamsError: 403 },
		]) {
			const { name, ...teamOpts } = variant;
			const k = await run({
				branch: null,
				repos: one(name, {
					marker,
					...teamOpts,
					files: { ...base, ".l9/no-sync": "" },
				}),
			});
			assert.ok(
				!k.calls.some(
					(c) =>
						c.name === "git.createTree" &&
						c.args.tree.some((t) => t.path === ".github/CODEOWNERS"),
				),
				`${label}: ${name} wrote .github/CODEOWNERS despite .l9/no-sync`,
			);
			assert.ok(
				!k.rows.some((row) =>
					/UNRESOLVED_OWNER|TEAM_LOOKUP_FAILED/.test(row[2]),
				),
				`${label}: ${name} reported an owner failure for a kept CODEOWNERS`,
			);
			assert.strictEqual(
				k.failures.length,
				0,
				`${label}: ${name} failed the run for a kept CODEOWNERS`,
			);
		}
	}
	console.log(
		`ok: ${label} — managed dependabot.yml / CODEOWNERS replaced with the org version; unmanaged files and .l9/no-sync respected; a failed team lookup writes no CODEOWNERS and fails the repository`,
	);
}

(async () => {
	for (const wf of WORKFLOWS) {
		const run = makeRunner(wf);
		const SEED = wf.seedSubject;
		const seedCommit = {
			message: SEED,
			committer: SEEDER_LOGIN,
			verified: true,
		};
		const label = path.basename(wf.file);

		// 1. The incident: remediation commits stacked on the seed commit.
		let r = await run({
			branch: {
				sha: "branch-sha",
				aheadBy: 2,
				commits: [
					seedCommit,
					{
						message:
							"fix(governance): make the seeded templates safe to run here",
						committer: "human-dev",
						verified: true,
					},
				],
			},
		});
		assert.strictEqual(
			r.mutated,
			false,
			`${label}: rewrote a branch carrying remediation commits`,
		);
		assert.deepStrictEqual(
			r.failures,
			[],
			`${label}: leaving a branch alone is not a failure`,
		);
		console.log(
			`ok: ${label} — branch carrying non-seeder commits is left alone`,
		);

		// 2. An open seed PR is work in flight — skip before any git read/write.
		r = await run({
			branch: { sha: "branch-sha", aheadBy: 1, commits: [seedCommit] },
			openPRs: [42],
		});
		assert.strictEqual(
			r.mutated,
			false,
			`${label}: wrote to a repo with an open seed PR`,
		);
		assert.ok(
			!r.names.some((n) => n.startsWith("request ")),
			`${label}: open PR must short-circuit before the compare call`,
		);
		console.log(`ok: ${label} — repo with an open seed PR is skipped`);

		// 3. Fresh repo: create the branch, never rewrite one.
		r = await run({ branch: null });
		assert.ok(
			r.names.includes("git.createRef"),
			`${label}: fresh repo must get a seed branch`,
		);
		assert.ok(
			!r.names.includes("graphql.updateRefs"),
			`${label}: fresh repo must not rewrite a ref`,
		);
		assert.ok(
			r.names.includes("pulls.create"),
			`${label}: fresh repo must get a seed PR`,
		);
		console.log(
			`ok: ${label} — fresh repo is seeded with a created ref and a PR`,
		);

		// 4. Pristine seeder branch with no open PR: refresh is allowed, and the
		//    ref move is a compare-and-swap pinned to the sha the verdict saw.
		r = await run({
			branch: { sha: "branch-sha", aheadBy: 1, commits: [seedCommit] },
		});
		const update = r.calls.find((c) => c.name === "graphql.updateRefs");
		assert.ok(update, `${label}: pristine seeder branch should be refreshable`);
		assert.strictEqual(
			update.args.beforeOid,
			"branch-sha",
			`${label}: CAS must pin the verdict sha`,
		);
		assert.strictEqual(
			update.args.afterOid,
			"new-commit-sha",
			`${label}: CAS must move to the new seed commit`,
		);
		console.log(
			`ok: ${label} — pristine seeder branch is refreshed via compare-and-swap`,
		);

		// 4b. Seed-subject commit with foreign or unverified provenance: left alone.
		for (const tampered of [
			{ message: SEED, committer: "mallory", verified: true },
			{ message: SEED, committer: SEEDER_LOGIN, verified: false },
		]) {
			r = await run({
				branch: { sha: "branch-sha", aheadBy: 1, commits: [tampered] },
			});
			assert.strictEqual(
				r.mutated,
				false,
				`${label}: rewrote a branch whose seed-subject commit has foreign provenance`,
			);
		}
		console.log(
			`ok: ${label} — seed-subject commit with foreign provenance is left alone`,
		);

		// 5. Compare-and-swap: the branch moves between the verdict and the ref write.
		r = await run({
			branch: { sha: "branch-sha", aheadBy: 1, commits: [seedCommit] },
			mutateGithub: (github, state) => {
				const BRANCH = wf.branch;
				const realGetRef = github.rest.git.getRef;
				let seen = 0;
				github.rest.git.getRef = async (args) => {
					const res = await realGetRef(args);
					if (args.ref === `heads/${BRANCH}` && seen++ === 0) {
						// Someone pushes right after the verdict read.
						state.sha = "someone-else-pushed";
					}
					return res;
				};
			},
		});
		assert.ok(
			!r.names.includes("graphql.updateRefs"),
			`${label}: a branch that moved mid-run must not be overwritten`,
		);
		assert.ok(
			r.names.includes("graphql.updateRefs.rejected"),
			`${label}: the guarded move must be attempted and rejected server-side`,
		);
		assert.strictEqual(
			r.state.sha,
			"someone-else-pushed",
			`${label}: the moved ref must be untouched`,
		);
		// Cursor-Governance #893: a seed commit was built but the branch could
		// not be moved onto it, so this run seeded nothing for the repo. That is
		// a failure with a named reason, never a quiet summary row.
		const notMoved = r.rows.find((row) => row[0] === "consumer-repo");
		assert.match(
			notMoved?.[2] || "",
			/^SEED_BRANCH_NOT_MOVED: branch .* moved during the run/,
			`${label}: a rejected move must be reported as SEED_BRANCH_NOT_MOVED`,
		);
		assert.strictEqual(
			r.failures.length,
			1,
			`${label}: a rejected move must fail the run, not skip silently`,
		);
		console.log(
			`ok: ${label} — branch that moves mid-run is left alone and fails the run (SEED_BRANCH_NOT_MOVED)`,
		);

		// 6. Dry run never writes.
		r = await run({ branch: null, dry: true });
		assert.strictEqual(r.mutated, false, `${label}: dry run must not write`);
		console.log(`ok: ${label} — dry run performs no writes`);

		// ── Repo-class policy: both seeders classify every target the same way ──
		// marker > override > default; a malformed explicit marker is skipped and
		// reported; FORBID destinations are never written; INHERIT destinations
		// are never copied. Proven on the written blobs (seed) and on the
		// reported rows (dry run), so neither mode can emit a forbidden path.
		const blobPaths = (res) =>
			res.calls
				.filter((c) => c.name === "git.createTree")
				.flatMap((c) => c.args.tree.map((t) => t.path))
				.sort();
		const rowFor = (res, name) => res.rows.find((row) => row[0] === name);
		const FORBIDDEN_FOR_GOVERNED = [
			".github/workflows/governance.yml",
			".github/workflows/l9-analysis.yml",
			".github/workflows/l9-lint-test.yml",
			".github/workflows/on-org-update.yml",
		];
		const INHERITED_BY_DEFAULT = [
			"CODE_OF_CONDUCT.md",
			"CONTRIBUTING.md",
			"SUPPORT.md",
			".github/FUNDING.yml",
			".github/VULNERABILITY_REPORT.yml",
		];
		const classRepos = [
			{ name: "plain-repo" },
			{
				name: "ncp-repo",
				marker:
					"schema: l9.org-birth-profile-marker/v1\nprofile: non_constellation_python\n",
			},
			{ name: "self-repo", marker: "profile: self_governed\n" },
			{ name: "typo-repo", marker: "profile: non_constelation_python\n" },
			{ name: "l9-ci-core" }, // no marker; classified by the org override
		];

		// 7. Seed mode: the blobs written per repo are exactly the class payload.
		r = await run({ branch: null, repos: classRepos });
		const treesByRepo = {};
		for (const c of r.calls) {
			if (c.name === "git.createTree") {
				treesByRepo[c.args.repo] = c.args.tree.map((t) => t.path).sort();
			}
		}
		assert.ok(
			treesByRepo["plain-repo"],
			`${label}: default-class repo must be seeded`,
		);
		assert.ok(
			treesByRepo["plain-repo"].includes(".github/workflows/governance.yml"),
		);
		assert.ok(treesByRepo["plain-repo"].includes("SECURITY.md"));
		assert.ok(
			treesByRepo["plain-repo"].includes(
				".github/PULL_REQUEST_TEMPLATE/release.md",
			),
		);
		for (const inherited of INHERITED_BY_DEFAULT) {
			assert.ok(
				!treesByRepo["plain-repo"].includes(inherited),
				`${label}: default must not copy ${inherited}`,
			);
		}
		assert.deepStrictEqual(
			treesByRepo["ncp-repo"],
			[
				".coderabbit.yaml",
				".github/CODEOWNERS",
				".github/dependabot.yml",
				".github/labels.yml",
				"SECURITY.md",
			],
			`${label}: non_constellation_python must receive exactly its class payload`,
		);
		for (const denied of FORBIDDEN_FOR_GOVERNED) {
			assert.ok(
				!treesByRepo["ncp-repo"].includes(denied),
				`${label}: wrote forbidden ${denied} to ncp-repo`,
			);
		}
		assert.deepStrictEqual(
			treesByRepo["self-repo"],
			[".github/CODEOWNERS"],
			`${label}: self_governed gets only the org CODEOWNERS`,
		);
		assert.deepStrictEqual(
			treesByRepo["l9-ci-core"],
			[".github/CODEOWNERS"],
			`${label}: override-classified self_governed repo gets only the org CODEOWNERS`,
		);
		assert.strictEqual(
			treesByRepo["typo-repo"],
			undefined,
			`${label}: malformed marker must not be seeded`,
		);
		assert.match(
			rowFor(r, "typo-repo")[2],
			/skipped: .*unknown class non_constelation_python/,
			`${label}: malformed marker is reported`,
		);
		assert.strictEqual(rowFor(r, "typo-repo")[1], "unresolved");
		assert.match(
			rowFor(r, "self-repo")[2],
			/PR #\d+ \((1 file\(s\)|1 added, 0 restored)\)/,
		);
		assert.strictEqual(rowFor(r, "ncp-repo")[1], "non_constellation_python");
		assert.strictEqual(rowFor(r, "plain-repo")[1], "default");
		assert.deepStrictEqual(
			r.failures,
			[],
			`${label}: class skips are not run failures`,
		);
		assert.ok(
			r.warnings.some((w) => /typo-repo/.test(w)),
			`${label}: unresolved marker must raise a warning`,
		);
		console.log(
			`ok: ${label} — seed mode writes exactly each class's payload; forbidden paths never, malformed markers skipped`,
		);

		// 8. Dry run: the reported preview carries the same class decision.
		r = await run({ branch: null, dry: true, repos: classRepos });
		assert.strictEqual(
			r.mutated,
			false,
			`${label}: dry run with classes must not write`,
		);
		assert.strictEqual(blobPaths(r).length, 0);
		const ncpPreview = rowFor(r, "ncp-repo")[2];
		assert.match(
			ncpPreview,
			/would seed 5/,
			`${label}: ncp dry run previews 5 files (got ${ncpPreview})`,
		);
		for (const denied of FORBIDDEN_FOR_GOVERNED) {
			assert.ok(
				!ncpPreview.includes(denied),
				`${label}: dry-run preview names forbidden ${denied}`,
			);
		}
		assert.match(
			rowFor(r, "self-repo")[2],
			/would seed 1( file\(s\))?: \.github\/CODEOWNERS/,
		);
		assert.match(rowFor(r, "typo-repo")[2], /skipped: .*unknown class/);
		assert.match(rowFor(r, "plain-repo")[2], /would seed 14/);
		console.log(
			`ok: ${label} — dry run previews the class payload and never a forbidden path`,
		);

		// 9. An explicit category the class forbids skips the repo with the class
		//    and path named, writes nothing, and the run still succeeds. Only the
		//    dispatch seeder takes an explicit category list.
		if (wf.explicitCategoriesEnv) {
			r = await run({
				branch: null,
				repos: classRepos,
				envExtra: wf.explicitCategoriesEnv("governance"),
			});
			const forbidRow = rowFor(r, "ncp-repo");
			assert.match(
				forbidRow[2],
				/class forbids requested category/,
				`${label}: explicit forbidden category must be a reported skip`,
			);
			assert.match(forbidRow[2], /governance\.yml/);
			assert.strictEqual(forbidRow[1], "non_constellation_python");
			assert.ok(
				!r.calls.some(
					(c) => c.name === "git.createTree" && c.args.repo === "ncp-repo",
				),
				`${label}: wrote to a repo whose class forbids the request`,
			);
			assert.ok(
				!r.calls.some(
					(c) => c.name === "git.createTree" && c.args.repo === "self-repo",
				),
			);
			assert.ok(
				r.calls.some(
					(c) => c.name === "git.createTree" && c.args.repo === "plain-repo",
				),
				`${label}: default class still receives the explicit category`,
			);
			assert.deepStrictEqual(r.failures, []);
			assert.ok(r.warnings.some((w) => /forbids a requested category/.test(w)));
			// Same request, dry run: the same skip, still nothing written.
			r = await run({
				branch: null,
				dry: true,
				repos: classRepos,
				envExtra: wf.explicitCategoriesEnv("governance"),
			});
			assert.match(
				rowFor(r, "ncp-repo")[2],
				/class forbids requested category/,
			);
			assert.strictEqual(r.mutated, false);
			// An explicit category the class inherits drops out, never copies.
			r = await run({
				branch: null,
				repos: classRepos,
				envExtra: wf.explicitCategoriesEnv("community-health,pr-templates"),
			});
			const ncpTree = r.calls.find(
				(c) => c.name === "git.createTree" && c.args.repo === "ncp-repo",
			);
			assert.deepStrictEqual(
				ncpTree.args.tree.map((t) => t.path),
				["SECURITY.md"],
				`${label}: inherited PR templates must drop for ncp`,
			);
			assert.ok(
				!r.calls.some(
					(c) => c.name === "git.createTree" && c.args.repo === "self-repo",
				),
				`${label}: self_governed inherits SECURITY.md and templates`,
			);
			console.log(
				`ok: ${label} — explicit categories pass through the class: FORBID skips with reason, INHERIT drops`,
			);
		}

		await failClosedScenarios(wf, run, label);
		await dependabotSeedScenarios(run, label);
		await managedRestoreScenarios(run, label);

		// extra_targets (repositories outside the org): one GH_TOKEN cannot read
		// is a named failure row, never silently dropped, and the org still seeds.
		if (wf.extraTargetsEnv) {
			const r = await run({ branch: null, envExtra: wf.extraTargetsEnv });
			const extraRow = r.rows.find((row) => row[0] === "cryptoxdog/IB-Odoo_19");
			assert.ok(
				extraRow,
				`${label}: extra target cryptoxdog/IB-Odoo_19 not reported`,
			);
			assert.match(
				extraRow[2],
				/failed: extra target unreadable with GH_TOKEN \(404\)/,
				`${label}: unreadable extra target is a failure row`,
			);
			assert.ok(
				r.calls.some(
					(c) => c.name === "repos.get" || c.name === "git.createTree",
				),
				`${label}: the run still proceeds`,
			);
			console.log(
				`ok: ${label} — an unreadable extra target is a named failure row`,
			);

			// Audit F-411-1: a readable extra target outside the org. An org team
			// can never hold access there, so the team listing answers [] or 404;
			// either way the platform team is omitted as the declared outside-org
			// disposition and the run is not failed on that repository's account.
			for (const [tag, teamFixture] of [
				["empty-listing", { teams: [] }],
				["listing-404", { teamsError: 404 }],
			]) {
				const ext = await run({
					branch: null,
					repos: [],
					envExtra: wf.extraTargetsEnv,
					extraRepos: [
						{
							owner: "cryptoxdog",
							name: "IB-Odoo_19",
							marker: "profile: non_constellation_python\n",
							files: withRenderedDependabot({ "SECURITY.md": "local\n" }),
							...teamFixture,
						},
					],
				});
				const extRows = ext.rows.filter((row) => row[0] === "IB-Odoo_19");
				assert.ok(extRows.length, `${label} ${tag}: extra target not seeded`);
				assert.ok(
					!extRows.some((row) =>
						/UNRESOLVED_OWNER|TEAM_LOOKUP_FAILED|failed/.test(row[2]),
					),
					`${label} ${tag}: outside-org target failed: ${JSON.stringify(extRows)}`,
				);
				assert.deepStrictEqual(
					ext.failures,
					[],
					`${label} ${tag}: the run failed on the outside-org target`,
				);
				assert.ok(
					!ext.names.includes("repos.listTeams"),
					`${label} ${tag}: the team listing is not consulted outside the org`,
				);
				const blob = ext.calls
					.filter((c) => c.name === "git.createBlob")
					.map((c) => Buffer.from(c.args.content, "base64").toString("utf8"))
					.find((t) => t.includes("# Managed by Quantum-L9/.github"));
				assert.ok(blob, `${label} ${tag}: managed CODEOWNERS not written`);
				const rules = blob
					.split("\n")
					.filter((l) => l.trim() && !l.trim().startsWith("#"));
				assert.ok(
					!rules.some((l) => /@Quantum-L9\/platform(\s|$)/i.test(l)),
					`${label} ${tag}: the org team was seeded outside the org`,
				);
				assert.ok(
					rules.length && rules.every((l) => l.includes("@cryptoxdog")),
					`${label} ${tag}: an org row lost its remaining owner`,
				);
			}
			console.log(
				`ok: ${label} — an outside-org extra target seeds CODEOWNERS without the org team and does not fail the run`,
			);
		}
	}
})().catch((e) => {
	console.error(e);
	process.exit(1);
});
