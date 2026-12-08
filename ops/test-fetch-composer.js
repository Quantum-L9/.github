"use strict";

/**
 * ops/fetch-composer.sh authenticates a private composer fetch only through
 * git's environment. The token is not an argument and not part of the URL.
 *
 * Run from the Quantum-L9/.github repo root:
 *   node ops/test-fetch-composer.js
 */
const assert = require("node:assert");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { spawnSync } = require("node:child_process");

const root = path.resolve(__dirname, "..");
const token = "test-read-token-value";
const basic = Buffer.from(`x-access-token:${token}`).toString("base64");

function run(withToken) {
	const dir = fs.mkdtempSync(path.join(os.tmpdir(), "fetch-composer-"));
	const bin = path.join(dir, "bin");
	const dest = path.join(dir, "dest");
	const log = path.join(dir, "git.log");
	fs.mkdirSync(bin);
	fs.writeFileSync(
		path.join(bin, "git"),
		`#!/bin/sh
{
  printf '%s\\n' "$*"
  printf 'ENV %s\\n' "\${GIT_CONFIG_VALUE_0:-}"
} >> "$GIT_LOG"
if [ "$1" = "-C" ]; then
  shift 2
fi
case "$1" in
  init|fetch) exit 0 ;;
  show) printf 'composer\\n' ;;
  *) exit 1 ;;
esac
`,
	);
	fs.chmodSync(path.join(bin, "git"), 0o755);
	const env = {
		PATH: `${bin}:${process.env.PATH}`,
		HOME: process.env.HOME,
		TMPDIR: process.env.TMPDIR || "/tmp",
		GIT_LOG: log,
	};
	if (withToken) env.L9_GITHUB_READ_TOKEN = token;
	const result = spawnSync("bash", ["ops/fetch-composer.sh", dest], {
		cwd: root,
		env,
		encoding: "utf8",
	});
	const recorded = fs.readFileSync(log, "utf8");
	fs.rmSync(dir, { recursive: true, force: true });
	return { result, recorded };
}

const authed = run(true);
assert.strictEqual(
	authed.result.status,
	0,
	authed.result.stderr || authed.result.stdout,
);
const argv = authed.recorded
	.split("\n")
	.filter((line) => !line.startsWith("ENV "))
	.join("\n");
assert.ok(!argv.includes(token), "the token must not appear in git's arguments");
assert.ok(
	argv.includes("https://github.com/Quantum-L9/Cursor-Governance.git"),
	"the fetch URL stays unauthenticated",
);
assert.ok(
	authed.recorded.includes(`ENV AUTHORIZATION: basic ${basic}`),
	"git receives the token as an Authorization header",
);
assert.ok(
	!argv.includes(basic),
	"the encoded credential must not appear in git's arguments",
);
const header = authed.result.stdout + authed.result.stderr;
assert.ok(!header.includes(token), "the token must not be printed");

const anon = run(false);
assert.strictEqual(anon.result.status, 0, anon.result.stderr || anon.result.stdout);
assert.ok(
	!anon.recorded.includes("AUTHORIZATION"),
	"an unset token does not send an Authorization header on the command line",
);

console.log(
	"ok: fetch-composer.sh keeps L9_GITHUB_READ_TOKEN out of argv and the remote URL",
);

// ops/composer-pin.sh check <dest> is network-free: it runs no git and no
// downloader, and it
// names what is missing or stale. git, curl and wget are stubs that record any call.
const workflow = fs.readFileSync(
	path.join(root, ".github/workflows/governance-pr.yml"),
	"utf8",
);
const pins = [
	...workflow.matchAll(
		/^ *COMPOSER: Quantum-L9\/Cursor-Governance@([0-9a-f]{40}) *$/gm,
	),
].map((match) => match[1]);
assert.strictEqual(pins.length, 1, "governance-pr.yml names exactly one composer pin");
const [pin] = pins;
const composerFiles = ["ops/scripts/compose_pr_body.py", "ops/scripts/org_dotgithub.py"];

// PATH is fixed system directories only. The stubs are shell functions that
// every non-interactive bash loads through BASH_ENV, so no writable directory
// is ever on PATH.
const SYSTEM_PATH = "/usr/local/bin:/usr/bin:/bin";

/** A BASH_ENV file whose functions record any call to `tools` and fail. */
function stubFunctions(tools) {
	return tools
		.map(
			(tool) =>
				String.raw`${tool}() { printf '${tool} %s\n' "$*" >> "$CALL_LOG"; return 1; }`,
		)
		.join("\n")
		.concat("\n");
}

