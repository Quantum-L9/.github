# Semantic Foundation v3.49.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
- **F1, bounded reference closure.** `l9.selector-model/global@2` (`semantics/selector_model_v2.yaml`) adds one operation, `reference_closure`, whose only admitted form is `$.invariants[?(@.id in $sources.contracts[*].source_invariants)]`: one hop, from contracts the same profile selects, failing closed on an unresolved root, an undeclared, non-global or non-`Quantum-L9/.github` cited invariant. Successor profiles `l9.projection/auditor-execution@2` (selection identical to @1), `l9.projection/strategic-planner-value@2` (@1 plus the explicit delta `L9-DERIVED-001`) and `l9.compose/strategic-planner-value@2`. Every @1 profile and `selector_model.yaml` are byte-identical. RC-038 enforces it.
- **F5, `port_obligation_ir`.** `l9.port-obligation-ir/v1` in `ir_catalog.yaml`, its schema `port_obligation_ir.schema.yaml`, and the transitions architecture-ir → port-obligation-ir (derivation) and port-obligation-ir → port-ir (projection, synthesis). It stays distinct from `l9.port-ir/v1`. No stage, solver or profile consumes it: the RC-035 successor clause keeps its solver an explicit UNKNOWN and fails if any ledger claims consumption.
- **RC-039, pattern identity and lineage (lifecycle phase 2).** Enforces the already-declared ARCH-PATTERN-001 full-id uniqueness and `successor_of` lineage (exactly one existing `<name>@N-1` of the same class). It decides no current-revision rule and admits no pattern successor.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- The three `/v2` payload schemas of the F1 successor profiles are compiler-rendered and not in this tree; they come from a candidate-only compiler run at this branch's published head. Until then the profiles do not resolve their output schemas.
- `port_obligation_ir` has no qualified stage solver or wiring; downstream consumption is UNKNOWN and not claimed.
- Phase 2/4 finding carried for #307: admitted `implementation-ir@1` binds digests of schemas that are not admitted here (declaration accepted as authority).
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
