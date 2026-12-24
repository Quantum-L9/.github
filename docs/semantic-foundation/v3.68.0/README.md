# Semantic Foundation v3.68.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. The AdmissionDecisionPacket `admission-decision.json` is committed in this directory only after the owner's ADMIT-SUBJECT comment.
## Hold
**HELD. No ADMIT-SUBJECT may be posted for v3.68.0, and this release must not merge, until v3.62.1 (Quantum-L9/.github#443) and v3.62.2 (Quantum-L9/.github#445) are admitted.** Both are on `main` without a decision record, and admitting v3.68.0 admits its whole approved tree. Where v3.68.0 is placed among the open candidates v3.62.3 and v3.63.0 to v3.67.0 is the owner's decision; see `RELEASE_VALIDATION.md`, "Release placement".
## What this release adds
One subject: three declarations that make a first authoritative Strategic Plan expressible and its digests verifiable. They are added rules in the four strategic-plan schema sources. Owner direction applied (repository owner, 2026-12-24): one `.github` candidate carrying exactly these three.
- **Initialization.** The first revision of a Plan lineage is the revision without `predecessor_revision_ref`, and a lineage has at most one. Its revision candidate binds the declared `absent_revision` as `predecessor`, and an episode over a lineage with no admitted revision binds it as `plan_revision_ref` and `plan_graph_digest`. The absent revision is not a revision, is never serialized or admitted as a Plan graph, and is a current predecessor only while the lineage has no admitted revision. No predecessor is fabricated and every non-initial rule is unchanged.
- **Digest coverage.** `graph_digest`, `candidate_digest`, `episode_digest` and `closure_digest` are each the `semantic_digest` of their document with that one field removed, by `projection_engine_contract.yaml#binding_conventions.semantic_digest`. No second digest form is defined (ADR-021).
- **Current Meta View source.** An episode's `current_meta_view.ref` is the composition profile ref of one composed projection and its `digest` is that projection's `composition_digest`, as `strategic_cognition_model.yaml#concepts.current_meta_view` already defines the view. It is never a Strategic Plan Metacognitive Analysis and needs no Metacognitive Reasoner. There is no absent value: an episode with no resolvable composed projection is not expressible.
- No `required` list, property, type or enum changes, so every instance valid before stays valid. `l9.projection/strategic-planning-context@2` already selects the changed blocks; no profile or payload schema changes.
- Validator: RC-025 and RC-026 pin the declarations (nine added negative cases).
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- v3.62.1 and v3.62.2, the two releases below this one, are undecided (#443, #445).
- Which composed projection a Plan Keeper names as its Current Meta View when it consumes several is not decided here. The declaration fixes what the reference and digest are, not which composition is chosen.
- The grant of Strategic Authority, its form and where it is recorded stay outside this release (`authority_model.yaml#strategic_authority`).
- Downstream producer confirmation needs admission and is **NOT RUN**. Consumers bound to `l9.projection/strategic-planning-context@2` (Cursor-Governance) must rebind after admission, because four of its source digests change.
- A producer run of the superseded `l9.projection/strategic-planning-context@1` against the changed sources is **NOT RUN**.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority, and no Strategic Authority.
