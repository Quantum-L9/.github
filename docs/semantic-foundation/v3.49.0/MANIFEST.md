# Semantic Foundation Manifest v3.49.0

Release status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted)

## Install surface

The release contains **123** canonical semantic YAML files:
- `semantics/actor_registry.yaml`
- `semantics/affected_strategic_closure.schema.yaml`
- `semantics/architecture_break_test_composition.schema.yaml`
- `semantics/architecture_break_test_projection.schema.yaml`
- `semantics/architecture_intelligence_composition.schema.yaml`
- `semantics/architecture_intelligence_projection.schema.yaml`
- `semantics/architecture_patterns.yaml`
- `semantics/architecture_rules.yaml`
- `semantics/artifact_header_model.yaml`
- `semantics/artifact_model.yaml`
- `semantics/auditor_execution_projection.schema.yaml`
- `semantics/authority_model.yaml`
- `semantics/authority_resolution_composition.schema.yaml`
- `semantics/authority_resolution_projection.schema.yaml`
- `semantics/binding_catalog.yaml`
- `semantics/canonical_sources.yaml`
- `semantics/capabilities.yaml`
- `semantics/capability_resolution.yaml`
- `semantics/coding_agent_execution_projection.schema.yaml`
- `semantics/compilation_profiles.yaml`
- `semantics/compiler_contract.yaml`
- `semantics/compiler_passes.yaml`
- `semantics/compiler_receipt.schema.yaml`
- `semantics/composed_projection.schema.yaml`
- `semantics/composition_engine_contract.yaml`
- `semantics/composition_profiles.yaml`
- `semantics/conformance_ir.schema.yaml`
- `semantics/conformance_model.yaml`
- `semantics/contracts.yaml`
- `semantics/cursor_governance_operating_plane_v2_projection.schema.yaml`
- `semantics/dependency_archetypes.yaml`
- `semantics/derivation_profiles.yaml`
- `semantics/domain_architecture_composition.schema.yaml`
- `semantics/domain_architecture_projection.schema.yaml`
- `semantics/domain_capabilities_dependencies_composition.schema.yaml`
- `semantics/domain_capabilities_dependencies_projection.schema.yaml`
- `semantics/domain_consumer_bindings.yaml`
- `semantics/domain_contracts_conformance_composition.schema.yaml`
- `semantics/domain_contracts_conformance_composition_v2.schema.yaml`
- `semantics/domain_contracts_conformance_projection.schema.yaml`
- `semantics/domain_contracts_conformance_projection_v2.schema.yaml`
- `semantics/domain_evidence_provenance_composition.schema.yaml`
- `semantics/domain_evidence_provenance_projection.schema.yaml`
- `semantics/domain_governance_composition.schema.yaml`
- `semantics/domain_governance_projection.schema.yaml`
- `semantics/domain_identity_attribution_composition.schema.yaml`
- `semantics/domain_identity_attribution_projection.schema.yaml`
- `semantics/domain_projection_model.yaml`
- `semantics/domain_signals_composition.schema.yaml`
- `semantics/domain_signals_projection.schema.yaml`
- `semantics/domain_strategic_value_composition.schema.yaml`
- `semantics/domain_strategic_value_projection.schema.yaml`
- `semantics/error_taxonomy.yaml`
- `semantics/evidence_assessment_composition.schema.yaml`
- `semantics/evidence_assessment_projection.schema.yaml`
- `semantics/fixture_ir.schema.yaml`
- `semantics/generic_compiler_manifest.yaml`
- `semantics/globalization_assessment_composition.schema.yaml`
- `semantics/globalization_assessment_projection.schema.yaml`
- `semantics/hard_constraint_context_composition.schema.yaml`
- `semantics/hard_constraint_context_projection.schema.yaml`
- `semantics/harness_surface.schema.yaml`
- `semantics/identity_assertion.schema.yaml`
- `semantics/identity_assurance_composition.schema.yaml`
- `semantics/identity_assurance_composition_v2.schema.yaml`
- `semantics/identity_assurance_projection.schema.yaml`
- `semantics/identity_assurance_projection_v2.schema.yaml`
- `semantics/identity_model.yaml`
- `semantics/implementation_ir.schema.yaml`
- `semantics/invariants.yaml`
- `semantics/ir_catalog.yaml`
- `semantics/lifecycle.yaml`
- `semantics/node_archetypes.yaml`
- `semantics/packet_catalog.yaml`
- `semantics/port_catalog.yaml`
- `semantics/port_obligation_ir.schema.yaml`
- `semantics/pr_audit_composition.schema.yaml`
- `semantics/pr_audit_projection.schema.yaml`
- `semantics/product_kinds.yaml`
- `semantics/product_manifest.schema.yaml`
- `semantics/product_topology.schema.yaml`
- `semantics/projection_artifact.schema.yaml`
- `semantics/projection_engine_contract.yaml`
- `semantics/projection_profiles.yaml`
- `semantics/receipt_catalog.yaml`
- `semantics/repository_classes.yaml`
- `semantics/repository_registry.yaml`
- `semantics/requirement_model.yaml`
- `semantics/resolution_model.yaml`
- `semantics/selector_model.yaml`
- `semantics/selector_model_v2.yaml`
- `semantics/semantic_change_context_composition.schema.yaml`
- `semantics/semantic_change_context_projection.schema.yaml`
- `semantics/semantic_dependency_model.yaml`
- `semantics/solver_catalog.yaml`
- `semantics/stage_provider_bindings_projection_v2.schema.yaml`
- `semantics/strategic_cognition_model.yaml`
- `semantics/strategic_interaction_composition.schema.yaml`
- `semantics/strategic_interaction_projection.schema.yaml`
- `semantics/strategic_metacognition_composition.schema.yaml`
- `semantics/strategic_metacognition_composition_v2.schema.yaml`
- `semantics/strategic_metacognition_projection.schema.yaml`
- `semantics/strategic_metacognition_projection_v2.schema.yaml`
- `semantics/strategic_plan_graph.schema.yaml`
- `semantics/strategic_plan_metacognitive_analysis.schema.yaml`
- `semantics/strategic_plan_model.yaml`
- `semantics/strategic_plan_revision_candidate.schema.yaml`
- `semantics/strategic_planner_value_composition.schema.yaml`
- `semantics/strategic_planner_value_projection.schema.yaml`
- `semantics/strategic_planning_context_composition.schema.yaml`
- `semantics/strategic_planning_context_composition_v2.schema.yaml`
- `semantics/strategic_planning_context_projection.schema.yaml`
- `semantics/strategic_planning_context_projection_v2.schema.yaml`
- `semantics/strategic_planning_episode.schema.yaml`
- `semantics/strategic_value_model.yaml`
- `semantics/surface_registry.yaml`
- `semantics/technical_coordination_composition.schema.yaml`
- `semantics/technical_coordination_projection.schema.yaml`
- `semantics/technology_capabilities.yaml`
- `semantics/technology_profiles.yaml`
- `semantics/vocabulary.yaml`
- `semantics/work_state_continuity_composition.schema.yaml`
- `semantics/work_state_continuity_projection.schema.yaml`

