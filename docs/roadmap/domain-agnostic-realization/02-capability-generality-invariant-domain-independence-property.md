Agreed. Capability Generality should be the invariant; Domain Independence should be the formally defined architectural property.

I inspected the current vocabulary.yaml. The Foundation already defines capabilities as provider-independent semantic functions and kernels as context-independent reasoning primitives. However, I found no explicit vocabulary entry for domain_independence or application_domain. GitHub +2

I would close that gap with two vocabulary entries and one invariant.

1. Vocabulary — Application Domain

We need this distinction because the Foundation already uses semantic domain to describe its eight reusable concerns, including Architecture, Strategic Value and Governance. GitHub

An application domain is something different.

Application Domain

A bounded sphere of application characterized by its own objectives, subject matter, authoritative semantics, requirements and constraints, within which capabilities are composed and utilized.

Semantic domain	Application domain
Architecture	Software engineering
Strategic Value	Revenue operations
Governance	Financial operations
Evidence & Provenance	Scientific research
Capabilities & Dependencies	L9 engineering

Semantic domains provide reusable lenses. Application domains provide the substantive context in which those lenses are applied.

This distinction becomes increasingly important as L9 expands.

2. Vocabulary — Domain Independence

Domain Independence

The architectural property of a capability whose fundamental semantics and realization remain invariant under substitution of compatible application domains, with domain-specific meaning supplied through declared contracts rather than embedded within the capability’s core behavior.

Fundamental question

Can a compatible application domain consume this capability without requiring modification of its fundamental semantics or core behavior?

Essential properties

Property	Meaning
Semantic invariance	The capability’s fundamental meaning remains unchanged
Behavioral invariance	Its core operation remains unchanged
External domain ownership	Application-specific meaning remains with its authoritative owner
Contractual composition	Domain-specific inputs and constraints enter through compatible contracts
Consumer independence	The initial consumer does not dictate the reusable core
Independent evolution	Improvements to the shared capability can benefit compatible consumers

Domain independence does not mean independence from domain knowledge. It means independence from any particular application’s ownership of that knowledge.

That distinction is crucial.

3. Invariant — Capability Generality

L9-GENERALITY-001

Candidate

A capability whose fundamental semantics are independent of an application domain must not couple those semantics or their realization to incidental characteristics of a particular consuming domain. Domain-specific meaning shall remain with its authoritative owner and be composed through declared compatible contracts.

I would preserve the invariant exactly as previously proposed.

The vocabulary now establishes the meaning needed to interpret and evaluate it.

4. Distinguish four forms of independence

These are related but orthogonal architectural properties.

Independence	What can change without changing fundamental capability meaning?
Provider independence	Implementation provider
Host independence	Execution environment
Transport independence	Invocation and communication mechanism
Domain independence	Application domain

A capability can be provider-independent while remaining domain-specific.

For example, a financial tax calculation can support multiple providers and execution hosts without becoming a universal calculation capability.

We should not confuse portability across technologies with portability across application domains.

5. The domain substitution test

I would establish this as the primary conformance witness for Domain Independence.

Application Domain A

L9 engineering semantics

Application Domain B

Business operations semantics

Declared compatible contracts

Unchanged capability core

Same semantic identity

Same fundamental operation

Same governing contract

Domain A outcome

Domain B outcome

Domain-specific inputs and outcomes can differ. The capability’s fundamental semantics and core behavior remain invariant.

Positive and negative witnesses

Scenario	Result
COG evaluates engineering and financial preparation requirements using the same calculus	Pass
SCU optimizes different domain objectives through compatible valuation semantics	Pass
OPS exposes different domain capabilities through supported bindings	Pass
COG requires new hardcoded branches for every application domain	Fail
SCU embeds L9 repository workflows in its fundamental optimization behavior	Fail
Domain-specific obligations are discarded to achieve genericity	Fail
A genuinely domain-specific capability preserves its specialized meaning	Valid; generalization is not mandatory

A successful substitution test supports the property within the tested compatibility scope. It does not prove compatibility with every conceivable domain.

6. The strategic relationship with SCU

These two proposed invariants become extraordinarily complementary.

L9-GENERALITY-001

Capability Generality

Maximize the opportunity for reusable capability value.

L9-SCU-001

Strategic Capability Utilization

Maximize Strategic Value through the utilization of available capabilities.

Existing L9-SVQ-002

Realized compounding

Establish evidence that subsequent utilization produces additional net value.

Generality creates reusable potential.

SCU converts that potential into utilization.

Strategic Value establishes whether compounding actually occurs.

7. Minimum semantic admission surface

Canonical artifact	Proposed addition
vocabulary.yaml	application_domain
vocabulary.yaml	domain_independence
invariants.yaml	L9-GENERALITY-001
Applicable Architecture projection	Derive inclusion of the invariant
Applicable conformance profiles	Domain substitution witnesses

No new semantic domain. No new kernel. No new ledger. No mandatory abstraction framework.

I would also avoid creating a new vocabulary type called universal_capability. Domain independence is a property of an existing capability, not necessarily a new class of capability.

The proposed entries are grounded in the current vocabulary and domain projection definitions, but their exact schema placement and revision-bound dependency closure still require validation. The Global Architect skill loader remains unavailable. Nothing has been canonically admitted or modified.

8. The overarching L9 doctrine

I would retain this as the strategic doctrine above the formal invariant:

Build universal capabilities where their fundamental semantics permit. Apply them first to L9. Let future domains inherit their value rather than reimplement it.

Domain-specific meaning. Domain-independent mechanisms. Contractual composition. Strategically optimized utilization. Evidence-backed compounding.

That is an increasingly coherent architectural foundation for the broader L9 vision.
