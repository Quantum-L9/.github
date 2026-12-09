# #304 (G3): fixture-context term for the Gate transport idempotency key

Candidate for owner decision. Prepared 2026-12-09 on `Quantum-L9/.github` main `d5e38fdcffb104ede3a98fadc117b5d388190061`. Nothing under `semantics/` or `docs/semantic-foundation/` is changed by this candidate. It is not admitted, not released, and grants no authority.

## 1. Decision requested

Choose one:

| Option | Effect |
|---|---|
| **A (recommended)**: add an optional invocation-context term `idempotency_key` through a successor `l9.schema/fixture-ir@2` (payload `l9.fixture-ir/v2`), `@1` byte-identical | The State case becomes expressible and executable; the transport-key guard gets a fixture-replay witness. |
| B: rule the case out of scope for the fixture IR | No Foundation change. State removes the case from its fixture document; the guard keeps only its non-fixture witness. |

## 2. Evidence

| Fact | Source |
|---|---|
| The case `state.create.transport_idempotency_key_must_match_operation` is `disposition: unresolved`, `blocked_by: urn:l9:state:unknown:FixtureContextTransportIdempotencyKey` | `Quantum-L9/l9-semantic-compiler-engine@2a8fc06d` `tests/specimens/l9-state-354a177/fixtures/conformance/STATE_FIXTURE_CASES.yaml:1201-1276` (sha256 `90e55346…`) |
| State's own reason: the case needs a Gate transport `idempotency_key` that differs from `request.operation_id`; the invocation context declares `tenant_ref`, `principal_ref`, `authorization_ref`, `budget_ms` only | same file, `unresolved[0].reason` (:9252-9256) |
| The fixture document pins `semantics/fixture_ir.schema.yaml` sha256 `8d9443ba…`, which is byte-equal to main `d5e38fd` and to the compiler's `l9.binding/conformance-closure@1` pin | same file header :1-2; `sha256sum semantics/fixture_ir.schema.yaml`; engine `src/l9_semantic_compiler/resources/conformance/BINDING.yaml:20-25` |
| The context set is closed by the schema's own prose: "a Gate invocation context {tenant_ref, principal_ref, authorization_ref?, budget_ms?}" | `semantics/fixture_ir.schema.yaml:98-101`; descriptors :347-359, :375-387, :404-416, :444-456 |
| The behavior under test is a State guard, not new law: mutation guard 2 "transport idempotency_key equals request.operation_id, else INVALID_REQUEST" | specimen `contracts/STATE_OPERATION_SEMANTICS.yaml:84`; `workflow-spec.yaml:66,168-170` (consumes `TransportPacket` `header.idempotency_key`) |
| State's harness assumes, product-locally, that every invocation's transport key equals `request.operation_id` | specimen `contracts/STATE_HARNESS_CONTRACTS.yaml:124-127` (`status: working_assumption`) |
| Gate runtime idempotency is already a global binding concept | `semantics/binding_catalog.yaml:167,177`; `TransportPacket` term `semantics/vocabulary.yaml:789-795` |
| The three laws have other witnesses: STATE-IDEMP-001 5, STATE-GATE-001 1, STATE-PROBLEM-001 13 (74 cases in all) | computed from the specimen file above |
| Neither structural interpreter rejects an undeclared key: both walk only declared `properties` | `scripts/fixture_conformance_ir.py:247-279`; engine `src/l9_semantic_compiler/passes/validate.py:205-240` |
| The compiler passes a step's `context` mapping to the driver verbatim | engine `passes/fixture_ir.py:121-131`; `passes/pytest_suite.py:18,178-179,207,230` |

Why one case blocks three laws: a conformance obligation is `unresolved` whenever any witnessing case is unresolved (`semantics/conformance_ir.schema.yaml#dispositions.unresolved`), and the case cites all three.

## 3. Option A: exact delta

### 3.1 Why a successor, not an additive edit of v1

