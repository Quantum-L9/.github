# **Auditor V2 — maximize semantic leverage, not projection size**

There is a more interesting opportunity upstream than simply expanding `auditor-execution@2`.

L9 now has a **domain projection architecture** that separates reusable semantic domains from the agents and skills that consume them. GAR, Coding Agent and Claude Code already have declared domain-consumer bindings, with explicit migration boundaries.

The PR Audit skill does not yet have an equivalent binding in the catalog I inspected.

That is where I would focus the upstream evolution.

My recommendation is to make the Auditor a first-class consumer of the existing L9 semantic domains, while keeping its specialized execution contract small. It should inherit the same architectural intelligence as GAR and Coding Agent, but apply it toward a completely different objective: **independently falsifying claims of correctness.**

## **1. What is missing from the existing projections?**

The current `auditor-execution@2` selects 14 contracts, their referenced invariant closure, two explicit invariant roots and four sections of the authority model.

That makes it a strong **auditor constitution**, but not a comprehensive source of auditing intelligence.

The separate `pr-audit@1` projection is broader. It already includes architectural patterns, conformance semantics, capability state, receipt semantics, lifecycle and invalidation rules. However, it predates the new independent-audit contract and does not directly select it.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+2



| Semantic concern             | Auditor execution V2 | PR Audit V1                  |
| ---------------------------- | -------------------- | ---------------------------- |
| Independent audit law        | Yes                  | Not directly selected        |
| Authority and admission      | Yes                  | Yes                          |
| Architectural patterns       | No                   | Six selected patterns        |
| Conformance model            | Contract only        | Selected model sections      |
| Receipt model                | Contract only        | Selected receipt definitions |
| Capability state             | No                   | Selected dimensions          |
| Dependency invalidation      | No                   | Selected rules               |
| Full domain-consumer binding | No                   | No                           |

The two projections complement each other, but their hand-maintained selections are not yet taking full advantage of the newer reusable domain architecture.

**The highest-leverage change is to stop solving semantic selection independently for every agent.**

## **2. The upstream change I would actually make**

Create a first-class binding in:

