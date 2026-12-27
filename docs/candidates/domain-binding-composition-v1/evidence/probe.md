# Probe output

`evidence/probe.py`, run from the repository root on this pack's tree:

```
python docs/candidates/domain-binding-composition-v1/evidence/probe.py OLD_SCHEMA_FILE
```

`OLD_SCHEMA_FILE` was `result_schema.candidate.yaml` as first published
(`git show 29e1522189208d0efe463c7b1c84c6936ab3dca7:docs/candidates/domain-binding-composition-v1/result_schema.candidate.yaml`).
"old schema" lines show what that version did with the same document, with `criteria`
rewritten as the list it used then.

What it shows:

- **Shape.** `scripts/fixture_conformance_ir.py` `schema_violations` refuses all eighteen
  hostile documents. The earlier schema accepted fifteen of them, among them a `compatible`
  result with the claim-class criterion left out and one with a single criterion.
- **Rules.** Eight documents the shape accepts each break a named entry of `rules`. The checks
  for those rules live in the probe, not in a validator: they show the rules are decidable from
  the document, not that anything enforces them yet.
- **Member selection.** For every binding, requesting one conditional pair yields the required
  domains plus that one domain. For `gar@2` and `signals@1` that is five plus one. Selecting by
  condition alone, as the first version did, yields eight.
- **Composition profile.** Every bound profile has exactly one composition profile by
  `composes.projection_profile`. One of them is not `l9.compose/<domain>@1`.
- **O1.** An admitted schema with an untyped `items` block accepts a null component.

The probe is evidence for this pack. It is not a validator and registers nothing.

