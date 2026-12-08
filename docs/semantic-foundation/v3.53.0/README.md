# Semantic Foundation v3.53.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
VALIDATION-ONLY release: admission subject is explicitly empty (discover_admission_subject base 53b6288 → 3fc77f7: status pass, gaps [], unclassified []); no admission ceremony; no semantics/ identity changes.
## What this release corrects
A pre-existing defect recorded in ADR-045 (the v3.48.0 admission record), campaign scu-2026-12.
- Both identity-assurance @1 payload schemas required every surface's `status` to be the const `current`: `semantics/identity_assurance_projection.schema.yaml:695` (under `surfaces` at :668) and `semantics/identity_assurance_composition.schema.yaml:867` (under `surfaces` at :840), at `aa10386`.
- `semantics/surface_registry.yaml` declares `surface_statuses` `current`, `superseded`, `retired` (:43-46) and records `claude-code-desktop` as retired (:51-52), `claude-code-ide` as retired (:60-61) and `claude-code-mobile` as superseded (:68-69). So `l9.projection/identity-assurance@1` over the admitted registry failed its own schema.
- Failing witness: the candidate-only compiler run CAND-C (receipt sha256 `b07e0c05b192cdcec33331e42b3971b04cf83a98bf5c3bf58a313faeab21c5f3`, compiler `09d1c372`; its independent verification is PENDING) reports `$.surfaces[1].status: expected const 'current'` at `aa103864` and `95015fcb`. Compiler bisect: it passes at `b28d272d` and fails at `08b2d072` (Quantum-L9/.github#275, v3.44.0).
- The two @1 schemas are subject items of the admitted v3.48.0 release (ADR-045, semantic tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`). An approved predecessor is immutable: an in-place revision (this record's first cut, `fa77b5d`/`c1e0c1a`) made the v3.48.0 admission verifier fail `subject_untouched` on the integrated stack (rehearsal Quantum-L9/.github#331, 4 gaps). Foundation audit F-AUD-02 withdrew it; both schemas carry their approved bytes again.
- Correction: the lifecycle is expressed by the existing admitted successor pair (ADR-032). `l9.projection/identity-assurance@2` is `successor_of` @1, and `l9.compose/identity-assurance@2` composes it. Their registered v2 schemas type `surfaces[].status` as a string and admit every declared status. The `l9-identity-assurance` consumer is bound to the successor: it resolves to exactly one unsuperseded profile, @2. No new successor version is needed. Presence and the value set of a surface status are enforced at the canonical source by RC-014.
- RC-045 enforces it at phase 1 (document-decidable).
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