## Decision records

The release contains **45** accepted ADRs plus the ADR index under `docs/adr/`.

v3.49.0 adds no ADR of its own. ADR-045 is v3.48.0's proposed admission record (operator confirmation pending) and is counted and hashed here because v3.49.0 is the highest release. v3.49.0's own admission record is written only after the repository owner's explicit decision for the exact subject; it records the owner-declared non-kind files (`semantics/selector_model_v2.yaml`, `semantics/compiler_contract.yaml`, `semantics/generic_compiler_manifest.yaml` outside its identity collections), following the ADR-037 / v3.40.0 precedent.

## Semantic changes
Additive. Nothing is removed or renamed, and no admitted profile is edited (PROJECTION-013).
- `semantics/selector_model_v2.yaml` (new): `l9.selector-model/global@2`, `successor_of: l9.selector-model/global@1`, adds `reference_closure`.
- `semantics/generic_compiler_manifest.yaml`: lists `selector_model_v2.yaml` in `compiler_catalogs` and `port_obligation_ir.schema.yaml` in `artifact_schemas`.
- `semantics/compiler_contract.yaml`: lists `selector_model_v2.yaml` in `catalogs`.
- `semantics/projection_profiles.yaml`: new `l9.projection/auditor-execution@2`, `l9.projection/strategic-planner-value@2`.
- `semantics/composition_profiles.yaml`: new `l9.compose/strategic-planner-value@2`.
- `semantics/ir_catalog.yaml` (declared revision of `l9.source/ir-catalog@1`): new `l9.port-obligation-ir/v1` and two `allowed_transitions`.
- `semantics/port_obligation_ir.schema.yaml` (new).
- `scripts/validate-semantics.py`: RC-038, the RC-035 successor clause, RC-039.

## Lineage

- Last admission on record: `docs/semantic-foundation/v3.47.0/` (ADR-044).
- Immediate predecessor: `docs/semantic-foundation/v3.48.0/`, not folded in. Its record changes only its ADR count and hashes to include ADR-045; its status and `semantics/` subject are unchanged. The operator decided on 2026-12-06 to admit v3.48.0; its admission record is bound through the existing admission mechanism for its exact subject and is not written or implied here.
- v3.49.0 is measured against the v3.48.0 tree (`main` at `62055483679ba84c9dc94a375a351f70e01a5939`) and cannot be admitted before v3.48.0's admission is recorded. If v3.48.0 is not admitted, only this release record is re-cut against the then-current tree.

## Replacement basis

Immediate predecessor: `docs/semantic-foundation/v3.48.0/` (record changed only by ADR-045's count and hashes).
