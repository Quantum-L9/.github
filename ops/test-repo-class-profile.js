"use strict";

/**
 * Asserts the organization birth profile contract.
 *
 * The load-bearing claim: seeding a `non_constellation_python` repository must
 * never write a path that Quantum-L9/l9-repo-template's
 * scripts/inventory_check.py DENY_CI_DISTRIBUTION fails closed on. Before this
 * contract existed, the default payload wrote 11 of them.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-repo-class-profile.js
 */
const assert = require("assert");
const fs = require("fs");
const path = require("path");
const {
	DEFAULT_CLASSES_PATH,
	parseJsonInYaml,
	loadRepoClasses,
	parseClassMarker,
	classForRepo,
	matchPattern,
	resolveProfile,
	applyProfile,
	waivesMandatoryFile,
} = require("./repo-class-profile.js");
const os = require("node:os");
// dependabot.yml is rendered per repository root (ADR 0019); these class
// assertions hold for any shape, so they use the github-actions-only one.
const { shapeFromRoot } = require("./render-dependabot.js");

// Sets one named property on an Error. Explicit assignment, not Object.assign:
// Core's Semgrep gate (prototype-pollution) flags every two-argument call.
const errorWith = (err, key, value) => {
	err[key] = value;
	return err;
};
// A fixture path may only name a child of the temp directory. The callee
// name is the confinement the path-join rule recognizes.
const sanitizeFixtureRel = (rel) => {
	if (
		typeof rel !== "string" ||
		rel.length === 0 ||
		rel.includes("\0") ||
		path.isAbsolute(rel)
	) {
		throw new Error("fixture path leaves the temp directory");
	}
	const parts = rel.split("/");
	if (parts.some((part) => part === "" || part === "." || part === "..")) {
		throw new Error("fixture path leaves the temp directory");
	}
	const clean = rel.replace(/^([A-Za-z0-9._-]+\/)*[A-Za-z0-9._-]+$/, "$&");
	if (clean !== rel) {
		throw new Error("fixture path leaves the temp directory");
	}
	return clean;
};
// Sets test environment variables one by one (see errorWith / Core's Semgrep gate).
const setEnv = (vars) => {
	for (const [k, v] of Object.entries(vars)) process.env[k] = v;
};
const ACTIONS_ONLY = shapeFromRoot({ names: [] });
const {
	buildSeedPayload,
	DEFAULT_CATEGORIES,
	parseCategories,
	planConsumerSeed,
} = require("./build-seed-payload.js");

// `[].sort()` with no comparator sorts by string conversion. These lists are
// already strings, but an assertion whose outcome depends on an implicit
// ordering rule is one refactor away from being wrong, so the rule is stated.
const byName = (a, b) => (a < b ? -1 : a > b ? 1 : 0);

const root = path.resolve(__dirname, "..");
const origCwd = process.cwd();
process.chdir(root);

// The template's own deny list, transcribed. If l9-repo-template adds an entry,
// this list and policies/repo-classes.yml must both grow — the whole point of
// the contract is that the two repos agree in one direction, upstream to down.
// Same paths as l9-repo-template scripts/inventory_check.py DENY_CI_DISTRIBUTION.
// `.github/governance/**` in a class forbid list covers paths under that directory;
// the exact directory path is listed too, because matchPattern does not treat a
// bare directory as a prefix.
const TEMPLATE_DENY_CI_DISTRIBUTION = [
	".l9/ci-pin",
	"scripts/sync_ci_from_pack.py",
	"requirements-consumer-ci.txt",
	".github/workflows/l9-analysis.yml",
	".github/workflows/l9-lint-test.yml",
	".github/workflows/l9-lint-test-node.yml",
	".github/workflows/on-org-update.yml",
	".github/workflows/governance.yml",
	".github/workflows/codeql.yml",
	".github/governance",
	".github/codeql/codeql-config.yml",
];

