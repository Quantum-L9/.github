# Semantic Foundation v3.63.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

| Decision | Addition |
|---|---|
| ADR-055 | A schema for the declared `l9.structural-requirements-ir/v1`, and `l9.binding/json-schema-2020-12@2`, which maps every construct of it to an enforcing keyword |
| ADR-056 | Optional ProductTopology fields for the inputs of the admitted provider evaluation, and for the port or adapter that carries a pattern obligation |
| ADR-057 | `l9.schema/behavior-contract@1`, `l9.schema/implementation-ir@3`, and `python-behavior@1`, `python-gate-node@2` and `python-dependency-package@2`, by which a compiler can generate stated behavior |

Every existing binding and IR schema is unchanged. The topology schema is revised in place, additively. A topology that uses none of the new fields keeps its digest, its validity and its outcomes. Nothing selects a new binding unless a product names it.

## One release for three decisions

The three were first cut as three releases (Quantum-L9/.github#450, #451, #452). They are one release here, with one subject and one owner decision:

- A release admits its whole approved `semantics/` tree, and its subject names everything that changed (`.claude/skills/l9-projection-admission/references/subject-closure.md`). No rule limits a release to one decision.
- ADR-048 decided the same case: v3.57.0 carried two disjoint additions, and the union was the release subject.

The consequence is that the owner admits or refuses all three together. If one is refused, the others are cut again without it.

## Order

v3.62.1 (#443), v3.62.2 (#445) and v3.62.3 (#416) are admitted. The commit, tree and digest in `RELEASE_VALIDATION.md` are measured on `main` `d1caeeb889284e907abd078a666d02e0096acf13`, where v3.62.3 is the highest admitted release. This release must not merge before the owner's own ADMIT-SUBJECT record.

## Not in this release

v3.62.3 is the direct predecessor. This release contains no file and no semantics of Quantum-L9/.github#437 or #444, and ADR-054 and RC-051 stay reserved for #444. #437, #444 and #457 are numbered again after this release.

## Outstanding unknowns

- The solver of the semantic rules of `structural-requirements-ir@1`: no compilation stage consumes that IR. Owner: `Quantum-L9/.github`.
- D2-EVAL-10 names the deployed server version. The declared one is read in its place until a runtime receipt records it (ADR-056, "Put to the owner"). Owner: the repository owner.
- Whether a durable refusal may commit a receipt under `l9.pattern/atomic-state-receipt-journal-outbox@1` (ADR-057). Owner: the repository owner.
- Whether a packet identity becomes a context field, and where an `authorization_ref` comes from (ADR-057). Owner: `Quantum-L9/.github`.
- Whether the Gate SDK states which tenant values a caller supplied (ADR-057). Owner: `Quantum-L9/Gate_SDK`.
- No product declares any of this yet, and no compiler run on this release is recorded here. Owners: each product, and `Quantum-L9/l9-semantic-compiler-engine`.
- Conformance of generated behavior and runtime qualification of any provider are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority. It admits no product behavior and no provider.
