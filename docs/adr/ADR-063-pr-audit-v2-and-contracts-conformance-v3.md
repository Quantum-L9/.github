# ADR-063 — PR Audit binds only domains, and one domain successor carries the terms audits cite

**Status:** Proposed for semantic-foundation v3.68.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of that release (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket, committed only after the owner's ADMIT-SUBJECT record.

On 2026-12-28 the owner chose, in the session that prepared this candidate, to add the selections PR Audit was missing to Foundation before moving the auditor, and approved the plan this candidate carries out. That is why this candidate exists. It admits nothing.

## Context

`l9.domain-consumer-binding/pr-audit@1` (v3.63.0) left 33 of the 96 selections of `l9.projection/pr-audit@1` carried by no domain it binds, and marked them `predecessor_migration_dispositions`, which blocks `consumer_migration`. So the auditor still reads the older single projection.

ADR-060's domain successors, made for GAR, already carry five of the 33: `authority_model $.global_admission_rules`, `artifact_model $.authority_classes`, `capabilities $.state_dimension_rules`, and `lifecycle` `$.global_rules` and `$.state_semantics`. Twenty-eight remain: 27 vocabulary terms and `error_taxonomy $.result_domains`.

## Decision (proposed)

1. **`l9.projection/contracts-conformance@3`**, successor of version 2. It keeps every version 2 selection, in order, with the same forbidden list, and adds the 27 terms and `error_taxonomy $.result_domains`. Its composition is `l9.compose/contracts-conformance@3`, with two payload schemas rendered by the compiler.
2. **`l9.domain-consumer-binding/pr-audit@2`**, successor of version 1. It requires `architecture@2`, `contracts-conformance@3`, `governance@2`, `evidence-provenance@2`, `capabilities-dependencies@2` and `identity-attribution@1`. Its conditional domains are unchanged and its `unresolved` is empty.

Why one successor of this domain, and not terms spread over several: it already carries the whole contract catalog, which is stated in these terms, and its owned question is how satisfaction or violation is established. `result_domains` lists the results a check may report. Spreading the terms would need three successors and would split definitions the same contracts use together.

## Change to ADR-043, decision D6

ADR-060 lets a successor carry the sections `DOMAIN_SUCCESSOR_ADDITIONS` lists for it, but no new source class. This record adds one bounded exception: a source class the predecessor does not select may be added when it is listed there, with exactly the listed selections. RC-034 refuses one more, one less, or a class that is not listed. Negative cases D54 to D57 fail closed on each breach, and D53 still refuses an unlisted class on another domain.

`vocabulary` and `error_taxonomy` are registered canonical sources that may be projected. `signals@1` and `strategic-value@1` already select vocabulary terms.

## Every predecessor selection

| Disposition | Selections |
|---|---:|
| Carried by pr-audit@1's domains already | 63 |
| Carried by ADR-060's successors | 5 |
| Carried by `contracts-conformance@3` | 28 |
| Undisposed or removed | 0 |
| Total | 96 |

The binding also reaches 130 selections `pr-audit@1` did not, 19 of them from sources that describe authority or identity. A domain is read whole. They are readable meaning, and `a_binding_grants_no_permission_or_action_authority` still holds.

## Alternatives

| Alternative | Why not |
|---|---|
| Record the 28 as removed | An audit would cite contracts whose terms it cannot cite |
| Keep `pr-audit@1` loaded beside the domains | The owner declined it: the auditor would keep two sources of one law |
| A ninth domain for vocabulary | `domain_set_is_closed_for_v1` |

## Not covered

- Rebinding any other consumer of `contracts-conformance@2`. It stays admitted and unchanged.
- The undisposed selections of gar@3.
- Any change to audit authority, independence or merge policy.

## Consequences

- PR Audit keeps working on `pr-audit@1` until Cursor-Governance binds `pr-audit@2` and produces its bundles. Then the older projection has no reader there.
- A change to `vocabulary.yaml` or `error_taxonomy.yaml` can now make a `contracts-conformance@3` bundle stale.
