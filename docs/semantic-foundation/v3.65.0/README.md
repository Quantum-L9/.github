# Semantic Foundation v3.65.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

Decision record: ADR-060 (Proposed).

- Four domain profiles, `architecture@2`, `governance@2`, `evidence-provenance@2` and `capabilities-dependencies@2`, with their compositions and payload schemas. They carry 22 selections of GAR's predecessor profile that no domain carried.
- `l9.domain-consumer-binding/gar@3`, which binds them.
- Two rules in `semantics/capability_resolution.yaml`: a capability identity counts as registered when the global catalog registers it or its semantic owner declares it in its canonical source, and an owner-declared identity gains no global scope.

No admitted profile, composition or binding changes. No capability is registered globally.

## Owner decisions in this subject

1. The capability registration rules.
2. The change to ADR-043 D6: a domain successor may also carry the sections the validator lists for it, and nothing else.
3. The removal of the seven `repository_registry` selections.

## Outstanding unknowns

- Five approved selections cannot be carried, because the governance domain's own forbidden categories exclude them: `authority_model` `$.compiler_authority` and `$.profile_publication`, and three selections of `INV-VALIDATION-MONOTONICITY`. gar@3 names them as unresolved, which blocks `consumer_migration` only. Owner: the repository owner. Recommended: record them as removed.
- The website and service archetype catalogs of v3.64.0 are selected by no domain profile. Owner: `Quantum-L9/.github`.
- Consumers of `capability_resolution` must rebind after admission, because its digest changes.
- Downstream confirmation, behavioral witnesses and consumer activation are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
