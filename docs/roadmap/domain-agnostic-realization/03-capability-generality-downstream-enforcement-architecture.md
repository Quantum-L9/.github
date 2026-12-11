# Capability Generality — Downstream enforcement architecture

The invariant must do more than appear in the Foundation and agent prompts. It must become an architectural constraint that propagates through semantic composition, architecture synthesis, product realization, independent conformance and admission.

I inspected the current Foundation’s projection model, architecture rules, patterns, consumer bindings, requirement model and conformance model.

The good news is that most of the required propagation and enforcement machinery already exists.

We need to connect the new meaning to that machinery, not construct another governance subsystem.

1. The complete semantic propagation chain

Canonical semantic authority

Vocabulary + Invariant

Define Domain Independence and establish Capability Generality

Canonical entailment

Contract + Architecture Rule

Operationalize applicability and derive mandatory architectural obligations

Structural realization

Patterns + ProductTopology

Express a conforming architecture and its domain boundary

Semantic distribution

Projection Profiles + Consumer Bindings

Select the applicable meaning for agents, compilers and validators

Consumer cognition

Derived Views + Projections

Deliver the same authoritative meaning in appropriate representations

Independent evidence

Conformance Requirements + Fixtures

Evaluate structural and behavioral domain independence

Enforcement

Admission + CI

Prevent unsupported conformance and admission claims

These are logical propagation relationships, not a newly proposed compiler-stage sequence.

The most important distinction is that projections distribute law; architecture rules derive obligations; conformance establishes whether those obligations hold; admission applies the governing decision.

The Foundation already separates these operations. GitHub +2

2. Canonical meaning: one owner

Retain the three proposed canonical records.

Artifact	Record	Responsibility
vocabulary.yaml	application_domain	Define the sphere of application
vocabulary.yaml	domain_independence	Define the architectural property
invariants.yaml	L9-GENERALITY-001	Establish the obligation

The invariant remains unchanged:

A capability whose fundamental semantics are independent of an application domain must not couple those semantics or their realization to incidental characteristics of a particular consuming domain. Domain-specific meaning shall remain with its authoritative owner and be composed through declared compatible contracts.

No downstream artifact should independently redefine this law.

That follows the existing L9-OWNER-001, L9-PROJECTION-001, L9-REVISION-001 and L9-PROV-001 invariants. GitHub

3. Contract: operationalize the invariant

The invariant establishes what must hold. The applicable contract should make its meaning sufficiently precise to derive and verify obligations.

I would first assess whether the existing semantic ownership, identity and compatibility contracts can carry this meaning without an additional contract.

If they cannot, the smallest candidate is:

l9.contract/domain-independence@1

Contract concern	Proposed guarantee
Applicability	Applies when the underlying capability meaning is domain-independent
Semantic stability	Domain substitution preserves fundamental capability meaning
Core behavior	Compatible domains use the same fundamental mechanism
Domain ownership	Application-specific meaning remains externally owned
Compatibility	Supported application-domain inputs are established through contracts
Failure behavior	Unsupported or unresolved semantics remain explicit
Verification	Domain independence claims require observable evidence

Prohibited behavior would include embedding incidental first-domain rules into a reusable core, silently dropping domain-specific constraints, and claiming universal compatibility from one successful integration.

A contract is not yet a test. It establishes the semantics against which tests and architectural assessments can be derived.

4. Architecture rules — make the invariant operational

This is the most important downstream connection.

The existing architecture_rules.yaml already defines how semantic requirements entail architectural obligations.

For example, it derives provider-neutral ports and adapter boundaries from replaceable external realizations. Its rule structure supports applicability conditions, derived obligations, forbidden structures, required patterns and evidence requirements. GitHub

I would introduce the following candidate rule using that existing mechanism.

id: l9.arch-rule/domain-independent-capability@1
when:
  requirement: domain_independence
derive:
  architecture_obligations:
    - domain_independent_capability_core
    - externally_owned_application_domain_semantics
    - declared_domain_composition_contract
    - domain_substitution_conformance
forbid:
  - incidental_application_domain_coupling
  - domain_specific_policy_embedded_in_generic_core
  - undeclared_domain_compatibility
  - domain_independence_claim_without_evidence
