# Semantic Foundation v3.59.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. Its decision record is ADR-051, Proposed and not accepted; the executable decision is the AdmissionDecisionPacket `docs/candidates/founder-decisions/v3.59.0-admission-decision.json`, which the owner completes.
## What this release adds
One subject, prepared under CTO assignment M-ASN-FND-170 from the operator ruling: "Autonomy doesn't belong in [coordination] it belongs as a separate profile/projection that should be included in LCTO mode like architect and coordinate separately."
### `l9.projection/autonomy@1` + `l9.projection/technical-coordination@3`
- `l9.projection/autonomy@1` (new, with `l9.compose/autonomy@1`) selects `$.terms.bounded_autonomy` and invariants `L9-AUTONOMY-001`, `L9-AUTONOMY-002` and `L9-AUTONOMY-003`. Their reference closure is empty: no contract's `source_invariants` cites an `L9-AUTONOMY` id, and `l9.selector-model/global@2` admits closure only from contracts into invariants.
- `l9.projection/technical-coordination@3` (with `l9.compose/technical-coordination@3`) is `@2` minus exactly those four selections. It declares the removal under PROJECTION-014 (`breaking_changes`, `consumer_migration: explicit`). `@2` and its composition and schemas are unchanged and stay resolvable.
- `tc@3` together with `autonomy@1` covers exactly `tc@2`'s selected node set, and the two are disjoint. The compiler's own projection checks this; the counts are in `RELEASE_VALIDATION.md`.
- The four payload schemas were produced by the compiler pipeline that ADR-047 used: G1 grammars, then the G2 catalog, then `schema-synthesize`, then `registered_schema_documents()`. None was hand-written. The pack is under `docs/candidates/autonomy-profile-split/` and `docs/candidates/schema-grammar-{autonomy,technical-coordination-v3}/`.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- Downstream producer confirmation (stage 8) needs admission: **NOT RUN** as DOWNSTREAM_USABLE.
- Consumer rebinding (Cursor-Governance LCTO mode binding `autonomy@1` beside `tc@3`) is that repository's downstream work and is not claimed here.
- This release does not claim runtime realization.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
