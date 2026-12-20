# v3.62.0 admission: pipeline record

Status: **not admitted.** This pull request carries the decision for v3.62.0
(`l9.schema/law-ir@1` and the validation-only `LocalSATBinding` for `logic-sat/v1`). The
decision packet `docs/semantic-foundation/v3.62.0/admission-decision.json` is added here only
after the repository owner's record on this pull request. Nothing in this file admits anything.

v3.62.0's semantics reached `main` as a candidate in #429, stacked into #425. The runtime
refuses a decision recorded after its pull request merged, so the owner's record goes here.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `d16b0a6f0a933ebc92b0ddafa821c8192fab06f9` (the merge of #425 on `main`) |
| Approved `semantics/` tree | `1643885ea5e6631ed9df2609b305f8ea23a5de87` (also `main`'s tree at `560b72a`) |
| Admitted predecessor | v3.61.0 (admitted by #432, merge `0b122799c228c95e5445b0c651be527e7b7bcc78`, approved subject `f1fec71`) |
| Subject digest | `sha256:9bbf7006cddef9cdbe691b6439f10c463c4d143dbbd4c302550d2db95a0e2b10` |

`admission_runtime.derive_subject` at `main` `560b72a` returns that digest with no refusal, and
`binding_problems` reports none: [`evidence/runtime-subject.json`](evidence/runtime-subject.json).

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.62.0 1643885ea5e6631ed9df2609b305f8ea23a5de87 sha256:9bbf7006cddef9cdbe691b6439f10c463c4d143dbbd4c302550d2db95a0e2b10 verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Pipeline run

- `discover_admission_subject.py --candidate d16b0a6… --write-subject` (run at `main` `0b12279`
  with the verifier repair of #433): exit 0, `status: pass`, admitted base v3.61.0 (subject
  `f1fec71`), no gap, no required dependency, no unclassified change. Subject: canonical sources
  `l9.source/binding-catalog@1`, `l9.source/ir-catalog@1`, `l9.source/vocabulary@1` and schema
  `law_ir.schema.yaml`. [`evidence/subject.json`](evidence/subject.json),
  [`evidence/discovery.json`](evidence/discovery.json); `--declared` exits 0:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).
- `check_admission_closure.py --require released` is not re-run here. For v3.61.0 it reached
  `REGISTERED` with `ci_verification` and `ci_suite:l9-projection-admission` unresolved, the
  same position v3.60.0 was admitted in (its `RELEASE_VALIDATION.md`).

## Run on the repaired pipeline

v3.61.0's admission found three defects, all repaired on `main` before this pull request:

- #430: a candidate-first release binds when its approved subject is an ancestor of the
  decision's merge, the merge changes no `semantics/`, and a higher release was already on main.
  v3.62.0 does not need it: its approved tree is `main`'s own.
- #432: a decision `main` does not carry is pending, not unresolved, when its evidence cannot
  be read (Core's token-less run).
- #433: a candidate-first release's record is proven against its approved subject, so v3.61.0
  is the admitted base here; and v3.61.0's captured evidence is on `main`.

## What remains

1. The owner's `ADMIT-SUBJECT` record as a comment on this pull request.
2. `materialize_packet.py --version v3.62.0 --commit d16b0a6… --comment-id <id> --write`.
3. This pull request merges through the merge queue; it changes no `semantics/`.
4. `evaluate_release` on `main` returns `ADMITTED` for v3.62.0, and its captured evidence
   (`verify_released.py --capture-missing`) is committed under `admission-evidence/`.
