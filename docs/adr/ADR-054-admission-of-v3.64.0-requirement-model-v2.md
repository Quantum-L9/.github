# ADR-054 — Admission of v3.64.0: requirement-model@2, typed satisfaction and equivalence

**Status:** Proposed for semantic-foundation v3.64.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`), read by the admission runtime from `docs/semantic-foundation/v3.64.0/admission-decision.json`. That file is committed only after the owner's ADMIT-SUBJECT record.

## Context

`l9.requirement-model/global@1` requires every requirement to carry `satisfaction_semantics` and gives that key no type, criterion, revision or owner. `evidence_requirement` is equally untyped. Every product that evaluates requirements must invent the missing form, and l9-cognitive-runtime records it as a material unknown it may not author. That is the case ADR-010 admits a ledger for. The candidate is `docs/candidates/req-sem-v1/` (Quantum-L9/.github#330; auditor PASS on the candidate document at `eeafd9128652` and `92a011fe6f84`, whose candidate YAML blob `5fd41b0e` is the one promoted here).

## Decision (proposed)

Admit one additive ledger, `semantics/requirement_model_v2.yaml` (`l9.requirement-model/global@2`, `successor_of: l9.requirement-model/global@1`), registered as `l9.source/requirement-model@2`.

- `satisfaction_semantics` is replaced by a required `satisfaction_criterion_binding` to one owner-declared criterion at one exact revision. `evidence_requirement` moves into that criterion's typed evidence obligations. `owner` becomes required. `applicability_conditions` is added, optional.
- Equivalence needs a declaration by the semantic owner of every member and a resolvable verification basis. One id with different material content is a conflict and is never resolved by order.
- Requirement-level results combine into an acceptance result in the existing `hard-constraint@1` outcome domain.

`requirement_model.yaml` keeps its bytes. No profile, source class, compilation stage, composition or consumer binding selects @2, so no consumer migrates.

## Admitted undecided

Admission records these as UNKNOWN or proposed. It does not decide them, and a later decision is a successor, never an edit:

- acceptance cases 2a, 2b, 2c and 4;
- the class of an equivalence verification basis (`verification_basis_class`);
- whether an evidence obligation may name a trusted verifier set, which has no assigned owner;
- order independence of aggregation and of canonicalization (`status: proposed`).

## Relation to `l9.contract/requirement-resolution@1`

That contract requires `satisfaction_semantics`. This record reads the @2 criterion binding as the typed form of that required content, not as its removal. No admitted line states that reading, so it is put to the owner with this subject. The contract is unchanged.

## Subject

| Item | Value |
|---|---|
| Release | v3.64.0 |
| Candidate subject commit | `ebeddc63a57a9828b05bea8d4f973de2c2b841df` |
| Approved `semantics/` tree | `933d1b9f3f37110ed17f30504705cea6af1f2390` |
| Assumed predecessor | v3.62.2 (registered on `main` at `5d5f78c9`, not yet admitted; assumed for this measurement) |
| Subject digest | `sha256:f6864179e14e76ed0e2b1e254c4249ead5cd006a68ce769f9e80d7e865af1d32` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The tree and digest are measured on `main` at `5d5f78c9` with v3.62.2 assumed admitted. They are measured again after v3.62.1, v3.62.2 and v3.63.0 (Quantum-L9/.github#437) are decided, and the owner's record names the values measured then.

## Evidence

See `docs/semantic-foundation/v3.64.0/RELEASE_VALIDATION.md`. `scripts/validate-semantics.py` RC-051 pins both ledgers and the relations between them.

## Consequences

- If admitted: a product may bind its requirements to @2 criteria by exact coordinate. Criteria are written by their semantic owners, not here.
- Not claimed: that any compiler, conformance system or product realizes @2. The behavioral witnesses in `docs/candidates/req-sem-v1/WITNESS_MATRIX.md` are NOT RUN.
- Moving the `requirement_resolution` stage to @2 needs its own successor profile, schema and decision.
