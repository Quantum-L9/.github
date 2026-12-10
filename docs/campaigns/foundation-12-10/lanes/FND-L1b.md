# FND-L1b — deterministic merge fixture in the admission-closure tests

Campaign `foundation-12-10`, CTO ASSIGN `[FND-A6]` (finding from FND-L2). Quantum-L9/.github,
base current `origin/main`, one PR. The builder holds no merge authority.

## Defect (test defect, flake class 5: timing)

`ci_evidence()` in
`.claude/skills/l9-projection-admission/tests/test_check_admission_closure.py` builds the
pull-request merge record with `git commit-tree` without pinning author or committer dates.
`MergeRevisionCoordinate.test_two_identical_correct_revision_lines_are_satisfied`
(`test_ci_evidence_obligation.py`) calls it twice and expects the same merge sha. When a
one-second boundary falls between the two calls, the REVISION lines name one merge and the
record names another, and the verdict is `unresolved` instead of `satisfied` (observed under
load: `8d47cef…` against `1940e01…`).

## Fix

Pin `GIT_AUTHOR_DATE` and `GIT_COMMITTER_DATE` in that helper's git environment, so the same
(main, HEAD) always yields the same merge commit. The assertion is unchanged and nothing is
skipped or retried.

## Write paths

- `.claude/skills/l9-projection-admission/tests/test_check_admission_closure.py`
- this file

## Acceptance

- The test passes deterministically. A scratch run that sleeps 1.1 s before each
  `ci_evidence()` call fails on unmodified main (`'unresolved' != 'satisfied'`) and passes
  with the fix.
- `make validate` exits 0.
- Every CI check is green at the live head.
