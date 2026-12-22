# v3.62.1 admission: pipeline record

Status: **not admitted. No owner record exists.** This pull request is where the decision for
v3.62.1 is made: the repository registration of `Quantum-L9/l9-feedback-gateway` in
`semantics/repository_registry.yaml`. The decision packet
`docs/semantic-foundation/v3.62.1/admission-decision.json` is added here only after the
repository owner's record on this pull request. Nothing in this file admits anything.

## Why a separate pull request

v3.62.1 reached `main` in #431 (merged 2026-12-21) without a decision packet. Its own release
README says admission is the owner's merge. The admission runtime does not read a merge that
way: above v3.56.0 only a packet bound to an `ADMIT-SUBJECT` record admits a release, so
`evaluate_release` returns `NOT_ADMITTED` (`missing_packet`), and every release above v3.62.1
waits on it. The runtime also refuses a decision recorded after its pull request merged
(`decision_order_problems`), so the record cannot go on #431. v3.61.0 (#432) and v3.62.0 (#434)
were decided the same way as here.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `1eeddcc0544e926acde7c81e6c2cc8c0c8ee4a3e` (the merge of #431 on `main`) |
| Approved `semantics/` tree | `bf9d6ccd48ed790d883089972841a9fdb76fe368` (also `main`'s tree at that commit) |
| Admitted predecessor | v3.62.0 (admitted by #434, merge `218057b03a76f7af51cf51f5cc647831b1de772e`, approved subject `d16b0a6`) |
| Subject digest | `sha256:e5258d8a37cf7c820f4af8e7e2e192e88b9d0a06fb469c24caa31ac2ccb8276b` |

`admission_runtime.derive_subject` at `main` `1eeddcc0` returns that digest with no refusal,
nothing pending holds it, and `binding_problems` reports none:
[`evidence/runtime-subject.json`](evidence/runtime-subject.json).

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.62.1 bf9d6ccd48ed790d883089972841a9fdb76fe368 sha256:e5258d8a37cf7c820f4af8e7e2e192e88b9d0a06fb469c24caa31ac2ccb8276b verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Pipeline run at `main` `1eeddcc0`

- `scripts/validate-semantics.py`: exit 0.
- `discover_admission_subject.py --write-subject`: exit 0, `status: pass`, admitted base v3.62.0,
  no gap, no required dependency, no unclassified change. Subject: one canonical source,
  `l9.source/repository-registry@1`. [`evidence/subject.json`](evidence/subject.json),
  [`evidence/discovery.json`](evidence/discovery.json); `--declared` exits 0:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).
- `check_admission_closure.py --require released`: exit 2, verdict `REGISTERED`. Registration,
  release and local validation pass. Unresolved: `ci_verification` and
  `ci_suite:l9-projection-admission`, the position v3.61.0 was decided in.
  [`evidence/closure-released-1eeddcc0.json`](evidence/closure-released-1eeddcc0.json). This
  output binds `1eeddcc0`, not any later head.

## Required before this merges

**The required CI check must be live again.** `main`'s effective rules list no required status
check (`required_status_checks: []`, read 2026-12-22; #441 records the decision to restore it).
The merge queue is active, and the runtime needs a `merge_group` run that built the merge
commit. It finds one for #434 and #436 and none for #438, #440 and #431. A decision merged in
that state would be read as not admitted, and a landed packet cannot be changed.

## What remains, in order

1. The operator restores the required check `Analyze (central Core)` on the live ruleset.
2. The owner's `ADMIT-SUBJECT` record as a comment on this pull request, from their own account.
3. `materialize_packet.py --version v3.62.1 --commit 1eeddcc0544e926acde7c81e6c2cc8c0c8ee4a3e --comment-id <id> --write`,
   committed here.
4. This pull request merges through the merge queue. It changes no `semantics/`.
5. `evaluate_release` on `main` returns `ADMITTED`, and CI delivers the captured evidence.

#437 (v3.63.0) and every later release are decided after this one. #442 (v3.62.2) changes the
same registry file. If it merges first, the subject commit and the line above do not change.
