# L9 `.github` Product-Compilation Architecture ADR Pack

Status: **REPLACEMENT CANDIDATE / RELEASE-READY**

This ADR pack formalizes how `Quantum-L9/.github` acts as the organization-level semantic authority for product topology, product compilation, and shared architecture semantics. It governs canonical meaning and compiler inputs, not product runtime implementation.

## North-star equation

```text
ProductTopology
    -> ProductKind + Archetype Resolution
    -> Requirement Closure
    -> Semantic Resolution
    -> Contracts / Laws / Conformance
    -> Architecture / Ports / Adapters / Relationships
    -> Technology / Provider Bindings
    -> ProductManifest
    -> Implementation IR
    -> Target Artifacts
```

## ADRs

- ADR-001: `.github` as the L9 global semantic authority
- ADR-002: One flat canonical semantic surface and one global contract catalog
- ADR-003: ProductTopology as the first-class product contract
- ADR-004: Requirement and resolution algebra
- ADR-005: Capability -> architecture -> port semantic resolution
- ADR-006: Technology binding after semantic resolution
- ADR-007: Conformance requirements and independent correctness
- ADR-008: ProductManifest as proof-carrying resolved realization
- ADR-009: Contract wiring, projections, compilation profiles, and invalidation
- ADR-010: Ownership boundaries and anti-recipe constraint
- ADR-011: ProductKind from canonical consumption and deployment
- ADR-012: Identity as a first-class topology primitive
- ADR-013: Global actor and surface identity registries
- ADR-014: Strategic Cognition in the Reasoning Plane
- ADR-015: Strategic Plan semantic model
- ADR-016: Strategy semantic root closure
- ADR-017: Federated authority graphs and Strategic Plan Graph representation
- ADR-018: Strategic planning cognition artifact representations
- ADR-019: Architecture intelligence projection and source-namespaced composition
- ADR-020: Coding-agent execution projection payload schema and forbidden-constraint criteria
- ADR-021: Producer-emitted projection contract and consumer-committed bundles
- ADR-022: PR-audit projection, source-namespaced composition, payload schemas, and validator closure
- ADR-023: Operating-plane @2 as a declared major-version successor, and PROJECTION-014 exact selection removal
- ADR-024: Artifact header field semantics as source declarations
- ADR-025: Admission of the v3.28.0 projection and composition profile pairs
- ADR-026: Manifest interface surface and the Python Gate Node target binding
- ADR-027: Structural contract for l9.implementation-ir/v1
- ADR-028: Single-kind architecture pattern fields
- ADR-029: Strategic Value Foundation and Catalog-Declared Composition Provenance Criteria
- ADR-030: Game Theory Core: Conditional Strategic Interaction
- ADR-031: Strategic Value and Game Theory Interaction Composition Contract
- ADR-032: Source-Class Payload Dispatch Successors for Three Projection Pairs
- ADR-033: Domain Projection Architecture v1: Eight Domain Projections, Six Domain Consumer Bindings, and Qualitative Strategic Value and Signal Law
- ADR-034: Integration Accountability and the Technical Coordination Role
- ADR-035: Bounded Decision Autonomy and Material Decision Escalation
- ADR-036: Technical Coordination Role Projection
- ADR-037: Structural contracts for l9.fixture-ir/v1, l9.conformance-ir/v1 and l9.harness-surface/v1
- ADR-038: Datastore capability semantics and provider bindings
- ADR-039: Factory-born repository registration
- ADR-040: Organization-complete repository registry
- ADR-041: Claude Code Surface Correction and Admission of v3.44.0
- ADR-042: Manus Host Admission and v3.45.0
- ADR-043: Independent Audit Law and the Auditor Execution Projection
- ADR-044: Admission of v3.47.0: the stage-provider-bindings@2 Successor
- ADR-045: Admission of v3.48.0: the ChatGPT Actor and the chatgpt-web Surface
- ADR-046: Cumulative Admission of v3.55.0 (v3.49.0–v3.55.0) and Forward Admission of the F-HIST-01 Identities
- ADR-047: Autonomy Activation Successors: technical-coordination@2 and cursor-governance-operating-plane@3
- ADR-048: Admission of v3.57.0: fixture-ir@2 and CNV-17 product_authored_source (Proposed)
- ADR-049: Admission of v3.57.1: the gate-sdk-transport identifier correction (Proposed)
- ADR-050: Admission of v3.58.0: implementation-ir@2 consumer_owned composition root (Proposed)
- ADR-051: Admission of v3.59.0: autonomy@1 and technical-coordination@3 (Proposed)
- ADR-052: Admission of v3.60.0: gar@2 and strategic-planner@2 consumer bindings (Proposed)
- ADR-053: Admission of v3.61.0: evidence reuse in the receipt catalog (Proposed)
- ADR-054: Admission of v3.64.0: requirement-model@2, typed satisfaction and equivalence (Proposed)
- ADR-055: Admission of v3.63.0: structural-requirements-ir@1 and json-schema-2020-12@2 (Proposed)
- ADR-056: Provider inputs and pattern role refs in the ProductTopology (v3.63.0, Proposed)
- ADR-057: Behavior contracts and the bindings that generate behavior (v3.63.0, Proposed)
- ADR-058: Website is a ProductKind, realized by one static-site target binding (v3.64.0, Proposed)
- ADR-059: Service is a ProductKind, outside the Constellation (v3.64.0, Proposed)
- ADR-060: GAR binds four domain successors, and an owner's declaration registers a capability (v3.65.0, Proposed)
- ADR-061: Compiled products compose, and a service gets a target binding (v3.66.0, Proposed)
- ADR-062: A website is realized from one product-owned contract by the successor of its target binding (v3.67.0, Proposed)
- ADR-063: PR Audit binds only domains, and one domain successor carries the terms audits cite (v3.68.0, Proposed)
- ADR-064: An agent with discretion must look for, weigh and use the capabilities that exist (v3.70.0, Proposed)

