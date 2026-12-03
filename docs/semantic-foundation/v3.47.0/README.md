# Semantic Foundation v3.47.0
Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-044, 2026-12-03). Admission takes effect at the `main` commit that merges this record.
## What this release adds
The profile successor ADR-038 names as a required follow-up: `l9.projection/stage-provider-bindings@2`, with its payload schema `l9.schema/stage-provider-bindings-v2-projection@1` (`l9.projection.stage.provider-bindings/v2`). @2 carries what @1 carries, plus the admitted capability token definitions and aliases, the global technology-capability rules and the provider compatibility rules and tiers (D2-EVAL-01..10). A compiler can then evaluate RequiredCapabilities against vendor-cited provider facts from this projection alone. It adds no new semantics: every selected record was admitted by ADR-041 (v3.44.0).
## Bounded delta
Two new identities: one projection profile and one payload schema. No derived-coordinate rebind. One validator allow-list entry (`DOMAIN_010_LATER_PROFILES`). No identity is removed or redefined, and no admitted profile changes.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- Quantum-L9/.github#288 (spec only) plans a gate-sdk semantic identity rename. If that lands as a semantics change, it alters `technology_capabilities.yaml#technologies` and therefore the @1 and @2 `technology-capabilities` projection digests. It would also need its own release slot after v3.47.0, or a fold-in the owner chooses. It does not touch any file in this subject today.
- Stage profiles admitted before this release (including @1) declare an output schema that no registered payload schema declares, so the admission gate reports them as INCOMPLETE. @2 does not inherit that gap, because its `/v2` schema is registered.
## Authority
`Quantum-L9/.github` owns these ledgers. ADR-044 records the admission. This release grants no mutation, publication, merge, deployment or execution authority.