source_refs:
  - L9-GENERALITY-001
  - L9-OWNER-001
  - L9-COMPAT-001
  - L9-ASSURANCE-001

This is a proposed semantic record following the existing rule shape, not a schema-validated addition.

4.1 Prevent the opt-in loophole

There is an important problem with the applicability condition above.

If a product can avoid the invariant merely by not declaring domain independence, enforcement becomes voluntary.

The requirement-resolution process must therefore distinguish three cases:

Classification	Treatment
Fundamentally domain-independent	Derive the architectural obligations
Fundamentally domain-specific	Preserve specialization; justify its boundary
Unresolved	Do not claim that applicability has been established

The classification must be supported by the capability’s actual meaning and reviewed against its authoritative contract.

It cannot be determined solely by a boolean supplied by the candidate implementation.

This prevents architects from escaping the invariant by incorrectly classifying a general capability as domain-specific.

It also prevents the opposite mistake: forcing genuinely specialized capabilities into unnecessary abstractions.

5. Architecture patterns — reuse before introducing another

I found four particularly relevant existing patterns in architecture_patterns.yaml.

Existing pattern	Contribution
l9.pattern/global-plus-domain-layering@1	Composes specialized domain semantics with the global baseline
l9.pattern/semantic-core-provider-adapter@1	Separates semantic behavior from provider-specific implementation
l9.pattern/reference-model-conformance@1	Independently evaluates semantic behavior
l9.pattern/fixture-backed-conformance@1	Realizes reusable executable semantic tests

These are strong supporting patterns. GitHub +1

However, provider independence is not domain independence, and semantic layering does not by itself establish that a capability’s implementation is reusable across application domains.

Candidate pattern

I would assess whether the existing patterns can express this structure completely before admitting:

l9.pattern/domain-independent-core@1

Application Domain A

Owned semantics

Application Domain B

Owned semantics

Declared domain composition contract

Compatibility · Constraints · Applicable meaning

Domain-independent core

Stable semantic identity

Stable fundamental operation

No incidental application-domain coupling

Independent conformance

Domain substitution and boundary verification

The pattern would govern structural relationships, not prescribe a programming language, class hierarchy, adapter framework or directory layout.

For example, COG may satisfy this pattern through declarative inputs alone. It does not necessarily need a domain adapter object.

Pattern composition

Property	Architectural consequence
Domain-independent	Apply the domain-boundary obligations
Provider-backed	Apply provider-adapter obligations
Locally composed	Apply Dependency obligations
Independently deployed Node	Apply Node obligations
Multiple derived representations	Apply projection obligations

These properties are orthogonal.

Domain independence must not require Node identity, remote deployment or Gate participation.

6. Semantic domain projections

This is where the new invariant enters reusable agent cognition.

The current Foundation has eight semantic domains. Their required invariant closure and boundaries are defined in domain_projection_model.yaml.

I would place Capability Generality primarily within Architecture, with applicable downstream selections in Capabilities & Dependencies and Contracts & Conformance.

L9-GENERALITY-001

Single canonical invariant

Architecture

Owns the structural validity question.

Primary semantic domain

Capabilities & Dependencies

Capability meaning, domain composition and compatibility.

Contracts & Conformance

Applicable obligations and independently verifiable satisfaction.

Proposed projection successors

Existing profile	Proposed successor	Required change
l9.projection/architecture@1	@2	Select the invariant, vocabulary, applicable contract and architecture obligations
l9.projection/capabilities-dependencies@1	@2	Select applicable capability-domain relationships and compatibility semantics
l9.projection/contracts-conformance@2	@3	Include the new contract and governing invariant closure

I verified that Contracts & Conformance already has an @2 successor. We should not accidentally create another @2. GitHub

The exact successor set requires an affected-dependency analysis. A profile that does not need the new semantics should remain unchanged.

Illustrative selector addition

sources:
  vocabulary:
    selectors:
      - $.terms.application_domain
      - $.terms.domain_independence
  invariants:
    selectors:
      - $.invariants[?(@.id=="L9-GENERALITY-001")]
  contracts:
    selectors:
      - $.contracts[?(@.id=="l9.contract/domain-independence@1")]

