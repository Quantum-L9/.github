# ADR-060 — GAR binds four domain successors, and an owner's declaration registers a capability

**Status:** Proposed for semantic-foundation v3.65.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of that release (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket, committed only after the owner's ADMIT-SUBJECT record.

On 2026-12-26 the owner approved, in the session that prepared this candidate, the capability ruling, carrying 27 of the 34 open GAR selections and removing 7. That approval is why this candidate exists. It admits nothing.

## Context

**GAR's migration.** `l9.domain-consumer-binding/gar@2` left 34 selections of its predecessor profile undisposed (FND-D20). GAR therefore still loads `l9.projection/architecture-intelligence@1` beside its domains, and that second bundle is produced again whenever one of its sources changes.

**Capability registration.** `l9.pattern/semantic-core-gate-adapter@1` has the precondition `capability_identity_is_registered`. `l9.compose/product-kind-node@1` requires that pattern for every node. The global catalog holds no capability, by design: `capabilities.yaml` leaves component capabilities with their owners. So no node could meet the precondition, and nothing said that an owner's declaration counts.

## Decision (proposed)

1. **Four domain successors** carry 22 of the 34 selections. Every other selection of each predecessor is kept, in order, with the same forbidden list.

   | Profile | Adds | Selections |
   |---|---|---:|
   | `l9.projection/architecture@2` | `architecture_patterns $.validation_rules`; `product_kinds $.kind_exception_model` | 2 |
   | `l9.projection/governance@2` | `authority_model` `$.global_admission_rules`, `$.global_promotion`, `$.project_contract_admission`, `$.identity_authority`, `$.product_topology_authority`, `$.product_manifest_authority`, `$.product_admission_authority`; `lifecycle` `$.global_rules`, `$.state_semantics`, `$.lifecycle_relations`; `contracts $.outcome_semantics`; `L9-INTEGRATION-001` (four selections), which also replaces the whole-ledger `$.invariants` read | 16 |
   | `l9.projection/capabilities-dependencies@2` | `capabilities` `$.catalog_authority_boundaries`, `$.effect_class_model`, `$.state_dimension_rules` | 3 |
   | `l9.projection/evidence-provenance@2` | `artifact_model $.authority_classes` | 1 |

   Each has its composition `l9.compose/<name>@2` and two payload schemas.
2. **`l9.domain-consumer-binding/gar@3`** binds them.
3. **Capability registration.** `capability_resolution.yaml` gains two rules: `a_capability_identity_is_registered_when_the_global_catalog_registers_it_or_its_semantic_owner_declares_it_in_its_canonical_source`, and that an owner-declared identity is not globally registered and gains no global scope. The existing rule still holds: neither implies availability or authorization.

## What cannot be carried

Five of the 27 selections the owner approved cannot be carried. The governance domain's own forbidden categories exclude them:

| Selections | Excluded by | Note |
|---|---|---|
| `authority_model $.compiler_authority` and `$.profile_publication` | `execution_publication_or_merge_authority_grant` | A domain must not project publication or compiler authority |
| `INV-VALIDATION-MONOTONICITY` `.id`, `.scope`, `.statement` | `repository_local_policy_as_global_law` | Its scope is `semantic_foundation_release`, not global. ADR-022 excluded it from PR audit for the same reason |

A successor keeps its predecessor's forbidden list, so carrying them would mean weakening an admitted exclusion. gar@3 names all five in `predecessor_migration_dispositions`, which blocks `consumer_migration` only.

**Open owner decision:** record these five as removed. Recommended: GAR may still read both sources directly, and a projection should not present them as domain law. Recording them empties gar@3's `unresolved`, and the subject below is then measured again.

## Every predecessor selection

| Disposition | Selections |
|---|---:|
| Carried by gar@2's domains already (`L9-AUDIT-001`) | 4 |
| Carried by the successors above | 22 |
| Carried by `l9.projection/autonomy@1`, bound beside the domains (`L9-AUTONOMY-001..003`) | 12 |
| Removed as derived: catalog metadata, realization inputs and glossary terms (`docs/candidates/founder-decisions/FND-L9-gar-planner.md`, section 3) | 93 |
| Removed: the seven `repository_registry` sections, which hold repository identity and classification | 7 |
| Undisposed, named above | 5 |
| Total | 143 |

## Change to ADR-043, decision D6

D6 lets a domain successor add exact-id invariant selectors only. This record adds one bounded exception: a successor may also carry the sections `DOMAIN_SUCCESSOR_ADDITIONS` in `scripts/validate-semantics.py` lists for it. RC-034 requires exactly those sections, no fewer and no more, and no new source class. Negative cases D50 to D53 fail closed on each breach. Everything else D6 requires stays.

## Not covered

- Registering `l9.capability/state`, or any capability, in the global catalog.
- Domain projections of the website and service archetype catalogs. `architecture@2` selects the kinds, not those two catalogs; `architecture@1` has the same gap.
- Rebinding the other consumers of the four version 1 profiles. They stay admitted and unchanged.

## Consequences

- GAR and architect mode keep working on gar@2 until Cursor-Governance binds gar@3 and produces the four new bundles.
- After that, and once the five are disposed of, GAR can drop `architecture-intelligence@1`.
- Every bundle that selects `capability_resolution` goes stale at admission and is produced again.
- A design record for a node may cite its owner's topology for the precondition. Whether the cited line declares the capability stays a reviewer's judgment.
