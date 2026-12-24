# ADR-056 — Provider inputs and pattern role refs in the ProductTopology (v3.66.0)

**Status:** Proposed for semantic-foundation v3.66.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`), read from `docs/semantic-foundation/v3.66.0/admission-decision.json`. That file is committed only after the owner's ADMIT-SUBJECT record.

## Context

The admitted provider evaluation (`technology_capabilities.yaml#binding_rules.provider_compatibility_tiers`, ADR-038) decides `RequiredCapabilities ⊆ ProviderCapabilities` from four product-side facts: the required tokens of a port, the provider binding it uses, the deployment profile and the server version. No admitted field of a product carries any of them, so the compiler's evaluator is complete and never called with inputs (BLK-1, `Quantum-L9/l9-semantic-compiler-engine` `docs/evidence/realization-gap-2026-12/B02-provider-compatibility.md:87-106`, `F04-campaign-close.md:140-141`).

`l9.port-obligation-ir/v1` (admitted in v3.55.0) derives the obligations of each selected pattern. No field says which port or adapter carries which one. The compiler can only compare strings, and nearly every obligation stays UNRESOLVED.

Two carriers already exist. `ProductTopology.bindings.provider_bindings` is typed `binding_requirement_list`, which has no item shape. One product topology already uses it, with one entry per adapter and two providers on one port. `port_catalog.yaml#port_entry_contract` requires `required_capabilities` of a cataloged port, but the catalog admits none and domain ports stay with their owners.

## Decision (proposed)

Revise `semantics/product_topology.schema.yaml` in place, additively. Every new field is optional.

| Where | Field | Meaning |
|---|---|---|
| port | `required_capabilities`, `optional_capabilities` | tokens or aliases of `capability_definitions` |
| port, adapter | `pattern_role_refs` | `{pattern_ref, source_field, item}`: the obligation of a selected pattern this port or adapter carries |
| `provider_bindings` entry | `adapter_ref` | the one adapter the entry is about |
| | `provider_binding_ref` | a `class: provider` binding of `binding_catalog.yaml` |
| | `deployment_profile`, `server_version` | the deployment and the server line the product declares it targets |
| | `technology_ref` | already in use; now it may not contradict the binding |

`provider_input_resolution` and `pattern_role_resolution` state how each field resolves, with a closed set of typed codes.

1. **The evaluation does not move.** Compatibility is the admitted D2-EVAL evaluation. The new block only says where its inputs come from and what a missing one means: unknown, never inferred.
2. **Composed providers are several entries.** Each entry is judged on its own, once per port its adapter realizes. Nothing selects, orders or fails over between them. Substitution stays with `providers.substitution_contract_refs`.
3. **An optional capability never disappears silently.** A missing one is reported by port, adapter and token, and is accepted only under a named `runtime.degradation_contract_refs` contract. An unknown one is unresolved, neither provided nor degraded.
4. **A placement is not a proof.** `pattern_role_refs` says where an obligation lives. It never says the obligation holds. An obligation nobody places stays unresolved. The port-obligation deriver reports it (`l9.port-obligation-ir/v1`, `unresolved`), and the compiler in its residual record. The topology checker does not, because it derives no obligation.
5. **An existing entry keeps its outcome.** The provider binding shape applies only to an entry that declares a new input, or whose adapter realizes a port that declares capabilities. Every other entry stays descriptive.
6. **A new field needs an identified holder.** A port without `port_ref`, or an adapter without `adapter_ref`, may still be described by other means, as existing topologies do. Once it declares capabilities or roles, it is refused by its place in the document, because nothing could name it.

## Obligation identity

`port_obligation_ir.schema.yaml` leaves the syntax of `obligation_id` to the deriver ("the census's form is one valid choice, not law"), so a product cannot author it as a stable coordinate. The fields `pattern_ref`, `source_field` and `item` are required by the admitted schema and identify an obligation: each source field belongs to one operator, and RC-053 checks that the three listed fields hold unique strings in every admitted pattern. `source_field` is the dotted path inside the pattern record, for example `structure.nodes`.

Three source fields can be placed: `structure.nodes`, `guarantees` and `architecture_obligations`. A `forbidden` use is a surface that must be absent, so nothing carries it. An edge follows from the roles at its two ends. No witness needs `structure.layers`.

`pattern_role_refs` is on adapters as well as ports because the admitted patterns name adapter roles (`provider_adapter`, `storage_adapter`, `capability_adapter`, `node_adapter`). Without it, an adapter role could only be declared falsely on a port.

## In place or successor (L9-REVISION-001)

L9-REVISION-001 makes the semantic content of an admitted revision immutable. This record follows the precedent of this artifact and changes it in place under a successor release.

- **Precedent for this artifact.** The release inventories record four byte states of `product_topology.schema.yaml` under one id, `l9.schema/product-topology@1`: v3.5.0 `32b820e7`, v3.21.0 `5ecf2e7a` (`kind_exception_ref`), v3.29.0 `a2510f4f` (`entry_shapes`, `implementation_ref`) and v3.40.0 `2f3d9f8b` (`fixture_case_refs`, `harness_surface_ref`, `product_file_resolution`). Each added optional fields and rules. ADR-041 admitted the last one as the canonical source `l9.source/product-topology-schema@1` and declared no revision.
- **Where the immutable revision lives.** ADR-049 states it for a ledger file: the admitted revisions are the release records and their approved trees, and a change creates a successor at release granularity. `v3.62.0` stays readable and unchanged.
- **The gate agrees.** The schema is a registered canonical source, not an `artifact_schemas` entry. `discover_admission_subject.py` reports it as a changed canonical source, with no gap and no required revision. PROJECTION-013 immutability covers profiles.
- **Why not the IR precedent.** `implementation-ir@2`, `fixture-ir@2` and `harness-surface@2` each added one optional field as a successor. They are payload schemas whose `properties.schema.const` is an `ir_catalog` id that consumers dispatch on. A topology successor would make every product move to `l9.product-topology/v2` to keep the meaning it has today.
- **Nothing prior is rewritten.** Compared leaf by leaf, one prior value changes: the `entry_shapes.purpose` sentence now also names the provider binding list. `required` and `properties` are identical. Listing a field that was descriptive can only matter to a document that already uses its name: of the 25 product topologies scanned in the workspace checkouts, one uses `adapter_ref` and `technology_ref`, none uses another, and all 25 produce no provider result and no refusal.

