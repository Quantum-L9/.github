# Implementation IR composition-root applicability (successor candidate)

**Status:** CANDIDATE, docs only. Nothing under `semantics/` changes in this PR. No release directory is cut, no v3.55.0 record is touched, and nothing here is admitted. Semantic admission is serialized behind v3.55.0; this packet prepares the successor so it can be admitted after that.

**Base:** `origin/main` `55eb7aadb9b0e1ea39e67e8ad6a7cfc04fce20ed`, `semantics/` tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2` (the same tree as `d5e38fd`). Compiler evidence: `Quantum-L9/l9-semantic-compiler-engine` `2a8fc06` (`implementation.py` is unchanged at that repository's current `main`, `c45df60`).

## Defect

No Dependency ImplementationIR can resolve. Four admitted facts combine to cause this:

| # | Fact | Evidence |
|---|---|---|
| 1 | Kind `dependency` requires `consumer_owned_process_lifecycle`. The consumer owns the process. | `semantics/product_kinds.yaml:85-106` (`requires`, line 96) |
| 2 | The only Dependency target binding declares no `maps.composition_root`. It also carries the rule `emits_no_composition_root_process_entrypoint_or_lifecycle_control_because_the_consumer_owns_the_process_lifecycle`. | `semantics/binding_catalog.yaml:188-202` (maps), `:262` (rule) |
| 3 | `composition.root` is required in both IR schemas, and its `disposition` must be one of `generable`, `bound` or `unresolved`. | `semantics/implementation_ir_v2.schema.yaml:217-235`; `semantics/implementation_ir.schema.yaml:189-207` |
| 4 | The compiler records a missing root map as `unresolved` (`"target binding does not map a composition root"`). | `src/l9_semantic_compiler/passes/implementation.py:762-768` at SCE `2a8fc06` |

As a result, every Dependency IR carries an unresolved obligation that its own product-kind law forbids anyone to discharge. The gap is in the representation, not in the compiler. The schema has no way to say "this product kind has no composition root".

By contrast, kind `node` (`product_kinds.yaml:35-84`) owns its process, and `l9.binding/python-gate-node@1` maps `composition_root: gate_sdk_node_app_factory` (`binding_catalog.yaml:172`). Its root obligation is real and must stay mandatory.

## Design (owner-directed)

- The successor models **applicability**, not a new realization disposition. The disposition enum stays `generable | bound | unresolved`, and the schema grammar rejects any fourth value.
- A root that the selected product kind rules out is an **inapplicable obligation**. It is absent: it is not recorded as `unresolved` and it carries no disposition.
- Applicability is read from **existing admitted product-kind law** and nothing else. A subject's root is inapplicable exactly when its *effective* `requires` include `consumer_owned_process_lifecycle`. "Effective" means `product_kinds.yaml#kinds[<kind>].requires` after the departures of an admitted product-kind exception bound to the exact subject (`product_kinds.yaml#kind_exception_model`).
- The target binding **never** decides applicability. If it did, a process-owning kind with a binding that lacks a root map would silently discharge a mandatory root. That case stays `unresolved`, exactly as in v2. The binding is used only for a consistency check: a binding that maps a composition root is incompatible with a subject whose root is inapplicable.
- The exception path comes from existing law, and the witness N5 exercises it. `l9.product-kind-exception/memory-hosted-service@1` displaces `consumer_owned_process_lifecycle` (`product_kinds.yaml:239`), so the Memory product's root is applicable even though it is a Dependency.
- **No new global vocabulary.** Every term the rule reads already exists: `consumer_owned_process_lifecycle`, `composition_root`, `kind_exception_model`, and the three dispositions. The schema-local documentation block `composition_root_applicability` is in the same position as v2's own `dispositions` and `witness` blocks. It is not a vocabulary term, and the discovery run below classifies no vocabulary change.
- The successor is a **minimal additive versioned successor**, `l9.schema/implementation-ir@3` (`successor_of: l9.schema/implementation-ir@2`). It follows the `591d9ea` (implementation-ir@2) and `be3bc27` (harness-surface@2) precedents. `implementation_ir_v2.schema.yaml` stays byte-identical: its sha256 is `e3013a6df0d06eb9b8762294e9d94fc088a15e26adb74283060c67fc974009f9` both before and after.

### Structural delta versus @2

The only changes are these:

1. Identity: `artifact_id`, `successor_of`, `canonical_source.artifact`, and `properties.schema.const` move to `l9.implementation-ir/v3`.
2. `governed_by.contracts` adds the admitted `l9.contract/product-kind@1` (`contracts.yaml:576`), because applicability now reads product-kind law.
3. `purpose` and `witness` are rewritten, and the schema-local block `composition_root_applicability` is added.
4. `properties.composition.required` no longer lists `root`. The `root` item shape and its enum are unchanged.
5. Six semantic rules are appended after `no_disposition_named_or_implied_other_than_generable_bound_or_unresolved`. All 21 rules of @2 are kept verbatim and in order.

### Semantic rule (ties applicability to product kind)

```text
composition_root_applicability_is_determined_only_by_the_subjects_effective_product_kind_requires_which_are_product_kinds_yaml_kinds_requires_after_the_departures_of_an_admitted_product_kind_exception_bound_to_the_exact_subject
composition_root_is_inapplicable_exactly_when_the_effective_product_kind_requires_include_consumer_owned_process_lifecycle_and_applicable_otherwise
an_applicable_composition_root_is_present_with_exactly_one_disposition_and_an_inapplicable_composition_root_is_absent
an_inapplicable_composition_root_is_no_obligation_so_it_carries_no_disposition_is_never_listed_in_unresolved_and_is_never_realized
the_target_binding_never_decides_composition_root_applicability_and_an_applicable_root_whose_binding_declares_no_composition_root_map_stays_unresolved
a_target_binding_declaring_a_composition_root_map_is_incompatible_with_a_subject_whose_composition_root_is_inapplicable
```