The existing Architecture projection already selects the structural rule and pattern catalogs. Those selections provide part of the propagation path. GitHub

No ninth semantic domain is necessary.

7. Composition profiles — prevent semantic fragmentation

The Foundation already has composition_profiles.yaml.

Its existing domain composition profiles establish source coverage, provenance and semantic identity collision handling. GitHub +1

Applicable successors would include:

Existing composition profile	Candidate successor
l9.compose/architecture@1	@2
l9.compose/capabilities-dependencies@1	@2
l9.compose/contracts-conformance@2	@3

Each must bind its exact corresponding projection version.

If Architecture and Capabilities & Dependencies both expose L9-GENERALITY-001, they must expose equivalent canonical meaning.

A composed consumer view must not interpret the invariant differently depending on which domain contributed it.

Existing composition conflict handling should enforce this.

One invariant can participate in multiple projections without acquiring multiple semantic owners.

8. Consumer bindings — make architects, agents and reviewers aware of the law

The current domain_consumer_bindings.yaml binds GAR, Cursor, Coding Agent, Strategic Planner and other consumers to exact profile versions.

That means publishing a new Architecture projection does not automatically establish that every consumer is using it.

The bindings and deployed consumer artifacts must advance through their appropriate successor mechanisms.

Consumer	Required cognitive behavior
GAR	Evaluate fundamental domain scope before converging architecture
Architecture Break Tester	Challenge incidental first-domain coupling
Coding Agent	Preserve the admitted domain boundary during realization
Strategic Planner	Evaluate reusable capability investments across compatible domains
Auditor	Independently assess whether the proposed change preserves domain independence
Evidence Review Engine	Distinguish supported portability from claimed portability
Intelligence Harvest	Identify transferable mechanisms without automatically globalizing domain-specific meaning
Cursor / Claude / other hosts	Supply applicable semantics to their consuming agents
Semantic Compiler	Derive and enforce applicable structural obligations

Several of these already have dedicated consumer or runtime projection profiles, not just domain bindings. For example, architecture-break-test@1 and evidence-assessment@1 are explicitly registered. GitHub

Their affected selections must also be reviewed.

Proposed agent design behavior

Whenever an agent designs, revises or realizes a reusable capability, it should establish:

* What is the capability’s irreducible operation?
* Which semantics belong to the application domain?
* Which relationships are incidental to the initial consumer?
* Can another compatible domain consume the mechanism unchanged?
* What independent evidence would discriminate actual domain independence from superficial genericity?

These questions should be derived from the admitted law and contracts into appropriate consumer procedures—not maintained as a competing global prompt.

9. Views — expose the property across the ecosystem

Views should make the invariant visible without creating another authority.

The existing Foundation already has:

* l9.projection/human-vocabulary-doc@1
* l9.projection/machine-vocabulary-json@1
* Derived consumer projections and composed domain views.

The vocabulary profiles produce human-readable Markdown and machine-readable JSON representations from canonical vocabulary. GitHub

I would use the existing view architecture to expose the following information wherever relevant.

View	What it should expose
Human vocabulary	Application Domain and Domain Independence definitions
Architecture view	Applicable domain boundaries and structural obligations
Capability view	Capability scope and declared compatibility
ProductTopology view	Domain-independent core and externally supplied semantics
ProductManifest view	Resolved patterns, contracts and conformance requirements
Conformance view	Applicable tests, exact evidence and unresolved claims
Strategic portfolio view	Reuse potential and independently demonstrated cross-domain consumption

The distinction between the last two is important.

A strategic view may identify substantial future reuse potential even when the conformance view cannot yet establish domain independence.

These must remain separate claims.

I would not create a new canonical domain_independence_status.yaml ledger. Any view of that property should derive from existing product declarations and independently verified evidence.

10. ProductTopology — make the law a product obligation

The existing product_topology.schema.yaml already contains the necessary expression surfaces:

Existing coordinate	Use
requirements.invariant_refs	Applicable canonical invariant
requirements.contract_refs	Governing contracts
requirements.hard_constraints	Non-compensable architecture constraints
boundary.owns	Generic core responsibility
boundary.does_not_own	Application-specific meaning
architecture.structural_constraints	Domain separation
architecture.required_pattern_refs	Applicable structural patterns
requirements.conformance_requirements	Independently verifiable obligations

