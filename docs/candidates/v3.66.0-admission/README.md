# v3.66.0 admission: pipeline record

Status: **not admitted.** This pull request is where the decision for v3.66.0 is made. No owner record on this pull request exists yet.
The packet `docs/semantic-foundation/v3.66.0/admission-decision.json` is added here only after the
repository owner's record on this pull request. Nothing in this file admits anything.

## Why a separate pull request

v3.66.0 (ADR-061) reached `main` as a candidate in #478. The owner's record on #478 (8114035721) was
written after it had merged, so no packet may name it. The runtime takes a decision through the merge
of the pull request its record is on.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `1eb7a4f9a13b40520a6d29a5c2867bd22910915d` |
| Approved `semantics/` tree | `607215233c0b1bd7a8b60eb18af5332ed9edfc14` |
| Admitted predecessor | v3.65.0, once its own decision is in effect |
| Subject digest | `sha256:a6aba0080a5c196caafb99106ae66069c0f4e6627bfe82f69220e196b57176a3` |

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.66.0 607215233c0b1bd7a8b60eb18af5332ed9edfc14 sha256:a6aba0080a5c196caafb99106ae66069c0f4e6627bfe82f69220e196b57176a3 verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Rehearsal

On a throwaway clone of `main` `dab35801` with #483 merged, and stand-ins for the owner's records and
both merges, `evaluate_release` returned `ADMITTED` for v3.65.0 and v3.66.0, in that order, at the
approved digests. v3.65.0 has since been admitted for real: #488, evidence #490.

## What remains, in order

1. v3.65.0 reads `ADMITTED` on `main`. The digest above is measured from it.
2. The owner writes the line above as a comment **on this pull request while it is open**, from their
   own account, and does not edit it afterwards.
3. `materialize_packet.py --version v3.66.0 --commit 1eb7a4f9a13b40520a6d29a5c2867bd22910915d --comment-id <id> --write`,
   committed here. `make check` refuses an invalid packet in the required check (#491).
4. `Analyze (central Core)` passes on that head, and this merges through the merge queue, never by a
   bypass: the queue's own `merge_group` run is the evidence of the merge. It changes no `semantics/`.
5. `evaluate_release` on `main` returns `ADMITTED`, and CI delivers the captured evidence.

#479 (v3.67.0) is decided after this one.
