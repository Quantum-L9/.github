# Semantic Foundation v3.63.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. The AdmissionDecisionPacket `admission-decision.json` is committed in this directory only after the owner's ADMIT-SUBJECT comment.
## Hold
**HELD. No ADMIT-SUBJECT may be posted for v3.63.0, and this release must not merge, until v3.62.1 (Quantum-L9/.github#443) and v3.62.2 (Quantum-L9/.github#445) are admitted.** Both are on `main` without a decision record, so the admission runtime holds v3.63.0 on both. The predecessor is v3.62.2. If another release is placed between v3.62.2 and this one, `main` is merged in and this record is measured again before any decision.
## What this release adds
One subject: the four specialist domain-consumer bindings `l9.domain-consumer-binding/pr-audit@1`, `coding-agent@2`, `claude-code@3` and `cursor@2`, appended to `semantics/domain_consumer_bindings.yaml`. Candidates: `docs/candidates/specialist-bindings/` (Quantum-L9/.github#363, #389).
- Owner direction applied (repository owner, 2026-12-20): prepare the admission to a release candidate with the equivalence evidence re-derived at current main, and carry all four bindings in one subject.
- `coding-agent@2` is the successor that records `coding-agent@1`'s `added_selection_review` as done. Admitting this release is the owner's acceptance of that review (see `RELEASE_VALIDATION.md`); until then it is a proposal.
- `pr-audit@1` and `cursor@2` keep their declared unresolved coordinates. Both block `consumer_migration` only.
- Every binding declares `binding_grants_permissions: false` and `action_authority: externally_resolved`.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- The owner's decision on the `coding-agent@2` added-selection review is open.
- `pr-audit@1`: 33 of the 96 `l9.projection/pr-audit@1` nodes are carried by no bound domain; their dispositions are undecided.
- v3.62.1 and v3.62.2, the two releases below this one, are undecided (#443, #445).
- `cursor@2`: whether the host binding replaces the Cursor-Governance operating-plane profile (`l9.projection/cursor-governance-operating-plane@3`, the one that consumer binds) is undecided.
- Downstream producer confirmation needs admission and is **NOT RUN**.
- No producer composes a binding's domain set. Consumer activation of any of these bindings is downstream work and is not claimed here.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
