# Release Validation v3.61.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `56e0bb25` plus this candidate, against the admitted v3.60.0 (admission commit `a30491ef6619ab0b2d629d494e86c475b3e0ff59`, `semantics/` tree `2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01`), which the admission runtime resolves as the highest admitted release.

`discover_admission_subject.py` reports status `pass`, no gaps, no `changed_derived_coordinates`, no `required_dependencies` and no `revisions`. The discovered subject is `canonical_sources [l9.source/receipt-catalog@1]`; every other identity kind is unchanged. `--declared` with that subject exits 0.
### Subject: evidence reuse in the receipt catalog
- canonical_sources `l9.source/receipt-catalog@1` (`semantics/receipt_catalog.yaml`, four additive entries: `receipt_kernel.field_semantics.reuse_basis`, `receipt_kernel.currentness.reuse_rule` with `reuse_is_authority: false`, `receipt_relations.reusable_as_current_for`, and the `specialization_contract.rules` entry `specialization_declaring_reuse_must_name_its_reuse_basis_fields`).
- **Candidate subject commits:** `7a72531b71ea2344e250b287edd7b3ffc54115b9`, then the #425 remediation cycle 1 commit (F-425-2 rewording of `reuse_rule`). No other commit changes `semantics/`.
- **Approved semantic tree (candidate):** `semantics/` tree `35c11222edf24ab3407a56178f44a068c4c48fe8`.
- **Subject digest over v3.60.0:** `sha256:4f5a1bc84fd47e279f01b50b31647cd211ccf7c7a23ac5d6c9f12e4341393dbb`, derived by `admission_runtime.derive_subject` (discovery, `subject_document`, `check_admission_closure.registration`, `digest`) at a commit carrying the final `semantics/` bytes; predecessor resolved as v3.60.0, no refusal. The pre-remediation tree `715754e7…` digested to `sha256:29dea907…`; that digest is superseded.
- **Digest cascade:** `receipt_catalog.yaml` is a leaf of the cascade (no derivation records its digest), so no derived coordinate is rebound. Its own derivation `source_artifacts` (invariants, contracts, capabilities) are unchanged.
### Compatibility with admitted law
- `global_rules.verification_must_not_depend_only_on_the_recorded_verdict` stays `true`, as pinned `const: true` by `evidence_assessment_composition.schema.yaml`, `pr_audit_composition.schema.yaml` and `work_state_continuity_composition.schema.yaml`. `reuse_rule` does not reinterpret it: reuse is a currentness judgement, neither satisfies nor relaxes the rule, and is not counted as verification of the claim.
- Consistent with L9-COORD-001, `l9.contract/evidence-and-receipt@1` (material change invalidates reuse), `l9.contract/product-release@1` (no evidence reuse across material candidate change; stale evidence is not current), `l9.pattern/session-projection-cache@1` and the validator fixture "D11 historical receipt reused as current". Detail in ADR-053.
- The payload schemas that describe `receipt_catalog` list required keys and leave other keys open, so the added keys need no schema change.
### Release placement and order
The release-sequence gate allows one new directory above every release on `main`. v3.60.0 is the highest on `main` and is admitted per the admission runtime; this candidate follows it, by the repository owner's decision, and does not change v3.60.0's directory or subject.

**Landing order with the other open candidates (decided 2026-12-18, #425 F-425-1):** #425 (v3.61.0), then #429 (v3.62.0, stacked on #425), then #416 (v3.60.1). #416 changes `semantics/projection_profiles.yaml`, which this record hashes at main's bytes, so the two records are mutually exclusive on one tree. #425 and #429 already form one stack measured against v3.60.0, while #416 carries its own open blockers (no ADMIT-SUBJECT record; the release-sequence gap on `admission-evidence`). #416 is therefore re-cut after #429 lands, above v3.62.0, with its HASHES, MANIFEST and subject regenerated on that tree; it is not merged before then. This record stays valid against `main` alone: `validate-semantics.py` passes on `main` `d039edf3` merged with this head.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record; RC-050 pins the reuse entries and rejects eight mutations).
- `make check`: run by the admission gate.
- `check_admission_closure.py --require released`: the pull request states the verdict. `ci_verification` needs Core's required run bound to the head; `ci_suite:l9-projection-admission` stays unresolved under interim rule A35.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **53** ADR records, including ADR-053 (Proposed).
## Admission state
Not admitted; pending the repository owner. The decision record is ADR-053 (Proposed). The AdmissionDecisionPacket `docs/semantic-foundation/v3.61.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT record. Admitting v3.61.0 admits its whole approved tree.
