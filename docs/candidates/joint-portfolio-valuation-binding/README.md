# joint_portfolio_valuation binding: MATH-BIND candidate pack (not admitted)

Campaign `cg-drain-12-16`, lane MATH-BIND (`docs/campaigns/cg-drain-12-16/lanes/MATH-BIND.md`).
This pack is docs-only candidate evidence, in the form of `docs/candidates/specialist-bindings/`.
Nothing here edits `semantics/`, `generated/` or `docs/semantic-foundation/`, and nothing here
admits or records a disposition. Admission is the Founder's own act, through the
`l9-projection-admission` procedure (`B:AGENTS.md:162-172`). That procedure starts at candidate
(`semantics/architecture_patterns.yaml:368-374`), and generating a candidate is not admission
(`B:semantics/authority_model.yaml:41`, `candidate_generation_is_not_admission`).

All `B:` citations are `Quantum-L9/.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd`, which is live
main when this pack was written. All `C:` citations are
`Quantum-L9/Cognitive.Engine.Graphs@c2093da0a343548392223c1b9c50a06bada85c41`.

Files:

- `joint_portfolio_valuation_binding.candidate.yaml`: the candidate binding.
- this README: the gaps, the proposal, and the open decisions.

## The gaps at live main

The census gaps were re-read at B. Every line still matches.

| # | Gap | Evidence |
|---|---|---|
| G1 | `joint_portfolio_valuation` is defined: a declared feasible joint action set, reconciled synergy and cannibalization, and no additivity without independence evidence. | `B:semantics/strategic_value_model.yaml:210-213` |
| G2 | The numerical owner is Numerical Reasoning. | `B:semantics/strategic_value_model.yaml:38,144,182` |
| G3 | The model disowns `numerical_solver_implementation`. | `B:semantics/strategic_value_model.yaml:264-265` |
| G4 | `independent_method_assurance` is an obligation with no custodian. | `B:semantics/strategic_value_model.yaml:218-226` |
| G5 | A verifier is required but none is bound. | `B:semantics/strategic_value_model.yaml:193-194,224` |
| G6 | No consumer binding names CEG. The only consumer kinds are `skill` and `host`. | `B:semantics/domain_consumer_bindings.yaml:48-63,76-344` |
| G7 | CEG is a plain repository entry. | `B:semantics/repository_registry.yaml:397-403` |
| G8 | `l9-numerical-reasoning_to_numpy` is an example with no binding. | `B:semantics/architecture_patterns.yaml:97` |
| G9 (new) | No Numerical Reasoning semantic port or capability exists. A search of `port_catalog.yaml`, `capabilities.yaml` and `technology_capabilities.yaml` finds none, but the pattern requires `semantic_contract_exists`. | `B:semantics/architecture_patterns.yaml:79-80` |

The contract makes the obligation concrete. `l9.contract/strategic-value-assessment@1` requires
joint-portfolio counterfactual and resource interactions for non-additive actions
(`B:semantics/contracts.yaml:1191`). It also requires executed-method evidence and independently
reviewable validation evidence for strong numerical claims (`:1193`), and it applies portfolio
rules only to joint-action claims (`:1242`).

## The proposal

Pattern: `l9.pattern/semantic-core-provider-adapter@1` (`B:semantics/architecture_patterns.yaml:57-102`).
Numerical Reasoning stays the semantic owner. The provider implements a port and never becomes the
owner (`:83`, `:91`, and `B:semantics/binding_catalog.yaml:298`). The strategic value model keeps its
explicit non-ownership of `numerical_solver_implementation` (`:264-265`). This binding places
implementation with the provider and moves no ownership into the model. This candidate would be
the first concrete instance of the `:97` example. The example line itself stays unedited.

| Party | Proposed | Determined by evidence? |
|---|---|---|
| Implementation provider | `l9.binding/provider/scipy-milp@1`: CEG's optional SciPy MILP provider, being built in lane MATH-BUILD-CEG. `scipy.optimize.milp` is a HiGHS wrapper (scipy `scipy/optimize/_milp.py`, via Context7 `/scipy/scipy`). | Partly. The provider is not on CEG main. `C:pyproject.toml:22` declares numpy only. Its entrypoint and revision are unresolved and block activation. The port it implements is open (FD-1). |
| Evidence custodian | — | No (FD-2). |
| Verifier | — | No (FD-3). |
| Consumer | The CEG match decision owner, at entry `handle_match` (`C:engine/handlers.py:2007-2008`, "Gate-then-score graph traversal."). | Partly. No admitted consumer kind fits a service handler (FD-4). |

