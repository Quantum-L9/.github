# F6 — architecture_patterns successor candidate: preconditions and forbidden for 16 patterns

> **Revised.** [F6-precondition-review.md](F6-precondition-review.md) supersedes the design below: the candidate now
> carries 6 successors (10 dropped), and the precondition dispositions, revision-selection verdict (NOT PROVEN) and
> compatibility verdict are recorded there. This document is kept as the first-draft record.

Campaign `scu-2026-12`, lane F6. Candidate only: `canonical: false`, admission not granted. Nothing under
`semantics/`, `scripts/`, `generated/**`, workflows or any release record is edited. Every `file:line` is at `main`
`7ed3ac561c24443b4d687511beab8be940ef527f` unless it names another repository.

| File | Role |
|---|---|
| [F6-architecture-patterns-successor.candidate.yaml](F6-architecture-patterns-successor.candidate.yaml) | 16 append-only `l9.pattern/<name>@2` records, plus a per-entry `derivations` table |
| this file | Gap, design, impact, validation and open decisions |

## The gap

`semantics/architecture_patterns.yaml` declares the rules its own records break:

| Rule | Line | Requirement |
|---|---|---|
| `ARCH-PATTERN-004` | :844-845 | `every_pattern_declares_preconditions` |
| `ARCH-PATTERN-006` | :848-849 | `every_pattern_declares_forbidden_uses` |

Of the 24 records (`patterns:` :56-702), 15 have no `preconditions` and 13 have no `forbidden`, 16 records in all.
Only 8 records are complete (9 declare `preconditions`, 11 declare `forbidden`). This matches compiler PR Quantum-L9/l9-semantic-compiler-engine#112 finding X5
(NORMATIVE):

- Without preconditions, `ARCH-PATTERN-008` (`selected_pattern_preconditions_must_be_satisfied`) has nothing to
  evaluate for those patterns.
- No validator in `.github` implements `ARCH-PATTERN-001…012`. The ids occur only in the ledger.

The ledger field is `forbidden`: all 11 records that declare forbidden uses spell it that way, so the candidate
follows the existing field, not the rule's wording `forbidden_uses`. Whether the rule's id should read `forbidden`
is a naming question only (F6-D4). The rules are not narrowed: `validation_rules` (:837-861) stay as they are.

## Design

**Carrier: per-pattern `@2` successors, appended.** Adding preconditions and forbidden uses is a material change:
it changes when a pattern applies and what it forbids. ADR-028 states that a material pattern change needs a
successor `@2` instead of an amended `@1` (`docs/adr/ADR-028-single-kind-architecture-pattern-fields.md:45`). The
revision law states that the content of an admitted revision is immutable (L9-REVISION-001,
`l9.contract/revision-and-supersession@1`). So every `@1` record stays byte-identical, and the candidate appends
`l9.pattern/<name>@2` for each of the 16.

Each `@2`:

- is its `@1` record copied field for field, in the same order;
- adds only the field the `@1` lacks:
  - `preconditions` goes before `guarantees`, as in the 8 complete records;
  - `forbidden` goes after `guarantees`;
- ends with `successor_of: l9.pattern/<name>@1`.

**Grounding: nothing is invented.** Every added entry restates something the `@1` record already says, as
recorded in the candidate's `derivations[].derived_from`:

- a **precondition** is an input or structure the record already requires (a `structure.nodes` member, a
  `required_components` entry, an operand of its `invariant`/`formula`/`admission_rule`/`validity` expression,
  or a `workflow` step);
- a **forbidden** entry is the negation of a guarantee, a `rules` entry, a `relations` implication or an
  invariant the record already states.

One token is reused verbatim from an existing record: `semantic_owner_is_explicit`, from
`semantic-core-provider-adapter@1` (:57).

| Count | |
|---|---|
| Successor records | 16 |
| Gaining `preconditions` | 15 (23 entries) |
| Gaining `forbidden` | 13 (33 entries) |
| Fields of `@1` changed | 0 |