These are existing schema coordinates, so I would not initially expand ProductTopology. GitHub

COG example

The following is a conceptual fragment, not a complete validated topology.

requirements:
  invariant_refs:
    - L9-GENERALITY-001
  contract_refs:
    - l9.contract/domain-independence@1
  hard_constraints:
    - domain_independence
boundary:
  owns:
    - mission_bound_requirement_evaluation
    - preparation_coverage
    - residual_cognitive_demand
  does_not_own:
    - application_domain_semantics
    - application_domain_requirements
    - domain_specific_satisfaction_policy
    - context_fulfillment
architecture:
  structural_constraints:
    - domain_specific_meaning_remains_external
    - core_operation_survives_domain_substitution

If admitted, the architecture rule should derive the corresponding mandatory obligations from the applicable semantic requirement.

The product should not have to repeat every consequence of the invariant manually.

If the existing requirement representation cannot express applicability in a mechanically resolvable way, that would justify a bounded schema or requirement-model refinement. It would not justify inventing an entirely new product-description language.

11. Semantic Compiler — turn the law into mechanical obligations

This is how we move beyond agent compliance.

I inspected the existing l9.compilation/product-build@1 profile. Its stages already cover the necessary transitions. GitHub +1

Existing compiler stage	Capability Generality responsibility
3 — global_baseline	Supply admitted invariant and vocabulary
4 — requirement_resolution	Resolve applicability and establish hard requirements
5 — semantic_resolution	Derive architecture obligations
6 — product_contracts	Preserve domain composition semantics
7 — laws	Carry applicable governing law into Law IR
8 — fixtures	Derive applicable semantic witnesses
9 — architecture	Validate the required structural boundary
10 — ports	Validate applicable composition interfaces
12 — conformance	Resolve independent behavioral verification obligations
ProductManifest realization	Preserve the resolved obligations and their provenance

No new compiler stage is justified.

The relevant stage projection families already exist, including stage-semantic-resolution, stage-architecture, stage-laws, stage-fixtures and stage-conformance.

Their selected meanings and applicable successor versions must be checked.

Critical boundary

The compiler can mechanically establish whether a declared architecture graph satisfies formalized structural constraints.

It cannot automatically prove that arbitrary source code contains no incidental domain assumptions simply because the topology claims that it does not.

Therefore, separate:

Assurance layer	What it proves
Topology validation	Product declaration is valid
Architecture constraint validation	Declared structure satisfies applicable obligations
Source assessment	Implementation preserves the required boundary
Behavioral conformance	Tested domain substitutions preserve the promised operation
Independent admission	Governing authority accepts the exact candidate and evidence

We must not allow an architecture-level PASS to masquerade as implementation-level proof.

12. Conformance — the enforcement mechanism that matters most

There is particularly good news here.

The existing derivation_profiles.yaml already admits substitution, metamorphic, negative, mutation and other law-to-fixture derivation operators. GitHub

We do not need to invent a new domain-substitution testing framework.

We can express the new law through existing fixture derivation semantics.

12.1 Domain substitution conformance

Independent semantic contract

Defines required behavior and expected relationships

Fixture A

L9 engineering context

Fixture B

Non-L9 synthetic context

Same implementation revision

Unchanged core, different compatible domain inputs

Independent evaluator

Verify contract-prescribed behavior and preserved domain-specific constraints

The expected output does not have to be identical across domains.

For COG, the mathematical operation remains identical while the requirements and witnesses may differ.

For SCU, the applicable optimization procedure must preserve its fundamental responsibility while the selected actions and values may differ.

12.2 Minimum discriminating witnesses

