# ADR-054 — Admission of v3.64.0: requirement-model@2, typed satisfaction and equivalence

**Status:** Proposed for semantic-foundation v3.64.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`), read by the admission runtime from `docs/semantic-foundation/v3.64.0/admission-decision.json`. That file is committed only after the owner's ADMIT-SUBJECT record.

## Context

`l9.requirement-model/global@1` requires every requirement to carry `satisfaction_semantics` and gives that key no type, criterion, revision or owner. `evidence_requirement` is equally untyped. Every product that evaluates requirements must invent the missing form, and l9-cognitive-runtime records it as a material unknown it may not author. That is the case ADR-010 admits a ledger for. The candidate is `docs/candidates/req-sem-v1/` (Quantum-L9/.github#330; auditor PASS on the candidate document at `eeafd9128652` and `92a011fe6f84`, whose candidate YAML blob `5fd41b0e` is the one promoted here, with the three differences listed below).

## Decision (proposed)

Admit one additive ledger, `semantics/requirement_model_v2.yaml` (`l9.requirement-model/global@2`, `successor_of: l9.requirement-model/global@1`), registered as `l9.source/requirement-model@2`.

- `satisfaction_semantics` is replaced by a required `satisfaction_criterion_binding` to one owner-declared criterion at one exact revision. `evidence_requirement` moves into that criterion's typed evidence obligations. `owner` becomes required. `applicability_conditions` is added, optional.
- Equivalence needs a declaration by the semantic owner of every member and a resolvable verification basis. One id with different material content is a conflict and is never resolved by order.
- Requirement-level results combine into an acceptance result in the existing `hard-constraint@1` outcome domain.

`requirement_model.yaml` keeps its bytes. No profile, source class, compilation stage, composition or consumer binding selects @2, so no consumer migrates.

## Differences from the audited candidate

The auditor's PASS covers the candidate document. The promoted ledger differs from its `successor_document` in these places, and they are put to the owner with this subject:

1. `requirement_identity.material_content` also lists `applicability_conditions`. The candidate added that field to `requirement_entry_contract` and left it out of material content, so two declarations of one id that differed only there would have merged as one requirement, unreported. That contradicts the ledger's own rule `same_identity_conflict_is_reported_never_resolved_by_order`, its `equivalence_basis` entry `scope_and_applicability_conditions`, and `l9.contract/unknown-and-degradation@1` (no silent conflict reconciliation). Such a pair is now a conflict. Every entry field except `id` (the identity) and `source_ref` (the origin) is material content.
2. The five acceptance facts are defined in `acceptance_aggregation.fact_definitions`, the reading of a `condition` in `condition_semantics`, and the revision and files behind every `path:line` in `reference_frame`. The candidate stated all three in YAML comments, which no consumer parses and no digest pins. The definitions restate those comments; no case, result or reference changed. One wording is a reading: the comment's "one has unresolved applicability" is recorded as `a_hard_requirement_has_unresolved_applicability`.
3. RC-051 checks both, reads `reference_frame` for every cited line, and evaluates every UNKNOWN in the ledger: five name their owner, and `evidence_obligation.verifier.declared_verifier_set` is reported as the one with none. No owner is assigned to it here.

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
| Candidate subject commit | the commit that carries this record; the pull request states it |
| Approved `semantics/` tree | `197a804c0302bc89c83b4bb6874d63c3fd25e219` |
| Assumed predecessor | v3.63.0 (Quantum-L9/.github#437 at its head `c392db716454fba55adada3f80c4628fdecd84f5`; open, not admitted; assumed for this measurement) |
| Subject digest | `sha256:70405c44baf82e507b0556403f199b9aaa7d278250d65b959bd069cc8afc8506` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The tree and digest are measured on `main` at `a30754a6` with #437's head `c392db71` merged in and v3.63.0 assumed admitted. This release is held behind v3.62.1 (#443), v3.62.2 (#445) and v3.63.0 (#437). If any of them changes `semantics/` before it is admitted, this record is measured again, and the owner's record names the values measured then.

## Evidence

See `docs/semantic-foundation/v3.64.0/RELEASE_VALIDATION.md`. `scripts/validate-semantics.py` RC-051 pins both ledgers and the relations between them.

## Consequences

- If admitted: a product may bind its requirements to @2 criteria by exact coordinate. Criteria are written by their semantic owners, not here.
- Not claimed: that any compiler, conformance system or product realizes @2. The behavioral witnesses in `docs/candidates/req-sem-v1/WITNESS_MATRIX.md` are NOT RUN.
- Moving the `requirement_resolution` stage to @2 needs its own successor profile, schema and decision.
