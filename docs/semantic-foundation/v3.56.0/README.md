# Semantic Foundation v3.56.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. The proposed decision record is ADR-047.
## What this release adds
This release activates admitted autonomy semantics through two existing projection families (Foundation lane FND-L1d; candidate Quantum-L9/.github#353; scope Quantum-L9/Cursor-Governance `docs/campaigns/12-10-26/autonomy/04-…` at `2b7e557b`). It is activation, not development.
- `l9.projection/technical-coordination@2` (successor of @1) adds `$.terms.bounded_replanning` and `$.invariants[?(@.id=="L9-AUTONOMY-003")]`. Together with @1's existing selections, the technical-coordination role now receives all of ADR-035's autonomy semantics.
- `l9.compose/technical-coordination@2` composes TC@2 with @1's composition behavior, source coverage and conflict handling.
- `l9.projection/cursor-governance-operating-plane@3` (successor of @2) adds `$.terms.decision_resolution_class`, `$.terms.material_decision_escalation` and `$.terms.bounded_replanning`. @2 already selects every global invariant, so no invariant selector is needed.
- Three payload schemas. The two TC@2 schemas are rendered by the compiler's `registered_schema_documents()` at this base (compiler `c45df60d`). Their descriptors equal those of the #353 candidate, and only `derivation.candidate_digest` rebinds to the authority revision. The operating-plane@3 schema is the @2 schema in its legacy `properties.schema.const` form.
- Five selectors in all. No invariant, vocabulary term, contract, source class, canonical source, compiler artifact, selector grammar or validator rule is added or changed. L9-AUTONOMY-001/002/003, `decision_resolution_class`, `material_decision_escalation`, `bounded_replanning` and `bounded_autonomy` are byte-unchanged.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler producer run (downstream confirmation) at this head: **NOT RUN**. That is stage 8 (CONFIRM), after admission.
- Consumer rebinding to TC@2 and operating-plane@3 is the Cursor-Governance downstream campaign's work. This release does not claim runtime activation.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
