# ADR-053 — Admission of v3.61.0: evidence reuse in the receipt catalog

**Status:** Proposed for semantic-foundation v3.61.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. This record states the candidate, its admission subject and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), read by the admission runtime from `docs/semantic-foundation/v3.61.0/admission-decision.json`. That file is **not** committed here; it is committed only after the owner's ADMIT-SUBJECT record. No wording in this file changes whether v3.61.0 is admitted.

## Context

`semantics/receipt_catalog.yaml` already says when a receipt stops being current (`receipt_kernel.currentness.rule`, relation `current_for`, global rule `material_subject_change_makes_prior_receipt_non_current_unless_compatibility_preserves_it`), and `l9.contract/evidence-and-receipt@1` guarantees `material_subject_change_invalidates_reuse_unless_compatibility_explicitly_preserves_it`. Nothing positively defines when a consumer **may** reuse a prior passing receipt instead of recomputing it. Implementations reuse anyway: Quantum-L9/l9-ci-core `tools/receipt_reuse.py` (RECEIPT-REUSE, its `AGENTS.md` section on receipt reuse) reuses a pull request's own passing Analyze receipt when repository, pull request, tree, `core_sha`, matrix id and runner image all match, with the tree re-derived from GitHub's git database. Without a canonical definition, every such reuse is a local convention that the evidence kernel neither licenses nor constrains.

The repository owner decided that this definition ships as a new release v3.61.0 after v3.60.0, not folded into v3.60.0.

## Decision (proposed)

Admit one subject, `l9.source/receipt-catalog@1` (`semantics/receipt_catalog.yaml`), with four additive changes:

1. `receipt_kernel.field_semantics.reuse_basis`: optional, not added to `required_semantics`. The declared material coordinates whose equality makes a prior passing receipt reusable (subject identity, producer or verifier code identity, material execution context) and the key digest. A receipt without it is never reused.
2. `receipt_kernel.currentness.reuse_rule` and `reuse_is_authority: false`. A consumer may treat a prior passing receipt as current without recomputation only when it re-derives every `reuse_basis` coordinate and the key digest from its own reads, each equals the declared value, the receipt digest verifies and the outcome is the family's passing outcome. Any miss, unreadable input or tamper means recompute. Reuse confers no authority. A receipt emitted by a consumer that itself reused evidence is never a reuse source.
3. `receipt_relations.reusable_as_current_for` (`subject: receipt`, `object: reuse_basis`).
4. `specialization_contract.rules`: `specialization_declaring_reuse_must_name_its_reuse_basis_fields`.

No invariant, contract, vocabulary term, source class, profile, schema or compiler artifact changes. The existing `currentness.rule`, `current_for` relation and every `global_rules` entry are unchanged.

| Subject | Content | Digest |
|---|---|---|
| receipt evidence reuse | `l9.source/receipt-catalog@1`, four additive entries | `sha256:29dea9076313578dc4291a84b0135e7fc0e5b76895857ce143d9d96a3a7559fc` |

## Consistency with admitted law

- **`global_rules.verification_must_not_depend_only_on_the_recorded_verdict` stays `true`.** Three composition payload schemas pin it as `const: true` (`evidence_assessment_composition.schema.yaml`, `pr_audit_composition.schema.yaml`, `work_state_continuity_composition.schema.yaml`). Reuse satisfies it: the consumer re-derives each coordinate from its own reads and compares, and verifies the receipt digest; the recorded verdict is only the last of five conditions.
- **L9-COORD-001** ("non-current until compatibility is proven or it is recomputed"): reuse is the proof that no governing coordinate changed, so the receipt was never made non-current. It is not a compatibility claim across a changed coordinate.
- **`l9.contract/evidence-and-receipt@1`** (`material_subject_change_invalidates_reuse_unless_compatibility_explicitly_preserves_it`, `claim_replay_against_an_unbound_or_materially_changed_subject`): reuse is defined only on equal material coordinates; a material change still invalidates it.
- **`l9.contract/product-release@1` forbidden entries** `evidence_reuse_across_material_candidate_change_without_explicit_compatibility` and `stale_evidence_treated_as_current` (`semantics/contracts.yaml`): unchanged and not weakened; reuse requires the candidate's material coordinates to be equal.
- **`l9.pattern/session-projection-cache@1`** (`ValidProjection iff GoverningInputDigests == ProjectionInputDigests`, `cache_has_zero_authority`): the same shape, applied to receipts.
- **Validator fixture "D11 historical receipt reused as current"** (`scripts/validate-semantics.py`): a historical receipt whose subject has moved does not meet `reuse_rule`, so the fixture's forbidden interpretation stays forbidden.
- **`policies/ORG_INVARIANTS.yaml` `assurance_evidence_maximum_age: P7D`** is a separate organization constraint and coexists: reuse is a currentness judgement only and does not lift an evidence age limit that applicable policy imposes.

No declared revision is needed: discovery reports the subject with no `revisions` and no `required_dependencies`.

## Subject

| Item | Value |
|---|---|
| Release | v3.61.0 |
| Candidate subject commit | `7a72531b71ea2344e250b287edd7b3ffc54115b9` (the only `semantics/` change; the release-cut commit changes no `semantics/` file) |
| Approved `semantics/` tree | `715754e7af4e4f291b89b0d53e66d4967679f020` |
| Admitted predecessor | v3.60.0 (admission commit `a30491ef6619ab0b2d629d494e86c475b3e0ff59`, `semantics/` tree `2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01`), as the admission runtime resolves it |
| Subject digest over v3.60.0 | `sha256:29dea9076313578dc4291a84b0135e7fc0e5b76895857ce143d9d96a3a7559fc` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The owner line this subject binds, in the form the admission tooling fixes (`admission_runtime.owner_line`):

```
ADMIT-SUBJECT v3.61.0 715754e7af4e4f291b89b0d53e66d4967679f020 sha256:29dea9076313578dc4291a84b0135e7fc0e5b76895857ce143d9d96a3a7559fc verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision. The digest holds only at this base; any later `semantics/` change re-derives it.

## Evidence

See `docs/semantic-foundation/v3.61.0/RELEASE_VALIDATION.md`.

## Consequences

- If admitted: a consumer may reuse a passing receipt under `reuse_rule`, and a receipt family may declare reuse by naming its `reuse_basis` fields. Projections that select `$.receipt_kernel`, `$.specialization_contract` or `$.receipt_relations` (for example `l9.projection/cursor-governance-operating-plane@2`) carry the new entries at their next compile; no profile is edited.
- Not claimed: that any producer or consumer, Quantum-L9/l9-ci-core included, conforms to `reuse_rule`. l9-ci-core's RECEIPT-REUSE is a downstream realization and this release does not depend on it.
- Not claimed: any authority. Reuse is evidence currentness only.

## Links

- Predecessor: v3.60.0 (ADR-052).
- Motivating downstream realization: Quantum-L9/l9-ci-core `tools/receipt_reuse.py`, `docs/receipt-reuse.md`.
