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
| Approved semantic tree | Coordinate 1, the semantic subject: `semantics/` tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`. It is identical at #303 head `bb5bce5dd8381952d0458e76d12181bec003de44`, at the merge `7ed3ac561c24443b4d687511beab8be940ef527f` and at `main` `62055483679ba84c9dc94a375a351f70e01a5939`. The admission commit changes no `semantics/` file. |
| Decision revision | Coordinate 2, the admission decision: the owner's confirmation of 2026-12-06 (about 22:30Z, quoted in the status line) binds the subject at revision `62055483679ba84c9dc94a375a351f70e01a5939`, the last `main` commit whose `semantics/` is the subject tree; its subject tree and digest were computed there and at `bb5bce5`. It is not the tree of any later `main` commit. |
| Repository HEAD at writing | Coordinate 3, the repository state this record was written against: `main` HEAD `aa10386465ed4945be11b1ce4c37678c8219fd39` (`semantics/` tree `cde741d6feeb2e9b2b75e3de7df87297e4238d96`), which already carries the v3.49.0 candidate (Quantum-L9/.github#315). The three coordinates are distinct; only coordinate 1 is admitted. |
| Subject digest | `sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901`, the canonical-JSON digest of the subject records at that tree (`check_admission_closure.py` `digest(registration(...).records)`, registration `pass`, no gaps), identical at `bb5bce5` and `6205548`. |
| Obsolete coordinate | The subject at `fd8c16d` named `chatgpt-connector` (tree `82c2d68ad38c7b527fba3842753202ae6b1054b2`, digest `sha256:ac3dfd81011409e845fd5f7355438e8eb23c4e16c1c15ce367b98c9182d20229`). It is not this subject and is not reused. `chatgpt-connector` appears nowhere in `semantics/` at `6205548`. |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

Admitted definitions (the four-artifact delta, `discover_admission_subject.py` against the v3.47.0 admission commit `95015fcb19fa5125073d38b1f706088676853598`):

- `l9.source/actor-registry@1` (`semantics/actor_registry.yaml`): actor `chatgpt` (`kind: agent`), coordinate `l9.actor-registry/global@1#chatgpt`, distinct from Codex.
- `l9.source/surface-registry@1` (`semantics/surface_registry.yaml`): surface `chatgpt-web`, coordinate `l9.surface-registry/global@1#chatgpt-web`.
- The payload schemas `identity_assurance_projection.schema.yaml` and `identity_assurance_composition.schema.yaml` in `semantics/` (declared revisions): the actor and surface `id` enums gain `chatgpt` and `chatgpt-web`; the census minimums move to 7 actors and 12 surfaces.

The candidate meaning of v3.49.0 and of any later release reachable from the commit that merges this record is not admitted by this record: v3.49.0 merged into `main` before it, so that commit's `semantics/` tree is not the subject tree, and only coordinate 1 is admitted.

Discovery reported no gaps, no changed derived coordinates and no unclassified changes; only these four files differ under `semantics/` between `95015fc` and `6205548`.

## Consumer compatibility under the tightened cardinalities

The #303 identity-assurance schemas were checked against every consumer for compatibility under the tightened cardinalities (7 actors, 12 surfaces). The method: the `actors` and `surfaces` lists of `actor_registry.yaml` and `surface_registry.yaml` at `6205548` (7 actors, 12 surfaces), which the profiles select whole (`$.actors`, `$.surfaces`), were validated against every `actors`/`surfaces` descriptor of each schema with the repository's structural interpreter (`scripts/fixture_conformance_ir.schema_violations`).

