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
