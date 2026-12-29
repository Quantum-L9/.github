# Admission candidate: `l9.fixture-profile/core@2` (v3.67.1)

Status: **candidate, not admitted. Do not merge without the owner's ADMIT-SUBJECT record and the
decision packet on this pull request.** Nothing in this directory admits or signs anything.

## Subject

| Item | Value |
| --- | --- |
| Candidate release | v3.67.1, `docs/semantic-foundation/v3.67.1/` |
| Subject commit | `a537a58b` |
| Highest admitted release | v3.67.0 (admission merge `4926bd02f15716e07e472630a59b0eded081c198`), read as ADMITTED by `admission_runtime` |
| Candidate `semantics/` tree | `157fdbe7b1499778da233dba745182ac0c471e69` |
| Only `semantics/` change | one entry under `source_classes.conformance_profiles.admitted_profiles` |
| Profile | `l9.fixture-profile/core@2`, class `core`, for kind `dependency` and archetype `l9.dependency-archetype/semantic-subsystem@1` |
| Profile bytes | `Quantum-L9/l9-conformance` `71ea0ded0b9ce43b236ce725e3e603ad0333b0c2` `l9_conformance/catalog/fixture-profile-core-2.yaml`, `sha256:4a8bd5aaf45dad4c6edbda665ab196c2ae4e7ef8a1c435d6f55c0d0baceb68e3` (the same bytes as in release v0.4.0) |
| Subject digest | `sha256:38fb71e0ddb60d91f7f189bd347b0ceb9e51f7e3e973b1cde7e4ca76a84db674` |

The profile carries two obligations: a dependency does not register with the Gate implicitly
(`static_inspection`), and it is an installable artifact (`external_runtime_evidence`). Its two rulings
were accepted with l9-conformance #42 (ADR-003).

## Order

The owner's line has to be posted while this pull request is open, and the decision packet committed
here, before the merge. #489 (v3.68.0) edits the same file. If it lands first, this candidate has to be
cut and signed again under a later number.

## Evidence

- `ops/admit-profiles.py apply` at l9-conformance `71ea0ded`: every check passed, `proposed` as v3.67.1,
  and the semantic validator passed. [`evidence/apply-71ea0ded.json`](evidence/apply-71ea0ded.json).
- The profile cites its law at `.github` v3.64.0. `product_kinds.yaml` and `dependency_archetypes.yaml`
  are unchanged since. `binding_catalog.yaml` has additions, and the two bindings the profile cites are
  equal in both.
- The compiled Advertising-Bot core meets both obligations under l9-conformance 0.4.0
  (`docs/campaigns/CONF-COMPOSED-PRODUCT-01/` there). That receipt is a rehearsal until this admission.

## Limits

- [`evidence/birth-requirements.json`](evidence/birth-requirements.json) was compiled by
  l9-semantic-compiler-engine 0.24.0 from a **scratch copy** of Advertising-Bot's topology (l9-wip
  `33f827dd`) that declares core@2. The published topology does not declare it yet, and it declares no
  `repository.birth_class`.
- l9-conformance recognises a `.github` release only after pinning it, so no receipt is canonical until
  it pins v3.67.1 and releases again.