The `l9.schema-definition/v1` grammar has `const`, `enum`, `type`, `required`, `properties`, `items` and `min_items`, but no conditionals. Conditional presence therefore cannot be structural. It is a cross-field rule enforced by `implementation-contract-validator/v1` against the consumed manifest and admitted catalogs, which is how @2 already enforces every other cross-field rule.

## Proposed successor schema: `semantics/implementation_ir_v3.schema.yaml`

sha256 `fbcd46e09cb360bf2556982f22a430e453e3eabc5b7d719e3aac3005ffd34909`. The file ends with a trailing newline. To reproduce it, take the fenced block below verbatim plus a final `\n`.

```yaml
schema: l9.schema-definition/v1
canonical: true
authority:
  owner: Quantum-L9/.github
  authority_class: canonical
  scope: l9_global_implementation_ir_schema
artifact_id: l9.schema/implementation-ir@3
successor_of: l9.schema/implementation-ir@2
canonical_source:
  format: yaml
  artifact: implementation_ir_v3.schema.yaml
governed_by:
  contracts:
  - l9.contract/product-manifest@1
  - l9.contract/product-kind@1
  - l9.contract/technology-binding@1
  - l9.contract/derived-artifact@1
  - l9.contract/provenance-and-coordinate@1
  - l9.contract/unknown-and-degradation@1
  - l9.contract/validation-and-correctness@1
purpose: Structural contract of l9.implementation-ir/v3, the output of compilation Stage 14 (implementation) and the
  only input of Stage 15 (target_artifacts). It fixes the shape a compiler must produce and a validator must check.
  It adds no product meaning. Every value is lowered from one resolved ProductManifest and one admitted target
  binding, and every realizable obligation carries exactly one disposition. v3 is v2 plus composition-root
  applicability, read from admitted product-kind law and never from the target binding, so a product whose
  effective product-kind obligations include consumer_owned_process_lifecycle has no composition-root obligation
  and its ImplementationIR can resolve. composition.root is present exactly when applicable. Every v2 field and
  every v2 semantic rule is unchanged; the only structural delta is that composition.required no longer lists root.
witness:
  representation_loss: l9.implementation-ir/v2 requires composition.root with a disposition in generable, bound or
    unresolved. A Dependency requires consumer_owned_process_lifecycle and its only target binding emits no
    composition root, so its root can never be generable or bound and every Dependency ImplementationIR carries an
    unresolved root and never resolves.
  source: product_kinds.yaml#kinds.dependency.requires (consumer_owned_process_lifecycle);
    binding_catalog.yaml#bindings[l9.binding/python-dependency-package@1] (no maps.composition_root, rule
    emits_no_composition_root_process_entrypoint_or_lifecycle_control_because_the_consumer_owns_the_process_lifecycle);
    implementation_ir_v2.schema.yaml#properties.composition (root required); Quantum-L9/l9-semantic-compiler-engine
    2a8fc06 src/l9_semantic_compiler/passes/implementation.py:762-768 (missing root map lowers to unresolved).
  shape_delta: composition.root moves from required to optional. Its item shape and its disposition enum are
    unchanged; no disposition and no field is added. The v2 witness (public programmatic surfaces) is inherited
    unchanged through implementation_ir_v2.schema.yaml#witness.
composition_root_applicability:
  determined_by: product_kinds.yaml#kinds[subject.product_kind].requires, after the departures of an admitted
    product-kind exception bound to the exact subject (product_kinds.yaml#kind_exception_model). Absent an exception
    claim, kind law applies unmodified.
  inapplicable: The effective requires include consumer_owned_process_lifecycle. The consumer owns the process
    lifecycle, so the product has no composition root; there is no obligation, so there is nothing to dispose.
  applicable: Every other subject. The root is an obligation with exactly one disposition in dispositions; a target
    binding that declares no composition_root map leaves it unresolved, as in v2.
  not_a_disposition: Applicability is a property of the obligation set, not a fourth disposition. An inapplicable
    root is absent; it is never recorded as generable, bound, unresolved or any other value.
dispositions:
  generable: The obligation is completely determined by the ImplementationIR and the admitted target binding, so
    the target binding may emit it.
  bound: An existing product-owned implementation, named by an admitted implementation_ref coordinate, realizes the
    obligation. It is verified and bound, never regenerated.
  unresolved: Neither complete executable semantics nor an acceptable binding exists. The obligation is recorded
    and its realization is refused.
type: object
required:
- schema
- subject
- authority
- target
- interfaces
- ports
- adapters
- composition
- conformance
- unresolved
- provenance
properties:
  schema:
    const: l9.implementation-ir/v3
  subject:
    type: object
    required:
    - product_ref
    - product_kind
    - archetype_ref
    - manifest_digest
    properties:
      product_ref:
        type: semantic_ref
      product_kind:
        type: semantic_ref
      archetype_ref:
        type: semantic_ref
      manifest_digest:
        type: semantic_digest
  authority:
    type: object
    required:
    - authority_revision
    - compilation_profile_ref
    - stage
    properties:
      authority_revision:
        type: semantic_ref
      compilation_profile_ref:
        const: l9.compilation/product-build@1
      stage:
        const: implementation
  target:
    type: object
    required:
    - binding_ref
    - technology
    properties:
      binding_ref:
        type: semantic_ref
      technology:
        type: semantic_ref
      transport_technology:
        type: semantic_ref
  interfaces:
    type: object
    required:
    - actions
    - forbidden_actions
    properties:
      actions:
        type: array
        items:
          type: object
          required:
          - action_ref
          - request_contract_ref
          - effect_class
          - consequential
          - inbound_port_ref
          - behavior
          properties:
            action_ref:
              type: semantic_ref
            request_contract_ref:
              type: semantic_ref
            result_contract_ref:
              type: semantic_ref
            effect_class:
              type: semantic_ref
            consequential:
              type: boolean
            inbound_port_ref:
              type: semantic_ref
            behavior:
              type: object
              required:
              - disposition
              properties:
                disposition:
                  enum:
                  - generable
                  - bound
                  - unresolved
                implementation_ref:
                  type: string
                behavior_contract_ref:
                  type: semantic_ref
      forbidden_actions:
        type: array
        items:
          type: semantic_ref
      public_programmatic_surfaces:
        type: array
        items:
          type: object
          required:
          - id
          - capability_ref
          - contract_ref
          properties:
            id:
              type: string
            capability_ref:
              type: semantic_ref
            contract_ref:
              type: semantic_ref
  ports:
    type: array
    items:
      type: object
      required:
      - port_ref
      - direction
      - contract_refs
      - required
      - disposition
      properties:
        port_ref:
          type: semantic_ref
        direction:
          enum:
          - inbound
          - outbound
          - extension
        contract_refs:
          type: array
          min_items: 1
          items:
            type: semantic_ref
        required:
          type: boolean
        disposition:
          enum:
          - generable
          - bound
          - unresolved
        implementation_ref:
          type: string
  adapters:
    type: array
    items:
      type: object
      required:
      - adapter_ref
      - realizes_port_ref
      - disposition
      properties:
        adapter_ref:
          type: semantic_ref
        realizes_port_ref:
          type: semantic_ref
        provider_ref:
          type: semantic_ref
        disposition:
          enum:
          - generable
          - bound
          - unresolved
        implementation_ref:
          type: string
  composition:
    type: object
    required:
    - dependencies
    properties:
      root:
        type: object
        required:
        - binding_map
        - disposition
        properties:
          binding_map:
            const: composition_root
          disposition:
            enum:
            - generable
            - bound
            - unresolved
      dependencies:
        type: array
        items:
          type: object
          required:
          - port_ref
          - satisfied_by
          properties:
            port_ref:
              type: semantic_ref
            satisfied_by:
              type: array
              items:
                type: semantic_ref
  conformance:
    type: array
    items:
      type: object
      required:
      - obligation_ref
      - applies_to
      properties:
        obligation_ref:
          type: semantic_ref
        applies_to:
          type: array
          min_items: 1
          items:
            type: semantic_ref
  unresolved:
    type: array
    items:
      type: object
      required:
      - obligation_ref
      - result
      - reason
      properties:
        obligation_ref:
          type: semantic_ref
        result:
          enum:
          - unresolved
          - incompatible
          - unsat
          - ambiguous
        reason:
          type: string
  provenance:
    type: object
    required:
    - manifest_digest
    - product_topology_digest
    - repository_spec_digest
    - workflow_spec_digest
    - behavior_contracts
    - compiler
    properties:
      manifest_digest:
        type: semantic_digest
      product_topology_digest:
        type: semantic_digest
      repository_spec_digest:
        type: semantic_digest
      workflow_spec_digest:
        type: semantic_digest
      behavior_contracts:
        type: array
        items:
          type: object
          required:
          - ref
          - digest
          properties:
            ref:
              type: semantic_ref
            digest:
              type: semantic_digest
      compiler:
        type: object
        required:
        - compiler_version
        properties:
          compiler_version:
            type: semantic_ref
semantic_rules:
- implementation_ir_is_lowered_only_from_a_manifest_satisfying_the_resolved_manifest_gate
- subject_and_provenance_manifest_digest_are_the_consumed_manifest_digest
- subject_product_kind_and_archetype_equal_the_manifest_product
- target_binding_is_admitted_and_its_applies_to_and_source_ir_admit_the_subject
- interface_actions_are_exactly_the_manifest_interfaces_actions_with_no_addition_omission_or_reordering_of_identity
- consequential_is_true_exactly_for_the_manifest_effects_consequential_operations
- forbidden_actions_are_exactly_the_manifest_interfaces_forbidden_actions_and_none_is_an_interface_action
- public_programmatic_surfaces_are_exactly_the_manifest_interfaces_public_programmatic_surfaces_preserved_entry_for_entry_in_order_and_present_exactly_when_the_manifest_declares_them
- a_manifest_public_programmatic_surface_entry_lacking_id_capability_ref_or_contract_ref_or_carrying_any_other_key_is_an_unresolved_realization_and_is_never_lowered_truncated_or_completed
- ports_and_adapters_are_exactly_the_manifest_ports_and_adapters
- a_port_is_required_unless_the_manifest_declares_no_adapter_and_no_inbound_action_for_it
- bound_requires_an_admitted_implementation_ref_preserved_exactly_from_the_manifest
- generable_requires_a_behavior_contract_ref_or_a_target_binding_map_that_determines_the_obligation
- a_behavior_contract_ref_supports_generable_only_when_it_resolves_to_an_admitted_behavior_contract_listed_exactly_once_in_provenance_behavior_contracts_and_every_listed_entry_is_so_referenced
- each_provenance_behavior_contract_digest_is_the_semantic_digest_of_that_contracts_resolved_content_and_a_mismatch_makes_the_implementation_ir_and_its_target_artifacts_stale
- unresolved_obligations_are_listed_in_unresolved_and_are_never_realized
- each_unresolved_entry_result_is_the_resolution_model_result_for_that_obligation_and_never_resolved_and_its_reason_only_explains_it
- no_optional_port_receives_an_invented_adapter_or_provider
- no_disposition_named_or_implied_other_than_generable_bound_or_unresolved
- composition_root_applicability_is_determined_only_by_the_subjects_effective_product_kind_requires_which_are_product_kinds_yaml_kinds_requires_after_the_departures_of_an_admitted_product_kind_exception_bound_to_the_exact_subject
- composition_root_is_inapplicable_exactly_when_the_effective_product_kind_requires_include_consumer_owned_process_lifecycle_and_applicable_otherwise
- an_applicable_composition_root_is_present_with_exactly_one_disposition_and_an_inapplicable_composition_root_is_absent
- an_inapplicable_composition_root_is_no_obligation_so_it_carries_no_disposition_is_never_listed_in_unresolved_and_is_never_realized
- the_target_binding_never_decides_composition_root_applicability_and_an_applicable_root_whose_binding_declares_no_composition_root_map_stays_unresolved
- a_target_binding_declaring_a_composition_root_map_is_incompatible_with_a_subject_whose_composition_root_is_inapplicable
- provenance_digests_equal_the_manifest_provenance_digests
- implementation_ir_adds_no_product_meaning_and_is_never_semantic_authority
enforcement:
  structural: This schema, through the l9.schema-definition/v1 interpreter.
  semantic_rules: implementation-contract-validator/v1 (solver_catalog.yaml, stage implementation). The v1 interpreter
    checks shape only; the rules above are cross-field obligations that solver must check against the consumed
    manifest and the selected target binding.
```

