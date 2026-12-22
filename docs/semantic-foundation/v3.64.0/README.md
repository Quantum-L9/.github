# Semantic Foundation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

`l9.requirement-model/global@2`: a typed satisfaction criterion binding in place of the untyped `satisfaction_semantics`, typed evidence obligations, requirement applicability, owner-declared equivalence, same-identity conflict, and acceptance aggregation. Candidate: `docs/candidates/req-sem-v1/` (Quantum-L9/.github#330). Decision record: ADR-054.

`l9.requirement-model/global@1` is unchanged and no consumer selects @2.

## Order

v3.62.1 is decided first, then v3.62.2, then v3.63.0 (Quantum-L9/.github#437). The subject commit, tree and digest recorded here are measured again after that (`RELEASE_VALIDATION.md`).

## Outstanding unknowns

- Acceptance cases 2a, 2b, 2c and 4 are UNKNOWN.
- `equivalence_declaration.verification_basis_class` is UNKNOWN, so no declaration establishes equivalence yet.
- `evidence_obligation.verifier.declared_verifier_set` is UNKNOWN and has no owner.
- Order independence is proposed, not derived.
- Behavioral witnesses and downstream realization are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
