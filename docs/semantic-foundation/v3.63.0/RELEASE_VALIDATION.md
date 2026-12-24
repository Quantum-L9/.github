# Release Validation v3.63.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.62.1 (Quantum-L9/.github#443) and v3.62.2 (Quantum-L9/.github#445): no ADMIT-SUBJECT may be posted and this release must not merge before both are admitted.**
## Closure
Measured on `main` `a30754a60427402fd13bb99114f862acbf783a09` merged into this candidate (merge commit `a305513851c5bbd6dc1193929efd4854a336c844`), then the candidate's own change. `main` holds v3.62.1 and v3.62.2 above the admitted v3.62.0 (packet `docs/semantic-foundation/v3.62.0/admission-decision.json`, admission merge `218057b03a76f7af51cf51f5cc647831b1de772e`). Neither has a decision record.

`discover_admission_subject.py` reports status `pass`, no gaps, no required dependencies, no unclassified changes and no revisions, from either base below.
### Subject: four specialist domain-consumer bindings
- canonical_sources `l9.source/domain-consumer-bindings@1` (`semantics/domain_consumer_bindings.yaml`: four appended bindings, and a `purpose` text that no longer states a consumer count).
- **Approved semantic tree (candidate):** `semantics/` tree `9c882e54d98be0fbdcc75811b3affe691a6a948d`. It is the tree of the commit that carries this record; a commit cannot name itself, so the pull request states that commit. No later commit of this pull request may change a `semantics/` file without a new measurement.
- **Subject digest, with v3.62.2 as the admitted predecessor:** `sha256:6b708bf01c846131ed7533133723b58d2d4c5c3bc5032ce8a48740c9e99db19f` (2 registration records, registration `pass`, no gaps). This is a forecast: it is the digest the admission runtime derives once v3.62.2 is admitted. It is the canonical-JSON digest of the subject's registration records (`check_admission_closure.registration` and `digest`, the calls `admission_runtime.derive_subject` makes), measured from `main` `a30754a6`, whose `semantics/` tree `4b6f49cd9d17aa97f654a611a2021631454f2681` is v3.62.2's.
- **Subject digest today, from the admitted v3.62.0:** `sha256:a75c540cc65378e88597f2a60ac796e7d65cbc934d260ffaa2b0d38a05b7ab62` (4 records). It also counts `l9.source/repository-registry@1`, which v3.62.1 and v3.62.2 changed. The runtime holds v3.63.0 on those two releases, so this digest is not one to admit.
- **Superseded measurement:** the first cut recorded tree `4c2948d848ee29332fed37cba9276863825660f6` and digest `sha256:316d5a1c40224b7772098b9294a2ae0ec20ee5a9c0930fe69aebf82bcfcb3b16` on `main` `8f25fd24`. An owner record naming that tree would be refused: this pull request's merge changes `semantics/`, so the runtime requires the merge commit to carry exactly the approved tree, and it would carry `9c882e54` instead.
- **Reproduction:** the four bindings are the output of `docs/candidates/specialist-bindings/tools/predict_subject.py` with the four candidate files. `cursor_v2_binding.candidate.yaml` now names `l9.projection/cursor-governance-operating-plane@3` as the predecessor profile, as the ledger does. `records/pr-audit-registration.diff` (sha256 `05c696cf…`) no longer applies at this base because `claude-code@2`, `strategic-planner@2` and `gar@2` were registered after it was drafted; the tool's apply replaces it.
- **Validator:** RC-034 PASS ("14 domain consumer bindings resolve…; 1 binding(s) blocked for activation and 7 for migration by declared unresolved coordinates"). RC-034-NEG PASS (50 negative cases fail closed). No check was added or changed; the RC-034 refusal for a wrong binding set now lists the ids of `DOMAIN_BINDING_IDS`.
### Added-selection review of coding-agent@2 (owner decision)
`docs/candidates/specialist-bindings/tools/binding_equivalence.py --check` exits 0 on this tree: the committed evidence equals a fresh computation.
- 0 of 33 predecessor nodes (`l9.projection/coding-agent-execution@1`) are missing.
- The bound domains add 134 selections. 119 come from source classes that state no authority or identity; 15 are authority-describing (`authority_model`, `actor_registry`, `surface_registry`, `identity_model`).
- Each of the eight bound domains lists `execution_publication_or_merge_authority_grant` under `forbidden`, and every added node is selected by one of them.
- Proposed verdict: the 134 added selections are authority-neutral. This is a proposal. The owner's ADMIT-SUBJECT record for this exact subject is the acceptance; without it `coding-agent@1`'s `added_selection_review` stays open.
### Coordinates left open by this subject
- `pr-audit@1` `predecessor_migration_dispositions`: 33 uncarried `pr-audit@1` nodes (`evidence/pr_audit_equivalence.json`), undecided.
- `cursor@2` `predecessor_correspondence`: undecided. Its `predecessor_profiles` names `l9.projection/cursor-governance-operating-plane@3`; no migration comparison against `@3` has been computed.
### Release placement
The release-sequence gate allows one new directory above every release on the base. `v3.63.0` follows v3.62.2. Order: v3.62.1 (#443), v3.62.2 (#445), then v3.63.0. Quantum-L9/.github#416 and #418 are open and are not in this stack; if #416 is re-cut as a release between v3.62.2 and this one, or the base moves in any other way that touches `semantics/`, the base is merged in (never rebased) and this record is measured again.
## Gate results
- `scripts/validate-semantics.py`: the pull request states the observed result at its head (SC-008 proves this record).
- `check_admission_closure.py --require released`: the pull request states the verdict. `ci_verification` needs Core's required run bound to the head.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **140** semantic YAML files and **53** ADR records; the release cut adds no ADR.
## Admission state
Not admitted; pending the repository owner, and held behind #443 and #445. The AdmissionDecisionPacket `docs/semantic-foundation/v3.63.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT comment. Admitting v3.63.0 admits its whole approved tree.
