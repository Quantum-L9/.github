# Semantic Foundation v3.53.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release corrects
A pre-existing defect recorded in ADR-045 (the v3.48.0 admission record), campaign scu-2026-12.
- Both identity-assurance @1 payload schemas required every surface's `status` to be the const `current`: `semantics/identity_assurance_projection.schema.yaml:695` (under `surfaces` at :668) and `semantics/identity_assurance_composition.schema.yaml:867` (under `surfaces` at :840), at `aa10386`.
- `semantics/surface_registry.yaml` declares `surface_statuses` `current`, `superseded`, `retired` (:43-46) and records `claude-code-desktop` as retired (:51-52), `claude-code-ide` as retired (:60-61) and `claude-code-mobile` as superseded (:68-69). So `l9.projection/identity-assurance@1` over the admitted registry failed its own schema.
- Failing witness: the candidate-only compiler run CAND-C (receipt sha256 `b07e0c05b192cdcec33331e42b3971b04cf83a98bf5c3bf58a313faeab21c5f3`, compiler `09d1c372`; its independent verification is PENDING) reports `$.surfaces[1].status: expected const 'current'` at `aa103864` and `95015fcb`. Compiler bisect: it passes at `b28d272d` and fails at `08b2d072` (Quantum-L9/.github#275, v3.44.0).
- Correction: the const becomes the enum `[current, superseded, retired]`, exactly the `surface_statuses` keys the same schemas already require and the registry declares. `status` stays in `surfaces.items.required`. The actor status const, every profile and every other schema are untouched. It is a declared revision of both payload schemas.
- Requalification (ADR-025): both schemas' `derivation` records still named only `selected_payload_observation_at_authority_revision` at `2349a90` (11 surfaces, all current), although the id enums and `min_items` had already been extended from the registries' declared entries (`4c8a446`, `bb5bce5`: the chatgpt actor and the chatgpt-web surface). Each derivation record now carries `requalifications` naming those constraints and their current basis (`registry_declared_ids`), and the status enum this release introduces (`registry_declared_surface_statuses`, `fa77b5d`).
- RC-045 enforces it at phase 1 (document-decidable).
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
