# Semantic Foundation v3.58.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
RG-09, bound where the consumer witness actually is (Foundation CTO ruling A). No semantic file changes.
- `implementation_ir.schema.yaml:243-253` (@1) and `implementation_ir_v2.schema.yaml:276-281` (@2) carry `unresolved[].result` as an enum copied from `resolution_model.yaml:23-30` `result_domain` minus `resolved` (semantic rule `each_unresolved_entry_result_is_the_resolution_model_result_for_that_obligation_and_never_resolved…`). No validator pinned that equality.
- RC-047 makes each enum equal `result_domain` keys minus `resolved`, in order. The expected set is read from `resolution_model.yaml`, never restated.
- Consumer witness: the compiler keeps a private copy, `UNRESOLVED_RESULTS` at `src/l9_semantic_compiler/passes/implementation.py:47` (engine `081c9739`, file sha256 `f978e565…`, 59128 bytes, identical at `289ef236`). It is read by `implementation.py:1175` (the implementation-IR `unresolved[].result` rule) and by `provider_compatibility.py:31/:482`. Lines 42-50 are vendored byte-identical under `ops/fixtures/result-domain/witnesses/` (sha256 `d3209e5b…`). RC-047 requires that copy to equal the admitted set. It does today: no drift, no finding.
- Option B (a new `l9.requirement-ir/v1` payload schema) is rejected: with no producer or consumer witness it would be a declaration presented as proof.
## Typed unknowns
- `requirement_model.yaml` requirement classes and `hardness_domain`: no consumer yet. The compiler holds no copy (relayed census, engine `289ef236`). Not bound.
- The `l9.product-topology-ir/v1` → `l9.requirement-ir/v1` transition is admitted (since v3.5.0, `ir_catalog.yaml:184-188`). No witness shows the compiler performing it: UNKNOWN, owner `Quantum-L9/l9-semantic-compiler-engine`.
## Lifecycle phases
- Phases 1 and 2: RC-047 is a document-decidable input-contract check. It demands no realization evidence.
- Phases 3 and 4: not claimed. RC-047 claims no realization.
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