Observation, out of this lane's scope: `C:engine/kge/compound_e3d.py:501` imports
`scipy.optimize`, but scipy is not declared in `C:pyproject.toml`. MATH-BUILD-CEG declares
scipy as an optional dependency and will meet this.

## Open Founder decisions

Each decision is evidence for the owner, not a disposition. No option is applied.

### FD-1: which port the provider implements (G9)

| Option | Effect |
|---|---|
| A. Admit a Numerical Reasoning port `l9.port/numerical-optimization@1` (MILP solve: problem, integrality, bounds, options → status, x, objective, dual bound, gap), owned by Quantum-L9/.github. | This is new semantics and goes through `l9-projection-admission`. The provider binds to it and becomes replaceable without an owner change (`:83`). |
| B. Bind the provider straight to the `joint_portfolio_valuation` obligation, with no port. | No new port, but the provider's interface becomes the de-facto contract, which `:92-93` forbids. |
| C. Leave it unresolved. | `semantic_port` stays unresolved and blocks activation (L9-UNKNOWN-001). |

**Recommendation: A.** It is the only option the pattern's preconditions allow (`:79-80`).

### FD-2: who holds the evidence (G4)

| Option | Effect |
|---|---|
| A. Split custody. The provider emits the executed-method record (method and version, input digest, status, objective, dual bound, gap) beside each CEG result. Quantum-L9/.github `docs/verifier-ledger/` holds the independent verification and validation verdicts. | Execution evidence stays where it is produced (`:221`). Independent assurance is held outside the consumer, which cannot self-attest (`:194`). |
| B. CEG holds all evidence. | CEG is both the consumer and the provider host, so custody falls to the party that `:194` forbids from self-attesting. |
| C. A Numerical Reasoning owner repository, which does not exist today. | This needs a new registry entry and an owner first. |

**Recommendation: A.**

### FD-3: who verifies, independent of the provider (G5)

| Option | Effect |
|---|---|
| A. A certificate checker in plain numpy, in code that does not import or share the provider. It recomputes feasibility, integrality, the objective, and the reported gap against the reported dual bound. | It proves the returned solution and its claimed bound are consistent. It does not prove optimality beyond the reported bound, and it is not model validation (`:222`). |
| B. An independent re-solve with a non-HiGHS MILP engine (for example CBC or CP-SAT) on the same input digest. | It gives independent optimality evidence. Any HiGHS interface (`highspy`, `linprog(method="highs")`) is excluded because `milp` is HiGHS. |
| C. Calibration, backtesting or sensitivity review of the valuation model (`:225`). | This is model validation, which is a separate obligation from solver verification. |

**Recommendation: A on every result, plus B on any result claimed optimal. C is required before any
`independently_verified_numerical_assessment` claim (`:193-194`).** Where the verifier is hosted
(a CEG test or CI package, or a separate repository) is part of this decision. Under A, it must not
import provider code.

### FD-4: how the CEG consumer is bound (G6, G7)

| Option | Effect |
|---|---|
| A. Admit a consumer kind `service`: a versioned handler with an exact entrypoint in a registered repository, forbidding actor and surface. Then bind `l9.domain-consumer-binding/ceg-match@1`, conditional on `l9.projection/strategic-value@1` with `explicit_task_requirement`. | This is new semantics in `domain_consumer_bindings.yaml`. CEG stays a plain registry entry; the binding references it. |
| B. Bind CEG through a skill. | CEG has no skill entrypoint today. |
| C. Leave the consumer unresolved. | Activation stays blocked. |

**Recommendation: A.** G7 needs no registry change: `repository_ref` already resolves to
`l9.repository-registry/global@1#cognitive-engine-graphs`.

## What applying it would take (not done here)

Every apply into shared files, including `semantics/` and the release records, is later work under
the Founder's admission, after MATH-BUILD-CEG has merged so the provider's revision can be bound.
The scope would be:

- FD-1: a port in `semantics/port_catalog.yaml`;
- the provider binding in `semantics/binding_catalog.yaml`;
- FD-4: a consumer kind and binding in `semantics/domain_consumer_bindings.yaml`;
- validator rules.
