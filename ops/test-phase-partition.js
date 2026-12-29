"use strict";

/**
 * The phase partition of Repo.mk, the repository-owned make-v1 implementation.
 *
 * repo-validate is the SHA-pin, recorded-ruleset (scripts/verify-pack.sh) and
 * semantic-foundation closure gate; it no longer runs the starter suite. repo-check does not re-run that audit and
 * does not run a local bytecode guard: tracked bytecode is a Core org check.
 * The SHA-pin audit runs once, in repo-validate.
 * repo-test runs ops/validate-starters.sh — the suite's only run, so a
 * starter-contract change is exercised exactly once across the phases Core
 * runs (setup and check on a pull request, validate and test nightly). The root Makefile facade routes validate, check
 * and test to those leaves and is never edited here.
 *
 * The witness also reads .github/workflows: a workflow that invoked the
 * suite directly would re-run it beside Core's required `test` phase, so the
 * partition is only pinned if no workflow names it.
 *
 * Read literally, without executing make, like the other ops/test-*.js
 * suites: the assertion is about the text the runner reads.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-phase-partition.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const read = (rel) => fs.readFileSync(path.join(root, rel), "utf8");

/** The recipe lines (tab-indented) under one target definition in Repo.mk. */
function recipeOf(mk, target) {
	const lines = mk.split("\n");
	const start = lines.findIndex((line) => line.startsWith(`${target}:`));
	assert.ok(start !== -1, `no ${target} recipe in Repo.mk`);
	const body = [];
	for (const line of lines.slice(start + 1)) {
		if (!line.startsWith("\t")) break;
		body.push(line);
	}
	return body.join("\n");
}

/** The three phase leaves, keyed by recipe text. */
function phaseRecipes(mk) {
	return Object.fromEntries(
		["repo-validate", "repo-check", "repo-test"].map((target) => [
			target,
			recipeOf(mk, target),
		]),
	);
}

const times = (text, needle) => text.split(needle).length - 1;