## Registration entries

These mirror `591d9ea` (implementation-ir@2: `generic_compiler_manifest.yaml` `requires`, `ir_catalog.yaml` `irs` plus three `allowed_transitions`). Below is the exact diff against `55eb7aa`, as applied in the experiment clone.

Two points need attention:

- **Transition placement.** The three v3 transitions are inserted *before* the v2 transitions, not after them. RC-040's negative case `transition dropped` (`scripts/validate-semantics.py:20710-20711`) mutates with `allowed_transitions.pop()`. That assumes the v2 `implementation-ir/v2 -> target-ir/v1` transition is the last entry in the list. When the v3 transitions were appended at the end, that negative case was accepted (`FAIL RC-040 ... negative case='transition dropped': mutation was accepted`). With the v3 transitions inserted first, RC-040 passes. This is a positional fragility in RC-040, recorded here as a finding. It is not changed by this candidate.
- **A binding successor is needed.** `l9.binding/python-dependency-package@1` carries `consumes_only_l9_implementation_ir_v2_...` (`binding_catalog.yaml:256`). Under @1, a v3 IR has no Dependency binding, so the defect would persist. `l9.binding/python-dependency-package@2` is @1 verbatim with three line deltas, following the `pytest/v2` `successor_of` precedent (`binding_catalog.yaml:75`):
  - `id`;
  - an added `successor_of`;
  - the self-reference in `selection.python_ecosystem.resolved_when_any`;
  - the `consumes_only_..._v3_...` rule.

  The block sha256 is `fe11dab048dc476bc19f239eb2fd6078bc47cd2fbb01ac22fa1b2831a8ceb484`. @1 is left byte-identical.

