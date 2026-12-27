# ADR-059 — Service is a ProductKind, outside the Constellation

**Status:** Proposed for semantic-foundation v3.64.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of that release (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

This record extends ADR-011, which admits two kinds, as ADR-058 does for `website`. ADR-011 is not edited.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket, committed only after the owner's ADMIT-SUBJECT record.

## Context

`l9.contract/product-release@1` requires `product_kind_is_resolved_to_an_admitted_product_kind`. Products that run on their own and are called directly, outside Gate, have no kind to resolve to:

- `Quantum-L9/l9-command-center` calls itself a "private standalone service" and "not a constellation node" (`.l9/architecture.yaml`).
- `Quantum-L9/l9-feedback-gateway` states the same.
- `Quantum-L9/SEO-Bot` is a deployed container without a topology or a declared kind.
- The Advertising service compiles only its decision core, as a Dependency. The running service stays undescribed.

Nothing is broken today. The gap grows with each service.

## Options

| Option | Result |
|---|---|
| Use `node` | Rejected. A Node requires Gate-routed work, and these products are not behind Gate |
| Use `dependency` for the core only | Rejected as the answer. The running service stays undescribed |
| One product-kind exception per product | Rejected. `installable_artifact` and `public_programmatic_contract` can never be displaced, and these are not installable libraries |
| Keep `remote_invocation` for both kinds and separate them by `constellation_boundary_required` | Rejected. Consumption and deployment decide kind, and two kinds would share both |
| Do nothing | Rejected. Safe today, but the gap stays |
| **One new kind** | Selected |

The wider candidate this was cut from also proposed an `application` kind, a different definition of kind, and Node as a mode of participation instead of a kind. All are dropped: they state no separate obligation, or contradict `product_kinds.yaml#global_rules`.

## Decision (proposed)

1. **Kind `service`:** consumption `direct_service_invocation`, deployment `independent_runtime`. It has product, release and runtime identity, and no Constellation identity.
2. **Archetype `l9.service-archetype/standalone-service@1`** in the new ledger `semantics/service_archetypes.yaml`.
3. **Vocabulary:** terms `service` and `direct_service_invocation`. The term `consumption_model` is revised once for both new kinds. Its definition no longer says that another product consumes, because a person can. Its admitted values and those of `deployment_model` gain the models of `website` and `service`; ADR-058 used two values the vocabulary did not list.
4. **Law and checks:** rule `l9.arch-rule/product-kind-service@1`, one guarantee of `l9.contract/product-kind@1`, and six rules of `product_topology.schema.yaml#semantic_rules`. RC-055 covers every admitted kind.
5. **No target binding.** Selection refuses a service with a typed error, and the birth workflow stops. That is correct until a binding is decided.

Node, Dependency and the Memory exception are unchanged, record for record.

## What proves what

| Requirement | Proven by |
|---|---|
| Consumption and deployment equal the kind's; the archetype is the kind's; no Constellation dimension | `product-build` of the compiler today, and RC-055 on its witness |
| `communication.constellation_boundary_required` is present and `false` | The same. `product-build` fails `authority_boundaries_valid` when the value is absent or `true` |
| `consumption.public_entry_modes` is not empty | Law in the topology schema, and RC-055 on its witness. The compiler must enforce it on a product; v0.24.0 does not |
| `security.authentication_contract_refs` is not empty, and the topology declares each contract under `contracts` | The same |
| The authentication contract names each deliberately public path | Law only. It needs the contract's text, which the topology does not hold |
| Every L9 product the service invokes is in `relationships.products` with relation `invoke` and its contract | Law only. The schema declares no shape for a relationship entry, so no key can be checked. Completeness is a reviewer's comparison with the configured addresses |
| No direct call of a Node capability; no Gate-admitted capability offered directly | A reviewer. No single file shows it |

This repository's validator reads ledgers and its own witnesses, never a product. Until the compiler enforces a topology rule, only a reviewer does.

## Qualified with a real product

l9-semantic-compiler-engine v0.24.0, in a scratch copy with its authority pins moved to this candidate and both new catalogs pinned. The topologies were written in scratch from each repository's own files; nothing was written to either repository.

| Product | `product-lock` | `product-build` |
|---|---|---|
| `Quantum-L9/l9-command-center@b6f65e52` | exit 0, verified | kind, archetype, identity, boundary and conformance classes resolve. Not resolved as a whole: see below |
| `Quantum-L9/SEO-Bot@2f967424`, a scratch specimen its owner has not declared | exit 0, verified | the same |

- `product-build` used the workflow of the compiler's own State specimen as a stand-in, because neither product has one. Its open items are the product's: the effect class of its capability, a written authentication contract, hard constraints, provider independence, and a workflow of its own. With the first four filled in for a test, only the binding of the files in their own repository and the capability's contract stay open.
- `product-lock` alone proves little: it also locks a topology that breaks the kind. `product-build` rejects `remote_invocation`, a Node archetype, a Constellation dimension, the Memory exception, and an absent or `true` boundary. It accepts missing entry modes and a missing authentication contract.
- `select_target_binding` refuses `service`: the catalog declares none.
- The released compiler refuses this Foundation revision, as it does every release it does not pin.

## Not covered

- Constellation.Gate. It carries Constellation communication, so this kind does not fit it. Its kind stays undeclared.
- Memory. It stays a Dependency under its exception. Moving it needs its own decision.
- A scheduled job that nobody calls. It has no endpoint, so its kind stays an explicit Unknown.
- SDKs, command-line tools and website factories.
- How a service is generated, and what a future target binding says about exposure and composed approvals.
- Whether a product may leave the Constellation. That is the product owner's decision; declaring `service` does not make it.

## Choices that need the owner's eye

- **Declared revisions:** `contracts:l9.contract/product-kind@1`, `vocabulary_terms:consumption_model` and `vocabulary_terms:deployment_model`. The two vocabulary terms gain values, and one definition is widened. No admitted value changes.
- **Two payload schemas are revised:** `l9.schema/architecture-break-test-projection@1` and `l9.schema/architecture-break-test-composition@1` list every architecture rule by id. Without the two new rules, `l9.projection/architecture-break-test@1` would refuse its own source after admission.
- **Leaving Gate gets easier.** The answer is that every call between products must be declared, and that Core must decide its routing rules for `service` in the change that admits it.
- **An admitted kind cannot be edited.** A mistake found later needs a successor.

## Subject

This decision is one part of release v3.64.0, which has one subject: the union of its parts. `docs/semantic-foundation/v3.64.0/RELEASE_VALIDATION.md` states the release's commit, tree, digest and predecessor, once.

| Item | Value |
|---|---|
| Release | v3.64.0 |
| Predecessor | v3.63.0 (Quantum-L9/.github#461) |
| This decision's part | kind `service`, the new source `l9.source/service-archetypes@1`, and the ledger entries the decision names |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Consequences

- A product may state `kind: service` in its topology. Before one can use it, the compiler needs its authority pin, a pin for the new catalog, and an inbound-adapter rule that does not read an ordinary HTTP endpoint as Gate exposure.
- `Quantum-L9/l9-ci-core` accepts only `node` and `dependency` today and fails closed on `service`. It must decide the Gate routing rules for a service when it admits the kind; any other non-node gets them disabled.
- The admitted stage projection profiles select the Node and Dependency archetype catalogs and stay unchanged.