| `@1` record | Line | Added `preconditions` | Added `forbidden` |
|---|---|---|---|
| `global-plus-domain-layering@1` | :323 | (kept from `@1`) | `global_law_duplicated_in_a_domain_layer`<br>`domain_layer_mutates_global_semantics` |
| `control-plane-execution-plane-separation@1` | :343 | `every_canonical_role_has_an_explicit_owner` | (kept from `@1`) |
| `authority-candidate-admission@1` | :363 | `candidate_revision_has_a_stable_digest`<br>`admitting_authority_is_identifiable`<br>`admission_checks_are_declared` | (kept from `@1`) |
| `immutable-revisioned-state@1` | :386 | `state_has_an_explicit_current_revision`<br>`operation_receipts_and_journal_are_persisted` | `transition_without_expected_revision`<br>`historical_revision_mutated_in_place`<br>`correction_by_overwriting_a_revision` |
| `atomic-state-receipt-journal-outbox@1` | :405 | `persistence_commits_the_atomic_unit_in_one_transaction` | `state_committed_without_receipt`<br>`receipt_without_committed_state`<br>`commit_without_outbox_intent` |
| `provider-neutral-persistence@1` | :426 | `semantic_owner_is_explicit`<br>`canonical_storage_port_exists` | `database_provider_becomes_semantic_owner`<br>`provider_specific_contract_exposed_as_public_contract` |
| `read-model-non-authority@1` | :444 | `authoritative_owner_is_explicit` | `read_model_manufactures_authority`<br>`read_model_failure_redefines_authority` |
| `facts-plus-lineage-compiled-views@1` | :526 | `canonical_facts_are_stored_with_lineage` | `manually_maintained_duplicate_representation`<br>`view_not_compiled_from_stored_facts` |
| `capability-owner-admission-projection@1` | :539 | `capability_owner_declaration_exists` | `declared_capability_treated_as_available`<br>`available_capability_treated_as_authorized`<br>`authorized_capability_treated_as_available`<br>`agent_view_treated_as_independent_truth` |
| `session-projection-cache@1` | :560 | `governing_inputs_are_digest_addressable` | `cache_validity_decided_by_ttl`<br>`cache_granted_authority`<br>`projection_served_after_governing_input_digest_change` |
| `stage-scoped-semantic-compilation@1` | :584 | `stage_projection_is_defined_for_each_stage`<br>`each_stage_has_a_declared_solver` | `stage_committed_without_a_pass_receipt`<br>`downstream_stage_advances_over_a_failed_stage`<br>`stage_context_exceeds_its_projection` |
| `proof-carrying-stage-state@1` | :610 | `compilation_profile_has_a_digest`<br>`stage_emits_a_validation_receipt` | `stage_artifact_admitted_without_a_required_component`<br>`stage_state_depends_on_conversation_history` |
| `incremental-semantic-recompilation@1` | :625 | `semantic_dependency_graph_is_declared`<br>`affected_artifacts_are_revisioned`<br>`provenance_is_resolvable` | `history_rewritten_during_repair`<br>`transitive_dependent_left_valid_after_upstream_revision`<br>`unaffected_valid_artifact_invalidated` |
| `stage-specific-mechanical-validation@1` | :645 | `canonical_compilation_profile_declares_the_stage_solver` | (kept from `@1`) |
| `global-fixture-domain-binding@1` | :668 | `global_fixture_template_exists` | `domain_binding_duplicates_global_law`<br>`domain_binding_supplies_more_than_specialization` |
| `harvest-promote-recompile@1` | :686 | `authoritative_global_promotion_path_exists` | `repetition_self_creates_global_authority`<br>`global_artifact_compiled_before_admission` |

The four records the assignment names are covered:

- `immutable-revisioned-state` (2 preconditions, 3 forbidden);
- `provider-neutral-persistence` (2, 2);
- `atomic-state-receipt-journal-outbox` (1, 3);
- `authority-candidate-admission` (3 preconditions; its `forbidden` is kept).

## Impact

**Admitted behaviour is unchanged until a successor adopts the `@2` ids.** Pattern selection binds to `@1` ids:

| Consumer | References | Effect |
|---|---|---|
| `composition_rules` | `l9.compose/product-kind-node@1` requires `authority-candidate-admission@1` (:704-714); `node-archetype-authoritative-state@1` requires `immutable-revisioned-state@1` and recommends `atomic-…-outbox@1` and `provider-neutral-persistence@1` (:723-731); `compiled-projection-owner@1` recommends `facts-plus-lineage-compiled-views@1` and `session-projection-cache@1` (:732-741) | Unaffected; they keep selecting `@1`. Had the fields been added to `@1` in place, ARCH-PATTERN-008 would newly bind every node product to the new preconditions |
| `semantics/node_archetypes.yaml` | :40, :58, :106, :113-114 | Unaffected (`@1`) |
| `strategic_plan_revision_candidate.schema.yaml` | :14 `admission_pattern_ref: l9.pattern/authority-candidate-admission@1` | Unaffected (`@1`) |
| `pr-audit@1` | exact-id selectors of 5 of the 16 (`projection_profiles.yaml:2095-2099`) | Unaffected; the selected records are unchanged |
| Validator pins | `scripts/validate-semantics.py:12202` (node-kind required patterns), `:14222-14226` (pr-audit pattern ids) | Unaffected (`@1`) |
| Profiles reading `$.patterns` or `$.patterns[*].<field>` across the whole ledger | `gar-architecture-observer@1` :160, `semantic-compiler-core@1` :234, `stage-architecture@1` :904, `stage-ports@1` :960, `stage-provider-bindings@1/@2` :999/:1033, `stage-semantic-resolution@1/@2` :1287/:1332, `architecture-intelligence@1` :1626, `architecture@1` :3013 | Payload grows by 16 records, existing records unchanged. This is the additive-growth precedent of v3.40.0 / ADR-037 (`ir_catalog` `$.irs`). How each consumer treats two revisions of one pattern side by side is UNKNOWN (cross-repository, F6-D1) |
| `l9.derivation/pattern-to-port-obligations@1` (`derivation_profiles.yaml:37-51`) | Its `forbidden_surface` operator reads `forbidden` | For a selected `@2`, the new `forbidden` entries become port obligations. None is selected until adoption |

