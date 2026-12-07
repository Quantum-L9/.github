# REQ-SEM census: U-05 (owner-defined verifiable satisfaction criteria) and U-06 (governed semantic equivalence)

Status: **census only (REQ-SEM workstream A, steps 1-5), read-only.** It authors no successor, changes no file under `semantics/` and admits nothing. It is input to the Foundation CTO's review before step 6 (workstream B).

Summary:
- `requirement_model@1` (`l9.requirement-model/global@1`, digest `7865723e…`) has never been revised since v3.5.0. Its material closure is three contracts plus their invariants (§2a), with a wide inbound blast radius (§2b, §6).
- U-05 and U-06 are partly expressed already. Missing evidence is never false/UNSAT/incompatible (L9-UNKNOWN-001; `resolution_model.yaml:26`), silent conflict reconciliation is forbidden, equivalence must be declared (L9-COMPAT-001), and satisfaction grants no authority. These are **covered, not residual**.
- Residuals: U-05 R5-1..R5-7 (criterion reference, criterion identity, bindings, typed evidence obligations, satisfaction record, requirement-level outcome binding, applicability), R5-8 (design constraint), R5-9 (Cog-owned). U-06 R6-1..R6-6 (unconditional canonicalization, no declaration record, singular origin, undefined same-identity conflict, max-hardness merge, subsumption merge). Each has a counterexample in §4 and an owner in §5.
- `contracts.yaml:428-457` (revision-and-supersession@1; `in_place_rewrite_of_admitted_semantic_content` at `:451`) and the frozen catalog at `scripts/validate-semantics.py:15383` mean the route is additive: no in-place edit of `requirement_model@1` or `requirement-resolution@1`.
All citations are `path:line` on `Quantum-L9/.github` `origin/main` at the sha below unless they say otherwise.
Legend: **[V]** verified by reading the cited lines. **[I]** inference from the cited lines. **UNKNOWN** means not determined.

## 1. Admitted coordinates