```diff
diff --git a/semantics/binding_catalog.yaml b/semantics/binding_catalog.yaml
index 454e318..163c0de 100644
--- a/semantics/binding_catalog.yaml
+++ b/semantics/binding_catalog.yaml
@@ -271,6 +271,93 @@ bindings:
   - final_conformance_is_required_before_generated_artifacts_count_as_realized
   - existing_target_bytes_have_no_authority_or_preservation_privilege
   - rendering_is_deterministic_and_semantically_noncreative
+- id: l9.binding/python-dependency-package@2
+  class: target
+  source_ir: implementation_ir
+  target_ir: target_ir
+  target:
+    technology: python
+    semantic_profile: dependency_package
+  successor_of: l9.binding/python-dependency-package@1
+  applies_to:
+    product_kind: dependency
+  maps:
+    public_programmatic_surface: package_public_api_surface
+    inbound_port_implementation: bound_implementation_reference
+    outbound_port: bound_port_interface_reference
+    adapter_requirement: bound_adapter_implementation_reference
+    installable_artifact: l9.binding/repository-operations-pyproject@1
+  selection:
+    phase: selection
+    rule: Selection reads only declared paths of the resolved ProductManifest and admitted catalogs. It demands nothing
+      that only realization produces. An undecidable predicate is a typed unknown with an owner, never a selection.
+    product_kind:
+      path: product.kind
+      selected_when: equals dependency
+      otherwise: refused
+    kind_exception:
+      path: product.kind_exception_ref
+      selected_when: absent
+      otherwise: not_selected
+      protected_requirements_remain: Every product_kinds.yaml#kind_exception_model.protected_requirements entry the binding
+        maps (installable_artifact, public_programmatic_contract) stays in force as an unresolved realization; not
+        selecting this binding never discharges it.
+    gate_exposure:
+      grounded_in: product_kinds.yaml#kinds.dependency.forbidden
+      forbidden: implicit_gate_registration
+      selection_path: none
+      carried_as: unresolved_realization
+      protected_requirements_remain: No admitted ProductTopology path declares Gate registration (interfaces.actions is a
+        plain interface_entry_list), so Gate exposure is not a selection predicate. The dependency kind's forbidden
+        implicit_gate_registration stays in force on every outcome that is not refused, as an unresolved realization
+        requirement that only realization conformance discharges.
+    python_ecosystem:
+      resolved_when_any:
+      - path: technology.language_constraints
+        contains: technology_capabilities.yaml#technologies[python]
+      - path: build.target_binding_refs
+        contains: l9.binding/python-dependency-package@2
+      incompatible_when_any:
+      - path: technology.language_constraints
+        contains_a_technology_ref_other_than: technology_capabilities.yaml#technologies[python]
+      - path: build.target_binding_refs
+        contains_a_binding_other_than_this_one_whose_source_ir_is: implementation_ir
+      incompatible_result: incompatible_until_resolved
+      otherwise: unknown
+      unknown_code: python_ecosystem_unresolved
+      unknown_owner: identity.semantic_owner
+      not_resolved_by:
+      - deployment.artifact_forms
+      - deployment.deployment_unit
+      - distribution.artifact_forms
+      - consumption.public_entry_modes
+      not_resolved_by_reason: Free strings with no admitted vocabulary. Reading an ecosystem from them would be inference
+        from labels; they are carried as evidence only.
+    distribution_form:
+      status: unknown
+      unknown_code: artifact_form_vocabulary_unadmitted
+      unknown_owner: Quantum-L9/.github
+      reason: No admitted artifact-form vocabulary exists, so a declared artifact form neither selects nor refuses this
+        binding.
+  rules:
+  - consumes_only_l9_implementation_ir_v3_lowered_from_a_manifest_satisfying_the_resolved_manifest_gate
+  - applies_only_to_a_resolved_manifest_of_product_kind_dependency_and_every_other_kind_is_refused
+  - the_package_public_api_surface_is_exactly_the_implementation_ir_interfaces_public_programmatic_surfaces
+  - installable_package_metadata_is_rendered_only_through_l9_binding_repository_operations_pyproject_at_1
+  - installable_artifact_is_realized_only_through_exactly_l9_binding_repository_operations_pyproject_at_1_and_only_when_this_bindings_python_ecosystem_predicate_resolves_otherwise_it_is_an_unresolved_realization
+  - selection_is_not_realization_and_no_operational_realization_is_claimed_before_independent_conformance
+  - emits_no_composition_root_process_entrypoint_or_lifecycle_control_because_the_consumer_owns_the_process_lifecycle
+  - emits_no_gate_sdk_transport_gate_registration_or_constellation_runtime_identity
+  - the_dependency_kinds_forbidden_implicit_gate_registration_stays_an_unresolved_realization_requirement_on_every_outcome_that_is_not_refused
+  - port_and_adapter_implementations_are_bound_by_manifest_implementation_ref_and_verified_not_regenerated
+  - behavior_code_is_emitted_only_where_an_admitted_behavior_contract_determines_it
+  - unresolved_contract_port_adapter_or_implementation_ref_fails_closed
+  - optional_port_without_a_declared_adapter_is_not_given_an_invented_adapter
+  - binding_emits_no_http_route_authentication_peer_url_or_routing_logic
+  - generated_artifacts_are_derived_and_never_semantic_authority
+  - final_conformance_is_required_before_generated_artifacts_count_as_realized
+  - existing_target_bytes_have_no_authority_or_preservation_privilege
+  - rendering_is_deterministic_and_semantically_noncreative
 - id: l9.binding/provider/mongodb@1
   class: provider
   provider:
diff --git a/semantics/generic_compiler_manifest.yaml b/semantics/generic_compiler_manifest.yaml
index 1e642fe..1f796d4 100644
--- a/semantics/generic_compiler_manifest.yaml
+++ b/semantics/generic_compiler_manifest.yaml
@@ -107,6 +107,7 @@ requires:
   - strategic_planning_context_projection.schema.yaml
   - implementation_ir.schema.yaml
   - implementation_ir_v2.schema.yaml
+  - implementation_ir_v3.schema.yaml
   - fixture_ir.schema.yaml
   - conformance_ir.schema.yaml
   - harness_surface.schema.yaml
diff --git a/semantics/ir_catalog.yaml b/semantics/ir_catalog.yaml
index 001361f..682c84f 100644
--- a/semantics/ir_catalog.yaml
+++ b/semantics/ir_catalog.yaml
@@ -71,6 +71,11 @@ irs:
   purpose: Implementation representation l9.implementation-ir/v1 plus the public programmatic surfaces of a dependency
     product, preserved exactly from the resolved manifest (schema l9.schema/implementation-ir@2). It adds no product
     meaning.
+- id: l9.implementation-ir/v3
+  semantic_class: implementation_ir
+  purpose: Implementation representation l9.implementation-ir/v2 plus composition-root applicability read from admitted
+    product-kind law (schema l9.schema/implementation-ir@3). composition.root is present exactly when the subject's
+    effective product-kind requires exclude consumer_owned_process_lifecycle. It adds no product meaning.
 - id: l9.target-ir/v1
   semantic_class: target_ir
   purpose: Concrete target representation immediately preceding deterministic rendering into final artifacts.
@@ -249,6 +254,25 @@ allowed_transitions:
   - synthesis
   requires_additional_inputs:
   - l9.architecture-ir/v1
+- from: l9.provider-binding-ir/v1
+  to: l9.implementation-ir/v3
+  operations:
+  - projection
+  - synthesis
+  - lowering
+  requires_additional_inputs:
+  - l9.port-ir/v1
+- from: l9.product-manifest-ir/v1
+  to: l9.implementation-ir/v3
+  operations:
+  - projection
+  - synthesis
+  - lowering
+- from: l9.implementation-ir/v3
+  to: l9.target-ir/v1
+  operations:
+  - binding_selection
+  - lowering
 - from: l9.provider-binding-ir/v1
   to: l9.implementation-ir/v2
   operations:
```

