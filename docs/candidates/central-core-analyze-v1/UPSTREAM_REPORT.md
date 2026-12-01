# Upstream report: PR expense judge vs. Quantum-L9/.github (central-core-analyze-v1)

For `Quantum-L9/l9-ci-core`. Routed by the campaign master. This lane does not
write to l9-ci-core.

All Core references are at `20261b6` (`feat(service-tier): dormant resolver ...
(#378)`), the `CORE_SHA` the required workflow fetched on
`Quantum-L9/.github#284` (job 142309571270). All `.github` references are at
`main` `d0d2927` unless stated.

## Summary

| # | Finding | Owner | Status in this PR |
|---|---|---|---|
| B | `script escapes the revision /tmp/download-actionlint.bash` | `.github` (`.github/workflows/actionlint.yml:23-26`), with a Core inconsistency (B-core) | fixed here; B-core reported below |
| A1 | followed scripts lose `test_recipe` | Core | reported |
| A2 | `if` / `elif` taken as a command word | Core | reported |
| A3 | a make-v1 whole-tree `make test` can never pass the judge | Core policy / facade (operator decision 2026-11-22) | blocked-by-Core; CTO-QUESTION on make-v2 adoption |

## What #280 changed, and what it did not

#280 (`d0d2927`) removed three Python registration suites from
`ops/validate-starters.sh` and made `repo-check` an echo. It did not change the
`repo-test` recipe (`Repo.mk`, `@$(USE_VENV) bash ops/validate-starters.sh`).

#280 is not the cause. Its own head (`a6a63b1`) was green in `Analyze (central
Core)` at 2026-11-21T23:43Z (job 137025354517); that run has no `Judge
pull-request test expense` step. The step entered Core's
`.github/workflows/org-ci.yml` at `b611cdc` (2026-11-22T03:01Z, #356), after
#280's run. The current judge fails the pre-#280 tree (`c5dbecb`) with the same
three lines (repro below).

## Reproduction

The judge reads only the revision, so it runs locally exactly as the step runs
it (`org-ci.yml:1946-1980`). A `push` event with a local `before` gives the
judge a resolved scope without a merge commit:

```bash
git clone https://github.com/Quantum-L9/l9-ci-core core
git -C core checkout 20261b6
git clone https://github.com/Quantum-L9/.github dotgithub
git -C dotgithub checkout d0d2927
cd dotgithub
GH_EVENT=push GUARD_WORKSPACE="$PWD" GUARD_BEFORE="$(git rev-parse HEAD)" \
  python3 -I ../core/tools/pr_expense_guard.py
