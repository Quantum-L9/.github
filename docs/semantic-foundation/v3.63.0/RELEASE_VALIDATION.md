# Release Validation v3.63.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `8f25fd24455a5e57afab437e982a63791dbe0527` plus this candidate, against the admitted v3.62.0 (packet `docs/semantic-foundation/v3.62.0/admission-decision.json`, admission merge `218057b03a76f7af51cf51f5cc647831b1de772e`).

`discover_admission_subject.py` reports status `pass`, no gaps, no required dependencies, no unclassified changes and no revisions. The `--declared` re-check of the discovered subject exits 0.
### Subject: four specialist domain-consumer bindings
- canonical_sources `l9.source/domain-consumer-bindings@1` (`semantics/domain_consumer_bindings.yaml`, four appended bindings).
- **Subject digest:** `sha256:316d5a1c40224b7772098b9294a2ae0ec20ee5a9c0930fe69aebf82bcfcb3b16` (2 registration records, registration `pass`, no gaps), the canonical-JSON digest of the subject's registration records (`docs/candidates/founder-decisions/tools/subject_digest.py` at commit `8646e10e1d44b085b4280f6cabc5c626eb7e9201`).
- **Approved semantic tree (candidate):** `semantics/` tree `4c2948d848ee29332fed37cba9276863825660f6` at commit `8646e10e1d44b085b4280f6cabc5c626eb7e9201`. The release-record commits change no `semantics/` file.
- **Reproduction:** the registration is the output of `docs/candidates/specialist-bindings/tools/predict_subject.py` run on `main` `8f25fd24` with the four candidate files, applied unchanged. `records/pr-audit-registration.diff` (sha256 `05c696cf…`) no longer applies at this base because `claude-code@2`, `strategic-planner@2` and `gar@2` were registered after it was drafted; the tool's apply replaces it.
- **Validator:** RC-034 PASS ("14 domain consumer bindings resolve…; 1 binding(s) blocked for activation and 7 for migration by declared unresolved coordinates"). RC-034-NEG PASS (50 negative cases fail closed). No check was added or changed.
### Added-selection review of coding-agent@2 (owner decision)
`docs/candidates/specialist-bindings/tools/binding_equivalence.py --check` exits 0 at `main` `8f25fd24`: the committed evidence equals a fresh computation.
- 0 of 33 predecessor nodes (`l9.projection/coding-agent-execution@1`) are missing.
- The bound domains add 134 selections. 119 come from source classes that state no authority or identity; 15 are authority-describing (`authority_model`, `actor_registry`, `surface_registry`, `identity_model`).
- Each of the eight bound domains lists `execution_publication_or_merge_authority_grant` under `forbidden`, and every added node is selected by one of them.
- Proposed verdict: the 134 added selections are authority-neutral. This is a proposal. The owner's ADMIT-SUBJECT record for this exact subject is the acceptance; without it `coding-agent@1`'s `added_selection_review` stays open.
### Coordinates left open by this subject
- `pr-audit@1` `predecessor_migration_dispositions`: 33 uncarried `pr-audit@1` nodes (`evidence/pr_audit_equivalence.json`), undecided.
- `cursor@2` `predecessor_correspondence`: undecided.
### Release placement
The release-sequence gate allows one new directory above every release on the base. `v3.63.0` follows the admitted v3.62.0. Quantum-L9/.github#416 (v3.60.1) and #418 are open and are not in this stack. If the base moves, the base is merged in (never rebased) and this record re-measured.
## Gate results
- `scripts/validate-semantics.py`: the pull request states the observed result at its head (SC-008 proves this record).
- `check_admission_closure.py --require released`: the pull request states the verdict. `ci_verification` needs Core's required run bound to the head.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **140** semantic YAML files and **53** ADR records; the release cut adds no ADR.
## Admission state
Not admitted; pending the repository owner. The AdmissionDecisionPacket `docs/semantic-foundation/v3.63.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT comment. Admitting v3.63.0 admits its whole approved tree.
