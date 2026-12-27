# Domain binding composition v1 — candidate pack (not admitted)

Documentation only. Nothing here edits `semantics/`, changes a validator, cuts a release,
admits anything or records a disposition. Every identity below is a proposal.

Citations were read at `Quantum-L9/.github` main `a30754a60427402fd13bb99114f862acbf783a09`.
The pack was first written at `8f25fd24455a5e57afab437e982a63791dbe0527`; no cited file differs
between the two commits.

## The gap

A domain consumer binding names the domain projections a consumer requires and the two
contracts that govern combining them (`semantics/domain_consumer_bindings.yaml:72-74`,
`composition:`). The compatibility contract says its result "is a derived noncanonical
artifact" (`semantics/contracts.yaml:1397`). No admitted artifact says what that result looks
like, so no producer can emit one that a consumer can verify. ADR-033 records this as not
established ("Evaluation of the two composition contracts over a binding's domain set by the
compiler", `docs/adr/ADR-033-domain-projection-architecture-v1.md:91`). The findings, each
with its file and line, are in `evidence/gap.md`.

Two admitted rules are close to this gap and do not settle it:

- `semantics/projection_engine_contract.yaml:42-44`: "No transport, publisher, index, or
  consumer may define a second digest, subject, or output form for a projection artifact or its
  receipt (ADR-021)." It names four parties and not the producer, and its object is a
  projection artifact or its receipt.
- `l9.contract/domain-composition-provenance@1` forbids
  `a_second_digest_subject_or_output_form_for_a_projection_artifact_or_its_receipt`
  (`semantics/contracts.yaml:1444`). Same object.

A binding-level result is a new kind of artifact, not a projection artifact. So neither rule
says the compiler must wait for an admitted form. The basis for asking the owner first (D1) is
narrower, and each part is the owner's to read:

- The result is evidence one party emits and another verifies. Without one shared definition a
  producer's form and a consumer's check can differ, and nothing says which is right.
- The compiler's receipt for it must fit `semantics/compiler_receipt.schema.yaml`, whose result
  semantics come from `semantics/compiler_contract.yaml`
  (`semantics/receipt_catalog.yaml:193`). That contract defines composition as combining
  projections "under an explicit composition profile" (lines 67-69), which a binding is not,
  and makes an undeclared transformation invalid (line 41). D3 and D6 turn on this.
- `semantics/artifact_model.yaml` declares the artifact kinds. Its four derived kinds at lines
  15-65 each require a profile ref the result does not have (`evidence/gap.md` row 19). Whether
  another kind could classify the result is for an admission lane to check.

Today's effect: a consumer can verify each domain bundle of a binding separately and nothing
more. Cursor-Governance's verifier therefore reports a domain binding as blocked on
`cross_domain_composition` and never as active.

## What is proposed

Five items. Each reuses admitted meaning. Where an item adds a representation the two
contracts do not spell out, the design choices below say so.

| # | File | Proposes | Admitted meaning it reuses |
|---|---|---|---|
| 1 | `result_schema.candidate.yaml` | `l9.schema/domain-composition-result@1`, the shape of a binding-level result | `l9.contract/domain-composition-compatibility@1` `requires` and `outcomes`; `l9.contract/domain-composition-provenance@1` `requires` |
| 2 | `binding_digest_rule.candidate.yaml` | A binding digest: the semantic digest of the binding record's canonical JSON | DOMAIN-009 (`semantics/domain_projection_model.yaml:299-300`) and the `semantic_digest` convention of `l9.compiler/projection-engine@1` |
| 3 | `receipt_convention.candidate.yaml` | Subject, output ref and digest of the result, and how its outcome maps to the receipt `result` | `binding_conventions` of `semantics/composition_engine_contract.yaml`; `semantics/compiler_receipt.schema.yaml`; `failure_semantics` of `semantics/compiler_contract.yaml` |
| 4 | `engine_pipeline.candidate.yaml` | A successor engine contract that evaluates a binding's members without merging payloads | `l9.compiler/composition-engine@1`; COMPOSE-001..005 |
| 5 | `claim_classes.candidate.yaml` | Two alternatives for the claim-class requirement | `semantics/contracts.yaml:1392,1405`; L9-UNKNOWN-001 |

Design choices, stated so they can be rejected:

- **No payload is merged.** The result records that the members can be used together. It does
  not contain a combined payload. Each member stays its own artifact with its own digest
  (`each_member_keeps_its_own_source_identity_and_digest`). This keeps conditional domains
  loadable on demand and avoids one large projection.
- **Members are the per-domain composed projections**, not raw projection artifacts. A
  member's composition profile is the one profile in `semantics/composition_profiles.yaml`
  whose `composes.projection_profile` equals the bound projection profile, at any version. It
  is not built from the domain's name: `gar@2` and `strategic-planner@2` bind
  `l9.projection/contracts-conformance@2`, whose composition profile is
  `l9.compose/contracts-conformance@2`.
- **Activation is requested per domain.** The request names pairs of conditional domain
  profile and activation condition. A conditional domain is a member only when its own pair is
  requested. Every other conditional domain is listed as not activated and is not evaluated,
  even when it shares the condition. Requesting `signals@1` for `gar@2` yields the five
  required domains plus `signals@1`.
- **A binding with a coordinate that blocks activation is evaluated, never `compatible`.** Its
  blocking coordinates are carried into the result, and the outcome is `unresolved` unless a
  criterion is violated (`semantics/contracts.yaml:1396`;
  `semantics/domain_consumer_bindings.yaml:42,70`).
- **One governing revision, with room for a declared exception.** The result records the
  revision the binding and contracts were resolved at, the revision of each member, and any
  compatibility declaration relied on. No admitted artifact is such a declaration today, so a
  set across two revisions is `unresolved` on that requirement until one exists.
- **Engine identity is recorded in the result and the receipt.** The evaluating engine is
  `generated_by` in the result and `producer_identity` in the receipt. The engines that
  produced each member are recorded per member.
- **Unknown stays unknown.** A requirement that cannot be evaluated yields `unresolved`, never
  `compatible` (`a_missing_required_rule_coordinate_or_evidence_is_unresolved_never_compatible`).
  The result shape requires all six requirements, so leaving one out is refused.

## Where each contract requirement is recorded

`l9.contract/domain-composition-compatibility@1` `requires` (`semantics/contracts.yaml:1387-1392`).
Each item is also one required key of `criteria`, with its result and evidence.

| Requirement | Recorded in |
|---|---|
| `every_member_names_an_exact_domain_profile_id_profile_digest_canonical_source_coordinates_source_digests_and_output_schema` | `members[]`: `profile_ref`, `profile_digest`, `sources[]`, `output_schema` |
| `every_member_resolves_against_one_governing_revision_or_an_explicit_compatibility_declaration_between_its_revisions` | `governing_revision`, `members[].revision`, `revision_compatibility[]` |
| `an_identity_bearing_record_selected_by_two_members_is_canonically_equivalent_and_has_one_owner` | its `criteria` entry |
| `every_required_member_and_its_required_semantic_dependencies_resolve_without_undeclared_substitution` | `members[]`, `not_activated[]` and its `criteria` entry |
| `every_material_unresolved_input_of_any_member_remains_unresolved_in_the_result` | `unresolved[]` |
| `members_carrying_different_claim_classes_are_kept_distinct` | its `criteria` entry; no carrier exists (D5) |

`l9.contract/domain-composition-provenance@1` `requires` (`semantics/contracts.yaml:1430-1436`).

| Requirement | Recorded in |
|---|---|
| `source_repository_and_source_commit_are_recorded` | `governing_revision`, `members[].revision` |
| `each_canonical_artifact_id_and_canonical_artifact_digest_is_recorded` | `members[].sources[]` |
| `each_profile_id_and_profile_digest_is_recorded` | `members[]`: `profile_ref`, `profile_digest`, `composition_profile_ref`, `composition_profile_digest` |
| `the_domain_consumer_binding_id_and_binding_digest_are_recorded` | `binding` (D2) |
| `each_governing_composition_contract_id_and_its_catalog_digest_are_recorded` | `contracts[]` |
| `the_projection_and_composition_engine_identity_and_version_are_recorded` | `generated_by` and the receipt's `producer_identity`; `members[].engines` |
| `digests_use_the_canonical_json_and_semantic_digest_conventions_of_l9_compiler_projection_engine_at_1` | `binding_conventions` of `receipt_convention.candidate.yaml`; `binding_digest_rule.candidate.yaml` |

## What this pack does not decide

- Whether binding-level composition should exist at all.
- The registration surfaces the admitted form would touch (`generic_compiler_manifest.yaml`,
  `canonical_sources.yaml`, `artifact_model.yaml`, the validator). An admission lane computes
  those with `discover_admission_subject.py`.
- Any producer or consumer implementation.
- The open coordinates of any binding.
- What an "explicit compatibility declaration" between two revisions is. The contract names
  one (`semantics/contracts.yaml:1388`) and no admitted artifact defines it. The result has a
  place to cite one.
- What "catalog digest" means in `semantics/contracts.yaml:1434`. No admitted ledger defines
  the term. The pack reads it as the source digest of `semantics/contracts.yaml` at the
  governing revision.

## Owner decisions

| # | Decision | If yes | If no |
|---|---|---|---|
| D1 | Admit a binding-level result form (item 1) | A producer may emit it and a consumer may verify it against one definition | Bindings stay verifiable per domain only; no consumer can activate one as a composed set |
| D2 | Binding digest = semantic digest of the binding record's canonical JSON (item 2) | Provenance can record the binding digest the contract requires; Cursor-Governance's existing pin already computes this value | The provenance requirement `the_domain_consumer_binding_id_and_binding_digest_are_recorded` stays unevaluable |
| D3 | Receipt result mapping (item 3): `compatible` to `pass`, `incompatible` to `invalid`, `unresolved` to `unknown` | The existing receipt carries the result with no new enum value and no change to `compiler_contract.yaml` | See the alternatives below |
| D4 | Successor engine contract `l9.compiler/composition-engine@2` (item 4) | `@1` stays registered and unchanged | The pipeline has no admitted home |
| D5 | Claim classes (item 5): alternative A (rule the requirement `unresolved` until a carrier is admitted) or B (admit a carrier now) | A: every evaluation with two or more members is `unresolved` on that one requirement until a carrier exists, so no binding reaches `compatible`. B: needs a claim-class vocabulary, which is new semantics | Undecided: the requirement cannot be evaluated either way |
| D6 | Which receipt `operation` a binding evaluation is, and which receipt field carries the binding | See the alternatives below | The evaluation has no admitted operation and its receipt cannot be written |

D3 in detail. The compatibility contract and the compiler contract name the same event
differently. An established authoritative conflict is `incompatible` in the first
(`semantics/contracts.yaml:1395`) and `invalid` in the second
(`semantics/compiler_contract.yaml:92`, `semantic_conflict: invalid`; every composition profile
declares `conflict_result: invalid`). The receipt takes its result semantics from the compiler
contract (`semantics/receipt_catalog.yaml:193`), so the pack maps `incompatible` to `invalid`.

- Alternative: `incompatible` to `fail`. This keeps a found incompatibility apart from a
  failure before any result. It needs a change to `failure_semantics` in
  `semantics/compiler_contract.yaml`, which today gives no composition failure the result
  `fail`.
- `unresolved` to `unknown` rests on `semantics/error_taxonomy.yaml:31-32`
  (`UNRESOLVED_SEMANTICS: UNKNOWN`) and L9-UNKNOWN-001. `failure_semantics` names `unknown`
  only for `validation_unknown` (line 95). The owner confirms that reading or adds an entry.
- A request that names an activation pair the binding does not declare is refused with
  `invalid`. `failure_semantics` has no class named for it.

D6 in detail. `semantics/compiler_contract.yaml:67-69` defines composition as combining
projections "under an explicit composition profile". A binding "is not a projection profile"
(`semantics/domain_consumer_bindings.yaml:25-26`) and no composition profile names a binding.
The candidate files write `operation: composition` as a placeholder. The alternatives:

- (a) Rule that the binding record stands where the definition says composition profile. This
  changes the `composition` definition in `compiler_contract.yaml`, and the receipt's `profile`
  field carries the binding ref and digest.
- (b) Admit one composition profile per binding, so the definition holds as written. This adds
  profiles to `composition_profiles.yaml` and a placement strategy that merges nothing to the
  engine contract.
- (c) Use the existing operation `resolution`, defined as establishing "a bounded semantic
  closure or explicit unresolved/incompatible/unsat/ambiguous result from pinned authoritative
  inputs without creating authority" (`semantics/compiler_contract.yaml:96-98`). No enum
  changes. Whether a binding evaluation is a resolution is the owner's reading.
- (d) Add a new operation value. This needs a successor of `l9.schema/compiler-receipt@1` and a
  change to `operations` in `compiler_contract.yaml`.

Under (b), (c) or (d) the receipt may also need a `binding` field, which is a successor of the
receipt schema.

D5 is the decision that determines whether any binding can reach `compatible` under v1. It is
not pre-decided here.

## Next step if accepted

An admission lane takes the accepted items through
`.claude/skills/l9-projection-admission/` (discover, register, release candidate, owner
decision). Producer work in `l9-semantic-compiler-engine` starts only against an admitted or
pinned-candidate form.
