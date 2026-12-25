# Semantic Foundation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## Hold

**HELD behind v3.63.0 (Quantum-L9/.github#437). This release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445) and v3.63.0 (#437) are admitted.** The branch contains #437's head, so until #437 is on `main` this pull request's diff includes the whole v3.63.0 candidate. Merging it first would land v3.63.0 without its own decision.

## What this release adds

`l9.requirement-model/global@2`: a typed satisfaction criterion binding in place of the untyped `satisfaction_semantics`, typed evidence obligations, requirement applicability, owner-declared equivalence, same-identity conflict, and acceptance aggregation. Candidate: `docs/candidates/req-sem-v1/` (Quantum-L9/.github#330). Decision record: ADR-054.

`l9.requirement-model/global@1` is unchanged and no consumer selects @2.

The promoted ledger differs from the audited candidate text in three places, listed in ADR-054: `applicability_conditions` is part of a requirement's material content, and the acceptance facts and the reference frame of the cited lines are data instead of comments.

## Order

v3.62.1 is decided first, then v3.62.2, then v3.63.0 (Quantum-L9/.github#437), then this release. The tree and digest in `RELEASE_VALIDATION.md` are measured with v3.63.0 as the predecessor, at #437's head `c392db71`. They hold only while #437 keeps that `semantics/` tree.

## Outstanding unknowns

- Acceptance cases 2a, 2b, 2c and 4 are UNKNOWN.
- `equivalence_declaration.verification_basis_class` is UNKNOWN, so no declaration establishes equivalence yet.
- `evidence_obligation.verifier.declared_verifier_set` is UNKNOWN and has no owner. RC-051 reports it as the one UNKNOWN without an owner; it does not assign one.
- Order independence is proposed, not derived.
- Behavioral witnesses and downstream realization are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
