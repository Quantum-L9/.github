# Release Validation v3.61.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `56e0bb25` plus this candidate, against the admitted v3.60.0 (admission commit `a30491ef6619ab0b2d629d494e86c475b3e0ff59`, `semantics/` tree `2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01`), which the admission runtime resolves as the highest admitted release.

`discover_admission_subject.py` reports status `pass`, no gaps, no `changed_derived_coordinates`, no `required_dependencies` and no `revisions`. The discovered subject is `canonical_sources [l9.source/receipt-catalog@1]`; every other identity kind is unchanged. `--declared` with that subject exits 0.
### Subject: evidence reuse in the receipt catalog
- canonical_sources `l9.source/receipt-catalog@1` (`semantics/receipt_catalog.yaml`, four additive entries: `receipt_kernel.field_semantics.reuse_basis`, `receipt_kernel.currentness.reuse_rule` with `reuse_is_authority: false`, `receipt_relations.reusable_as_current_for`, and the `specialization_contract.rules` entry `specialization_declaring_reuse_must_name_its_reuse_basis_fields`).
- **Candidate subject commit:** `7a72531b71ea2344e250b287edd7b3ffc54115b9`. The release-cut commit changes no `semantics/` file.
- **Approved semantic tree (candidate):** `semantics/` tree `715754e7af4e4f291b89b0d53e66d4967679f020`.
- **Subject digest over v3.60.0:** `sha256:29dea9076313578dc4291a84b0135e7fc0e5b76895857ce143d9d96a3a7559fc`, derived by `admission_runtime.derive_subject` (discovery, `subject_document`, `check_admission_closure.registration`, `digest`) at the candidate subject commit; predecessor resolved as v3.60.0, no refusal.
- **Digest cascade:** `receipt_catalog.yaml` is a leaf of the cascade (no derivation records its digest), so no derived coordinate is rebound. Its own derivation `source_artifacts` (invariants, contracts, capabilities) are unchanged.
### Compatibility with admitted law
- `global_rules.verification_must_not_depend_only_on_the_recorded_verdict` stays `true`, as pinned `const: true` by `evidence_assessment_composition.schema.yaml`, `pr_audit_composition.schema.yaml` and `work_state_continuity_composition.schema.yaml`; `reuse_rule` states that reuse satisfies it.
- Consistent with L9-COORD-001, `l9.contract/evidence-and-receipt@1` (material change invalidates reuse), `l9.contract/product-release@1` (no evidence reuse across material candidate change; stale evidence is not current), `l9.pattern/session-projection-cache@1` and the validator fixture "D11 historical receipt reused as current". Detail in ADR-053.
- The payload schemas that describe `receipt_catalog` list required keys and leave other keys open, so the added keys need no schema change.
### Release placement and order
The release-sequence gate allows one new directory above every release on `main`. v3.60.0 is the highest on `main` and is admitted per the admission runtime; this candidate follows it, by the repository owner's decision, and does not change v3.60.0's directory or subject.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `make check`: run by the admission gate.
- `check_admission_closure.py --require released`: the pull request states the verdict. `ci_verification` needs Core's required run bound to the head; `ci_suite:l9-projection-admission` stays unresolved under interim rule A35.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **53** ADR records, including ADR-053 (Proposed).
## Admission state
Not admitted; pending the repository owner. The decision record is ADR-053 (Proposed). The AdmissionDecisionPacket `docs/semantic-foundation/v3.61.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT record. Admitting v3.61.0 admits its whole approved tree.