If the owner holds that an admitted schema never changes in place, the alternative is `l9.schema/product-topology@2` with the same content. That is a different subject.

## Change control

| Question | Answer |
|---|---|
| Obligation | `l9.contract/technology-binding@1`: required capabilities are a subset of provided capabilities, and an unknown capability is never supported. `l9.port-obligation-ir/v1`: an obligation is never dropped. |
| Mechanisms evaluated | `capabilities.requires` and `degraded_without`; `providers.allowed`; adapter `provider`; `port_catalog.yaml`; `technology_profiles.yaml`; a Port IR; string matching of obligations against bindings. |
| Insufficiency | `capabilities.*` names semantic capabilities of the product, not tokens of one port. `providers.*` and `provider` are free text with no version or deployment. The port catalog admits no port, and domain ports are not copied into it. `technology_profiles.yaml` is not product-scoped. A Port IR is derived, so it needs the same source. A string match is inference, which L9-COMPAT-001 forbids. |
| Lost without it | No provider can be judged for any product, and the obligations of selected patterns cannot be attached to the element that carries them. |
| Why reusable | It names no product and no provider. Any topology with a provider-realized port uses the same fields. The two-provider shape was already in use before this change. |
| Smallest change | Optional fields on existing entry lists, one item shape for an existing list, and three names in the dependency model. No new artifact, ledger, IR, profile, solver or evaluation rule. |
| Witnesses | `ops/fixtures/topology-provider-inputs/`: positive cases for no provider, descriptive bindings, one provider, two providers on one port, and roles; a falsifying case for every typed code. |

## Put to the owner

1. **D2-EVAL-10 says "the deployed server version".** A compiler sees only what a product declares. This record reads the declared `server_version` as that input until a runtime receipt records a deployed version. The alternative reading keeps every provider incompatible_until_resolved until it is deployed, which contradicts `runtime_qualification_is_not_an_admission_precondition`.
2. **D2-EVAL-09 compares versions exactly.** A product that declares `9.0` and a receipt that records `9.0.4` do not match, so the receipt is ignored and the token stays semantically_compatible. Changing that is a change to D2-EVAL, not to this record. Missing trailing components are a different case: `3` and `3.0` are one line. The admitted evaluator compares components one by one and would put `3` below an upper bound of `3.0`. So a version, of the entry or of a receipt, reaches it with the zeros that the provider's range writes out. The evaluator does not change.
3. **What a refused entry reports is not decided by the text.** `provider_input_resolution` says that a refusal makes the topology invalid, and which result the evaluation gives an entry. It does not say what an entry with an invalid input of its own reports. Stated reading: it has no compatibility result, and its answer names the refusals. The port's capability lists count as its input. Otherwise the same answer would refuse an entry and call it compatible. An entry whose own inputs are valid keeps its result. The reference checker and the compiler implement this reading. No schema text changes for it. If the owner wants it as law, it belongs in `provider_input_resolution.outcome`.

## Subject

| Item | Value |
|---|---|
| Release | v3.66.0 |
| Subject | canonical sources `l9.source/product-topology-schema@1` and `l9.source/semantic-dependency-model@1`; no declared revision |
| Candidate subject commit | `f407c8606632c7cd2152337bf2a5e30150f3ec71` |
| Approved `semantics/` tree | `2dc0f9ea5bdc56c532bc441bc5b7a6a509384df5` |
| Subject digest | `sha256:3334fc4a7a4c0d9b6ca0afffa5ac9a40e52afb08f2d51839c0129179395e102c` |
| Assumed predecessor | v3.65.0 (Quantum-L9/.github#450 at `186270060ac99b01654e9659caa08182dec25ed2`, open and not admitted; assumed for this measurement). The values are measured again if a release below changes `semantics/` before it is admitted, and the owner's record names the values measured then. |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Evidence

`docs/semantic-foundation/v3.66.0/RELEASE_VALIDATION.md`. RC-053 in `scripts/validate-semantics.py` checks the schema and runs `scripts/topology_provider_inputs.py` over the fixtures.

## Consequences

- If admitted: a product can declare the inputs of its provider compatibility, and a compiler can decide it. Products declare their own values; none is declared here.
- Not claimed: that any product declares these fields, that any provider is compatible or qualified, or that any obligation is satisfied.
- Staleness: a refusal reads `technology_capabilities.yaml`, `binding_catalog.yaml` and `architecture_patterns.yaml`, so a change to one of them can make a topology invalid. `semantic_dependency_model.yaml` now lists the three under `product_topology.depends_on`. None of them is a rule of that model, so it stays acyclic.
- Not changed: `technology_capabilities.yaml`, `binding_catalog.yaml`, `compilation_profiles.yaml`, `architecture_patterns.yaml`, `port_obligation_ir.schema.yaml`, `product_manifest.schema.yaml`.
- `providers.allowed` still has no item shape. This record reads a provider name from an entry's `provider` field or from a plain string, as the compiler does today. A topology that names its allowed providers another way gets `provider_not_permitted`, not a pass.
