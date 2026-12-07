# Semantic Foundation v3.55.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
SPV2-DISPATCH-1 option (a), campaign scu-2026-12.
- `l9.projection/strategic-planner-value@2` and `l9.compose/strategic-planner-value@2` (v3.49.0, RC-038) declare outputs `l9.projection.strategic-planner-value/v2` and `l9.composed-projection.strategic-planner-value/v2` with source-class dispatch, and no registered document declared either. Two `l9.source-class-payload-schema/v1` documents now do: one shape per profile source class (strategic_value_model, vocabulary, invariants, contracts, authority_model), in order, each bound to its registered source.
- Each descriptor is translated exactly from its @1 schema (`strategic_planner_value_projection.schema.yaml`, `strategic_planner_value_composition.schema.yaml`, both byte-identical and pinned at their admitted digests): @1 `properties` become `fields`; const, enum, min_items and required are copied; every object is explicitly open; no field, bound or required key is added.
- Foundation CTO rulings applied:
  - the one invariant id enum gains exactly RC-038's declared delta `L9-DERIVED-001` (projection and composition); `min_items` stays 12;
  - a const or enum @1 leaves untyped takes the one type its declared values entail, derived mechanically by RC-044 (the compiler requires a type on every descriptor, `schema_candidate_v2.py:251-253` @ `40a60d0`): all strings → `string`, all booleans → `boolean`, the single value null → `null`; integer-valued numbers (integer or number) and mixed sets are UNKNOWN and stay untyped. Per document: 61 nodes, `string` 52, `boolean` 9, `null` 0; UNKNOWN 0. Among them `invariants[].id` (`string`).
- Operator decision D22W (2026-12-07): `authority_model.admission_rules` carries the D22W field grammar shared with auditor-execution@2 (v3.54.0): @1's own three nodes are kept as they are (`global_requirements` an array of strings with `min_items: 1`, the two flags `boolean` with `const: true`), and the fourth flag `changed_material_subject_requires_new_decision_unless_compatibility_preserves_it` is added as `boolean`, not required and without a const, because @1 pins none for it. The other D22W sections are not selected by these profiles. RC-044 proves the type grammar of every D22W section a consumer carries equals D22W, reading an array of strings as `string_list` and ignoring requiredness, cardinality and consts, so both consumers' repetitions are identical.
- RC-044 recomputes both documents from @1 and the rulings, and proves dispatch resolution (32 negative cases).
## Findings
- F-SPV-1: @1 declares `terms` with the keyword `fields`, not `properties` (projection `$.terms`, composition `$.vocabulary.terms`); it is translated to candidate-v2 `fields`. Whether the schema-definition/v1 engine enforced it is UNKNOWN (compiler lane).
- F-SPV-2: @1 declares `contracts[].outcomes` as an open object with no properties. D22W rules it a contract-local mapping from string keys to string values, never a global enum or shared key set.
  - candidate-v2 could not express that: `additional_properties` was an explicit boolean only, and `schema_candidate_v2.py:266-272` @ `40a60d0` refuses an open object without a typed field.
  - The compiler lane (D22W-MAP) adds typed `additional_properties`: a type descriptor, validated recursively, that every key outside `fields` must satisfy. The boolean meaning is unchanged, and `true` with no fields stays refused.
  - `semantics/vocabulary.yaml` `strict_descriptor_dialect` mirrors it (a declared revision of that term).
  - Both documents type `outcomes` as `{type: object, additional_properties: {type: string}}`, with contract-local keys.
  - It is not resolvable by the compiler until the D22W-MAP compiler change lands.
- F-SPV-4 (reuse gap): candidate-v2 has no keyword that references a shared declaration, so the D22W grammar cannot be declared once under the authority_model owner and referenced. It is held once in the validator (`D22W_FIELD_TYPES`) and repeated identically by each consumer, which RC-044 proves.
- F-SPV-3: an enum- or const-only @1 node has no `type`; resolved by the entailed-type ruling above.
- The composition descriptors keep @1's per-namespace `required` section lists; the projection descriptors have none, because @1's projection schema declares none. Both follow their own @1.
- The compiler's rendered pair (projection `sha256:b09b6368…66cc` and the D7 composition render, in the CAND-A3 tarball) was not available in this lane, so the cross-check diff is **NOT RUN**.
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