## Witnesses

**How they were run:** in a scratch clone (`cr-exp`, never pushed) with the schema and registrations above applied. The interpreter was the repository's own `python3` (3.13, PyYAML 6.0.3), as `make validate` selects it. Structural checks use the repository's own `l9.schema-definition/v1` interpreter (`scripts/fixture_conformance_ir.py` `schema_violations`). The applicability rules are checked by the script below. That script reads the admitted `product_kinds.yaml` and `binding_catalog.yaml`, and restates nothing.

**Result:** exit 0. All 11 cases match their expectation. The binding catalog is consistent: no implementation-IR binding maps a root for an inapplicable subject.

| Case | Expected | Structural (interpreter) | Applicability rules | Result |
|---|---|---|---|---|
| P1 dependency, binding `python-dependency-package@2`, **no root**, `unresolved: []` (a resolved IR) | valid | PASS | PASS | OK |
| P2 node control, `python-gate-node@1`, root `generable` | valid | PASS | PASS | OK |
| B1 baseline: P1 validated against **@2** | invalid | `$.composition.root: required field missing` | n/a | OK (this is the defect) |
| N1 node (process-owning) omits the root | invalid | PASS | `an_applicable_composition_root_is_present_...`: applicable root absent | OK |
| N2a dependency supplies a root (`unresolved`, v2-style, and listed in `unresolved`) where the binding forbids it | invalid | PASS | inapplicable root present; listed in unresolved | OK |
| N2b dependency supplies a root (`generable`) | invalid | PASS | inapplicable root present | OK |
| N3a `disposition: not_applicable` on an applicable kind (node) | invalid | `$.composition.root.disposition: value not in declared enum` | n/a | OK |
| N3b `disposition: not_applicable` on a dependency (no fourth disposition anywhere) | invalid | `... value not in declared enum` | n/a | OK |
| N4 dependency omits the root but lists `...#composition_root` in `unresolved` | invalid | PASS | `an_inapplicable_composition_root_is_no_obligation_...`: listed in unresolved | OK |
| N5 dependency bound to the `memory-hosted-service@1` exception (which displaces `consumer_owned_process_lifecycle`) omits the root | invalid | PASS | applicable root absent | OK |
| N6 node root `generable` through a binding with no `composition_root` map | invalid | PASS | `the_target_binding_never_decides_...` | OK |

