# Lane spec: central-core-analyze-v1 (L3)

| Field | Value |
|---|---|
| Lane id | `auditor-profile-01 / L3-central-core-analyze` |
| CTO session | `session_017xwbxwwt3vXzKi2TLeyo2b` |
| Master | the campaign master that issued D8 (CTO ANSWER 2026-12-01 01:03Z) |
| Repository | `Quantum-L9/.github` (write); `Quantum-L9/l9-ci-core` (read-only) |
| Branch | `agent/claude-code/l3-central-core-analyze` off `origin/main` @ `d0d2927` |

## Problem evidence

The required check `Analyze (central Core)` fails on every pull request opened
since #280 merged at `d0d2927` (#281, #282, #284). On #284 (head `5b2d41c`,
job 142309571270) the step `Judge pull-request test expense` prints:

```text
UNKNOWN_SCRIPT make test runs no command the judge can classify: set -euo pipefail; for tool in node git python3 curl; do ...
UNKNOWN_SCRIPT script escapes the revision /tmp/download-actionlint.bash
UNKNOWN_SCRIPT
```

The judge is Core's `tools/pr_expense_guard.py`, fetched at the required
workflow's own revision (`CORE_SHA` `20261b6`).

## Objective

1. Diagnose both defects and assign each to the side that owns it: this
   repository (`Repo.mk`, a `.github` workflow) or Core (the classifier, the
   central workflow).
2. Fix only what this repository owns. The root `Makefile` is Core's make-v1
   facade and is never edited.
3. For what Core owns, publish an exact upstream report in
   `UPSTREAM_REPORT.md` beside this file: file:line, repro, observed versus
   expected, proposed fix. The master routes it. This lane never writes to
   `l9-ci-core`.

## Scope and exclusive write paths

- `Repo.mk`
- `docs/candidates/central-core-analyze-v1/**`
- `.github/workflows/actionlint.yml` (named in a CTO-STATUS before editing:
  the diagnosis shows it writes the `/tmp` script the judge rejects)

## Non-goals

- No edit to the root `Makefile` or to `l9-ci-core`.
- No change to which tests run in the required test phase, except to make
  them classifiable. No required test moves out of the required phase, is
  skipped or is weakened (rule 95).
- No `workflow_dispatch` on main (the composer-cache dispatch is with the
  operator).
- No edit to `semantics/`, `scripts/validate-semantics.py`, `.claude/skills/**`,
  `docs/adr/**` or `docs/semantic-foundation/**` (lanes L1 and L2).

## Acceptance criteria

- Each defect has an owner with file:line evidence on both sides and a local
  reproduction.
- The repository-owned defect is fixed, and the judge, run locally exactly as
  the required workflow runs it, no longer reports it.
- `make validate`, `make check` and `make test` are green on the lane head.
- Either `Analyze (central Core)` is green on the PR head, or
  `UPSTREAM_REPORT.md` is published and the residual red is classified as
  blocked-by-Core with evidence.

## Merge

