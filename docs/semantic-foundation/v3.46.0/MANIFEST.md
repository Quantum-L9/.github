# Semantic Foundation Manifest v3.46.0

Release status: **ADDITIVE SUCCESSOR CANDIDATE** (ADR-043, not admitted)

## Install surface

The release contains **120** canonical semantic YAML files:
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
- `semantics/semantic_change_context_composition.schema.yaml`
- `semantics/semantic_change_context_projection.schema.yaml`
- `semantics/semantic_dependency_model.yaml`
- `semantics/solver_catalog.yaml`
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

The release contains **43** accepted ADRs plus the ADR index under `docs/adr/`.

v3.46.0 adds ADR-043 with status Candidate. It does not admit itself.

## Semantic changes
Operator decisions D1–D5 (2026-12-01), recorded in ADR-043. Nothing is removed, renamed or redefined.
- `semantics/invariants.yaml`: new global invariant `L9-AUDIT-001` (independent audit; findings as executable correctness criteria; subject-bound verdicts that go stale; no authority from a verdict).
- `semantics/contracts.yaml`: new `l9.contract/independent-audit@1`, with `source_invariants` `L9-AUDIT-001`, `L9-CORRECTNESS-001`, `L9-VALIDATION-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-AUTH-001`; derivation coordinates rebound (45 invariants).
- `semantics/projection_profiles.yaml`: new runtime profile `l9.projection/auditor-execution@1` (consumer `Cursor-Governance`, output `l9.projection.auditor-execution/v1`, 23 invariants, 14 contracts, 4 `authority_model` sections, the five coding-agent forbidden categories). No composition profile. No existing profile is edited; one comment in `forbidden_constraints` notes the reuse.
- `semantics/auditor_execution_projection.schema.yaml`: new payload schema `l9.schema/auditor-execution-projection@1`, listed in `semantics/generic_compiler_manifest.yaml#requires.artifact_schemas`.
- `semantics/projection_profiles.yaml`: new domain successor `l9.projection/contracts-conformance@2` (`successor_of` @1; adds `L9-AUDIT-001`; output `l9.projection.domain.contracts-conformance/v2`) per decision D6. @1 is unchanged.
- `semantics/composition_profiles.yaml`: new `l9.compose/contracts-conformance@2` composing @2. Compose @1 is unchanged.
- `semantics/domain_contracts_conformance_projection_v2.schema.yaml` (`l9.schema/domain-contracts-conformance-projection@2`) and `semantics/domain_contracts_conformance_composition_v2.schema.yaml` (`l9.schema/domain-contracts-conformance-composition@2`): compiler-rendered source-class payload schemas for the @2 pair (decision D7), listed in `generic_compiler_manifest.yaml#requires.artifact_schemas`.
- Derived coordinates only: `semantics/capabilities.yaml`, `semantics/lifecycle.yaml`, `semantics/receipt_catalog.yaml`.
- `scripts/validate-semantics.py`: RC-037 and RC-037-NEG; `DOMAIN_010_LATER_PROFILES` names `auditor-execution@1`; RC-034 declares domain successors, pins @1 to its contract catalog as of v3.45.0, pins the admitted @1 pair by digest, and gains negative cases D33–D46; RC-037-REC pins the negative-case counts stated in this record, ADR-043 and the lane spec. Validation tooling, not canonical meaning.

## Replacement basis

Immediate predecessor: `docs/semantic-foundation/v3.45.0/`, preserved unchanged.
