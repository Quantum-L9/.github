"use strict";

/**
 * The budgeted full suite declaration (campaign ci-core-analyze-01, lane X1).
 *
 * Core's pull-request expense judge (Quantum-L9/l9-ci-core
 * tools/pr_expense_guard.py) passes this repository's whole-suite `make test`
 * only when .l9/repo-workflow.json declares `pr_test_budget_seconds`, and
 * Core's run-repository-verification enforces it as the test phase's timeout
 * (l9-ci-core docs/repository-execution-runtime.md, "Budgeted full suite
 * (2026-12-01)"). This suite pins the repository side of that contract:
 *
 *   1. the contract declares the budget as an integer (not a bool, float or
 *      string) from 1 to 120, Core's ceiling, as its last key, in the same
 *      2-space form, with the three required keys unchanged;
 *   2. repo-test has no prerequisite, so `make test` cannot pull repo-setup
 *      (and its composer fetch) into the judged phase (shape V2);
 *   3. no recipe of the judged phase, and no shell script it follows, runs a
 *      git network operation (clone, fetch, pull, submodule): Core decision
 *      D3 keeps those failing under a budget, because a budget bounds time,
 *      never provenance.
 *
 * Read literally, without executing make, like the other ops/test-*.js
 * suites. Run from the Quantum-L9/.github repo root:
 *   node ops/test-pr-test-budget.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");
const read = (rel) => fs.readFileSync(path.join(root, rel), "utf8");

/** Core's ceiling, PR_TEST_BUDGET_CEILING_SECONDS in tools/l9_repo/contract.py. */
const CEILING = 120;
const BUDGET_KEY = "pr_test_budget_seconds";
const REQUIRED = {
	schema: "l9.repo-execution/v2",
	facade: "make-v1",
	required_phases: ["setup", "validate", "check", "test"],
};

/** The contract text must declare a valid budget, last, in canonical form. */
function assertBudgetDeclared(text) {
	const contract = JSON.parse(text);
	assert.deepStrictEqual(
		Object.keys(contract),
		[...Object.keys(REQUIRED), BUDGET_KEY],
		`.l9/repo-workflow.json keys must be the three required keys, then ${BUDGET_KEY}, last`,
	);
	for (const [key, value] of Object.entries(REQUIRED)) {
		assert.deepStrictEqual(contract[key], value, `${key} changed`);
	}
	const budget = contract[BUDGET_KEY];
	assert.ok(
		typeof budget === "number" && Number.isInteger(budget),
		`${BUDGET_KEY} must be an integer, got ${JSON.stringify(budget)}`,
	);
	// JSON.parse reads 60.0 and 6e1 as 60; Core's validator does not.
	assert.match(
		text,
		new RegExp(`"${BUDGET_KEY}": [1-9][0-9]*\\n`),
		`${BUDGET_KEY} must be written as a plain integer literal`,
	);
	assert.ok(
		budget >= 1 && budget <= CEILING,
		`${BUDGET_KEY} must be from 1 to ${CEILING}, got ${budget}`,
	);
	assert.strictEqual(
		text,
		`${JSON.stringify(contract, null, 2)}\n`,
		".l9/repo-workflow.json must keep its 2-space JSON form",
	);
	return budget;
}

/** The prerequisites of one target, from its rule line; the `##` comment is not one. */
function prerequisitesOf(mk, target) {
	const rules = mk
		.split("\n")
		.filter((line) => line.startsWith(`${target}:`) && !line.startsWith(`${target}:=`));
	assert.strictEqual(rules.length, 1, `expected exactly one ${target} rule line`);
	const afterColon = rules[0].slice(target.length + 1);
	const hash = afterColon.indexOf("#");
	return (hash === -1 ? afterColon : afterColon.slice(0, hash))
		.split(/[\s|]+/)
		.filter(Boolean);
}

/** The recipe lines (tab-indented) under one target definition. */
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

/** Shell code lines: whole-line comments dropped. */
const shellCode = (text) =>
	text
		.split("\n")
		.filter((line) => !/^\s*#/.test(line))
		.join("\n");

const GIT_NETWORK = /\bgit\b[^\n;&|)]*?\s(clone|fetch|pull|submodule)\b/;

/**
 * Every shell script the judged phase runs: the scripts named by the recipe,
 * then, transitively, the scripts each of those names. A name is resolved
 * against the repository root and against the naming script's directory
 * (`"${here}/x.sh"`); a name that resolves to no tracked file is not followed.
 */
