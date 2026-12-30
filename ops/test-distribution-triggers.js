"use strict";

/**
 * Trigger and credential contract of the two manual distribution workflows.
 *
 * continuous-sync.yml (Manual Update) is manual only: no schedule, no push,
 * no other event may start it, and its dispatch defaults to Preview.
 * seed-governance.yml stays a dispatch with its dry-run / seed modes.
 * Both run in the governance-distribution environment, which is where their
 * credentials live (CANONICAL_LAW §14); Manual Update's token step failed with
 * "Input required and not supplied: app-id" on every run while it did not.
 *
 * Read literally, without a YAML dependency, like workflow-script-harness.js:
 * the assertion is about the text the runner reads.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-distribution-triggers.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const path = require("node:path");

const root = path.resolve(__dirname, "..");

/** Lines of the top-level `on:` block, comments and blanks dropped. */
function onBlock(text) {
	const lines = text.split("\n");
	const start = lines.findIndex((l) => /^on:\s*(#.*)?$/.test(l));
	assert.ok(start !== -1, 'no top-level "on:" block');
	const block = [];
	for (const line of lines.slice(start + 1)) {
		if (/^\S/.test(line) && !line.startsWith("#")) break;
		if (line.trim() === "" || line.trim().startsWith("#")) continue;
		block.push(line);
	}
	return block;
}

/** Event names directly under `on:` (two-space indent). */
const events = (block) =>
	block.flatMap((l) => {
		const m = l.match(/^ {2}([A-Za-z_]+):/);
		return m ? [m[1]] : [];
	});

/** The indented body of a dispatch input, e.g. `dry_run:` or `mode:`. */
function input(block, name) {
	const header = `      ${name}:`;
	const i = block.findIndex((l) => l === header);
	assert.ok(i !== -1, `no workflow_dispatch input "${name}"`);
	const body = [];
	for (const l of block.slice(i + 1)) {
		if (l.match(/^\s*/)[0].length <= 6) break;
		body.push(l.trim());
	}
	return body;
}

const read = (rel) => fs.readFileSync(path.join(root, rel), "utf8");

// ── continuous-sync.yml: manual only, Preview by default ────────────────────
{
	const label = "continuous-sync.yml";
	const text = read(".github/workflows/continuous-sync.yml");
	const block = onBlock(text);

	assert.deepStrictEqual(
		events(block),
		["workflow_dispatch"],
		`${label}: workflow_dispatch must be the only trigger`,
	);
	for (const forbidden of [
		"schedule",
		"push",
		"cron",
		"pull_request",
		"workflow_run",
		"repository_dispatch",
		"workflow_call",
	]) {
		assert.ok(
			!block.some((l) =>
				new RegExp(String.raw`^\s*-?\s*${forbidden}:`).test(l),
			),
			`${label}: automatic trigger "${forbidden}" present`,
		);
	}
	console.log(
		`ok: ${label} — workflow_dispatch is the only trigger (no schedule, no push)`,
	);

	const dry = input(block, "dry_run");
	assert.ok(
		dry.includes("type: boolean"),
		`${label}: dry_run must be a boolean`,
	);
	assert.ok(
		dry.includes("default: true"),
		`${label}: dispatch must default to Preview`,
	);
	assert.ok(input(block, "repo_filter").includes("type: string"));
	// Only an explicit false reaches Apply; no fallback may default to writing.
	assert.ok(
		text.split("\n").some((l) => l.trim() === "DRY_RUN: ${{ inputs.dry_run }}"),
		`${label}: DRY_RUN must come from the input alone`,
	);
	assert.doesNotMatch(
		text,
		/DRY_RUN:.*\|\|/,
		`${label}: DRY_RUN must not carry a fallback`,
	);
	assert.match(
		text,
		/const DRY = process\.env\.DRY_RUN !== 'false';/,
		`${label}: Preview unless DRY_RUN is exactly "false"`,
	);
	console.log(
		`ok: ${label} — Preview is the default and the fail-closed state; Apply needs dry_run=false`,
	);

	assert.match(
		text,
		/^ {4}environment: governance-distribution\s*$/m,
		`${label}: job must run in governance-distribution`,
	);
	// client-id, not the deprecated app-id (D19; APP_TOKEN_PINS below).
	assert.match(text, /client-id: \$\{\{ vars\.GOVERNANCE_APP_ID \}\}/);
	assert.match(
		text,
		/private-key: \$\{\{ secrets\.GOVERNANCE_APP_PRIVATE_KEY \}\}/,
	);
	// Branch provenance is checked against the App's own bot identity.
	assert.match(text, /APP_SLUG: \$\{\{ steps\.token\.outputs\.app-slug \}\}/);
	assert.match(text, /github-token: \$\{\{ steps\.token\.outputs\.token \}\}/);
	assert.doesNotMatch(
		text,
		/secrets\.GH_TOKEN/,
		`${label}: credential must stay the governance App`,
	);
	console.log(
		`ok: ${label} — governance App credential read inside governance-distribution; provenance identity unchanged`,
	);

	assert.match(
		text,
		/^ {2}group: continuous-sync\s*$/m,
		`${label}: single fleet writer`,
	);
	assert.match(text, /^ {2}cancel-in-progress: false\s*$/m);
	assert.match(
		text,
		/^permissions:\n {2}contents: read\s*$/m,
		`${label}: GITHUB_TOKEN stays read-only`,
	);
	console.log(`ok: ${label} — one writer at a time; workflow token read-only`);
}

// ── seed-governance.yml: dispatch with dry-run and seed modes ───────────────
{
	const label = "seed-governance.yml";
	const text = read(".github/workflows/seed-governance.yml");
	const block = onBlock(text);

	assert.deepStrictEqual(
		events(block),
		["workflow_dispatch"],
		`${label}: workflow_dispatch must be the only trigger`,
	);
	const mode = input(block, "mode");
	assert.ok(mode.includes("type: choice"));
	assert.ok(
		mode.includes("options: [dry-run, seed]"),
		`${label}: modes must be dry-run and seed`,
	);
	assert.ok(
		mode.includes("default: dry-run"),
		`${label}: dispatch must default to dry-run`,
	);
	assert.match(text, /^ {4}environment: governance-distribution\s*$/m);
	assert.match(text, /SEED_MODE: \$\{\{ inputs\.mode \}\}/);
	// Managed files (CODEOWNERS, rendered dependabot.yml) are replaced with the
	// org version through the shared planner, honouring .l9/no-sync.
	assert.match(
		text,
		/MANAGED_SEED_PATHS/,
		`${label}: managed seed paths must be replaced`,
	);
	assert.match(
		text,
		/'\.l9\/no-sync'/,
		`${label}: .l9/no-sync must opt out of the replacement`,
	);
	assert.match(
		text,
		/selectSeedWrites\(payload, existingByPath, \{ managed \}\)/,
		`${label}: replacement goes through the shared planner`,
	);
	// The App's token cannot reach a repository outside the org: reported, and no
	// dispatch input promises to seed it (ops/test-seed-workflow-branch-guard.js).
	assert.match(
		text,
		/for \(const full of classes\.extra_targets \|\| \[\]\)[\s\S]{0,700}NOT_SEEDED/,
		`${label}: extra_targets outside the org are reported`,
	);
	assert.ok(!block.some((l) => /^ {6}extra_targets:/.test(l)));
	console.log(
		`ok: ${label} — dispatch only; dry-run (default) and seed modes; managed replacement; governance-distribution`,
	);
}

// ── auto-seed-new-repo.yml: repo_created + dispatch (weekly cron disabled) ────
{
	const label = "auto-seed-new-repo.yml";
	const text = read(".github/workflows/auto-seed-new-repo.yml");
	const block = onBlock(text);
	// Seeding stays behind a manual gate until a seed PR is proven green and
	// complete (operator decision 2026-11-05): the weekly sweep is disabled.
	assert.deepStrictEqual(
		events(block),
		["repository_dispatch", "workflow_dispatch"],
		`${label}: trigger set changed`,
	);
	assert.ok(
		!block.some((l) => /^\s+schedule:\s*$/.test(l) || /^\s+- cron:/.test(l)),
		`${label}: the weekly sweep stays disabled`,
	);
	// ADR-0019: the managed dependabot.yml is restored by the sweep, honouring .l9/no-sync.
	assert.match(
		text,
		/MANAGED_SEED_PATHS/,
		`${label}: managed seed paths must be restored`,
	);
	assert.match(
		text,
		/'\.l9\/no-sync'/,
		`${label}: .l9/no-sync must opt out of the restore`,
	);
	assert.match(
		text,
		/selectSeedWrites\(payload, existingByPath, \{ managed \}\)/,
		`${label}: restore goes through the shared planner`,
	);
	assert.ok(
		block.some((l) => /types: \[repo_created\]/.test(l)),
		`${label}: repo_created fast path must stay`,
	);
	const dry = input(block, "dry_run");
	assert.ok(
		dry.includes("type: boolean") && dry.includes("default: true"),
		`${label}: operator dispatch defaults to dry run`,
	);
	assert.match(text, /^ {4}environment: governance-distribution\s*$/m);
	assert.match(
		text,
		/^ {2}group: auto-seed-new-repo-\$\{\{ github\.event\.client_payload\.repository \|\| inputs\.target_repo \|\| 'sweep' \}\}\s*$/m,
		`${label}: births get a per-repository group (never cancel each other); sweeps share one`,
	);
	console.log(
		`ok: ${label} — weekly sweep with managed restore, repo_created, dry-run dispatch preserved`,
	);
}

// ── repo-birth-bootstrap.yml: birth chains file seeding (repo_created) ───────
// The auto-seed sweep is weekly; birth must not wait for it (ADR 0019).
{
	const label = "repo-birth-bootstrap.yml";
	const text = read(".github/workflows/repo-birth-bootstrap.yml");
	assert.match(
		text,
		/event_type: 'repo_created'/,
		`${label}: birth must dispatch repo_created to the seeder`,
	);
	assert.match(
		text,
		/createDispatchEvent\(/,
		`${label}: birth must dispatch, not only describe it`,
	);
	const chain =
		text.split("\n").find((l) => /^\s+if: .*success\(\)/.test(l)) || "";
	assert.match(
		chain,
		/inputs\.dry_run != true\b/,
		`${label}: dry run must be compared as a boolean, never a string`,
	);
	assert.doesNotMatch(
		chain,
		/'true'/,
		`${label}: a string 'true' never equals the boolean input, so a dry run would chain`,
	);
	// Evaluate the guard the way GitHub does for this one shape: a boolean input,
	// or null for repository_dispatch.
	const chains = (dry) => !(dry === true);
	assert.strictEqual(chains(true), false, `${label}: a dry run must not chain`);
	assert.strictEqual(chains(false), true);
	assert.strictEqual(
		chains(null),
		true,
		`${label}: a repository_dispatch birth (no input) chains`,
	);
	// Reads fail closed: only a 404 is absent (a swallowed 403 once classified a
	// repo `default` and passed FORBID on an unreadable path).
	assert.doesNotMatch(
		text,
		/catch \{\s*(?:\/\*[^*]*\*\/\s*)?\}|catch \{\s*return (?:false|null);/,
		`${label}: a read may not swallow every error as "absent"`,
	);
	assert.strictEqual(
		(text.match(/if \(e\.status === 404\) return (?:false|null);/g) || [])
			.length,
		2,
		`${label}: pathExists and readText treat only 404 as absent`,
	);
	console.log(
		`ok: ${label} — birth chains repo_created to auto-seed after attestation; dry run does not`,
	);
}

/**
 * The argument text of every `createDispatchEvent({ … })` call, by index scan
 * (no backtracking regex). A call whose closing `})` is missing fails loudly.
 */
function dispatchCallArgs(text) {
	const out = [];
	const open = "createDispatchEvent({";
	for (
		let at = text.indexOf("createDispatchEvent");
		at !== -1;
		at = text.indexOf("createDispatchEvent", at + 1)
	) {
		assert.ok(
			text.startsWith(open, at),
			"createDispatchEvent must be called with an object literal",
		);
		const close = text.indexOf("})", at + open.length);
		assert.ok(close !== -1, "unterminated createDispatchEvent call");
		out.push(text.slice(at + open.length, close));
	}
	return out;
}

// ── One PR-body renderer, one pin ────────────────────────────────────────────
// Seed and Manual Update PR bodies are composed by Cursor-Governance
// compose_pr_body.py at the same commit governance-pr.yml's body job runs, and
// the validate suite renders against it too. Every checkout must name it.
{
	const pinOf = (text) =>
		[
			...text.matchAll(
				/repository: Quantum-L9\/Cursor-Governance\n\s+ref: ([0-9a-f]{40})/g,
			),
		].map((m) => m[1]);
	const gov = read(".github/workflows/governance-pr.yml");
	const declared = (gov.match(
		/COMPOSER: Quantum-L9\/Cursor-Governance@([0-9a-f]{40})/,
	) || [])[1];
	assert.ok(
		declared,
		"governance-pr.yml must declare COMPOSER: Quantum-L9/Cursor-Governance@<sha>",
	);
	assert.deepStrictEqual(
		pinOf(gov),
		[declared],
		"governance-pr.yml checks the composer out at its declared pin",
	);
	for (const f of [
		"governance-pr.yml",
		"auto-seed-new-repo.yml",
		"seed-governance.yml",
		"continuous-sync.yml",
		"validate-starters-composer.yml",
	]) {
		const text = read(`.github/workflows/${f}`);
		if (f !== "governance-pr.yml") {
			assert.deepStrictEqual(
				pinOf(text),
				[declared],
				`${f}: the composer checkout must be the governance-pr.yml pin`,
			);
		}
		// The composer imports org_dotgithub at load: a checkout without it fails
		// at the first line, which is how a pin move broke it before.
		const sparse = text.match(
			/repository: Quantum-L9\/Cursor-Governance[\s\S]*?sparse-checkout: \|\n((?:\s+ops\/scripts\/\S+\n)+)/,
		);
		assert.ok(sparse, `${f}: the composer checkout must list its files`);
		const listed = new Set(sparse[1].trim().split(/\s+/));
		for (const need of [
			"ops/scripts/compose_pr_body.py",
			"ops/scripts/org_dotgithub.py",
		]) {
			assert.ok(listed.has(need), `${f}: the composer checkout misses ${need}`);
		}
	}
	const cacheKey = `key: l9-composer-${declared}`;
	for (const f of [
		"validate-starters-composer.yml",
		"governance-pr.yml",
	]) {
		assert.ok(
			read(`.github/workflows/${f}`).includes(cacheKey),
			`${f} must save or restore ${cacheKey}`,
		);
	}
	for (const f of [
		"auto-seed-new-repo.yml",
		"seed-governance.yml",
		"continuous-sync.yml",
	]) {
		const text = read(`.github/workflows/${f}`);
		assert.match(
			text,
			/renderSeedPrBody\(\{/,
			`${f}: PR bodies are composed, not hand-built`,
		);
		assert.doesNotMatch(
			text,
			/'## (Problem|Fix|Risk|Evidence|Gates)'/,
			`${f}: a hand-built PR body section is back`,
		);
	}
	console.log(
		"ok: seeders, Manual Update and validate compose PR bodies with the governance-pr.yml composer pin",
	);
}

// ── Retired: the push-driven org_template_updated fanout ────────────────────
// dispatch-template-update.yml pushed `repository_dispatch(org_template_updated)`
// to every seeded consumer on a template change. Drift is restored only by a
// dispatched Manual Update now; no workflow here may fan an event out again.
{
	const dir = path.join(root, ".github/workflows");
	assert.ok(
		!fs.existsSync(path.join(dir, "dispatch-template-update.yml")),
		"dispatch-template-update.yml is retired",
	);
	for (const f of fs.readdirSync(dir).filter((n) => /\.ya?ml$/.test(n))) {
		const text = read(`.github/workflows/${f}`);
		assert.doesNotMatch(
			text,
			/org_template_updated/,
			`${f}: the retired consumer sync event is back`,
		);
		// The only dispatch allowed is to this repository itself (birth chaining
		// repo_created to auto-seed); any other target is a consumer fanout.
		for (const args of dispatchCallArgs(text)) {
			const lines = args.split("\n").map((l) => l.trim());
			assert.ok(
				lines.includes("repo: context.repo.repo,"),
				`${f}: a consumer event fanout is back`,
			);
			assert.ok(
				lines.includes("owner: context.repo.owner,"),
				`${f}: a consumer event fanout is back`,
			);
			assert.match(
				args,
				/event_type: 'repo_created'/,
				`${f}: only repo_created may be self-dispatched`,
			);
		}
	}
	assert.doesNotMatch(
		read("Makefile"),
		/dispatch-template-update/,
		"Makefile still runs the retired dispatcher",
	);
	console.log(
		"ok: org_template_updated fanout retired — no workflow emits a consumer dispatch event (self repo_created only)",
	);
}

// ── Canonical governance caller pin ─────────────────────────────────────────
// The pinned commit: the merge of #176 on main, the commit carrying both
// reusable workflows the caller invokes. Choosing a successor is an operator
// decision; it changes this constant, the caller and the record together.
const GOVERNANCE_CALLER_PIN = "d632486ed5f2d4f7515eb89242b3a7a9123a41cb";

/**
 * The pin record is the one place a re-pin is written; both caller `uses:`
 * lines must name exactly the SHA it records. Returns that SHA, or throws.
 */
function checkCallerPin(caller, recordText) {
	const pins = [
		...caller.matchAll(
			/^\s*uses: Quantum-L9\/\.github\/\.github\/workflows\/(governance-(?:pr|issue)\.yml)@(\S+)/gm,
		),
	].map((m) => [m[1], m[2]]);
	const record = recordText.match(/^caller ([0-9a-f]{40})$/m);
	assert.ok(
		record,
		"ops/governance-v1-pin.txt must record `caller <40-hex sha>`",
	);
	assert.deepStrictEqual(
		pins,
		[
			["governance-pr.yml", record[1]],
			["governance-issue.yml", record[1]],
		],
		"both caller refs must pin the SHA recorded in ops/governance-v1-pin.txt",
	);
	return record[1];
}

{
	const caller = read("policies/governance-caller.yml");
	const recordText = read("ops/governance-v1-pin.txt");
	const pinned = checkCallerPin(caller, recordText);
	assert.strictEqual(
		pinned,
		GOVERNANCE_CALLER_PIN,
		"caller and record must pin exactly the composer read-token commit",
	);
	assert.match(caller, /pull-requests: write/);
	assert.match(caller, /issues: write/);

	// Negative controls: a record and a caller that disagree fail, in either
	// direction and on either `uses:` line; a moving tag is not a pin.
	const other = "1f42b33249310d59a270c05f30cbc75d663185e6";
	const firstUse = (text, sha) =>
		text.replace(
			`governance-pr.yml@${GOVERNANCE_CALLER_PIN}`,
			`governance-pr.yml@${sha}`,
		);
	const secondUse = (text, sha) =>
		text.replace(
			`governance-issue.yml@${GOVERNANCE_CALLER_PIN}`,
			`governance-issue.yml@${sha}`,
		);
	for (const [what, c, r] of [
		[
			"record names another sha",
			caller,
			recordText.replace(`caller ${GOVERNANCE_CALLER_PIN}`, `caller ${other}`),
		],
		["governance-pr.yml pins another sha", firstUse(caller, other), recordText],
		[
			"governance-issue.yml pins another sha",
			secondUse(caller, other),
			recordText,
		],
		[
			"caller uses the moving v1 tag",
			secondUse(firstUse(caller, "v1"), "v1"),
			recordText,
		],
		[
			"record is a moving tag",
			caller,
			recordText.replace(
				`caller ${GOVERNANCE_CALLER_PIN}`,
				"v1 7ed3ab8650583f6659a6caf061eae77dbd3ed1be",
			),
		],
	]) {
		assert.notStrictEqual(
			c + r,
			caller + recordText,
			`negative control "${what}" did not change its fixture`,
		);
		assert.throws(
			() => checkCallerPin(c, r),
			assert.AssertionError,
			`mismatch not caught: ${what}`,
		);
	}
	// A coordinated re-pin passes the agreement check but is not this pin.
	assert.notStrictEqual(
		checkCallerPin(
			firstUse(secondUse(caller, other), other),
			`caller ${other}\n`,
		),
		GOVERNANCE_CALLER_PIN,
	);
	console.log(
		`ok: governance caller and pin record both pin exactly ${GOVERNANCE_CALLER_PIN.slice(0, 8)}; a mismatch or moving tag fails; permissions unchanged`,
	);
}

// ── App token credentials live in the governance-distribution environment ──
// GOVERNANCE_APP_ID and GOVERNANCE_APP_PRIVATE_KEY are defined on that
// environment only (continuous-sync.yml header). A job that mints the App token
// without declaring it gets an empty app id and fails at the token step:
// sync-labels-all.yml and enforce-policies.yml failed every scheduled run from
// 2026-08 to 2026-11 with "The 'client-id' (or deprecated 'app-id') input must
// be set to a non-empty string" (D19, nightly CI report 2026-12-01).
//
// The pinned create-github-app-token versions, and whether each accepts
// `client-id` (read from that commit's action.yml; `app-id` there carries
// deprecationMessage "Use 'client-id' instead."). A pin missing from this map
// fails closed: read its action.yml and record it before using it.
const APP_TOKEN_PINS = {
	"64ab729a6294000f5aa4a4bc0b73d1f32bc45510": { version: "v3.3.0", clientId: true },
	// #282's pin. action.yml declares client-id and marks app-id deprecated; main.js
	// reads `getInput("client-id") || getInput("app-id")`, so both carry the same value.
	"f418cff399f7aef4c2f0ad47e25ca7a6abbdd6fc": { version: "v3.4.0", clientId: true },
	// The Dependabot bump of 2026-12-29 (#484). Checked against the upstream tag: this is
	// v3.5.0, and its action.yml still declares client-id and marks app-id deprecated.
	"acaece7d8da19e4b5d04e168913c70a76932682e": { version: "v3.5.0", clientId: true },
};
const APP_TOKEN_ENV = "governance-distribution";
// Either credential, read in property (vars.X) or index (vars['X']) form. Matched
// against the step's code only (see stripYamlComments): a name in a comment is no read.
const APP_CREDENTIAL = /\b(?:vars|secrets)(?:\.|\[\s*["'])GOVERNANCE_APP_(?:ID|PRIVATE_KEY)\b/;

// The last non-whitespace character before a scalar can start ("" is line start).
const SCALAR_START = new Set(["", ":", "-", "[", "{", ",", "?"]);

/**
 * One YAML line with its comment removed. A # starts a comment only outside
 * quotes and at line start or after whitespace; inside '...' or "..." it is content.
 * A quote opens a quoted scalar only where a scalar starts (line start, or after
 * one of : - [ { , ? and whitespace); elsewhere, as in Owner's, it is plain content.
 */
function stripYamlComment(line) {
	let quote = null;
	let prev = ""; // last non-whitespace character outside quotes
	for (let i = 0; i < line.length; i++) {
		const ch = line[i];
		if ((quote === '"' && ch === "\\") || (quote === "'" && ch === "'" && line[i + 1] === "'")) {
			i++; // a \ escape in "...", or '' (an escaped apostrophe) in '...'
		} else if (quote) {
			if (ch === quote) {
				quote = null;
				prev = ch;
			}
		} else if ((ch === '"' || ch === "'") && SCALAR_START.has(prev)) {
			quote = ch;
		} else if (ch === "#" && (i === 0 || /\s/.test(line[i - 1]))) {
			return line.slice(0, i);
		} else if (!/\s/.test(ch)) {
			prev = ch;
		}
	}
	return line;
}

/** YAML text with every comment removed (quote-aware, line by line). */
const stripYamlComments = (text) => text.split("\n").map(stripYamlComment).join("\n");

/** A YAML plain or quoted scalar as written after a key, trailing comment removed. */
function yamlScalar(raw) {
	let value = stripYamlComment(raw.trim()).trim();
	if (value.length >= 2 && (value[0] === '"' || value[0] === "'") && value.at(-1) === value[0]) {
		value = value.slice(1, -1);
	}
	return value;
}

/** A job header under jobs: ("  name:" with an optional trailing comment), else null. */
function jobHeader(line) {
	if (!line.startsWith("  ") || line[2] === " " || line[2] === "#") return null;
	const colon = line.indexOf(":");
	if (colon === -1) return null;
	const name = line.slice(2, colon);
	const rest = line.slice(colon + 1).trim();
	if (!/^[A-Za-z0-9_-]+$/.test(name) || (rest !== "" && !rest.startsWith("#"))) return null;
	return name;
}

/**
 * Every create-github-app-token step in one workflow text: its job, the job's
 * environment, the pinned sha and the step's own lines. Read literally.
 */
function appTokenSteps(text) {
	const lines = text.split("\n");
	const indentOf = (line) => line.length - line.trimStart().length;
	const jobsAt = lines.findIndex((line) => /^jobs:\s*$/.test(line));
	const steps = [];
	if (jobsAt === -1) return steps;
	const jobStarts = [];
	for (let i = jobsAt + 1; i < lines.length; i++) {
		const name = jobHeader(lines[i]);
		if (name) jobStarts.push({ name, at: i });
	}
	jobStarts.forEach((job, k) => {
		const end = k + 1 < jobStarts.length ? jobStarts[k + 1].at : lines.length;
		const body = lines.slice(job.at + 1, end);
		const envLine = body.findIndex((line) => /^ {4}environment:/.test(line));
		let environment = null;
		if (envLine !== -1) {
			const inline = yamlScalar(body[envLine].slice(body[envLine].indexOf(":") + 1));
			if (inline) {
				environment = inline;
			} else {
				const next = (body[envLine + 1] || "").trim();
				if (next.startsWith("name:")) environment = yamlScalar(next.slice("name:".length)) || null;
			}
		}
		body.forEach((line, i) => {
			// The complete reference: a recorded sha with a suffix must not match by prefix.
			const use = /uses:\s*actions\/create-github-app-token@(\S+)/.exec(line);
			if (!use) return;
			let start = i;
			while (start > 0 && !/^\s*- /.test(body[start])) start--;
			const dash = indentOf(body[start]);
			let stop = start + 1;
			while (stop < body.length && (body[stop].trim() === "" || indentOf(body[stop]) > dash)) stop++;
			steps.push({
				job: job.name,
				environment,
				sha: use[1],
				line: job.at + 2 + i,
				text: body.slice(start, stop).join("\n"),
			});
		});
	});
	return steps;
}

/** Violations of the App token contract across {file: text}. */
function appTokenViolations(workflows) {
	const out = [];
	for (const [file, text] of Object.entries(workflows)) {
		for (const step of appTokenSteps(text)) {
			const where = `${file}:${step.line} (job ${step.job})`;
			if (APP_CREDENTIAL.test(stripYamlComments(step.text)) && step.environment !== APP_TOKEN_ENV) {
				out.push(`${where} reads the governance App credentials without environment: ${APP_TOKEN_ENV}`);
			}
			const pin = APP_TOKEN_PINS[step.sha];
			if (!pin) {
				out.push(`${where} pins create-github-app-token@${step.sha}, which is not recorded in APP_TOKEN_PINS`);
			} else if (
				pin.clientId &&
				step.text.split("\n").some((line) => line.trimStart().startsWith("app-id:"))
			) {
				out.push(`${where} uses the deprecated app-id input; ${pin.version} accepts client-id`);
			}
		}
	}
	return out;
}

{
	const dir = path.join(root, ".github/workflows");
	const workflows = Object.fromEntries(
		fs
			.readdirSync(dir)
			.filter((name) => /\.ya?ml$/.test(name))
			.map((name) => [`.github/workflows/${name}`, read(`.github/workflows/${name}`)]),
	);
	const found = Object.values(workflows).flatMap(appTokenSteps);
	assert.ok(found.length > 0, "no create-github-app-token step found: the scan is broken");
	// One App, one credential. Three jobs once named a second App that nobody had
	// created, so none of them could ever mint a token (#475).
	for (const step of found) {
		for (const name of ["vars.GOVERNANCE_APP_ID", "secrets.GOVERNANCE_APP_PRIVATE_KEY"]) {
			assert.ok(
				stripYamlComments(step.text).includes(name),
				`job ${step.job} mints an App token without ${name}`,
			);
		}
	}
	const violations = appTokenViolations(workflows);
	assert.deepStrictEqual(
		violations,
		[],
		`App token contract violated:\n  ${violations.join("\n  ")}`,
	);
	console.log(
		`ok: ${found.length} create-github-app-token steps run in ${APP_TOKEN_ENV} and use client-id`,
	);
}

// ── Org secret GH_TOKEN is read-only; every write mints an App token ────────
// GH_TOKEN reads any Quantum-L9 repository and writes nothing. Each use is
// listed here by job and step, so a new one is classified before it merges, and
// a listed step may not write. Whatever writes takes a token of the governance
// App that names its repositories and holds exactly the permissions listed.
const READS_WITH_GH_TOKEN = [
	"auto-seed-new-repo.yml admit: Observe the repository",
	"profile-admission.yml admit: Clone the newborn, the factory, and its pinned compiler and catalog",
	"registry-completeness.yml check: actions/github-script",
	"repo-birth-bootstrap.yml register: Clone the newborn and the factory (full history)",
];
const TARGET = "inputs.target_repo || github.event.client_payload.repository";
const SEED_PERMISSIONS = {
	contents: "write",
	"pull-requests": "write",
	workflows: "write",
	administration: "read",
};
const PR_HERE = {
	repositories: ".github",
	permissions: { contents: "write", "pull-requests": "write" },
};
const WRITE_TOKENS = {
	"auto-seed-new-repo.yml": {
		"seed: token": {
			repositories: `\${{ ${TARGET} || '' }}`,
			permissions: SEED_PERMISSIONS,
		},
		"admit: pr-token": PR_HERE,
	},
	// No repositories: the dispatch seeder sweeps the whole installation.
	"seed-governance.yml": {
		"seed: token": { repositories: null, permissions: SEED_PERMISSIONS },
	},
	"repo-birth-bootstrap.yml": {
		"bootstrap: token": {
			repositories: `\${{ ${TARGET} }}`,
			permissions: { contents: "write", "pull-requests": "write" },
		},
		"bootstrap: settings-token": {
			repositories: `\${{ ${TARGET} }}`,
			permissions: { administration: "write" },
		},
		"bootstrap: dispatch-token": {
			repositories: ".github",
			permissions: { contents: "write" },
		},
		"register: pr-token": PR_HERE,
	},
	"profile-admission.yml": { "admit: pr-token": PR_HERE },
	"projection-admission-tests.yml": {
		"deliver-evidence: app": {
			repositories: "${{ github.event.repository.name }}",
			permissions: { contents: "write", "pull-requests": "write" },
		},
		"notify-consumers: app": {
			repositories: "${{ env.CONSUMERS }}",
			permissions: { contents: "write" },
		},
	},
	"registry-admission.yml": {
		"decide: app": {
			repositories: "${{ github.event.repository.name }}",
			permissions: { contents: "write" },
		},
	},
};

/** Every step under jobs:, as {job, name, text}; comments removed. */
function workflowSteps(text) {
	const lines = stripYamlComments(text).split("\n");
	const steps = [];
	let job = null;
	for (const line of lines.slice(
		lines.findIndex((l) => /^jobs:\s*$/.test(l)) + 1,
	)) {
		const header = jobHeader(line);
		if (header) job = header;
		else if (/^ {6}- /.test(line)) steps.push({ job, lines: [line] });
		else if (steps.length && steps.at(-1).job === job)
			steps.at(-1).lines.push(line);
	}
	return steps.map((step) => {
		const body = step.lines.join("\n");
		const key = (k) => {
			const at = step.lines.find(
				(l) => l.startsWith(`      - ${k}: `) || l.startsWith(`        ${k}: `),
			);
			return at ? yamlScalar(at.slice(at.indexOf(":") + 1)) : "";
		};
		return {
			job: step.job,
			id: key("id"),
			name: key("name") || key("uses").split("@")[0],
			text: body,
		};
	});
}

const GH_TOKEN_USE = /secrets(?:\.|\[\s*["'])GH_TOKEN\b/g;
const uses = (text) => (text.match(GH_TOKEN_USE) || []).length;

/** `file job: step` for every step that reads the org secret GH_TOKEN. */
const ghTokenReads = (file, text) =>
	workflowSteps(text)
		.filter((step) => uses(step.text) > 0)
		.map((step) => ({
			at: `${file} ${step.job}: ${step.name}`,
			text: step.text,
		}));

/** {`job: id`: {repositories, permissions}} for every App token step. */
const mintedTokens = (text) =>
	Object.fromEntries(
		workflowSteps(text)
			.filter((step) => step.text.includes("actions/create-github-app-token@"))
			.map((step) => {
				const inputs = [...step.text.matchAll(/^ {10}([a-z-]+): (.*)$/gm)].map(
					(m) => [m[1], yamlScalar(m[2])],
				);
				return [
					`${step.job}: ${step.id}`,
					{
						repositories: (inputs.find(([k]) => k === "repositories") || [
							null,
							null,
						])[1],
						permissions: Object.fromEntries(
							inputs
								.filter(([k]) => k.startsWith("permission-"))
								.map(([k, v]) => [k.slice("permission-".length), v]),
						),
					},
				];
			}),
	);

{
	const dir = path.join(root, ".github/workflows");
	const files = fs
		.readdirSync(dir)
		.filter((name) => /\.ya?ml$/.test(name))
		.sort();
	const reads = files.flatMap((name) =>
		ghTokenReads(name, read(`.github/workflows/${name}`)),
	);
	assert.deepStrictEqual(
		reads.map((r) => r.at),
		READS_WITH_GH_TOKEN,
		"GH_TOKEN is read-only: classify a new use here, or mint an App token for a write",
	);
	// None sits outside a step, where the list above would not see it.
	for (const name of files) {
		const text = read(`.github/workflows/${name}`);
		assert.strictEqual(
			uses(stripYamlComments(text)),
			ghTokenReads(name, text).reduce((n, r) => n + uses(r.text), 0),
			`${name}: GH_TOKEN is read outside a step`,
		);
	}
	const WRITES =
		/\.(?:create|update|delete|merge|remove|replace|add|set)[A-Z]?\w*\(\{|\bgit\b[^\n]*\bpush\b/;
	for (const r of reads)
		assert.doesNotMatch(
			r.text,
			WRITES,
			`${r.at} writes with the read-only GH_TOKEN`,
		);
	for (const [name, expected] of Object.entries(WRITE_TOKENS)) {
		const text = read(`.github/workflows/${name}`);
		assert.deepStrictEqual(
			mintedTokens(text),
			expected,
			`${name}: App token scope`,
		);
		// Every script that is not a listed read runs on a token minted in its own job.
		for (const step of workflowSteps(text)) {
			const used = /^ {10}github-token: (.*)$/m.exec(step.text);
			if (!used || used[1].includes("secrets.GH_TOKEN")) continue;
			const id = (/^\$\{\{ steps\.([a-z-]+)\.outputs\.token \}\}$/.exec(
				used[1],
			) || [])[1];
			assert.ok(
				`${step.job}: ${id}` in expected,
				`${name} ${step.job}: ${step.name} runs on ${used[1]}`,
			);
		}
	}
	for (const name of files) {
		assert.doesNotMatch(
			read(`.github/workflows/${name}`),
			/openclaw-igorbot/,
			`${name} names a retired credential source`,
		);
	}

	// Controls: an unlisted use, a write on the read-only token and a widened
	// permission are each seen.
	const seed = read(".github/workflows/seed-governance.yml");
	const back = seed.replace(
		"github-token: ${{ steps.token.outputs.token }}",
		"github-token: ${{ secrets.GH_TOKEN }}",
	);
	assert.notStrictEqual(back, seed, "control did not change its fixture");
	const seen = ghTokenReads("seed-governance.yml", back);
	assert.deepStrictEqual(
		seen.map((r) => r.at),
		["seed-governance.yml seed: actions/github-script"],
	);
	assert.match(seen[0].text, WRITES);
	const wider = seed.replace(
		"permission-administration: read",
		"permission-administration: write",
	);
	assert.notDeepStrictEqual(
		mintedTokens(wider),
		WRITE_TOKENS["seed-governance.yml"],
	);
	assert.deepStrictEqual(
		ghTokenReads(
			"x.yml",
			back.replace("secrets.GH_TOKEN", "secrets['GH_TOKEN']"),
		).length,
		1,
	);
	console.log(
		`ok: GH_TOKEN is read by ${reads.length} read-only steps; every birth, seed and admission write mints a scoped App token`,
	);
}

// ── HOLD: no scheduled org-wide mutation (FND-D1920) ─────────────────────────
// Binding the App token (D19) is what lets these two workflows reach every
// repository. Until the operator lifts the hold, a scheduled run must be a dry
// run: DRY_RUN is 'true' for every event except an explicit workflow_dispatch
// with dry_run=false, and the script treats only the string 'true' as dry. A
// workflow with no schedule trigger is dormant by trigger and passes as such.
{
	const HOLD_DRY_RUN =
		"DRY_RUN: ${{ github.event_name == 'workflow_dispatch' && inputs.dry_run == false && 'false' || 'true' }}";
	for (const rel of [
		".github/workflows/sync-labels-all.yml",
		".github/workflows/enforce-policies.yml",
	]) {
		const text = read(rel);
		const scheduled = onBlock(text).some((l) => /^\s+schedule:\s*$/.test(l));
		if (!scheduled) {
			console.log(`ok: ${rel} — HOLD: no schedule trigger`);
			continue;
		}
		const bindings = text
			.split("\n")
			.filter((l) => /^\s*DRY_RUN:/.test(l))
			.map((l) => l.trim());
		assert.deepStrictEqual(
			bindings,
			[HOLD_DRY_RUN],
			`${rel}: a scheduled run must resolve DRY_RUN to 'true' (HOLD)`,
		);
		assert.match(
			text,
			/const DRY = process\.env\.DRY_RUN === 'true';/,
			`${rel}: the script must read DRY_RUN === 'true' as the dry run`,
		);
		console.log(`ok: ${rel} — HOLD: a scheduled run is a dry run; only an explicit dispatch applies`);
	}
}

// Controls: the failing shape is caught; the fixed shape passes.
{
	const pin = Object.keys(APP_TOKEN_PINS)[0];
	const job = (env, idInput) =>
		[
			"on:",
			"  workflow_dispatch:",
			"jobs:",
			"  sync:",
			"    runs-on: ubuntu-latest",
			...(env ? [`    environment: ${env}`] : []),
			"    steps:",
			"      - id: app-token",
			`        uses: actions/create-github-app-token@${pin}  # v3.3.0`,
			"        with:",
			`          ${idInput}: \${{ vars.GOVERNANCE_APP_ID }}`,
			"          private-key: ${{ secrets.GOVERNANCE_APP_PRIVATE_KEY }}",
			"      - run: echo next",
			"",
		].join("\n");
	assert.strictEqual(appTokenViolations({ "fixture.yml": job(null, "app-id") }).length, 2);
	assert.match(appTokenViolations({ "fixture.yml": job(null, "client-id") })[0], /without environment/);
	assert.match(appTokenViolations({ "fixture.yml": job(APP_TOKEN_ENV, "app-id") })[0], /deprecated app-id/);
	assert.deepStrictEqual(appTokenViolations({ "fixture.yml": job(APP_TOKEN_ENV, "client-id") }), []);
	assert.match(
		appTokenViolations({ "fixture.yml": job(APP_TOKEN_ENV, "client-id").replace(pin, "f".repeat(40)) })[0],
		/not recorded in APP_TOKEN_PINS/,
	);
	// Index-style credential access without the environment is caught.
	const indexed = job(null, "client-id").replace("vars.GOVERNANCE_APP_ID", "vars['GOVERNANCE_APP_ID']").replace("secrets.GOVERNANCE_APP_PRIVATE_KEY", 'secrets["GOVERNANCE_APP_PRIVATE_KEY"]');
	assert.match(appTokenViolations({ "fixture.yml": indexed })[0], /without environment/);
	// A suffix on the recorded sha is an unrecorded pin; the exact sha passes (above).
	assert.match(
		appTokenViolations({ "fixture.yml": job(APP_TOKEN_ENV, "client-id").replace(pin, `${pin}-patched`) })[0],
		/not recorded in APP_TOKEN_PINS/,
	);
	// Quoted and commented environment values are the same name; another name is not.
	for (const written of [`"${APP_TOKEN_ENV}"`, `'${APP_TOKEN_ENV}'`, `${APP_TOKEN_ENV} # credentials`]) {
		assert.deepStrictEqual(appTokenViolations({ "fixture.yml": job(written, "client-id") }), [], written);
	}
	assert.match(appTokenViolations({ "fixture.yml": job('"governance-other"', "client-id") })[0], /without environment/);
	const named = job(APP_TOKEN_ENV, "client-id").replace(`    environment: ${APP_TOKEN_ENV}`, `    environment:\n      name: "${APP_TOKEN_ENV}" # credentials`);
	assert.deepStrictEqual(appTokenViolations({ "fixture.yml": named }), []);
	// A comment after environment: leaves the name: line as the value.
	const commentedHeader = job(APP_TOKEN_ENV, "client-id").replace(`    environment: ${APP_TOKEN_ENV}`, `    environment: # credentials\n      name: ${APP_TOKEN_ENV}`);
	assert.deepStrictEqual(appTokenViolations({ "fixture.yml": commentedHeader }), []);
	// A credential named only in a comment is no read; a real read still needs the environment.
	const otherCreds = job(null, "client-id")
		.replace("vars.GOVERNANCE_APP_ID", "vars.OTHER_APP_ID")
		.replace("secrets.GOVERNANCE_APP_PRIVATE_KEY", "secrets.OTHER_APP_KEY")
		.replace("        with:", "        # Do not use GOVERNANCE_APP_ID here\n        with:");
	assert.deepStrictEqual(appTokenViolations({ "fixture.yml": otherCreds }), []);
	// A # inside a quoted value is content: this step still reads the credential.
	const quotedHash = otherCreds.replace("      - id: app-token", '      - id: app-token\n        name: "Token #1 for ${{ vars.GOVERNANCE_APP_ID }}"');
	assert.notStrictEqual(quotedHash, otherCreds, "control did not change its fixture");
	assert.match(appTokenViolations({ "fixture.yml": quotedHash })[0], /without environment/);
	// An apostrophe inside a plain value opens no quote: the # after it still starts a comment.
	const apostrophe = otherCreds.replace("      - id: app-token", "      - id: app-token\n        name: Owner's token # do not use vars.GOVERNANCE_APP_ID");
	assert.notStrictEqual(apostrophe, otherCreds, "control did not change its fixture");
	assert.deepStrictEqual(appTokenViolations({ "fixture.yml": apostrophe }), []);
	// '' inside a single-quoted value is an escaped apostrophe: the quote, and the read, continue.
	const doubled = otherCreds.replace("      - id: app-token", "      - id: app-token\n        name: 'Owner''s token # ${{ vars.GOVERNANCE_APP_ID }}'");
	assert.notStrictEqual(doubled, otherCreds, "control did not change its fixture");
	assert.match(appTokenViolations({ "fixture.yml": doubled })[0], /without environment/);
	// A commented job header starts a new job: it cannot inherit the previous job's environment.
	const twoJobs = [
		"on:",
		"  workflow_dispatch:",
		"jobs:",
		"  first:",
		"    runs-on: ubuntu-latest",
		`    environment: ${APP_TOKEN_ENV}`,
		"    steps:",
		"      - run: echo first",
		"  sync: # scheduled",
		"    runs-on: ubuntu-latest",
		"    steps:",
		`      - uses: actions/create-github-app-token@${pin}  # v3.3.0`,
		"        with:",
		"          client-id: ${{ vars.GOVERNANCE_APP_ID }}",
		"          private-key: ${{ secrets.GOVERNANCE_APP_PRIVATE_KEY }}",
		"",
	].join("\n");
	const twoJobViolations = appTokenViolations({ "fixture.yml": twoJobs });
	assert.strictEqual(twoJobViolations.length, 1, twoJobViolations.join("; "));
	assert.match(twoJobViolations[0], /\(job sync\) reads the governance App credentials without environment/);
	console.log("ok: App token controls — missing environment (property or index access), app-id, an unrecorded or suffixed pin and a commented job header are caught; quoted or commented environment values pass");
}

console.log("\nall distribution trigger scenarios passed");
