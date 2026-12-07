# Semantic Foundation v3.55.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
SPV2-DISPATCH-1 option (a), campaign scu-2026-12.
- `l9.projection/strategic-planner-value@2` and `l9.compose/strategic-planner-value@2` (v3.49.0, RC-038) declare outputs `l9.projection.strategic-planner-value/v2` and `l9.composed-projection.strategic-planner-value/v2` with source-class dispatch, and no registered document declared either. Two `l9.source-class-payload-schema/v1` documents now do: one shape per profile source class (strategic_value_model, vocabulary, invariants, contracts, authority_model), in order, each bound to its registered source.
- Each descriptor is translated exactly from its @1 schema (`strategic_planner_value_projection.schema.yaml`, `strategic_planner_value_composition.schema.yaml`, both byte-identical and pinned at their admitted digests): @1 `properties` become `fields`; const, enum, min_items and required are copied; every object is explicitly open; no field, bound or required key is added.
- Foundation CTO rulings applied:
  - the one invariant id enum gains exactly RC-038's declared delta `L9-DERIVED-001` (projection and composition); `min_items` stays 12;
  - a const or enum @1 leaves untyped takes the one type its declared values entail, derived mechanically by RC-044 (the compiler requires a type on every descriptor, `schema_candidate_v2.py:251-253` @ `40a60d0`): all strings → `string`, all booleans → `boolean`, the single value null → `null`; integer-valued numbers (integer or number) and mixed sets are UNKNOWN and stay untyped. Per document: 61 nodes, `string` 52, `boolean` 9, `null` 0; UNKNOWN 0. Among them `invariants[].id` (`string`).
- RC-044 recomputes both documents from @1 and the rulings, and proves dispatch resolution (25 negative cases).
## Findings
- F-SPV-1: @1 declares `terms` with the keyword `fields`, not `properties` (projection `$.terms`, composition `$.vocabulary.terms`); it is translated to candidate-v2 `fields`. Whether the schema-definition/v1 engine enforced it is UNKNOWN (compiler lane).
- F-SPV-2: @1 declares `contracts[].outcomes` as an open object with no properties. Candidate-v2 refuses an open object without a typed field. **UNKNOWN**, operator question open; it is not typed here, so the compiler will refuse this candidate until it is resolved.
- F-SPV-3: an enum- or const-only @1 node has no `type`; resolved by the entailed-type ruling above.
- The composition descriptors keep @1's per-namespace `required` section lists; the projection descriptors have none, because @1's projection schema declares none. Both follow their own @1.
- The compiler's rendered pair (projection `sha256:b09b6368…66cc` and the D7 composition render, in the CAND-A3 tarball) was not available in this lane, so the cross-check diff is **NOT RUN**.
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