**Adoption is a separate successor, outside F6.** Making these preconditions bind is a later step: successors of
the composition rules and node archetypes that name `@2`. The `@1` records keep failing ARCH-PATTERN-004/006 as
admitted history; the candidate only gives each one a compliant successor. How the ledger marks `@1` as
superseded without editing it is F6-D2.

## Validation

All runs applied the candidate to a scratch git repository built from a `git archive` of `7ed3ac5`, appending the
16 records before `composition_rules:`. This checkout was never modified.

| # | Command | Tree | Result |
|---|---|---|---|
| 1 | Scratch check implementing structural `ARCH-PATTERN-001…007` (unique id, declared class, purpose, preconditions, guarantees, forbidden, `compatible_with`/`successor_of`/composition-rule references resolve). Not a repository validator; none exists (#112 X5) | `main` | 004: 15 fail, 006: 13 fail, all others 0 |
| 1b | same | scratch, candidate applied (40 patterns) | every `@2` passes all seven. The 15 and 13 `@1` failures are unchanged, as expected for unedited admitted records |
| 2 | `python3 scripts/validate-semantics.py` | scratch, candidate applied | exit 1, 65 PASS. 2 FAIL: SC-008 (`architecture_patterns.yaml` bytes differ from the v3.48.0 `HASHES.sha256` pin) and its SC-010 closure summary. No other rule is affected |
| 3 | `discover_admission_subject.py --checkout <scratch> --base main --candidate <applied>` | scratch | exit 0, `status: pass`. Subject: changed canonical source `l9.source/architecture-patterns@1`. 0 gaps, 0 unclassified changes, 0 required dependencies |
| 4 | `check_admission_closure.py --checkout <scratch> --subject <3> --require registered` | scratch | exit 0, verdict **REGISTERED**. Registration passes with no gaps. Release fails only on the v3.48.0 hash. Admission fails: no admitted release covers it. `make check` 0, `make test` 0 (32 OK), `make validate` 2 (the same SC-008 line) |
| 5 | `python3 scripts/validate-semantics.py` | this branch (candidate files under `docs/candidates/` only) | exit 0, 68 PASS, 0 FAIL |

NOT RUN:

- `verify_admission_evidence.py`, because there is no release record or ADR to verify;
- any semantic check of the added entries, because no validator evaluates `ARCH-PATTERN-008…012`.

The grounding of each entry is therefore reviewable only by reading `derived_from`.

## Open decisions (operator)

- **F6-D1, placement:** append the `@2` records to `l9.architecture-patterns/global@1`'s file under a new release
  (proposed, ADR-037 append precedent), or create a ledger successor `l9.architecture-patterns/global@2` holding
  the 8 complete `@1` records and the 16 `@2` records? The second keeps whole-collection consumers from seeing two
  revisions of one pattern, but every profile reading `$.patterns` would need a successor to read it.
- **F6-D2, supersession marking:** how the ledger records that each `@1` is superseded without editing it:
  `successor_of` on the `@2` alone (proposed), or a separate supersession index.
- **F6-D3, adoption:** whether, and when, the composition rules (:703-741), node archetypes and the
  node-kind/pr-audit validator pins move to `@2`. This is what makes ARCH-PATTERN-008 binding on products.
- **F6-D4, rule wording:** `ARCH-PATTERN-006` says `forbidden_uses` but the field is `forbidden`. Changing the rule
  id's text would be a rule edit, so it is the operator's call; the candidate keeps both as they are.
- **F6-D5, enforcement:** which RC implements `ARCH-PATTERN-001…012`. Today none does (#112 X5); check 1 above
  shows the structural half is small.