N1, N2, N4, N5 and N6 pass the structural check and fail only on the cross-field rules. This is by construction, because the grammar has no conditionals. It follows that the conditional is only as strong as `implementation-contract-validator/v1`'s implementation of it; see the compiler change map below.

`scripts/validate-semantics.py` was also run with the full change applied. Every check passes except SC-008: the v3.55.0 `MANIFEST.md`/`HASHES.sha256` do not list the new file or the three changed files' bytes. That failure is expected for any semantic change made without a release record, and it is resolved only by a future release cut, which this candidate does not perform. Without the change the run is green (exit 0).

<details><summary>Witness script (sha256 <code>62f7bc98052eecce6e1f96244fe712bd6ca582add41c6946d547ee3f446ab9bc</code>; run as <code>python3 -I witness.py &lt;checkout&gt;</code>)</summary>

```python
"""Composition-root applicability witnesses for candidate l9.schema/implementation-ir@3.

Structural: the repository's own l9.schema-definition/v1 interpreter
(scripts/fixture_conformance_ir.py schema_violations). Semantic: the decidable
composition-root applicability rules of the candidate, read from admitted
product_kinds.yaml and binding_catalog.yaml (nothing restated).
Usage: python3 -I witness.py <checkout>
"""
import copy, json, sys
from pathlib import Path
import yaml

root = Path(sys.argv[1]).resolve()
sys.path.insert(0, str(root / "scripts"))
from fixture_conformance_ir import schema_violations  # noqa: E402

S = root / "semantics"
load = lambda n: yaml.safe_load((S / n).read_text())
V2, V3 = load("implementation_ir_v2.schema.yaml"), load("implementation_ir_v3.schema.yaml")
PK, BC = load("product_kinds.yaml"), load("binding_catalog.yaml")
BINDINGS = {b["id"]: b for b in BC["bindings"]}
EXC = {e["id"]: e for e in PK.get("kind_exceptions") or []}
LIFECYCLE = "consumer_owned_process_lifecycle"
D = "sha256:" + "0" * 64

def shape(doc, schema):
    return schema_violations(doc, {k: schema[k] for k in ("type", "required", "properties")})

def effective_requires(kind, exception_ref):
    req = list(PK["kinds"][kind]["requires"])
    if exception_ref is None:
        return req
    exc = EXC.get(exception_ref)
    if exc is None or exc.get("status") != "admitted" or exc.get("kind") != kind:
        raise ValueError("unadmitted or unbound kind exception claim is invalid, not ignored")
    prefix = f"product_kinds.yaml#kinds.{kind}.requires."
    displaced = {d["displaces"][len(prefix):] for d in exc["departures"] if d["displaces"].startswith(prefix)}
    return [r for r in req if r not in displaced]

def applicability(ir, manifest):
    """Violations of the candidate's composition-root applicability rules."""
    out = []
    kind = ir["subject"]["product_kind"]
    applicable = LIFECYCLE not in effective_requires(kind, manifest.get("kind_exception_ref"))
    binding = BINDINGS[ir["target"]["binding_ref"]]
    has_map = bool((binding.get("maps") or {}).get("composition_root"))
    comp = ir.get("composition") or {}
    root_ref = f"{ir['target']['binding_ref']}#composition_root"
    listed = {u.get("obligation_ref") for u in ir.get("unresolved") or []}
    if applicable and "root" not in comp:
        out.append("an_applicable_composition_root_is_present_with_exactly_one_disposition_and_an_inapplicable_composition_root_is_absent: applicable root absent")
    if not applicable and "root" in comp:
        out.append("an_applicable_composition_root_is_present_with_exactly_one_disposition_and_an_inapplicable_composition_root_is_absent: inapplicable root present")
    if not applicable and root_ref in listed:
        out.append("an_inapplicable_composition_root_is_no_obligation_so_it_carries_no_disposition_is_never_listed_in_unresolved_and_is_never_realized: listed in unresolved")
    if applicable and "root" in comp and not has_map and comp["root"].get("disposition") != "unresolved":
        out.append("the_target_binding_never_decides_composition_root_applicability_and_an_applicable_root_whose_binding_declares_no_composition_root_map_stays_unresolved")
    if not applicable and has_map:
        out.append("a_target_binding_declaring_a_composition_root_map_is_incompatible_with_a_subject_whose_composition_root_is_inapplicable")
    return out

def base(kind, binding_ref, technology="python", transport=None):
    ir = {
        "schema": "l9.implementation-ir/v3",
        "subject": {"product_ref": "witness:product/p", "product_kind": kind,
                    "archetype_ref": "l9.dependency-archetype/semantic-subsystem@1" if kind == "dependency" else "l9.node-archetype/witness@1",
                    "manifest_digest": D},
        "authority": {"authority_revision": "witness@1", "compilation_profile_ref": "l9.compilation/product-build@1",
                      "stage": "implementation"},
        "target": {"binding_ref": binding_ref, "technology": technology},
        "interfaces": {"actions": [], "forbidden_actions": []},
        "ports": [], "adapters": [],
        "composition": {"dependencies": []},
        "conformance": [], "unresolved": [],
        "provenance": {"manifest_digest": D, "product_topology_digest": D, "repository_spec_digest": D,
                       "workflow_spec_digest": D, "behavior_contracts": [],
                       "compiler": {"compiler_version": "witness@1"}},
    }
    if transport:
        ir["target"]["transport_technology"] = transport
    if kind == "dependency":
        ir["interfaces"]["public_programmatic_surfaces"] = [
            {"id": "api", "capability_ref": "witness:capability/c", "contract_ref": "witness:contract/c"}]
    return ir

DEP = "l9.binding/python-dependency-package@2"
NODE = "l9.binding/python-gate-node@1"
dep = base("dependency", DEP)
node = base("node", NODE, transport="gate-sdk")
node["composition"]["root"] = {"binding_map": "composition_root", "disposition": "generable"}

cases = []
def case(name, ir, manifest, schema, expect_valid):
    s = shape(ir, schema)
    sem = [] if s else applicability(ir, manifest)
    valid = not s and not sem
    cases.append({"case": name, "expected": "valid" if expect_valid else "invalid",
                  "structural": s[0] if s else "PASS", "applicability": sem or "PASS",
                  "result": "OK" if valid == expect_valid else "MISMATCH"})

case("P1 dependency, binding @2, no root, nothing unresolved (resolved)", dep, {}, V3, True)
case("P2 node control, python-gate-node@1, root generable", node, {}, V3, True)
v2dep = copy.deepcopy(dep); v2dep["schema"] = "l9.implementation-ir/v2"
case("B1 baseline: P1 under implementation-ir@2", v2dep, {}, V2, False)
n1 = copy.deepcopy(node); del n1["composition"]["root"]
case("N1 node (process-owning) omits root", n1, {}, V3, False)
n2 = copy.deepcopy(dep); n2["composition"]["root"] = {"binding_map": "composition_root", "disposition": "unresolved"}
n2["unresolved"] = [{"obligation_ref": f"{DEP}#composition_root", "result": "unresolved",
                     "reason": "target binding does not map a composition root"}]
case("N2a dependency supplies root (unresolved, v2-style) where binding forbids it", n2, {}, V3, False)
n2b = copy.deepcopy(dep); n2b["composition"]["root"] = {"binding_map": "composition_root", "disposition": "generable"}
case("N2b dependency supplies root (generable) where binding forbids it", n2b, {}, V3, False)
n3 = copy.deepcopy(node); n3["composition"]["root"]["disposition"] = "not_applicable"
case("N3a not_applicable disposition on an applicable kind (node)", n3, {}, V3, False)
n3b = copy.deepcopy(dep); n3b["composition"]["root"] = {"binding_map": "composition_root", "disposition": "not_applicable"}
case("N3b not_applicable disposition on dependency (no fourth disposition anywhere)", n3b, {}, V3, False)
n4 = copy.deepcopy(dep); n4["unresolved"] = [{"obligation_ref": f"{DEP}#composition_root", "result": "unresolved",
                                             "reason": "not applicable"}]
case("N4 dependency omits root but lists it in unresolved", n4, {}, V3, False)
n5 = copy.deepcopy(dep)
case("N5 exception-bound dependency (memory-hosted-service@1 displaces consumer_owned_process_lifecycle) omits root",
     n5, {"kind_exception_ref": "l9.product-kind-exception/memory-hosted-service@1"}, V3, False)
n6 = copy.deepcopy(node); n6["target"] = {"binding_ref": DEP, "technology": "python"}
n6["composition"]["root"] = {"binding_map": "composition_root", "disposition": "generable"}
case("N6 node root generable through a binding with no composition_root map", n6, {}, V3, False)

catalog = []
for b in BC["bindings"]:
    if b.get("source_ir") != "implementation_ir":
        continue
    kind = (b.get("applies_to") or {}).get("product_kind")
    app = LIFECYCLE not in effective_requires(kind, None)
    has = bool((b.get("maps") or {}).get("composition_root"))
    catalog.append({"binding": b["id"], "applies_to": kind, "root_applicable": app, "maps_composition_root": has,
                    "consistent": app or not has})
print(json.dumps({"cases": cases, "binding_catalog_consistency": catalog}, indent=1))
sys.exit(0 if all(c["result"] == "OK" for c in cases) and all(c["consistent"] for c in catalog) else 1)
```

