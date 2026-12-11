# Semantic Foundation v3.57.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. The proposed decision record is ADR-048.
## What this release adds
This release applies the fixture-ir@2 candidate (Foundation lane FND-L5; issue Quantum-L9/.github#304; candidate Quantum-L9/.github#346, completed by Quantum-L9/.github#356) under operator decision CNV-18, option A.
- `l9.schema/fixture-ir@2` (payload `l9.fixture-ir/v2`), the successor of `l9.schema/fixture-ir@1`: `@1` plus one optional invocation-context term, `idempotency_key: {type: string}`, the Gate transport idempotency key of a Gate action step or interface-action observation. No rule, requirement, enforcement or default changes. `@1` is byte-identical.
- The `l9.fixture-ir/v2` record in `semantics/ir_catalog.yaml`, with transitions that mirror v1's.
- Validator registration (RC-035) and RC-048, which proves `@2` is `@1` plus exactly this delta, plus the reference-suite witnesses for v2.
- No invariant, vocabulary term, contract, source class, projection or composition profile, or compiler artifact is added or changed.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler producer run (downstream confirmation) at this head: **NOT RUN**. That is stage 8 (CONFIRM), after admission.
- The compiler binding, `l9-conformance` and `l9-state` adoption of v2 are downstream work (candidate section 5). This release does not claim runtime realization.
- Q6 of the candidate (whether the reference suite also checks the undeclared-field part of `fixture_ir_adds_no_law_and_is_never_semantic_authority`) stays with the owner, outside this subject.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
