# ADR-047 — Autonomy activation successors: technical-coordination@2 and cursor-governance-operating-plane@3

**Status:** Proposed for semantic-foundation v3.56.0 (ADDITIVE SUCCESSOR CANDIDATE). Not accepted. This record states the candidate and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`), recorded here verbatim before the status changes. No agent writes that decision.

## Context

ADR-035 (v3.38.0) admitted L9-AUTONOMY-001/002/003 and the vocabulary terms `decision_resolution_class`, `material_decision_escalation` and `bounded_replanning`. Two existing projection families do not yet carry all of them:

- `l9.projection/technical-coordination@1` (ADR-036, v3.39.0) selects AUTONOMY-001/002, `decision_resolution_class`, `material_decision_escalation` and `bounded_autonomy`, but not L9-AUTONOMY-003 or `bounded_replanning`.
- `l9.projection/cursor-governance-operating-plane@2` selects every global invariant (all three autonomy invariants included) and `bounded_autonomy`, but none of the three autonomy terms.

Consumers bound to these projections therefore do not receive the complete admitted autonomy semantics. The scope is set by Quantum-L9/Cursor-Governance `docs/campaigns/12-10-26/autonomy/03-…` and `04-pr-scope-activate-existing-l9-bounded-autonomy.md` at `2b7e557b18f729cf93e906a24d08011f56a5ff9e`. It is activation, not development: no new invariant, term, contract, source class, selector grammar, compiler feature or validator rule.

## Decision (proposed)

Register three additive successors. Each keeps every predecessor selection in order and appends only the delta shown.

| Successor | Predecessor | Added selectors |
|---|---|---|
| `l9.projection/technical-coordination@2` | `@1` | `$.terms.bounded_replanning`; `$.invariants[?(@.id=="L9-AUTONOMY-003")]` |
| `l9.compose/technical-coordination@2` | `@1` (behavior) | none; composes `@2`, output `l9.composed-projection.technical-coordination/v2` |
| `l9.projection/cursor-governance-operating-plane@3` | `@2` | `$.terms.decision_resolution_class`; `$.terms.material_decision_escalation`; `$.terms.bounded_replanning` |

The successors keep their predecessor's purpose, class, consumer, forbidden categories and payload validation. Compose `@2` keeps `accepts`, `merge_strategy`, `conflict_result` and `payload_validation` of `@1`. Operating-plane `@3` omits `@2`'s `breaking_changes` block, which describes `@1` → `@2`; `@2` → `@3` removes nothing. The predecessors stay registered, byte-unchanged.

Payload schemas:

- `technical_coordination_v2_projection.schema.yaml` and `technical_coordination_v2_composition.schema.yaml` are rendered by the compiler's `payload_validation.registered_schema_documents()`. The renderer is `Quantum-L9/l9-semantic-compiler-engine@c45df60d65e647424a8e17a04a0c981df3264cdf`, run over a `schema-synthesize` pair at this base. They are not hand-written.
- `cursor_governance_operating_plane_v3_projection.schema.yaml` is the `@2` schema in the same legacy `properties.schema.const` form. Its ids, scope, artifact name, profile reference and const are renumbered to v3.

Registration: three `artifact_schemas` entries, plus `DOMAIN_010_LATER_PROFILES` / `DOMAIN_010_LATER_COMPOSITIONS` bookkeeping in `scripts/validate-semantics.py`.

## Subject

Measured from the admitted base, v3.55.0 (ADR-046, admission commit `88f6f96c2c1d7b61d7be3ede05df603f2174110b`, `semantics/` tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2`). See `docs/semantic-foundation/v3.56.0/RELEASE_VALIDATION.md` for the approved tree, digests and gate verdicts.

- `projection_profiles`: `l9.projection/technical-coordination@2`, `l9.projection/cursor-governance-operating-plane@3`
- `composition_profiles`: `l9.compose/technical-coordination@2`
- `schemas`: the three files above

No invariant, vocabulary term, contract, source class, canonical source or compiler artifact changes. The six autonomy records are byte-unchanged.

| Item | Value |
|---|---|
| Candidate `semantics/` tree | `8c8de16a2547f3cb7df86d148dd919ae66d487c7` |
| Subject digest | `sha256:a7a15350aa62bc975ba70bd06bd5fe3fac909fbf8ea4c7a55aba3784f848c963` (22 records; ADR-046's method) |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Consequences

- Good: technical-coordination roles and the shared operating plane can consume the complete admitted autonomy semantics through existing projections and the existing compiler.
- Neutral: consumers opt in by binding the new versions. `@1`/`@2` stay valid, and rebinding is downstream work (Cursor-Governance).
- Not claimed: universal runtime activation, any consumer rebinding, or any authority. A projection grants none.

## Links

- Candidate: Quantum-L9/.github#353 (`docs/candidates/autonomy-activation-successors/`).
- ADR-035 (autonomy semantics), ADR-036 (technical coordination projection), ADR-046 (admitted base).
