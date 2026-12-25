# Semantic Foundation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

One subject, five parts. The first four were each first cut as a release of their own.

| Part | Origin | Decision record | What it unlocks |
|---|---|---|---|
| Consumer bindings `pr-audit@1`, `coding-agent@2`, `claude-code@3` and `cursor@2` | Quantum-L9/.github#437 | no ADR; "Consumer bindings" below | The PR-audit skill gets a domain binding, and the coding agent, Claude Code and Cursor can rebind to the current domain projections |
| `l9.requirement-model/global@2` | #444 | ADR-054 | A product can bind each requirement to one exact criterion of its owner, with typed evidence |
| ProductKind `website`, archetype `static-client-site@1` and `l9.binding/astro-static-website@1` | #460 | ADR-058 | A client website can be stated as a product and resolves to one kind, archetype and target binding |
| Strategic Plan initialization, digest coverage, Current Meta View source and Strategic Authority reference | #457 | no ADR; "Strategic Plan" below | A first authoritative Strategic Plan can be stated, its digests checked and its authority reference resolved |
| ProductKind `service` and archetype `standalone-service@1` | the owner's request of 2026-12-25 | ADR-059 | A product that runs on its own outside Gate, such as Command Center or SEO-Bot, can state its kind and topology. Nothing generates one yet |

The parts add or extend. `RELEASE_VALIDATION.md` lists the five declared revisions.

### Consumer bindings

Appended to `semantics/domain_consumer_bindings.yaml`. Candidates and evidence: `docs/candidates/specialist-bindings/`.

- `coding-agent@2` records the added-selection review of `coding-agent@1` as done. Admitting this release is the owner's acceptance of that review (`RELEASE_VALIDATION.md`).
- `pr-audit@1` and `cursor@2` keep one declared unresolved coordinate each. Both block `consumer_migration` only.
- Every binding declares `binding_grants_permissions: false` and `action_authority: externally_resolved`.

### Strategic Plan

- **Initialization.** The first revision of a Plan lineage is the revision without `predecessor_revision_ref`, and a lineage has at most one. Its candidate binds the declared `absent_revision` as predecessor. The absent revision is never a revision and is never admitted as a graph.
- **Digest coverage.** `graph_digest`, `candidate_digest`, `episode_digest` and `closure_digest` are each the `semantic_digest` of their document without that one field.
- **Current Meta View.** An episode names one composed projection by its composition profile ref and `composition_digest`. An episode without one is not expressible.
- **Strategic Authority reference.** `strategic_authority_ref` resolves to `l9.authority/strategic`, the authority itself, and any other value is unresolved. Resolving it proves no grant. A grant is one explicit human decision that admits one exact revision candidate. There is no standing grant, and no agent may grant or originate Strategic Authority. The definition of Strategic Authority is unchanged.

## One release for five parts

A release admits its whole approved `semantics/` tree, and its subject names everything that changed (`.claude/skills/l9-projection-admission/references/subject-closure.md`). No rule limits a release to one decision; ADR-048 and v3.63.0 decided the same case.

The owner admits or refuses all five together. If one is refused, the others are cut again without it.

## Order

This release follows v3.63.0 (#461) and is built on its head. **It must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.63.0 is admitted.** The digest in `RELEASE_VALIDATION.md` assumes v3.63.0 admitted with `semantics/` tree `df4fd546b830fc64f8b89f1ff216be401998ed04`.

The v3.63.0 record reserves ADR-054 and RC-051 for #444. They are used here for that part.

## Outstanding unknowns

- `pr-audit@1`: 33 of the 96 `l9.projection/pr-audit@1` nodes are carried by no bound domain. Owner: the repository owner.
- `cursor@2`: whether the host binding replaces `l9.projection/cursor-governance-operating-plane@3`. Owner: the repository owner.
- `requirement-model@2`: acceptance cases 2a, 2b, 2c and 4, `verification_basis_class`, and `declared_verifier_set`, which has no owner. Order independence is proposed, not derived.
- Website realization: no admitted ImplementationIR represents a route or a page, so the binding states `realization.status: unknown`. Owner: `Quantum-L9/.github`. The site's effect class and content belong to `Quantum-L9/Website-Bot`.
- Service: no target binding is admitted, and the topology schema declares no shape for a relationship entry. Owner: `Quantum-L9/.github`. Which product is a service is each product owner's decision.
- Both kinds: the compiler must pin this release and the two new catalogs, and must enforce the service's entry modes and authentication contract. Owner: `Quantum-L9/l9-semantic-compiler-engine`. Core accepts only `node` and `dependency` today. Owner: `Quantum-L9/l9-ci-core`. No conformance profile is scoped to either archetype. Owner: `Quantum-L9/l9-conformance`.
- Strategic Plan: which composed projection a Plan Keeper names when it consumes several, how a consumer records and verifies the human decision, and which human may decide for a scope.
- Consumers of a changed source, `authority_model.yaml` first among them, must rebind after admission, because its digest changes.
- Downstream confirmation, behavioral witnesses and consumer activation are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority, and no Strategic Authority.