[`semantics/domain_consumer_bindings.yaml`](https://github.com/Quantum-L9/.github/blob/main/semantics/domain_consumer_bindings.yaml?utm_source=chatgpt.com)

The existing catalog already defines precisely this mechanism for GAR, Coding Agent and Claude Code. It supports required domains, conditional domains, compatibility contracts, provenance contracts and explicit migration blockers.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



The Auditor should consume six semantic domains by default.

## **L9 PR Audit Skill**

Independent correctness intelligence

Architecture

Structural correctness

Contracts & conformance

Behavioral correctness

Governance

Authority correctness

Evidence & provenance

Proof integrity

Capabilities & dependencies

Composition correctness

Identity & attribution

Independent authorship

Independent audit execution contract

Independence · executable criteria · revision-bound verdicts

Conditionally activated domains

Signals

Strategic Value

These are not new domains. They already exist upstream.

| Existing domain projection    | Auditor leverage                                                                      |
| ----------------------------- | ------------------------------------------------------------------------------------- |
| `architecture@1`              | Detect incorrect structures, ownership, patterns, ports, archetypes and composition   |
| `contracts-conformance@2`     | Determine governing correctness criteria, including independent-audit law             |
| `governance@1`                | Detect unauthorized decisions, semantic promotion and authority expansion             |
| `evidence-provenance@1`       | Detect false greens, stale receipts, unsupported claims and invalid evidence          |
| `capabilities-dependencies@1` | Detect broken dependency closure, unavailable capabilities and incomplete realization |
| `identity-attribution@1`      | Establish authorship and independence without confusing host, actor and surface       |
| `signals@1`                   | Audit signal semantics when applicable                                                |
| `strategic-value@1`           | Audit strategic-value claims when applicable                                          |

This gives the Auditor essentially the same semantic breadth as GAR and Coding Agent, without duplicating their projections or their responsibilities.

### **Proposed canonical binding**

The core of the new entry would follow the existing binding format:

```
# Proposed candidate — not yet admitted

id: l9.domain-consumer-binding/pr-audit@1

consumer:
  kind: skill
  identity: l9-pr-audit
  repository_ref: l9.repository-registry/global@1#cursor-governance
  entrypoint:
    path: skills/l9-pr-audit/SKILL.md
    skill_name: l9-pr-audit
    skill_version: unresolved

predecessor_profiles:
  - l9.projection/pr-audit@1

requires:
  - l9.projection/architecture@1
  - l9.projection/contracts-conformance@2
  - l9.projection/governance@1
  - l9.projection/evidence-provenance@1
  - l9.projection/capabilities-dependencies@1
  - l9.projection/identity-attribution@1

conditional:
  - profile: l9.projection/signals@1
    activation: explicit_task_requirement

  - profile: l9.projection/strategic-value@1
    activation: explicit_task_requirement

authority:
  binding_grants_permissions: false
  action_authority: externally_resolved
```

The actual admission candidate must resolve the skill version and record migration dispositions before activation. It must prove that no necessary selections from `pr-audit@1` are lost.

I would keep `auditor-execution` as the separate runtime binding. The domain binding replaces the manually curated audit knowledge selection only after proven migration; it does not replace the Auditor's execution constraints.

## **3. Leverage the existing architecture patterns much more aggressively**

This is where I see enormous practical upside.

Currently, `pr-audit@1` explicitly selects six architecture patterns. The reusable `architecture@1` domain selects the pattern catalog, composition rules, architecture rules, product kinds, archetypes and port semantics.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+1



The Auditor should turn applicable patterns into independent audit obligations.

| Existing L9 pattern                        | What the Auditor should attempt to falsify               |
| ------------------------------------------ | -------------------------------------------------------- |
| `semantic-core-provider-adapter`           | Provider-specific semantics leaking into the domain core |
| `semantic-core-gate-adapter`               | Transport bypasses and unauthorized peer routing         |
| `reference-model-conformance`              | Implementation defining its own expected behavior        |
| `fixture-backed-conformance`               | Tests that do not follow from governing law              |
| `canonical-source-derived-projections`     | Competing canonical sources and semantic drift           |
| `control-plane-execution-plane-separation` | Execution components assuming governing authority        |
| `immutable-revisioned-state`               | Historical state mutation and stale evidence reuse       |
| `read-model-non-authority`                 | Caches or derived views becoming authoritative           |
| `authority-candidate-admission`            | Validation being mistaken for admission                  |
| `harvest-promote-recompile`                | Unapproved promotion of domain knowledge into global law |

These patterns already exist in [`architecture_patterns.yaml`](https://github.com/Quantum-L9/.github/blob/main/semantics/architecture_patterns.yaml?utm_source=chatgpt.com). Their guarantees, preconditions and forbidden uses supply much of the intelligence required to perform an excellent architecture audit.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub+1



**A selected pattern should not merely be something the Auditor reads. It should become something the Auditor attempts to break.**

For example, if a PR implements the semantic-core-provider-adapter pattern, the Auditor should be able to produce a test demonstrating whether provider substitution preserves the declared behavior.

The pattern supplies the governing expectation. The Auditor supplies the adversarial witness.

Not every pattern applies to every PR, and the presence of a pattern in the projection does not make it mandatory. Applicability must be resolved from the actual subject.

## **4. The biggest multiplier: law-to-fixture derivation**

You already have something upstream that is almost perfectly suited to the new Auditor.

[`semantics/derivation_profiles.yaml`](https://github.com/Quantum-L9/.github/blob/main/semantics/derivation_profiles.yaml?utm_source=chatgpt.com) defines:

`l9.derivation/law-to-fixture@1`

It contains 13 admitted derivation operators:

Positive

Negative

Boundary

Permutation

Conjunction matrix

Implication countercase

Replay

Collision

Mutation

Substitution

Version mismatch

Failure injection

Metamorphic

The profile requires source-law identity, digest, derivation operator and parameters. It produces fixture IR without inventing new law.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



**This should become the Auditor's preferred mechanism for generating semantic correctness tests wherever applicable.**

**Canonical law**

Contract, invariant or domain-owned requirement

**Applicable conformance obligation**

Independently established expected behavior

**Law-to-fixture derivation**

Boundary, mutation, counterexample, substitution…

**Executable correctness criterion**

Independent of the implementation

**Failure evidence**

Criterion fails against the exact defective revision

**Auditor's stacked PR**

Persistent verification contribution

Rather than asking the LLM to invent tests from its understanding of the implementation, give it canonical law and a declared vocabulary of adversarial derivation operators.

The existing `reference-model-conformance` pattern is especially valuable here because it explicitly prohibits validators from sharing the same defective interpretation path as the implementation.

That addresses one of the biggest weaknesses in AI-generated code and tests: both can agree perfectly and still be wrong.

The compiler and `l9-conformance` retain their existing ownership of fixture realization, admission and conformance execution. The Auditor consumes those mechanisms rather than implementing a second conformance engine.

## **5. Make the Auditor reason backward through the L9 compilation chain**

GAR reasons forward from requirements toward valid architecture.

Coding Agent realizes that architecture.

The Auditor should reason backward from the realized implementation toward governing intent.

Forward realization. Backward verification.

At every boundary, the Auditor asks whether the downstream artifact preserves the upstream semantics.

This is not merely conceptual. The existing [`semantic_dependency_model.yaml`](https://github.com/Quantum-L9/.github/blob/main/semantics/semantic_dependency_model.yaml?utm_source=chatgpt.com) already declares these dependencies and their invalidation consequences.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



For example, a change in architecture resolution can invalidate ports, bindings, conformance requirements, manifests and implementation artifacts.

The Auditor should detect when a PR changes one of those upstream artifacts but fails to update its affected downstream closure.

That becomes an extraordinarily powerful completeness audit.

## **6. Audit the delta in meaning, not just the delta in code**

I would make this the defining cognitive characteristic of the PR Audit skill.

Its reasoning should distinguish four independent questions:

| Dimension            | Question                                     |
| -------------------- | -------------------------------------------- |
| Semantic delta       | What meaning was authorized to change?       |
| Implementation delta | What behavior or structure actually changed? |
| Dependency closure   | What else was required to change?            |
| Preservation         | What was required to remain unchanged?       |

The existing semantic dependency model supplies transitive affected-closure semantics. The existing architecture and conformance domains supply structural and behavioral expectations.

Combined, they can make the Auditor much more effective at catching:

- Incomplete implementations.
- Unnecessary implementations.
- Stale generated artifacts.
- Unauthorized architectural changes.
- Unintentional changes to existing behavior.
- Changes that pass individually but break composition.

This is the L9-native version of change-impact analysis.

## **7. Would I change&#x20;**`l9.contract/independent-audit@1`**&#x20;itself?**

**Not immediately. It is already a surprisingly strong contract.**

It explicitly provides for separate auditor-owned verification contributions, prohibits product implementation changes by the Auditor, protects correctness criteria from producer interference, and requires integration against an exact current verdict.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



Your stacked-PR workflow is a realization of this existing law. There is no need to encode GitHub PRs, branches, Claude Code bootstrap or publication commands into the global contract.

However, I would adversarially examine three potential gaps.

### **A. Obligation completeness versus finding completeness**

The contract requires every finding to become an executable criterion.

But what ensures that every material applicable obligation was actually investigated?

An Auditor could theoretically find nothing, generate no criteria and report acceptance.

The existing assurance and Unknown invariants should already preclude unsupported completeness claims. I would first test whether the combined existing law excludes this false green. If not, a narrowly scoped contract successor could explicitly require:

```
# Potential additional obligations

- all_material_applicable_correctness_obligations_are_dispositioned

- unresolved_required_obligations_preclude_acceptance

- absence_of_findings_does_not_establish_correctness
```

The objective is not exhaustive proof of all conceivable behavior. It is complete disposition of the material obligations within the declared audit scope.

### **B. Independent criterion provenance**

A test failing against a candidate does not necessarily prove that the test is correct.

The criterion needs traceability to the governing requirement, law, contract or observable semantic expectation, independently of the candidate's implementation.

Again, much of this is already provided by the conformance model and receipt kernel. I would prefer enforcing those existing semantics before creating a new obligation.

### **C. Combined-subject correctness**

When the Auditor contributes tests through a separate PR, there are three distinct revision coordinates:

| Subject                                  | What it establishes                                                 |
| ---------------------------------------- | ------------------------------------------------------------------- |
| Defective implementation revision        | Original counterexample                                             |
| Implementation plus Auditor contribution | Whether remediation satisfies the independent criteria              |
| Final integration candidate              | Whether the exact revision being integrated has an accepted verdict |

These must not be conflated.

The existing contract's exact-subject requirement appears sufficient. What needs strengthening is its downstream realization and composition evidence.

**My preference is to preserve&#x20;**`independent-audit@1`**&#x20;unless a discriminating counterexample proves it insufficient.**

## **8. One genuine upstream optimization: computed closure everywhere it belongs**

There is a particularly interesting maintenance problem documented in ADR-043.

`contracts-conformance@1` selected the entire contract catalog but enumerated the applicable invariants. Adding the independent-audit contract required `contracts-conformance@2` because the invariant closure changed.

ADR-043 explicitly identifies computed invariant closure as a future improvement.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



The newer `auditor-execution@2` already expresses this approach:

```
invariants:
  selectors:
    - $.invariants[?(@.id=="L9-INTEGRATION-001")]
    - $.invariants[?(@.id=="L9-SCOPE-001")]
    - $.invariants[?(@.id in $sources.contracts[*].source_invariants)]
```

I would evaluate applying that same mechanism to the shared contracts-conformance domain through a properly versioned successor.

This would benefit every consumer—not only the Auditor.

It would eliminate a class of manually maintained semantic dependency selections. It still requires exact pinned inputs, compiler support, closure validation, admission and consumer rebinding. It must not create floating authority.

## **9. Reuse L9's receipt architecture**

The existing receipt catalog already provides a shared kernel for subject identity, governing coordinates, observations, verification basis, producer identity, digest and currentness.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://raw.githubusercontent.com\&sz=32)

GitHub



I would use that as the foundation of the Auditor's verdict evidence rather than invent another independent provenance system.

The Auditor's specialization would carry the applicable audit-specific information: subject revisions, authority bindings, criterion identities, observed results and independent verification basis.

Initially, this can remain owned by Cursor-Governance under the existing global receipt semantics. A new globally registered audit receipt family should be introduced only if the cross-boundary need warrants it.

The same applies to findings.

The ideal audit record is effectively:

```
Finding
  → Governing semantic reference
  → Applicable correctness obligation
  → Independent executable criterion
  → Defective revision + failure evidence
  → Auditor contribution
  → Corrected revision + passing evidence
```

Every element has a purpose. Every link can be independently inspected.

# **10. Exact upstream development scope**

If I were scoping the `.github` PR, I would keep it remarkably small relative to the leverage it unlocks.

| Artifact                        | Proposed disposition                                                                                  |
| ------------------------------- | ----------------------------------------------------------------------------------------------------- |
| `domain_consumer_bindings.yaml` | Add candidate PR Audit skill binding                                                                  |
| `projection_profiles.yaml`      | Preserve Auditor execution V2; evaluate computed closure for shared conformance successor             |
| `composition_profiles.yaml`     | Reuse existing domain compositions; add successor only when its corresponding projection requires one |
| `domain_projection_model.yaml`  | Preserve existing domain decomposition                                                                |
| `contracts.yaml`                | Preserve independent-audit V1 unless counterexamples prove a material gap                             |
| `invariants.yaml`               | No new invariant currently justified                                                                  |
| `architecture_patterns.yaml`    | No new pattern currently justified                                                                    |
| `derivation_profiles.yaml`      | Reuse existing derivation operators                                                                   |
| `receipt_catalog.yaml`          | Reuse kernel; defer new global specialization                                                         |
| Admission and release evidence  | Validate exact selection closure, compatibility, provenance and migration                             |

The migration proof is important. The new domain views do not automatically subsume every selection in the old PR Audit projection. Some vocabulary, result-taxonomy or lifecycle selections may need explicit preservation.

The existing GAR binding itself records unresolved migration dispositions. The Coding Agent binding records unresolved review of added selections. We should learn from those rather than declaring another migration complete based on approximate semantic equivalence.

## **11. The end state I would pursue**

**Canonical Semantic Foundation**

One source of truth for L9 meaning

**Reusable domain projections**

Shared intelligence, independently versioned

**GAR**

Synthesize

**Coding Agent**

Realize

**Auditor**

Falsify

Architecture artifacts

Implementation PRs

Verification PRs

**CTO**

Commission · coordinate · reconcile · integrate

The beauty of this approach is that improvements to L9's architecture, contracts, patterns and conformance semantics become available to all three specialist agents through verified successor bindings.

You improve L9 once. Its agents inherit the improvement without each needing a separately maintained interpretation of the same law.

And the CTO gets thinner as the entire system gets more intelligent.

**That is the leverage I would optimize for: maximum shared semantics, maximum independent cognition, minimum duplicated governance.**

*Verification boundary:* I inspected the current publicly accessible upstream catalogs, ADR-043, the Auditor execution profiles and the downstream `/auditor` command. The skill loader remains unavailable, and I could not resolve and replay an exact current repository SHA or independently validate admission receipts. The proposed binding and potential contract refinements are architectural candidates, not admitted semantics. No repository changes were made.