ADR-001 through ADR-064 are the global semantic decisions. They live in this
directory because this repository owns that law.

## Domain decisions

[`template.md`](./template.md) is for a decision a domain repository makes
about its own capability. Copy it into that repository's `docs/adr/` and
number it in that repository's sequence. A domain record sits next to the
code it governs. It does not replace a ledger in `semantics/`.

When the same decision would otherwise be remade in every product, it belongs
here as global law ([ADR-010](./ADR-010-ownership-boundaries-no-recipes.md)),
registered in `semantics/canonical_sources.yaml`.

Write a domain ADR when a decision:

- Changes a public contract that repository owns
- Introduces, replaces, or retires a dependency, provider, or kernel
- Establishes a convention other teams are expected to follow inside that boundary
- Reverses or supersedes a prior decision in that repository

Skip it for a routine bug fix, a dependency bump, or anything a single revert
undoes.

1. Copy [`template.md`](./template.md) to `docs/adr/NNNN-short-title.md` in the
   repository that owns the decision.
2. Fill in every section. Leave `Considered Options` even when only one option
   was viable, and record why the others were rejected.
3. Set `Status: Proposed` and open a pull request. Acceptance follows discussion
   of the tradeoffs.
4. When a later ADR reverses an earlier one, keep the old file. Set its status
   to `Superseded by ADR-NNNN` and link both directions.

## Relationship to CANONICAL_LAW.md

These ADRs record why global semantic law was admitted. Workspace policy for
agent conduct and symlink wiring stays in
[`CANONICAL_LAW.md`](https://github.com/Quantum-L9/Cursor-Governance/blob/main/CANONICAL_LAW.md)
in `Quantum-L9/Cursor-Governance`. A semantic ledger is edited in `semantics/`.
A workspace rule is edited in that policy file.
