# v3.61.0 admission: pipeline record

Status: **not admitted.** This pull request carries the decision for v3.61.0
(`l9.source/receipt-catalog@1`, evidence reuse; ADR-053). The decision packet
`docs/semantic-foundation/v3.61.0/admission-decision.json` is added here only after the
repository owner's record on this pull request. Nothing in this file admits anything.

## Why a separate pull request

v3.61.0's semantics reached `main` as a candidate in #425, with v3.62.0 (#429) stacked into
the same merge. The runtime refuses a decision recorded after its pull request merged
(`decision_order_problems`), so the owner's record cannot go on #425. It goes here, before
this pull request merges, and this merge is the one the packet takes effect with.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `f1fec711258a6ae96342bf62823ab464441a84c1` (in `main`'s history; changes only `semantics/receipt_catalog.yaml` against v3.60.0) |
| Approved `semantics/` tree | `35c11222edf24ab3407a56178f44a068c4c48fe8` |
| Admitted predecessor | v3.60.0 (`a30491ef6619ab0b2d629d494e86c475b3e0ff59`) |
| Subject digest | `sha256:4f5a1bc84fd47e279f01b50b31647cd211ccf7c7a23ac5d6c9f12e4341393dbb` |

`admission_runtime.derive_subject` at `main` `d75ff1d` returns that digest with no refusal:
[`evidence/runtime-subject.json`](evidence/runtime-subject.json). It equals the digest ADR-053
records.

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.61.0 35c11222edf24ab3407a56178f44a068c4c48fe8 sha256:4f5a1bc84fd47e279f01b50b31647cd211ccf7c7a23ac5d6c9f12e4341393dbb verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Pipeline run at `main` `d75ff1d`

- `discover_admission_subject.py --candidate f1fec71… --write-subject`: exit 0, `status: pass`,
  base v3.60.0, no gap, no required dependency, no unclassified change. Subject: one canonical
  source, `l9.source/receipt-catalog@1`. [`evidence/subject.json`](evidence/subject.json),
  [`evidence/discovery.json`](evidence/discovery.json); `--declared` exits 0:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).
- `check_admission_closure.py --require released`: exit 2, verdict `REGISTERED`. Registration,
  release and local validation pass. Unresolved: `ci_verification` (no CI evidence exists before
  this pull request has a run) and `ci_suite:l9-projection-admission`.
  [`evidence/closure-released-d75ff1d.json`](evidence/closure-released-d75ff1d.json). This
  output binds `d75ff1d`, not any later head.

## Friction found and resolved: binding (#430)

`main`'s `semantics/` tree is `1643885e…` because v3.62.0's changes landed in the same merge.
Before #430, `binding_problems` required the decision's merge to carry exactly the approved
tree, so v3.61.0 was a subject mismatch and every release above it held on it. #430
(`d75ff1d`) binds a candidate-first release when the subject commit is an ancestor of the
decision's merge, that merge changes no `semantics/`, and a higher release was already recorded
on `main`. `evidence/runtime-subject.json` shows both results at `d75ff1d`: no problem with the
repaired rule, the mismatch without it.

## What remains

1. The owner's `ADMIT-SUBJECT` record as a comment on this pull request.
2. `materialize_packet.py --version v3.61.0 --commit f1fec71… --comment-id <id> --write`.
3. This pull request merges through the merge queue. The decision's merge must change no
   `semantics/`; this pull request touches none.
4. `evaluate_release` on `main` must return `ADMITTED` for v3.61.0.
