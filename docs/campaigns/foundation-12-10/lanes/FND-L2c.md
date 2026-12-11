# FND-L2c: consume Core's v4 Analyze receipt

Campaign `foundation-12-10`, lane FND-L2c (CTO ASSIGN FND-A10). Defect fix in the
l9-projection-admission gate. No semantics, release record or ledger changes.

## Defect

Core moved its Analyze receipt to `l9.core-analyze-receipt/v4` (l9-ci-core#521, merged
`6581cdad`; `tools/analyze_receipt.py:82` `SCHEMA`, `:88` `COMPLETENESS`). Foundation's
consumer, `check_admission_closure.py` on `main` `55eb7aa`, accepted only v3 (`:212`, checked at
`:3645`) and required `completeness.status == "complete"` (`:3756`), which v4 never emits. Every
real v4 receipt therefore stayed `unresolved`, and `ci_suite:l9-projection-admission` could not
be satisfied for any subject.

## Change

| File | Change |
| --- | --- |
| `scripts/check_admission_closure.py` | Reads each receipt under the version it names. v3: status `complete`. v4: status `unscoped`, Core's full-run status. Both still require `complete` true, scope `full`, missing 0, not partial, no uncovered roots and declared roots non-empty. Structure typing of the counts is gated on `complete` true instead of a version-specific status. Nothing else changes. |
| `tests/test_ci_evidence_obligation.py` | Synthetic receipts follow v4 (`unscoped`, `selected_suite.selection`, `verdict.omission_gate`). Version-rule tests added. `RecordedCoreReceipts` judges real artifacts. |
| `tests/recorded_core_receipts/` | Real receipt artifacts as GitHub served them, plus `records.json`: the REST records that bind each one independently of the receipt. |
| `SKILL.md` | A35a/A42 text updated to v4 and to the recorded qualification. |

## Decisions recorded

- **`complete_scoped` does not qualify.** Core assigns it only to `scoped` or `none` runs, judged
  against their own selection, and clears `uncovered_roots` for them (`_state`,
  `completeness_for`; the v4 schema requires scope `scoped`/`none` for it). This consumer's
  obligation is the full suite, so a scoped selection never attests it. Scope is off for
  `.github` in any case.
- **v3 stays readable.** Runs on #349 (`b38362bb`, run 48441125672) and #351 carry v3 receipts
  with `complete` true. A receipt is Core's record at its own `core_sha`, so rejecting v3 would
  discard valid evidence for already-qualified heads. v3 keeps exactly its prior rule.

## Evidence

| Artifact | Run | Schema | Completeness | Expected |
| --- | --- | --- | --- | --- |
| 16457310641 | 48645474775 (#354 head `09a0daa3`, merge `e86cafbd`) | v4 | `unscoped`, complete true, 129/129 | satisfied |
| 16353111627 | 48441125672 (#349 head `b38362bb`) | v3 | `complete`, complete true | satisfied |
| 16461833902 | 48661037560 | v4 | `unknown` (cancelled) | unresolved |
| 16329754908 | 48390279562 | v3 | `incomplete`, complete false | unresolved |
| 16323101009 | 48376649651 | v3 | `unknown` | unresolved |

Fail-first: against `main`'s consumer the real v4 receipt test fails
(`is not a l9.core-analyze-receipt/v3 receipt`). With this change it passes.

## Acceptance

- `make validate` exits 0.
- The recorded v4 receipt test fails on `main` and passes here.
- CI checks are green.
- End to end: `check_admission_closure.py --require released --ci-evidence` bound to run
  48645474775 (an `l9.projection-admission-ci-evidence/v1` envelope assembled from the REST
  bodies of that run attempt, its jobs, the `Analyze (central Core)` log, Core's `org-ci.yml`
  at `c0e7cd53`, the `c0e7cd53...main` comparison, merge record `e86cafbd` and the run's
  artifacts), against candidate `09a0daa3` (#354 head) with subject
  `docs/candidates/v3.55.0-cumulative-admission/subject.json`. Result: exit 0, verdict
  `RELEASED_CANDIDATE`, `unresolved_obligations` empty, and `ci_suite:l9-projection-admission`
  satisfied by the receipt (129 of 129 expected tests collected and passed at `e86cafbd`).
  Before this change, the same receipt left that obligation `unresolved`.