| Item | Value | Basis |
|---|---|---|
| `origin/main` sha | `aa10386465ed4945be11b1ce4c37678c8219fd39` (2026-12-06 22:29:52 +0000, "docs(candidates): scu-2026-12 F6 …" #314) | [V] `git rev-parse origin/main` after `git fetch` |
| Latest **admitted** release | **v3.47.0**, admitted by **ADR-044** (owner decision 2026-12-03) | [V] `docs/semantic-foundation/v3.47.0/README.md:2` ("ADMITTED ADDITIVE SUCCESSOR (ADR-044, 2026-12-03)"); `docs/adr/ADR-044-admission-of-v3.47.0-stage-provider-bindings-v2.md:3`; index `docs/adr/README.md:67` |
| v3.48.0 | Candidate, **not admitted**. An operator decision to admit it exists (2026-12-06), but no admission record is written. | [V] `docs/semantic-foundation/v3.48.0/README.md:2` ("ADDITIVE SUCCESSOR CANDIDATE (not admitted)"); `docs/semantic-foundation/v3.48.0/MANIFEST.md:134`; `docs/semantic-foundation/v3.49.0/MANIFEST.md:152` ("The operator decided on 2026-12-06 to admit v3.48.0; its admission record is … not written or implied here"); no ADR-045 in `docs/adr/` |
| v3.49.0 | Candidate, not admitted, and cannot be admitted before v3.48.0 | [V] `docs/semantic-foundation/v3.49.0/README.md:2`; `docs/semantic-foundation/v3.49.0/RELEASE_VALIDATION.md:15`; `docs/semantic-foundation/v3.49.0/MANIFEST.md:153` |
| `requirement_model.yaml` digest | `7865723e78b7f02817db9d5f54aedb1350cb08b45d42759c8bdafeba1320c7c2`. It is identical in every release from v3.5.0 through v3.49.0, so it has never been revised. | [V] `docs/semantic-foundation/v3.47.0/HASHES.sha256:135`, `v3.5.0/HASHES.sha256:53`, `v3.49.0/HASHES.sha256:136` |

Caveat [I]: `main` already carries the v3.48.0/v3.49.0 candidate trees, because candidates are merged before admission (ADR-044 records the same pattern at `docs/adr/ADR-044-…md` "Subject" table). Read "on origin/main" as "admitted v3.47.0 plus the v3.48/v3.49 candidate deltas". None of the requirement or resolution files changed in those deltas: the digest of `requirement_model.yaml` is unchanged. I did not diff the other files' digests across v3.47→v3.49 (**UNKNOWN** for files other than `requirement_model.yaml`).

## 2. Material dependency closure of `requirement_model.yaml` (`l9.requirement-model/global@1`)

### 2a. What it references (outbound) [V]

| Reference | Where |
|---|---|
| `l9.contract/requirement-resolution@1` | `semantics/requirement_model.yaml:13` → defined at `semantics/contracts.yaml:678-714` |
| `l9.contract/hard-constraint@1` | `requirement_model.yaml:14` → `contracts.yaml:333-360` |
| `l9.contract/unknown-and-degradation@1` | `requirement_model.yaml:15` → `contracts.yaml:292-332` |
| Transitive invariants of those contracts | requirement-resolution: L9-UNKNOWN-001, L9-HARD-001, L9-PROV-001, L9-COORD-001, L9-COMPAT-001, L9-VALIDATION-001 (`contracts.yaml:683-689`). hard-constraint: L9-HARD-001, L9-UNKNOWN-001 (`contracts.yaml:339-341`). unknown-and-degradation: L9-UNKNOWN-001, L9-DEGRADE-001, L9-COMPAT-001, L9-AUTH-001 (`contracts.yaml:299-303`). Defined at `semantics/invariants.yaml:84-134,157-164`. |

There are no other outbound references. The file has no `derivation` block and no digest pins (`requirement_model.yaml:1-75`).

### 2b. What references it (inbound), by mechanism [V]

**Registration and catalog listing**
- `semantics/canonical_sources.yaml:135-140`: `l9.source/requirement-model@1`, path `semantics/requirement_model.yaml`, `projection_allowed: true`, `derivation_allowed: true`.
- `semantics/generic_compiler_manifest.yaml:33`: listed in `requires.semantic_catalogs`. `resolution_model.yaml` is listed at `:34`.
- `semantics/projection_profiles.yaml:117-118`: source-class map `requirement_model: canonical_artifact: requirement_model.yaml`. `resolution_model` is mapped at `:119-120`.
- `compiler_contract.yaml`: **no direct reference**. A grep for `requirement` in `semantics/compiler_contract.yaml` found only `:55` (generic "satisfying declared constraints"). Its generic staleness rule `:79-85` (`current_source_digest != artifact_source_digest → stale`) applies to every source.

**Compilation pipeline (by class name `requirement_model`)**
- `semantics/compilation_profiles.yaml:96-114`: stage `requirement_resolution` (ordinal 4) of `l9.compilation/product-build@1` (`:27`). It consumes `requirement_model` (`:103`), produces `requirement_ir` (`:111`) and validates with `solver_ref: requirement-closure-validator/v1` (`:114`). `requirement_ir` is then consumed by `semantic_resolution` (`:118`), `product_contracts` (`:151`), `architecture` (`:200`) and `product_manifest` (`:295`).
- `semantics/vocabulary.yaml:1711-1730`: mirror stage declaration (`consumes … requirement_model` `:1719`).
- `semantics/semantic_dependency_model.yaml:64-75`: `requirement_closure.depends_on` includes `requirement_model` (`:74`), with `change_effect: semantic_resolution_stale` (`:75`). `capability_closure` (`:76-82`) and `architecture_resolution` (`:83-90`) depend on `requirement_closure`.
- `semantics/ir_catalog.yaml:71-73`: `l9.requirement-ir/v1`, "Typed requirement closure with hardness, provenance, and satisfaction semantics". Transitions run `product-topology-ir → requirement-ir` (`:174-178`), `requirement-ir → capability-closure-ir` (`:179-183`), and `requirement-ir` is a required input to `product-manifest-ir` (`:205-216`).
- `semantics/solver_catalog.yaml:145-156`: `requirement-closure-validator/v1`, class `satisfiability`, handles `requirement_ir` and `requirement_closure`.
- `semantics/compiler_passes.yaml:32-45`: `l9.pass/resolve@1` consumes `typed_requirements` and `canonical_resolution_model`.
- `semantics/artifact_model.yaml:125`: product_manifest `required: resolved_requirement_closure`.

**Projection profiles that select `requirement_model.yaml`** (`sources.requirement_model`, `semantics/projection_profiles.yaml`)

| Profile | Lines | Selectors |
|---|---|---|
| `l9.projection/semantic-compiler-core@1` (consumer `l9-semantic-compiler`, `:234-236`) | `:324-329` | global_rules, requirement_classes, requirement_entry_contract, closure_rules |
| `l9.projection/stage-requirement-resolution@1` (stage, `:1256-1286`) | `:1264-1269` | same four. It also selects `$.contracts[?(@.id=="l9.contract/requirement-resolution@1")]` (`:1277`). Output `l9.projection.stage.requirement-resolution/v1` (`:1286`). |
| `l9.projection/architecture-intelligence@1` (`:1626`) | `:1746-1752` | adds `$.governed_by` (`:1748`). It is the only profile that projects `governed_by`. |
| `l9.projection/architecture-break-test@1` (`:2250`) | `:2275-2280` | four |
| `l9.projection/hard-constraint-context@1` (`:2617`) | `:2636-2641` | four |
| `l9.projection/contracts-conformance@1` (`:3284`) | `:3298-3303` | four |
| `l9.projection/contracts-conformance@2` (`:3463`) | `:3477-3482` | four |

Near-miss, not a reference: `$.requirement_model` at `projection_profiles.yaml:286, 785, 938, 988, 1860` sits under `sources.capabilities`. It selects the `requirement_model` key **inside `capabilities.yaml:105-120`** (capability `requires` shape), not `requirement_model.yaml`. [V]

**Composition profiles composing those projections** (`semantics/composition_profiles.yaml`)
- `l9.compose/architecture-intelligence@1` `:62-78` (composes `:70`)
- `l9.compose/architecture-break-test@1` `:139-152` (`:144`)
- `l9.compose/hard-constraint-context@1` `:223-236` (`:228`)
- `l9.compose/contracts-conformance@1` `:411-417`
- `l9.compose/contracts-conformance@2` `:463-469`

The stage profiles compose through the generic `l9.compose/stage-context@1` (`:29-47`) [I: generic stage composition. There is no profile-specific `composes` pin.]

**Payload schemas that type `requirement_model` content** [V]. Each declares `source_ref: l9.source/requirement-model@1`. `global_rules` keys are typed `const: true`, `requirement_entry_contract.{required,optional,hardness_domain}` and `closure_rules` are typed `string_list` (e.g. `hard_constraint_context_projection.schema.yaml:146-189,307-321`). There is no `additionalProperties` key in the inspected schemas.
- `semantics/hard_constraint_context_projection.schema.yaml:40-42` (authority_revision pin `:20` = `290bcd9…`); `…_composition.schema.yaml:40-42,52,162` (pin `:20`)
- `semantics/architecture_break_test_projection.schema.yaml:40-42` (pin `:20`); `…_composition.schema.yaml:40-42,56,178`
- `semantics/architecture_intelligence_projection.schema.yaml:245`; `…_composition.schema.yaml:24,92,361,394`
- `semantics/domain_contracts_conformance_projection.schema.yaml:56-57`; `_projection_v2.schema.yaml:56-57`; `_composition.schema.yaml:56-57`; `_composition_v2.schema.yaml:56-57`

**Domain and consumer bindings (through contracts-conformance and architecture-intelligence)**
- `semantics/domain_projection_model.yaml:205-208`: `l9.domain/contracts-conformance@1` → `contracts-conformance@1` and `compose/contracts-conformance@1`. Also referenced at `:77,168,193`.
- `semantics/domain_consumer_bindings.yaml`: manus@1 `:76,88`; gar@1 `:101,112` (predecessor `architecture-intelligence@1`),`:117`; strategic-planner@1 `:133,150` (conditional); cursor@1 `:167,179`; coding-agent@1 `:199,214`; simple-plan@1 `:231,251` (conditional); claude-code@1 `:259,275`; claude-code@2 `:288,302`.

**Validator and docs**
- `scripts/validate-semantics.py:15364-15396`: `DOMAIN_V1_CONTRACT_CATALOG` frozenset includes `l9.contract/requirement-resolution@1` (`:15383`). `DOMAIN_SUCCESSORS = {"contracts-conformance": (2,)}` (`:15360`). The script contains no reference to `requirement_model` by name (grep).
- `AGENTS.md:78-79`; `docs/adr/ADR-002-…md:12`; `docs/adr/ADR-004-requirement-resolution-algebra.md:6-11`; `docs/adr/ADR-015-strategic-plan-semantic-model.md:14,25`; `docs/PROJECTION_PUBLICATION.md:61` (architecture-intelligence → Cursor-Governance bundle).
- Non-admitted candidate grammars: `docs/candidates/schema-grammar-architecture-intelligence/grammars/requirement_model.yaml`, `docs/candidates/schema-grammar-domain-contracts-conformance/grammars/requirement_model.yaml`, `docs/candidates/auditor-execution-v1/schema-grammar-domain-contracts-conformance-v2/grammars/requirement_model.yaml` (paths verified by `git ls-tree`; contents not read).

**Transitive through `contracts.yaml` (profiles carrying `requirement-resolution@1` inside whole-catalog contract selections)** [V selector, I membership]: `gar-architecture-observer@1` `:191-195`; `conformance-system@1` `:409-412`; `cursor-governance-operating-plane@1` `:486-493`; `@2` `:602-612`; `stage-global-baseline@1` `:740` (scope==global); `stage-project-contracts@1` `:778`; `stage-laws@1` `:822`; `stage-ports@1` `:984`; `architecture-intelligence@1` `:1735-1744`; `contracts-conformance@1` `:3347`; `@2` `:3527`.

## 3. Per-file inventory of what already expresses U-05 / U-06 obligations [V]

### `semantics/requirement_model.yaml`
- Typed requirements, provenance, non-compensation, explicit unresolved, no authority: `global_rules` `:17-23` (`requirements_are_typed`, `requirements_preserve_source_provenance`, `hard_requirements_are_non_compensable`, `preferences_do_not_satisfy_hard_requirements`, `unresolved_requirements_remain_explicit`, `resolution_does_not_create_authority`, `provider_capability_is_not_semantic_requirement_ownership`).
- `requirement_entry_contract` `:54-70`: required `id, class, source_ref, hardness, satisfaction_semantics` (`:56-60`); optional `owner, scope, depends_on, conflicts_with, evidence_requirement, priority` (`:62-67`); `hardness_domain: [hard, soft]` (`:68-70`).
  - **U-05 near-miss:** `satisfaction_semantics` is required but is only a key name. No type, grammar, criterion reference, revision or owner is declared anywhere. `evidence_requirement` is optional and untyped. `owner` is optional and names the requirement owner, not a criterion owner.
- `closure_rules` `:72-75`:
  - **U-06 near-miss:** `duplicate_semantic_requirements_may_be_canonicalized_without_losing_provenance` (`:73`) is a permission. It states no condition (proof, authority, representation contract, verification basis) and does not define "duplicate".
  - `conflicting_hard_requirements_produce_explicit_conflict_or_unsat` (`:74`).
  - `transitive_requirements_are_preserved` (`:72`).

### `semantics/resolution_model.yaml`
- `result_domain` `:23-30`: `resolved` (`:24`, includes "an explicitly admitted equivalent set"), `unresolved` ("Required information, authority, evidence, or semantic definition is insufficient", `:26`), `incompatible`, `unsat`, `ambiguous` ("not silently collapsed", `:29`).
- `global_rules` `:17-22`: `resolution_is_evidence_bound`, `unknown_is_not_resolved`, `ambiguity_is_not_silently_collapsed`, `incompatibility_is_not_optimization_failure`.
- `resolution_record` `:31-45`: required `subject_ref, inputs, result, evidence_refs, provenance, coordinates`; optional `selected, rejected, unresolved_refs, conflict_refs, compatibility_refs, optimization_receipt_ref`.
- U-05 relevance: missing evidence maps to `unresolved`, never to `unsat`/`incompatible`. There is no establish/refute pair: the domain decides *resolution*, not *satisfaction*.

### `semantics/contracts.yaml` (the nine reused contracts)
- **requirement-resolution@1** `:678-714`: requires `typed_requirement_identity, source_ref, hardness, satisfaction_semantics, governing_coordinates` (`:694-699`). Forbids `unknown_requirement_treated_as_satisfied` (`:709`) and `requirement_invented_without_governing_source` (`:708`). Outcomes are resolved/unresolved/unsat/ambiguous (`:710-714`), with no `incompatible`.
- **hard-constraint@1** `:333-360`: `unresolved_hard_constraints_remain_unresolved` (`:348`). Outcomes `admissible/inadmissible/unresolved` (`:357-360`).
- **evidence-and-receipt@1** `:214-253`: requires `exact_subject_identity`, `governing_subject_coordinates_when_material`, `evidence_or_criteria_sufficient_for_independent_verification` (`:233-238`). Guarantees `receipt_or_evidence_confers_no_semantic_or_execution_authority` (`:242`). Forbids `evidence_as_authorization` (`:247`). Outcomes `attested/unverified/invalid_binding` (`:250-253`).
- **assurance-and-verification@1** `:254-291`: requires `evidence_requirements_for_that_claim_class_are_known` and `current_independently_verifiable_evidence_for_every_required_condition` (`:273-276`). Outcomes **`supported` / `unsupported` ("evidence proves the claim is not satisfied") / `unverified` ("missing stale or unverifiable")** (`:288-291`). This is the closest existing establish/refute/insufficient triple, but it is scoped to *claims*.
- **validation-and-correctness@1** `:495-541`: `correctness_criteria_independent_of_candidate_and_production_path` (`:517`). Requires every applicable required criterion to be evaluated (`:525-527`). Outcomes `satisfied/rejected/unresolved` (`:538-541`).
- **unknown-and-degradation@1** `:292-332`: `conflicting_semantics_remain_explicit_until_resolved_by_applicable_authoritative_rule_or_decision` (`:313`). Forbids `silent_conflict_reconciliation` (`:325`) and `coercing_unknown_to_success_failure_validity_or_authorization` (`:324`).
- **provenance-and-coordinate@1** `:361-391`: currentness outcomes `current/non_current/unresolved` (`:388-391`).
- **semantic-identity-and-compatibility@1** `:392-427`: `compatibility_is_decided_by_the_applicable_declared_type_or_contract` (`:417`). Forbids `inferring_equivalence_from_shape_or_similarity` (`:420`) and `inferring_compatibility_from_successful_execution` (`:421`). Applies to `representations … semantic_types, contract_versions` (`:404-411`) and **not explicitly to requirements**.
- **capability-state@1** `:542-575`: keeps declaration, admission, availability, authorization and invocability distinct. Relevant only to "satisfaction grants no authority" by analogy.
- Other near-misses for U-06:
  - `l9.contract/domain-composition-compatibility@1` `:1366-1410`: `an_identity_bearing_record_selected_by_two_members_is_canonically_equivalent_and_has_one_owner` (`:1389`). Forbids `silent_precedence_between_members` (`:1400`), `reconciliation_of_conflicting_identity_bearing_records` (`:1401`) and `assumed_equivalence_of_different_revisions` (`:1402`). Scoped to domain projection sets (`:1381-1385`).
  - `admission-and-promotion@1` forbids `treating_derivation_or_validation_as_automatic_canonicalization` (`:176`); `derived-artifact@1` forbids `implicit_canonicalization` (`:206`).
  - `l9.contract/independent-audit@1` (`:1454-1520`): an audit criterion is executable, and the producer may not weaken it (`:1489,1498,1511`). It is audit-scoped.

### `semantics/invariants.yaml`
- L9-IDENTITY-001 `:121-127`; **L9-COMPAT-001 `:128-134`** ("Semantic equivalence and compatibility must be declared by the applicable type or contract"); L9-PROV-001 `:107-113`; L9-COORD-001 `:114-120`; L9-UNKNOWN-001 `:84-92` ("authority does not manufacture missing evidence"); L9-EVIDENCE-001 `:68-74`; L9-ASSURANCE-001 `:75-83`; L9-CORRECTNESS-001 `:165-172`; L9-VALIDATION-001 `:157-164`; L9-OWNER-001 `:25-32`; L9-HARD-001 `:93-99`.

### `semantics/capabilities.yaml`
- Its own `requirement_model` key `:105-120` covers capability `requires` shape and `unknown_requirement_rule` (`:118-120`, "must not be coerced to satisfied"). It says nothing on satisfaction criteria or equivalence.

### `semantics/capability_resolution.yaml`
- Takes `requirement_closure` as input (`:20`). Rules `missing_capability_semantics_remain_unresolved` and `closure_preserves_all_source_coordinates` (`:36-37`). Nothing on criteria or equivalence.

### `semantics/conformance_model.yaml`
- `ownership_boundary` `:15-22`: l9-conformance owns fixture identity and admission, profile resolution, executable conformance and conformance receipts.
- `system_under_test_must_not_define_expected_result` (`:28`); `unresolved_semantics_do_not_compile_to_false_conformance` (`:29`).
- `conformance_requirement_shape` `:37-47`: required `id, subject_class, governing_refs, observable_semantics, verification_class`; optional `profile_hint, binding_constraints, evidence_requirements`. This is the closest typed "criterion-like" shape, but it describes proof obligations for conformance, not the satisfaction of a requirement.
- `semantics/conformance_ir.schema.yaml` `verdicts` `:38-42` (`pass, fail, error, unresolved`; error and unresolved are never pass). `evidence_requirements: [semantic_ref]` (`:161-164`).

### `semantics/receipt_catalog.yaml`
- Kernel `:52-108` requires `exact_subject_ref, claim, governing_coordinates, observation_or_outcome, verification_basis` (`:53-62`) and states `grants_semantic_authority: false` (`:93`).
- `currentness` `:96-101`; relation `current_for` `:271-275`.
- `specialization_contract` `:110-123`.
- Families: validation `:126-149`, compilation `:151-…`, conformance `:…-197`, admission `:199-219`, distribution `:221-240`, reconciliation `:242-260`. There is **no satisfaction or requirement-evaluation family**.

### `semantics/ir_catalog.yaml`, `solver_catalog.yaml`, `compilation_profiles.yaml`
- `l9.requirement-ir/v1` is declared by purpose only (`ir_catalog.yaml:71-73`) and has **no registered payload schema** (no `requirement_ir*.schema.yaml` in `semantics/`; [V] via `git ls-tree`).
- `requirement-closure-validator/v1` (`solver_catalog.yaml:145-156`) checks closure satisfiability, not satisfaction against evidence. `verification_requirements` include `unknown_is_not_pass` (`:215`).
- `compilation_profiles.yaml:96-114` as above.

### `semantics/vocabulary.yaml`
- `requirement` `:966-969` ("explicit source, hardness, and satisfaction semantics"); `requirement_closure` `:970-973` ("after dependency expansion **and canonicalization**").
- `semantic_equivalence` `:875-880` ("two representations preserve the same required semantics"); `semantic_preservation` `:881-886`.
- `hard_constraint` `:644-652`; `objective` `:653-662`.
- `semantic_law_ir.common_operators` includes `equivalent` (`:151-160`). This is the generic law operator set and is a risk for "no generic expression language" [I].

### `semantics/identity_model.yaml`
- Actor and surface identity dimensions. `identity_assertion.rules` includes `material_evidence_change_invalidates_currentness` (`:132`). It has no requirement-identity semantics. The relevant identity law is L9-IDENTITY-001 in `invariants.yaml`.

### `semantics/composition_profiles.yaml`, `projection_profiles.yaml`
- `merge_strategy.semantic_identity_collision: require_equivalence` and `duplicate_source: conflict` on every profile (e.g. `composition_profiles.yaml:39,58,74-75`, … `:515-516`). `scalar_collision: conflict`, `conflict_result: invalid` (`:38-40`). These are projection-composition scoped.
- `criterion_language` blocks exist only for provenance constraints (`composition_profiles.yaml:16-27`, `l9.provenance-constraint` v1) and forbidden constraints (`projection_profiles.yaml:3759-3826`, rule `:3888`). They are closed, profile-scoped criteria, not requirement satisfaction criteria.

### `semantics/canonical_sources.yaml`
- Registration only (`:135-146`). It has no criterion or equivalence keys.

### `semantics/semantic_dependency_model.yaml`, `compiler_contract.yaml`
- Currentness and staleness exist generically: receipt `material_subject_or_coordinate_change_effect: non_current_unless_compatibility_preserves_applicability` (`semantic_dependency_model.yaml:45-51`); `compiler_contract.yaml:79-85,96-98`.

### Consumers and schemas
- `product_topology.schema.yaml:128-137`: `requirements` fields `hard_constraints`, `soft_objectives`, `operational_requirements`, `security_requirements` (`semantic_ref_or_inline_constraint_list`) and `conformance_requirements` (`semantic_ref_list`). The inline constraint form is untyped here [V lines; I semantics].
- `product_manifest.schema.yaml:67-68` (`requirements: type: object`); `resolved_manifest_gate` `hard_requirements_resolved` (`:169`).
- `implementation_ir.schema.yaml:214-220`: `satisfied_by` (port dependency satisfaction, not requirement criteria).

## 4. Residuals: what cannot be expressed today

An item counts as residual only after the near-misses named for it were checked.

### U-05

**R5-1. No typed satisfaction-criterion reference.**
Counterexample: requirement `REQ-A` ("the audit event is durable before acknowledgement"), owner O. Its owner declares criterion `crit/durable-ack@3`, and `@2` is still in use elsewhere. `satisfaction_semantics` (`requirement_model.yaml:60`; `contracts.yaml:698`) can only carry an untyped value. Nothing can state "applicable criterion = `crit/durable-ack`, revision 3, owner O", and nothing can tell a consumer that `@2` is not the applicable revision.
Near-misses checked:
- `conformance_requirement_shape.governing_refs` (`conformance_model.yaml:37-47`) is a conformance proof obligation, not a requirement's satisfaction criterion.
- `correctness_criteria_independent_of_candidate…` (`contracts.yaml:517`) is a validation obligation and has no binding shape.
- The `criterion_language` blocks (`composition_profiles.yaml:16`; `projection_profiles.yaml:3759`) are profile-local, closed vocabularies.

**R5-2. No criterion identity, revision or owner as a semantic object.**
No ledger defines a criterion record (id, revision, owner, successor). A grep for `criterion` across `semantics/*.yaml` finds only the profile-local blocks above and audit criteria (`contracts.yaml:1454-1520`).
Counterexample: two owners each publish `latency-p99`. Nothing gives each criterion its own owner or identity.
`L9-OWNER-001` (`invariants.yaml:25-32`) requires one owner per concept, but no criterion concept exists for it to apply to.

**R5-3. No typed subject and parameter bindings.**
Counterexample: one criterion `crit/p99-latency@1(threshold)`, bound to subject `svc-A` with threshold 5s and to `svc-B` with threshold 2s. `requirement_entry_contract` has only optional `scope` (`requirement_model.yaml:63`).
Near-miss: `resolution_record.subject_ref` (`resolution_model.yaml:33`) binds a resolution subject, not criterion parameters. Parameter typing is absent everywhere.

**R5-4. Evidence obligations are untyped.**
`evidence_requirement` (`requirement_model.yaml:66`) is an optional bare key. `conformance_ir.schema.yaml:161-164` allows only a list of `semantic_ref`. Nothing can declare "requires observation class X from a producer independent of the subject, bound to digest D, no older than its coordinates".
Near-misses:
- `assurance-and-verification@1` requires the evidence requirements to be *known* (`contracts.yaml:275`) but provides no carrier for them.
- The receipt kernel `verification_basis` (`receipt_catalog.yaml:60,82-85`) is per-receipt, not a per-criterion obligation.

**R5-5. No satisfaction record binding requirement, criterion, bindings and verified observations.**
No receipt family or IR binds all of: the authoritative requirement, the criterion@revision and owner, the subject and parameter bindings, the obligations met, and the receipts establishing them.
- The kernel (`receipt_catalog.yaml:52-108`) and `specialization_contract` (`:110-123`) would *permit* a family, but none is registered (families `:125-260`).
- `l9.requirement-ir/v1` has no schema (`ir_catalog.yaml:71-73`).
Counterexample: proving that `REQ-A` is satisfied for `svc-A`@sha S. The validation receipt (`receipt_catalog.yaml:126-149`) binds a candidate and a ruleset but has no requirement or criterion field.

**R5-6. No requirement-level establish / refute / insufficient domain.**
Existing domains:
- `resolution_model` resolved/unresolved/incompatible/unsat/ambiguous (`:23-30`) decides resolution.
- `requirement-resolution@1` has no `incompatible` and no refute (`contracts.yaml:710-714`).
- `assurance-and-verification@1` supported/unsupported/unverified (`:288-291`) is the right shape, but scoped to *claims*.
- `validation-and-correctness@1` satisfied/rejected/unresolved (`:538-541`) is scoped to *candidates against criteria*.
- `error_taxonomy.yaml:12-17` validation domain is PASS/FAIL/UNSAT/INVALID/UNKNOWN.

Nothing binds requirement satisfaction to one of these. So "evidence refutes `REQ-A` for `svc-A`" has no designated outcome distinct from closure-level `unsat` (`resolution_model.yaml:28`, "hard requirements admit no satisfying resolution").

*Covered, not residual:* "missing evidence is never false, UNSAT or incompatible" is already law: `L9-UNKNOWN-001` (`invariants.yaml:84-92`), `resolution_model.yaml:26`, `contracts.yaml:281,287,348,709`, `solver_catalog.yaml:215`. Only the mapping onto a satisfaction outcome is missing.

**R5-7. No criterion applicability conditions.**
Counterexample: criterion `crit/geo-redundant@1` applies only to products of kind `service` deployed in more than one region. No key states when a criterion applies.
Near-misses: `contracts.yaml:1236,1290,1357` use `applicability:` blocks, but in `strategic-value-assessment@1`, `strategic-interaction-assessment@1` and `strategic-value-interaction-composition@1` [V]. `product-kind@1` has `kind_constrains_applicability…` (`contracts.yaml:912`), which is product-kind scoped.

*Covered:* currentness and compatibility exist generically in `provenance-and-coordinate@1` (`contracts.yaml:361-391`), receipt `currentness` (`receipt_catalog.yaml:96-101`) and `semantic-identity-and-compatibility@1`. Binding them *per criterion* is part of R5-5.

**R5-8. "No generic expression language" is not stated.**
No rule forbids encoding criteria in a general expression language, and `semantic_law_ir.common_operators` (`vocabulary.yaml:151-160`) is an available generic operator set [I: risk, not a gap in meaning]. This is listed as a design constraint to carry, not a semantic residual.

*Covered:* "satisfaction grants no authority" follows from `resolution_does_not_create_authority` (`requirement_model.yaml:22`), `L9-EVIDENCE-001`, `contracts.yaml:242,247` and `conformance_evidence_does_not_grant_authority` (`conformance_model.yaml:30`). No explicit "satisfaction" wording exists; a successor may restate it [I].

**R5-9. Mission-relative evaluation, coverage relation, residual demand and demand currentness.**
These have no semantics in `.github`: grep for `coverage relation|residual demand|demand currentness|\bcog\b` in `semantics/` returned nothing. Cog is `l9.cognitive-runtime` (compiler evidence, §7); `l9-cognitive-runtime` is registered at `repository_registry.yaml:243-249`. Per the operator's ownership table these belong to Cog and stay out of `.github` scope.

### U-06

**R6-1. Canonicalization is permitted without conditions.**
`closure_rules: duplicate_semantic_requirements_may_be_canonicalized_without_losing_provenance` (`requirement_model.yaml:73`) and `requirement_closure … canonicalization` (`vocabulary.yaml:970-973`) state no condition for proof, applicable semantic authority, representation contract or verification basis. "Duplicate" is undefined.
Counterexample: `R1` "p99 ≤ 5 s" (source S1, owner O1) and `R2` "p99 ≤ 5000 ms" (source S2, owner O2). Under rule `:73` a resolver may merge them, and no record says who declared them equivalent or on what basis.
Near-misses that constrain but do not bind the rule:
- `L9-COMPAT-001` (`invariants.yaml:128-134`).
- `inferring_equivalence_from_shape_or_similarity` is forbidden (`contracts.yaml:420`), but that contract's `applies_to` (`:404-411`) does not name requirements.
- `resolution_model.yaml:24` speaks of an "explicitly admitted equivalent set", but no admission shape exists for it.

**R6-2. No requirement representation contract or equivalence declaration record.**
No ledger defines an owner-declared representation contract for requirements, or a declaration record (declarer, contract@rev, scope, verification basis).
`vocabulary.yaml:875-880` defines `semantic_equivalence` only as a term. The `require_equivalence` collision rule (`composition_profiles.yaml:39` …) applies to projection composition and decides nothing about requirements.

**R6-3. Origins cannot be represented as a set.**
`source_ref` is a single required key (`requirement_model.yaml:58`). Payload schemas type only key names (`hard_constraint_context_projection.schema.yaml:307-319`).
Counterexample: a canonical `R*` must list both S1 and S2. "without_losing_provenance" (`:73`) says this must be possible, but the entry contract gives no plural carrier. Cardinality of `source_ref` is **UNKNOWN**: it is not typed anywhere I found.

**R6-4. Same-identity conflict is not distinguished from hard-hard conflict.**
`:74` covers conflicting *hard requirements* (output: conflict or unsat). Two assertions of the **same** requirement id with different content (S1: `REQ-A` hard; S2: `REQ-A` soft, or a different `satisfaction_semantics`) are not addressed.
- `unknown-and-degradation@1` forbids `silent_conflict_reconciliation` generally (`contracts.yaml:313,318,325`), which already outlaws first/last-wins [V, generic].
- `resolution_record.conflict_refs` exists (`resolution_model.yaml:43`).
- The identity-collision rules are scoped to domain composition (`contracts.yaml:1389,1400-1401`).
Residual: requirement identity is undefined (does `id` alone, or `id` + owner + source, constitute identity?), and there is no requirement-closure-specific "report, never resolve" rule.

**R6-5. Max-hardness merge is not forbidden.**
No rule prevents canonicalizing `R`(soft, S1) and `R`(hard, S2) into one `R`(hard) and recording both origins.
- `hard_requirements_are_non_compensable` (`requirement_model.yaml:19`) and `hard-constraint@1` (`contracts.yaml:353-356`) forbid soft overriding hard, but they do not forbid promoting soft to hard by merge.
- `preferences_do_not_satisfy_hard_requirements` (`:20`) is unrelated.

**R6-6. Subsumption or implication is not excluded from canonicalization.**
Nothing limits canonicalization to proven equivalence. Example: canonicalizing "p99 ≤ 5 s" into "p99 ≤ 2 s" because the latter implies the former. `vocabulary.yaml:155` (`equivalent`) and `:154` (`imply`) are law operators with no requirement scope.

## 5. Owner of each residual (per the operator's table)

| Residual | .github (generic semantics, binding, equivalence constraints, grammars) | Requirement semantic owner | Compiler | Cog | Independent conformance |
|---|---|---|---|---|---|
| R5-1 criterion ref | grammar of the ref and its binding into the requirement entry | which criterion applies to its requirement | carry the ref through `requirement-ir` (lowering, provenance) | — | — |
| R5-2 criterion identity/revision/owner | generic criterion record grammar and successor rules (reusing L9-REVISION-001, L9-OWNER-001) | the criterion's meaning and revisions | — | — | — |
| R5-3 subject/parameter bindings | typed binding grammar | the parameter values for each subject | normalization of bindings | — | — |
| R5-4 evidence obligations | obligation grammar (reusing evidence-and-receipt@1, assurance-and-verification@1) | which obligations a criterion imposes | preserve obligations in lowering | — | executable verification and expected results |
| R5-5 satisfaction record | record or receipt-family semantics (kernel specialization) | — | provenance and dependency preservation | produces mission-relative evaluations | supplies the conformance receipts it references |
| R5-6 establish/refute/insufficient | outcome-domain binding and its separation from `unsat`/`incompatible` | — | — | mission-relative evaluation | verdicts (`conformance_ir` pass/fail/error/unresolved) |
| R5-7 applicability | applicability condition grammar | the applicability conditions of its criteria | — | demand currentness | — |
| R5-8 no generic expression language | global prohibition | — | must not introduce one in realization | — | — |
| R5-9 coverage, residual demand | none (out of `.github` scope) [I] | — | — | **owner** | — |
| R6-1 conditional canonicalization | equivalence constraints (successor to `closure_rules:73`) | — | performs canonicalization only under the constraint | — | — |
| R6-2 representation contract / declaration | grammar of both | legitimate equivalence declarations and the representation contract | — | — | verification basis, where executable [I] |
| R6-3 plural origins | entry-contract carrier | — | origin preservation | — | — |
| R6-4 same-identity conflict | requirement identity definition plus a report-never-resolve rule | — | conflict reporting in `resolution_record.conflict_refs` | — | — |
| R6-5 no max-hardness merge | prohibition | — | must not implement it | — | — |
| R6-6 no subsumption merge | prohibition / scope of equivalence | may declare equivalence, not implication-as-equivalence | — | — | — |

## 6. Blast radius: current consumers [V lines; I effects]

**Of `requirement_model.yaml` / `l9.source/requirement-model@1`:** every inbound item in §2b.
- Producible profiles: `semantic-compiler-core@1`, `stage-requirement-resolution@1`, `architecture-intelligence@1`, `architecture-break-test@1`, `hard-constraint-context@1`, `contracts-conformance@1` (non-producible after v3.46.0 per `ADR-043:56`, still admitted), `contracts-conformance@2`.
- Their compositions (§2b) and the 12 payload schemas listed there.
- The compilation stage `requirement_resolution` and its downstream stages (`compilation_profiles.yaml:96-302`); `semantic_dependency_model.yaml:64-90`; `ir_catalog.yaml:71-216`; `solver_catalog.yaml:145-156`; `artifact_model.yaml:125`.
- Domain bindings: `domain_projection_model.yaml:205-208` and the 8 consumer bindings in `domain_consumer_bindings.yaml` (§2b). `docs/PROJECTION_PUBLICATION.md:61` names a Cursor-Governance bundle.

**Of `resolution_model.yaml` / `l9.source/resolution-model@1`:**
- `canonical_sources.yaml:141-146`; `generic_compiler_manifest.yaml:34`; `projection_profiles.yaml:119-120`.
- Profiles: `semantic-compiler-core@1` `:330-335`; `stage-requirement-resolution@1` `:1270-1274`; `stage-product-manifest@1` `:1394-1397`; `architecture-intelligence@1` `:1754-1760`; `architecture-break-test@1` `:2281-2285`; `hard-constraint-context@1` `:2642-2646`; `contracts-conformance@1` `:3304-3309`; `@2` `:3483-3488`.
- Payload schemas: `architecture_break_test_{projection,composition}.schema.yaml:44-46` (+ composition `:57,351`); `hard_constraint_context_{projection,composition}.schema.yaml:44-46` (+ `:53,335`); `architecture_intelligence_composition.schema.yaml:25,111`; `domain_contracts_conformance_{projection,composition}{,_v2}.schema.yaml:172-173`.
- `implementation_ir.schema.yaml:308` (unresolved entries take `resolution_model` results); `compiler_passes.yaml:36`; `ADR-027:71,80`; `ADR-004:6`; `AGENTS.md:79`.

**Of `l9.contract/requirement-resolution@1`:**
- Definition `contracts.yaml:678-714`; `requirement_model.yaml:13`.
- Direct selector: `stage-requirement-resolution@1` (`projection_profiles.yaml:1277`).
- Whole-catalog selectors (§2b transitive list: 11 profiles).
- `scripts/validate-semantics.py:15383` (frozen `DOMAIN_V1_CONTRACT_CATALOG`; `@2` is checked against the live catalog per `:15354-15360`).

**Effects of change [I]:**
- An in-place edit of `requirement_model.yaml` or `contracts.yaml:678-714` is forbidden for admitted content by `revision-and-supersession@1` (`contracts.yaml:428-457`, `in_place_rewrite_of_admitted_semantic_content` at `:451`; L9-REVISION-001).
- An edit would also move the source digest, making every projection above `stale` (`compiler_contract.yaml:80-82`).
- It would invalidate the derivation pins of the payload schemas (`authority_revision 290bcd9…` at e.g. `hard_constraint_context_projection.schema.yaml:20`).

The low-blast path is therefore additive: new contract(s) and/or a successor artifact (`l9.requirement-model/global@2` + `l9.source/requirement-model@2`), with successor profiles only for consumers that must see it.

Two further effects:
- A new global contract enters every whole-catalog selection on its next projection. That includes `contracts-conformance@2`; `@1` stays pinned to the frozen catalog per `validate-semantics.py:15354-15364`.
- Profiles that select the reused contracts by id would not change unless those contracts change. These are `architecture-break-test@1`, `hard-constraint-context@1`, `evidence-assessment@1`, `pr-audit@1`, `auditor-execution@1/@2`, `coding-agent-execution@1`, `evidence-provenance@1`, `capabilities-dependencies@1`, `technical-coordination@1`, `work-state-continuity@1`, `identity-assurance@1/@2`, `authority-resolution@1`, `semantic-change-context@1` and `strategic-planner-value@1/@2` (selector lines located by grep of `@.id=="l9.contract/<reused>@1"` in `projection_profiles.yaml`, e.g. `:2271-2274, :2633-2635`).

**Not checked / UNKNOWN:**
- Consumers outside this repository (l9-semantic-compiler-engine, Cursor-Governance bundles, l9-conformance).
- The contents of the `docs/candidates/**/grammars/requirement_model.yaml` files.
- Whether any validator check (RC-*) inspects `requirement_entry_contract` keys. A grep of `scripts/validate-semantics.py` for `requirement_model|satisfaction_semantics` found no hit.

## 7. Cog roots and compiler-side evidence

Source: compiler CTO relay (2026-12-07 02:13Z), compiler `l9-semantic-compiler-engine` @ `289ef236`, pack-v0.4/W2. Cited as relayed; not re-read here except where marked.

### 7a. Cog roots

| Root | sha256 (prefix) | Size | Key coordinates |
|---|---|---|---|
| `product-topology.yaml` | `ad01c86c…` | 10317 B | `product.id: l9.cognitive-runtime` (`:3`); kind `dependency` |
| `repository-spec.yaml` | `23a408eb…` | 6876 B | declares `l9.cognitive-runtime.contract/mission-demand@1` (`:84`) |
| `workflow-spec.yaml` | `71b294d6…` | 19971 B | `workflow.id: l9.workflow/cognitive-runtime-mission-demand`; `product_ref: l9.product/l9-cognitive-runtime` (`:8`) |
| `semantics.lock.yaml` (W2 only) | `12d632c8…` | — | lock v3, baseline `95015fcb` |
| `authority/*.yaml` (W2 only) | 7 files | — | — |

- The body of `l9.cognitive-runtime.contract/mission-demand@1` is **UNKNOWN**. It is declared only at `repository-spec.yaml:84` and referenced at `workflow-spec.yaml:336` and `product-topology.yaml:103/110/141/157/163`. Owner: Cog.
- `workflow-spec.yaml:8` `product_ref l9.product/l9-cognitive-runtime` does not equal `product.id l9.cognitive-runtime`. This is the U-01 mismatch carried by #328 (`product_ref_equals_bound_topology_product_id`). It is not a REQ-SEM residual.

### 7b. Mission-demand witness (Cog, Q2a)

- `workflow-spec.yaml`: mission `:53-62`, baseline `:63-69`, applicability `:70-78`, evidence `:79-87`, `context.required` `:99-161` (requirements `:101-109`, residual_demand `:118-124`, demand_identity `:125-139`, coverage_result `:140-148`, resolution `:149-161`), outputs `:323-347` (`authorization_granted: false`).
- `product-topology.yaml`: requirement contracts `:73-84`, hard constraints `:85-95`, public surface `:153-157`, inbound port `:159-164`.

Mapping [I]: the witness's applicability, evidence and requirements blocks are where R5-7, R5-4 and R5-1/R5-3 would bind generic semantics. Its residual_demand, demand_identity and coverage_result are R5-9 (Cog-owned). `authorization_granted: false` is consistent with the covered "satisfaction grants no authority" rule.

### 7c. Non-Cog requirement-resolution witness (Q2b)

**UNKNOWN / absent.** No non-Cog product exercises requirement-level satisfaction today. Nearest mechanisms (compiler):
- `implementation.py` `classify_obligations` `:618` (and `:46-47`).
- `obligation_binding_satisfaction.resolve_binding_satisfaction` `:249`, on W-STATE (`tests/fixtures/scu_2026_12/a3/witness_cases.yaml:97-115`): 20 structural and 27 capability requirements; statuses `DECLARED`, `UNSATISFIED`, `UNRESOLVED`.

Consequence: the witness matrix (workstream C) has one product witness (Cog) for U-05 and none for U-06 outside the synthetic counterexamples in §4. A second, non-Cog witness is a gap to record, not to invent.

### 7d. Compile↔verify (Q3)

- No cycle today.
- Hazards: `repository_structure_realized` (`src/l9_semantic_compiler/product/compiler.py:2614@289ef236`); `birth_closure.py:417` → `rehearsal.py:414-420` under `final_conformance_required` (Cog topology `:224`).
- Mitigations are compiler-owned (W2-3, W2-RG08).
- Whether factory birth ordering expects realized roots before birth is **UNKNOWN** (owner: compiler/factory).
- Hard line for workstream B: no successor may make `requirement-resolution` closure (phase 2) depend on conformance evidence (phase 3). A satisfaction record (R5-5) is a phase 3/4 artifact, consumed after realization, never an input to closure.

## 8. Lifecycle phase of each residual

| Residual | Phase | Note |
|---|---|---|
| R5-1, R5-2, R5-3, R5-7 | 1 (selection/declaration) | declared by the requirement owner; never needs realization evidence |
| R5-4 | 1 declared, 3 discharged | the obligation is declared at phase 1; evidence exists only at phase 3 |
| R5-5, R5-6 | 3 (independent verification) → 4 | consuming them at phase 2 would be "proof gate too early" |
| R6-1..R6-6 | 2 (closure) | equivalence decided from declarations plus a verification basis that already exists; never from realization |
| R5-9 | Cog | mission-relative, outside `.github` |

## 9. What this census does not decide

- It proposes no successor shape. Workstream B starts only after CTO review.
- Whether the representation-contract verification basis (R6-2) is executable (independent conformance) or declarative: owner decision, recorded as UNKNOWN.
- Requirement identity (R6-4: `id` alone, or `id`+owner+source): a generic `.github` question for workstream B, with the operator's rule that a conflict on the same identity is reported, never resolved.
