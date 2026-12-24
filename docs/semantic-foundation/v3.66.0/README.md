# Semantic Foundation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

The change is additive: optional fields in `semantics/product_topology.schema.yaml` (`l9.schema/product-topology@1`, revised in place). Decision record: ADR-056.

- Ports: `required_capabilities`, `optional_capabilities`, `pattern_role_refs`. Adapters: `pattern_role_refs`.
- An item shape for `bindings.provider_bindings`: `adapter_ref`, `provider_binding_ref`, `deployment_profile`, `server_version`, `technology_ref`.
- `provider_input_resolution` and `pattern_role_resolution`: how each field resolves, with typed codes.
- `semantics/semantic_dependency_model.yaml`: a topology now depends on the three ledgers that can refuse it.

These are the product-side inputs of the admitted provider evaluation (`technology_capabilities.yaml#binding_rules.provider_compatibility_tiers`), which no product could supply before. The evaluation, the token definitions and the provider bindings are unchanged.

A topology that declares none of the fields keeps its digest, its validity and its outcomes.

## Order

**HELD behind v3.65.0 (Quantum-L9/.github#450). This release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445), v3.63.0 (#437), v3.64.0 (#444) and v3.65.0 (#450) are admitted.** The subject commit, tree and digest in `RELEASE_VALIDATION.md` are measured on #450 at `18627006`, which contains every release below. They are measured again if one of them changes `semantics/` before it is admitted.

## Outstanding unknowns

- D2-EVAL-10 names the deployed server version. This release reads the declared one in its place until a runtime receipt records it (ADR-056, "Put to the owner"). Owner: the repository owner.
- No product declares these fields yet. Each product owns its values.
- No compiler run has consumed them. Owner: `Quantum-L9/l9-semantic-compiler-engine`.
- Runtime qualification of any provider is **NOT RUN**.

## Authority

`Quantum-L9/.github` owns both ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority. It admits no provider and declares no product's requirements.