Witness	Expected behavior
W01 — Domain substitution	Compatible second domain operates without core modification
W02 — Identifier permutation	Changing incidental domain identifiers does not change equivalent behavior
W03 — Unfamiliar domain	No hardcoded dependency on the initial application domain
W04 — Domain policy variation	Domain-owned constraints remain effective
W05 — Unsupported semantics	Explicit unresolved or unsupported result
W06 — Hardcoded domain branch	Independent assessment detects prohibited coupling
W07 — Cross-domain incompatibility	Incompatible composition is not accepted
W08 — Specialized capability	Genuine domain specialization is not incorrectly rejected
W09 — Stale evidence	Material changes invalidate affected assurance
W10 — False generality claim	A generic-looking interface alone does not establish conformance

These are candidate witness intents. Each must be derived against admitted semantics, with independently determined expected outcomes.

One successful fixture pair supports portability within its tested scope. It does not establish universal compatibility.

12.3 Fixture ownership

The existing conformance model assigns responsibility clearly:

Owner	Responsibility
.github	Governing law and conformance requirement semantics
l9-conformance	Fixture admission, profile resolution, executable conformance and receipts
Product repository	Applicable implementation and harness
Independent reviewer	Evidence-grounded assessment

This boundary is explicitly present in conformance_model.yaml. GitHub

The correct path is to admit appropriate fixtures and publish a successor applicable fixture profile through l9-conformance, rather than implement a parallel testing authority inside .github.

13. CI and admission — make violations consequential

The Foundation’s README explicitly distinguishes advisory governance controls from active canonical CI. It identifies Quantum-L9/l9-ci-core as the canonical CI owner. GitHub

That means we must distinguish admitting the law from promoting its enforcement.

1

Admit semantic law

Exact invariant, vocabulary and governing contracts

2

Qualify derived obligations

Compiler and projection conformance

3

Qualify independent verification

Positive and negative executable witnesses

4

Observe enforcement behavior

Measure false passes, false failures and applicability errors

5

Promote applicable control

Explicit authorized transition to blocking enforcement

6

Enforce through canonical CI

Required current evidence for applicable admission or integration

Proposed enforcement decision

Applicability	Evidence	Result
Applicable	Current, independently verified satisfaction	Pass
Applicable	Demonstrated violation	Fail
Applicable	Missing or stale required evidence	Unresolved
Not applicable	Supported classification	Not applicable
Unknown	Insufficient classification evidence	Unresolved

Once the control has been explicitly promoted to blocking, a required unresolved result cannot silently pass.

Do not immediately block every existing L9 repository merely because the new invariant has been admitted. Determine applicability, affected revisions and migration obligations first.

This is especially important for legacy products.

14. Semantic dependency propagation and invalidation

This is another existing mechanism we can reuse.

semantic_dependency_model.yaml already connects architecture resolution, conformance requirements, ProductManifest, implementation and source/profile digests.

Its invalidation rules address affected downstream artifacts and preserve historical revisions. GitHub

The new semantic change should therefore produce an affected closure rather than a manually maintained distribution list.

Conceptually:

A(\Delta)=\operatorname{TransitiveDependents}(\Delta)

Where represents the admitted semantic change and applicable compatibility conditions.

The affected closure may contain:

* Projection and composition successors.
* Consumer binding successors.
* Derived views.
* Applicable ProductManifests.
* Derived fixtures and fixture profiles.
* Conformance receipts.
* Consumer semantic bundles.

Only affected artifacts should be regenerated or reassessed.

A product that genuinely has no applicable domain-independence obligation should not be forced into unnecessary realization work.

15. Apply the complete enforcement chain to COG, OPS and SCU

Requirement	COG	OPS	SCU
Generic core	Cognitive preparation calculus	Governed capability access	Strategic utilization optimization
External domain meaning	Requirements and satisfaction semantics	Domain-specific capability contracts and bindings	Objectives, valuations, constraints and capabilities
L9-specific logic in core	Forbidden when incidental	Forbidden when incidental	Forbidden when incidental
Independent substitution witness	Evaluate unfamiliar domain requirements	Consume unfamiliar compatible capabilities	Optimize utilization in another compatible domain
Initial Gate dependency	None	None	None
Initial Node identity	Not required	Not required	Not required
Future Node promotion	Independently earned	Independently earned	Independently earned

The same constitutional invariant drives three different architectural realizations.

That is itself a demonstration of compositional semantic leverage.

16. Complete proposed semantic change surface

This is how I would scope the Foundation work.