</details>

## Predicted admission subject

The prediction comes from `.claude/skills/l9-projection-admission/scripts/discover_admission_subject.py`. It was run in the scratch clone at local commit `b77bae8`, which is the full change above on top of `55eb7aa`.

**Against current `main` (`--base origin/main`): status `pass`, exit 0.** This run isolates this candidate's own subject:

- `schemas`: `implementation_ir_v3.schema.yaml` (new)
- `canonical_sources`: `l9.source/binding-catalog@1`, `l9.source/ir-catalog@1` (changed content)
- `revisions`: none. `unclassified_changes`: none. `changed_derived_coordinates`: none. `gaps`: none. `required_dependencies`: none outstanding.
- No contracts, invariants, vocabulary terms, profiles or compiler artifacts are changed. The `generic_compiler_manifest.yaml` `requires` entry is schema registration, so it is counted under the schema subject and not as a change to `l9.compiler/generic@1`.

**Against the default admitted base (`--base admitted`, which resolves to v3.48.0, ADR-045): status `pass`, exit 0.** This run reports the cumulative subject: the pending v3.55.0 set plus `implementation_ir_v3.schema.yaml`. This candidate's own increment is exactly the three identities listed above. Once v3.55.0 is admitted, the admitted-base run should collapse to the `--base origin/main` result. That collapse is UNKNOWN until v3.55.0 is admitted.