```

Observed (identical at `d0d2927` and at `c5dbecb`):

```text
UNKNOWN_SCRIPT make test runs no command the judge can classify: set -euo pipefail; for tool in node git python3 curl; do ...
UNKNOWN_SCRIPT script escapes the revision /tmp/download-actionlint.bash
UNKNOWN_SCRIPT
```

On this PR's head the second line is gone; the first remains.

## B: `/tmp/download-actionlint.bash`

**Repository side.** `.github/workflows/actionlint.yml:23-26` downloaded the
pinned actionlint installer to a literal `/tmp` path and ran
`bash /tmp/download-actionlint.bash 1.7.12`. Fixed here: the installer lands in
`${RUNNER_TEMP}`, with the same pin and checksum.

**B-core (inconsistency).** `tools/pr_expense_guard.py:2053-2056`
(`_follow_path`) reports any absolute or `..` path as `UNKNOWN_SCRIPT`
unconditionally. Two lines above (`:2045-2051`, #357) a script behind a variable
is undecided only "in a test recipe, or when its name says test", and
`:1602` exempts a runner-temp tool. A setup installer at a fixed `/tmp` path in
a lint workflow is neither a test recipe nor test-named.

- Expected: `/tmp/download-actionlint.bash` in a non-test workflow step is not
  a test command.
- Proposed fix: apply the `:2050` condition
  (`test_recipe or _names_a_test(token)`) before the escape hit at `:2055`.

## A1: followed scripts lose `test_recipe`

`_walk_make_test` (`:2198-2228`) walks `test` → `repo-test`
(`_is_test_target`, `:2464`, true for `repo-*`). The recipe
`bash ops/validate-starters.sh` reaches `_follow_shell` (`:1570`, `:1990`) and
`_follow_path`, which scans the script with `_scan_shell(...)` at `:2069-2077`
**without** `test_recipe=test_recipe`. Inside the followed script every command
is judged as if outside a test recipe: `node ops/test-*.js` returns nothing
(`_classify_node`, `:1387`), so the walk adds no hit, and `:2218-2228` reports
"runs no command the judge can classify" with the first recipe line of the
*dependency* `repo-setup` (`_first_recipe_line`, `:2231`), which misleads the
reader to `repo-setup`.

Repro (scratch copy of the judge, one-line change passing `test_recipe`,
against a tree whose `if` wrappers are removed): the walk then reports the real
commands, for example `node script $t is not in the revision` and
`node ops/test-pr-template.js decides its test selection when it runs`.

- Expected: a script followed from a test recipe is judged as a test recipe.
- Proposed fix: pass `test_recipe=test_recipe` at `:2069-2077`; also name the
  test target's own recipe line, not a dependency's, at `:2221-2228`.

## A2: shell compound keywords are command words

`_split_statements` (`:2751`) splits `if node "$t"; then` at `;` and
`_classify_argv` (`:1498`) takes `if` as `argv[0]`. `if`, `elif`, `while`,
`until` and `!` are not stripped (`_strip_command_prefix`, `:1709`). Every test
invocation in `ops/validate-starters.sh` (lines 37, 70, 90, 98, 106, 114, 123,
133) is in that form, the idiomatic way to count pass/fail under `set -e`.

Repro: with A1 patched, the unmodified `ops/validate-starters.sh` still yields
"runs no command the judge can classify".

- Expected: `if CMD; then` judges `CMD`.
- Proposed fix: drop a leading `if`/`elif`/`while`/`until`/`!` (and `then`/`do`
  prefixes) in `_strip_command_prefix`.

## A3: the verdict a make-v1 whole-tree suite can reach is a failure

Fixing A1 and A2 changes the reported code, not the outcome:

- `node <script>` in the test recipe is `UNKNOWN_SCRIPT` by design
  (`:1361-1393`), and this repository's JS suites are self-running scripts.
- A classified whole suite is `REPO_TEST_FULL` (scratch repro: `repo-test` as
  `node --test` gives `REPO_TEST_FULL node --test runs every discovered test
  file`).
- `_decide` (`:156`) passes only `BOUNDED_FAST` and `NOT_APPLICABLE`.

So under make-v1 `make test` passes only if it is a strict subset of the
suite (scratch repro: `node --test ops/test-phase-partition.js` gives
`BOUNDED_FAST`), which means taking required tests out of the required phase.
`docs/repository-execution-runtime.md:360-395` records the operator decision
of 2026-11-22: the remedy is the make-v2 facade (`repo-test-fast` on judged
events, the full `test` on other events), adopted through
`python3 -m tools.l9_repo ... reconcile --facade make-v2`.

This repository's suite is 26 suites in about 7 s locally (`make test`,
"26 passed"). The judge has no budget notion, so a cheap whole suite is
treated like an expensive one.

- Expected (for the master to decide): either Core admits a cheap whole-tree
  make-v1 suite, or this repository adopts make-v2.
- Proposed Core options: (a) a declared, measured budget under which
  `REPO_TEST_FULL` passes on judged events; (b) keep the policy and have the
  `.github` lane adopt make-v2 under an explicit scope decision, since that
  rewrites the Core-owned root `Makefile` and `.l9/repo-workflow.json` and
  moves the whole suite off the required check on pull requests.

Until one of these lands, `Analyze (central Core)` stays red on every
`Quantum-L9/.github` pull request: blocked-by-Core.