Canonical artifact	Disposition
vocabulary.yaml	Add two terms
invariants.yaml	Add Capability Generality
contracts.yaml	Add minimal domain-independence contract if existing contracts cannot express the obligation
architecture_rules.yaml	Add applicability-driven entailment
architecture_patterns.yaml	Compose existing patterns; add one only if structural expressiveness is insufficient
domain_projection_model.yaml	Establish Architecture ownership and applicable closure
projection_profiles.yaml	Add necessary successors
composition_profiles.yaml	Add matching successors
domain_consumer_bindings.yaml	Advance affected consumer selections
derivation_profiles.yaml	Reuse existing substitution and metamorphic operators
compilation_profiles.yaml	Reuse existing stages; modify only proven gaps
product_topology.schema.yaml	Reuse existing fields first
conformance_model.yaml	Reuse existing obligation derivation
semantic_dependency_model.yaml	Reuse existing invalidation machinery; verify closure coverage
Semantic Foundation release record	Record the admitted revision and applicable changes

Outside the Foundation:

Repository	Required downstream responsibility
l9-conformance	Applicable independent fixtures and successor profiles
Semantic Compiler Engine	Demonstrate generic derivation and enforcement coverage
Cursor-Governance	Realize applicable agent projections and procedures
l9-ci-core	Qualified blocking integration when explicitly promoted
COG, OPS, SCU	Demonstrate product-specific architectural and behavioral compliance

This should be treated as one semantic evolution with multiple independently owned downstream realizations, not one PR that attempts to mutate every repository.

17. Architectural acceptance criteria

I would consider this evolution complete only when the following enforcement chain is demonstrated.

Admission and enforcement checklist

0/11

Canonical invariant and vocabulary are admitted

Applicability cannot be bypassed through self-classification

Architecture obligations are derived mechanically

Relevant projection and composition successors preserve complete closure

Agents consume the correct admitted versions

Compiler preserves applicable requirements into realization artifacts

Independent fixtures distinguish compliant and noncompliant implementations

Current receipts bind exact governing and implementation revisions

Authorized blocking controls reject applicable violations

Existing valid domain-specific capabilities remain valid

COG, OPS and SCU preserve their independent product boundaries

Proposed acceptance criteria, not completed validation receipts.

18. One final adversarial distinction

The approved direction contains two related but different ambitions.

Ambition	Governing mechanism
A fundamentally general capability must preserve domain independence	Capability Generality
Agents should reuse an existing suitable capability rather than unnecessarily rebuild it	Strategic Capability Utilization and Strategic Value

I would not silently expand L9-GENERALITY-001 into an absolute prohibition on independent implementations.

There may be justified reasons for multiple compatible realizations, including security isolation, resilience, performance and deployment constraints.

Generality protects the reusable semantic boundary.

SCU evaluates the preferable use of available realizations.

Strategic Value establishes whether reuse actually produces net benefit.

19. Recommended convergence

Vocabulary

Defines the architectural property

Invariant

Makes it obligatory where applicable

Contract

Operationalizes the meaning

Architecture rule

Derives mandatory structural consequences

Pattern

Expresses a valid reusable structure

Projection

Makes applicable law available to consumers

Compiler

Preserves and realizes the obligations

Conformance

Independently establishes satisfaction

Admission

Makes verified satisfaction consequential

That is how I would make Domain Independence an enforceable architectural property rather than an aspiration.

The highest-leverage next move is to prepare the admission candidate together with its complete downstream semantic dependency closure. Do not admit the invariant in isolation and leave the operationalization undefined.

Evidence limitation: I inspected the live Foundation ledgers and existing compiler, projection, composition and conformance definitions. The Global Architect skill loader and revision-resolution API were unavailable, and the source retrievals were not bound to a single verified commit. The proposed contract, rule, pattern, successor versions and enforcement controls therefore remain candidates pending exact revision-bound validation. I have not verified their execution in the compiler or CI, and no repository has been modified.

The architecture should achieve a very specific result:

When L9 introduces another application domain, every genuinely domain-independent capability should already be architecturally positioned to serve it—without duplicating its fundamental mechanism or weakening the new domain’s own semantics.