```
== base document ==
new shape: ACCEPTED | rules: none violated

== shape cases (schema_violations) ==
S01 compatible, claim-class criterion left out
    old schema: ACCEPTED
    now: REFUSED $.criteria.members_carrying_different_claim_classes_are_kept_distinct: required field missing
S02 compatible, one criterion of six
    old schema: ACCEPTED
    now: REFUSED $.criteria.every_member_resolves_against_one_governing_revision_or_an_explicit_compatibility_declaration_between_its_revisions: required field missing
S03 a null member
    old schema: ACCEPTED
    now: REFUSED $.members[2]: expected object
S04 a member without composition_digest
    old schema: ACCEPTED
    now: REFUSED $.members[0].composition_digest: required field missing
S05 a criterion with no result
    old schema: ACCEPTED
    now: REFUSED $.criteria.an_identity_bearing_record_selected_by_two_members_is_canonically_equivalent_and_has_one_owner.result: required field missing
S06 a criterion with result maybe
    old schema: ACCEPTED
    now: REFUSED $.criteria.an_identity_bearing_record_selected_by_two_members_is_canonically_equivalent_and_has_one_owner.result: value not in declared enum
S07 binding digest is latest
    old schema: ACCEPTED
    now: REFUSED $.binding.digest: expected semantic_digest
S08 a member profile_digest that is not a digest
    old schema: ACCEPTED
    now: REFUSED $.members[1].profile_digest: expected semantic_digest
S09 a null not_activated entry
    old schema: ACCEPTED
    now: REFUSED $.not_activated[1]: expected object
S10 a contract without catalog_digest
    old schema: ACCEPTED
    now: REFUSED $.contracts[0].catalog_digest: required field missing
S11 a null unresolved entry
    old schema: ACCEPTED
    now: REFUSED $.unresolved[0]: expected object
S12 a member without revision
    old schema: ACCEPTED
    now: REFUSED $.members[0].revision: required field missing
S13 no generated_by
    old schema: ACCEPTED
    now: REFUSED $.generated_by: required field missing
S14 a criterion with empty evidence
    old schema: ACCEPTED
    now: REFUSED $.criteria.every_member_names_an_exact_domain_profile_id_profile_digest_canonical_source_coordinates_source_digests_and_output_schema.evidence: fewer than 1 items
S15 a member source without source_digest
    old schema: ACCEPTED
    now: REFUSED $.members[0].sources[0].source_digest: required field missing
S16 outcome is fine (bad enum)
    old schema: REFUSED
    now: REFUSED $.outcome: value not in declared enum
S17 no members
    old schema: REFUSED
    now: REFUSED $.members: fewer than 1 items
S18 malformed result_digest
    old schema: REFUSED
    now: REFUSED $.result_digest: expected semantic_digest

== rule cases (shape accepts, a rule refuses) ==
R01 a seventh criterion key
    shape: ACCEPTED
    rules: ['criteria_has_exactly_the_six_requires_items_of_the_compatibility_contract_as_keys_and_no_other_key']
R02 compatible with the claim-class criterion unresolved
    shape: ACCEPTED
    rules: ['compatible_requires_every_criterion_to_be_satisfied', 'any_unresolved_criterion_without_a_violated_one_makes_the_outcome_unresolved']
R03 unresolved outcome with a violated criterion
    shape: ACCEPTED
    rules: ['any_violated_criterion_makes_the_outcome_incompatible']
R04 incompatible outcome, one criterion unresolved, none violated
    shape: ACCEPTED
    rules: ['any_unresolved_criterion_without_a_violated_one_makes_the_outcome_unresolved']
R05 compatible with a coordinate that blocks binding_activation
    shape: ACCEPTED
    rules: ['an_unresolved_entry_that_blocks_binding_activation_makes_the_outcome_unresolved_unless_a_criterion_is_violated']
R06 one profile both a member and not activated
    shape: ACCEPTED
    rules: ['a_profile_is_a_member_at_most_once_and_is_never_both_a_member_and_not_activated']
R07 a member at another revision, no declaration, revision criterion satisfied
    shape: ACCEPTED
    rules: ['a_member_revision_that_differs_from_governing_revision_is_named_by_a_recorded_compatibility_declaration_or_the_revision_criterion_is_not_satisfied']
R08 the compatibility contract recorded twice, provenance not at all
    shape: ACCEPTED
    rules: ['contracts_names_each_of_the_two_governing_composition_contracts_exactly_once']

== member selection over every binding on this tree ==
bindings: 10 | single-pair requests checked: 29
gar@2 + signals@1, pair rule    : ['l9.projection/architecture@1', 'l9.projection/governance@1', 'l9.projection/evidence-provenance@1', 'l9.projection/contracts-conformance@2', 'l9.projection/capabilities-dependencies@1', 'l9.projection/signals@1'] | not_activated: ['l9.projection/strategic-value@1', 'l9.projection/identity-attribution@1']
gar@2 + signals@1, condition rule: ['l9.projection/architecture@1', 'l9.projection/governance@1', 'l9.projection/evidence-provenance@1', 'l9.projection/contracts-conformance@2', 'l9.projection/capabilities-dependencies@1', 'l9.projection/strategic-value@1', 'l9.projection/signals@1', 'l9.projection/identity-attribution@1']
gar@2, undeclared pair (signals@1, hosted_skill_requirement): REFUSED
conditional domains on explicit_task_requirement, per binding: {'manus@1': 2, 'gar@1': 3, 'strategic-planner@1': 2, 'cursor@1': 2, 'coding-agent@1': 2, 'simple-plan@1': 4, 'claude-code@1': 2, 'claude-code@2': 2, 'strategic-planner@2': 2, 'gar@2': 3}
required domains per binding, minimum: 4

== composition profile of every bound profile ==
l9.projection/architecture@1 -> ['l9.compose/architecture@1']
l9.projection/capabilities-dependencies@1 -> ['l9.compose/capabilities-dependencies@1']
l9.projection/contracts-conformance@1 -> ['l9.compose/contracts-conformance@1']
l9.projection/contracts-conformance@2 -> ['l9.compose/contracts-conformance@2']   <- not l9.compose/<domain>@1
l9.projection/evidence-provenance@1 -> ['l9.compose/evidence-provenance@1']
l9.projection/governance@1 -> ['l9.compose/governance@1']
l9.projection/identity-attribution@1 -> ['l9.compose/identity-attribution@1']
l9.projection/signals@1 -> ['l9.compose/signals@1']
l9.projection/strategic-value@1 -> ['l9.compose/strategic-value@1']
profiles the domain model maps: True (it lists 8 domains, all version 1)

== O1: admitted schemas with an untyped items block ==
composed_projection, components [null, {}]: ACCEPTED
compiler_receipt inputs.items declares type: False

PROBE PASSED (0 unexpected)
```
