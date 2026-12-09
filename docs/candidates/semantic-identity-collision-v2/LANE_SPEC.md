# Lane spec v2: semantic identity scope for the `gate-sdk` collision (spec only)

Status: **specification only. The build below is not approved.** It supersedes the lane spec
in Quantum-L9/.github#288 (`docs/candidates/semantic-identity-collision-v1/LANE_SPEC.md`,
head `90fab58`), which this PR does not modify. #288 stays open for the operator to close.

Ruling: Foundation CTO, campaign scu-2026-12, "#288 decided, option 2": a successor spec PR from
fresh `main`, spec only (no `semantics/`, no admission, no release cut). Option B is the
recommendation; A and C remain documented alternatives.

Verified against `origin/main` `aa10386465ed4945be11b1ce4c37678c8219fd39`.

## Finding (unchanged from #288)

Composing `l9.projection/architecture-intelligence@1` fails `AMBIGUOUS_SEMANTICS`, kind
`semantic_identity_collision`, id `gate-sdk`. The profile selects both catalogs, and `gate-sdk`
is the only id present in both selected sets:

| | Technology | Repository |
| --- | --- | --- |
| Location | [semantics/technology_capabilities.yaml:86](../../../semantics/technology_capabilities.yaml) | [semantics/repository_registry.yaml:418](../../../semantics/repository_registry.yaml) |
| Meaning | `class: transport` (Gate-routed transport) | coordinate `github/Quantum-L9/Gate_SDK` |
| Introduced by | `5744287` (#147, v3.5.0) | `a545115` (#254, ADR-040) |
| Admitted by | ADR-041: `l9.source/technology-capabilities@1` as it stands in approved tree `c971aac` | ADR-041: `l9.source/repository-registry@1` as it stands in approved tree `c971aac` |
| Referenced by | [semantics/binding_catalog.yaml:160](../../../semantics/binding_catalog.yaml) `transport_technology: gate-sdk`; ADR-026 (a candidate record for v3.29.0, not admitted) | memory namespace derivation (ADR-040 §5); `repository_id_is_immutable: true` ([semantics/repository_registry.yaml:31](../../../semantics/repository_registry.yaml)) |

The consumer inventory in #288 (profiles that select either catalog, `git grep` hits in this
repository and in Cursor-Governance) still applies and is not repeated here.

## What changes from #288

#288 concluded that "the only lawful resolution is to rename the technology id". That conclusion
is withdrawn. A rename is one option, and not the least invasive one:

