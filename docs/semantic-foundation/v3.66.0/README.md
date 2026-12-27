# Semantic Foundation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

Decision record: ADR-061 (Proposed). It closes the five blockers that l9-semantic-compiler-engine's campaign SCE-FULL-PRODUCT-REALIZATION-01 assigns to this repository.

| Blocker | Addition |
|---|---|
| B07 | `l9.binding/python-http-service@1`, the target binding of a service, without Gate |
| B16 | `composition` on an outbound adapter, and `l9.implementation-ir/v4` that carries it: an adapter between two compiled products is declared and generated |
| B10 | `decided_by` on a workflow transition: a named behavior outcome discharges the guard |
| B11 | The validation result `not_applicable`, and the refusal `provider_prohibited` |
| B17 | `l9.binding/provider/postgresql@1` for versions 15 to 19, one primary server |

## Evidence

`docs/candidates/compositional-realization/`: `qualify.py` computes `evidence.yaml` from the compiled Advertising-Bot products. ADR-061 states what it shows and what it does not.

## Order

v3.65.0 is merged on `main` without an `admission-decision.json`, so the highest admitted release is v3.64.0 and the subject of this release contains v3.65.0's 18 items. `RELEASE_VALIDATION.md` gives the subject for both cases.

## Outstanding unknowns

- **Compiler realization: NOT RUN.** The compiler implements none of this yet, and refuses the new topology schema for a product with provider inputs. Owner: `Quantum-L9/l9-semantic-compiler-engine`.
- **A compiled package attests its behavior documents by ref and digest and does not carry them.** A composition needs their text, from the package or the product's repository. Owner: the same.
- **The call of a deciding behavior is undeclared.** `decided_by` names the decision, not who calls it or how its request states the state and the event. Owner: a later Foundation successor, when a compiler generates that call.
- **Runtime qualification of PostgreSQL: NOT RUN.** Its probes stay `not_executed`.
- **Advertising-Bot** names no authentication contract, declares no composition and chooses no ledger provider. Owner: the product.
- **No conformance profile judges a service.** Owner: `Quantum-L9/l9-conformance`. Core does not accept the kind. Owner: `Quantum-L9/l9-ci-core`.
- Consumers of a changed source must rebind after admission. Downstream confirmation and consumer activation are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