function followedScripts(recipe, readRel = read, exists = (rel) => fs.existsSync(path.join(root, rel))) {
	const seen = new Set();
	const queue = [{ text: recipe, dir: "" }];
	while (queue.length > 0) {
		const { text, dir } = queue.shift();
		for (const match of shellCode(text).matchAll(/([\w./-]*?)([\w-]+\.sh)\b/g)) {
			const named = `${match[1]}${match[2]}`;
			const candidates = [path.posix.normalize(named), path.posix.join(dir, match[2])];
			const rel = candidates.find((c) => !c.startsWith("..") && !path.posix.isAbsolute(c) && exists(c));
			if (!rel || seen.has(rel)) continue;
			seen.add(rel);
			queue.push({ text: readRel(rel), dir: path.posix.dirname(rel) });
		}
	}
	return seen;
}

function assertNoGitNetwork(recipe, readRel = read, exists) {
	const sources = { "repo-test recipe": recipe };
	for (const rel of followedScripts(recipe, readRel, exists)) sources[rel] = readRel(rel);
	for (const [name, text] of Object.entries(sources)) {
		const hit = shellCode(text).match(GIT_NETWORK);
		assert.ok(
			!hit,
			`${name} runs \`git ${hit?.[1]}\` in the judged test phase; Core D3 keeps git network operations failing under a budget`,
		);
	}
	return Object.keys(sources);
}

const contractText = read(".l9/repo-workflow.json");
const mk = read("Repo.mk");

const budget = assertBudgetDeclared(contractText);
console.log(`ok: .l9/repo-workflow.json declares ${BUDGET_KEY}=${budget}, an integer from 1 to ${CEILING}, last`);

assert.deepStrictEqual(prerequisitesOf(mk, "repo-test"), [], "repo-test must have no prerequisite");
console.log("ok: repo-test has no prerequisite");

const walked = assertNoGitNetwork(recipeOf(mk, "repo-test"));
assert.ok(walked.includes("ops/validate-starters.sh"), "the walk did not reach ops/validate-starters.sh");
assert.ok(walked.includes("ops/composer-pin.sh"), "the walk did not reach ops/composer-pin.sh");
assert.ok(!walked.includes("ops/fetch-composer.sh"), "the judged phase reaches ops/fetch-composer.sh");
console.log(`ok: no git network operation in the judged test phase (${walked.length} sources walked)`);

// Negative controls: every invalid declaration must fail.
const contract = JSON.parse(contractText);
const render = (value) => `${JSON.stringify({ ...contract, [BUDGET_KEY]: value }, null, 2)}\n`;
for (const [label, text] of [
	["missing", `${JSON.stringify(REQUIRED, null, 2)}\n`],
	["0", render(0)],
	["-1", render(-1)],
	["121", render(CEILING + 1)],
	['"60"', render("60")],
	["true", render(true)],
	["60.5", render(60.5)],
	["60.0", render(60).replace(/: 60\n/, ": 60.0\n")],
	["not last", `${JSON.stringify({ [BUDGET_KEY]: 60, ...REQUIRED }, null, 2)}\n`],
	["facade changed", render(60).replace('"make-v1"', '"make-v2"')],
	["compact form", `${JSON.stringify({ ...contract, [BUDGET_KEY]: 60 })}\n`],
]) {
	assert.throws(() => assertBudgetDeclared(text), assert.AssertionError, `budget ${label} is not caught`);
}
assert.strictEqual(assertBudgetDeclared(render(1)), 1);
assert.strictEqual(assertBudgetDeclared(render(CEILING)), CEILING);

// Negative controls: shape V1, and a git network operation anywhere the walk reaches.
assert.throws(
	() => assert.deepStrictEqual(prerequisitesOf(mk.replace(/^repo-test: ##/m, "repo-test: repo-setup ##"), "repo-test"), []),
	assert.AssertionError,
	"repo-test: repo-setup is not caught",
);
const fake = {
	"ops/a.sh": 'here="$(dirname "$0")"\nbash "${here}/b.sh"\n',
	"ops/b.sh": "# git fetch in a comment is not a command\ngit -C \"$d\" fetch --depth 1 origin main\n",
	"ops/c.sh": "git -C \"$d\" init -q\ngit -C \"$d\" remote add origin x\n",
};
const fakeRead = (rel) => fake[rel];
const fakeExists = (rel) => rel in fake;
assert.throws(
	() => assertNoGitNetwork("\tbash ops/a.sh", fakeRead, fakeExists),
	assert.AssertionError,
	"a git fetch two scripts deep is not caught",
);
for (const op of ["clone https://x y", "pull", "submodule update --init"]) {
	assert.throws(
		() => assertNoGitNetwork(`\tgit ${op}`, fakeRead, fakeExists),
		assert.AssertionError,
		`git ${op} in the recipe is not caught`,
	);
}
assert.deepStrictEqual(assertNoGitNetwork("\tbash ops/c.sh", fakeRead, fakeExists), ["repo-test recipe", "ops/c.sh"]);

console.log("\nall pr_test_budget scenarios passed");
