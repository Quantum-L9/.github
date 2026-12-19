"use strict";

/**
 * Asserts the default seed payload MATERIALIZES exactly the repository-local
 * surfaces and omits every INHERIT, REMOTE APPLY, and FORBID dest
 * (docs/REPO_BIRTH_PROFILES.md).
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-build-seed-payload.js
 */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const {
	buildSeedPayload,
	mergeManagedCodeowners,
	lookupPlatformTeam,
	outsidePlatformOrg,
	decideManagedCodeowners,
	codeownersKept,
	planConsumerSeed,
	classSeedPaths,
	parseCategories,
	selectSeedWrites,
	MANAGED_SEED_PATHS,
	DEFAULT_CATEGORIES,
	OPT_IN_CATEGORIES,
	PYTHON_LINT_DEST,
	RETIRED_CATEGORIES,
	ISSUE_TEMPLATES_MATERIALIZED,
} = require("./build-seed-payload.js");
const { loadRepoClasses, resolveProfile } = require("./repo-class-profile.js");
const { shapeFromRoot } = require("./render-dependabot.js");

// Sets one named property on an Error. Explicit assignment, not Object.assign:
// Core's Semgrep gate (prototype-pollution) flags every two-argument call.
const errorWith = (err, key, value) => {
	err[key] = value;
	return err;
};

// Explicit comparator: a default `.sort()` compares by string conversion,
// which is an implicit ordering rule one refactor away from being wrong.
const byName = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

const root = path.resolve(__dirname, "..");
const origCwd = process.cwd();
process.chdir(root);

// dependabot.yml is rendered per repository root (ADR 0019). A root with no
// Python or pre-commit files renders github-actions only.
const ACTIONS_ONLY = shapeFromRoot({ names: [] });

