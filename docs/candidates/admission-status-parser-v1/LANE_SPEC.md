# Lane spec: admission status parser (L2)

Lane id: `auditor-profile-01 / L2-admission-status-parser`.
CTO session: `session_017xwbxwwt3vXzKi2TLeyo2b`. The master approved this lane on
2026-12-01 (CTO ANSWER for D6).

## Problem (evidence)

- `.claude/skills/l9-projection-admission/scripts/check_admission_closure.py:100`
  recognised an admitted release only with
  `^Status:\s*\*\*ADMITTED(?: [A-Z][A-Z ]*)?\*\*`, read by `release_status` (about L1237).
- `docs/semantic-foundation/v3.45.0/README.md` declares
  `Release status: **admitted additive successor**`: a different label and lower case.
- `release_status` returned `OTHER` for that line. Every caller treats anything other than
  `ADMITTED` as "not admitted, keep looking", so the tooling resolved the admitted base to
  v3.44.0 (`08b2d07`) without saying so. Discovery then re-listed
  `l9.source/domain-consumer-bindings@1`, which ADR-042 had already admitted.
- `discover_admission_subject.py` `admitted_base` and `named_admitted_base` (L79, L110)
  depend on `release_status`.

## Status forms in use

Survey of the status line in every `docs/semantic-foundation/v*/README.md` on `main`,
including every revision of each README in `main`'s first-parent history:

| Form | Classification |
| --- | --- |
| `Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-0NN, date).` | admitted |
| `Release status: **admitted additive successor** (ADR-042, date). …` | admitted |
| `Status: **ADDITIVE SUCCESSOR CANDIDATE**` (also with a trailing `.`) | candidate |
| `Status: **CORRECTIVE SUCCESSOR CANDIDATE**` | candidate |
| `Status: **REGISTRY-ONLY SUCCESSOR CANDIDATE**` | candidate |
| `Status: **REPLACEMENT CANDIDATE / RELEASE-READY**` | candidate |
| `Status: **SUCCESSOR CANDIDATE WITH ONE DECLARED MAJOR BREAK**` | candidate |

Every README revision on `main` has a status line.

## Objective

1. Recognising an admitted status does not depend on letter case, and accepts both the
   `Status:` and `Release status:` labels.
2. Fail closed: a status line that is present but unrecognised, a README with no status
   line, or an admitted label contradicted by a not-admitted word on the same line raises
   `InputError`. All three CLIs report that as `UNRESOLVED`. No caller can skip such a
   release and fall back to an older admitted base.
3. The NOT_ACCEPTED guard semantics stand: a line carrying `candidate`, `not admitted`,
   `pending` (or the other not-admitted words) never parses as admitted.

## Scope and exclusive write paths

- `.claude/skills/l9-projection-admission/scripts/check_admission_closure.py`
- `.claude/skills/l9-projection-admission/scripts/discover_admission_subject.py` (only if needed)
- `.claude/skills/l9-projection-admission/tests/**`
- `.claude/skills/l9-projection-admission/references/*.md` (accepted status forms only)
- `docs/candidates/admission-status-parser-v1/LANE_SPEC.md`

## Non-goals

No change to `semantics/`. No edit to any release record (`docs/semantic-foundation/v*/`
is immutable). No admission. No Cursor-Governance edit. Lane L1 owns `semantics/`,
`scripts/validate-semantics.py`, `docs/adr/ADR-043*` and `docs/semantic-foundation/v3.46.0/`.

## Acceptance criteria and required tests

- On the real tree, `discover_admission_subject.py --admitted-base v3.45.0` resolves the
  base to v3.45.0. The default `admitted_base` now tries v3.45.0 first. It still records a
  separate evidence gap that this lane does not own (`ADR-042: the decision record carries
  no decision reference`, from `verify_admission_evidence.py`) and falls back with that
  reason in `tried`. The fallback is on the record, no longer silent. Closing that gap was
  raised to the CTO as a CTO-QUESTION.