## Compiler change map (for the SCE owner)

`Quantum-L9/l9-semantic-compiler-engine` at `2a8fc06`, `src/l9_semantic_compiler/passes/implementation.py` unless noted. These are proposals only; this PR changes no compiler code.

| Where | Today | Needed for @3 |
|---|---|---|
| `:48-59` | constants for v1/v2 and the v2 pending-admission gate | add the `l9.implementation-ir/v3` and `l9.schema/implementation-ir@3` constants and a v3 pending-admission gate, modelled on the v2 gate |
| `:112-121` `emits_v2` / `ir_schema` | true only for the @2 artifact | v3 ⊇ v2: v3 must also emit `public_programmatic_surfaces` (`:887`) and run the v2 selection path (`:970`). Split this into "has public surfaces" and "has root applicability" |
| `:681-690` `classify_obligations` | has no product-kinds input | take the admitted `product_kinds.yaml` (it is already threaded to selection at `:960-988`) and the manifest `product.kind_exception_ref`; compute the effective `requires` |
| `:762-768` | always classifies the root; a missing map becomes `unresolved` | classify the root **only when it is applicable**. When it is inapplicable, add no key, so the root does not appear in `unresolved` (`:861-865`). When it is applicable, keep today's logic unchanged |
| `:856-860`, `:924-925` | always builds `composition.root` | omit `root` when it is inapplicable |
| `:1042-1052` `keyed_obligations` | always yields the root (an empty `{}` when absent) | yield the root only when it is present. Otherwise `_rule_dispositions` (`:1358-1375`) reports an absent root as "disposition is not generable, bound or unresolved" |
| `:1096-1123` `_rule_target` | checks binding kind and technology | (rule 6) refuse a binding that maps `composition_root` when the subject's root is inapplicable |
| `:1414-1441` `RULE_CHECKS` / `V2_RULE_CHECKS`; `:1464` | the rule table is keyed by authority | add `V3_RULE_CHECKS = {**V2_RULE_CHECKS, +6}`. An unimplemented rule is already a violation (`:1464-1469`), so @3 cannot pass silently without these checks |
| `product/compiler.py:3078`, `:3136-3205` | the candidate loader pins `implementation_ir_v2.schema.yaml` and `successor_of @1` | add a v3 candidate loader that pins `implementation_ir_v3.schema.yaml` and `successor_of @2` |
| `cli.py:35`, `:326`, `:747` | names the v2 gate | add the v3 gate |
| `passes/declared_selection.py:6` | names candidate binding @1 | add @2 |

## Proposed qualification requirement: product-kind satisfiability witness

**This is a recommendation, not a gate change.** No validator, gate or skill is modified.

When a candidate adds or revises a target binding, or an IR schema that a binding consumes, and the binding claims to enable realization for a product kind (`applies_to.product_kind`), the admission packet should carry a **satisfiability witness**. That witness is at least one complete IR instance for that kind and binding that satisfies all of the following:

1. It validates structurally against the consumed IR schema through the repository's `l9.schema-definition/v1` interpreter.
2. It satisfies every decidable semantic rule of that schema against the admitted catalogs.
3. It has `unresolved: []`. That is, there exists a resolved IR in which every obligation that remains under the kind's law can be `generable` or `bound` through this binding's maps or a manifest `implementation_ref`.

It should also carry the negative controls above (wrong-kind omission, forbidden presence, invented disposition).

The witness would have caught this defect at `591d9ea`. Under @2, every Dependency IR is structurally unresolvable (B1), yet `python-dependency-package@1` was admitted as the Dependency realization path. The natural home is the `l9-projection-admission` qualification evidence, next to the existing RC-0xx negative cases. Whether it becomes a gate is an owner decision.

## Open decisions and unknowns

- **DQ-1, @1/@2 binding selection (UNKNOWN).** With both bindings admitted, a manifest that declares only `technology.language_constraints: [python]` resolves both bindings' `python_ecosystem` predicates, so the selection is ambiguous. A manifest that names one binding in `build.target_binding_refs` makes the other `incompatible_until_resolved`, through the existing clause. The owner should choose one of these:
  - (a) require manifests to name the binding;
  - (b) state an explicit successor preference;
  - (c) retire @1. @1 can never realize a resolved IR, because it consumes only v2.

  This candidate does not decide.
- **DQ-2, v1 (UNKNOWN).** `implementation_ir.schema.yaml` (@1) has the same required root (`:189-207`). It is left unchanged because v1 has no Dependency binding and its consumers are node-only, so no witness shows the defect there.
- **SCE behaviour (UNKNOWN).** No compiler run against @3 was performed. The compiler change map comes from reading the code and has not been executed.
- **Admission order.** This candidate must not be admitted before v3.55.0. Its release/ADR records (SC-008) belong to a future cut.