try {
	// RETIRED: still parses as a name, but building it fails closed and 'all'
	// never includes it. See RETIRED_CATEGORIES in build-seed-payload.js.
	assert.deepStrictEqual(parseCategories("all"), [...DEFAULT_CATEGORIES]);
	assert.ok(!parseCategories("all").includes("labels"));
	assert.ok(!parseCategories("all").includes("on-org-update"));
	assert.ok(OPT_IN_CATEGORIES.includes("labels"));
	assert.ok(RETIRED_CATEGORIES.includes("on-org-update"));
	assert.ok(RETIRED_CATEGORIES.includes("l9-ci-pack"));
	assert.throws(
		() => buildSeedPayload({ fs, categories: ["on-org-update"] }),
		/RETIRED/,
		"the receiver for the retired copier must fail closed too",
	);
	assert.throws(
		() => buildSeedPayload({ fs, categories: ["l9-ci-pack"] }),
		/RETIRED/,
		"the retired CI pack must fail closed too",
	);
	assert.deepStrictEqual(parseCategories("labels"), ["labels"]);

	const defaultPayload = buildSeedPayload({
		fs,
		categories: "all",
		repoShape: ACTIONS_ONLY,
	});

	// MATERIALIZE: every dest a default consumer must carry as local bytes.
	for (const dest of [
		"SECURITY.md",
		".github/CODEOWNERS",
		".github/dependabot.yml",
		".github/workflows/governance.yml",
		".github/ISSUE_TEMPLATE/1-bug.yml",
		".github/ISSUE_TEMPLATE/2-feature.yml",
		".github/pull_request_template.md",
		".github/PULL_REQUEST_TEMPLATE/release.md",
	]) {
		assert.ok(
			dest in defaultPayload,
			`default payload must materialize ${dest}`,
		);
	}

	// Never in the payload: INHERIT surfaces GitHub serves org-wide, REMOTE APPLY
	// state, retired CI, the deleted infra template, and LICENSE.
	for (const dest of [
		"LICENSE",
		"CODE_OF_CONDUCT.md",
		"CONTRIBUTING.md",
		"SUPPORT.md",
		".github/FUNDING.yml",
		".github/VULNERABILITY_REPORT.yml",
		".github/PULL_REQUEST_TEMPLATE/infra.md",
		".github/labels.yml",
		".github/workflows/on-org-update.yml",
		".github/workflows/l9-lint-test.yml",
		".github/ISSUE_TEMPLATE/bug_report.yml",
		".github/ISSUE_TEMPLATE/feature_request.yml",
		".github/ISSUE_TEMPLATE/seed-ci-failure.yml",
		PYTHON_LINT_DEST,
	]) {
		assert.ok(!(dest in defaultPayload), `default payload must omit ${dest}`);
	}

	// community-health is SECURITY.md alone: the one file with consumer-specific
	// routing. The passive surfaces are INHERIT and never copied.
	const communityHealth = buildSeedPayload({
		fs,
		categories: ["community-health"],
	});
	assert.deepStrictEqual(Object.keys(communityHealth), ["SECURITY.md"]);

	// pr-templates materializes the human template and the release template,
	// by name. The deleted infra template must never reappear via a directory
	// copy.
	const prTemplates = buildSeedPayload({ fs, categories: ["pr-templates"] });
	assert.deepStrictEqual(Object.keys(prTemplates).sort(byName), [
		".github/PULL_REQUEST_TEMPLATE/release.md",
		".github/pull_request_template.md",
	]);
	assert.match(
		prTemplates[".github/PULL_REQUEST_TEMPLATE/release.md"],
		/^## Release/,
	);
	assert.ok(
		!fs.existsSync(".github/PULL_REQUEST_TEMPLATE/infra.md"),
		"the infra PR template is deleted, not merely unseeded",
	);

	// `.github/workflows/l9-lint-test.yml` was the pack's Python lint caller. It
	// is FORBID in both governed repo classes and is no longer seeded by anything,
	// so the default payload must omit it at every hasPython setting.
	assert.ok(
		!(
			PYTHON_LINT_DEST in
			buildSeedPayload({
				fs,
				categories: "all",
				repoShape: ACTIONS_ONLY,
				hasPython: true,
			})
		),
		"the retired Python lint caller must not be seeded, even for a Python repo",
	);
	const security = buildSeedPayload({
		fs,
		categories: ["community-health"],
		repository: "Quantum-L9/example",
	})["SECURITY.md"];
	// Anchored to the exact generated line, so no other host or path can satisfy it.
	assert.match(
		security,
		/^Report privately via \[this repository's Security Advisory form\]\(https:\/\/github\.com\/Quantum-L9\/example\/security\/advisories\/new\)\.$/m,
	);
	assert.doesNotMatch(
		security,
		/Quantum-L9\/\.github\/security\/advisories\/new/,
	);

	const cfg = buildSeedPayload({
		fs,
		categories: ["issue-templates"],
		repository: "Quantum-L9/example",
	})[".github/ISSUE_TEMPLATE/config.yml"];
	assert.match(
		cfg,
		/^\s+url: https:\/\/github\.com\/Quantum-L9\/example\/security\/advisories\/new$/m,
	);

	// The default payload's dependabot.yml is the github-actions-only golden,
	// byte for byte; ops/test-render-dependabot.js covers every other shape.
	const dependabot = defaultPayload[".github/dependabot.yml"];
	assert.strictEqual(
		dependabot,
		fs.readFileSync(
			"ops/fixtures/dependabot/actions-only/expected.yml",
			"utf8",
		),
	);
	assert.match(dependabot, /open-pull-requests-limit: 2/);
	assert.doesNotMatch(dependabot, /package-ecosystem: (pip|uv|pre-commit)/);
	assert.doesNotMatch(dependabot, /labels:/);
	// No shape, no render: never a silent github-actions-only default.
	for (const repoShape of [undefined, null]) {
		assert.throws(
			() => buildSeedPayload({ fs, categories: ["dependabot"], repoShape }),
			/seed category dependabot requires repoShape/,
		);
	}
	assert.throws(
		() => buildSeedPayload({ fs, categories: "all" }),
		/requires repoShape/,
	);
	// A category set without dependabot needs no shape.
	assert.doesNotThrow(() =>
		buildSeedPayload({ fs, categories: ["codeowners"] }),
	);

	const codeowners = defaultPayload[".github/CODEOWNERS"];
	assert.doesNotMatch(codeowners, /^\*\s+@Quantum-L9\/platform\s*$/m);
	assert.match(codeowners, /\/\.github\//);
	assert.match(codeowners, /SECURITY\.md/);

	const caller = defaultPayload[".github/workflows/governance.yml"];
	assert.match(
		caller,
		/permissions:\n\s+contents: read\n\s+pull-requests: write/,
	);
	assert.match(caller, /permissions:\n\s+contents: read\n\s+issues: write/);
	assert.doesNotMatch(caller, /^\s+secrets:\s*inherit\s*$/m);

	assert.ok(!defaultPayload[".github/PULL_REQUEST_TEMPLATE/agent.md"]);
	assert.ok(!defaultPayload[".github/ISSUE_TEMPLATE/EXAMPLE.md"]);
	assert.ok(defaultPayload[".github/pull_request_template.md"]);
	assert.ok(defaultPayload[".github/ISSUE_TEMPLATE/1-bug.yml"]);
	assert.ok(defaultPayload[".github/ISSUE_TEMPLATE/2-feature.yml"]);

	// An existing file is left alone. Canonical CI is l9-ci-core
	// `.github/workflows/org-ci.yml`, not a file this seeder writes.
	const ciCaller = ".github/workflows/l9-lint-test-node.yml";
	const keptPlan = selectSeedWrites(
		{
			[ciCaller]: "name: copied caller\n",
			"biome.json": '{"$schema":"pack"}\n',
		},
		{
			[ciCaller]: "name: already there\n",
			"biome.json": '{"$schema":"other"}',
		},
	);
	assert.deepStrictEqual(keptPlan.writes, []);
	assert.deepStrictEqual(keptPlan.replaced, []);
	assert.deepStrictEqual(keptPlan.kept, [ciCaller, "biome.json"]);
	const missingPlan = selectSeedWrites(
		{ "README.md": "x" },
		{ "README.md": null },
	);
	assert.deepStrictEqual(missingPlan.writes, ["README.md"]);

	// Managed: CODEOWNERS (org bytes) and the rendered dependabot.yml (ADR 0019)
	// are replaced when they differ; an equal one is kept; other files stay
	// missing-only even when they differ.
	const DEP = ".github/dependabot.yml";
	const OWN = ".github/CODEOWNERS";
	assert.deepStrictEqual(MANAGED_SEED_PATHS, [OWN, DEP]);
	const ownDrift = selectSeedWrites(
		{ [OWN]: "org owners\n", "SECURITY.md": "org\n" },
		{ [OWN]: "* @old-owner\n", "SECURITY.md": "local\n" },
		{ managed: MANAGED_SEED_PATHS },
	);
	assert.deepStrictEqual(
		ownDrift,
		{ writes: [OWN], replaced: [OWN], kept: ["SECURITY.md"] },
		"an older .github/CODEOWNERS is replaced with the org version",
	);
	const drift = selectSeedWrites(
		{ [DEP]: "rendered\n", "SECURITY.md": "org\n" },
		{ [DEP]: "hand-written\n", "SECURITY.md": "local\n" },
		{ managed: MANAGED_SEED_PATHS },
	);
	assert.deepStrictEqual(drift, {
		writes: [DEP],
		replaced: [DEP],
		kept: ["SECURITY.md"],
	});
	const equal = selectSeedWrites(
		{ [DEP]: "rendered\n" },
		{ [DEP]: "rendered\n" },
		{ managed: MANAGED_SEED_PATHS },
	);
	assert.deepStrictEqual(equal, { writes: [], replaced: [], kept: [DEP] });
	const unmanaged = selectSeedWrites(
		{ [DEP]: "rendered\n" },
		{ [DEP]: "hand-written\n" },
	);
	assert.deepStrictEqual(
		unmanaged.replaced,
		[],
		"without managed paths the planner stays missing-only",
	);
	assert.throws(
		() =>
			selectSeedWrites(
				{ [DEP]: "rendered\n" },
				{ [DEP]: true },
				{ managed: MANAGED_SEED_PATHS },
			),
		/current text is required/,
	);
	assert.ok(
		!(".vscode/extensions.json" in defaultPayload),
		"editor recommendations are no longer seeded into consumer repositories",
	);

	// ── Required sources (G1): a named source that is gone fails the build ────
	// An fs view over this checkout that hides some paths and adds others, so
	// the real fixtures are never touched.
	const enoent = (p) =>
		errorWith(new Error(`ENOENT: no such file, open '${p}'`), "code", "ENOENT");
	const fsWith = ({ hide = [], add = {} } = {}) => ({
		...fs,
		existsSync: (p) => p in add || (!hide.includes(p) && fs.existsSync(p)),
		statSync: (p) => (p in add ? { isFile: () => true } : fs.statSync(p)),
		readFileSync: (p, enc) => {
			if (p in add) return add[p];
			if (hide.includes(p)) throw enoent(p);
			return fs.readFileSync(p, enc);
		},
		readdirSync: (p) => {
			const extra = Object.keys(add)
				.filter((a) => a.startsWith(`${p}/`))
				.map((a) => a.slice(p.length + 1));
			return [
				...fs.readdirSync(p).filter((n) => !hide.includes(`${p}/${n}`)),
				...extra,
			];
		},
	});

	// V01: the named release template is missing.
	assert.throws(
		() =>
			buildSeedPayload({
				fs: fsWith({ hide: [".github/PULL_REQUEST_TEMPLATE/release.md"] }),
				categories: "all",
				repoShape: ACTIONS_ONLY,
			}),
		/seed source \.github\/PULL_REQUEST_TEMPLATE\/release\.md is missing/,
		"a missing named PR template must fail the build, not shrink the payload",
	);
	// Every activated category's sources are required, not only templates.
	for (const [cat, src] of [
		["codeowners", "policies/CODEOWNERS"],
		["dependabot", "policies/dependabot/header.yml.tpl"],
		["dependabot", "policies/dependabot/base-actions.yml.tpl"],
		["dependabot", "policies/dependabot/core-owned-tools.source.json"],
		["dependabot", "policies/vendor/l9-ci-core/core-owned-tools.json"],
		["governance", "policies/governance-caller.yml"],
		["community-health", "SECURITY.md"],
		["labels", ".github/labels.yml"],
	]) {
		assert.throws(
			() =>
				buildSeedPayload({
					fs: fsWith({ hide: [src] }),
					categories: [cat],
					repoShape: ACTIONS_ONLY,
				}),
			(err) => err.message.includes(`seed source ${src} is missing`),
			`${cat}: a missing source must throw`,
		);
	}
	// A category not requested does not need its source.
	assert.doesNotThrow(() =>
		buildSeedPayload({
			fs: fsWith({ hide: [".github/labels.yml"] }),
			categories: "all",
			repoShape: ACTIONS_ONLY,
		}),
	);

	// V02: a required issue form is missing → throws; an unnamed new form is
	// never swept into the payload.
	assert.throws(
		() =>
			buildSeedPayload({
				fs: fsWith({ hide: [".github/ISSUE_TEMPLATE/3-task.yml"] }),
				categories: ["issue-templates"],
			}),
		/seed source \.github\/ISSUE_TEMPLATE\/3-task\.yml is missing/,
	);
	const withNewForm = buildSeedPayload({
		fs: fsWith({ add: { ".github/ISSUE_TEMPLATE/9-new.yml": "name: new\n" } }),
		categories: ["issue-templates"],
	});
	assert.ok(
		!(".github/ISSUE_TEMPLATE/9-new.yml" in withNewForm),
		"an unnamed issue form must not be distributed",
	);
	assert.deepStrictEqual(
		Object.keys(withNewForm).sort(byName),
		[...ISSUE_TEMPLATES_MATERIALIZED].sort(byName),
	);
	assert.strictEqual(ISSUE_TEMPLATES_MATERIALIZED.length, 7);

	// Exact class payload sizes (14 / 5 / 1: self_governed carries only CODEOWNERS).
	const classes = loadRepoClasses(fs);
	const sizes = Object.fromEntries(
		["default", "non_constellation_python", "self_governed"].map((c) => [
			c,
			Object.keys(
				buildSeedPayload({
					fs,
					profile: resolveProfile(classes, c),
					repoShape: ACTIONS_ONLY,
				}),
			).length,
		]),
	);
	assert.deepStrictEqual(sizes, {
		default: 14,
		non_constellation_python: 5,
		self_governed: 1,
	});

	// classSeedPaths: every path a class may seed, independent of the run's
	// subset and of the root shape (the branch gate's unsigned-commit proof).
	for (const c of ["default", "non_constellation_python", "self_governed"]) {
		const profile = resolveProfile(classes, c);
		const full = Object.keys(
			buildSeedPayload({ fs, profile, repoShape: ACTIONS_ONLY }),
		).sort(byName);
		assert.deepStrictEqual(
			classSeedPaths({ fs, profile }),
			full,
			`${c}: class seed paths equal the full class payload`,
		);
	}
	{
		const profile = resolveProfile(classes, "default");
		const narrow = Object.keys(
			buildSeedPayload({ fs, profile, categories: ["codeowners"] }),
		);
		const all = classSeedPaths({ fs, profile });
		assert.ok(
			narrow.every((p) => all.includes(p)) && all.length > narrow.length,
			"a narrower explicit run must still allow the paths a broader run seeded",
		);
		assert.ok(
			all.includes(".github/CODEOWNERS"),
			"CODEOWNERS is a seed path of the default class",
		);
		assert.throws(() => classSeedPaths({ fs }), TypeError);
	}

	// V21: every eligible file already present → nothing to write.
	const present = Object.fromEntries(
		Object.keys(defaultPayload).map((p) => [p, true]),
	);
	assert.deepStrictEqual(selectSeedWrites(defaultPayload, present).writes, []);

	// V24: an explicit category the class forbids throws, naming class and path.
	assert.throws(
		() =>
			buildSeedPayload({
				fs,
				categories: ["governance"],
				profile: resolveProfile(classes, "non_constellation_python"),
			}),
		/violates repo class non_constellation_python: \.github\/workflows\/governance\.yml/,
	);

	const orgOwners = fs.readFileSync("policies/CODEOWNERS", "utf8");
	const gateOwners = [
		"* @cryptoxdog",
		"/.l9/baselines/ @cryptoxdog",
		"/constellation-gate/pyproject.toml @cryptoxdog",
		"/requirements-ci.txt @cryptoxdog",
		"",
	].join("\n");
	const preserved = mergeManagedCodeowners(orgOwners, gateOwners, {
		teamResolves: true,
	});
	for (const line of [
		"* @cryptoxdog",
		"/.l9/baselines/",
		"/constellation-gate/pyproject.toml",
		"/requirements-ci.txt",
	]) {
		assert.ok(
			preserved.text.includes(line),
			`managed CODEOWNERS replace must keep ${line}`,
		);
	}
	assert.match(preserved.text, /\/\.github\//);
	const omitted = mergeManagedCodeowners(orgOwners, gateOwners, {
		teamResolves: false,
	});
	assert.doesNotMatch(
		omitted.text
			.split("\n")
			.filter((line) => line.trim() && !line.trim().startsWith("#"))
			.join("\n"),
		/@Quantum-L9\/platform/,
	);
	assert.match(omitted.text, /@cryptoxdog/);
	assert.deepStrictEqual(omitted.unresolvedOwners, ["@Quantum-L9/platform"]);
	assert.ok(omitted.text.includes("* @cryptoxdog"));

	// CODEOWNERS is last-match-wins: a preserved repository line must never take
	// an org-protected path from the org owners.
	const effectiveOwners = (text, file) => {
		let owners = null;
		for (const raw of text.split("\n")) {
			const line = raw.trim();
			if (!line || line.startsWith("#")) continue;
			const [pattern, ...rest] = line.split(/\s+/);
			const anchored = pattern.startsWith("/");
			const body = pattern.replace(/^\//, "");
			let matches;
			if (pattern === "*") matches = true;
			else if (body.endsWith("/*")) {
				const dir = body.slice(0, -1);
				matches = file.startsWith(dir) && !file.slice(dir.length).includes("/");
			} else if (body.endsWith("/")) matches = file.startsWith(body);
			else if (body.startsWith("*.")) matches = file.endsWith(body.slice(1));
			else
				matches = anchored
					? file === body
					: file === body || file.endsWith(`/${body}`);
			if (matches) owners = rest;
		}
		return owners;
	};
	for (const repoLine of [
		"* @repo-team",
		"*.yml @repo-team",
		"/.github/* @repo-team",
	]) {
		const merged = mergeManagedCodeowners(orgOwners, `${repoLine}\n`, {
			teamResolves: true,
		});
		assert.deepStrictEqual(
			effectiveOwners(merged.text, ".github/workflows/ci.yml"),
			["@Quantum-L9/platform", "@cryptoxdog"],
			`repository line "${repoLine}" must not take .github/workflows/ci.yml from the org owners`,
		);
		assert.ok(
			merged.text.includes(repoLine),
			`repository line "${repoLine}" is preserved`,
		);
	}
	assert.deepStrictEqual(
		effectiveOwners(
			mergeManagedCodeowners(orgOwners, "* @repo-team\n", {
				teamResolves: true,
			}).text,
			"src/app.py",
		),
		["@repo-team"],
		"a repository line still owns paths the org rows do not name",
	);

	console.log(
		"ok: default payload materializes SECURITY.md, ownership, governance caller, issue + PR templates",
	);
	console.log(
		"ok: default payload omits INHERIT surfaces (CoC/CONTRIBUTING/SUPPORT/FUNDING/VULNERABILITY_REPORT), LICENSE, labels, retired CI, infra.md",
	);
	console.log(
		"ok: community-health is SECURITY.md alone; release.md is materialized by pr-templates",
	);
	console.log("ok: Python lint dest is not seeded");
	console.log("ok: existing files are left untouched");
} finally {
	process.chdir(origCwd);
}

// ── F-411-5: only the whole `@Quantum-L9/platform` owner token is stripped ────
{
	const org = fs.readFileSync(path.join(root, "policies/CODEOWNERS"), "utf8");
	const repoLines = [
		"/x/ @Quantum-L9/platform-admins @bob",
		"/y/ @Quantum-L9/PLATFORM @carol",
		"/z/ @Quantum-L9/platform",
		"",
	].join("\n");
	const merged = mergeManagedCodeowners(org, repoLines, {
		teamResolves: false,
	});
	const lines = merged.text.split("\n");
	assert.ok(
		lines.includes("/x/ @Quantum-L9/platform-admins @bob"),
		"a different team that merely starts with the platform slug is kept whole",
	);
	assert.ok(
		!merged.text.includes("/x/-admins"),
		"the strip never cuts an owner token in half",
	);
	assert.ok(
		lines.includes("/y/ @carol"),
		"the platform team is matched case-insensitively and removed as a token",
	);
	assert.ok(
		!lines.some((l) => l.startsWith("/z/")),
		"a line owned only by the unresolved team is dropped",
	);
	// A repository whose only platform-like owner is a different team is not
	// reported as unresolved on its account.
	const onlyAdmins = mergeManagedCodeowners(
		"/a/ @cryptoxdog\n",
		"/x/ @Quantum-L9/platform-admins\n",
		{ teamResolves: false },
	);
	assert.deepStrictEqual(onlyAdmins.unresolvedOwners, []);
	assert.ok(onlyAdmins.text.includes("/x/ @Quantum-L9/platform-admins"));
	console.log(
		"ok: only the whole @Quantum-L9/platform token is stripped (platform-admins kept, case-insensitive)",
	);
}

// ── Audit F-411-2: a row removed from the org file is retracted ──────────────
{
	// The previous seed: one repository line above the managed block, whose
	// org rows include `/legacy/`, since removed from policies/CODEOWNERS.
	const previousOrg = [
		"# Managed by Quantum-L9/.github — do not edit the rows below here.",
		"/.github/ @Quantum-L9/platform @cryptoxdog",
		"/legacy/ @Quantum-L9/platform @cryptoxdog",
		"",
	].join("\n");
	const currentOrg = [
		"# Managed by Quantum-L9/.github — do not edit the rows below here.",
		"/.github/ @Quantum-L9/platform @cryptoxdog",
		"",
	].join("\n");
	const previousSeed = `/app/ @dev\n${previousOrg}`;
	for (const teamResolves of [true, false]) {
		const merged = mergeManagedCodeowners(currentOrg, previousSeed, {
			teamResolves,
		});
		const lines = merged.text.split("\n");
		assert.ok(
			!lines.some((l) => l.startsWith("/legacy/")),
			`a removed org row is retracted, not kept as a repository line (teamResolves=${teamResolves})`,
		);
		assert.strictEqual(lines[0], "/app/ @dev", "the repository line is kept");
		assert.strictEqual(
			lines.filter((l) => l.startsWith("# Managed by")).length,
			1,
			"the previous managed block is replaced, not duplicated",
		);
	}
	// A reseed of an unchanged file is a fixed point.
	const once = mergeManagedCodeowners(currentOrg, "/app/ @dev\n", {
		teamResolves: true,
	}).text;
	assert.strictEqual(
		mergeManagedCodeowners(currentOrg, once, { teamResolves: true }).text,
		once,
		"reseeding a seeded file changes nothing",
	);
	// The main-era seed (the whole file was the org file) is replaced wholesale.
	const mainEra = mergeManagedCodeowners(currentOrg, previousOrg, {
		teamResolves: true,
	});
	assert.strictEqual(mainEra.text, currentOrg);
	console.log(
		"ok: the previous managed CODEOWNERS block is replaced wholesale; removed org rows are retracted",
	);
}

// ── Audit F-411-3: an org row left without owners is dropped ─────────────────
{
	const org = "/secure/ @Quantum-L9/platform\n/.github/ @Quantum-L9/platform @cryptoxdog\n";
	const merged = mergeManagedCodeowners(org, "/secure/x @dev\n", {
		teamResolves: false,
	});
	const lines = merged.text.split("\n").map((l) => l.trim());
	assert.ok(
		!lines.includes("/secure/"),
		"a platform-only org row is not emitted bare (it would unassign /secure/x)",
	);
	assert.ok(lines.includes("/secure/x @dev"), "the repository line keeps its owner");
	assert.ok(lines.includes("/.github/ @cryptoxdog"), "other org owners stay");
	assert.deepStrictEqual(merged.unresolvedOwners, ["@Quantum-L9/platform"]);
	const resolved = mergeManagedCodeowners(org, null, { teamResolves: true });
	assert.ok(
		resolved.text.includes("/secure/ @Quantum-L9/platform"),
		"a resolving team keeps the row",
	);
	console.log("ok: stripping the unresolved team never emits an ownerless org row");
}

// ── Audit F-411-1: a repository outside the org is a declared disposition ───
(async () => {
	assert.strictEqual(outsidePlatformOrg("cryptoxdog/IB-Odoo_19"), true);
	assert.strictEqual(outsidePlatformOrg("Quantum-L9/x"), false);
	assert.strictEqual(outsidePlatformOrg("quantum-l9/x"), false);
	assert.strictEqual(outsidePlatformOrg(""), false);
	let called = false;
	const answer = await lookupPlatformTeam(
		async () => {
			called = true;
			return { data: [] };
		},
		{ repository: "cryptoxdog/IB-Odoo_19" },
	);
	assert.deepStrictEqual(answer, { state: "outside_org" });
	assert.strictEqual(called, false, "no team listing is requested outside the org");
	for (const listing of [async () => ({ data: [] }), async () => {
		throw errorWith(new Error("Not Found"), "status", 404);
	}]) {
		const org = fs.readFileSync(path.join(root, "policies/CODEOWNERS"), "utf8");
		const payload = { ".github/CODEOWNERS": org };
		const teamLookup = await lookupPlatformTeam(listing, {
			repository: "cryptoxdog/IB-Odoo_19",
		});
		const decided = decideManagedCodeowners(payload, "* @repo\n", teamLookup);
		assert.deepStrictEqual(decided.unresolvedOwners, []);
		assert.strictEqual(decided.lookupFailure, null);
		assert.deepStrictEqual(decided.omittedOwners, ["@Quantum-L9/platform"]);
		const rules = payload[".github/CODEOWNERS"]
			.split("\n")
			.filter((l) => l.trim() && !l.trim().startsWith("#"));
		assert.ok(!rules.some((l) => /@Quantum-L9\/platform(\s|$)/i.test(l)));
		assert.ok(rules.some((l) => l.includes("@cryptoxdog")));
	}
	console.log(
		"ok: outside the org the platform team is omitted as a declared outcome, not UNRESOLVED_OWNER / TEAM_LOOKUP_FAILED",
	);
})().catch((err) => {
	console.error(err);
	process.exitCode = 1;
});

// ── F-411-1: a failed team lookup is unknown, never "absent" ─────────────────
(async () => {
	const httpError = (status) =>
		errorWith(new Error(`HTTP ${status}`), "status", status);
	for (const status of [403, 404, 500]) {
		const answer = await lookupPlatformTeam(async () => {
			throw httpError(status);
		});
		assert.strictEqual(answer.state, "unknown", `${status} is not an answer`);
		assert.match(answer.error, new RegExp(String(status)));
	}
	assert.strictEqual(
		(await lookupPlatformTeam(async () => ({ data: { message: "x" } }))).state,
		"unknown",
		"a response that is not a list is not an answer",
	);
	assert.strictEqual(
		(await lookupPlatformTeam(undefined)).state,
		"unknown",
		"no lookup is not an answer",
	);
	assert.deepStrictEqual(
		await lookupPlatformTeam(async () => ({
			data: [{ slug: "platform", permission: "push" }],
		})),
		{ state: "resolves" },
	);
	assert.deepStrictEqual(
		await lookupPlatformTeam(async () => ({
			data: [{ slug: "platform", permission: "pull" }],
		})),
		{ state: "absent" },
		"read-only access does not resolve a code owner",
	);
	// Pages are followed: the team on page 2 resolves; a full last page is not
	// taken as the end of the listing.
	const pages = [
		Array.from({ length: 100 }, (_, i) => ({
			slug: `t${i}`,
			permission: "push",
		})),
		[{ slug: "platform", permission: "maintain" }],
	];
	const seen = [];
	assert.deepStrictEqual(
		await lookupPlatformTeam(async (q) => {
			seen.push(q.page);
			return { data: pages[q.page - 1] || [] };
		}),
		{ state: "resolves" },
	);
	assert.deepStrictEqual(seen, [1, 2]);
	// A page error after a full first page is still unknown.
	assert.strictEqual(
		(
			await lookupPlatformTeam(async (q) => {
				if (q.page === 1) return { data: pages[0] };
				throw httpError(502);
			})
		).state,
		"unknown",
	);

	// The shared decision: unknown removes CODEOWNERS from the payload (nothing
	// writes it) and names the failure; it never strips the org owner.
	const org = fs.readFileSync(path.join(root, "policies/CODEOWNERS"), "utf8");
	for (const teamLookup of [
		{ state: "unknown", error: "500 Server Error" },
		null,
	]) {
		const payload = { ".github/CODEOWNERS": org, "SECURITY.md": "x\n" };
		const decided = decideManagedCodeowners(payload, "* @repo\n", teamLookup);
		assert.ok(
			!(".github/CODEOWNERS" in payload),
			"no managed CODEOWNERS write",
		);
		assert.deepStrictEqual(decided.unresolvedOwners, []);
		assert.match(
			decided.lookupFailure,
			/@Quantum-L9\/platform lookup failed .*CODEOWNERS not written/,
		);
		assert.deepStrictEqual(
			selectSeedWrites(payload, {}, { managed: [] }).writes,
			["SECURITY.md"],
			"the other seed files still proceed",
		);
	}
	const resolved = { ".github/CODEOWNERS": org };
	assert.deepStrictEqual(
		decideManagedCodeowners(resolved, "* @repo\n", { state: "resolves" }),
		{ unresolvedOwners: [], lookupFailure: null },
	);
	assert.strictEqual(resolved[".github/CODEOWNERS"], `* @repo\n${org}`);
	const absent = { ".github/CODEOWNERS": org };
	assert.deepStrictEqual(
		decideManagedCodeowners(absent, null, { state: "absent" }),
		{ unresolvedOwners: ["@Quantum-L9/platform"], lookupFailure: null },
	);
	console.log(
		"ok: a thrown/partial team lookup (403/404/500/502, non-list) is unknown and writes no CODEOWNERS; paging is followed",
	);

	// F-420-1: an opted-out repository (`.l9/no-sync`) keeps its existing
	// CODEOWNERS, so the owner decision has no effect and fails nothing. A
	// missing file, or a managed one, is still decided (and still fails).
	assert.strictEqual(
		codeownersKept({ ".github/CODEOWNERS": true }, []),
		true,
		"an existing, unmanaged CODEOWNERS is kept",
	);
	assert.strictEqual(
		codeownersKept({ ".github/CODEOWNERS": null }, []),
		false,
		"a missing CODEOWNERS is written missing-only, not kept",
	);
	assert.strictEqual(
		codeownersKept({ ".github/CODEOWNERS": "* @repo\n" }, [
			".github/CODEOWNERS",
		]),
		false,
		"a managed CODEOWNERS may be replaced, so it is not kept",
	);
	for (const teamLookup of [
		{ state: "absent" },
		{ state: "failed", error: "403 HTTP 403" },
	]) {
		const keptPayload = { ".github/CODEOWNERS": org };
		const existingByPath = { ".github/CODEOWNERS": true };
		assert.deepStrictEqual(
			decideManagedCodeowners(keptPayload, null, teamLookup, {
				kept: codeownersKept(existingByPath, []),
			}),
			{ unresolvedOwners: [], lookupFailure: null },
			`a kept CODEOWNERS is not failed on a ${teamLookup.state} lookup`,
		);
		assert.deepStrictEqual(
			selectSeedWrites(keptPayload, existingByPath, { managed: [] }).writes,
			[],
			"the kept CODEOWNERS is still not written",
		);
		const missing = { ".github/CODEOWNERS": org };
		const decided = decideManagedCodeowners(missing, null, teamLookup, {
			kept: codeownersKept({ ".github/CODEOWNERS": null }, []),
		});
		assert.ok(
			decided.lookupFailure || decided.unresolvedOwners.length,
			`an opted-out repository with no CODEOWNERS is still failed on a ${teamLookup.state} lookup`,
		);
	}
	// planConsumerSeed (ops/sync-org-files.sh) applies the same skip.
	{
		const os = require("os");
		const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "seed-kept-"));
		try {
			fs.mkdirSync(path.join(tmp, ".github"), { recursive: true });
			fs.mkdirSync(path.join(tmp, ".l9"), { recursive: true });
			fs.writeFileSync(path.join(tmp, ".github/CODEOWNERS"), "* @repo\n");
			fs.writeFileSync(path.join(tmp, ".l9/no-sync"), "");
			for (const teamLookup of [{ state: "absent" }, null]) {
				const plan = planConsumerSeed({
					fs,
					path,
					consumerRoot: tmp,
					categories: ["codeowners"],
					teamLookup,
				});
				assert.deepStrictEqual(plan.unresolvedOwners, []);
				assert.strictEqual(plan.codeownersFailure, null);
				assert.ok(!plan.writes.includes(".github/CODEOWNERS"));
				assert.ok(plan.kept.includes(".github/CODEOWNERS"));
			}
		} finally {
			fs.rmSync(tmp, { recursive: true, force: true });
		}
	}
	console.log(
		"ok: an opted-out repository's kept CODEOWNERS is not failed for UNRESOLVED_OWNER / TEAM_LOOKUP_FAILED",
	);
})().catch((err) => {
	console.error(err);
	process.exitCode = 1;
});