Compiler-native check (phase 3 observation, candidate-only run CAND-C; its independent verification by the compiler auditor is PENDING): receipt sha256 `b07e0c05b192cdcec33331e42b3971b04cf83a98bf5c3bf58a313faeab21c5f3`, evidence tarball sha256 `7aa1f160a58d02316f6f8afdf0698b91a1c7abdb7cb553760e47f5ca4d18278b`, compiler `09d1c372`, `.github` `aa103864`, baseline `95015fcb`. `l9.projection/identity-assurance@1` fails at both `aa103864` and `95015fcb` at the same path with `$.surfaces[1].status: expected const 'current'` (`claude-code-desktop`, retired), the finding below. `l9.projection/identity-assurance@2` and `l9.compose/identity-assurance@2` pass, but on candidate inputs: the admitted closure is NOT CLOSED at `aa103864`, so that pass is an observation, not qualification. `l9.compose/identity-assurance@1` was NOT RUN.

| Consumer | Schema | Result |
|---|---|---|
| `l9.projection/identity-assurance@1` | `identity_assurance_projection.schema.yaml` | `actors`: pass (7 of `min_items` 7; ids in the enum). `surfaces`: count (12 of 12) and ids pass; fails `status: const current` (below). |
| `l9.compose/identity-assurance@1` | `identity_assurance_composition.schema.yaml` | Same as the projection, at `actor_registry.actors` and `surface_registry.surfaces`. |
| `l9.projection/identity-assurance@2`, `l9.compose/identity-assurance@2` | `identity_assurance_projection_v2.schema.yaml`, `identity_assurance_composition_v2.schema.yaml` | Pass. #303 did not change them; their `actors`/`surfaces` descriptors set no cardinality or enum. |
| Quantum-L9/Cursor-Governance `l9.projection/cursor-governance-identity@1` | none of these | Not a consumer of these schemas; it selects the registries directly and already carries `chatgpt` at source revision `7ed3ac5`. |

No other profile, consumer binding or domain binding names these schemas.

Finding (pre-existing, not introduced by #303, not corrected here): both v1 schemas require every surface's `status` to be the const `current` (`semantics/identity_assurance_projection.schema.yaml:695` under `surfaces` at :668, and `semantics/identity_assurance_composition.schema.yaml:867` under `surfaces` at :840, at `62055483`), but `semantics/surface_registry.yaml` records `claude-code-desktop` as retired (:51-52), `claude-code-ide` as retired (:60-61) and `claude-code-mobile` as superseded (:68-69). The failure is identical at the v3.47.0 admission commit `95015fc`, so it predates #303. Compiler bisect (CAND-C): it passes at `b28d272d` and fails at `08b2d072`, Quantum-L9/.github#275 (v3.44.0). Removing only that const makes both lists pass at both revisions. It is a stale observation-derived constraint. The subject is fixed, so the correction is a declared revision in a later candidate with a positive and a negative witness; the catalog writer owns it. It is a known pre-existing defect, not a v3.48.0 blocker.

## Evidence relied on

- `docs/semantic-foundation/v3.48.0/RELEASE_VALIDATION.md`: validator, SC-008 and `make check`/`make test` at the candidate.
- The subject recomputation above (discovery and registration at `bb5bce5` and `6205548`).
- CAND-C (above): a candidate-only compiler observation, verification PENDING; it qualifies nothing.
- **NOT RUN:** a qualified rehearsal producer run over admitted inputs. Downstream usability stays Unknown; this record claims none.

## What admission does not establish

- No credential, Memory access, namespace, domain binding, execution or deployment authority (the owner's words above). Registering the `chatgpt` actor and the `chatgpt-web` surface is identity registration only; it grants no credential, Memory access, namespace or execution authority. No `chatgpt` domain consumer binding exists.
- Qualified compiler realization. Admitted semantics and qualified compiler realization stay distinct; downstream usability is not claimed.

## Consequences

- v3.48.0 becomes `ADMITTED ADDITIVE SUCCESSOR`. Its README, MANIFEST and RELEASE_VALIDATION status lines change, and its ADR count and HASHES include this record; nothing else in the v3.48.0 record and no `semantics/` file changes.
- The v3.49.0 candidate record (the highest release since Quantum-L9/.github#315 merged, which SC-008 judges) counts and hashes this record and names v3.48.0 as the last admission on record. That is its single re-cut; v3.49.0 stays a candidate.
