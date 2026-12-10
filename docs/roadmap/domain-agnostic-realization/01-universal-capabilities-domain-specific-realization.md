—-
Universal capabilities, domain-specific realization

I found existing semantic law that supports the principle, but I have not found an explicit invariant that fully expresses your strategic intent.

There is an important distinction between permitting cross-domain reuse and establishing cross-domain reusability as a positive architectural design obligation.

Your principle addresses the latter.

1. Existing Foundation semantics

Existing authority	What it already establishes
L9-SCOPE-001	Generalized global law and originating domain semantics retain separate ownership
L9-OWNER-001	Consuming or implementing another owner’s semantics does not transfer ownership
L9-IDENTITY-001	Semantic identity survives changes in representation, provider and implementation
L9-COMPAT-001	Compatibility must be established through applicable contracts
L9-SVQ-002	Realized compounding requires evidence of later consumption producing additional net objective improvement
l9.domain-projection-model/global@1	Reusable semantic domains exist independently of runtime consumers

These are already established in invariants.yaml⁠ and domain_projection_model.yaml⁠. GitHub +2

Together, they establish much of the semantic infrastructure needed to build COG, OPS and SCU as portable capabilities.

What they do not explicitly establish is the obligation to separate a reusable capability’s fundamental behavior from the incidental characteristics of its first application domain.

2. The closest existing architectural decision is ADR-010

ADR-010 — Formalize reusable law, not node recipes⁠

Status: Accepted.

Its design target is:

A small formal kernel with large compositional leverage.

It establishes that global semantic additions should eliminate recurring decisions across future Nodes without taking ownership away from domain semantic owners. GitHub

This is extremely aligned with your vision.

However, ADR-010 governs the evolution of the Semantic Foundation itself. Your proposed principle governs the architecture of the capabilities built using that Foundation.

ADR-010	Your proposed principle
Formalize reusable semantic law	Realize reusable capabilities
Avoid repeating semantic decisions	Avoid repeating implementations
Preserve domain ownership	Preserve domain independence
Compound semantic leverage	Compound ecosystem capability leverage

They are complementary, not identical.

3. Challenge whether this deserves a new invariant

An architectural principle must earn its constitutional place through a failure that existing invariants do not prohibit.

Consider this negative witness:

An engineer builds three cognitive preparation engines:

* One for software engineering.
* One for revenue operations.
* One for business operations.

Each has its own semantic owner, valid contracts, appropriate authorization and conformant implementation.

All three independently implement the same fundamental cognitive preparation calculus.

They could satisfy the existing ownership, identity and compatibility invariants while creating unnecessary duplication and preventing shared improvements.

That is the missing architectural obligation.

However, I would not mandate that every capability must be universal. Some capabilities are genuinely domain-specific.

The obligation should apply where the underlying capability meaning is demonstrably domain-independent.

4. Proposed principle: Capability Generality

I would separate the strategic doctrine from its enforceable architectural expression.

Strategic doctrine

Build universal capabilities. Apply them first to L9. Let future domains inherit their value rather than reimplement it.

Candidate architectural invariant

A capability whose fundamental semantics are independent of an application domain must not couple those semantics or their realization to incidental characteristics of a particular consuming domain. Domain-specific meaning shall remain with its authoritative owner and be composed through declared compatible contracts.

Provisional identifier: L9-GENERALITY-001.

This identifier and statement are proposals, not admitted law.

Why each clause matters

Clause	Failure prevented
Fundamental semantics are domain-independent	Premature generalization of genuinely specialized capabilities
Must not couple to incidental domain characteristics	Hardcoded first-consumer assumptions
Domain-specific meaning remains with its owner	Centralization of unrelated business knowledge
Composition through compatible contracts	Superficial reuse without semantic integrity

This is stronger and more testable than merely instructing architects to make software reusable.

5. The future-domain flywheel

Every future domain should be able to consume COG without rebuilding cognitive preparation, SCU without rebuilding strategic utilization, and OPS without rebuilding the underlying capability-access machinery.

Importantly, L9-SVQ-002 already establishes that potential reuse alone is not evidence of realized compounding. We would still need to demonstrate that later consumers actually benefit.

6. Where this belongs

I would target the smallest appropriate upstream expression.

Artifact	Proposed disposition
invariants.yaml	Candidate Capability Generality invariant
architecture_rules.yaml	Applicable architecture and conformance interpretation
capabilities.yaml	Reuse existing capability identity, ownership and scope semantics
product_topology.schema.yaml	Extend only if existing declarations cannot express applicable boundaries
Product-specific semantic roots	Express and demonstrate compliance
Strategic roadmap	Retain the broader strategic doctrine

No new semantic domain, capability catalog or standalone ledger is justified at this point.

7. Regarding the roadmap in PR #1844

I confirmed that PR #1844⁠ merged on December 10, 2026.

However, GitHub identifies it as the FR-M2 binding fold, superseding #1799. Its reported six changed files concern factory reliability, binding gates and test fixtures. The visible file list does not contain docs/roadmap/l9. GitHub +1

I also attempted to retrieve the roadmap directory directly, with both lowercase and uppercase paths, but neither was accessible.

There may be a neighboring PR containing the roadmap, or a repository revision that my retrieval tools have not exposed. I cannot yet verify which one.

The Authority Resolver skill loader was unavailable, so this review establishes the closest matching semantics in the accessible Foundation sources, not an exhaustive revision-bound absence proof.

My recommendation: consider Capability Generality for global admission alongside SCU. They govern complementary aspects of the same flywheel.

Principle	Strategic responsibility
Capability Generality	Build capabilities so multiple domains can reuse them
Strategic Capability Utilization	Ensure agents optimally utilize those capabilities
Existing Strategic Value compounding law	Establish evidence that their reuse actually creates additional value

Build once where the semantics are universal. Compose wherever compatible. Optimize utilization. Verify compounding.
