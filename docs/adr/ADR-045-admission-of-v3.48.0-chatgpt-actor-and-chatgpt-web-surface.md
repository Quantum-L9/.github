# ADR-045 — Admission of v3.48.0: the ChatGPT Actor and the chatgpt-web Surface

**Status:** Accepted for semantic-foundation v3.48.0. The repository owner confirmed admission on 2026-12-06 for the exact subject `ADMIT-SUBJECT v3.48.0 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3 sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901 verify=PASS`. Release v3.48.0, semantic tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`, digest `sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901`, independent verification reported PASS, and the content is exclusively the ChatGPT actor, the `chatgpt-web` surface and the two corresponding identity-assurance schema changes. The confirmation was given to the campaign scu-2026-12 master CTO session (`session_01FYrDGY19Xaq4HRy7MFRg3g`) at about 22:30Z and relayed verbatim through the Foundation CTO session (`session_01FYrDGWbkprVzGm95NW8jvC`) to the session that wrote this record. The owner wrote:

> "Record this decision through the existing Foundation admission mechanism, verifying the exact subject and evidence binding."
>
> "This grants no credentials, Memory access, domain bindings, execution authority or deployment authority."
>
> "Complete ADR-045 and continue the ordered release train. Preserve the distinction between admitted semantics and qualified compiler realization."

It follows the owner's earlier decision the same day to admit the intended additive delta (ChatGPT as an actor distinct from Codex, `chatgpt-web` as a separate surface, the two identity-assurance schema changes), with the obsolete `chatgpt-connector` digest not reused. This record is the explicit decision record that `semantics/authority_model.yaml#admission_rules` requires. It takes effect when the pull request that adds it merges into `main`.

## Subject

| Item | Value |
|---|---|
| Release | Semantic Foundation **v3.48.0**, additive successor to v3.47.0. |
| Pull request | Quantum-L9/.github#303 cut the candidate. It was merged into `main` at `7ed3ac561c24443b4d687511beab8be940ef527f` from head `bb5bce5dd8381952d0458e76d12181bec003de44` while still a candidate. |
| Approved semantic tree | `semantics/` tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`. It is identical at #303 head `bb5bce5dd8381952d0458e76d12181bec003de44`, at the merge `7ed3ac561c24443b4d687511beab8be940ef527f` and at `main` `62055483679ba84c9dc94a375a351f70e01a5939`. The admission commit changes no `semantics/` file. Because v3.49.0 (Quantum-L9/.github#315) merged into `main` before this record, `semantics/` at the admission commit also carries v3.49.0's additive delta; the admitted subject is this tree, not that one. |
| Subject digest | `sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901`, the canonical-JSON digest of the subject records at that tree (`check_admission_closure.py` `digest(registration(...).records)`, registration `pass`, no gaps), identical at `bb5bce5` and `6205548`. |
| Obsolete coordinate | The subject at `fd8c16d` named `chatgpt-connector` (tree `82c2d68ad38c7b527fba3842753202ae6b1054b2`, digest `sha256:ac3dfd81011409e845fd5f7355438e8eb23c4e16c1c15ce367b98c9182d20229`). It is not this subject and is not reused. `chatgpt-connector` appears nowhere in `semantics/` at `6205548`. |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |
| Effective revision | The `main` commit that merges this record. |

Definitions admitted (the four-artifact delta, `discover_admission_subject.py` against the v3.47.0 admission commit `95015fcb19fa5125073d38b1f706088676853598`):

- `l9.source/actor-registry@1` (`semantics/actor_registry.yaml`): actor `chatgpt` (`kind: agent`), coordinate `l9.actor-registry/global@1#chatgpt`, distinct from Codex.
- `l9.source/surface-registry@1` (`semantics/surface_registry.yaml`): surface `chatgpt-web`, coordinate `l9.surface-registry/global@1#chatgpt-web`.
- `semantics/identity_assurance_projection.schema.yaml` and `semantics/identity_assurance_composition.schema.yaml` (declared revisions): the actor and surface `id` enums gain `chatgpt` and `chatgpt-web`; the census minimums move to 7 actors and 12 surfaces.

Discovery reported no gaps, no changed derived coordinates and no unclassified changes; only these four files differ under `semantics/` between `95015fc` and `6205548`.

## Evidence relied on

- `docs/semantic-foundation/v3.48.0/RELEASE_VALIDATION.md`: validator, SC-008 and `make check`/`make test` at the candidate.
- The subject recomputation above (discovery and registration at `bb5bce5` and `6205548`).
- **NOT RUN:** a rehearsal producer run. Downstream usability stays Unknown; this record claims none.

## What admission does not establish

- No credential, Memory access, domain binding, execution or deployment authority (the owner's words above). No `chatgpt` domain consumer binding exists.
- Qualified compiler realization. Admitted semantics and qualified compiler realization stay distinct; downstream usability is not claimed.

## Consequences

- v3.48.0 becomes `ADMITTED ADDITIVE SUCCESSOR`. Its README, MANIFEST and RELEASE_VALIDATION status lines change, and its ADR count and HASHES include this record; nothing else in the v3.48.0 record and no `semantics/` file changes.
- The v3.49.0 candidate record (the highest release since Quantum-L9/.github#315 merged, which SC-008 judges) counts and hashes this record and names v3.48.0 as the last admission on record. That is its single re-cut; v3.49.0 stays a candidate.