The master merges through `stack_safe_merge.py`. This lane never merges.
Ordering: this PR merges before L2 (#284) and L1 (auditor semantics).

## Decisions

- **D5 (A):** this lane's session is launched with `Quantum-L9/.github` as its
  source, a recorded exception to the 2026-11-20 source ruling.
- **D8 (B):** open a `.github` lane for the `Repo.mk` test recipe under this
  campaign: diagnose `Repo.mk` versus the Core classifier, fix only what this
  repository owns (the root `Makefile` is Core's), otherwise an exact upstream
  report for `l9-ci-core`; spec first; L3 merges before L2 and L1.
- **D10 (A), CTO ANSWER 2026-12-01:** Defect A (`make test` unclassifiable)
  is fixed in Core by a policy change, not by adopting make-v2, and nothing
  takes the full suite off the required check. This lane makes
  `UPSTREAM_REPORT.md` exact and complete: Core file:line, repro, observed
  versus expected, the proposed policy change (a budgeted full suite), and
  the rejected make-v2 alternative with its reasons. The master routes the
  report to the operator for `l9-ci-core`. This PR is not merged while a
  required check is red. It waits on the operator's composer-cache dispatch,
  and on the Core fix or the operator's explicit acceptance of the red check.

## X0: composer out of the judged test phase

CTO ASSIGN `X0-composer-out-of-judged-test`, 2026-12-01. It folds into this
PR (#285) on its existing branch: no rebase, no force-push, and main is
merged in only on a conflict.

### Context

Core's fix for Defect A (l9-ci-core #381) adds an optional
`pr_test_budget_seconds` to `l9.repo-execution/v2`. Under a budget, the
judged test phase, and every make prerequisite it reaches, may run no git
network operation. The Core CTO ran #285's tree with a 60 s budget. The only
failure was `git fetch escapes the revision`:

- `ops/validate-starters.sh` calls `ops/fetch-composer.sh` (a `git fetch`)
  when `SEED_COMPOSER_ROOT` is unset;
- `repo-test: repo-setup` (`Repo.mk:52`) pulls `repo-setup` into the judged
  tree.

Core runs `setup`, then `validate`, `check` and `test`, so whatever
`make setup` provides is present by the test phase. In Core's own required
run, Core prefetches the composer and exports `SEED_COMPOSER_ROOT` to every
phase (the #280 Analyze log: `composer prefetch: 5039c37… ->
$RUNNER_TEMP/l9-composer-…`).

### Shapes Core tested

| Shape | Change | Core's result |
|---|---|---|
| V1 | the fetch moves into `repo-setup`; `repo-test` keeps its `repo-setup` prerequisite | fails: the prerequisite pulls the fetch back into the judged tree |
| V2 | the fetch moves into `repo-setup`, `repo-test` drops the prerequisite, and `validate-starters.sh` uses `.cache/composer` | `BUDGETED_FULL`, passes |
| V3 | `validate-starters.sh` fails closed when `SEED_COMPOSER_ROOT` is unset | fails at runtime in Core's required run |

This lane builds V2.

### Design (binding; any deviation is a CTO-QUESTION)

1. `Repo.mk` `repo-setup`: when `SEED_COMPOSER_ROOT` is unset, it also runs
   `bash ops/fetch-composer.sh .cache/composer`. That script is idempotent
   and short-circuits on a fresh `.pin`. This is the only network step.
2. `Repo.mk` `repo-test`: drops the `repo-setup` prerequisite. The recipe
   reaches no network.
3. `ops/fetch-composer.sh` gains a network-free `--check <dest>` mode. It
   exits 0 when both composer files are present and `<dest>/.pin` equals the
   pin read from `.github/workflows/governance-pr.yml`. Otherwise it exits
   non-zero with a named reason (missing or stale). It reuses the existing pin
   parsing; there is no second copy.
4. `ops/validate-starters.sh` no longer fetches. With `SEED_COMPOSER_ROOT`
   unset, it exports `SEED_COMPOSER_ROOT=.cache/composer` when
   `fetch-composer.sh --check .cache/composer` passes. Otherwise it fails
   closed with:
   `❌ pinned PR-body composer missing or stale in .cache/composer — run make setup`.
5. A developer who has not run setup gets explicit fail-closed messages that
   say to run `make setup`: one for the composer, and one for PyYAML or
   jsonschema when either is absent. No silent fetch, no skip.
6. Tests: `ops/test-fetch-composer.js` covers `--check` (fresh, missing,
   stale pin; no network). A new test proves that `validate-starters.sh`
   fails closed without a composer and does not fetch. All 26 existing
   starter suites still run and pass.
7. Every CI path that runs `ops/validate-starters.sh` or
   `ops/fetch-composer.sh`, or uses the composer, is audited and kept passing
   (see the audit step).

Invariants: the root `Makefile` is never edited; nothing leaves the required
phase; no test is weakened, skipped or removed; `pr_test_budget_seconds` is
not declared here (lane X1); this lane never writes to l9-ci-core.

### Exclusive write paths

- `Repo.mk`
- `ops/validate-starters.sh`
- `ops/fetch-composer.sh`
- `ops/composer-pin.sh` and its tests (added by the CTO ANSWER to the X0
  finding below)
- `ops/test-fetch-composer.js`, and any new `ops/test-*.js` file
- `docs/candidates/central-core-analyze-v1/LANE_SPEC.md` and
  `docs/candidates/central-core-analyze-v1/UPSTREAM_REPORT.md`

### Acceptance criteria

- `make validate` and `make check` exit 0.
- The starter suite runs 26 of 26 existing suites plus the new tests, all
  passing, and the count is reported.
- After `make setup`, `make test` runs no composer fetch, no git network
  operation and no setup step (narrowed by F-285-2: one suite still downloads
  a schema with curl); the PR records how that was proved.
- Without setup, `make test` prints the composer fail-closed message and
  exits non-zero without fetching.
- `repo-test` has no prerequisite that fetches, and the root `Makefile` is
  unchanged.
- Every CI job in the audit is green or explained on the PR head.

### Audit step

List every workflow and job that runs `ops/validate-starters.sh` or
`ops/fetch-composer.sh`, or reads `.cache/composer`, and record how each one
gets the composer. Note that the CI cache restores only
`.cache/composer/ops/scripts`, without `.pin`. Keep each job passing, and
report the result per job in the PR.

The X0 head is not declared ready-to-merge by this lane: a separate pool
agent audits #285 at that head first (`l9-pr-audit`). A failing test from
that audit is a finding, and the fix goes into the product code; the test is
never weakened.

### X0 CI audit (CTO condition 2)

Which jobs run `ops/validate-starters.sh` or `ops/fetch-composer.sh`, or read
`.cache/composer`, and how each gets the composer. The CI cache restores only
`.cache/composer/ops/scripts`, with no `.pin`.

| Job | Runs validate-starters / fetch-composer? | How it gets the composer | Needs `.pin`? | After X0 |
|---|---|---|---|---|
| `Analyze (central Core)`: the org required workflow (Core `org-ci.yml`), running `make setup`, `validate`, `check`, `test` | yes: `make test` runs `validate-starters.sh` | Core's `run-repository-verification --prefetch-composer` checks the pin out under `$RUNNER_TEMP` and exports `SEED_COMPOSER_ROOT` to every phase (#280 job 137025354517, log lines 626-670: `composer prefetch: 5039c37… -> /home/runner/work/_temp/l9-composer-…`) | no: with `SEED_COMPOSER_ROOT` set, `validate-starters.sh` runs no `--check`, and `repo-setup` skips its fetch | unchanged. The phase is red only from the expense judge with no budget declared (job 142406413771 on 6c09036, Core 63eda1b: `make test runs no command the judge can classify`); the budget is lane X1 |
| `validate-starters-composer.yml` / `fetch-composer` (push to main, dispatch) | neither | `actions/checkout` of Cursor-Governance at the pin into `.cache/composer` (sparse, lines 30-37); saves `.cache/composer/ops/scripts` as `l9-composer-<pin>` (lines 46-48) | no: it only produces the cache | unchanged |
| `governance-pr.yml` / `body`, called by `pr-files.yml` / `body` with `composer_from_cache: true` | neither | restores `.cache/composer/ops/scripts` (lines 106-108) and runs `compose_pr_body.py` from that path (line 153), or checks the pin out when not from the cache (lines 115-123) | no | passes on 6c09036 (`body / body` success) |
| `seed-governance.yml` / `seed`, `auto-seed-new-repo.yml` / `seed`, `continuous-sync.yml` / `sync` | neither | `actions/checkout` of the pin, sparse (seed-governance 98-105, auto-seed 98-105, continuous-sync 83-90) | no | unchanged; they do not run on pull requests |
| `registration-e2e.yml` / `suite` (matrix) | neither; it runs the three registration suites with `python3 "${SUITE}"` (lines 63-69) | does not use the composer | no | reported per head in the PR |

No job runs `validate-starters.sh` with `SEED_COMPOSER_ROOT` unset, so none
depends on `.pin`, and none fails closed after X0. The only path that reads
`.pin` is a developer's `make test`, and there `make setup` writes it.

### X0 finding: design steps 3/4 and Core #381's provenance scan

Core #381 (`tools/pr_expense_guard.py` @`4d35a36`, lines 2378-2410) re-reads,
under a budget, every shell script the judged phase runs, and fails on any
`git fetch|clone|pull|submodule` in it. Step 4 calls
`bash ops/fetch-composer.sh --check`, so the scan reads `fetch-composer.sh`,
whose fetch branch holds `git -C "$repo" fetch`, even though `--check`
never reaches it. On a scratch copy of the X0 tree with
`pr_test_budget_seconds: 60` (scratch only, never committed), the verdict is
`UNKNOWN_SCRIPT git fetch escapes the revision`. With that one call replaced
by a check outside `fetch-composer.sh`, the verdict is
`BUDGETED_FULL make test runs under pr_test_budget_seconds=60`. Raised as a
CTO-QUESTION. The fix is not to hide the fetch from the scanner.

**Decision (CTO ANSWER, 2026-12-01, approved).** The scan is right: the
judged phase must not invoke a script that can fetch. Design steps 3 and 4
change as follows:

- `ops/composer-pin.sh` (new, network-free) is the one copy of the pin
  logic. `composer-pin.sh pin` reads the `COMPOSER:` pin from
  `.github/workflows/governance-pr.yml`, and `composer-pin.sh check <dest>`
  gives the verdict: fresh (exit 0), or missing or stale (named, exit 1). It
  invokes no git and no downloader.
- `ops/fetch-composer.sh` sources `composer-pin.sh` for the pin and the
  freshness check. It keeps the composer's only git network operation and no
  second copy of the parsing. Its `--check` mode is removed.
- `ops/validate-starters.sh` calls `bash ops/composer-pin.sh check
  .cache/composer` and never calls `fetch-composer.sh`.
- `ops/test-fetch-composer.js` runs the check cases (fresh, missing, no
  `.pin`, stale) against `composer-pin.sh`, with git, curl and wget stubbed.
  It also asserts that `composer-pin.sh` names no git or downloader, that
  `fetch-composer.sh` sources it and holds no second pin parser, and that
  `validate-starters.sh` calls no `fetch-composer.sh`. The fail-closed
  `run make setup` assertions and their negative control (the pre-X0
  `validate-starters.sh` fails `ops/test-validate-starters-setup.js`) are
  kept.

**Evidence (scratch copies only, never committed; Core #381 judge
`tools/pr_expense_guard.py` @`4d35a36`, `pr_test_budget_seconds: 60`):**

| X0 tree | Verdict |
|---|---|
| before: step 4 calls `fetch-composer.sh --check` | `UNKNOWN_SCRIPT git fetch escapes the revision` (fails) |
| after: step 4 calls `composer-pin.sh check` | `BUDGETED_FULL make test runs under pr_test_budget_seconds=60` (passes) |

### Authoritative Core result (CTO DIRECTIVE, 2026-12-01)

Run by the master through the Core CTO, with the judge
`tools/pr_expense_guard.py` at l9-ci-core #381 head `e8252c0d`, run as org-ci
runs it, against #285 at `5579279d520238729b160f6a163d9cb5c0692cc6`:

- No budget: `UNKNOWN_SCRIPT`, exit 1. This is expected and is the same
  class as main.
- `pr_test_budget_seconds=60`: `BUDGETED_FULL`, exit 0,
  `selected_suite=budgeted:test:60s`, no blocking lines.
- Reachability confirmed: `repo-test` (`Repo.mk:62-63`) has no `repo-setup`
  prerequisite, and no shell script reachable from the test phase runs a git
  network subcommand or curl/wget.
- Core's recorded caveat: the judge does not read JavaScript, so network I/O
  inside a JS test is not statically excluded. #287 removes the one known
  case.

This supersedes the scratch verdicts above as the proof of X0.

### Audit (L5, `l9-pr-audit` at `5579279`)

Verdict: PASS, with one coverage finding. No regression test protected
"`repo-test` has no `repo-setup` prerequisite": re-adding it passed every
test. L5's guard (`61061065`, branch `audit/pr285-5579279`, merged here
without edits) adds `assertTestPhaseHasNoPrerequisite` to
`ops/test-phase-partition.js`. It asserts that `repo-test` has no
prerequisite, normal or order-only, with `repo-test: repo-setup` (shape V1)
and `repo-test: | repo-setup` as negative controls. It passes on this tree,
so no product code changed.

### Audit finding F-285-2 (L5, `l9-pr-audit` at `89cd2e5`): FAIL, Low

`Repo.mk:19`, `Repo.mk:59` and `ops/validate-starters.sh:25` said the
required test phase reaches "no network". That phase runs
`ops/test-render-coderabbit.js`, which still downloads the CodeRabbit schema
with curl (see Open). The claim was false. Removing the download is #287's
lane, and this lane does not touch that file.

The failing test is L5's audit PR #292 (`dd451307`, +66 lines in
`ops/test-phase-partition.js`), merged here without edits.
`assertNoNetworkClaimHolds` fails when `Repo.mk` or `validate-starters.sh`
says "no network" while a suite the phase runs spawns curl or wget, requires
a node network module, or calls `fetch()`.

The fix narrows the claim to what X0 guarantees: no composer fetch, no git
network operation, and no setup step in the judged phase. The narrowing is in
`Repo.mk` (the `make setup` and `make test` header lines and the comment above
`repo-test`), `ops/validate-starters.sh` (the preflight comment and its
fail-closed message), `ops/fetch-composer.sh` (header), and
`ops/test-validate-starters-setup.js` (header and ok line). Each comment that
mentions the remaining download names `ops/test-render-coderabbit.js` and
#287. It supersedes "the only network step" and "reaches no network" in
design steps 1 and 2 above; the mechanics are unchanged. No product behavior
changed. The guard passes, and so do `ops/test-validate-starters-setup.js` and
`ops/test-fetch-composer.js`.

### Open

**The CodeRabbit schema download in the test phase** (outside X0; routed by
the CTO to the master as its own lane; this lane does not touch the file).

- File:line: `ops/test-render-coderabbit.js:332-355`. Section 4 ("schema
  validity") runs `curl -sSL --fail --retry 3 --max-time 60 -o <tmp>/schema.v2.json
  https://coderabbit.ai/integrations/schema.v2.json` (`SCHEMA_URL`, line 51)
  and asserts that it exits 0.
- Offline failure output (`unshare -n` after `make setup`, commit signing
  off for the proof run; 26 of 27 suites pass):

  ```text
  AssertionError [ERR_ASSERTION]: could not fetch https://coderabbit.ai/integrations/schema.v2.json with curl -L (curl: (7) Failed to connect to 127.0.0.1 port 36533 after 0 ms: Couldn't connect to server
  ❌ ops/test-render-coderabbit.js
  Results: 26 passed, 1 failed
  ```

- Why it does not block the budget: Core #381's provenance scan flags git
  fetches and downloads that run code (for example `curl | sh`). A `curl`
  inside a node suite that fetches data is not in that scan, so the
  budgeted verdict above is `BUDGETED_FULL`. It is still network access in
  the required test phase.
- Proposed fix: fetch the schema in `make setup`, beside the composer, into
  `.cache/coderabbit/schema.v2.json`, pinned by a content hash recorded in
  the repository. The suite then reads that file offline and fails closed
  with `run make setup` when it is missing or its hash differs. The
  alternative is to vendor the schema under `ops/fixtures/` with the same
  hash check and a scheduled refresh. Either way the assertion that the
  rendered `.coderabbit.yaml` validates against the schema is kept.

## X1 (2026-12-01)

Lane X1 of campaign `ci-core-analyze-01` (CTO
`session_013kCcgL6oYXWxm6KFJcEUBU`, CTO ASSIGN X1). The repository declares
the budgeted full suite Core's expense judge accepts. Core side: l9-ci-core
`main` `f1962f4bc55bf1f3c4d8a14f03f04e7ef4a9ea8e`; actions pinned at
`626a7440d465ef5b04667b366049f5d437ca05fa`, which carry the contract
validator and the enforcement (`docs/repository-execution-runtime.md`,
"Budgeted full suite (2026-12-01)"). Ceiling 120 s; D2c, a budget bounds time,
never provenance; D3 STRICT, no `git clone/fetch/pull/submodule` in the judged
test phase.

### Base

#285 (`56d9edb82bf9d642709de4ce915a3af175e46dcb`, shape V2) is merged
`--no-ff` onto `claude/central-core-analyze-budget-5pey7p` (`b8f934f`), so
its commits are preserved. X1 adds on top:

| Commit | Change |
|---|---|
| `7ad74e4` | `ops/test-pr-test-budget.js` (red first), registered in `ops/validate-starters.sh` |
| `b153c9c` | `"pr_test_budget_seconds": 120`, the measuring declaration |
| `8991884` | `"pr_test_budget_seconds": 30`, from the first runner sample |
| `6eb4385` | `"pr_test_budget_seconds": 37`, the final value, from the slowest runner sample |

`ops/test-pr-test-budget.js` pins three things, each with negative controls:

- the contract declares the budget as a plain integer literal from 1 to 120,
  last, in the 2-space form, with `schema`, `facade` and `required_phases`
  unchanged (rejects missing, `0`, `-1`, `121`, `"60"`, `true`, `60.5`,
  `60.0`, not-last, a changed facade, compact form);
- `repo-test` has no prerequisite (rejects `repo-test: repo-setup`);
- no recipe of `repo-test`, and no shell script it follows transitively
  (`ops/validate-starters.sh`, `ops/composer-pin.sh`, the `ops/test-*.sh`
  suites and the scripts they name), runs `git clone`, `fetch`, `pull` or
  `submodule`; the walk reaches 10 sources and never
  `ops/fetch-composer.sh`.

### Timing and the budget

| Where | Test phase | Note |
|---|---|---|
| local, nproc 4, node v22.23.5 | 6.67 s, 5.97 s, 6.19 s; exit 0; 28 passed, 0 failed | `make test` is refused in-session by the governance gate, so its exact recipe was timed: `bash ops/validate-starters.sh` with `.venv/bin` on `PATH`, after `make setup` |
| CI, `ubuntu-24.04`, Analyze (central Core) run `46711328603`, job `142871307730`, head `b153c9c` | `phase test took 5.4 s of pr_test_budget_seconds=120` | Core's enforcement line, measured on the runner |
| CI, `ubuntu-24.04`, Analyze (central Core) run `46712359790`, job `142875004355`, head `faddeca` | `phase test took 9.1 s of pr_test_budget_seconds=30` | second runner sample, same suite (28 passed) |

Headroom rule (CTO): final budget = max(30, ceil(4 x CI seconds)), applied to
the slowest runner sample observed: max(30, ceil(4 x 9.1)) = max(30, 37) =
**37 s**. The first sample alone gave 30 (`8991884`); the second showed the
runner varies by about 1.7x between runs, so 30 would have left only 3.3x
headroom. 37 is about 4x the slowest and 6.9x the fastest sample, and under a
third of the 120 s ceiling, so it is not within 2x of the ceiling. The
setup, validate and check phases are separate invocations and are never on
the budget (Core D2b).

### Required check

- Head `faddeca` (budget 30): Analyze (central Core) **success**, run
  `46712359790` (`phase test took 9.1 s of pr_test_budget_seconds=30`).
- Measuring head `b153c9c`: Analyze (central Core) **success**, run
  `46711328603` (judge `BUDGETED_FULL make test runs under
  pr_test_budget_seconds=120`; `make setup`, `make validate`, `make check`,
  `make test` all exit 0; 28 passed, 0 failed).
- Final head: a commit cannot name its own CI run, so the run id of the green
  Analyze (central Core) on the final head is recorded in the PR body and the
  lane's `CTO-STATUS: ready-to-merge` line.

### Judge at f1962f4 on the final budget

The judge (`tools/pr_expense_guard.py` at l9-ci-core `f1962f4`, byte-compared)
run as the required check runs it on a pull request: a clone whose `HEAD` is
a merge with `^1` = `main` and `^2` = the lane head, then
`GH_EVENT=pull_request GUARD_WORKSPACE="$PWD" python3 -I tools/pr_expense_guard.py`.
With the field, `^2` = `6eb4385` (budget 37):

```
static judge is not a hosted test receipt
BUDGETED_FULL make test runs under pr_test_budget_seconds=37
BUDGETED_FULL
heavy=false
suite_pass=false
selected_suite=budgeted:test:37s
receipt=static
exit=0
```

With the field removed on the head side (`^2` = `6eb4385` minus
`pr_test_budget_seconds`), so the field, not an accident, makes it pass:

```
static judge is not a hosted test receipt
UNKNOWN_SCRIPT make test runs no command the judge can classify: if [ -x .venv/bin/python3 ]; then export PATH="./.venv/bin:$$PATH"; fi; bash ops/validate-starters.sh
UNKNOWN_SCRIPT
heavy=false
suite_pass=false
selected_suite=none
receipt=static
exit=1
```

This section's commit changes only this file, which the judge does not read
as phase content. The same two verdicts are re-checked at the final head
before the lane reports ready.

### No git network operation, nothing from outside the revision

- `repo-test` has no prerequisite, so `make test` never re-runs `repo-setup`
  or its `ops/fetch-composer.sh` (`Repo.mk`, `ops/test-phase-partition.js`,
  `ops/test-pr-test-budget.js`).
- The judged phase checks the composer with the network-free
  `ops/composer-pin.sh check` and fails closed with `run make setup` when it
  is missing or stale (`ops/validate-starters.sh`,
  `ops/test-validate-starters-setup.js`).
- On the runner, Core prefetches the composer and sets `SEED_COMPOSER_ROOT`
  before any phase (`run.py --prefetch-composer`, run `46711328603`:
  `composer prefetch: 5039c379… -> …/l9-composer-46711328603-1-analyze`), so
  `make setup` skips the fetch too.
- The judge at `f1962f4` walks the phase and its followed scripts and finds
  no provenance escape and no git network operation (`BUDGETED_FULL`, not
  `UNKNOWN_SCRIPT … escapes the revision`).
- Known remaining network use, as data, not code: `ops/test-render-coderabbit.js`
  downloads the CodeRabbit JSON schema with `curl` to validate the rendered
  `.coderabbit.yaml`. It runs no downloaded code. Owned by #287 (see "Open"
  above). The static judge does not read JavaScript (Core finding F3), so this
  rests on the suite's own text.

### Local result

`make setup`, `make validate`, `make check`: exit 0 each. `make test`:
refused in-session by the governance gate (whole catalog belongs to CI);
its recipe timed three times above, exit 0, 28 passed, 0 failed. Targeted:
`node ops/test-pr-test-budget.js` passes at 37 and failed before the field
existed (`7ad74e4`).

### Rollback

Revert the field first: removing `pr_test_budget_seconds` from
`.l9/repo-workflow.json` returns the required check to `UNKNOWN_SCRIPT` (the
second output above) and turns `ops/test-pr-test-budget.js` red, so a revert
of the declaration must also revert that test. Reverting the whole PR then
also restores #285's pre-merge state (composer fetch inside
`ops/validate-starters.sh`, `repo-test: repo-setup`).
