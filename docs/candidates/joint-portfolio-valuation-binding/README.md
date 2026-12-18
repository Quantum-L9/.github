# joint_portfolio_valuation binding: MATH-BIND candidate pack (not admitted)

Campaign `cg-drain-12-16`, lane MATH-BIND (`docs/campaigns/cg-drain-12-16/lanes/MATH-BIND.md`).

This pack is docs-only candidate evidence. It uses the repository's own candidate forms: a pack under
`docs/candidates/` (as in `docs/candidates/specialist-bindings/`), with an overlay that sits next to
the gaps it closes (as in `docs/candidates/SV/overlays/*_additions.yaml`).

It does not edit `semantics/`, `generated/` or `docs/semantic-foundation/`. It does not write
`admitted_profiles` or any other admitted state, and it records no ADMIT and no admission decision.
That matches the CTO directive and audit finding F-416-1 ("Admission decision absent: merging writes
four unadmitted entries into the admitted_profiles ledger and no required gate stops it"), recorded in
audit `L9-FOUNDATION-REAUDIT-2026-12-17`, lane `pr-416`, against `Quantum-L9/.github` pull request
#416 at head `9fcd9c058fbcfa5b1b5feb0a5fefb327efde104a`.

Admission is the Founder's own act, through the `l9-projection-admission` procedure
(`B:AGENTS.md:162-172`). That procedure starts at the candidate stage
(`B:semantics/architecture_patterns.yaml:368-374`), and generating a candidate is not admission
(`B:semantics/authority_model.yaml:41`).

Citation bases:

- `B:` is `Quantum-L9/.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd`, live main when this pack was written.
- `C:` is `Quantum-L9/Cognitive.Engine.Graphs@c2093da0a343548392223c1b9c50a06bada85c41`.

Files:

- The `overlay:` block of `joint_portfolio_valuation_binding.candidate.yaml` holds the proposed additions. Each is keyed to the gap
  lines `:193-194`, `:210-213`, `:218-226` and `:264-265` of `semantics/strategic_value_model.yaml`.
- The rest of that file is the candidate binding record.
- This README covers the gaps, the proposal, and the Founder questions.

## Gaps at live main

The census gaps were re-read at B, and every line still matches.

| # | Gap | Evidence |
|---|---|---|
| G1 | `joint_portfolio_valuation` is defined: a declared feasible joint action set, reconciled synergy and cannibalization, and no additivity without independence evidence. | `B:semantics/strategic_value_model.yaml:210-213` |
| G2 | The numerical owner is Numerical Reasoning. | `B:semantics/strategic_value_model.yaml:38,144,182` |
| G3 | The model disowns `numerical_solver_implementation`. | `B:semantics/strategic_value_model.yaml:264-265` |
| G4 | `independent_method_assurance` has no custodian. | `B:semantics/strategic_value_model.yaml:218-226` |
| G5 | A verifier is required, but none is bound. | `B:semantics/strategic_value_model.yaml:193-194,224` |
| G6 | No consumer binding names CEG. The admitted consumer kinds are only `skill` and `host`. | `B:semantics/domain_consumer_bindings.yaml:48-63,76-344` |
| G7 | CEG is a plain repository entry. | `B:semantics/repository_registry.yaml:397-403` |
| G8 | `l9-numerical-reasoning_to_numpy` is an example that binds nothing. | `B:semantics/architecture_patterns.yaml:97` |
| G9 (new) | No Numerical Reasoning port or capability exists in `port_catalog.yaml`, `capabilities.yaml` or `technology_capabilities.yaml`. The provider pattern requires `semantic_contract_exists`. | `B:semantics/architecture_patterns.yaml:79-80` |

The contract makes the obligation concrete. `l9.contract/strategic-value-assessment@1`:

- requires joint-portfolio counterfactual and resource interactions for non-additive actions (`B:semantics/contracts.yaml:1191`);
- requires executed-method evidence and independently reviewable validation evidence for strong numerical claims (`:1193`);
- applies portfolio rules only to joint-action claims (`:1242`).

## Bindings

The binding uses the pattern `l9.pattern/semantic-core-provider-adapter@1` (`B:semantics/architecture_patterns.yaml:57-102`).

- Numerical Reasoning stays the semantic owner.
- The provider never becomes the semantic owner (`:83`, `:91`; `B:semantics/binding_catalog.yaml:298`).
- The explicit non-ownership of `numerical_solver_implementation` (`:264-265`) is kept. The provider implements; the model owns no solver.
- The example at `:97` stays unedited.

| Party | Bound to | Basis |
|---|---|---|
| Implementation provider | CEG's optional SciPy MILP provider, `scipy.optimize.milp` | It is in development in lane MATH-BUILD-CEG and absent at C: `C:pyproject.toml:22` declares numpy only. `milp` is a HiGHS wrapper (scipy `scipy/optimize/_milp.py`, checked via Context7 `/scipy/scipy`). Its port is **UNKNOWN** (FQ-1). Its entrypoint and revision are UNKNOWN until MATH-BUILD-CEG merges. |
| Consumer | CEG's match request, `handle_match` | `C:engine/handlers.py:2007-2008`, "Gate-then-score graph traversal." It cannot self-attest (`:194`). Its consumer kind is **UNKNOWN** (FQ-4). |
| Evidence custodian (executed-method records) | Numerical Reasoning | This is the role the model names: "owner-produced method/execution records" (`:193`), and Numerical Reasoning is the numerical owner (`:38`). No repository realizes that role, so its realization is **UNKNOWN** (FQ-2). |
| Evidence custodian (independent model-validation evidence) | **UNKNOWN** | The model names only the property "independently reviewable" (`:193`, `:222`), not a role (FQ-2). |
| Verifier | **UNKNOWN** | The model requires independent assurance (`:224`) but names no verifier role (FQ-3). |

Two observations follow:

- While FQ-2 and FQ-3 are UNKNOWN, `independently_verified_numerical_assessment` (`:193-194`) cannot be reached for joint-portfolio claims. Such a claim stays `declared_aggregate`, `supplied_trajectory_calculation` (`:190-192`) or `unknown_or_degraded` (`:195`).
- Out of this lane's scope: `C:engine/kge/compound_e3d.py:501` imports `scipy.optimize`, but scipy is not declared in `C:pyproject.toml`. MATH-BUILD-CEG declares scipy as an optional dependency and resolves this.

## Founder questions (one per UNKNOWN)

Each question is evidence for the owner, not a disposition. No option is applied.

### FQ-1: which port does the provider implement? (G9)

| Option | Effect |
|---|---|
| A. Admit a Numerical Reasoning port, `l9.port/numerical-optimization@1` (MILP solve: problem, integrality, bounds and options in; status, x, objective, dual bound and gap out). | This is new semantics, so it goes through `l9-projection-admission`. The provider stays replaceable without an owner change (`:83`). |
| B. Bind the provider directly to the obligation, with no port. | The provider's interface becomes the de-facto contract, which `:92-93` forbids. |
| C. Leave it UNKNOWN. | Activation stays blocked. |

**Recommendation: A.** It is the only option that meets the pattern's preconditions (`:79-80`).

### FQ-2: who realizes custody? (G4)

The model names Numerical Reasoning for executed-method records and names no role for independent validation evidence.

| Option | Effect |
|---|---|
| A. The provider emits each executed-method record (method and version, input digest, status, objective, dual bound, gap) beside its CEG result, as Numerical Reasoning's records. Quantum-L9/.github `docs/verifier-ledger/` holds the independent validation and verification verdicts. | Execution evidence stays where it is produced (`:221`). Independent evidence sits outside the consumer (`:194`). |
| B. CEG holds all of the evidence. | CEG would be the consumer that `:194` forbids from self-attesting. |
| C. A new Numerical Reasoning owner repository. | No such repository is registered. This needs an owner and a registry entry first. |

**Recommendation: A.**

### FQ-3: who verifies? (G5)

The verifier must be independent of both the provider and the consumer.

| Option | Effect |
|---|---|
| A. A plain-numpy certificate checker that does not import the provider. It checks feasibility, integrality and the objective, and checks the reported gap against the dual bound. | This proves the result is self-consistent. It is not model validation (`:222`). |
| B. An independent re-solve with a non-HiGHS engine (CBC or CP-SAT) on the same input digest. | This gives independent optimality evidence. Any HiGHS interface is excluded, because `milp` is HiGHS. |
| C. Calibration, backtesting or sensitivity review (`:225`). | This is model validation, which is a separate obligation. |

**Recommendation: A on every result, plus B on any result claimed optimal. C is also needed before any independently verified claim.** Where the verifier is hosted is part of this question.

### FQ-4: what consumer kind is CEG's match request? (G6, G7)

| Option | Effect |
|---|---|
| A. Admit a consumer kind `service`: a versioned handler with an exact entrypoint in a registered repository, with no actor or surface. Then bind `l9.domain-consumer-binding/ceg-match@1`, conditional on `l9.projection/strategic-value@1` under `explicit_task_requirement`. | This is new semantics. G7 needs no change, because `repository_ref` already resolves. |
| B. Bind it through a skill. | CEG has no skill entrypoint. |
| C. Leave it UNKNOWN. | Activation stays blocked. |

**Recommendation: A.**

## Applying it (not done here)

The apply into `semantics/` and the release records happens only on the Founder's admission and
after MATH-BUILD-CEG merges. It would add:

- the overlay sections to `strategic_value_model.yaml` (model-level obligations and roles only; the provider is named there by binding id, never by identity or technology, because the admitted model introduces no solver or algorithm provider, `B:semantics/strategic_value_model.yaml:183-187`);
- a port (FQ-1);
- the provider binding in `binding_catalog.yaml` (the candidate's `binding_catalog_proposal`, the only place the provider's identity and technology are proposed);
- a consumer kind and binding (FQ-4);
- validator rules.