- Regression tests in `.claude/skills/l9-projection-admission/tests/`:
  - the real v3.45.0 README parses as `ADMITTED`, `named_admitted_base` on this checkout
    resolves to v3.45.0, and `admitted_base` tries v3.45.0 before any older release;
  - synthetic: lowercase admitted label; `Release status:` label; unrecognised status
    (raises); missing status line (raises); candidate, not-admitted and pending lines
    (never admitted); admitted label contradicted by a not-admitted word (raises);
    an unrecognised status on the highest release stops base selection instead of
    falling back to the older admitted release.
- `make validate check test` green.
- `python3 -m unittest discover -s .claude/skills/l9-projection-admission/tests` green.

## Merge and ordering

The master merges through `stack_safe_merge.py`. This lane never merges. This PR merges
before the v3.46.0 admission step.

## Decisions

- D5: A. Launch the lane child with source `Quantum-L9/.github` as a recorded exception to
  the 2026-11-20 source ruling (one-lane exception, recorded in ADR/lane notes); extended to
  this L2 lane by the master's approval of L2.
- D6: A. Successor contracts-conformance@2 in v3.46.0; @1 immutable, pinned to the admitted
  catalog. Master CTO ANSWER 2026-12-01: a separate L2 lane for a case-insensitive,
  fail-closed status parser, merged before the v3.46.0 admission.
- Lane-local: an unresolved status raises `InputError` from `release_status` itself, rather
  than returning a new value each caller must check. That makes every caller fail closed,
  including `verify_admission_evidence.py`, which is outside this lane's paths.

## Audit finding F-284-1 (replacement PR #298)

The independent audit of #284@cbfd9986 returned FAIL with one finding, carried into #298 by
the cherry-picks. Run as a script, `check_admission_closure.py` is `__main__`, while
`discover_admission_subject.py` and `verify_admission_evidence.py` import it by name as
`check_admission_closure`, a second module copy with a second `InputError` class.
`except InputError` in `main()` missed the copy discover raised, so a named
`--admitted-base` that is not admitted, or an unrecognised status on the default base,
died with a traceback and exit 1 instead of verdict `UNRESOLVED` and exit 2. That broke
objective 2.

- Test first: `tests/test_closure_cli_unresolved.py` (supplied by the CTO, verbatim) runs the
  CLI as a subprocess on both cases. It failed 2/2 at 6802e2c.
- Fix (lane-local): before `main()`, the script's `__main__` block registers itself as
  `sys.modules["check_admission_closure"]` (`setdefault`), so every importer shares one
  `InputError`. The other two CLIs already catch `cac.InputError` from the one imported
  module and need no change.
- On the real tree, `--admitted-base v3.0.0` now exits 2 with
  `UNRESOLVED: v3.0.0 is not ADMITTED on <main>`; `--admitted-base v3.45.0` still exits 0.

## Publication overlap with #284

PR_OVERLAP=ignore: #298 is the declared replacement of #284 (master CTO ANSWER option (c), 2026-12-01); #284 is closed by the master under operator decision M12 when #298 merges; the overlap is by construction.

## Review finding: contradicted admitted label (CodeRabbit on #298)

`Status: **admitted but revoked**` classified as `ADMITTED`: the admitted label accepted any
plain-word suffix, and `revoked` is not a not-admitted word. Lane-local decision: the
admitted label is now an allow-list, `admitted` alone or `admitted <kind> successor` with a
kind a candidate label names (`additive`, `corrective`, `registry-only`, `replacement`), in
any case. Any other suffix fails closed as `UNRESOLVED`. Every admitted release on `main`
uses `admitted additive successor`. Tests first: three label-internal contradictions added
to `CONTRADICTED_FORMS` in `tests/test_release_status.py` failed, then passed.

Follow-up (CodeRabbit): `Status: **admitted but withdrawn**` fell through the allow-list to
the not-admitted branch and returned `NOT_ADMITTED`, so `admitted_base` could skip it and
select an older base. A bold label that opens with the word `admitted` but is not an
allow-listed admitted form now raises `UNRESOLVED` before the not-admitted fallback.
Tests first: three such labels in `CONTRADICTED_FORMS`, plus a base-selection test that
expects `UNRESOLVED` rather than a fallback to v1.0.0.