- The technology id `gate-sdk` is admitted meaning: present since v3.5.0 (#147), referenced by
  `binding_catalog.yaml:160`, and admitted with `l9.source/technology-capabilities@1` and
  `l9.source/binding-catalog@1` by ADR-041 (approved tree `c971aac`). ADR-026, which also cites it,
  is a candidate record for v3.29.0 that ADR-029 and ADR-030 state is not admitted; it is not the
  admitting authority. Renaming the id is a redefinition, so it needs a declared revision.
- It moves the digests of `l9.projection/stage-architecture@1` and
  `l9.projection/stage-provider-bindings@1`, which do not collide. That is a forced recompilation
  of unaffected consumers, which the campaign's scope rule forbids.

The collision is not between two meanings of one identity. It is between two catalogs that both
use the bare `id` as identity. `l9.compose/architecture-intelligence@1` already places each
catalog whole under its own source class
([semantics/composition_profiles.yaml:62-78](../../../semantics/composition_profiles.yaml),
`placement: source_class_namespace`). The defect is identity scope: the strategy's rule
`two_sources_asserting_one_identity_bearing_record_must_be_canonically_equivalent`
([semantics/composition_engine_contract.yaml:52-72](../../../semantics/composition_engine_contract.yaml))
treats a bare string id as global, even though placement already keeps the two records apart.

## Options

| | Option | Change | Consumers moved | Admitted bytes edited |
|---|---|---|---|---|
| A | Source-class-qualified identity, contract-wide | Amend `source_class_namespace` so identity is `(source_class, id)`, as a declared revision of the composition engine contract | every `source_class_namespace` composition (28 profile entries at `aa10386`); digests change only if receipts record the identity scope | contract only |
| **B** | **Namespaced composition successor (recommended)** | Add a placement-strategy entry beside the existing one (for example `source_class_namespace_scoped_identity`, with `semantic_identity_scope: source_class`), and register `l9.compose/architecture-intelligence@2` (`successor_of` @1) that selects it | only consumers that adopt @2 (architecture-intelligence / l9-global-architect) | none: the existing strategy and @1 stay byte-identical |
| C | Versioned successor of the technology record | Add `gate-sdk-transport` with `successor_of: gate-sdk`, retire the @1 record from current selection | `stage-architecture@1`, `stage-provider-bindings@1`, `binding_catalog`; ADR-026's candidate text would need amending before any admission of v3.29.0 | technology catalog and binding catalog |

## Recommendation: B

- It is the smallest sufficient correction at the authoritative owner, the composition contract.
- Admitted ids, profiles and the existing strategy stay byte-identical; consumer adoption is
  selective (no blanket rebinding, no forced recompilation).
- Previously supported cases keep working: compositions on `source_class_namespace` are unchanged.
- Equivalence is still required inside one source class, so a genuine same-catalog duplicate still
  fails.
- It adds no new primitive. The scope is a parameter of an existing mechanism; the
  representation-loss witness is the `gate-sdk` collision.

## Build if B is chosen (NOT APPROVED; owner decision required)

Each obligation is assigned to one lifecycle phase.

1. Phase 1 (selection and registration), `semantics/composition_engine_contract.yaml`: add the
   scoped strategy with the same rules as `source_class_namespace`, except that the cross-source
   equivalence rule applies within a source class. This is an additive entry, declared as a
   revision of the contract source.
2. Phase 1, `semantics/composition_profiles.yaml`: append `l9.compose/architecture-intelligence@2`
   (`successor_of` @1) using the scoped strategy. @1 is unchanged.
3. Phase 1, `scripts/validate-semantics.py`: a new RC number for a static, document-decidable
   check over every composition profile:
   - reject a duplicate component, even a byte-identical one;
   - under the global scope, reject a cross-source id that is not canonically equivalent;
   - under the source-class scope, reject a non-equivalent duplicate inside one source class and
     allow the same id in two source classes.

   Witnesses: `gate-sdk` under @1 is rejected (positive witness of the defect); a same-class
   duplicate under @2 is rejected; @1 bytes mutated is rejected (pin).
4. Phase 2: a candidate-only compiler run of @2 over `architecture-intelligence@1`'s sources
   (compiler lane, on a branch, unpublished). No compiler merge is required before admission, and
   no circular admission dependency is created.
5. Phase 3: a party other than the producer verifies the composed receipt independently.
6. Phase 4: admission requires that phase-3 proof; the declarations above are never proof of
   realization.
7. The registry-side guard proposed in #288 (RC-023 / `ops/register-org-repository.py` refusing a
   repository id that collides with an id in any composed catalog) is dropped under B: a collision
   across source classes is lawful once identity is scoped.

## Release target

This spec pins none. v3.47.0 (named in #288) is admitted; v3.48.0 and v3.49.0 are candidates on
`main`, and later candidates are in flight. The build's release is the next one after the highest
open candidate at the time of the cut, chosen by semantic closure as `l9-projection-admission`
requires.

## Unknowns

- Whether the composition engine at its current revision detects `source_class_namespace` identity
  per source class or globally is **UNKNOWN** in this lane (engine not read). Owner: the compiler
  lane. It decides whether B needs engine work or only a new contract entry plus wiring.
- Consumers outside `Quantum-L9/.github` and Cursor-Governance remain **UNKNOWN**, as in #288.

## Scope of this lane

- Exclusive write path: `docs/candidates/semantic-identity-collision-v2/LANE_SPEC.md`.
- Non-goals: no `semantics/`, `scripts/`, release, ADR or admission change; no edit to #288.