try {
	// ── policy file shape ──────────────────────────────────────────────────
	const doc = loadRepoClasses(fs);
	assert.strictEqual(doc.schema, "l9.org-birth-profile/v1");
	assert.strictEqual(doc.default_class, "default");
	assert.strictEqual(doc.marker_path, ".l9/org-birth-profile.yaml");
	assert.ok(doc.classes.default, "default class defined");
	assert.ok(
		doc.classes.non_constellation_python,
		"non_constellation_python class defined",
	);

	// Comment stripping must not eat JSON string content.
	assert.deepStrictEqual(parseJsonInYaml('# note\n{"a": "b#c"}\n'), {
		a: "b#c",
	});
	assert.throws(() => parseJsonInYaml(""), /empty/);
	assert.throws(() => parseJsonInYaml("not json"), /not JSON-in-YAML/);

	// The policy file must stay parseable by PyYAML too — enforce-policies.yml
	// and the Python birth orchestrator both read it.
	assert.doesNotThrow(() =>
		JSON.parse(
			fs
				.readFileSync(DEFAULT_CLASSES_PATH, "utf8")
				.replace(/^[ \t]*#.*$/gm, ""),
		),
	);

	// ── marker parsing ─────────────────────────────────────────────────────
	assert.strictEqual(
		parseClassMarker("profile: non_constellation_python\n"),
		"non_constellation_python",
	);
	assert.strictEqual(
		parseClassMarker('schema: x\nprofile: "default"\n'),
		"default",
	);
	assert.strictEqual(parseClassMarker("profile: 'default'\n"), "default");
	assert.strictEqual(parseClassMarker(""), null);
	assert.strictEqual(parseClassMarker(null), null);
	assert.strictEqual(parseClassMarker("no profile key here"), null);
	// An indented `profile:` is a nested key, not the marker.
	assert.strictEqual(parseClassMarker("  profile: sneaky\n"), null);

	// ── pattern matching ───────────────────────────────────────────────────
	assert.strictEqual(matchPattern(["a/b"], "a/b"), "a/b");
	assert.strictEqual(matchPattern(["a/**"], "a/b/c"), "a/**");
	assert.strictEqual(matchPattern(["a/**"], "ab/c"), null);
	assert.strictEqual(matchPattern(["a/**"], "a/"), "a/**");
	assert.strictEqual(matchPattern([], "a"), null);
	assert.strictEqual(matchPattern(undefined, "a"), null);

	// ── resolution ─────────────────────────────────────────────────────────
	const def = resolveProfile(doc, null);
	assert.strictEqual(def.name, "default");
	assert.match(def.resolved_from, /no marker/);

	// INTENDED FIX (CG-ARC-01-BIRTH B1, finding c): the old assertion here
	// required an unknown class to fall back to `default` and called that
	// "never widens". `default` is the WIDEST payload, so the fallback widened
	// exactly what a typo meant to narrow. A named class that is not defined
	// now throws in every mode (profile_resolution.unknown_class_defaults:
	// false); the strict-mode assertion below is unchanged.
	assert.strictEqual(doc.profile_resolution.unknown_class_defaults, false);
	assert.throws(
		() => resolveProfile(doc, "does-not-exist"),
		/unknown repo class does-not-exist/,
		"an unknown class never falls back to the widest payload",
	);
	assert.throws(
		() => resolveProfile(doc, "does-not-exist", { strict: true }),
		/unknown repo class/,
	);

	const ncp = resolveProfile(doc, "non_constellation_python");
	assert.strictEqual(ncp.name, "non_constellation_python");
	assert.ok(ncp.remote_apply.labels, "labels are REMOTE APPLY for this class");
	assert.ok(
		ncp.remote_apply.repo_settings,
		"repo settings are REMOTE APPLY for this class",
	);

	// ── the default class is the frozen four-mode model ────────────────────
	// MATERIALIZE the repository-local surfaces; INHERIT the passive
	// community-health surfaces GitHub serves org-wide; FORBID nothing.
	assert.deepStrictEqual(
		[...def.seed_categories].sort(byName),
		[...DEFAULT_CATEGORIES].sort(byName),
		"default class must reproduce DEFAULT_CATEGORIES exactly",
	);
	const PASSIVE_COMMUNITY_HEALTH = [
		".github/FUNDING.yml",
		".github/VULNERABILITY_REPORT.yml",
		"CODE_OF_CONDUCT.md",
		"CONTRIBUTING.md",
		"SUPPORT.md",
	];
	assert.deepStrictEqual(
		[...def.inherit].sort(byName),
		PASSIVE_COMMUNITY_HEALTH,
		"default inherits exactly the passive community-health surfaces",
	);
	assert.ok(
		!def.inherit.includes("SECURITY.md"),
		"SECURITY.md is MATERIALIZE, never inherited by default",
	);
	assert.deepStrictEqual(def.forbid, []);
	for (const hasPython of [true, false]) {
		const profiled = buildSeedPayload({
			fs,
			repoShape: ACTIONS_ONLY,
			profile: def,
			hasPython,
			repository: "Quantum-L9/x",
		});
		assert.deepStrictEqual(
			Object.keys(profiled).sort(byName),
			[
				".coderabbit.yaml",
				".github/CODEOWNERS",
				".github/ISSUE_TEMPLATE/1-bug.yml",
				".github/ISSUE_TEMPLATE/2-feature.yml",
				".github/ISSUE_TEMPLATE/3-task.yml",
				".github/ISSUE_TEMPLATE/4-incident.yml",
				".github/ISSUE_TEMPLATE/ci-failure.yml",
				".github/ISSUE_TEMPLATE/config.yml",
				".github/ISSUE_TEMPLATE/gov-violation.yml",
				".github/PULL_REQUEST_TEMPLATE/release.md",
				".github/dependabot.yml",
				".github/pull_request_template.md",
				".github/workflows/governance.yml",
				"SECURITY.md",
			],
			`default class materializes exactly the repository-local surfaces (hasPython=${hasPython})`,
		);
		// The inherit list names surfaces the categories never produce, so the
		// profile drops nothing: the unprofiled payload and the profiled one agree.
		const legacy = buildSeedPayload({
			fs,
			repoShape: ACTIONS_ONLY,
			hasPython,
			repository: "Quantum-L9/x",
		});
		assert.deepStrictEqual(
			Object.keys(profiled).sort(byName),
			Object.keys(legacy).sort(byName),
		);
		for (const dest of Object.keys(legacy)) {
			assert.strictEqual(
				profiled[dest],
				legacy[dest],
				`default class must not rewrite ${dest}`,
			);
		}
	}
	// Every passive surface GitHub serves from this repository exists here, at
	// the path GitHub reads an org default from (FUNDING.yml and
	// VULNERABILITY_REPORT.yml only count inside .github/), so inheritance is
	// real and not a name for "nobody ships it".
	for (const inherited of def.inherit) {
		assert.ok(
			fs.existsSync(inherited),
			`${inherited} must exist in the org .github repo to be inherited`,
		);
	}

	// ── the non-Constellation Python class ─────────────────────────────────
	const born = buildSeedPayload({
		fs,
		repoShape: ACTIONS_ONLY,
		profile: ncp,
		hasPython: true,
		repository: "Quantum-L9/l9-observability-core",
	});
	const bornDests = Object.keys(born).sort(byName);
	assert.deepStrictEqual(
		bornDests,
		[
			".coderabbit.yaml",
			".github/CODEOWNERS",
			".github/dependabot.yml",
			".github/labels.yml",
			"SECURITY.md",
		],
		"class seeds exactly the non-inheritable, repo-local surfaces",
	);
	// SECURITY.md is materialized BECAUSE it carries consumer-specific routing.
	assert.deepStrictEqual(
		(born["SECURITY.md"].match(/https?:\/\/[^\s)>\]]+/g) || []).filter((url) =>
			url.endsWith("/security/advisories/new"),
		),
		[
			"https://github.com/Quantum-L9/l9-observability-core/security/advisories/new",
		],
		"SECURITY.md routes to the consumer's own advisory page and to no other",
	);
	// The passive community-health surfaces and both template sets are INHERIT
	// for this class: asked for explicitly, they drop out of the payload and
	// only SECURITY.md remains.
	const ncpInheritProbe = buildSeedPayload({
		fs,
		repoShape: ACTIONS_ONLY,
		profile: ncp,
		categories: ["community-health", "issue-templates", "pr-templates"],
		repository: "Quantum-L9/l9-observability-core",
	});
	assert.deepStrictEqual(Object.keys(ncpInheritProbe), ["SECURITY.md"]);
	for (const passive of [
		"CODE_OF_CONDUCT.md",
		"CONTRIBUTING.md",
		"SUPPORT.md",
		".github/FUNDING.yml",
		".github/VULNERABILITY_REPORT.yml",
	]) {
		assert.ok(
			matchPattern(ncp.inherit, passive),
			`non_constellation_python inherits ${passive}`,
		);
	}

	// The claim this whole contract exists to make.
	for (const denied of TEMPLATE_DENY_CI_DISTRIBUTION) {
		for (const dest of bornDests) {
			assert.ok(
				dest !== denied && !dest.startsWith(`${denied}/`),
				`payload must never write template-denied ${denied} (got ${dest})`,
			);
		}
	}

	// `labels` was opt-in and therefore absent from `all`, but the template
	// REQUIRES .github/labels.yml. A class, not a global default, is what makes
	// both true at once.
	assert.ok(
		born[".github/labels.yml"],
		"labels.yml is MATERIALIZE for this class",
	);
	const legacyAll = buildSeedPayload({
		fs,
		repoShape: ACTIONS_ONLY,
		categories: "all",
	});
	assert.ok(
		!(".github/labels.yml" in legacyAll),
		"labels stays out of the global default",
	);

	// Asking for the historic default categories under this class is a loud
	// configuration error, not a silent drop.
	assert.throws(
		() =>
			buildSeedPayload({
				fs,
				repoShape: ACTIONS_ONLY,
				profile: ncp,
				categories: "all",
				hasPython: true,
			}),
		(err) => {
			assert.match(err.message, /violates repo class non_constellation_python/);
			assert.match(err.message, /governance\.yml/);
			return true;
		},
		"a forbidden dest must throw",
	);

	assert.ok(
		!Object.keys(
			buildSeedPayload({
				fs,
				repoShape: ACTIONS_ONLY,
				categories: "all",
				hasPython: true,
			}),
		).some((p) => p.endsWith("l9-analysis.yml")),
		"the default seed must not write a copied analysis workflow",
	);

	// ── INHERIT drops, never errors ────────────────────────────────────────
	const inheritOnly = {
		"CODE_OF_CONDUCT.md": "x",
		".github/ISSUE_TEMPLATE/1-bug.yml": "y",
		"keep.md": "z",
	};
	const { payload: kept, inherited } = applyProfile(inheritOnly, ncp);
	assert.deepStrictEqual(Object.keys(kept), ["keep.md"]);
	assert.deepStrictEqual(inherited.sort(byName), [
		".github/ISSUE_TEMPLATE/1-bug.yml",
		"CODE_OF_CONDUCT.md",
	]);

	// ── mandatory-file waivers ─────────────────────────────────────────────
	assert.ok(waivesMandatoryFile(ncp, ".github/workflows/governance.yml"));
	assert.ok(!waivesMandatoryFile(ncp, ".github/CODEOWNERS"));
	assert.ok(!waivesMandatoryFile(def, ".github/workflows/governance.yml"));

	// Every waived path must correspond to a real mandatory-files entry —
	// a waiver for a file nobody mandates is dead policy.
	const mandatory = fs.readFileSync("policies/mandatory-files.yml", "utf8");
	for (const waived of ncp.mandatory_files_waive) {
		assert.ok(
			mandatory.includes(waived),
			`waiver ${waived} does not name a path in policies/mandatory-files.yml`,
		);
	}

	// ── org overrides: classify a repo that has not declared a marker ──────
	// Every one of these was a live red seeder PR before the class existed.
	const OVERRIDE_EXPECTATIONS = {
		"l9-repo-template": "non_constellation_python",
		"l9-ci-core": "self_governed",
		"l9-meta-injector": "org_seeded_self_governed",
		"l9-constellation-topology": "org_seeded_self_governed",
	};
	for (const [repo, expected] of Object.entries(OVERRIDE_EXPECTATIONS)) {
		const decided = classForRepo(doc, repo, null);
		assert.strictEqual(
			decided.name,
			expected,
			`${repo} resolves to ${expected}`,
		);
		assert.strictEqual(decided.source, "org override");
	}

	// A repository's own declaration outranks the override — the org classifies
	// what has not declared, it does not overrule what has.
	const declared = classForRepo(
		doc,
		"l9-ci-core",
		"profile: non_constellation_python\n",
	);
	assert.strictEqual(declared.name, "non_constellation_python");
	assert.strictEqual(declared.source, "marker");
	assert.strictEqual(declared.error, null);

	// ── an explicit declaration we cannot honor FAILS CLOSED ───────────────
	// `default` is the widest payload there is. Falling back to it on a typo
	// would turn `profile: non_constelation_python` into a broad-seeding
	// candidate — the exact class of pull request this contract exists to stop.
	for (const [label, markerText] of [
		["a typo in the class name", "profile: non_constelation_python\n"],
		["an unknown class", "profile: totally_made_up\n"],
		[
			"a marker with no profile key",
			"schema: l9.org-birth-profile-marker/v1\n",
		],
		["an empty marker file", ""],
		["a marker that is only whitespace", "   \n"],
		["an indented (nested) profile key", "  profile: sneaky\n"],
	]) {
		const bad = classForRepo(doc, "some-repo", markerText);
		assert.strictEqual(bad.name, null, `${label} must not resolve to a class`);
		assert.ok(bad.error, `${label} must report an error`);
		assert.strictEqual(bad.source, "marker");
	}

	// The failure survives an override: a repo that declared something broken is
	// not quietly rescued by the org map either.
	const brokenOverridden = classForRepo(
		doc,
		"l9-ci-core",
		"profile: non_constelation_python\n",
	);
	assert.ok(
		brokenOverridden.error,
		"a malformed marker beats the override, and errors",
	);

	// Absence is NOT malformation: a repo that never declared has made no
	// statement to contradict, so override-then-default still applies.
	assert.strictEqual(
		classForRepo(doc, "l9-ci-core", null).name,
		"self_governed",
	);
	assert.strictEqual(classForRepo(doc, "l9-ci-core", null).error, null);
	assert.strictEqual(classForRepo(doc, "unlisted-repo", null).name, null);
	assert.strictEqual(classForRepo(doc, "unlisted-repo", null).error, null);

	// An unlisted repo with no marker keeps the historic behavior exactly.
	const plain = classForRepo(doc, "some-other-repo", null);
	assert.strictEqual(plain.name, null);
	assert.strictEqual(plain.error, null);
	assert.strictEqual(resolveProfile(doc, plain.name).name, "default");

	// ── LICENSE is outside universal distribution ──────────────────────────
	// GitHub does not propagate it as a community-health default and no class
	// seeds it, so no class may list it as mandatory-seeded either.
	// Line-wise, whitespace-normalized match; no regex so there is nothing to
	// backtrack on.
	const mandatoryEntries = fs
		.readFileSync("policies/mandatory-files.yml", "utf8")
		.split("\n")
		.map((line) => line.trim().split(/\s+/).join(" "));
	assert.ok(
		!mandatoryEntries.includes("- path: LICENSE"),
		"LICENSE is not a mandatory consumer file",
	);
	for (const name of Object.keys(doc.classes)) {
		const payloadKeys = Object.keys(
			buildSeedPayload({
				fs,
				repoShape: ACTIONS_ONLY,
				profile: resolveProfile(doc, name),
				repository: "Quantum-L9/x",
			}),
		);
		assert.ok(
			!payloadKeys.includes("LICENSE"),
			`${name} must not seed LICENSE`,
		);
	}

	// An override naming an undefined class is a policy bug, caught at load.
	assert.throws(
		() =>
			loadRepoClasses({
				existsSync: () => true,
				readFileSync: () =>
					JSON.stringify({
						default_class: "default",
						classes: { default: {} },
						overrides: { x: "nope" },
					}),
			}),
		/override x names undefined class nope/,
	);

	// ── self_governed writes the org CODEOWNERS and nothing else ───────────
	const selfGoverned = resolveProfile(doc, "self_governed");
	assert.deepStrictEqual(
		selfGoverned.seed_categories,
		["codeowners"],
		"self_governed materializes only CODEOWNERS",
	);
	for (const hasPython of [true, false]) {
		const payload = buildSeedPayload({
			fs,
			repoShape: ACTIONS_ONLY,
			profile: selfGoverned,
			hasPython,
			repository: "Quantum-L9/l9-ci-core",
		});
		assert.deepStrictEqual(
			Object.keys(payload),
			[".github/CODEOWNERS"],
			"a self-governed repo receives the org CODEOWNERS and every other capability through the API",
		);
	}
	assert.ok(selfGoverned.remote_apply.labels, "labels still apply remotely");
	assert.ok(
		selfGoverned.remote_apply.repo_settings,
		"settings still apply remotely",
	);
	// Every community-health surface, SECURITY.md included, is INHERIT here.
	for (const inherited of [
		"CODE_OF_CONDUCT.md",
		"CONTRIBUTING.md",
		"SECURITY.md",
		"SUPPORT.md",
		".github/FUNDING.yml",
		".github/VULNERABILITY_REPORT.yml",
		".github/ISSUE_TEMPLATE/config.yml",
		".github/pull_request_template.md",
		".github/PULL_REQUEST_TEMPLATE/release.md",
	]) {
		assert.ok(
			matchPattern(selfGoverned.inherit, inherited),
			`self_governed inherits ${inherited}`,
		);
	}
	// The paths that actually broke these repos must be forbidden outright.
	for (const denied of [
		".github/workflows/governance.yml",
		".github/workflows/l9-lint-test.yml",
		".github/workflows/l9-lint-test-node.yml",
	]) {
		assert.ok(
			matchPattern(selfGoverned.forbid, denied),
			`self_governed must forbid ${denied}`,
		);
	}
	for (const className of [
		"self_governed",
		"org_seeded_self_governed",
		"non_constellation_python",
	]) {
		const profile = resolveProfile(doc, className);
		for (const denied of TEMPLATE_DENY_CI_DISTRIBUTION) {
			assert.ok(
				matchPattern(profile.forbid, denied),
				`${className} must forbid ${denied}`,
			);
		}
	}
	// Mandatory-file reporting must not nag a repo for files it may not carry.
	assert.ok(
		waivesMandatoryFile(selfGoverned, ".github/workflows/governance.yml"),
	);
	assert.ok(
		!waivesMandatoryFile(selfGoverned, ".github/CODEOWNERS"),
		"self_governed is seeded CODEOWNERS, so it is held to it",
	);

	// Explicitly requested seed enablement does not transfer repository CI ownership.
	const seededSelfGoverned = resolveProfile(doc, "org_seeded_self_governed");
	assert.deepStrictEqual(seededSelfGoverned.seed_categories, [
		"codeowners",
		"dependabot",
		"coderabbit",
		"community-health",
		"issue-templates",
		"pr-templates",
	]);
	assert.deepStrictEqual(seededSelfGoverned.forbid, selfGoverned.forbid);
	assert.deepStrictEqual(seededSelfGoverned.inherit, def.inherit);
	assert.deepStrictEqual(seededSelfGoverned.mandatory_files_waive, [
		".github/workflows/governance.yml",
	]);
	for (const repo of ["l9-meta-injector", "l9-constellation-topology"]) {
		const payload = buildSeedPayload({
			fs,
			profile: seededSelfGoverned,
			repoShape: ACTIONS_ONLY,
			repository: `Quantum-L9/${repo}`,
		});
		assert.strictEqual(
			Object.keys(payload).length,
			13,
			`${repo}: exactly thirteen non-CI seed destinations`,
		);
		assert.ok(payload[".github/CODEOWNERS"]);
		assert.ok(payload[".coderabbit.yaml"]);
		assert.ok(payload[".github/dependabot.yml"]);
		assert.ok(payload[".github/PULL_REQUEST_TEMPLATE/release.md"]);
		assert.match(
			payload["SECURITY.md"],
			new RegExp(`Quantum-L9/${repo}/security/advisories/new`),
		);
		assert.ok(
			!Object.keys(payload).some((dest) =>
				dest.startsWith(".github/workflows/"),
			),
		);
		assert.throws(
			() =>
				buildSeedPayload({
					fs,
					profile: seededSelfGoverned,
					repoShape: ACTIONS_ONLY,
					categories: ["governance"],
				}),
			/violates repo class org_seeded_self_governed.*governance\.yml/,
		);
		assert.strictEqual(
			classForRepo(doc, repo, "profile: self_governed\n").name,
			"self_governed",
		);
		assert.ok(classForRepo(doc, repo, "profile: broken-profile\n").error);
	}

	// ── planConsumerSeed: the manual (shell) path binds to the same class law ──
	// ops/sync-org-files.sh writes nothing itself; this is the whole decision.
	const work = fs.mkdtempSync(path.join(os.tmpdir(), "plan-consumer-seed-"));
	try {
		const consumer = (name, marker, files = {}) => {
			const dir = path.join(work, sanitizeFixtureRel(name));
			fs.mkdirSync(dir, { recursive: true });
			if (marker != null) {
				fs.mkdirSync(path.join(dir, ".l9"), { recursive: true });
				fs.writeFileSync(
					path.join(dir, sanitizeFixtureRel(doc.marker_path)),
					marker,
				);
			}
			for (const [rel, body] of Object.entries(files)) {
				const file = path.join(dir, sanitizeFixtureRel(rel));
				fs.mkdirSync(path.dirname(file), { recursive: true });
				fs.writeFileSync(file, body);
			}
			return dir;
		};
		assert.throws(
			() => consumer("../escape", null),
			/fixture path leaves the temp directory/,
		);
		assert.throws(
			() => consumer("ok", null, { "../x": "no\n" }),
			/fixture path leaves the temp directory/,
		);

		// default class: no marker, no override; the class payload, all missing.
		const plain = planConsumerSeed({
			fs,
			path,
			consumerRoot: consumer("plain", null),
			repository: "Quantum-L9/plain",
		});
		assert.strictEqual(plain.profile.name, "default");
		assert.deepStrictEqual(plain.kept, []);
		assert.deepStrictEqual(plain.inherited, []);
		assert.ok(plain.writes.includes(".github/workflows/governance.yml"));
		assert.ok(plain.writes.includes("SECURITY.md"));
		assert.match(
			plain.payload["SECURITY.md"],
			/Quantum-L9\/plain\/security\/advisories\/new/,
		);

		// marker beats override; the class payload and nothing forbidden.
		const ncpDir = consumer("ncp", "profile: non_constellation_python\n");
		// A known platform-team answer: the managed CODEOWNERS is planned.
		const RESOLVES = { state: "resolves" };
		const ncpPlan = planConsumerSeed({
			fs,
			path,
			consumerRoot: ncpDir,
			repository: "Quantum-L9/ncp",
			teamLookup: RESOLVES,
		});
		assert.strictEqual(ncpPlan.profile.name, "non_constellation_python");
		assert.strictEqual(ncpPlan.profile.resolved_from, "marker");
		assert.deepStrictEqual(ncpPlan.writes.sort(byName), [
			".coderabbit.yaml",
			".github/CODEOWNERS",
			".github/dependabot.yml",
			".github/labels.yml",
			"SECURITY.md",
		]);
		for (const denied of TEMPLATE_DENY_CI_DISTRIBUTION) {
			assert.ok(
				!ncpPlan.writes.some((w) => w === denied || w.startsWith(`${denied}/`)),
				`plan must never write ${denied}`,
			);
		}
		// explicit FORBID request throws (the shell turns this into exit 2).
		assert.throws(
			() =>
				planConsumerSeed({
					fs,
					path,
					consumerRoot: ncpDir,
					repository: "Quantum-L9/ncp",
					categories: "governance",
				}),
			/violates repo class non_constellation_python.*governance\.yml/,
		);
		// explicit INHERIT request drops, reported, never written.
		const ncpInherit = planConsumerSeed({
			fs,
			path,
			consumerRoot: ncpDir,
			repository: "Quantum-L9/ncp",
			categories: "community-health,pr-templates",
		});
		assert.deepStrictEqual(ncpInherit.writes, ["SECURITY.md"]);
		assert.deepStrictEqual(ncpInherit.inherited.sort(byName), [
			".github/PULL_REQUEST_TEMPLATE/release.md",
			".github/pull_request_template.md",
		]);

		// missing-only: an existing consumer file is kept and the payload is not
		// what is on disk, so the caller can prove it never overwrote.
		const seeded = consumer("seeded", null, {
			"SECURITY.md": "# consumer-owned\n",
			".github/pull_request_template.md": "local template\n",
			CODEOWNERS: "* @Quantum-L9/seeded-owners\n",
		});
		const seededPlan = planConsumerSeed({
			fs,
			path,
			consumerRoot: seeded,
			repository: "Quantum-L9/seeded",
			teamLookup: RESOLVES,
		});
		assert.deepStrictEqual(seededPlan.kept.sort(byName), [
			".github/pull_request_template.md",
			"SECURITY.md",
		]);
		assert.ok(!seededPlan.writes.includes("SECURITY.md"));
		assert.ok(
			seededPlan.writes.includes(".github/CODEOWNERS"),
			"a root CODEOWNERS no longer suppresses the org .github/CODEOWNERS",
		);
		assert.ok(
			seededPlan.writes.includes(".github/PULL_REQUEST_TEMPLATE/release.md"),
		);

		// self_governed: only the org CODEOWNERS, everything else inherited.
		const sgPlan = planConsumerSeed({
			fs,
			path,
			consumerRoot: consumer("sg", "profile: self_governed\n"),
			repository: "Quantum-L9/sg",
			teamLookup: RESOLVES,
		});
		assert.deepStrictEqual(sgPlan.writes, [".github/CODEOWNERS"]);
		assert.deepStrictEqual(sgPlan.kept, []);
		assert.deepStrictEqual(Object.keys(sgPlan.payload), [".github/CODEOWNERS"]);
		assert.strictEqual(sgPlan.codeownersFailure, null);

		// No platform-team answer (no lookup, or a failed one): the manual path
		// fails closed exactly as the seeders do — no managed CODEOWNERS is
		// planned, and the failure is named. It never strips the owner on a guess.
		for (const teamLookup of [
			undefined,
			{ state: "unknown", error: "500 boom" },
		]) {
			const unknownPlan = planConsumerSeed({
				fs,
				path,
				consumerRoot: consumer(
					`sg-unknown-${teamLookup ? "err" : "none"}`,
					"profile: self_governed\n",
				),
				repository: "Quantum-L9/sg",
				teamLookup,
			});
			assert.deepStrictEqual(unknownPlan.writes, []);
			assert.ok(!(".github/CODEOWNERS" in unknownPlan.payload));
			assert.match(
				unknownPlan.codeownersFailure,
				/@Quantum-L9\/platform lookup failed .*CODEOWNERS not written/,
			);
		}

		// org override classifies an unmarked repo by name.
		const ovrPlan = planConsumerSeed({
			fs,
			path,
			consumerRoot: consumer("l9-ci-core", null),
			repository: "Quantum-L9/l9-ci-core",
			teamLookup: RESOLVES,
		});
		assert.strictEqual(ovrPlan.profile.name, "self_governed");
		assert.strictEqual(ovrPlan.profile.resolved_from, "org override");
		assert.deepStrictEqual(ovrPlan.writes, [".github/CODEOWNERS"]);

		for (const repo of ["l9-meta-injector", "l9-constellation-topology"]) {
			const seedPlan = planConsumerSeed({
				fs,
				path,
				consumerRoot: consumer(repo, null, {
					"SECURITY.md": "consumer-owned security policy\n",
					".github/workflows/governance.yml": "consumer-owned workflow\n",
				}),
				repository: `Quantum-L9/${repo}`,
			});
			assert.strictEqual(seedPlan.profile.name, "org_seeded_self_governed");
			assert.strictEqual(seedPlan.profile.resolved_from, "org override");
			assert.deepStrictEqual(seedPlan.kept, ["SECURITY.md"]);
			assert.ok(
				seedPlan.writes.includes(".github/PULL_REQUEST_TEMPLATE/release.md"),
			);
			assert.ok(
				!seedPlan.writes.some((dest) => dest.startsWith(".github/workflows/")),
			);
			assert.ok(!seedPlan.writes.includes("SECURITY.md"));
		}

		// a malformed or unknown explicit marker fails closed, never default.
		for (const [label, marker] of [
			["typo", "profile: non_constelation_python\n"],
			["empty", ""],
			["no key", "schema: x\n"],
		]) {
			assert.throws(
				() =>
					planConsumerSeed({
						fs,
						path,
						consumerRoot: consumer(`bad-${label.replace(" ", "-")}`, marker),
						repository: "Quantum-L9/bad",
					}),
				/refusing to seed/,
				`${label} marker must refuse`,
			);
		}
		// no remote: no repo name, so overrides cannot apply; marker still rules.
		const noRemote = planConsumerSeed({
			fs,
			path,
			consumerRoot: consumer("no-remote", null),
		});
		assert.strictEqual(noRemote.profile.name, "default");
		assert.match(
			noRemote.payload["SECURITY.md"],
			/Quantum-L9\/\.github\/security\/advisories\/new/,
			"verbatim without a repository",
		);
	} finally {
		fs.rmSync(work, { recursive: true, force: true });
	}

	console.log("ok: repo-classes policy is JSON-in-YAML and PyYAML-readable");
	console.log(
		"ok: planConsumerSeed (shell path) classifies, refuses FORBID, drops INHERIT, keeps existing files, fails closed on a bad marker",
	);
	console.log(
		"ok: org overrides classify undeclared repos; a marker still outranks them",
	);
	console.log(
		"ok: a malformed or unknown EXPLICIT class fails closed, never widens to default",
	);
	console.log("ok: LICENSE is neither mandatory nor seeded by any class");
	console.log(
		"ok: self_governed seeds only the org CODEOWNERS, inherits every community-health surface, applies labels + settings remotely",
	);
	console.log(
		"ok: resolveProfile is strict at birth and defensive on a null (absent) class",
	);
	console.log(
		"ok: default class materializes SECURITY.md + templates and inherits the passive community-health surfaces",
	);
	console.log(
		"ok: non_constellation_python materializes SECURITY.md and no template-denied CI distribution path",
	);
	console.log(
		"ok: labels.yml is MATERIALIZE per class while staying out of the global default",
	);
	console.log("ok: a forbidden dest throws; an inherited dest drops");
} finally {
	process.chdir(origCwd);
}

