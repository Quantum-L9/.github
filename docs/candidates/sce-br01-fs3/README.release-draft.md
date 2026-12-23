<!-- Source of docs/semantic-foundation/v3.67.0/README.md, which is the release record. -->
# Semantic Foundation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

A way for a product to state the behavior of an operation, and bindings that let a compiler generate it. Decision record: ADR-057.

- `semantics/behavior_contract.schema.yaml` (`l9.schema/behavior-contract@1`), the kind that `behavior_contract_ref` has named since v3.28.0.
- `semantics/implementation_ir_v3.schema.yaml` (`l9.schema/implementation-ir@3`): @2 plus `behavior_contract_ref` on a public surface.
- `semantics/binding_catalog.yaml`: `l9.binding/python-behavior@1`, `l9.binding/python-gate-node@2`, `l9.binding/python-dependency-package@2`. The two @2 bindings are selected only when named.
- `semantics/product_topology.schema.yaml`: optional `contracts.behavior` and `behavior_contract_ref`.
- `semantics/ir_catalog.yaml`: `l9.behavior-contract/v1`, `l9.implementation-ir/v3` and four transitions.

Every existing binding, schema and transition is unchanged. A topology that uses none of the new fields keeps its digest, its validity and its outcomes.

## Order

v3.62.1, v3.62.2, v3.63.0, v3.64.0, v3.65.0 and v3.66.0 are decided first. The subject commit, tree and digest recorded here are measured again after that (`RELEASE_VALIDATION.md`).

## Outstanding unknowns

- Whether a durable refusal may commit a receipt under `l9.pattern/atomic-state-receipt-journal-outbox@1`. Owner: the repository owner.
- Whether a packet identity becomes a context field, and where an `authorization_ref` comes from. Owner: `Quantum-L9/.github`.
- Whether the Gate SDK states which tenant values a caller supplied. Owner: `Quantum-L9/Gate_SDK`.
- No product has a behavior contract yet. Each product owns its own.
- No compiler run has consumed this release. Owner: `Quantum-L9/l9-semantic-compiler-engine`.
- Conformance of generated behavior is **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority. It admits no product behavior.
