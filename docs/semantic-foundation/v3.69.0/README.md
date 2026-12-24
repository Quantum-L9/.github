# Semantic Foundation v3.69.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). The number is provisional: it is the first one no open pull request holds, and it changes when the releases below land. Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

- ProductKind `website`: public web retrieval of a published site artifact, with no L9 runtime.
- `semantics/website_archetypes.yaml` with `l9.website-archetype/static-client-site@1`.
- `l9.binding/astro-static-website@1`, the one target binding of the kind, and the technology `astro`.
- RC-055: every admitted kind must be known to every ledger that decides by kind.

Node, Dependency and the Memory exception are unchanged. Decision record: ADR-058.

## Order

**HELD behind v3.62.1 (#443), v3.62.2 (#445), v3.62.3 (#416) and the compiler releases numbered from v3.63.0.** It is cut from #416's head and measured again on the release directly below it.

## Outstanding unknowns

- Realization: `l9.implementation-ir/v2` cannot represent a route or a page, so the binding states `realization.status: unknown`. Owner: `Quantum-L9/.github`.
- The compiler must pin this release and the new catalog before any product can lock against it. Owner: `Quantum-L9/l9-semantic-compiler-engine`.
- No `core` conformance profile is scoped to the new archetype. Owner: `Quantum-L9/l9-conformance`.
- The site's effect class (U-03) and its content. Owner: `Quantum-L9/Website-Bot`.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