/** The one partition this repository runs under make-v1. */
function assertPartition(mk, facade) {
	const phases = phaseRecipes(mk);

	// The starter suite runs once: in repo-test, and in no other phase.
	assert.doesNotMatch(
		phases["repo-validate"],
		/ops\/validate-starters\.sh/,
		"repo-validate must not run the starter suite",
	);
	assert.doesNotMatch(
		phases["repo-check"],
		/ops\/validate-starters\.sh/,
		"repo-check must not run the starter suite",
	);
	assert.strictEqual(
		times(phases["repo-test"], "ops/validate-starters.sh"),
		1,
		"repo-test runs the starter suite exactly once",
	);

	// repo-validate keeps its pins and closure. repo-check re-runs neither
	// the SHA-pin audit nor the deleted bytecode guard. The audit runs once.
	assert.match(
		phases["repo-validate"],
		/ops\/audit-sha-pins\.sh/,
		"repo-validate keeps the SHA-pin audit",
	);
	assert.match(
		phases["repo-validate"],
		/scripts\/validate-semantics\.py/,
		"repo-validate keeps the semantic-foundation closure",
	);
	// scripts/verify-pack.sh is the only gate on the recorded canonical CI
	// ruleset (rulesets/l9-canonical-ci-required.json). It runs in one phase.
	const packRuns = Object.values(phases).reduce(
		(n, recipe) => n + times(recipe, "scripts/verify-pack.sh"),
		0,
	);
	assert.strictEqual(
		times(phases["repo-validate"], "bash scripts/verify-pack.sh"),
		1,
		"repo-validate runs scripts/verify-pack.sh",
	);
	assert.strictEqual(packRuns, 1, "scripts/verify-pack.sh runs in exactly one phase");
	assert.doesNotMatch(
		phases["repo-check"],
		/ops\/check-no-bytecode\.sh/,
		"repo-check must not run the deleted bytecode guard; Core owns that check",
	);
	assert.doesNotMatch(
		phases["repo-check"],
		/ops\/audit-sha-pins\.sh/,
		"repo-check must not re-run the SHA-pin audit",
	);
	const pinRuns = Object.values(phases).reduce(
		(n, recipe) => n + times(recipe, "ops/audit-sha-pins.sh"),
		0,
	);
	assert.strictEqual(pinRuns, 1, "the SHA-pin audit runs in exactly one phase");

	// The facade routes each make-v1 phase to its repository-owned leaf.
	assert.match(facade, /^validate: repo-validate ##/m);
	assert.match(facade, /^check: repo-check ##/m);
	assert.match(facade, /^test: repo-test ##/m);
}

/** Every workflow file, keyed by name, read as the runner reads it. */
function workflowTexts() {
	return Object.fromEntries(
		fs
			.readdirSync(path.join(root, ".github/workflows"))
			.filter((name) => name.endsWith(".yml"))
			.map((name) => [name, read(`.github/workflows/${name}`)]),
	);
}

/**
 * The suite's only run is repo-test. A workflow that invokes it directly
 * re-runs it beside Core's required `test` phase, which is the duplicate this
 * partition exists to remove.
 */
function assertNoWorkflowRunsTheSuite(workflows) {
	for (const [name, text] of Object.entries(workflows)) {
		assert.ok(
			!text.includes("ops/validate-starters.sh"),
			`${name} names the starter suite; repo-test is its only run`,
		);
	}
}

/**
 * The registration tool suites each re-run the semantic validator over a copy
 * of the tree (~170s together), so they are out of the required test phase.
 * They must still run somewhere: each one is named by registration-e2e.yml.
 */
const REGISTRATION_SUITES = [
	"ops/test-register-birth.py",
	"ops/test-register-org-repository.py",
	"ops/test-registry-admission.py",
	"ops/test-admit-profiles.py",
];
function assertRegistrationSuitesPlaced(starters, workflows) {
	const e2e = workflows["registration-e2e.yml"];
	assert.ok(e2e, "registration-e2e.yml is missing; the registration suites would run nowhere");
	for (const suite of REGISTRATION_SUITES) {
		assert.ok(
			!starters.includes(suite),
			`${suite} is back in ops/validate-starters.sh, the required test phase`,
		);
		assert.ok(e2e.includes(suite), `registration-e2e.yml does not run ${suite}`);
	}
}

/**
 * The tests that replay this repository's own admitted releases run in the test phase, which
 * Core runs at night, and in no phase or workflow a pull request reaches (founder decision
 * 2026-12-26). No push repeats the projection-admission suite its pull request ran.
 */
const ADMISSION_HISTORY = "ops/test-admission-history.py";
function assertAdmissionReplaysAreNightly(mk, starters, workflows) {
	assert.strictEqual(
		times(starters, `if python3 ${ADMISSION_HISTORY}`),
		1,
		`ops/validate-starters.sh runs ${ADMISSION_HISTORY} exactly once`,
	);
	assert.ok(
		!recipeOf(mk, "repo-validate").includes(ADMISSION_HISTORY),
		`repo-validate must not run ${ADMISSION_HISTORY}; the test phase does`,
	);
	for (const [name, text] of Object.entries(workflows)) {
		const run = text.split("\n").filter((line) => !line.trimStart().startsWith("#"));
		assert.ok(
			!run.join("\n").includes(ADMISSION_HISTORY),
			`${name} runs ${ADMISSION_HISTORY}; the nightly test phase is its only run`,
		);
	}
	const admission = workflows["projection-admission-tests.yml"];
	assert.match(admission, /\$\{SINCE:\+--since "\$SINCE"\}/, "a change replays every release");
	assert.match(
		admission,
		/admission-suite:\n(?:\s+#.*\n)*\s+if: github\.event_name == 'pull_request'\n/,
		"a push repeats the suite its pull request ran",
	);
}

/**
 * On a pull request and in the merge queue repo-validate leaves the projection-admission suite
 * to the admission-suite job (owner decision 2026-12-29); on every other CI event it still runs
 * it. ops/test-admission-suite-scope.py runs the recipe on each event; this pins its text.
 */
const ADMISSION_SUITE_RUN =
	"-m unittest discover -s .claude/skills/l9-projection-admission/tests";
function assertAdmissionSuiteLeftToItsJob(mk, workflows) {
	const recipe = recipeOf(mk, "repo-validate");
	assert.strictEqual(
		times(recipe, ADMISSION_SUITE_RUN),
		1,
		"repo-validate runs the projection-admission suite in one place, for the nightly",
	);
	const left = recipe.indexOf("pull_request|merge_group)");
	const otherwise = recipe.indexOf("\t  *)", left);
	assert.ok(
		left !== -1 && otherwise > left && recipe.indexOf(ADMISSION_SUITE_RUN) > otherwise,
		"repo-validate runs the projection-admission suite on a pull request or a merge group",
	);
	assert.match(
		recipe.slice(left, otherwise),
		/echo "[^"]*admission-suite job of \.github\/workflows\/projection-admission-tests\.yml/,
		"repo-validate does not say which job it leaves the suite to",
	);
	assert.match(
		workflows["projection-admission-tests.yml"],
		/^\s+python3 \.claude\/skills\/l9-projection-admission\/scripts\/run_admission_suite\.py /m,
		"the admission-suite job does not run the suite repo-validate leaves to it",
	);
}

/**
 * The SHA-pin audit, the semantic validator and verify-pack.sh run in repo-validate, which
 * Core runs at night (l9-ci-core docs/test-phase-nightly.md, 2026-12-26). One workflow job
 * runs the validator on a pull request, once: admission-suite. No other workflow runs any of
 * them.
 */
const VALIDATOR_RUN = /python3?\s+(\.\/)?scripts\/validate-semantics\.py/;
const SINGLE_RUN_INVOCATIONS = [
	/bash\s+(\.\/)?ops\/audit-sha-pins\.sh/,
	VALIDATOR_RUN,
	/bash\s+(\.\/)?scripts\/verify-pack\.sh/,
];
const VALIDATOR_WORKFLOW = "projection-admission-tests.yml";
function assertAdmissionJobValidates(workflows) {
	const text = workflows[VALIDATOR_WORKFLOW];
	const start = text.indexOf("\n  admission-suite:\n");
	const end = text.indexOf("\n  released-successors:\n");
	assert.ok(start !== -1 && end > start, `${VALIDATOR_WORKFLOW} has no admission-suite job`);
	const runs = (part) => (part.match(new RegExp(VALIDATOR_RUN, "g")) || []).length;
	assert.strictEqual(
		runs(text.slice(start, end)),
		1,
		"admission-suite runs the semantic validator exactly once; nothing else does on a pull request",
	);
	assert.strictEqual(
		runs(text),
		1,
		`${VALIDATOR_WORKFLOW} runs the semantic validator outside admission-suite`,
	);
}
function assertNoWorkflowReRunsAnalyze(workflows) {
	for (const [name, text] of Object.entries(workflows)) {
		for (const pattern of SINGLE_RUN_INVOCATIONS) {
			if (name === VALIDATOR_WORKFLOW && pattern === VALIDATOR_RUN) continue;
			assert.doesNotMatch(
				text,
				pattern,
				`${name} re-runs ${pattern}; it runs once, in repo-validate`,
			);
		}
	}
}

const mk = read("Repo.mk");
const facade = read("Makefile");
const starters = read("ops/validate-starters.sh");

assertPartition(mk, facade);
assertNoWorkflowRunsTheSuite(workflowTexts());
assertRegistrationSuitesPlaced(starters, workflowTexts());
assertAdmissionReplaysAreNightly(mk, starters, workflowTexts());
assertAdmissionSuiteLeftToItsJob(mk, workflowTexts());
assertNoWorkflowReRunsAnalyze(workflowTexts());
assertAdmissionJobValidates(workflowTexts());
console.log(
	"ok: repo-validate keeps the SHA-pin audit, scripts/verify-pack.sh and semantic closure, repo-check re-runs neither, the starter suite runs exactly once, in repo-test, no workflow names it or re-runs the pin audit, the admission-suite job runs the semantic validator once, and registration-e2e.yml runs the registration suites",
);

// Negative controls: a partition that moves a phase role must fail.
const suiteBack = mk.replace(
	"\tbash ops/audit-sha-pins.sh; \\\n",
	"\tbash ops/validate-starters.sh; \\\n\tbash ops/audit-sha-pins.sh; \\\n",
);
assert.notStrictEqual(suiteBack, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(suiteBack, facade),
	assert.AssertionError,
	"the starter suite back in repo-validate is not caught",
);

const suiteGone = mk.replace(
	"\t@$(USE_VENV) bash ops/validate-starters.sh",
	"\t@true",
);
assert.notStrictEqual(suiteGone, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(suiteGone, facade),
	assert.AssertionError,
	"the starter suite out of repo-test is not caught",
);

const guardBack = mk.replace(
	'\t@echo "repo-check: SHA-pin audit runs once in repo-validate; tracked bytecode is a Core org check"',
	"\t@bash ops/check-no-bytecode.sh",
);
assert.notStrictEqual(guardBack, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(guardBack, facade),
	assert.AssertionError,
	"the deleted bytecode guard back in repo-check is not caught",
);

const pinsTwice = mk.replace(
	'\t@echo "repo-check: SHA-pin audit runs once in repo-validate; tracked bytecode is a Core org check"',
	"\t@bash ops/audit-sha-pins.sh",
);
assert.notStrictEqual(pinsTwice, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(pinsTwice, facade),
	assert.AssertionError,
	"the SHA-pin audit run twice is not caught",
);

const packGone = mk.replace("\tbash scripts/verify-pack.sh; \\\n", "");
assert.notStrictEqual(packGone, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(packGone, facade),
	assert.AssertionError,
	"scripts/verify-pack.sh out of repo-validate is not caught",
);

assert.throws(
	() =>
		assertRegistrationSuitesPlaced(
			`${starters}\npython3 ops/test-register-birth.py\n`,
			workflowTexts(),
		),
	assert.AssertionError,
	"a registration suite back in the required test phase is not caught",
);
const withoutE2e = { ...workflowTexts() };
delete withoutE2e["registration-e2e.yml"];
assert.throws(
	() => assertRegistrationSuitesPlaced(starters, withoutE2e),
	assert.AssertionError,
	"registration suites that run nowhere are not caught",
);

const semanticsGone = mk.replace(
	'"$$PY" scripts/validate-semantics.py',
	'"$$PY" true',
);
assert.notStrictEqual(semanticsGone, mk, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(semanticsGone, facade),
	assert.AssertionError,
	"the semantic closure out of repo-validate is not caught",
);

const facadeMoved = facade.replace(
	"validate: repo-validate ##",
	"validate: repo-test ##",
);
assert.notStrictEqual(facadeMoved, facade, "negative control did not change its fixture");
assert.throws(
	() => assertPartition(mk, facadeMoved),
	assert.AssertionError,
	"a facade phase routed to the wrong leaf is not caught",
);

assert.throws(
	() =>
		assertNoWorkflowRunsTheSuite({
			"fixture.yml": "run: ops/validate-starters.sh\n",
		}),
	assert.AssertionError,
	"a workflow that runs the starter suite beside repo-test is not caught",
);

for (const fixture of [
	"run: bash ops/audit-sha-pins.sh\n",
	"run: |\n  python3 scripts/validate-semantics.py\n",
]) {
	assert.throws(
		() => assertNoWorkflowReRunsAnalyze({ "fixture.yml": fixture }),
		assert.AssertionError,
		`a workflow re-running a repo-validate check is not caught: ${fixture}`,
	);
}

for (const [label, text] of [
	["run on a pull request", mk.replace("pull_request|merge_group)", "merge_group)")],
	["run in the merge queue", mk.replace("pull_request|merge_group)", "pull_request)")],
	["dropped from the nightly", mk.replace(ADMISSION_SUITE_RUN, "-c pass")],
]) {
	assert.notStrictEqual(text, mk, "negative control did not change its fixture");
	assert.throws(
		() => assertAdmissionSuiteLeftToItsJob(text, workflowTexts()),
		assert.AssertionError,
		`the projection-admission suite ${label} is not caught`,
	);
}

const admissionYml = workflowTexts()[VALIDATOR_WORKFLOW];
const validatorLine = "run: python3 scripts/validate-semantics.py";
for (const [label, text] of [
	["dropped", admissionYml.replace(validatorLine, "run: true")],
	["run twice", `${admissionYml}\n      - ${validatorLine}\n`],
]) {
	assert.notStrictEqual(text, admissionYml, "negative control did not change its fixture");
	assert.throws(
		() => assertAdmissionJobValidates({ [VALIDATOR_WORKFLOW]: text }),
		assert.AssertionError,
		`the semantic validator ${label} in the admission workflow is not caught`,
	);
}

// The judged test phase reaches no network (central-core-analyze-v1, X0
// design step 2): repo-test has no prerequisite, so `make test` cannot pull
// repo-setup — and with it ops/fetch-composer.sh — back into the tree Core's
// budgeted expense judge reads. Shape V1 (`repo-test: repo-setup`) is the one
// Core proved fails. Prerequisites include order-only ones (after `|`); the
// `## help` comment is not a prerequisite.
/** The prerequisites of one target in a makefile, from its rule line. */
function prerequisitesOf(text, target) {
	const rules = text
		.split("\n")
		.filter((line) => line.startsWith(`${target}:`) && !line.startsWith(`${target}:=`));
	assert.strictEqual(rules.length, 1, `expected exactly one ${target} rule line`);
	const afterColon = rules[0].slice(target.length + 1);
	const hash = afterColon.indexOf("#");
	return (hash === -1 ? afterColon : afterColon.slice(0, hash))
		.split(/[\s|]+/)
		.filter(Boolean);
}

function assertTestPhaseHasNoPrerequisite(text) {
	assert.deepStrictEqual(
		prerequisitesOf(text, "repo-test"),
		[],
		"repo-test must have no prerequisite: `make setup` provides the composer and interpreter, the test phase never fetches",
	);
}

assertTestPhaseHasNoPrerequisite(mk);
console.log("ok: repo-test has no prerequisite, so the judged test phase cannot reach repo-setup's fetch");

// Negative controls: the V1 shape and an order-only prerequisite must fail.
for (const [label, fixture] of [
	["repo-test: repo-setup", mk.replace(/^repo-test: ##/m, "repo-test: repo-setup ##")],
	["repo-test: | repo-setup", mk.replace(/^repo-test: ##/m, "repo-test: | repo-setup ##")],
]) {
	assert.notStrictEqual(fixture, mk, `negative control did not change its fixture: ${label}`);
	assert.throws(
		() => assertTestPhaseHasNoPrerequisite(fixture),
		assert.AssertionError,
		`${label} is not caught`,
	);
}

// A "no network" claim about the test phase must be true. Repo.mk and
// ops/validate-starters.sh describe the required test phase as reaching no
// network; if either says so, no suite that phase runs may spawn curl or wget,
// open a node network module or call fetch(). (l9-pr-audit of #285@89cd2e5:
// ops/test-render-coderabbit.js still downloaded the CodeRabbit schema.)
/** The ops/test-*.js suites ops/validate-starters.sh runs, in its loop. */
function suitesRun(startersText) {
	return [...new Set(startersText.match(/ops\/test-[\w-]+\.js/g) || [])].filter(
		(rel) => fs.existsSync(path.join(root, rel)),
	);
}

/** Code lines of a JavaScript file: comment lines and audit-guard blocks dropped. */
const codeLines = (text) =>
	text
		.replace(/\/\/ audit-guard:start[\s\S]*?\/\/ audit-guard:end/g, "")
		.split("\n")
		.filter((line) => !/^\s*(\/\/|\*|\/\*\*)/.test(line))
		.join("\n");

const NETWORK_USES = [
	["a curl or wget spawn", /\b(?:spawn|spawnSync|execFile|execFileSync|tool)\(\s*["'`](?:curl|wget)["'`]/],
	["a node network module", /require\(\s*["'`](node:)?(https?|http2|net|tls|dgram)["'`]\s*\)/],
	["a fetch() call", /(?<![\w.])fetch\s*\(/],
];

function assertNoNetworkClaimHolds(claims, suites) {
	const claimed = Object.entries(claims).filter(([, text]) =>
		/\bno network\b/i.test(text),
	);
	if (claimed.length === 0) return;
	for (const [rel, text] of Object.entries(suites)) {
		for (const [label, pattern] of NETWORK_USES) {
			assert.doesNotMatch(
				codeLines(text),
				pattern,
				`${claimed.map(([p]) => p).join(" and ")} say the test phase reaches no network, but ${rel} (run by ops/validate-starters.sh) holds ${label}`,
			);
		}
	}
}

const suiteTexts = Object.fromEntries(
	suitesRun(starters)
		.filter((rel) => rel !== "ops/test-phase-partition.js")
		.map((rel) => [rel, read(rel)]),
);
assertNoNetworkClaimHolds({ "Repo.mk": mk, "ops/validate-starters.sh": starters }, suiteTexts);
console.log("ok: the test phase's no-network claim holds for every suite it runs");

// Negative and positive controls: a claim with a downloading suite fails; the
// same suite without the claim, or the claim with clean suites, passes.
const downloading = {
	"fixture.js": 'const r = spawnSync("curl", ["-sSL", url]);\n',
};
assert.throws(
	() => assertNoNetworkClaimHolds({ "Repo.mk": "# the test phase reaches no network\n" }, downloading),
	assert.AssertionError,
	"a no-network claim beside a downloading suite is not caught",
);
assertNoNetworkClaimHolds({ "Repo.mk": "# the test phase fetches nothing\n" }, downloading);
assertNoNetworkClaimHolds(
	{ "Repo.mk": "# the test phase reaches no network\n" },
	{ "fixture.js": "const x = readFileSync(p);\n" },
);

console.log("\nall phase partition scenarios passed");