// ── CG-ARC-01-BIRTH B1: one resolved distribution policy ─────────────────────
// The seed decisions live in policies/repo-classes.yml; the JavaScript only
// executes them. Positive and negative cases for the policy, the marker
// contract, operator-override reconciliation, the birth-obligation states and
// the documents that state the policy.
{
	const { validateDistributionPolicy, parseMarker } = require(
		"./repo-class-profile.js",
	);
	const B = require("./build-seed-payload.js");
	const doc = loadRepoClasses(fs);
	const clone = () => structuredClone(doc);

	// ── one owner: the JS constants are derived from the policy ────────────
	const dests = (cat) => doc.seed_categories[cat].destinations.map((d) => d.dest);
	assert.deepStrictEqual(
		[...B.DEFAULT_CATEGORIES],
		doc.classes[doc.default_class].seed_categories,
		"`all` is the default class's categories, owned by the policy",
	);
	assert.deepStrictEqual([...B.OPT_IN_CATEGORIES], ["labels"]);
	assert.deepStrictEqual(
		[...B.RETIRED_CATEGORIES],
		Object.keys(doc.retired_seed_categories),
	);
	assert.deepStrictEqual(
		[...B.ALL_CATEGORIES].sort(byName),
		Object.keys(doc.seed_categories).sort(byName),
		"every active category is selectable; no category exists only in JS",
	);
	assert.deepStrictEqual(
		[...B.COMMUNITY_HEALTH_MATERIALIZED],
		dests("community-health"),
	);
	assert.deepStrictEqual([...B.PR_TEMPLATES_MATERIALIZED], dests("pr-templates"));
	assert.deepStrictEqual(
		[...B.ISSUE_TEMPLATES_MATERIALIZED],
		dests("issue-templates"),
	);
	assert.deepStrictEqual(
		[...B.MANAGED_SEED_PATHS],
		[".github/CODEOWNERS", ".github/dependabot.yml"],
	);
	assert.strictEqual(B.MANAGED_OPT_OUT_MARKER, ".l9/no-sync");
	console.log(
		"ok: categories, destinations, the managed set and the opt-out marker are derived from the policy",
	);

	// ── plan equivalence (executable) ──────────────────────────────────────
	// A frozen copy of the category switch build-seed-payload.js carried at
	// .github@aa10386, before the decisions moved into the policy. For every
	// class, every explicit category and three repository shapes, the
	// policy-driven builder must emit the same destinations, in the same
	// order, with the same bytes. A difference here is a plan change and must
	// be named as an intended fix, never absorbed.
	{
		const { renderDependabot } = require("./render-dependabot.js");
		const { renderCoderabbit } = require("./render-coderabbit.js");
		const read = (f) => fs.readFileSync(f, "utf8");
		const legacy = (cats, repository, repoShape) => {
			const out = {};
			for (const cat of cats) {
				switch (cat) {
					case "codeowners":
						out[".github/CODEOWNERS"] = read("policies/CODEOWNERS");
						break;
					case "dependabot":
						out[".github/dependabot.yml"] = renderDependabot({ fs, shape: repoShape });
						break;
					case "coderabbit":
						out[".coderabbit.yaml"] = renderCoderabbit({ fs });
						break;
					case "governance":
						out[".github/workflows/governance.yml"] = read("policies/governance-caller.yml");
						break;
					case "labels":
						out[".github/labels.yml"] = read(".github/labels.yml");
						break;
					case "community-health":
						out["SECURITY.md"] = B.applyRepoPlaceholders(read("SECURITY.md"), repository);
						break;
					case "issue-templates":
						for (const f of [
							".github/ISSUE_TEMPLATE/1-bug.yml",
							".github/ISSUE_TEMPLATE/2-feature.yml",
							".github/ISSUE_TEMPLATE/3-task.yml",
							".github/ISSUE_TEMPLATE/4-incident.yml",
							".github/ISSUE_TEMPLATE/ci-failure.yml",
							".github/ISSUE_TEMPLATE/gov-violation.yml",
							".github/ISSUE_TEMPLATE/config.yml",
						])
							out[f] = B.applyRepoPlaceholders(read(f), repository);
						break;
					case "pr-templates":
						for (const f of [
							".github/pull_request_template.md",
							".github/PULL_REQUEST_TEMPLATE/release.md",
						])
							out[f] = read(f);
						break;
					default:
						throw new Error(`legacy switch has no category ${cat}`);
				}
			}
			return out;
		};
		const shapes = [
			shapeFromRoot({ names: [] }),
			shapeFromRoot({ names: ["package.json"] }),
			shapeFromRoot({
				names: ["uv.lock", "pyproject.toml", ".pre-commit-config.yaml"],
				pyprojectText: '[project]\nname = "x"\n',
			}),
		];
		const repo = "Quantum-L9/plan-equivalence";
		let compared = 0;
		for (const shape of shapes) {
			for (const cat of B.ALL_CATEGORIES) {
				const want = legacy([cat], repo, shape);
				const got = B.buildSeedPayload({ fs, categories: [cat], repository: repo, repoShape: shape });
				assert.deepStrictEqual(Object.keys(got), Object.keys(want), `category ${cat}: destinations`);
				assert.deepStrictEqual(got, want, `category ${cat}: bytes`);
				compared += 1;
			}
			for (const name of Object.keys(doc.classes)) {
				const profile = resolveProfile(doc, name);
				const want = legacy(profile.seed_categories, repo, shape);
				applyProfile(want, profile);
				const got = B.buildSeedPayload({ fs, profile, repository: repo, repoShape: shape });
				assert.deepStrictEqual(Object.keys(got), Object.keys(want), `class ${name}: destinations`);
				assert.deepStrictEqual(got, want, `class ${name}: bytes`);
				compared += 1;
			}
		}
		assert.strictEqual(compared, 3 * (B.ALL_CATEGORIES.length + Object.keys(doc.classes).length));
		console.log(
			`ok: plan equivalence — ${compared} class/category × shape plans are byte-identical to the pre-policy switch (.github@aa10386)`,
		);
	}

	// ── policy validation: negative cases ──────────────────────────────────
	const rejects = (mutate, re, why) => {
		const d = clone();
		mutate(d);
		assert.throws(() => validateDistributionPolicy(d, "policy"), re, why);
	};
	assert.doesNotThrow(() => validateDistributionPolicy(clone(), "policy"));
	rejects(
		(d) => d.classes.default.seed_categories.push("nope"),
		/class default names undefined seed category nope/,
		"a class cannot name a category the catalog does not define",
	);
	rejects(
		(d) => {
			d.seed_categories.labels.destinations[0].dest = ".github/CODEOWNERS";
		},
		/\.github\/CODEOWNERS is written by both codeowners and labels/,
		"one destination, one category",
	);
	rejects(
		(d) => {
			d.seed_categories.codeowners.destinations[0].render = "dependabot";
		},
		/exactly one of source or render/,
		"one owner of a destination's bytes",
	);
	rejects(
		(d) => {
			delete d.seed_categories.codeowners.destinations[0].source;
		},
		/exactly one of source or render/,
	);
	rejects(
		(d) => {
			d.seed_categories.governance.destinations[0].realization = "overwrite";
		},
		/unknown realization overwrite/,
		"no realization outside managed / missing_only",
	);
	rejects(
		(d) => {
			d.seed_categories.governance.destinations[0].transform = "eval";
		},
		/unknown transform eval/,
	);
	rejects(
		(d) => {
			d.retired_seed_categories.labels = "x";
		},
		/labels is both active and retired/,
	);
	rejects(
		(d) => {
			d.profile_resolution.unknown_class_defaults = true;
		},
		/unknown_class_defaults must be false/,
		"the policy cannot re-enable the silent default",
	);
	rejects(
		(d) => {
			d.profile_resolution.precedence = [
				"operator_override",
				"marker",
				"overrides",
				"default_class",
			];
		},
		/precedence must be marker > operator_override/,
		"an operator override never outranks the repository's declaration",
	);
	rejects(
		(d) => {
			d.profile_resolution.operator_override.grants_authority = true;
		},
		/must not grant authority/,
	);
	rejects((d) => {
		delete d.surfaces.materialize.realizations.managed.opt_out_marker;
	}, /opt_out_marker/);
	rejects((d) => {
		d.birth_obligations.states = [];
	}, /birth_obligations declares no states/);
	console.log(
		"ok: policy validation refuses undefined categories, double writers, double owners, unknown realizations/transforms, re-enabled defaults and reordered precedence",
	);

	// ── marker contract ────────────────────────────────────────────────────
	const contract = doc.profile_resolution.marker;
	const full =
		"schema: l9.org-birth-profile-marker/v1\nprofile: non_constellation_python\nauthority: Quantum-L9/.github\n";
	assert.deepStrictEqual(parseMarker(full, contract), {
		profile: "non_constellation_python",
		error: null,
	});
	// AUDIT PIN (#319 criterion 4): no marker .github@aa10386 refused may
	// resolve. Frozen copy of aa10386's parseClassMarker; a null there was a
	// refusal ("declares no parseable profile").
	const parseClassMarkerAa10386 = (t) => {
		if (typeof t !== "string" || !t.trim()) return null;
		const m = /^profile:[ \t]*["']?([A-Za-z0-9_-]+)["']?[ \t]*$/m.exec(t);
		return m ? m[1] : null;
	};
	const refusedAtAa10386 = {
		"trailing comment": "profile: self_governed # note\n",
		"trailing comment, quoted": "profile: 'self_governed' # note\n",
		empty: "",
		"nested profile": "x:\n  profile: self_governed\n",
		"no profile": "schema: l9.org-birth-profile-marker/v1\n",
		"text after value": "profile: self_governed extra\n",
	};
	for (const [label, text] of Object.entries(refusedAtAa10386)) {
		assert.strictEqual(parseClassMarkerAa10386(text), null, `${label}: aa10386 refused`);
		const res = classForRepo(doc, "x", text);
		assert.strictEqual(res.name, null, `${label}: still refused`);
		assert.strictEqual(res.outcome, "refused", `${label}: outcome refused`);
		assert.strictEqual(parseClassMarker(text), null, `${label}: parseClassMarker null`);
	}
	// And every marker aa10386 resolved still resolves to the same class.
	for (const text of [
		"profile: self_governed\n",
		"profile: self_governed \t\n",
		"profile: 'self_governed'\n",
		'profile: "self_governed"\n',
		"profile: self_governed\r\n",
		"# header\nschema: l9.org-birth-profile-marker/v1\nprofile: default\n",
	]) {
		assert.strictEqual(classForRepo(doc, "x", text).name, parseClassMarkerAa10386(text));
	}
	// INTENDED FIX (finding b): Node read the FIRST `profile:` and
	// yaml.safe_load the LAST, so one marker named two classes.
	const dup = "profile: self_governed\nprofile: default\n";
	assert.match(parseMarker(dup, contract).error, /profile more than once/);
	// F05 (#319 audit): YAML reads `profile`, `"profile"`, `'profile'` and
	// `profile ` as one key, so every spelling counts toward the duplicate.
	const spellings = ["profile", '"profile"', "'profile'", "profile ", '"profile" '];
	for (const a of spellings) {
		for (const b of spellings) {
			const t = `${a}: default\n${b}: non_constellation_python\n`;
			const res = parseMarker(t, contract);
			assert.strictEqual(res.profile, null, `refused: ${JSON.stringify(t)}`);
			assert.match(res.error, /profile more than once/, JSON.stringify(t));
			assert.strictEqual(classForRepo(doc, "x", t).outcome, "refused");
		}
	}
	for (const t of [
		"schema: l9.org-birth-profile-marker/v1\n\"schema\": l9.org-birth-profile-marker/v1\nprofile: default\n",
		"profile: default\nauthority : Quantum-L9/.github\n'authority': Quantum-L9/.github\n",
	]) {
		assert.match(parseMarker(t, contract).error, /more than once/, JSON.stringify(t));
	}
	// A quoted contract key is still checked against the contract.
	assert.match(
		parseMarker('profile: default\n"schema": x/v9\n', contract).error,
		/declares schema x\/v9/,
	);
	// aa10386 read only the bare spelling: a profile declared only quoted or
	// padded stays refused, never resolved.
	for (const t of ['"profile": default\n', "'profile': default\n", "profile : default\n"]) {
		assert.strictEqual(parseClassMarkerAa10386(t), null);
		assert.strictEqual(classForRepo(doc, "x", t).outcome, "refused", JSON.stringify(t));
	}
	// F05-b (#319 audit): key forms this reader cannot match to YAML's
	// reading refuse rather than being skipped — YAML reads these as `profile`
	// (or, without a blank, as no mapping at all).
	const unreadable = {
		"hex escape": ['profile: default\n"\\x70rofile": non_constellation_python\n', /double-quoted key with an escape/],
		"unicode escape": ['profile: default\n"pro\\u0066ile": non_constellation_python\n', /double-quoted key with an escape/],
		"long unicode escape": ['profile: default\n"\\U00000070rofile": non_constellation_python\n', /double-quoted key with an escape/],
		"escape first": ['"\\x70rofile": non_constellation_python\nprofile: default\n', /double-quoted key with an escape/],
		"explicit key": ["profile: default\n? profile\n: non_constellation_python\n", /explicit \(\?\) key/],
		"explicit quoted key": ['profile: default\n? "profile"\n: non_constellation_python\n', /explicit \(\?\) key/],
		"tagged key": ["profile: default\n!!str profile: non_constellation_python\n", /tagged, anchored or aliased key/],
		"anchored key": ["profile: default\n&a profile: non_constellation_python\n", /tagged, anchored or aliased key/],
		"no blank after colon": ["profile:default\n", /profile with no blank after the colon/],
		"schema with no blank": ["schema:l9.org-birth-profile-marker/v1\nprofile: default\n", /schema with no blank after the colon/],
	};
	for (const [label, [t, why]] of Object.entries(unreadable)) {
		const res = parseMarker(t, contract);
		assert.strictEqual(res.profile, null, `${label}: refused`);
		assert.match(res.error, why, label);
		assert.strictEqual(classForRepo(doc, "x", t).outcome, "refused", label);
	}
	// An escaped double-quoted key refuses even when it is not a contract key:
	// the reader cannot tell what it decodes to.
	assert.strictEqual(parseMarker('"x\\y": 1\nprofile: default\n', contract).profile, null);
	// A space after the colon and CRLF still read.
	for (const t of ["profile: default\n", "profile:  default  \n", "profile: default\r\n"]) {
		assert.strictEqual(parseMarker(t, contract).profile, "default", JSON.stringify(t));
	}
	// DECLARED KIND 5 (#319 CTO ruling 06:16Z): a tab separating a contract key
	// from its value. aa10386 resolved it; PyYAML rejects the document.
	for (const t of ["profile:\tdefault\n", "profile:\tself_governed \t\n", "profile: default\nschema:\tl9.org-birth-profile-marker/v1\n"]) {
		assert.match(parseMarker(t, contract).error, /with a tab after the colon/, JSON.stringify(t));
		assert.strictEqual(classForRepo(doc, "x", t).outcome, "refused");
	}
	assert.strictEqual(parseClassMarkerAa10386("profile:\tdefault\n"), "default");
	// DECLARED KIND 6: any line YAML would not read as an entry of one block
	// mapping (a non-contract key with no blank after its colon invalidates
	// the whole document). aa10386 read `profile` past all of these.
	const notAMapping = {
		"non-contract key, no blank": "born_at:2026-08-27T01:24:34+00:00\nprofile: default\n",
		"plain scalar line": "garbage\nprofile: default\n",
		"value holding ': '": "note: a: b\nprofile: default\n",
		"flow mapping value": "x: {a: 1}\nprofile: default\n",
		"block scalar": "x: |\n  text\nprofile: default\n",
		"top-level sequence item": "- a\nprofile: default\n",
		"tab indentation": "birth:\n\tt: 1\nprofile: default\n",
		"inconsistent indentation": "birth:\n  a: 1\n   b: 2\nprofile: default\n",
		"indent without a parent": "profile: default\n  x: 1\n",
		"unterminated quote": "profile: 'default\"\n",
		"second document": "profile: default\n---\nx: 1\n",
		"two leading document markers": "---\n---\nprofile: default\n",
		"tab after non-contract key": "x:\t1\nprofile: default\n",
	};
	for (const [label, t] of Object.entries(notAMapping)) {
		const res = parseMarker(t, contract);
		assert.strictEqual(res.profile, null, `${label}: refused`);
		assert.match(res.error, /would not read as a mapping entry/, label);
	}
	// DECLARED KIND 7 (#319 audit F05-c): quotes around the profile must be
	// one matched pair. aa10386 read `default'` as `default`; YAML reads the
	// plain scalar `default'`.
	for (const t of ["profile: default'\n", 'profile: default"\n', "profile: 'default\"\n", "schema: l9.org-birth-profile-marker/v1\nprofile: self_governed'\n", "profile: \"self_governed\n"]) {
		assert.strictEqual(parseMarker(t, contract).profile, null, JSON.stringify(t));
	}
	assert.strictEqual(parseMarker("profile: default'\n", contract).error, "declares profile with an unmatched quote");
	// DECLARED KIND 8: a plain profile that YAML 1.1 types is not a string to
	// yaml.safe_load, so it refuses. Quoted, it is a string and reads.
	for (const [v, type] of Object.entries({ null: "null", Null: "null", NULL: "null", true: "bool", False: "bool", yes: "bool", No: "bool", on: "bool", OFF: "bool", 123: "int", "-1": "int", "017": "int", "0x1F": "int", "0b101": "int", "1_0": "int", "0": "int", "2001-12-14": "date" })) {
		const res = parseMarker(`profile: ${v}\n`, contract);
		assert.strictEqual(res.profile, null, v);
		assert.strictEqual(res.error, `declares profile as a YAML ${type}, not a string`, v);
		assert.strictEqual(parseMarker(`profile: '${v}'\n`, contract).profile, v, `'${v}' is a string`);
	}
	// Plain values PyYAML 1.1 leaves as strings still read.
	for (const v of ["default", "self_governed", "08", "1e3", "y", "n", "Yes-no", "2001-12-1x", "non_constellation_python"]) {
		assert.strictEqual(parseMarker(`profile: ${v}\n`, contract).profile, v, v);
	}
	// Live org marker shapes (header comments, contract keys, a nested
	// `birth:` block, timestamps and SHAs) still resolve.
	for (const [t, want] of [
		["# Organization birth profile marker.\n#\n# comment: with colon\nschema: l9.org-birth-profile-marker/v1\nprofile: non_constellation_python\nauthority: Quantum-L9/.github\nrepository: Quantum-L9/l9-observability-core\ntemplate_sha: 496fa88ef517eb73d096c02f81dde088a0442b59\norg_profile_sha: 01b8531f122fee6b39876a6752e3fe4ce6a61674\nborn_at: 2026-08-27T01:24:34+00:00\n", "non_constellation_python"],
		["# header\nschema: l9.org-birth-profile-marker/v1\nprofile: org_seeded_self_governed\nauthority: Quantum-L9/.github\nrepository: Quantum-L9/l9-state\nbirth:\n  template_repository: Quantum-L9/l9-repo-template\n  template_sha: 923ae91457ea5fb1d0099bbf2a6b4128a7eb42bb\n  template_version: 2.3.0\n  org_policy_sha: 77587b7421b2e7cfad391e5036f531d8b5833e2b\n  born_at: 2026-11-15T16:14:16+00:00\n", "org_seeded_self_governed"],
		["---\nprofile: default\nlist:\n  - a\n  - 'b'\n", "default"],
	]) {
		assert.strictEqual(parseMarker(t, contract).profile, want, JSON.stringify(t).slice(0, 60));
	}
	// Nested keys are not marker keys in any spelling.
	assert.strictEqual(
		parseMarker('profile: default\nbirth:\n  "profile": self_governed\n', contract).profile,
		"default",
	);
	assert.strictEqual(parseClassMarker(dup), null);
	assert.match(
		classForRepo(doc, "x", dup).error,
		/is present but declares profile more than once/,
	);
	assert.strictEqual(classForRepo(doc, "x", dup).outcome, "refused");
	assert.match(
		classForRepo(doc, "x", "schema: l9.org-birth-profile-marker/v9\nprofile: default\n").error,
		/declares schema l9\.org-birth-profile-marker\/v9, expected l9\.org-birth-profile-marker\/v1/,
	);
	assert.match(
		classForRepo(doc, "x", "profile: default\nauthority: someone-else/.github\n").error,
		/declares authority someone-else\/\.github, expected Quantum-L9\/\.github/,
	);
	assert.strictEqual(
		classForRepo(doc, "x", "profile: default\nauthority: someone-else/.github\n").name,
		null,
		"a refused marker never yields a class",
	);
	assert.strictEqual(classForRepo(doc, "x", full).outcome, "resolved");
	console.log(
		"ok: the marker contract refuses a duplicated key, a foreign schema and a foreign authority",
	);

	// ── outcomes and operator-override reconciliation ──────────────────────
	const sg = "profile: self_governed\n";
	let r = classForRepo(doc, "x", null, { markerError: "403" });
	assert.deepStrictEqual(
		[r.name, r.outcome],
		[null, "unresolved"],
		"an unreadable marker is unresolved, never absent",
	);
	assert.match(r.error, /unreadable \(403\)/);
	r = classForRepo(doc, "l9-ci-core", null, { markerError: "500", operatorClass: "default" });
	assert.strictEqual(r.outcome, "unresolved", "an override cannot paper over an unread marker");
	r = classForRepo(doc, "x", null, { operatorClass: "self_governed" });
	assert.deepStrictEqual(
		[r.name, r.source, r.outcome],
		["self_governed", "operator input", "resolved"],
	);
	r = classForRepo(doc, "l9-ci-core", null, { operatorClass: "default" });
	assert.deepStrictEqual(
		[r.name, r.source],
		["default", "operator input"],
		"with no marker, the operator override outranks the org override map",
	);
	r = classForRepo(doc, "x", sg, { operatorClass: "self_governed" });
	assert.deepStrictEqual([r.name, r.source, r.outcome], ["self_governed", "marker", "resolved"]);
	r = classForRepo(doc, "x", sg, { operatorClass: "default" });
	assert.deepStrictEqual(
		[r.name, r.outcome],
		[null, "refused"],
		"an override cannot widen a repository that declared self_governed",
	);
	assert.match(r.error, /operator override default disagrees with .* class self_governed/);
	r = classForRepo(doc, "x", null, { operatorClass: "defualt" });
	assert.deepStrictEqual([r.name, r.outcome], [null, "refused"]);
	assert.match(r.error, /operator override names unknown class defualt/);
	r = classForRepo(doc, "x", null);
	assert.deepStrictEqual([r.name, r.source, r.outcome], [null, "default", "resolved"]);
	console.log(
		"ok: resolution outcomes — unreadable is unresolved; an operator override must be defined, never overrules a marker, never covers an unread one",
	);

	// ── birth obligations map onto lifecycles.distribution ─────────────────
	// The same pinned PyYAML reader the governance report uses for semantics/.
	const { execFileSync } = require("node:child_process");
	const { pythonYamlParser } = require("./governance-report.js");
	const readYaml = (p) => pythonYamlParser(execFileSync)(fs.readFileSync(p));
	const stages = readYaml("semantics/lifecycle.yaml").lifecycles.distribution
		.stages;
	assert.ok(stages.length > 0, "lifecycles.distribution declares stages");
	const states = doc.birth_obligations.states;
	assert.deepStrictEqual(
		states.map((s) => s.state),
		["planned", "created", "remote_applied", "proposed", "reconciled", "conformance_verified"],
	);
	for (const s of states) {
		assert.ok(
			s.distribution_stage === null || stages.includes(s.distribution_stage),
			`${s.state} maps to unknown distribution stage ${s.distribution_stage}`,
		);
		assert.ok(typeof s.evidence === "string" && s.evidence, `${s.state} names its evidence`);
	}
	const stageOf = Object.fromEntries(states.map((s) => [s.state, s.distribution_stage]));
	assert.notStrictEqual(stageOf.proposed, stageOf.reconciled, "proposed is not reconciled");
	assert.strictEqual(stageOf.reconciled, "reconciled");
	assert.strictEqual(
		stageOf.conformance_verified,
		null,
		"conformance is not a distribution stage: a distribution receipt never stands in for it",
	);
	for (const rule of [
		"planned_is_not_distributed",
		"proposed_is_not_reconciled",
		"reconciled_is_not_conformance_verified",
		"forbid_in_the_plan_is_not_reconciliation_of_existing_repositories",
		"dry_run_claims_nothing_about_the_repository",
	]) {
		assert.ok(doc.birth_obligations.rules.includes(rule), rule);
	}
	console.log(
		"ok: birth obligations separate planned, proposed, reconciled and conformance-verified, on lifecycles.distribution stages",
	);

	// ── orthogonality: no ProductKind / RepositoryClass conflation ─────────
	const foreign = {
		kinds: Object.keys(readYaml("semantics/product_kinds.yaml").kinds || {}),
		classes:
			readYaml("semantics/repository_classes.yaml").catalog_status
				?.admitted_classes || [],
	};
	assert.ok(foreign.kinds.length && foreign.classes.length, "both catalogs read");
	for (const name of Object.keys(doc.classes)) {
		assert.ok(!foreign.kinds.includes(name), `birth profile ${name} is not a ProductKind`);
		assert.ok(!foreign.classes.includes(name), `birth profile ${name} is not a RepositoryClass`);
	}
	assert.strictEqual(doc.ownership.does_not_own.product_kind, "semantics/product_kinds.yaml");
	assert.strictEqual(
		doc.ownership.does_not_own.repository_class,
		"semantics/repository_classes.yaml",
	);
	console.log("ok: no birth profile shares a name with a ProductKind or a RepositoryClass");

	// ── forbidden destinations are never emitted by any class ──────────────
	const shape = shapeFromRoot({ names: [] });
	for (const name of Object.keys(doc.classes)) {
		const profile = resolveProfile(doc, name);
		const payload = B.buildSeedPayload({ fs, profile, repository: "Quantum-L9/x", repoShape: shape });
		for (const dest of Object.keys(payload)) {
			assert.strictEqual(matchPattern(profile.forbid, dest), null, `${name} emits forbidden ${dest}`);
		}
	}
	console.log("ok: no class's payload emits a destination its class forbids");

	// ── the documents state the policy ─────────────────────────────────────
	const births = fs.readFileSync("docs/REPO_BIRTH_PROFILES.md", "utf8");
	const dist = fs.readFileSync("docs/DISTRIBUTION.md", "utf8");
	const tick = (s) => [...s.matchAll(/`([^`]+)`/g)].map((m) => m[1]);
	for (const [name, cls] of Object.entries(doc.classes)) {
		const row = births.split("\n").find((l) => l.startsWith(`| \`${name}\` |`));
		assert.ok(row, `REPO_BIRTH_PROFILES.md has a class row for ${name}`);
		const cells = row.split(" | ");
		const listed = tick(cells[2]).filter((t) => Object.hasOwn(doc.seed_categories, t));
		assert.deepStrictEqual(
			listed,
			cls.seed_categories,
			`REPO_BIRTH_PROFILES.md lists ${name}'s seed_categories exactly`,
		);
		// Every non-org-CI forbid path is named in the row (finding: the doc
		// omitted biome.json / .biomeignore).
		for (const f of cls.forbid) {
			if (/^\.github\/(workflows|governance|codeql)|^\.l9\/ci-pin$|^scripts\/sync_ci_from_pack\.py$|^requirements-consumer-ci\.txt$/.test(f)) continue;
			assert.ok(tick(cells[4] || "").includes(f), `REPO_BIRTH_PROFILES.md row ${name} names forbid ${f}`);
		}
	}
	const osgCount = B.classSeedPaths({ fs, profile: resolveProfile(doc, "org_seeded_self_governed") }).length;
	assert.ok(
		births.includes(`Its ${osgCount} destinations are`),
		`REPO_BIRTH_PROFILES.md states org_seeded_self_governed's ${osgCount} destinations`,
	);
	assert.match(births, /\*\*marker > operator override > overrides > default_class\*\*/);
	assert.doesNotMatch(births, /\*\*marker > overrides > default_class\*\*/);
	for (const d of B.MANAGED_SEED_PATHS) {
		assert.ok(dist.includes(`\`${d}\``), `DISTRIBUTION.md names managed ${d}`);
	}
	for (const cat of Object.keys(doc.seed_categories)) {
		for (const d of doc.seed_categories[cat].destinations) {
			const named = d.dest.startsWith(".github/ISSUE_TEMPLATE/")
				? dist.includes(`\`${d.dest.split("/").pop()}\``)
				: dist.includes(`\`${d.dest}\``);
			assert.ok(named, `DISTRIBUTION.md names destination ${d.dest}`);
		}
	}
	for (const retired of B.RETIRED_CATEGORIES) {
		assert.ok(dist.includes(`\`${retired}\``), `DISTRIBUTION.md names retired ${retired}`);
	}
	// INTENDED FIX (finding f): .github/CODEOWNERS is seeded whatever the root.
	assert.doesNotMatch(dist, /skipped when the consumer already has a root `CODEOWNERS`/);
	assert.doesNotMatch(dist, /Every Monday the\s+sweep opens/, "the weekly cron is disabled");
	assert.doesNotMatch(dist, /This repository is private/, "this repository is public");
	console.log(
		"ok: REPO_BIRTH_PROFILES.md and DISTRIBUTION.md are validated against the policy (categories, forbids, counts, precedence, destinations, managed set)",
	);
}

