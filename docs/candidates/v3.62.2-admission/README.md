# v3.62.2 admission: pipeline record

Status: **not admitted. No owner record exists.** This pull request is where the decision for
v3.62.2 is made: the repository registration of `Quantum-L9/l9-command-center` in
`semantics/repository_registry.yaml`. The decision packet
`docs/semantic-foundation/v3.62.2/admission-decision.json` is added here only after the
repository owner's record on this pull request. Nothing in this file admits anything.

**It depends on #443.** v3.62.1, the release directly below, is also undecided. #443 carries that
decision and is decided and merged first. Until then the runtime holds v3.62.2 on it.

## Why a separate pull request

v3.62.2 reached `main` in #442 (merged 2026-12-22) without a decision packet, as v3.62.1 did in
#431. The release README says admission is the owner's merge. The admission runtime does not read
a merge that way: `evaluate_release` returns `NOT_ADMITTED` (`missing_packet`), and every release
above v3.62.2 waits on it. A decision recorded after its pull request merged is refused, so the
record cannot go on #442.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `5d5f78c99e06dbf3521c5a0e4ba58a36b42be4ab` (the merge of #442 on `main`) |
| Approved `semantics/` tree | `4b6f49cd9d17aa97f654a611a2021631454f2681` (also `main`'s tree at that commit) |
| Admitted predecessor today | v3.62.0, held by v3.62.1 (`missing_packet`) |
| Subject digest | `sha256:5bbfc830636d0633efd7bb3f272b3b4bfcba083721eb1bc860e9e76e72aa33e6` |

`admission_runtime.derive_subject` at `main` `5d5f78c9` returns that digest with no refusal. It
returns the same digest with v3.62.1 assumed admitted, so deciding #443 does not change the line.
`binding_problems` reports none: [`evidence/runtime-subject.json`](evidence/runtime-subject.json).

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.62.2 4b6f49cd9d17aa97f654a611a2021631454f2681 sha256:5bbfc830636d0633efd7bb3f272b3b4bfcba083721eb1bc860e9e76e72aa33e6 verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Pipeline run at `main` `5d5f78c9`

- `scripts/validate-semantics.py`: exit 0.
- `discover_admission_subject.py --write-subject`: exit 0, `status: pass`, no gap, no required
  dependency, no unclassified change. The admitted base is v3.62.0, so this subject also covers
  v3.62.1's entry: both change one source, `l9.source/repository-registry@1`.
  [`evidence/subject.json`](evidence/subject.json),
  [`evidence/discovery.json`](evidence/discovery.json); `--declared` exits 0:
  [`evidence/subject-declared-closure.json`](evidence/subject-declared-closure.json).
- `check_admission_closure.py --require released`: exit 2, verdict `REGISTERED`. Registration,
  release and local validation pass. Unresolved: `ci_verification` and
  `ci_suite:l9-projection-admission`.
  [`evidence/closure-released-5d5f78c9.json`](evidence/closure-released-5d5f78c9.json). This
  output binds `5d5f78c9`, not any later head.

## Required before this merges

**Both rules that produce the evidence must be live again.** The live organization ruleset
`L9 canonical CI required` (id 21895545, changed 2026-12-21T10:45:07Z, read 2026-12-23) lost two
things:

- the `workflows` rule that runs Core's `.github/workflows/org-ci.yml` from
  `Quantum-L9/l9-ci-core` at `refs/heads/main`;
- the required check `Analyze (central Core)`: its list is empty.

The first starts the run and the second makes the merge queue wait for it. No workflow in this
repository runs on `merge_group`, so with only the check restored nothing would report it.
#441 records both, exactly, in `rulesets/l9-canonical-ci-required.json`; `main`'s copy of that file
excludes this repository and must not be applied. Either of these restores them here:

- the organization-wide ruleset recorded in #441; or
- a separate active organization ruleset, under another name, with the same two rules and only this
  repository's default branch as its target.

The runtime reads the rules in effect on `main`, not a ruleset id, so either one serves. Keep the
check without an integration id, as #441 records it: two rulesets that name different sources for
one check are refused as conflicting.

The merge queue is active, and the runtime needs a `merge_group` run that built the merge commit.
It finds none for #442, and none has run since the ruleset changed. A decision merged in that state
would be read as not admitted, and a landed packet cannot be changed.

## What remains, in order

1. The operator restores both the `workflows` rule for Core's `org-ci.yml` and the required check
   `Analyze (central Core)`, through either ruleset above. Confirm that
   `GET /repos/Quantum-L9/.github/rules/branches/main` lists both before step 5.
2. #443 is decided and merged, and v3.62.1 reads as `ADMITTED`.
3. The line is derived again and `held_by` is empty.
4. The owner's `ADMIT-SUBJECT` record as a comment on this pull request, from their own account.
5. `materialize_packet.py --version v3.62.2 --commit 5d5f78c99e06dbf3521c5a0e4ba58a36b42be4ab --comment-id <id> --write`,
   committed here.
6. `Analyze (central Core)` runs and passes on the head that carries the packet. This pull request
   then merges through the merge queue, never by an administrator bypass. It changes no `semantics/`.
7. `evaluate_release` on `main` returns `ADMITTED`, and CI delivers the captured evidence.

#437 (v3.63.0) and #444 (v3.64.0) are decided after this one.
