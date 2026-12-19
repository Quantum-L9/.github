# Semantic Foundation v3.61.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. Its decision record is ADR-053, Proposed and not accepted. The AdmissionDecisionPacket `admission-decision.json` is committed in this directory only after the owner's ADMIT-SUBJECT record.
## What this release adds
One subject, `l9.source/receipt-catalog@1`: a positive definition of evidence reuse in `semantics/receipt_catalog.yaml`. The repository owner decided it ships as a new release after v3.60.0.
- `receipt_kernel.field_semantics.reuse_basis` (optional): the declared material coordinates whose equality makes a prior passing receipt reusable (subject identity, producer or verifier code identity, material execution context) and the key digest.
- `receipt_kernel.currentness.reuse_rule` and `reuse_is_authority: false`: a consumer may treat a passing receipt as current without recomputation only when it re-derives every `reuse_basis` coordinate from its own reads, they equal the declared ones, the receipt digest verifies and the outcome passes. Any miss, unreadable input or tamper means recompute. Reuse is a currentness judgement only, not verification of the claim, and confers no authority; a consumer that reused a receipt does not declare `reuse_basis` on a receipt it emits from that reuse, so such a receipt is never a reuse source.
- `receipt_relations.reusable_as_current_for` and the specialization rule `specialization_declaring_reuse_must_name_its_reuse_basis_fields`.
- `global_rules.verification_must_not_depend_only_on_the_recorded_verdict` stays `true` (three composition schemas pin it as `const: true`). Reuse neither satisfies nor relaxes it: reuse relies on the verification that produced the receipt having met it, and a consumer that must verify the claim does not count reuse as that verification.
- `scripts/validate-semantics.py` RC-050 pins the reuse entries (optional `reuse_basis`, `reuse_is_authority: false`, the relation, the specialization rule, the global rule) with eight rejected mutations.
- Motivating downstream realization, not a dependency: Quantum-L9/l9-ci-core `tools/receipt_reuse.py` (RECEIPT-REUSE).
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- Downstream producer confirmation (stage 8) needs admission: **NOT RUN**.
- Conformance of any producer or consumer (l9-ci-core included) to `reuse_rule` is not claimed.
- The organization evidence age limit (`policies/ORG_INVARIANTS.yaml` `assurance_evidence_maximum_age: P7D`) is unchanged and coexists: reuse does not lift it.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
