I prefer Domain Agnosticism over Capability Generality. It is more precise, more recognizable in software architecture, and better expresses your intent.

Generality could imply expanding a capability’s functional scope. Domain agnosticism specifically establishes independence from its consuming application domain.

1. Canonical terminology

Semantic coordinate	Proposed name
Architectural principle	Domain Agnosticism
Architectural property	Domain-agnostic
Vocabulary identifier	domain_agnosticism
Invariant	L9-DOMAIN-AGNOSTIC-001
Contract	l9.contract/domain-agnosticism@1
Architecture rule	l9.arch-rule/domain-agnostic-capability@1
Architecture pattern	l9.pattern/domain-agnostic-core@1
Primary semantic domain	Architecture

I would consolidate the previously proposed domain_independence vocabulary into domain_agnosticism rather than maintain two synonymous canonical concepts.

2. Vocabulary — Domain Agnosticism

Domain Agnosticism

The architectural property of a capability whose fundamental semantics and core behavior remain invariant under substitution of compatible application domains, with domain-specific meaning supplied through declared contracts rather than embedded within the capability itself.

3. Invariant — Domain Agnosticism

L9-DOMAIN-AGNOSTIC-001

A capability whose fundamental semantics are independent of an application domain must not couple those semantics or their realization to incidental characteristics of a particular consuming domain. Domain-specific meaning shall remain with its authoritative owner and be composed through declared compatible contracts.

I would preserve the previously agreed invariant wording. The refinement is terminological, not behavioral.

4. Domain-agnostic does not mean domain-unaware

This distinction should be explicit in the vocabulary interpretation.

Property	Meaning
Domain-agnostic	Independent of any particular application domain
Domain-aware	Able to consume and apply supplied domain semantics
Domain-specific	Fundamentally specialized to a particular application domain
Domain-coupled	Dependent on characteristics of a particular domain

COG, OPS and SCU should be domain-agnostic but capable of operating on domain-specific meaning.

L9 Engineering

Domain-owned meaning

Revenue Operations

Domain-owned meaning

Future Domains

Domain-owned meaning

Declared compatible contracts

COG

Preparation

OPS

Access

SCU

Optimization

Domain-agnostic capability ecosystem

5. The three complementary architectural laws

Law	Strategic responsibility
Domain Agnosticism	Preserve reusable capability potential across domains
Strategic Capability Utilization	Optimize the utilization of that potential
Existing Strategic Value compounding law	Establish evidence of realized compounding value

This terminology also scales much better into the downstream projections, architecture patterns, conformance profiles and product views.

The proposed identifiers remain subject to canonical vocabulary collision and schema validation; the architecture skill loader was unavailable. No admission has been performed.

Domain-agnostic capabilities. Domain-owned semantics. Contractual composition. Optimal utilization. Evidence-backed compounding.

I would adopt that as the refined architectural doctrine.