function check(prepare) {
	const dir = fs.mkdtempSync(path.join(os.tmpdir(), "fetch-composer-check-"));
	const stubs = path.join(dir, "stubs.sh");
	const dest = path.join(dir, "dest");
	const log = path.join(dir, "calls.log");
	fs.writeFileSync(stubs, stubFunctions(["git", "curl", "wget"]), { mode: 0o600 });
	fs.mkdirSync(dest);
	prepare(dest);
	const result = spawnSync("/bin/bash", ["ops/composer-pin.sh", "check", dest], {
		cwd: root,
		env: {
			PATH: SYSTEM_PATH,
			BASH_ENV: stubs,
			HOME: process.env.HOME,
			CALL_LOG: log,
		},
		encoding: "utf8",
	});
	const calls = fs.existsSync(log) ? fs.readFileSync(log, "utf8") : "";
	const entries = fs.readdirSync(dest).sort();
	fs.rmSync(dir, { recursive: true, force: true });
	return { result, calls, entries, dest };
}

function writeComposer(dest, pinText) {
	for (const file of composerFiles) {
		fs.mkdirSync(path.dirname(path.join(dest, file)), { recursive: true });
		fs.writeFileSync(path.join(dest, file), "composer\n");
	}
	if (pinText !== null) fs.writeFileSync(path.join(dest, ".pin"), pinText);
}

const fresh = check((dest) => writeComposer(dest, `${pin}\n`));
assert.strictEqual(fresh.result.status, 0, fresh.result.stderr);
assert.strictEqual(fresh.calls, "", "check on a fresh composer runs no git or downloader");

const empty = check(() => {});
assert.strictEqual(empty.result.status, 1, "check on an empty destination fails");
assert.match(empty.result.stderr, /composer missing: .*compose_pr_body\.py/);
assert.match(empty.result.stderr, /org_dotgithub\.py/);
assert.match(empty.result.stderr, /\.pin/);
assert.strictEqual(empty.calls, "", "check never fetches a missing composer");
assert.deepStrictEqual(empty.entries, [], "check writes nothing");

const noPin = check((dest) => writeComposer(dest, null));
assert.strictEqual(noPin.result.status, 1, "check without .pin fails");
assert.match(noPin.result.stderr, /composer missing: .*\/\.pin/);
assert.doesNotMatch(noPin.result.stderr, /compose_pr_body\.py/);
assert.strictEqual(noPin.calls, "");

const other = "0".repeat(40);
const stale = check((dest) => writeComposer(dest, `${other}\n`));
assert.strictEqual(stale.result.status, 1, "check on a stale pin fails");
assert.match(stale.result.stderr, new RegExp(`composer stale: .*names ${other}, the pin is ${pin}`));
assert.doesNotMatch(stale.result.stderr, /composer missing/);
assert.strictEqual(stale.calls, "", "check never refreshes a stale composer");

console.log(
	"ok: composer-pin.sh check is network-free and names a missing or stale composer",
);

// One copy of the pin logic, and the network on one side of it. The required
// test phase calls ops/composer-pin.sh, and Core's budgeted judge reads every
// script that phase runs for git fetch/clone/pull/submodule and downloaders,
// so composer-pin.sh must invoke none. fetch-composer.sh sources it instead of
// parsing the pin itself.
const pinScript = fs.readFileSync(path.join(root, "ops/composer-pin.sh"), "utf8");
const pinCode = pinScript
	.split("\n")
	.filter((line) => !line.trimStart().startsWith("#"))
	.join("\n");
assert.doesNotMatch(
	pinCode,
	/\b(?:git|curl|wget)\b/,
	"ops/composer-pin.sh invokes no git or downloader",
);
const fetchScript = fs.readFileSync(path.join(root, "ops/fetch-composer.sh"), "utf8");
assert.match(
	fetchScript,
	/^source "\$\(dirname "\$\{BASH_SOURCE\[0\]\}"\)\/composer-pin\.sh"$/m,
	"fetch-composer.sh sources composer-pin.sh",
);
assert.doesNotMatch(
	fetchScript,
	/COMPOSER: Quantum-L9/,
	"fetch-composer.sh holds no second copy of the pin parsing",
);
const starters = fs.readFileSync(path.join(root, "ops/validate-starters.sh"), "utf8");
assert.doesNotMatch(
	starters
		.split("\n")
		.filter((line) => !line.trimStart().startsWith("#"))
		.join("\n"),
	/fetch-composer\.sh/,
	"the test phase (validate-starters.sh) never calls fetch-composer.sh",
);
assert.match(starters, /bash ops\/composer-pin\.sh check \.cache\/composer/);

console.log(
	"ok: composer-pin.sh is the one network-free pin parser; fetch-composer.sh sources it and the test phase never calls the fetch",
);
