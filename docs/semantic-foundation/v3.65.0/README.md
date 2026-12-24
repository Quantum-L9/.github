# Semantic Foundation v3.65.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

- `l9.schema/structural-requirements-ir@1`: the schema of the already declared `l9.structural-requirements-ir/v1`. A closed, target-neutral grammar for the structure a contract requires of a JSON value: required and optional properties, stated openness, types, constants, enumerations, bounds, patterns, one exact date-time format, composition, conditions, local definitions and guarded recursion. What it cannot say is listed in `unresolved`.
- `l9.binding/json-schema-2020-12@2`: maps every construct to an enforcing keyword, never to metadata, and judges an observed schema by its keywords alone.

`l9.binding/json-schema-2020-12@1` is unchanged and nothing selects @2. Decision record: ADR-055.

## Order

**HELD behind v3.64.0 (Quantum-L9/.github#444). This release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445), v3.63.0 (#437) and v3.64.0 (#444) are admitted.** The subject commit, tree and digest in `RELEASE_VALIDATION.md` are measured on #444 at `55fdaa4a`, which contains #437's head. They are measured again if a release below changes `semantics/` before it is admitted.

## Outstanding unknowns

- The solver of the schema's semantic rules is UNKNOWN: no compilation stage consumes `structural_requirements_ir`. Owner: `Quantum-L9/.github`.
- Whether each document states everything its contract requires is decided by the contract's owner, not by the validator.
- Downstream realization of @2 and any product-authored document are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
