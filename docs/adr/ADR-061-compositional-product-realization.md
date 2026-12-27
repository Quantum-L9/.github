# ADR-061 — Compiled products compose, and a service gets a target binding

**Status:** Proposed for semantic-foundation v3.66.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of that release (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket, committed only after the owner's ADMIT-SUBJECT record.

## Context

`l9-semantic-compiler-engine` compiles the decision core of Advertising-Bot completely: seven behaviors, no handwritten business code. Its service, a second product over that core, stops at five places that only this repository can open. The compiler's register (`docs/campaigns/SCE-FULL-PRODUCT-REALIZATION-01/blockers.yaml`, revision `e4609d5`) names them:

| Blocker | What is missing |
|---|---|
| B07 | The kind `service` has no target binding (ADR-059, decision 5) |
| B16 | The adapter that calls the compiled core is written by hand, although both sides are contracts bound by digest |
| B10 | 33 workflow guards stay unresolved. Each already names the behavior that decides it, in `decided_by`, which nothing reads |
| B11 | A stage without an applicable obligation has no truthful result, and a bound provider the product prohibits only stays unresolved |
| B17 | The catalog states what MongoDB provides and nothing about PostgreSQL |

## Decision (proposed)

1. **B07: `l9.binding/python-http-service@1`** in `binding_catalog.yaml`. Each public programmatic surface becomes `POST /<surface id>`, and the five outcome classes of a behavior contract become five statuses. The binding adds health, readiness, a composition root that takes the port objects, and the declared runtime identity. It reuses `l9.binding/python-behavior@1` and `l9.binding/repository-operations-pyproject@1`. The technology `asgi` joins `technology_capabilities.yaml`.
2. **B16: `composition` on an outbound adapter** in `product_topology.schema.yaml`, resolved by `adapter_composition_resolution`. The adapter names the consumed product, and for each port operation the surface, the request value and the port outcome of every provider outcome. `implementation_ir_v4.schema.yaml` carries it to Stage 15.
3. **B10: `decided_by` on a workflow transition** in `workflow_spec.schema.yaml`, with the rule `decided_guard` in `workflow_calculus.yaml`. The event of a guard occurred in a state when the named behavior returned the named outcome, of class `success`, for that state and event.
4. **B11: the result `not_applicable`** and `validation_result_semantics` in `compilation_profiles.yaml`. An explicitly bound provider that the product prohibits is the refusal `provider_prohibited`.
5. **B17: `l9.binding/provider/postgresql@1`**, in the shape of the MongoDB binding, for server versions 15 to 19 and the profile `standalone`.

## Why nothing smaller was enough

| Existing authority | Why it cannot carry the obligation |
|---|---|
| `python-gate-node@1`, `python-dependency-package@2` | One needs Gate transport, and the other forbids a process. Neither has a route |
| `implementation-ir@3` | An outbound port and its adapters are never generable, and an adapter can name only an `implementation_ref`. The consumed package, the authentication contract and the runtime identity have no field |
| `relationships.products` and `consumed_packages` | They bind which package is composed. They do not say which surface answers which operation, or what an outcome means to the port |
| A mapping derived from equal names | Core and port share no outcome name. Guessing one would invent behavior |
| `pass` for a stage without obligations | It claims a qualification nobody made |

No new kind, archetype, invariant, contract, vocabulary term, source, projection profile or compiler pass is added. The composition is a declaration on an adapter that already exists: no broker, registry, orchestrator or framework.

## What fails closed

- **Composition.** The package is the only one consumed for that product, at the pinned version. Its manifest and each behavior document have the recorded digests. Every operation and every provider outcome is mapped exactly once, and every value must be admitted by the type of its slot. A request member the package does not read, and a result member no outcome has, are refused. A product the consumer invokes remotely is not composed. An outcome of class `unavailable` or `unknown` never becomes a port outcome that continues. 16 refusals and 2 unresolved codes name each breach.
- **A decision that is not known** takes no transition: another behavior, another outcome, another state or event, an earlier stay in the same state, a refusal, or no answer.
- **A service without an authentication contract** is refused. Every surface route is closed. It is generated only when the behavior's first port call reads that contract's port with an input of the request, and a guard on a field of that answer stands before every other call, effect and success. That a true field means an authenticated caller is the contract's own statement, which nothing here can judge. The binding states no scheme, role, permission or policy.
- **A stage** whose obligations were not stated, or whose search is not shown to be complete, is `unknown`. Only a complete search that found nothing applicable is `not_applicable`. A prohibited provider is found by its technology or its binding id, on an adapter or an entry.
- **PostgreSQL facts** answer for one primary server. Another profile is incompatible, an unknown version or profile stays unresolved, and three tokens without a vendor citation are `unknown`.
- **History.** A receipt keeps the result domain of the authority revision it binds. No earlier receipt is relabelled.

## Qualified on Advertising-Bot

`docs/candidates/compositional-realization/qualify.py` computes `evidence.yaml` beside it, from l9-wip pull request 58 at `33f827ddec197acb5c4ef7babdcf1374c9c24c5e`. The products were compiled by l9-semantic-compiler-engine v0.24.0 (`e4609d5`) in a scratch copy whose authority pins name this candidate.

| Blocker | Observed |
|---|---|
| B16 | The adapter rendered from the declaration replaces the handwritten one: 42 of 42 witnesses pass, and all 35 requirements broken on purpose are noticed. On 1,852 fixture requests both adapters give the same answer |
| B10 | 33 of 33 guards discharged, no residual. Driven by the compiled decision, all 33 transitions are taken, and 210 events that keep the state take none. The behaviors and the workflow are unchanged. The request of each decision came from the product's fixture cases: nothing yet declares how a call states its state and event |
| B07 | The 17 surfaces answer through one ASGI application, and the same 42 witnesses pass across it. No Gate or SDK import in any of the 30 modules. As the product is specified today it is refused, because it names no authentication contract. With its identity contract named in scratch, all 17 boundaries are closed |
| B11 | The core, which declares no provider, gives `not_applicable`. A prohibited PostgreSQL gives `invalid`. The core with its adapters left out of the topology gives `unknown` |
| B17 | `transactions`, `conditional_updates` and `unique_constraints` are each `semantically_compatible` on 16.4 standalone. Version 14.12 and an unstated version stay unresolved, and an uncovered deployment is `incompatible` |

What this does not show:

- **Compiler realization.** The adapter and the ASGI application were rendered by the qualification script, one reading of the binding. The compiler generates neither yet.
- **Runtime conformance.** No PostgreSQL probe ran, so every obligation stays `not_executed`, and the ledger of the witnesses is a test double.
- **Deployment.** Nothing was deployed.

## Not covered

- A composition with a product that is not consumed as a local package, a composition over Gate, and a value computed from two results.
- The call of a deciding behavior: who makes it, and how its request states the state and the event. `decided_guard` leaves it an unresolved obligation of whatever generates the call.
- Schedules, workers and triggers of a service.
- A service behavior that reads a verified identity from its context. It names the credential as an input instead.
- The hard-requirement closure when no hard requirement applies. It stays `UNKNOWN` (`requirement_model_v2.yaml`, rule_ref 4).
- Selecting `validation_result_semantics` in a projection profile. An admitted profile never changes in place, and no consumer has asked.

## Choices that need the owner's eye

- **Two admitted meanings change.** The first: a stage formula that names PASS is also met by `not_applicable`, because the stage had nothing to decide. Nothing may count it as a pass. The five results of a validation in `vocabulary.yaml` and in the pattern for mechanical validation stay as they are: `not_applicable` says that none took place. The second: binding a prohibited provider left the entry unresolved (`provider_not_permitted`). It is now a refusal. No product that compiles today is affected, because an unresolved entry did not resolve either.
- **The status mapping is fixed for every service:** refusal 422, unavailable 503, unknown 500. A product cannot choose another.
- **The service binding is chosen only by its name.** A service whose topology names no target binding is still refused, as today.
- **`l9.compiler-receipt/v1` cannot say `not_applicable`, and it is not changed.** A receipt over such a stage states `unknown` and names `not_applicable` in its verification basis. A receipt schema with the new result would need a successor, which the admission gate cannot register today.

## Consequences

- A service can be compiled over compiled products once the compiler implements this release. ADR-059's decision 5 ends there. ADR-059 is not edited.
- The compiler refuses the new topology schema for every product that declares provider inputs until it implements this revision. That is its own guard, and it fails closed.
- Consumers of the changed sources rebind after admission, because their digests change.