// ── enforce-policies.yml: class reads fail closed (GAR G9, V18) ─────────────
// The real `script:` body runs against a stubbed API. A marker that cannot be
// read, or that declares an unknown class, must not be assessed as `default`
// (the widest mandatory set), and an unreadable mandatory file is not missing.
const enforceSuite = (async () => {
	const {
		loadScriptModule,
		makeCore,
		makeScopedRequire,
	} = require("./workflow-script-harness.js");
	const root = path.resolve(__dirname, "..");
	const enforce = loadScriptModule(
		path.join(root, ".github/workflows/enforce-policies.yml"),
		"enforce-policies-",
	);
	const MARKER = ".l9/org-birth-profile.yaml";
	const policies = {
		"policies/repo-settings.yml": { defaults: {} },
		"policies/mandatory-files.yml": {
			files: [
				{ path: ".github/CODEOWNERS", satisfied_by: ["CODEOWNERS"] },
				{ path: ".github/workflows/governance.yml" },
				{ path: "README.md" },
			],
		},
	};
	// `dryRun` is the DRY_RUN env the step receives. A scheduled run has no
	// inputs, so it gets 'false' (`inputs.dry_run || 'false'`) and APPLIES
	// settings: that is the mode a fail-open probe would damage.
	const runEnforceFull = async ({
		files = {},
		errors = {},
		dryRun = "true",
		settings,
		current = {},
	}) => {
		const scoped = makeScopedRequire(root);
		const pol = settings
			? { ...policies, "policies/repo-settings.yml": settings }
			: policies;
		const req = (m) =>
			m === "child_process"
				? {
						execSync: (cmd) =>
							JSON.stringify(
								pol[Object.keys(pol).find((p) => cmd.includes(p))],
							),
					}
				: scoped(m);
		const updates = [];
		const github = {
			paginate: async () => [
				{ name: "consumer-repo", archived: false, fork: false },
			],
			rest: {
				repos: {
					listForOrg: () => {},
					get: async () => ({ data: current }),
					update: async (args) => {
						updates.push(args);
						return { data: {} };
					},
					getContent: async ({ path: p }) => {
						if (errors[p])
							throw errorWith(
								new Error(`HTTP ${errors[p]}`),
								"status",
								errors[p],
							);
						if (p in files)
							return {
								data: {
									type: "file",
									content: Buffer.from(files[p]).toString("base64"),
								},
							};
						throw errorWith(new Error("Not Found"), "status", 404);
					},
				},
			},
		};
		const core = makeCore();
		const prev = process.cwd();
		const prevEnv = {
			DRY_RUN: process.env.DRY_RUN,
			FILTER: process.env.FILTER,
		};
		process.chdir(root);
		setEnv({ DRY_RUN: dryRun, FILTER: "" });
		try {
			await enforce(github, core, {}, req);
		} finally {
			process.chdir(prev);
			for (const [k, v] of Object.entries(prevEnv)) {
				if (v === undefined) delete process.env[k];
				else process.env[k] = v;
			}
		}
		// The summary table lists only non-compliant repositories.
		const row = core.tables
			.at(-1)
			.slice(1)
			.find((r) => r[0] === "consumer-repo");
		return {
			status: row ? row[1] : "compliant",
			updates,
			failures: core.failures,
		};
	};
	const runEnforce = async (opts) => (await runEnforceFull(opts)).status;

	// Marker 403: not absent, so no default-class assessment.
	let status = await runEnforce({ errors: { [MARKER]: 403 } });
	assert.match(
		status,
		/unresolved repo class: .*unreadable \(403\) — mandatory files not assessed/,
	);
	assert.doesNotMatch(
		status,
		/missing:/,
		"a 403 marker was assessed as the default class",
	);
	// Malformed / unknown declared class: reported, not widened to default.
	for (const text of ["profile: no_such_class\n", "garbage\n"]) {
		status = await runEnforce({ files: { [MARKER]: text } });
		assert.match(
			status,
			/unresolved repo class: .*— mandatory files not assessed/,
		);
		assert.doesNotMatch(status, /missing:/);
	}
	// Absent marker (404): default class, real absence is reported.
	status = await runEnforce({});
	assert.match(status, /missing: \.github\/CODEOWNERS/);
	assert.match(status, /missing: \.github\/workflows\/governance\.yml/);
	assert.match(status, /missing: README\.md/);
	// A declared class still waives what it must not carry.
	status = await runEnforce({
		files: {
			[MARKER]: "profile: non_constellation_python\n",
			".github/CODEOWNERS": "# org\n",
			"README.md": "# x\n",
		},
	});
	assert.strictEqual(status, "compliant");
	// A root CODEOWNERS meets the mandatory .github/CODEOWNERS entry (#208).
	status = await runEnforce({
		files: {
			CODEOWNERS: "* @owner\n",
			".github/workflows/governance.yml": "x",
			"README.md": "# x\n",
		},
	});
	assert.strictEqual(status, "compliant");
	assert.doesNotMatch(status, /missing: \.github\/CODEOWNERS/);
	// An unreadable mandatory file is unverified, not missing.
	status = await runEnforce({
		files: {
			".github/CODEOWNERS": "# org\n",
			".github/workflows/governance.yml": "x",
		},
		errors: { "README.md": 500 },
	});
	assert.match(status, /unverified: README\.md unreadable \(500\)/);
	assert.doesNotMatch(status, /missing: README\.md/);
	console.log(
		"ok: enforce-policies — unreadable/malformed marker is unresolved, never assessed as default; unreadable files are unverified, not missing",
	);

	// ── the opt-out probe fails closed (F1) ──────────────────────────────────
	// `.l9/no-policy-enforcement` gates a settings WRITE. Only a 404 means the
	// marker is absent; a 403/5xx is an unread opt-out, so the repository is
	// neither enforced nor reported compliant, and the run fails. Driven with
	// settings drift so a fail-open probe would be observable as repos.update.
	const OPT_OUT = ".l9/no-policy-enforcement";
	const drift = {
		settings: { defaults: { has_wiki: false } },
		current: { has_wiki: true },
	};
	const healthy = {
		".github/CODEOWNERS": "# org\n",
		".github/workflows/governance.yml": "x",
		"README.md": "# x\n",
	};
	for (const dryRun of ["false", "true"]) {
		// 'false' = scheduled run / Apply
		for (const code of [403, 500, 502]) {
			const r = await runEnforceFull({
				...drift,
				dryRun,
				files: healthy,
				errors: { [OPT_OUT]: code },
			});
			assert.deepStrictEqual(
				r.updates,
				[],
				`opt-out probe ${code} (DRY_RUN=${dryRun}) still called repos.update`,
			);
			assert.ok(
				r.status.startsWith(`BLOCKED: ${OPT_OUT} unreadable (${code})`),
				`opt-out probe ${code}: status ${r.status}`,
			);
			assert.doesNotMatch(r.status, /compliant|settings (fixed|drift)/);
			assert.strictEqual(
				r.failures.length,
				1,
				`opt-out probe ${code} must fail the run`,
			);
			assert.match(r.failures[0], /consumer-repo/);
		}
	}
	// 404 is a real absence: enforcement proceeds, a scheduled run applies.
	{
		const r = await runEnforceFull({
			...drift,
			dryRun: "false",
			files: healthy,
		});
		assert.deepStrictEqual(r.updates, [
			{ owner: "Quantum-L9", repo: "consumer-repo", has_wiki: false },
		]);
		assert.strictEqual(r.status, "settings fixed: has_wiki");
		assert.deepStrictEqual(r.failures, []);
		const preview = await runEnforceFull({
			...drift,
			dryRun: "true",
			files: healthy,
		});
		assert.deepStrictEqual(preview.updates, []);
		assert.match(preview.status, /settings drift: has_wiki=true→false/);
	}
	// A present marker is an honoured opt-out: no write, no failure.
	for (const dryRun of ["false", "true"]) {
		const r = await runEnforceFull({
			...drift,
			dryRun,
			files: { ...healthy, [OPT_OUT]: "" },
		});
		assert.deepStrictEqual(r.updates, []);
		assert.strictEqual(r.status, "opted out");
		assert.deepStrictEqual(r.failures, []);
	}
	console.log(
		"ok: enforce-policies — opt-out probe 403/5xx blocks the repo (no repos.update, run fails); 404 enforces; a present marker opts out",
	);
})().catch((e) => {
	console.error(e);
	process.exit(1);
});

