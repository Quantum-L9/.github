# ADR-045 — Admission of v3.48.0: the ChatGPT Actor and the chatgpt-web Surface

**Status:** Proposed — operator confirmation of `ADMIT-SUBJECT v3.48.0 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3 sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901` PENDING.

The operator decided on 2026-12-06 to admit the intended additive delta of v3.48.0: ChatGPT as an actor distinct from Codex, `chatgpt-web` as a separate surface, and the two corresponding identity-assurance schema changes. The decision was relayed through the campaign scu-2026-12 master CTO session. It directed that the exact candidate revision, semantic tree and digest be resolved and bound through the existing admission mechanism, that the obsolete `chatgpt-connector` digest not be reused, and that the actual subject be confirmed to match the four-artifact delta. Confirmation of that exact coordinate has not been recorded. Until it is, this record does not admit v3.48.0 and the release stays an `ADDITIVE SUCCESSOR CANDIDATE`.

Subject line presented for confirmation:

`ADMIT-SUBJECT v3.48.0 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3 sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901 verify=PASS`

## Subject

| Item | Value |
|---|---|
| Release | Semantic Foundation **v3.48.0**, additive successor to v3.47.0. |
| Pull request | Quantum-L9/.github#303 cut the candidate. It was merged into `main` at `7ed3ac561c24443b4d687511beab8be940ef527f` from head `bb5bce5dd8381952d0458e76d12181bec003de44` while still a candidate. |
| Semantic tree | `semantics/` tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`, identical at #303 head `bb5bce5`, at the merge `7ed3ac5` and at `main` `62055483679ba84c9dc94a375a351f70e01a5939`. This record changes no `semantics/` file. |
| Subject digest | `sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901`, the canonical-JSON digest of the subject records at that tree (`check_admission_closure.py` `digest(registration(...).records)`, registration `pass`, no gaps), identical at `bb5bce5` and `6205548`. |
| Obsolete coordinate | The subject at `fd8c16d` named `chatgpt-connector` (tree `82c2d68ad38c7b527fba3842753202ae6b1054b2`, digest `sha256:ac3dfd81011409e845fd5f7355438e8eb23c4e16c1c15ce367b98c9182d20229`). It is not this subject and is not reused. `chatgpt-connector` appears nowhere in `semantics/` at `6205548`. |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |
| Effective revision | None while confirmation is pending. Once confirmed, the `main` commit that merges this record. |

Definitions proposed for admission (the four-artifact delta, `discover_admission_subject.py` against the v3.47.0 admission commit `95015fcb19fa5125073d38b1f706088676853598`):

- `l9.source/actor-registry@1` (`semantics/actor_registry.yaml`): actor `chatgpt` (`kind: agent`), coordinate `l9.actor-registry/global@1#chatgpt`, distinct from Codex.
- `l9.source/surface-registry@1` (`semantics/surface_registry.yaml`): surface `chatgpt-web`, coordinate `l9.surface-registry/global@1#chatgpt-web`.
- `semantics/identity_assurance_projection.schema.yaml` and `semantics/identity_assurance_composition.schema.yaml` (declared revisions): the actor and surface `id` enums gain `chatgpt` and `chatgpt-web`; the census minimums move to 7 actors and 12 surfaces.

Discovery reported no gaps, no changed derived coordinates and no unclassified changes; only these four files differ under `semantics/` between `95015fc` and `6205548`.

## Evidence relied on

- `docs/semantic-foundation/v3.48.0/RELEASE_VALIDATION.md`: validator, SC-008 and `make check`/`make test` at the candidate.
- The subject recomputation above (discovery and registration at `bb5bce5` and `6205548`).
- **NOT RUN:** a rehearsal producer run. Downstream usability stays Unknown; this record claims none.

## What admission would not establish

- No credential, Memory grant, domain consumer binding, execution or deployment authority. No `chatgpt` domain consumer binding exists.
- Downstream compiler qualification, which stays a separate concern.

## Consequences

- While pending: nothing changes semantically. The v3.48.0 record and the v3.49.0 record (the highest release since Quantum-L9/.github#315 merged, which SC-008 judges) count and hash this ADR; both keep their candidate status.
- On confirmation: one commit flips this record to Accepted and the v3.48.0 status lines to ADMITTED, following ADR-044 (`222d158`); the v3.49.0 candidate record (Quantum-L9/.github#315) is then re-cut once to name v3.48.0 as admitted.
