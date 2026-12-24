# ADR-057 — Behavior contracts and the bindings that generate behavior (v3.67.0)

**Status:** Proposed for semantic-foundation v3.67.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`), read from `docs/semantic-foundation/v3.67.0/admission-decision.json`. That file is committed only after the owner's ADMIT-SUBJECT record.

## Context

ImplementationIR has named a `behavior_contract_ref` since v3.28.0, and both Python target bindings allow behavior code "only where an admitted behavior contract determines it". ADR-027 recorded that no ledger defines that kind. So every product operation is hand-written and bound, and no compiler may generate one.

## Decision (proposed)

| Artifact | What it adds |
|---|---|
| `l9.schema/behavior-contract@1` | The missing kind. One document states the complete behavior of one Gate action or one public surface: typed inputs, ordered steps, declared port operations, at most one effect per path, and an outcome for every path. |
| `l9.binding/python-behavior@1` | One Python meaning for every construct. It is the same for every product kind. |
| `l9.binding/python-gate-node@2` | @1, and an inbound port whose every action is generable may be generated. |
| `l9.binding/python-dependency-package@2` | @1 over ImplementationIR v3, and a public surface with a behavior contract is exported as a generated callable. |
| `l9.schema/implementation-ir@3` | @2, and one optional key on a public surface: `behavior_contract_ref`. |
| `product_topology.schema.yaml` | Optional `contracts.behavior: [{ref, digest}]` and an optional `behavior_contract_ref` on an action or public surface. |

Rules that matter most:

1. **The product owns the document.** It is part of the product's own authority, named by digest from its topology. Foundation owns only the grammar. No new admission step exists.
2. **Nothing is approximated.** The grammar has no loop, no collection operator and no clock. What it cannot say is listed in `unresolved`, and a document with an unresolved entry generates nothing.
3. **An unanswered effect is unknown.** A commit or external call that raises, or answers with something it did not declare, may have happened. It is never a success and never a refusal.
4. **An external effect is never part of a commit.** No document has both, and an external call needs a stored intent and the identity that intent recorded.
5. **No silent fallback.** An operation that names a behavior contract is generated or unresolved. A bound implementation never stands in for it.
6. **The @2 bindings are chosen by name only.** A product that names no binding gets what it gets today.

A Node needs no v3. Actions carry the reference since v1, v1 lets a port be generable, and it accepts a target binding map that determines the obligation. `python-gate-node@2` is that map.

## Stateful and external concerns

Nine concerns were examined. None needs its own primitive. Specimens are in `docs/candidates/sce-br01-fs3/specimens/`.

| Concern | How it is stated | Shown by | Outside this kind |
|---|---|---|---|
| Prepared external effect | `boundary: external` with `prepared_by`, a guard on the intent, and `settled_by` | `order.prepare`, `order.perform`, `order.settle` | Who calls the next operation, and fan-out over many destinations |
| Durable operation identity | An `identity` parameter, decided inside the port | `slot.revise`, `order.prepare`, `order.perform` | Creating an identity. A port returns one |
| Conditional settlement | A `condition` parameter of the commit; a failed one is `not_committed` | `order.settle`, `slot.revise` | How storage compares |
| Unknown-effect reconciliation | Class `unknown` with `reconciled_by`; a reconciler that finds nothing also returns `unknown` | `slot.reconcile`, `order.settle` | When and how often it is called |
| Duplicate-event rejection | The event id is the commit's identity; the stored result is replayed | `order.settle`, `slot.revise` | Keeping the record of past events |
| Session generations and fencing | A guard compares the generation and the commit is conditional on it | `order.prepare` | Lease expiry, which the port decides with its own clock |
| Cancellation and interruption | The lifecycle state is an enum field that guards read | `order.perform` | Stopping a call that is already running |
| Bounded consumption | `used + requested <= limit`, committed on the condition that `used` still holds | `order.prepare` | Elapsed-time budgets. The budget is passed to the port |
| Authenticated ingress | A verifier port is read and guarded before anything else | `order.settle` | Checking a signature |

A refusal can be durable: a guard selects an effect that commits only the refusal record (`slot.revise`: `record_missing`, `record_closed`, `record_stale`).

## Change control

| Question | Answer |
|---|---|
| Obligation | ADR-027: `generable` behavior needs an admitted behavior contract. `semantic_dependency_model.yaml` already lists its refs and digests as inputs of the ImplementationIR. |
| Mechanisms evaluated | Law IR, fixture IR, WorkflowSpec and the workflow calculus, request and result schemas, `implementation_ref`. |
| Insufficiency | A law IR constrains a transition; it has no port, call, digest, string or refusal text. A fixture gives examples, not the behavior between them. The workflow calculus orders steps and leaves each step open. A schema has no order and no effect. An `implementation_ref` names code whose meaning is unstated. |
| Lost without it | Behavior exists only as code, so two implementations cannot be compared with a stated meaning, and a changed behavior makes nothing stale. |
| Why reusable | It names no product, provider, language or transport. An operator is present only where at least two product concerns needed it in the campaign's operator census (2026-12-23). RFC 8785 has one product behind it, for two concerns. |
| Smallest change | It reuses 12 operators and four node kinds of law-ir@1, two predicates and the context fields of fixture-ir@2, the canonical JSON of the projection engine, and the file resolution of the topology. New are strings, `null`, RFC 8785 digests and the step form. |
| Witnesses | Six specimens with 100 examples. 169 falsifying cases, each refused by exactly the rule it names. Four edge cases, each accepted. |

## Clarified after independent review

An independent verifier listed 13 points where two implementations of the text could differ, two wording errors and inputs that crashed the reference check. All are settled in the text. None adds, removes or renames a field.

| Point | Settled as |
|---|---|
| Size of an integer | One that is read, and a constant, is below 2^64. A computed one has no bound, and a document that stores one guards it. |
| Size of an opaque value | From a request: at most 128 lists and objects inside each other and 1,000,000 values. From a port: 1,024 and 16,000,000, so a record that holds a request value can be read again. This also refuses a container that holds itself. |
| A write that could not be read back | The port refuses it as `not_committed`. A document cannot test an opaque value, and a stored result it cannot read again can never be replayed. |
| Digest of a deep value | Every admitted value is digested. A recursive serializer does not do that on every Python version. |
| Ports and callers | A missing or unusable method raises before any input is read. Neither side changes a value while the call runs. |
| Mappings, tuples, awaitables | The context may be any mapping; everything else is a dict. A named tuple is a tuple. `inspect.isawaitable` decides what is awaited. |
| Order of record members | Not meaning. A generated record is in code point order. |
| Members no input names | Not read. |
| Reserved and compared names | No parameter is called `self`. `compares` is `<record>.<field>`. |
| Text that YAML 1.1 and 1.2 read apart | Invalid: an ambiguous unquoted scalar, a merge key, and a raw U+0085, U+2028 or U+2029. An explicit tag is invalid too. |
| Reader of the text | The file is UTF-8 without a byte order mark. PyYAML's pure Python `SafeLoader` reads it, and a text it refuses is invalid. Its C loader accepts some of those texts, so no verdict rests on it. |
| Characters | A `semantic_ref` holds no control character. Free text and constants keep every character. No text at all holds a lone surrogate, so every valid document has a digest. |
| `undigestible` | Decided from the document, so its target may never be reached. |
| RFC 8785 integer limit | Covers every constant that can become part of the digested value, not one that is only compared. |

## Clarified after the pull request audit

An audit of Quantum-L9/.github#452 found places where the text and its checks disagreed or left a case open.

| Point | Settled as |
|---|---|
| An inbound port that serves nothing | Never generated and never ambiguous. It is bound or unresolved, as under @1. Each rule that says "every operation it serves" also says "at least one". |
| Node limit and free text | A mapping key is not counted. An enum value, a path segment and a record member may be white space only, but not empty. |
| Who settles an external effect | Another operation than the one the document states, because that document commits nothing. |
| A surface id as a Python name | Refused when it is a keyword or when Python would read it as another name, because Python reads every identifier in its NFKC form. |
| Form of a name | It covers the whole name, so a final line feed is refused. |
| A principal the caller did not name | `principal_ref` is absent when `tenant.actor` equals `tenant.org_id`. The Gate SDK writes the organization there when no actor was named (`src/constellation_node_sdk/transport/tenant.py` at `8cbbf01e`). An actor whose id equals the organization's is refused too. |
| An implementation beside a fully generable port | Ambiguous under both @2 bindings, and only for what the binding could generate. |

## Rejected

- **A JSON-logic style language.** It has truthiness, implicit conversion and array operators with no stated sort. Two evaluators disagree on the same document.
- **The workflow calculus as the behavior language.** It would need ports, sorts, effects and outcomes added. That is this schema under another name.
- **Law IR alone.** It says which results are allowed. It does not say which call is made.
- **Code in the contract.** Code cannot be checked for what it leaves out, and it belongs to one language.
- **A list operator with a bound** (`any`, `count`). Two products could use one. It would make every judgment depend on a list bound that no request schema states today. Such an obligation stays `unresolved`.
- **One canonicalization for every digest.** RFC 8785 and the projection engine's canonical JSON give different bytes for `1.0` and for some keys. Products already use both, so a digest names the one it means.
- **Editing the @1 bindings and ImplementationIR @2 in place.** Admitted revisions keep their bytes (L9-REVISION-001).

The topology is revised in place, as ADR-056 explains for the same file: every prior revision of it added optional fields under one id.

## Put to the owner

1. **A receipt for a refusal.** `l9.pattern/atomic-state-receipt-journal-outbox@1` guarantees `no_receipt_without_committed_state`. A durable refusal commits a receipt and no state. This record permits the refusal and changes no pattern. A product that selects the pattern and also records refusals has a conflict that only the owner of the pattern can settle.
2. **Packet identity.** Context inputs are the fixture-ir@2 fields. The packet id is not one, so no document can set a `causation_ref`. Owner: `Quantum-L9/.github`.
3. **`authorization_ref`.** The TransportPacket carries none, so it is always absent under `python-gate-node@2`. A document that requires it refuses every Gate call. Owner: `Quantum-L9/.github`.
4. **Values the Gate SDK fills in.** The packet does not say whether the caller named the actor or the organization. An actor alone also becomes the organization, and `default` stands for both when neither was named. The binding can hide a filled-in principal, but it cannot tell a filled-in `tenant_ref` from a real one, so a caller that names no tenant reaches the behavior as tenant `default`. On the way back the runtime records the hop status `completed` for every payload without a `status` it knows, an unknown or unavailable outcome included. Should the SDK state what was supplied, or refuse a packet without a tenant, and should an outcome class reach the hop? Owner: `Quantum-L9/Gate_SDK`.

## Subject

| Item | Value |
|---|---|
| Release | v3.67.0 |
| Subject | `l9.schema/behavior-contract@1`, `l9.schema/implementation-ir@3`, three bindings, two `ir_catalog` entries with four transitions, and the topology fields |
| Candidate subject commit | `e97947da672e062265b487ccf177a39750cb254d` |
| Approved `semantics/` tree | `f6f3990fb9e823d08da0989a7592d57d66488577` |
| Subject digest | `sha256:5b1251cc151f54c56084042d86a40a9bbeaae0203ab3a44a283500ace47d6d32` |
| Assumed predecessor | v3.66.0 (Quantum-L9/.github#451 at `beaf09a7f410d859d1c1b75f124956d597bfa793`, open and not admitted; assumed for this measurement). The values are measured again if a release below changes `semantics/` before it is admitted, and the owner's record names the values measured then. |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Evidence

`docs/semantic-foundation/v3.67.0/RELEASE_VALIDATION.md`. RC-054 in `scripts/validate-semantics.py` runs `scripts/behavior_contract.py` over `docs/candidates/sce-br01-fs3/`.

## Consequences

- If admitted: a product may state an operation as a behavior contract, and a compiler may generate it.
- Not claimed: that any product has such a contract, that any compiler generates from one, or that generated code conforms. The specimens are synthetic. Their examples are written by hand and have been run against no generated code.
- Not changed: every existing binding, `implementation-ir@1` and `@2`, `law_ir.schema.yaml`, `fixture_ir_v2.schema.yaml`, `semantic_dependency_model.yaml`, `product_manifest.schema.yaml`, `architecture_patterns.yaml`.
- A compiler that picks the only applicable binding of a product kind must leave out a binding that is selected only when named. Otherwise the @2 entries make that choice ambiguous.
