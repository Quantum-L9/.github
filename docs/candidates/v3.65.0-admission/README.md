# v3.65.0 admission: pipeline record

Status: **not admitted.** This pull request is where the decision for v3.65.0 is made. It replaces a packet that never took effect.
The packet `docs/semantic-foundation/v3.65.0/admission-decision.json` is replaced here only after the
repository owner's record on this pull request. Nothing in this file admits anything.

## Why a separate pull request

v3.65.0 (ADR-060) reached `main` as a candidate in #474. The owner's first record was written on #474
after it had merged, on an agent's wrong instruction, so the packet #481 landed names a decision that
can never take effect (`ineffective_decision`). #483 lets exactly such a packet be replaced, once.
Keep that first comment (8114030355): the replacement is judged against it.

## Subject (derived by the runtime, not transcribed)

| Item | Value |
| --- | --- |
| Candidate subject commit | `754f2f24402dcdb96a2bb7171f66ebe0edf95853` |
| Approved `semantics/` tree | `800e51f7e6acdb088309cf3cb022b86e23bbfd23` |
| Admitted predecessor | v3.64.0 |
| Subject digest | `sha256:efefe4004d33decf179eab72e58a5d24c7c92042cf919df4f4215cd145c457fa` |

The owner's line, in the form `admission_runtime.owner_line` fixes:

```
ADMIT-SUBJECT v3.65.0 800e51f7e6acdb088309cf3cb022b86e23bbfd23 sha256:efefe4004d33decf179eab72e58a5d24c7c92042cf919df4f4215cd145c457fa verify=PASS
```

It is quoted so the owner can copy it. It is not a decision.

## Rehearsal

On a throwaway clone of `main` `dab35801` with #483 merged, and stand-ins for the owner's records and
both merges, `verify_released.incoming` passes each packet before its merge, and `evaluate_release`
then returns `ADMITTED` for v3.65.0 and v3.66.0, in that order, at the approved digests.

## What remains, in order

1. #483 is on `main`. Without it the replacement is refused as a changed packet.
2. The owner writes the line above as a comment **on this pull request while it is open**, from their
   own account, and does not edit it afterwards.
3. `materialize_packet.py --version v3.65.0 --commit 754f2f24402dcdb96a2bb7171f66ebe0edf95853 --comment-id <id> --write`,
   committed here. `verify_released.py --pull-request <this one>` passes on that head.
4. `Analyze (central Core)` passes on that head, and this merges through the merge queue, never by a
   bypass: the queue's own `merge_group` run is the evidence of the merge. It changes no `semantics/`.
5. `evaluate_release` on `main` returns `ADMITTED`, and CI delivers the captured evidence.

**There is no second replacement.** Steps 2 to 4 are checked before the merge, because a replacement
that does not take effect is refused for good.