The textual change is additive: one optional property, and every valid v1 document stays valid. It still cannot land inside `l9.fixture-ir/v1`:

1. The member set is closed by v1's own prose (`fixture_ir.schema.yaml:98-101`). Adding a member changes what a v1 context means: a material semantic change. `semantics/lifecycle.yaml:34-36` (`admission_binds_exact_subject_revision_or_digest`, `admitted_revision_content_is_immutable`, `material_semantic_change_creates_successor_or_supersession`).
2. A consumer dispatches on the payload const `l9.fixture-ir/v1` (engine `passes/fixture_ir.py:33`). An in-place revision keeps that const, so a consumer still pinned at `8d9443ba…` would accept a document carrying `idempotency_key` (its open object does not refuse it, row above), drop the key, run the mutation with the default key, and score the case as failed instead of refusing it. A new const makes that consumer refuse the document. This is the fail-closed reason.
3. Precedent for the same shape: `l9.schema/harness-surface@2` (v3.51.0, #306) is "@1 plus the optional data_files; every v1 field, requirement and rule is unchanged", registered as a successor with a new payload id, @1 byte-pinned, and proven by RC-041 (`semantics/harness_surface_v2.schema.yaml:1-25`; `scripts/validate-semantics.py:20765-`).

An in-place declared revision of `l9.schema/fixture-ir@1` is mechanically possible (payload schemas were revised that way at v3.48.0), so the choice is the owner's (Q1). It fails point 2.

### 3.2 New file `semantics/fixture_ir_v2.schema.yaml`

A byte copy of `fixture_ir.schema.yaml` with only these changes:

| Path | v1 | v2 |
|---|---|---|
| `artifact_id` | `l9.schema/fixture-ir@1` | `l9.schema/fixture-ir@2` |
| `successor_of` | absent | `l9.schema/fixture-ir@1` |
| `canonical_source.artifact` | `fixture_ir.schema.yaml` | `fixture_ir_v2.schema.yaml` |
| `purpose` | "Structural contract of l9.fixture-ir/v1, …" | same text with `l9.fixture-ir/v2`, plus: "v2 is v1 plus the optional invocation-context idempotency_key (Quantum-L9/.github#304). Every v1 field, requirement and rule is unchanged." |
| `witness` | absent | `representation_loss`: l9.fixture-ir/v1 cannot state the Gate transport idempotency key of an invocation, so a case whose expectation depends on a key that differs from the request's own operation identity is not expressible. `source`: the State case and realization record cited in section 2. |
| `harness.context` | `{tenant_ref, principal_ref, authorization_ref?, budget_ms?}` | `{tenant_ref, principal_ref, authorization_ref?, budget_ms?, idempotency_key?}`, plus: "idempotency_key is the Gate transport idempotency key of that invocation (TransportPacket header.idempotency_key). When absent, the fixture does not constrain it." |
| `interim_law_input.follow_up` | names `l9.schema/fixture-ir@2` as the law-ir successor | UNKNOWN: see Q2 |
| `properties.schema.const` | `l9.fixture-ir/v1` | `l9.fixture-ir/v2` |
| each of the four `context` descriptors (given step, `when`, `when.steps[]`, `expect.observations[]`) | `tenant_ref`, `principal_ref`, `authorization_ref`, `budget_ms` | the same, plus `idempotency_key: {type: string}`; `required` unchanged |
| `semantic_rules` | 38 rules | unchanged. The existing rule `invocation_context_appears_only_on_gate_action_steps_and_interface_action_observations_and_its_values_are_fixture_literals_and_budget_ms_is_a_non_negative_integer` already makes the key a fixture literal that appears only on a Gate action step or interface_action observation. |

Type choice: `string`, not `semantic_ref`. The key is an opaque transport token, not a semantic identity. Both interpreters treat the two types the same (non-empty string; `scripts/fixture_conformance_ir.py:32,231-233`), so this records meaning only (Q4).

No default is defined. "Equals request.operation_id" is State's product-local working assumption, and `request.operation_id` is a State field, so making it global would add law (`fixture_ir_adds_no_law_and_is_never_semantic_authority`).

### 3.3 Registration (mirrors harness-surface@2)

| Surface | Change |
|---|---|
| `semantics/generic_compiler_manifest.yaml#requires.artifact_schemas` | add `fixture_ir_v2.schema.yaml` |
| `semantics/ir_catalog.yaml` | add id `l9.fixture-ir/v2`, `semantic_class: fixture_ir`. Whether to add the derivation edges `l9.law-ir/v1 → l9.fixture-ir/v2` and `l9.fixture-ir/v2 → l9.conformance-ir/v1` (a declared revision of `l9.source/ir-catalog@1`, as at v3.49.0) is Q3. |
| `semantics/solver_catalog.yaml` | no change: `fixture-derivation-validator/v1` handles the semantic class `fixture_ir` |
| `scripts/validate-semantics.py` | RC-035 schema map gains `semantics/fixture_ir_v2.schema.yaml: (l9.schema/fixture-ir@2, l9.fixture-ir/v2, fixture-derivation-validator/v1, fixtures)`; a new RC (the next free number; RC-047 is the highest on `d5e38fd`) proves v2 is v1 plus exactly the delta above, with @1 pinned by canonical-JSON digest, as RC-041 does |
| `scripts/fixture_conformance_ir.py` | accept the v2 const for the same rule set |
| `ops/fixtures/fixture-conformance-ir/` | the witnesses in section 4 |
| `fixture_ir.schema.yaml`, `conformance_ir.schema.yaml`, `harness_surface*.schema.yaml` | byte-identical |

## 4. Witnesses

Base: the State case at specimen :1201-1276. Its `when` is a single `state.create` with `request.operation_id: op.create.o1` and `context: {tenant_ref: tenant-a, principal_ref: agent-a, budget_ms: 30000}`. Its assertions expect `when.status = failed`, `when.code = INVALID_REQUEST`, `when.operation_id = op.create.o1`, and the `state.operation.inspect` observation `o1.status = not_found` (no durable receipt).

**Positive (P1, State).** Under `schema: l9.fixture-ir/v2`, `when.context` gains `idempotency_key: <a literal ≠ op.create.o1>`. The case becomes `disposition: executable`, loses `blocked_by`, and leaves `unresolved`. It must pass every v2 structural check and every semantic rule. The literal is State-authored; for example `op.create.mismatch`, which is illustrative only.

**Positive (P2, RC-035).** `positive/fixture_ir.yaml` with `schema: l9.fixture-ir/v2`, `idempotency_key` added to one `when.context`, passes. A v2 document with no `idempotency_key` anywhere also passes (the term is optional).

**Negative (RC-035 mutations of P2).**

| Id | Mutation | Rejected by |
|---|---|---|
| N1 | `idempotency_key: {"$from": {step: …, path: operation_id}}` | the context rule (values are fixture literals), as f30 |
| N2 | `idempotency_key` on a `harness_control` step's context | the context rule (context only on Gate action steps), as f32 |
| N3 | `idempotency_key: 7`, and `idempotency_key: ""` | structural (`type: string`) |
| N4 | a document with `schema: l9.fixture-ir/v1` validated against @2 | structural (`const`) |

**Runtime negative control (State).** The same case with `idempotency_key` equal to `op.create.o1` must fail its assertions. This proves the key reaches the Gate header and that the case is not passing on the default.

Finding F-304-1: a v1 document carrying `idempotency_key` passes @1 structurally, because both interpreters ignore undeclared keys. No v1 negative exists for that, and v1 cannot be changed to add one. Option A's new const is the guard.

## 5. Downstream propagation and verification

| Repository | Change | Verified by |
|---|---|---|
| `Quantum-L9/.github` | section 3 | RC-035 (P2, N1-N4), the new RC, `make validate check`; `discover_admission_subject.py --declared`, then `check_admission_closure.py --require released` reaching `RELEASED_CANDIDATE` |
| `Quantum-L9/l9-semantic-compiler-engine` | a new binding version (BINDING.yaml: "replacing these bytes requires a new binding version") carrying the `fixture_ir_v2.schema.yaml` bytes and digest; the fixtures pass accepts `l9.fixture-ir/v2`. `pytest_suite.py` already passes `context` to `driver.interface_action` verbatim, so the renderer needs a test, not a change. | a candidate-only compiler receipt at the release head: the State rehearsal shows 74/74 cases `executable` and STATE-IDEMP-001, STATE-GATE-001 and STATE-PROBLEM-001 as `executable` obligations; P1 and N1-N4 reproduce through the engine validator |
| `Quantum-L9/l9-state` | the fixture document moves to `l9.fixture-ir/v2` with P1. The conformance driver maps `context.idempotency_key` to the Gate transport `header.idempotency_key` and keeps its working-assumption default (`request.operation_id`) when the key is absent. | `tests/fixture_case_runner.py` runs P1 green and the runtime negative control red. The existing `tests/test_architecture.py::test_gate_ingress_validation_returns_canonical_invalid_request_problem` stays green. |

Order: Foundation release, then admission, then the compiler binding, then State. The compiler's current binding is itself `candidate_not_admitted` (BINDING.yaml:1-14), so a rehearsal before admission is candidate-authority evidence only.

## 6. Option B: out of scope

- Foundation: no change. The ruling is recorded on #304.
- State removes the case from its fixture document, along with its `unresolved` entry. Keeping it `unresolved` would leave all three obligations unresolved.
- Effect: the three laws keep their other witnesses (5, 1 and 13). The mismatch guard keeps only `test_architecture.py`, which the conformance denominator does not count. STATE-GATE-001 drops to a single fixture witness.
- Cost: the one fixture-replay proof that a mutation refuses a mismatched transport key is lost, for every product with the same Gate guard.

## 7. Release

`v3.56.0`, an ADDITIVE SUCCESSOR CANDIDATE. It follows the v3.55.0 cumulative admission, which is proposed (ADR-046 on `agent/fnd-adm/v3.55.0-cumulative-admission-packet`) and not yet admitted. That packet lists #304 as "tracked separately; `fixture_ir.schema.yaml` is unchanged". Not cut here. If another candidate takes v3.56.0 first, this folds into it or follows it (owner choice, per SC-008).

## 8. Open owner questions

| # | Question | Default if unanswered |
|---|---|---|
| Q0 | Option A or B? | none: decision required |
| Q1 | Option A as successor `@2` (recommended), or as an in-place declared revision of `@1`? | `@2` |
| Q2 | `interim_law_input.follow_up` in @1 reserves `l9.schema/fixture-ir@2` for replacing `law_index` with the law-ir reference. Should v2 restate that as `@3`, or should the owner sequence it differently? | UNKNOWN |
| Q3 | Should `ir_catalog.yaml` gain derivation edges for `l9.fixture-ir/v2` (a declared revision of `l9.source/ir-catalog@1`)? `conformance_ir.schema.yaml:20` names "l9.fixture-ir/v1 cases" in prose. Does conformance-ir@1 consume v2 unchanged, or does that need its own successor? | UNKNOWN |
| Q4 | Term name and type: `idempotency_key` (matches TransportPacket `header.idempotency_key` and the unprefixed context members) as `string`? | as proposed |
| Q5 | Should the key be allowed only on mutation actions (a new rule), or on any Gate action as now proposed (no new rule)? | no new rule |
| Q6 | F-304-1: should a later successor close the context object so an undeclared member is refused? This candidate does not propose it (no architecture expansion). | not proposed |

## Authority

`Quantum-L9/.github` owns `l9.fixture-ir`. This candidate is a proposal. It grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