// ── Mandatory-file coverage for preflight-scheduled.yml (#151) ──────────────
// Class-aware, read-only: marker > override > default, class waivers and the
// policy's repo exceptions, exactly as enforce-policies.yml enforces them. An
// unread path is unobserved (never present, never missing) and an unresolved
// class is never assessed as `default`. Chained after the enforce-policies
// suite: both chdir around awaited workflow scripts, so running them
// concurrently races on the process cwd.
enforceSuite
	.then(async () => {
		const {
			VERDICTS,
			assessMandatoryFiles,
			summarizeMandatoryCoverage,
			describeMandatoryCoverage,
		} = require("./repo-class-profile.js");
		const {
			loadScriptModule,
			makeCore,
			makeScopedRequire,
		} = require("./workflow-script-harness.js");
		const root = path.resolve(__dirname, "..");
		const prevCwd = process.cwd();
		process.chdir(root);
		const doc = loadRepoClasses(fs);
		// The live policy, transcribed. Its text is asserted below so this fixture
		// cannot drift from policies/mandatory-files.yml unnoticed.
		const filesPolicy = {
			files: [
				{ path: ".github/CODEOWNERS", satisfied_by: ["CODEOWNERS"] },
				{ path: ".github/dependabot.yml" },
				{ path: ".github/workflows/governance.yml" },
				{ path: "README.md" },
			],
			exceptions: [
				{ repo: ".github", reason: "This IS the template source" },
				{
					repo: "Cursor-Governance",
					reason: "Policy SSOT — has its own governance model",
				},
			],
		};
		const policyText = fs.readFileSync("policies/mandatory-files.yml", "utf8");
		const escapeRegExp = (s) => s.replace(/[\\^$.*+?()[\]{}|]/g, "\\$&");
		for (const f of filesPolicy.files)
			assert.match(
				policyText,
				new RegExp(`^  - path: ${escapeRegExp(f.path)}$`, "m"),
			);
		assert.strictEqual(
			(policyText.match(/^ {2}- path: /gm) || []).length,
			filesPolicy.files.length,
			"fixture lists every mandatory path",
		);
		for (const e of filesPolicy.exceptions)
			assert.match(policyText, new RegExp(`repo: "${escapeRegExp(e.repo)}"`));
		assert.match(
			policyText,
			/^    satisfied_by:\n {6}- CODEOWNERS$/m,
			"the .github/CODEOWNERS entry is also satisfied by a root CODEOWNERS",
		);
		process.chdir(prevCwd);

		const MARKER = doc.marker_path;
		const ALL = [
			".github/CODEOWNERS",
			".github/dependabot.yml",
			".github/workflows/governance.yml",
			"README.md",
		];
		const httpError = (status) =>
			errorWith(new Error(`HTTP ${status}`), "status", status);
		// files: path -> text (present); errors: path -> HTTP status; else 404.
		const reader =
			({ files = {}, errors = {} }) =>
			async (p) => {
				if (errors[p]) throw httpError(errors[p]);
				return p in files ? files[p] : null;
			};
		const present = (paths, extra = {}) => ({
			...Object.fromEntries(paths.map((p) => [p, "x"])),
			...extra,
		});
		const assess = (repoName, r) =>
			assessMandatoryFiles({ doc, filesPolicy, repoName, readText: reader(r) });
		const verdicts = (a) =>
			Object.fromEntries(a.files.map((f) => [f.path, f.verdict]));

		// default (no marker, no override): every mandatory path is required.
		let a = await assess("consumer", { files: present(ALL) });
		assert.strictEqual(a.className, "default");
		assert.ok(a.files.every((f) => f.verdict === VERDICTS.PRESENT));

		// Genuine missing requirement: a default repo without dependabot.yml.
		a = await assess("consumer", {
			files: present(ALL.filter((p) => p !== ".github/dependabot.yml")),
		});
		assert.strictEqual(verdicts(a)[".github/dependabot.yml"], VERDICTS.MISSING);
		const missingSummary = summarizeMandatoryCoverage([a]);
		assert.deepStrictEqual(missingSummary.noncompliant, [
			{
				repo: "consumer",
				className: "default",
				missing: [".github/dependabot.yml"],
				unobserved: [],
			},
		]);
		assert.strictEqual(missingSummary.pct, 0);

		// A root CODEOWNERS meets the .github/CODEOWNERS entry (#208). Neither
		// file is still missing. An unreadable canonical path does not hide a
		// present root file, and a malformed alternate list fails closed.
		a = await assess("l9-meta-injector", {
			files: present(
				["CODEOWNERS", ".github/dependabot.yml", ".github/workflows/governance.yml", "README.md"],
			),
		});
		assert.strictEqual(verdicts(a)[".github/CODEOWNERS"], VERDICTS.PRESENT);
		assert.strictEqual(
			a.files.find((f) => f.path === ".github/CODEOWNERS").detail,
			"satisfied by CODEOWNERS",
		);
		assert.deepStrictEqual(summarizeMandatoryCoverage([a]).compliant, [
			"l9-meta-injector",
		]);
		a = await assess("consumer", {
			files: present(ALL.filter((p) => p !== ".github/CODEOWNERS")),
		});
		assert.strictEqual(verdicts(a)[".github/CODEOWNERS"], VERDICTS.MISSING);
		a = await assess("consumer", {
			files: present(["CODEOWNERS", ...ALL.filter((p) => p !== ".github/CODEOWNERS")]),
			errors: { ".github/CODEOWNERS": 403 },
		});
		assert.strictEqual(verdicts(a)[".github/CODEOWNERS"], VERDICTS.PRESENT);
		await assert.rejects(
			() =>
				assessMandatoryFiles({
					doc,
					filesPolicy: {
						files: [{ path: ".github/CODEOWNERS", satisfied_by: "CODEOWNERS" }],
					},
					repoName: "consumer",
					readText: reader({}),
				}),
			/unreadable satisfied_by/,
		);

		// non_constellation_python (marker): the governance caller is waived, the rest required.
		a = await assess("py-repo", {
			files: present(
				[".github/CODEOWNERS", ".github/dependabot.yml", "README.md"],
				{ [MARKER]: "profile: non_constellation_python\n" },
			),
		});
		assert.strictEqual(a.className, "non_constellation_python");
		assert.strictEqual(
			verdicts(a)[".github/workflows/governance.yml"],
			VERDICTS.WAIVED,
		);
		assert.deepStrictEqual(summarizeMandatoryCoverage([a]).compliant, [
			"py-repo",
		]);

		// self_governed (org override l9-ci-core): dependabot and the caller are
		// waived; the seeded .github/CODEOWNERS and README.md are required.
		a = await assess("l9-ci-core", {
			files: present(["README.md", ".github/CODEOWNERS"]),
		});
		assert.strictEqual(a.className, "self_governed");
		assert.deepStrictEqual(verdicts(a), {
			".github/CODEOWNERS": VERDICTS.PRESENT,
			".github/dependabot.yml": VERDICTS.WAIVED,
			".github/workflows/governance.yml": VERDICTS.WAIVED,
			"README.md": VERDICTS.PRESENT,
		});
		assert.deepStrictEqual(summarizeMandatoryCoverage([a]).compliant, [
			"l9-ci-core",
		]);
		// A class that waives every listed path is not applicable, not compliant.
		const narrow = await assessMandatoryFiles({
			doc,
			filesPolicy: { files: [{ path: ".github/dependabot.yml" }] },
			repoName: "l9-ci-core",
			readText: reader({}),
		});
		const naSummary = summarizeMandatoryCoverage([narrow]);
		assert.strictEqual(naSummary.notApplicable.length, 1);
		assert.strictEqual(naSummary.eligible, 0);

		// Cursor-Governance: policy exception, outside the denominator, never read.
		let reads = 0;
		a = await assessMandatoryFiles({
			doc,
			filesPolicy,
			repoName: "Cursor-Governance",
			readText: async () => {
				reads++;
				return null;
			},
		});
		assert.strictEqual(a.status, "exempt");
		assert.strictEqual(reads, 0, "an excepted repository is not probed");
		assert.ok(a.files.every((f) => f.verdict === VERDICTS.WAIVED));

		// 404 vs 403/500: only a 404 is missing.
		a = await assess("consumer", {
			files: present([".github/workflows/governance.yml"]),
			errors: { ".github/CODEOWNERS": 403, ".github/dependabot.yml": 500 },
		});
		assert.deepStrictEqual(verdicts(a), {
			".github/CODEOWNERS": VERDICTS.UNOBSERVED,
			".github/dependabot.yml": VERDICTS.UNOBSERVED,
			".github/workflows/governance.yml": VERDICTS.PRESENT,
			"README.md": VERDICTS.MISSING,
		});
		assert.match(a.files[0].detail, /unreadable \(403\)/);
		assert.match(a.files[1].detail, /unreadable \(500\)/);
		// All-unread but nothing missing: unobserved, in the denominator, not compliant.
		a = await assess("consumer", {
			files: present(["README.md", ".github/workflows/governance.yml"]),
			errors: { ".github/CODEOWNERS": 403, ".github/dependabot.yml": 500 },
		});
		let s = summarizeMandatoryCoverage([a]);
		assert.deepStrictEqual(s.compliant, []);
		assert.strictEqual(s.unobserved.length, 1);
		assert.strictEqual(s.eligible, 1);
		assert.strictEqual(describeMandatoryCoverage(s).level, "warn");

		// Malformed / unknown marker, and an unreadable marker: unresolved, never default.
		for (const r of [
			{ files: { [MARKER]: "garbage\n" } },
			{ files: { [MARKER]: "profile: no_such_class\n" } },
			{ errors: { [MARKER]: 403 } },
			{ errors: { [MARKER]: 500 } },
		]) {
			a = await assess("consumer", {
				...r,
				files: { ...present(ALL), ...(r.files || {}) },
			});
			assert.strictEqual(a.status, "unresolved");
			assert.ok(
				a.files.every((f) => f.verdict === VERDICTS.UNOBSERVED),
				"unresolved class assessed as a class",
			);
			s = summarizeMandatoryCoverage([a]);
			assert.deepStrictEqual(
				s.compliant,
				[],
				"all files present yet unresolved class counted compliant",
			);
			assert.strictEqual(s.unobserved.length, 1);
		}

		// Zero eligible repositories: no percentage, never 100%.
		const exemptOnly = await assessMandatoryFiles({
			doc,
			filesPolicy,
			repoName: "Cursor-Governance",
			readText: reader({}),
		});
		s = summarizeMandatoryCoverage([exemptOnly]);
		assert.strictEqual(s.eligible, 0);
		assert.strictEqual(s.pct, null);
		let d = describeMandatoryCoverage(s);
		assert.strictEqual(d.level, "warn");
		assert.match(d.line, /no eligible repositories .* compliance not computed/);
		assert.doesNotMatch(d.line, /100%/);
		s = summarizeMandatoryCoverage([]);
		assert.strictEqual(s.pct, null);
		assert.match(
			describeMandatoryCoverage(s).line,
			/no eligible repositories \(0 active/,
		);

		// An unreadable policy is reported, never scored.
		await assert.rejects(
			assessMandatoryFiles({
				doc,
				filesPolicy: {},
				repoName: "x",
				readText: reader({}),
			}),
			/no readable files list/,
		);
		await assert.rejects(
			assessMandatoryFiles({
				doc,
				filesPolicy: { files: [] },
				repoName: "x",
				readText: reader({}),
			}),
			/no readable files list/,
		);
		d = describeMandatoryCoverage(null, { policyError: "boom" });
		assert.strictEqual(d.level, "warn");
		assert.match(d.line, /UNOBSERVED — policy unreadable \(boom\)/);

		// Mixed org: denominator excludes the exempt repo, keeps the unobserved one.
		const mixed = [
			await assess("consumer-ok", { files: present(ALL) }),
			await assess("consumer-missing", {
				files: present(ALL.filter((p) => p !== "README.md")),
			}),
			await assess("consumer-403", {
				files: present(ALL.slice(1)),
				errors: { ".github/CODEOWNERS": 403 },
			}),
			await assess("l9-ci-core", {
				files: present(["README.md", ".github/CODEOWNERS"]),
			}),
			exemptOnly,
		];
		s = summarizeMandatoryCoverage(mixed);
		assert.deepStrictEqual(s.compliant, ["consumer-ok", "l9-ci-core"]);
		assert.strictEqual(s.eligible, 4);
		assert.strictEqual(s.pct, 50);
		d = describeMandatoryCoverage(s);
		assert.match(
			d.line,
			/^Mandatory-file compliance: 2\/4 eligible repos \(50%\) — 1 missing a required file, 1 unobserved, 1 exempt, 0 not applicable$/,
		);
		assert.strictEqual(d.sections.length, 3);

		// High compliance with partial access is still a warning: 19 demonstrably
		// compliant + 1 unobserved is 95%, and the unobserved repo stays listed.
		const partial = [];
		for (let i = 0; i < 19; i++)
			partial.push(await assess(`ok-${i}`, { files: present(ALL) }));
		partial.push(
			await assess("blind", {
				files: present(ALL.slice(1)),
				errors: { ".github/CODEOWNERS": 403 },
			}),
		);
		s = summarizeMandatoryCoverage(partial);
		assert.strictEqual(s.compliant.length, 19);
		assert.strictEqual(s.eligible, 20);
		assert.strictEqual(s.pct, 95);
		d = describeMandatoryCoverage(s);
		assert.strictEqual(
			d.level,
			"warn",
			">=90% with an unobserved repository must not be info",
		);
		assert.match(
			d.line,
			/19\/20 eligible repos \(95%\) — 0 missing a required file, 1 unobserved/,
		);
		assert.ok(
			d.sections.some((sec) =>
				/## Unobserved — not counted as compliant\n\n- `blind`: \.github\/CODEOWNERS unreadable \(403\)/.test(
					sec,
				),
			),
		);
		// ...and the same 95% with nothing unobserved is info, so the level tracks
		// the unobserved count, not the percentage alone.
		const full = partial.slice(0, 19);
		full.push(
			await assess("missing-one", {
				files: present(ALL.filter((p) => p !== "README.md")),
			}),
		);
		assert.strictEqual(
			describeMandatoryCoverage(summarizeMandatoryCoverage(full)).level,
			"info",
		);

		// Policy opt-out: enforce-policies.yml skips a repo carrying
		// .l9/no-policy-enforcement, so the preflight reads the same path.
		const { POLICY_OPT_OUT_PATH } = require("./repo-class-profile.js");
		assert.strictEqual(POLICY_OPT_OUT_PATH, ".l9/no-policy-enforcement");
		assert.ok(
			fs
				.readFileSync(
					path.join(root, ".github/workflows/enforce-policies.yml"),
					"utf8",
				)
				.includes(`path: '${POLICY_OPT_OUT_PATH}'`),
			"enforce-policies.yml probes the same opt-out path",
		);
		// Present: opted out, no mandatory-file read, outside the denominator.
		const seen = [];
		a = await assessMandatoryFiles({
			doc,
			filesPolicy,
			repoName: "opted",
			readText: async (p) => {
				seen.push(p);
				return p === POLICY_OPT_OUT_PATH ? "" : null;
			},
		});
		assert.strictEqual(a.status, "opted-out");
		assert.deepStrictEqual(
			seen,
			[POLICY_OPT_OUT_PATH],
			"an opted-out repository is not assessed",
		);
		assert.ok(a.files.every((f) => f.verdict === VERDICTS.WAIVED));
		// Absent (404): normal class-aware assessment, results unchanged.
		a = await assess("consumer", { files: present(ALL) });
		assert.strictEqual(a.status, "assessed");
		assert.strictEqual(a.className, "default");
		a = await assess("consumer", {
			files: present(ALL.filter((p) => p !== "README.md")),
		});
		assert.strictEqual(verdicts(a)["README.md"], VERDICTS.MISSING);
		// Unreadable (403/5xx): unobserved, in the denominator, never compliant.
		for (const status of [403, 500, 503]) {
			a = await assess("consumer", {
				files: present(ALL),
				errors: { [POLICY_OPT_OUT_PATH]: status },
			});
			assert.strictEqual(a.status, "unresolved");
			assert.match(
				a.reason,
				new RegExp(`no-policy-enforcement unreadable \\(${status}\\)`),
			);
			s = summarizeMandatoryCoverage([a]);
			assert.deepStrictEqual(s.compliant, []);
			assert.strictEqual(s.unobserved.length, 1);
			assert.strictEqual(s.eligible, 1);
			assert.strictEqual(describeMandatoryCoverage(s).level, "warn");
		}
		// No denominator inflation or deflation: an opt-out leaves the others' numbers alone.
		const withOptOut = [
			await assess("consumer-ok", { files: present(ALL) }),
			await assess("consumer-missing", {
				files: present(ALL.filter((p) => p !== "README.md")),
			}),
			await assess("opted", { files: { [POLICY_OPT_OUT_PATH]: "" } }),
		];
		s = summarizeMandatoryCoverage(withOptOut);
		assert.deepStrictEqual(s.compliant, ["consumer-ok"]);
		assert.strictEqual(s.eligible, 2);
		assert.strictEqual(s.pct, 50);
		assert.deepStrictEqual(
			s.optedOut.map((r) => r.repo),
			["opted"],
		);
		d = describeMandatoryCoverage(s);
		assert.match(
			d.line,
			/^Mandatory-file compliance: 1\/2 eligible repos \(50%\) — 1 missing a required file, 0 unobserved, 0 exempt, 0 not applicable, 1 opted out$/,
		);
		assert.ok(
			d.sections.some((sec) =>
				/outside the denominator\n\n- `opted`: \.l9\/no-policy-enforcement present/.test(
					sec,
				),
			),
		);
		// Opt-out alone is not 100%.
		s = summarizeMandatoryCoverage([withOptOut[2]]);
		assert.strictEqual(s.pct, null);
		console.log(
			"ok: preflight coverage — 95% with one unobserved repo warns and lists it; opt-out present skips, 404 assesses, 403/5xx unobserved",
		);
		console.log(
			"ok: preflight coverage — default / non_constellation_python / self_governed / Cursor-Governance exception resolve via the shared class profile",
		);
		console.log(
			"ok: preflight coverage — 404 is missing, 403/500 unobserved; malformed/unknown/unreadable marker unresolved; zero eligible is not 100%",
		);

		// ── the real preflight-scheduled.yml script, against a stubbed API ──────
		const preflight = loadScriptModule(
			path.join(root, ".github/workflows/preflight-scheduled.yml"),
			"preflight-",
		);
		const runPreflight = async (repos) => {
			const scoped = makeScopedRequire(root);
			const req = (m) =>
				m === "child_process"
					? { execSync: () => JSON.stringify(filesPolicy) }
					: scoped(m);
			const created = [];
			const github = {
				paginate: async () =>
					Object.keys(repos).map((name) => ({
						name,
						archived: false,
						fork: false,
					})),
				rest: {
					repos: {
						listForOrg: () => {},
						get: async () => ({ data: { private: false } }),
						getContent: async ({ repo, path: p }) => {
							const r = repos[repo];
							if (r.errors?.[p]) throw httpError(r.errors[p]);
							if (r.files && p in r.files)
								return {
									data: {
										type: "file",
										content: Buffer.from(r.files[p]).toString("base64"),
									},
								};
							throw httpError(404);
						},
					},
					actions: {
						getGithubActionsPermissionsOrganization: async () => ({
							data: { allowed_actions: "all" },
						}),
					},
					issues: {
						listForRepo: async () => ({ data: [] }),
						create: async (args) => {
							created.push(args);
							return { data: { number: 1 } };
						},
						update: async () => ({ data: {} }),
					},
				},
			};
			const core = makeCore();
			const prev = process.cwd();
			process.chdir(root);
			try {
				await preflight(github, core, {}, req);
			} finally {
				process.chdir(prev);
			}
			assert.strictEqual(created.length, 1);
			assert.deepStrictEqual(
				created[0].labels,
				["area:ops"],
				"issue identity unchanged",
			);
			assert.strictEqual(
				created[0].title,
				"Preflight: org configuration status",
			);
			return { body: created[0].body, warnings: core.warnings };
		};
		let run = await runPreflight({
			"Cursor-Governance": {},
			"l9-ci-core": {
				files: { "README.md": "# x", ".github/CODEOWNERS": "# org" },
			},
			"consumer-ok": { files: present(ALL) },
			"consumer-403": {
				files: present(ALL.slice(1)),
				errors: { ".github/CODEOWNERS": 403 },
			},
		});
		assert.match(
			run.body,
			/\*\*Mandatory-file compliance:\*\* 2\/3 eligible \(67%\)/,
		);
		assert.match(
			run.body,
			/\*\*Raw presence \(CODEOWNERS \+ dependabot, not compliance\):\*\* 1\/4/,
		);
		assert.match(
			run.body,
			/## Unobserved — not counted as compliant\n\n- `consumer-403`: \.github\/CODEOWNERS unreadable \(403\)/,
		);
		assert.match(run.body, /`Cursor-Governance`: mandatory-files exception/);
		assert.doesNotMatch(run.body, /Seeded:|Unseeded repos/);
		assert.ok(
			run.warnings.some((w) => /Mandatory-file compliance: 2\/3/.test(w)),
		);
		// The real script excludes a verified opt-out from the denominator and names it.
		run = await runPreflight({
			"consumer-ok": { files: present(ALL) },
			opted: { files: { ".l9/no-policy-enforcement": "" } },
			"opt-403": {
				files: present(ALL),
				errors: { ".l9/no-policy-enforcement": 403 },
			},
		});
		assert.match(
			run.body,
			/\*\*Mandatory-file compliance:\*\* 1\/2 eligible \(50%\)/,
		);
		assert.match(
			run.body,
			/- `opted`: \.l9\/no-policy-enforcement present — opted out of policy enforcement/,
		);
		assert.match(
			run.body,
			/- `opt-403`: \.l9\/no-policy-enforcement unreadable \(403\)/,
		);
		run = await runPreflight({ "Cursor-Governance": {} });
		assert.match(
			run.body,
			/\*\*Mandatory-file compliance:\*\* not computed — no eligible repos/,
		);
		assert.doesNotMatch(run.body, /NaN|100%/);
		console.log(
			"ok: preflight-scheduled.yml — real script reports class-aware compliance, raw presence separately, unobserved repos listed, zero-eligible not scored; issue identity unchanged",
		);
	})
	.catch((e) => {
		console.error(e);
		process.exit(1);
	});
