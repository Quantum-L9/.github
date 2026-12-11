# #304 (G3): fixture-context term for the Gate transport idempotency key

**Update 2026-12-10 (FND-L1c):** the operator chose Option A (CNV-18; section 9.1). The exact successor bytes, the registration diff, the predicted subject and the witnesses are now committed as files under [`candidate/`](candidate/README.md), re-measured on main `f45e1d3407ef0a21f407f4eb82ccff349b70a17a` against the admitted v3.55.0 base. The release-number claim is withdrawn (section 8).

Candidate for owner decision. Prepared 2026-12-09 on `Quantum-L9/.github` main `d5e38fdcffb104ede3a98fadc117b5d388190061`. Nothing under `semantics/`, `scripts/` or `docs/semantic-foundation/` is changed by this candidate: every proposed byte below is text in this README. It is not admitted, not released, and grants no authority. It does not touch the v3.55.0 admission and is sequenced after it (section 8).

Sources read for this packet, all at exact revisions:

| Repository | Revision |
|---|---|
| `Quantum-L9/.github` | main `d5e38fd` |
| `Quantum-L9/l9-semantic-compiler-engine` | main `2a8fc06dd928e539beeb8d3c15723c6903d4d1ec` |
| `Quantum-L9/l9-conformance` | main `33d16d3` |
| `Quantum-L9/l9-state` | `354a177e0fa7e3e50d7954df00ea9b5f796fccf7` (equal to its main on 2026-12-09) |

## 1. Decision requested

Choose one:

| Option | Effect |
|---|---|
| **A (recommended)**: add an optional invocation-context term `idempotency_key` through a successor `l9.schema/fixture-ir@2` (payload `l9.fixture-ir/v2`), `@1` byte-identical | The State case becomes expressible and executable; the transport-key guard gets a fixture-replay witness. |
| B: rule the case out of scope for the fixture IR | No Foundation change. State removes the case from its fixture document; the guard keeps only its non-fixture witness. |

The owner decisions that remain after this packet are listed in section 9. Everything else is resolved from evidence.

## 2. Evidence

| Fact | Source |
|---|---|
| The case `state.create.transport_idempotency_key_must_match_operation` is `disposition: unresolved`, `blocked_by: urn:l9:state:unknown:FixtureContextTransportIdempotencyKey` | engine `tests/specimens/l9-state-354a177/fixtures/conformance/STATE_FIXTURE_CASES.yaml:1201-1276` (sha256 `90e55346…`) |
| State's own reason: the case needs a Gate transport `idempotency_key` that differs from `request.operation_id`; the invocation context declares `tenant_ref`, `principal_ref`, `authorization_ref`, `budget_ms` only | same file, `unresolved[0].reason` (:9252-9256) |
| The fixture document pins `semantics/fixture_ir.schema.yaml` sha256 `8d9443ba…`. Those bytes are unchanged since `41df652` (v3.40.0), equal main `d5e38fd`, are admitted through v3.44.0 (ADR-041:33-37), and are the compiler's pin | same file :1-2; `git log -- semantics/fixture_ir.schema.yaml`; `docs/adr/ADR-041-claude-code-surface-correction-and-admission-of-v3.44.0.md:33-37`; engine `src/l9_semantic_compiler/resources/conformance/BINDING.yaml:21-26` |
| The context member set is closed by the schema's own prose: "a Gate invocation context {tenant_ref, principal_ref, authorization_ref?, budget_ms?}" | `semantics/fixture_ir.schema.yaml:98-101`; descriptors :347-360, :375-388, :404-417, :444-457 |
| The behavior under test is a State guard, not new law: mutation guard "transport idempotency_key equals request.operation_id, else INVALID_REQUEST", on the eight mutation actions only | specimen `contracts/STATE_OPERATION_SEMANTICS.yaml:84`; `workflow-spec.yaml:150-170`; `product-topology.yaml:157` |
| State's harness assumes, product-locally, that every invocation's transport key equals `request.operation_id`, and its driver hard-codes it: there is no harness path to a mismatched key today | specimen `contracts/STATE_HARNESS_CONTRACTS.yaml:124-127` (`status: working_assumption`); `l9-state` `src/l9_state_conformance_harness/driver.py:298-303` (`idempotency_key=request.get("operation_id")`) |
| The driver already maps the other context members onto the Gate packet: `tenant_ref` to `tenant.org_id`, `principal_ref` to `tenant.actor`, `budget_ms` to `timeout_ms`. The Gate SDK call that builds the packet takes `idempotency_key` | `l9-state` `driver.py:289-303` (`constellation_node_sdk.create_transport_packet`, imported :36) |
| `idempotency_key` is not a term anywhere in Foundation semantics. Gate runtime idempotency is a binding concept, and `TransportPacket` is a vocabulary term with no declared header fields | `grep -rn idempotency_key semantics/` (no hit); `semantics/binding_catalog.yaml:167,177`; `semantics/vocabulary.yaml:789-795` |
| The three laws have other witnesses: STATE-IDEMP-001 5, STATE-GATE-001 1, STATE-PROBLEM-001 13 (74 cases in all) | computed from the specimen file above |
| Structurally, neither interpreter rejects an undeclared key: both walk only declared `properties`. Both treat `string` and `semantic_ref` the same (non-empty string) | `scripts/fixture_conformance_ir.py:31,231-233,247-279`; engine `src/l9_semantic_compiler/passes/validate.py:138-176,205-240` |
| Semantically, the engine does reject it: its `fixture_ir_adds_no_law_and_is_never_semantic_authority` check refuses any field the bound schema does not declare, inside closed objects such as `context`. The `.github` reference suite leaves that rule external and does not check it | engine `passes/fixture_ir.py:768-788,829`; `scripts/fixture_conformance_ir.py:117-121` |
| The compiler passes a step's `context` mapping to the driver verbatim, and the `pytest/v2` binding already maps `context` as a whole with the rule `context_renders_as_the_gate_invocation_context_of_its_step_and_never_as_request_payload` | engine `passes/pytest_suite.py:18,178-179,189,207,212,230`; `semantics/binding_catalog.yaml:69-102` |

Why one case blocks three laws: a conformance obligation is `unresolved` whenever any witnessing case is unresolved (`semantics/conformance_ir.schema.yaml:35-37`), and the case cites all three.

Probe results (run for this packet against the positive witness `ops/fixtures/fixture-conformance-ir/positive/fixture_ir.yaml`, with `idempotency_key: op.mismatch` added to the first `when.context`):

| Document | Schema | `.github` reference (`scripts/fixture_conformance_ir.py`) | engine @`2a8fc06` (`passes/fixture_ir.py`) |
|---|---|---|---|
| `l9.fixture-ir/v1` + key | `@1` | accepted (no violation) | refused: `fixture_ir_adds_no_law_and_is_never_semantic_authority`, `…when.context.idempotency_key: field is not declared by the fixture-IR contract` |
| `l9.fixture-ir/v2` + key | proposed `@2` | accepted | accepted |
| `l9.fixture-ir/v2`, no key | proposed `@2` | accepted | accepted |
| `l9.fixture-ir/v1` + key | proposed `@2` | structural: `$.schema: expected const 'l9.fixture-ir/v2'` | shape: same |
| key `7`, `""`, or `{"$from": …}` | proposed `@2` | structural: `expected string` | shape: `expected string` |

## 3. Option A: exact delta

### 3.1 Why a successor, not an in-place revision of @1

The textual change is additive: one optional property, and every valid v1 document stays valid. It should still not land inside `l9.fixture-ir/v1`:

1. `@1` is admitted (v3.44.0, ADR-041:33-37) and its member set is closed by its own prose (`fixture_ir.schema.yaml:98-101`). Adding a member changes what a v1 context means: a material semantic change. `semantics/lifecycle.yaml:34-36` (`admission_binds_exact_subject_revision_or_digest`, `admitted_revision_content_is_immutable`, `material_semantic_change_creates_successor_or_supersession`).
2. Consumers dispatch on the payload const: engine `passes/fixture_lowering.py:367` writes `l9.fixture-ir/v1`, and `l9-conformance` `l9_conformance/closure.py:42,322-323` refuses any other fixture-IR schema. With a new const, a consumer that has not moved refuses a v2 document by its const. With an in-place revision the const stays `l9.fixture-ir/v1`, and what happens depends on the consumer: the engine still refuses the undeclared key through its no-law check (probe above), but any consumer that implements only the structural contract, as the `.github` reference suite does today, accepts the document and drops the key. It would then run the mutation with the default key and score the case as failed instead of refusing it. The new const makes every consumer fail closed by the same mechanism.
3. Precedent: every additive change to an IR schema since v3.44.0 was a successor. `l9.schema/harness-surface@2` (v3.51.0, #306, `be3bc27`) is "@1 plus the optional data_files; every v1 field, requirement and rule is unchanged", proven by RC-041 (`scripts/validate-semantics.py:20776-20875`). `l9.schema/implementation-ir@2` (v3.50.0, #305, `591d9ea`) is the same shape. The in-place declared revisions of v3.48.0 were payload schemas of a projection (ADR-045:6), not IR schemas.

An in-place declared revision is mechanically possible, so the choice is the owner's (Q1), but it fails point 2 for structural-only consumers.

### 3.2 Proposed `semantics/fixture_ir_v2.schema.yaml`

A byte copy of `fixture_ir.schema.yaml` with only these changes:

| Path | v1 | v2 |
|---|---|---|
| `artifact_id` | `l9.schema/fixture-ir@1` | `l9.schema/fixture-ir@2` |
| `successor_of` | absent | `l9.schema/fixture-ir@1` |
| `canonical_source.artifact` | `fixture_ir.schema.yaml` | `fixture_ir_v2.schema.yaml` |
| `purpose` | "Structural contract of l9.fixture-ir/v1, …" | same text with `l9.fixture-ir/v2`, plus the v1-plus sentence |
| `witness` | absent | `representation_loss`, `source`, `phases`, in the shape of `harness_surface_v2.schema.yaml:23-36` |
| `interim_law_input.follow_up` | "a successor l9.schema/fixture-ir@2 replaces law_index …" | "a successor of l9.schema/fixture-ir@2 replaces law_index …" (Q2) |
| `harness.context` | `{tenant_ref, principal_ref, authorization_ref?, budget_ms?}` | adds `idempotency_key?` and one sentence of meaning |
| `properties.schema.const` | `l9.fixture-ir/v1` | `l9.fixture-ir/v2` |
| each of the four `context` descriptors (given step, `when`, `when.steps[]`, `expect.observations[]`) | `tenant_ref`, `principal_ref`, `authorization_ref`, `budget_ms` | the same, plus `idempotency_key: {type: string}`; `required` unchanged |
| `semantic_rules` | 38 rules | unchanged (Q5) |
| `enforcement` | unchanged | unchanged |

No default is defined. "Equals request.operation_id" is State's product-local working assumption, and `request.operation_id` is a State field, so making it global would add law (`fixture_ir_adds_no_law_and_is_never_semantic_authority`). The meaning sentence names the Gate transport idempotency key, not a `TransportPacket` header path, because Foundation declares no `TransportPacket` header fields (section 2).

Unified diff against `@1` (`8d9443ba…`):

```diff
--- a/semantics/fixture_ir.schema.yaml
+++ b/semantics/fixture_ir_v2.schema.yaml
@@ -4,10 +4,11 @@
   owner: Quantum-L9/.github
   authority_class: canonical
   scope: l9_global_fixture_ir_schema
-artifact_id: l9.schema/fixture-ir@1
+artifact_id: l9.schema/fixture-ir@2
+successor_of: l9.schema/fixture-ir@1
 canonical_source:
   format: yaml
-  artifact: fixture_ir.schema.yaml
+  artifact: fixture_ir_v2.schema.yaml
 governed_by:
   contracts:
   - l9.contract/conformance-resolution@1
@@ -15,12 +16,25 @@
   - l9.contract/provenance-and-coordinate@1
   - l9.contract/unknown-and-degradation@1
   - l9.contract/derived-artifact@1
-purpose: Structural contract of l9.fixture-ir/v1, the output of compilation Stage 8 (fixtures) and a required input
+purpose: Structural contract of l9.fixture-ir/v2, the output of compilation Stage 8 (fixtures) and a required input
   of Stage 12 (conformance). It fixes the language-neutral shape of a fixture case derived from admitted law. It adds
   no law and no product meaning. A fixture case states initial state through declared contract-typed setup
   operations (given), exactly one interface operation or one declared group of interface operations (when), and
   observable consequences over result contracts and declared observation operations only (expect). It never
-  prescribes how the system under test realizes the behavior.
+  prescribes how the system under test realizes the behavior. v2 is v1 plus the optional invocation-context
+  idempotency_key (Quantum-L9/.github#304). Every v1 field, requirement and rule is unchanged.
+witness:
+  representation_loss: l9.fixture-ir/v1 cannot state the Gate transport idempotency key of an invocation, so a case
+    whose expectation depends on a key that differs from the request's own operation identity is not expressible.
+  source: Quantum-L9/l9-state 354a177 fixtures/conformance/STATE_FIXTURE_CASES.yaml, case
+    state.create.transport_idempotency_key_must_match_operation (unresolved, blocked by
+    urn:l9:state:unknown:FixtureContextTransportIdempotencyKey), and the realization record
+    Quantum-L9/l9-semantic-compiler-engine docs/evidence/realization-fidelity-w4/STATE/STATE-354a177-realization.md
+    (gap G3).
+  phases: The key is a fixture literal, lifecycle phase 1 input. Passing it unchanged to the driver as part of the
+    Gate invocation context is phase 2 (binding pytest/v2, context rule). That the driver carries it as the
+    transport idempotency key of the call is phase 3, established by the product's conformance run; the
+    declaration never stands in for it.
 interim_law_input:
   status: interim_substitution_pending_owner_decision
   substitutes_for:
@@ -31,7 +45,7 @@
     digest-bound semantics already in the product's resolved closure (the product's own invariant ids and admitted
     contract refs). This substitution is part of the admission subject and is not canonical until admitted. It
     defines no law and no law-ir shape.
-  follow_up: An l9.law-ir/v1 structural schema is an owner-owned Unknown. When one is admitted, a successor
+  follow_up: An l9.law-ir/v1 structural schema is an owner-owned Unknown. When one is admitted, a successor of
     l9.schema/fixture-ir@2 replaces law_index with the law-ir reference and law_provenance.
 dispositions:
   executable: Every expectation of the case traces to admitted law and every operation it names is declared, so the
@@ -96,9 +110,10 @@
   observations: A harness observation is a declared read-only observation outside the interface surface (for example
     a count of durable operation receipts, or a Gate registration). Its result is shaped by its result_contract_ref.
   context: 'Every Gate action step (given interface_action, when, when.steps) and every interface_action observation
-    may carry a Gate invocation context {tenant_ref, principal_ref, authorization_ref?, budget_ms?}. A harness control
-    step and a harness observation never carry one. Its values are fixture literals: never a $from or $observed
-    reference.'
+    may carry a Gate invocation context {tenant_ref, principal_ref, authorization_ref?, budget_ms?, idempotency_key?}.
+    A harness control step and a harness observation never carry one. Its values are fixture literals: never a $from
+    or $observed reference. idempotency_key is the Gate transport idempotency key of that invocation; when it is
+    absent the fixture does not constrain it.'
 verification_classes:
   fixture_replay: The law is proven by replaying the fixture cases that cite it against the system under test.
   static_inspection: The law is proven by inspecting the product's declared artifacts without running it. No fixture
@@ -136,7 +151,7 @@
 - provenance
 properties:
   schema:
-    const: l9.fixture-ir/v1
+    const: l9.fixture-ir/v2
   subject:
     type: object
     required:
@@ -358,6 +373,8 @@
                         type: semantic_ref
                       budget_ms:
                         type: any
+                      idempotency_key:
+                        type: string
         when:
           type: object
           required:
@@ -386,6 +403,8 @@
                   type: semantic_ref
                 budget_ms:
                   type: any
+                idempotency_key:
+                  type: string
             steps:
               type: array
               items:
@@ -415,6 +434,8 @@
                         type: semantic_ref
                       budget_ms:
                         type: any
+                      idempotency_key:
+                        type: string
         expect:
           type: object
           required:
@@ -455,6 +476,8 @@
                         type: semantic_ref
                       budget_ms:
                         type: any
+                      idempotency_key:
+                        type: string
             assertions:
               type: array
               min_items: 1
```

Resulting file, sha256 `e513d69947877ac90c1d533f080ec80ecf87ec6ddf901ffd7e4d733ef5e3550f` (canonical-JSON digest `sha256:d1b868475b81e4e185042546e093bcf290169d3a0160d62991a2128c64a64f85`; `@1` canonical-JSON digest `sha256:60ca32af6efd5aa8f4cf55d25da60d2c9f1dc5d70822868fc69d61cf8ea77cee`, the pin for the new RC). These digests hold only if the text is adopted byte for byte; any wording the owner changes changes them.

<details>
<summary>Full proposed <code>semantics/fixture_ir_v2.schema.yaml</code></summary>

```yaml
schema: l9.schema-definition/v1
canonical: true
authority:
  owner: Quantum-L9/.github
  authority_class: canonical
  scope: l9_global_fixture_ir_schema
artifact_id: l9.schema/fixture-ir@2
successor_of: l9.schema/fixture-ir@1
canonical_source:
  format: yaml
  artifact: fixture_ir_v2.schema.yaml
governed_by:
  contracts:
  - l9.contract/conformance-resolution@1
  - l9.contract/validation-and-correctness@1
  - l9.contract/provenance-and-coordinate@1
  - l9.contract/unknown-and-degradation@1
  - l9.contract/derived-artifact@1
purpose: Structural contract of l9.fixture-ir/v2, the output of compilation Stage 8 (fixtures) and a required input
  of Stage 12 (conformance). It fixes the language-neutral shape of a fixture case derived from admitted law. It adds
  no law and no product meaning. A fixture case states initial state through declared contract-typed setup
  operations (given), exactly one interface operation or one declared group of interface operations (when), and
  observable consequences over result contracts and declared observation operations only (expect). It never
  prescribes how the system under test realizes the behavior. v2 is v1 plus the optional invocation-context
  idempotency_key (Quantum-L9/.github#304). Every v1 field, requirement and rule is unchanged.
witness:
  representation_loss: l9.fixture-ir/v1 cannot state the Gate transport idempotency key of an invocation, so a case
    whose expectation depends on a key that differs from the request's own operation identity is not expressible.
  source: Quantum-L9/l9-state 354a177 fixtures/conformance/STATE_FIXTURE_CASES.yaml, case
    state.create.transport_idempotency_key_must_match_operation (unresolved, blocked by
    urn:l9:state:unknown:FixtureContextTransportIdempotencyKey), and the realization record
    Quantum-L9/l9-semantic-compiler-engine docs/evidence/realization-fidelity-w4/STATE/STATE-354a177-realization.md
    (gap G3).
  phases: The key is a fixture literal, lifecycle phase 1 input. Passing it unchanged to the driver as part of the
    Gate invocation context is phase 2 (binding pytest/v2, context rule). That the driver carries it as the
    transport idempotency key of the call is phase 3, established by the product's conformance run; the
    declaration never stands in for it.
interim_law_input:
  status: interim_substitution_pending_owner_decision
  substitutes_for:
  - compilation_profiles.yaml#l9.compilation/product-build@1.stages[fixtures].consumes.semantic_law_ir
  - compilation_profiles.yaml#l9.compilation/product-build@1.stages[fixtures].consumes.law_provenance
  statement: l9.law-ir/v1 has no structural schema and Stage 7 (laws) is not realized. Until an owner-admitted
    l9.law-ir/v1 schema exists, Stage 8 takes its law input from law_index, a provenance-bound list of governed,
    digest-bound semantics already in the product's resolved closure (the product's own invariant ids and admitted
    contract refs). This substitution is part of the admission subject and is not canonical until admitted. It
    defines no law and no law-ir shape.
  follow_up: An l9.law-ir/v1 structural schema is an owner-owned Unknown. When one is admitted, a successor of
    l9.schema/fixture-ir@2 replaces law_index with the law-ir reference and law_provenance.
dispositions:
  executable: Every expectation of the case traces to admitted law and every operation it names is declared, so the
    case may be lowered to an executable target and its outcome counted.
  unresolved: The governing semantics, an operation, an observation surface or a controllable precondition the
    case needs is not declared or not admitted. The case is recorded and is never executed as passing.
value_references:
  from: 'A request value of the exact form {"$from": {"step": <step id>, "path": <dotted path>}} is replaced, before
    the operation runs, by the value at that path of an earlier step result in the same case. It never names a later
    step, a step of the same parallel group, or an observation. A harness control step is a source only when its
    control declares a result_contract_ref; a harness observation is never a source.'
  observed: 'An assertion operand of the exact form {"$observed": {"step": <step or observation id>, "path": <dotted
    path>}} is the value observed at that path. It is allowed only in a relational predicate (equals, not_equals,
    greater_than, less_than) and never names the assertion''s own target value. Assertions are evaluated after every
    step and observation of the case has run, so it may name any given step, when step (including a sibling of the
    same parallel group) or observation of the same case. In a relational predicate, a target or $observed path
    absent from the recorded result at evaluation makes the assertion an error, never a pass.'
closure_binding:
  closure_digest: 'subject.closure_digest and provenance.closure_digest name the pre-manifest closure the fixtures are
    derived from: the closure_digest that product_manifest.schema.yaml#closure_digest_definition defines (the canonical
    semantic digest of the ProductManifest without manifest_digest, closure_digest and conformance.compilation). Stage
    8 runs before Stage 13 writes manifest_digest, so a fixture IR never binds manifest_digest. The ProductManifest
    records both digests.'
digest_bases:
  product_authored_file: A product-authored file (a fixture case document named by topology
    conformance.fixture_case_refs, or the harness surface named by conformance.harness_surface_ref) is bound by
    "sha256:" + the lowercase hex sha256 of its raw bytes.
  derived_ir: A derived IR or derived index (law_index, a fixture IR, a conformance IR, the manifest closure) is bound
    by its semantic digest, "sha256:" + the lowercase hex sha256 of its canonical JSON (keys sorted, separators ","
    and ":", no ASCII escaping, UTF-8).
evaluation:
  presence: is_present holds iff the target path resolves in the recorded result; is_absent holds iff it does not;
    is_null holds iff it resolves to null. An absent path makes is_present and is_null fail and is_absent hold; it is
    never an error for these three predicates.
  relational: equals, not_equals, greater_than and less_than whose target path or $observed path is absent at
    evaluation are an error, never a pass and never a fail.
  count_where: 'The operand is exactly {where: [{path, predicate, operand?}, ...], count}. where is a non-empty list of
    clauses; each clause applies one scalar predicate other than result_contract_is (equals, not_equals, includes,
    excludes, greater_than, less_than, is_null, is_present, is_absent) at its dotted path of one group member result,
    with a literal operand exactly when the predicate takes one (never $from or $observed). count is a non-negative
    integer. The assertion holds iff exactly count group members satisfy every clause; a relational clause whose path
    is absent from a member makes that member not satisfy the clause.'
  paths: A path is dotted; a segment that is a non-negative integer indexes an array; the empty path is the whole
    result. A key containing "." is not expressible.
  precondition: 'A given step''s precondition is a flat map {<dotted path>: <literal>}: each value is a literal that is
    not a mapping and contains no $from or $observed. It holds iff the step result value at every path equals its
    literal. A precondition that does not hold is a setup error of the case, never a fail and never a pass.'
harness:
  controls: A harness control is a declared environment operation that is not a Gate action. The product declares its
    controls in its l9.harness-surface/v1 document (topology conformance.harness_surface_ref); a fixture never invents
    one. A given step of kind harness_control names a declared control_ref and carries a request shaped by the
    control's contract_ref.
  control_kinds:
    clock: Advances the controllable clock the system under test observes.
    journal_retention: Moves a retention horizon (for example, trims a journal before a sequence position).
    fault_injection: 'Makes one declared port method of target_port_ref fail with a declared code, before or after its
      effect takes place. Its request is {port_method, code, after_effect: before | after}.'
    authorization_policy: Sets the policy a declared authorization port answers with.
    internal_setup: A declared internal setup operation the product exposes only to its harness (for example a
      retention executor's hard erase). It is never a Gate action and never a when-operation, and a forbidden
      interface action stays forbidden.
  observations: A harness observation is a declared read-only observation outside the interface surface (for example
    a count of durable operation receipts, or a Gate registration). Its result is shaped by its result_contract_ref.
  context: 'Every Gate action step (given interface_action, when, when.steps) and every interface_action observation
    may carry a Gate invocation context {tenant_ref, principal_ref, authorization_ref?, budget_ms?, idempotency_key?}.
    A harness control step and a harness observation never carry one. Its values are fixture literals: never a $from
    or $observed reference. idempotency_key is the Gate transport idempotency key of that invocation; when it is
    absent the fixture does not constrain it.'
verification_classes:
  fixture_replay: The law is proven by replaying the fixture cases that cite it against the system under test.
  static_inspection: The law is proven by inspecting the product's declared artifacts without running it. No fixture
    case proves it, so its obligation is never executable and never passes through fixture replay.
  external_runtime_evidence: The law is proven only by evidence produced outside the fixture harness (for example
    production telemetry). Its obligation is never executable and never passes through fixture replay.
predicates:
  scalar:
  - equals
  - not_equals
  - includes
  - excludes
  - greater_than
  - less_than
  - is_null
  - is_present
  - is_absent
  - result_contract_is
  relational:
  - equals
  - not_equals
  - greater_than
  - less_than
  group:
  - count_where
type: object
required:
- schema
- subject
- authority
- interface_surface
- law_index
- fixture_cases
- unresolved
- provenance
properties:
  schema:
    const: l9.fixture-ir/v2
  subject:
    type: object
    required:
    - product_ref
    - closure_digest
    properties:
      product_ref:
        type: semantic_ref
      closure_digest:
        type: semantic_digest
  authority:
    type: object
    required:
    - authority_revision
    - compilation_profile_ref
    - stage
    properties:
      authority_revision:
        type: semantic_ref
      compilation_profile_ref:
        const: l9.compilation/product-build@1
      stage:
        const: fixtures
  interface_surface:
    type: object
    required:
    - actions
    - problem_contract_refs
    - setup_ports
    - forbidden_actions
    - harness_controls
    - harness_observations
    properties:
      actions:
        type: array
        min_items: 1
        items:
          type: object
          required:
          - action_ref
          - request_contract_ref
          - result_contract_ref
          - effect_class
          properties:
            action_ref:
              type: semantic_ref
            request_contract_ref:
              type: semantic_ref
            result_contract_ref:
              type: semantic_ref
            effect_class:
              type: semantic_ref
      problem_contract_refs:
        type: array
        items:
          type: semantic_ref
      setup_ports:
        type: array
        items:
          type: object
          required:
          - port_ref
          - contract_refs
          properties:
            port_ref:
              type: semantic_ref
            contract_refs:
              type: array
              min_items: 1
              items:
                type: semantic_ref
      forbidden_actions:
        type: array
        items:
          type: semantic_ref
      harness_controls:
        type: array
        items:
          type: object
          required:
          - control_ref
          - kind
          - contract_ref
          properties:
            control_ref:
              type: semantic_ref
            kind:
              enum:
              - clock
              - journal_retention
              - fault_injection
              - authorization_policy
              - internal_setup
            target_port_ref:
              type: semantic_ref
            contract_ref:
              type: semantic_ref
            result_contract_ref:
              type: semantic_ref
      harness_observations:
        type: array
        items:
          type: object
          required:
          - observation_ref
          - result_contract_ref
          properties:
            observation_ref:
              type: semantic_ref
            result_contract_ref:
              type: semantic_ref
  law_index:
    type: array
    min_items: 1
    items:
      type: object
      required:
      - law_ref
      - law_kind
      - statement
      - verification_class
      - source
      properties:
        law_ref:
          type: semantic_ref
        law_kind:
          enum:
          - product_invariant
          - admitted_contract
          - admitted_invariant
        statement:
          type: string
        verification_class:
          enum:
          - fixture_replay
          - static_inspection
          - external_runtime_evidence
        source:
          type: object
          required:
          - artifact
          - revision
          - digest
          properties:
            artifact:
              type: semantic_ref
            revision:
              type: semantic_ref
            digest:
              type: semantic_digest
  fixture_cases:
    type: array
    min_items: 1
    items:
      type: object
      required:
      - id
      - disposition
      - source_law_refs
      - given
      - when
      - expect
      - provenance
      properties:
        id:
          type: string
        disposition:
          enum:
          - executable
          - unresolved
        source_law_refs:
          type: array
          min_items: 1
          items:
            type: semantic_ref
        blocked_by:
          type: array
          items:
            type: semantic_ref
        given:
          type: object
          required:
          - steps
          properties:
            steps:
              type: array
              items:
                type: object
                required:
                - id
                - kind
                - operation
                - request
                properties:
                  id:
                    type: string
                  kind:
                    enum:
                    - interface_action
                    - port_fixture
                    - harness_control
                  operation:
                    type: semantic_ref
                  request:
                    type: object
                  precondition:
                    type: object
                  context:
                    type: object
                    required:
                    - tenant_ref
                    - principal_ref
                    properties:
                      tenant_ref:
                        type: semantic_ref
                      principal_ref:
                        type: semantic_ref
                      authorization_ref:
                        type: semantic_ref
                      budget_ms:
                        type: any
                      idempotency_key:
                        type: string
        when:
          type: object
          required:
          - mode
          properties:
            mode:
              enum:
              - single
              - sequence
              - parallel
            operation:
              type: semantic_ref
            request:
              type: object
            context:
              type: object
              required:
              - tenant_ref
              - principal_ref
              properties:
                tenant_ref:
                  type: semantic_ref
                principal_ref:
                  type: semantic_ref
                authorization_ref:
                  type: semantic_ref
                budget_ms:
                  type: any
                idempotency_key:
                  type: string
            steps:
              type: array
              items:
                type: object
                required:
                - id
                - operation
                - request
                properties:
                  id:
                    type: string
                  operation:
                    type: semantic_ref
                  request:
                    type: object
                  context:
                    type: object
                    required:
                    - tenant_ref
                    - principal_ref
                    properties:
                      tenant_ref:
                        type: semantic_ref
                      principal_ref:
                        type: semantic_ref
                      authorization_ref:
                        type: semantic_ref
                      budget_ms:
                        type: any
                      idempotency_key:
                        type: string
        expect:
          type: object
          required:
          - observations
          - assertions
          properties:
            observations:
              type: array
              items:
                type: object
                required:
                - id
                - kind
                - operation
                - request
                properties:
                  id:
                    type: string
                  kind:
                    enum:
                    - interface_action
                    - harness_observation
                  operation:
                    type: semantic_ref
                  request:
                    type: object
                  context:
                    type: object
                    required:
                    - tenant_ref
                    - principal_ref
                    properties:
                      tenant_ref:
                        type: semantic_ref
                      principal_ref:
                        type: semantic_ref
                      authorization_ref:
                        type: semantic_ref
                      budget_ms:
                        type: any
                      idempotency_key:
                        type: string
            assertions:
              type: array
              min_items: 1
              items:
                type: object
                required:
                - id
                - law_ref
                - target
                - predicate
                properties:
                  id:
                    type: string
                  law_ref:
                    type: semantic_ref
                  target:
                    type: object
                    required:
                    - kind
                    properties:
                      kind:
                        enum:
                        - step
                        - group
                        - observation
                      ref:
                        type: string
                      path:
                        type: string
                  predicate:
                    enum:
                    - equals
                    - not_equals
                    - includes
                    - excludes
                    - greater_than
                    - less_than
                    - is_null
                    - is_present
                    - is_absent
                    - result_contract_is
                    - count_where
                  operand:
                    type: any
        provenance:
          type: object
          required:
          - derived_from
          properties:
            derived_from:
              enum:
              - law_index
              - owner_authored_case
            derivation_ref:
              type: semantic_ref
  unresolved:
    type: array
    items:
      type: object
      required:
      - case_ref
      - result
      - reason
      properties:
        case_ref:
          type: string
        result:
          enum:
          - unresolved
          - incompatible
          - unsat
          - ambiguous
        reason:
          type: string
  provenance:
    type: object
    required:
    - closure_digest
    - law_index_digest
    - compiler
    properties:
      closure_digest:
        type: semantic_digest
      law_index_digest:
        type: semantic_digest
      compiler:
        type: object
        required:
        - compiler_version
        properties:
          compiler_version:
            type: semantic_ref
semantic_rules:
- every_source_law_ref_resolves_to_exactly_one_law_index_entry_with_source_provenance
- law_index_refs_are_unique
- provenance_law_index_digest_is_the_semantic_digest_of_law_index
- every_law_index_entry_resolves_in_the_consumed_manifest_resolved_closure_at_its_recorded_revision_and_digest
- every_fixture_case_cites_at_least_one_source_law_and_every_assertion_law_ref_is_one_of_the_case_source_law_refs
- a_single_when_names_exactly_one_operation_and_request_and_no_steps
- a_sequence_when_names_at_least_one_step_and_a_parallel_when_names_at_least_two_steps_and_neither_names_a_top_level_operation
- every_when_operation_and_every_interface_action_setup_operation_is_an_interface_surface_action
- every_port_fixture_setup_operation_is_a_contract_ref_of_a_declared_setup_port
- every_interface_action_observation_is_an_interface_surface_action_whose_effect_class_is_read_observation
- every_harness_observation_names_a_declared_harness_observation
- every_harness_control_step_names_a_declared_harness_control
- a_fault_injection_control_declares_a_target_port_ref_and_its_step_request_names_port_method_code_and_after_effect_before_or_after
- only_fault_injection_and_internal_setup_controls_name_a_target_port_and_no_harness_control_writes_system_under_test_state_otherwise
- no_harness_control_or_harness_observation_ref_is_an_interface_surface_action
- invocation_context_appears_only_on_gate_action_steps_and_interface_action_observations_and_its_values_are_fixture_literals_and_budget_ms_is_a_non_negative_integer
- no_forbidden_action_is_an_interface_surface_action_or_names_any_step_or_observation_operation
- every_assertion_targets_a_when_step_the_when_group_or_a_declared_observation_and_never_a_given_step
- count_where_targets_only_a_when_group_and_scalar_predicates_never_target_a_group
- a_count_where_operand_is_a_non_empty_where_list_of_path_scalar_predicate_and_literal_operand_clauses_and_a_non_negative_integer_count
- count_where_holds_iff_exactly_count_group_members_satisfy_every_where_clause
- result_contract_is_names_the_target_action_result_contract_or_a_declared_problem_contract
- no_expected_value_derives_from_the_system_under_test
- an_observed_operand_appears_only_in_a_relational_predicate_and_never_names_its_own_target_value
- a_from_reference_names_only_an_earlier_step_of_the_same_case_and_never_a_step_of_its_own_parallel_group
- a_from_reference_names_a_harness_control_step_only_when_that_control_declares_a_result_contract_and_never_names_a_harness_observation
- a_relational_assertion_whose_target_or_observed_path_is_absent_at_evaluation_is_an_error_never_a_pass
- is_present_holds_iff_the_target_path_resolves_is_absent_iff_it_does_not_and_is_null_iff_it_resolves_to_null_and_an_absent_path_is_never_an_error_for_them
- a_given_step_precondition_is_a_flat_map_of_dotted_paths_to_literals_that_are_not_mappings_and_contain_no_value_reference
- a_precondition_holds_iff_every_path_equals_its_literal_and_one_that_does_not_hold_is_a_setup_error_never_a_fail_or_a_pass
- step_observation_assertion_and_case_ids_are_unique_within_their_scope
- an_unresolved_case_is_listed_in_unresolved_with_a_non_resolved_result_and_names_what_blocks_it
- an_executable_case_has_no_blocked_by_and_is_not_listed_in_unresolved
- subject_and_provenance_closure_digest_are_equal
- subject_closure_digest_is_the_closure_digest_of_the_consumed_product_manifest
- interface_surface_actions_problem_contracts_and_setup_ports_are_exactly_lowered_from_the_consumed_manifest
- harness_controls_and_harness_observations_equal_the_product_harness_surface_entries_without_implementation_ref_for_the_same_product
- fixture_ir_adds_no_law_and_is_never_semantic_authority
enforcement:
  structural: This schema, through the l9.schema-definition/v1 interpreter.
  semantic_rules: fixture-derivation-validator/v1 (solver_catalog.yaml, stage fixtures). In this repository RC-035
    (scripts/validate-semantics.py) runs the reference validator scripts/fixture_conformance_ir.py over the positive
    and negative fixtures under ops/fixtures/fixture-conformance-ir/. It checks every rule decidable from the document
    alone, proves the evaluation rules with the reference evaluator over recorded results, and checks the closure and
    harness-surface correspondence rules against a consumed manifest witness and a harness-surface witness. The
    law-closure and interface-lowering rules need a resolved manifest closure and are the solver's obligation.
```

</details>

### 3.3 Registration

The surfaces are those `harness-surface@2` (`be3bc27`) and `implementation-ir@2` (`591d9ea`) changed. `semantics/solver_catalog.yaml` needs no change: `fixture-derivation-validator/v1` handles the semantic class `fixture_ir` (:45-52). `semantics/binding_catalog.yaml` needs no change: `pytest/v2` maps `context` as a whole, and RC-035 pins its map keys exactly (`scripts/validate-semantics.py:17469-17484`), so a new key there would be a binding successor that nothing needs. `semantics/compilation_profiles.yaml:189,264` name the semantic class `fixture_ir`, not a version.

Proposed text (applied in a scratch clone for this packet, never pushed):

```diff
diff --git a/scripts/validate-semantics.py b/scripts/validate-semantics.py
--- a/scripts/validate-semantics.py
+++ b/scripts/validate-semantics.py
@@ -17435,6 +17435,14 @@ RC035_SCHEMAS = {
         "fixture-derivation-validator/v1",
         "fixtures",
     ),
+    # Successor with the invocation-context idempotency_key (Quantum-L9/.github#304);
+    # same route, same producing solver.
+    "semantics/fixture_ir_v2.schema.yaml": (
+        "l9.schema/fixture-ir@2",
+        "l9.fixture-ir/v2",
+        "fixture-derivation-validator/v1",
+        "fixtures",
+    ),
     "semantics/conformance_ir.schema.yaml": (
         "l9.schema/conformance-ir@1",
         "l9.conformance-ir/v1",
diff --git a/semantics/generic_compiler_manifest.yaml b/semantics/generic_compiler_manifest.yaml
--- a/semantics/generic_compiler_manifest.yaml
+++ b/semantics/generic_compiler_manifest.yaml
@@ -108,6 +108,7 @@ requires:
   - implementation_ir.schema.yaml
   - implementation_ir_v2.schema.yaml
   - fixture_ir.schema.yaml
+  - fixture_ir_v2.schema.yaml
   - conformance_ir.schema.yaml
   - harness_surface.schema.yaml
   - harness_surface_v2.schema.yaml
diff --git a/semantics/ir_catalog.yaml b/semantics/ir_catalog.yaml
--- a/semantics/ir_catalog.yaml
+++ b/semantics/ir_catalog.yaml
@@ -34,6 +34,11 @@ irs:
   semantic_class: fixture_ir
   purpose: Canonical language-neutral representation of a fixture including setup, semantic action, expected consequence,
     source law references, and provenance.
+- id: l9.fixture-ir/v2
+  semantic_class: fixture_ir
+  purpose: l9.fixture-ir/v1 plus the optional invocation-context idempotency_key, the Gate transport idempotency key of
+    a Gate action step or interface_action observation (schema l9.schema/fixture-ir@2). It adds no law and is never
+    semantic authority.
 - id: l9.conformance-ir/v1
   semantic_class: conformance_ir
   purpose: Canonical representation of executable conformance obligations before target-specific rendering or execution.
@@ -147,6 +152,17 @@ allowed_transitions:
   - binding_selection
   - lowering
   - compilation
+- from: l9.law-ir/v1
+  to: l9.fixture-ir/v2
+  operations:
+  - derivation
+  - fixture_case_expansion
+- from: l9.fixture-ir/v2
+  to: l9.conformance-ir/v1
+  operations:
+  - binding_selection
+  - lowering
+  - compilation
 - from: l9.conformance-ir/v1
   to: l9.architecture-ir/v1
   operations:
```

The two `allowed_transitions` entries are Q3. They mirror the v1 edges at `ir_catalog.yaml:139-149`, as `591d9ea` gave `implementation-ir/v2` the edges of v1. `harness-surface@2` added none because v1 has none.

Still to write at admission time, not drafted here because they are validator code and fixtures, not semantics:

| Surface | Change |
|---|---|
| `scripts/validate-semantics.py` | a new RC (the next free number; RC-047 is the highest on `d5e38fd`, :23373) proving v2 is v1 plus exactly the section 3.2 delta, with `@1` pinned by canonical-JSON digest (`sha256:60ca32af6efd5aa8f4cf55d25da60d2c9f1dc5d70822868fc69d61cf8ea77cee`) as RC-041 pins harness-surface v1 (:20776-20875); free-text keys `purpose`, `witness`, `interim_law_input`, `harness` |
| `scripts/fixture_conformance_ir.py` | `run_suite` loads `fixture_ir_v2.schema.yaml` beside v1 (:1334-1346, as `h2schema` does for harness-surface v2) and runs the v2 positives and negatives of section 4 |
| `ops/fixtures/fixture-conformance-ir/` | the section 4 witnesses |
| `docs/semantic-foundation/<release version>/` | `README.md`, `MANIFEST.md`, `HASHES.sha256`, `RELEASE_VALIDATION.md` (the v3.51.0 file set); the version is computed at release cut (section 8) |
| `fixture_ir.schema.yaml`, `conformance_ir.schema.yaml`, `harness_surface*.schema.yaml`, `binding_catalog.yaml`, `solver_catalog.yaml`, `projection_profiles.yaml` | byte-identical |

Measured on the scratch clone (section 3.2 file plus the registration diff above):

- `make validate`: every RC passes, including RC-035 with the v2 entry. The only failures are SC-008 and SC-010, because the newest release record (v3.55.0) does not list the new file and hashes: the release record above is what clears them. The result is the same with and without the Q3 edges.
- `make check`: passes.

### 3.4 Predicted admission subject

`python3 .claude/skills/l9-projection-admission/scripts/discover_admission_subject.py --checkout . --base d5e38fd… --candidate <scratch commit> --main-ref d5e38fd…`, run twice (with and without the Q3 edges), returned the same result both times: status `pass`, exit 0.

| Kind | New | Changed | Declared revision needed |
|---|---|---|---|
| `schemas` | `fixture_ir_v2.schema.yaml` | none | no |
| `canonical_sources` | none | `l9.source/ir-catalog@1` | no: a ledger content change is a subject without a declaration (`discover_admission_subject.py:45-48`) |
| every other kind | none | none | none |

`required_dependencies`, `revisions`, `superseded`, `changed_derived_coordinates` and `unclassified_changes` are all empty. The `generic_compiler_manifest.yaml` line is not a separate subject: its `requires.artifact_schemas` is stripped from the compiler-artifact census (`check_admission_closure.py:126-134`), and the schema it registers is the subject. The subject declaration it writes:

```json
{"schema": "l9.projection-admission-subject/v1", "canonical_sources": ["l9.source/ir-catalog@1"], "schemas": ["fixture_ir_v2.schema.yaml"]}
```

Re-run with `--declared` on that file: status `pass`. At admission the base is the admitted v3.55.0 tree, not `d5e38fd`. If v3.55.0 is admitted without further change to these files, the #304 records are expected to be the two above; anything else in the subject then comes from other releases between them, not from #304.

## 4. Witnesses

Base: the State case at specimen :1201-1276. Its `when` is a single `state.create` with `request.operation_id: op.create.o1` and `context: {tenant_ref: tenant-a, principal_ref: agent-a, budget_ms: 30000}`. Its assertions expect `when.status = failed`, `when.code = INVALID_REQUEST`, `when.operation_id = op.create.o1`, and the `state.operation.inspect` observation `o1.status = not_found` (no durable receipt).

**Positive (P1, State).** Under `schema: l9.fixture-ir/v2`, `when.context` gains `idempotency_key: <a literal ≠ op.create.o1>`. The case becomes `disposition: executable`, loses `blocked_by`, and leaves `unresolved`. It must pass every v2 structural check and every semantic rule. The literal is State-authored; `op.create.mismatch` is illustrative only.

**Positive (P2, RC-035).** `positive/fixture_ir.yaml` with `schema: l9.fixture-ir/v2` and `idempotency_key` added to one `when.context` passes. A v2 document with no `idempotency_key` anywhere also passes (the term is optional). Both measured in section 2.

**Negative (RC-035 mutations of P2).**

| Id | Mutation | Rejected by |
|---|---|---|
| N1 | `idempotency_key: {"$from": {step: …, path: operation_id}}` | structural (`type: string`): a mapping is not a string, so both interpreters stop at shape before the context rule. Measured. The context rule's literal clause keeps covering `$from` in the other members (f30, f50). |
| N2 | `idempotency_key` on a `harness_control` step's context | the context rule (context only on Gate action steps), as f32 |
| N3 | `idempotency_key: 7`, and `idempotency_key: ""` | structural (`type: string`). Measured. |
| N4 | a document with `schema: l9.fixture-ir/v1` validated against `@2` | structural (`const`). Measured. |

**Runtime negative control (State).** The same case with `idempotency_key` equal to `op.create.o1` must fail its assertions. This proves the key reaches the Gate packet and that the case is not passing on the default.

Finding F-304-1 (corrected): a v1 document carrying `idempotency_key` passes `@1` structurally in both interpreters. The engine refuses it through its no-law check; the `.github` reference suite accepts it because it leaves that rule external. No v1 negative exists for it. Option A's new const is the guard for structural-only consumers; Q6 is whether the reference suite should also check the rule.

## 5. Downstream propagation and verification

Order: Foundation release, then admission, then the compiler binding, then `l9-conformance`, then State. The compiler's current binding is itself `candidate_not_admitted` (`BINDING.yaml:1-14`), although `@1` was admitted at v3.44.0, so a rehearsal before admission is candidate-authority evidence only.

### 5.1 `Quantum-L9/.github`

Section 3. Verified by RC-035 (P2, N1-N4), the new RC, `make validate` and `make check`; then `discover_admission_subject.py --declared` and `check_admission_closure.py --require released` reaching `RELEASED_CANDIDATE`.

### 5.2 `Quantum-L9/l9-semantic-compiler-engine` (main `2a8fc06`)

| Consumer | Today | Change |
|---|---|---|
| `src/l9_semantic_compiler/resources/conformance/BINDING.yaml:12-38` | `l9.binding/conformance-closure@1`, `fixture_ir` pinned to `l9.fixture-ir/v1`, sha256 `8d9443ba…`, source `.github` v3.40.0 | a new binding version (its header :11: "Replacing these bytes requires a new binding version") carrying the `fixture_ir_v2.schema.yaml` bytes and digest, sourced from the release that carries them |
| `src/l9_semantic_compiler/product/birth_closure.py:91,104,126-146` | `BINDING_REF = "l9.binding/conformance-closure@1"`; loads and digest-verifies the bound schemas | follows the new binding ref |
| `src/l9_semantic_compiler/passes/fixture_lowering.py:367` | the derived document's `schema` is the literal `l9.fixture-ir/v1`; the product document's own `schema` is neither read nor compared (`_DERIVED_BLOCKS` :45-51), and `fixture_cases` are copied verbatim (:378) | emit the bound schema's const. Without this change a v2 product document is lowered under the v1 const and refused by the no-law check (section 2), which is fail-closed but leaves the case unrunnable. |
| `src/l9_semantic_compiler/passes/fixture_ir.py:1-33` | docstring and `FIXTURE_IR_SCHEMA = "l9.fixture-ir/v1"` (defined, not read elsewhere in `src`) | name v2 |
| `src/l9_semantic_compiler/passes/fixture_ir.py:430-460` (`_rule_context`), `:768-788` (`_undeclared`, no-law) | descriptor-driven | no change: the key becomes declared when the v2 descriptor is bound; the rule set is unchanged |
| `src/l9_semantic_compiler/passes/pytest_suite.py:178-179,189,207,212,230` | passes `context` to `driver.interface_action` verbatim | no change; one rendering test that a context carrying `idempotency_key` reaches the driver unchanged |
| `src/l9_semantic_compiler/passes/conformance.py:39,137` and `tests/test_conformance_stages.py:40,99,131` | lock pins `fixture_ir_schema` | pin the v2 bytes in the lock that binds them |
| `tests/specimens/l9-state-354a177/` | State at `354a177` | a new specimen at the State commit that adopts v2 |

Verified by: the engine test suite; a candidate-only compiler receipt at the release head whose State rehearsal shows 74/74 cases `executable` and STATE-IDEMP-001, STATE-GATE-001 and STATE-PROBLEM-001 as `executable` obligations; and P1 and N1-N4 reproduced through the engine validator.

### 5.3 `Quantum-L9/l9-conformance` (main `33d16d3`)

| Consumer | Today | Change |
|---|---|---|
| `l9_conformance/closure.py:42` | `FIXTURE_IR_SCHEMA: Final = "l9.fixture-ir/v1"` | accept `l9.fixture-ir/v2` |
| `l9_conformance/closure.py:320-323` (`law_index`) | refuses any fixture-IR schema other than v1 | same |
| `l9_conformance/closure.py:391` (`suite_binding`) | `fixture_ir_ref=FIXTURE_IR_SCHEMA` | the fixture IR's own schema |
| `l9_conformance/closure.py:225-242` (`_schema_sources`) | generic over `schema_binding.schemas` | no change |
| `tests/golden/closure.json:184,241` | v1 refs and digest | a v2 golden closure |

The runner never reads `context`; the rendered `pytest/v2` suite and the product driver do. Verified by its test suite with a v2 golden closure, and a candidate-authority run over the State closure in which the case executes.

### 5.4 `Quantum-L9/l9-state` (`354a177`)

| Consumer | Today | Change |
|---|---|---|
| `src/l9_state_conformance_harness/driver.py:298-303` | `idempotency_key=request.get("operation_id")` | `context.idempotency_key` when present, else the working-assumption default `request.operation_id` |
| `fixtures/conformance/STATE_FIXTURE_CASES.yaml` | header pins v1 (:1-2); the case at :1201-1276 and its `unresolved` entry at :9252-9256 | `schema: l9.fixture-ir/v2`, the new pin, P1, and the `unresolved` entry removed |
| `contracts/STATE_HARNESS_CONTRACTS.yaml:124-127` | `working_assumption`: every key equals `request.operation_id` | restate as the default when a case does not set the key |
| `tests/fixture_case_runner.py:1,162-166` | docstring v1; passes `context` through | docstring only |

Verified by: `tests/fixture_case_runner.py` running P1 green and the runtime negative control red; the existing `tests/test_architecture.py::test_gate_ingress_validation_returns_canonical_invalid_request_problem` stays green.

## 6. Option B: out of scope

- Foundation: no change. The ruling is recorded on #304.
- State removes the case from its fixture document, along with its `unresolved` entry. Keeping it `unresolved` would leave all three obligations unresolved.
- Effect: the three laws keep their other witnesses (5, 1 and 13). The mismatch guard keeps only `test_architecture.py`, which the conformance denominator does not count. STATE-GATE-001 drops to a single fixture witness.
- Cost: the one fixture-replay proof that a mutation refuses a mismatched transport key is lost, for every product with the same Gate guard. State's driver can never send a mismatched key from a fixture (`driver.py:303`).

## 7. Out of scope here

The Stage 8 stage projection `l9.projection/stage-fixtures@1` selects only `$.irs[?(@.id=="l9.fixture-ir/v1")]` and the transitions into it (`semantics/projection_profiles.yaml:832-865`). Option A leaves it unchanged, so its bag does not carry the v2 IR record. That matches precedent: `implementation-ir@2` (`591d9ea`) left `stage-implementation`'s v1 selectors (:1101-1102) unchanged, and an admitted profile version is immutable. A `stage-fixtures@2` would be a separate decision (Q3).

## 8. Release

An ADDITIVE SUCCESSOR CANDIDATE whose release number is not claimed here. It is computed at release cut by the admission tooling. It follows the v3.55.0 admission (#349), and its order relative to the autonomy-activation release (#353) is set by the Foundation CTO. The v3.56.0 claim of the earlier revision of this packet is withdrawn. The v3.55.0 packet lists #304 as "tracked separately; `fixture_ir.schema.yaml` is unchanged". Nothing here is cut.

## 9. Owner questions

### 9.1 Resolution (FND-L1c, 2026-12-10)

The operator chose Option A (decision CNV-18, 2026-12-10, binding, relayed by the Foundation CTO as `[FND-A8]`): "Proceed from your #346 candidate. Preserve fixture-ir@1; prepare the MINIMAL fixture-ir@2 successor that expresses the existing transport-idempotency obligation (context idempotency_key). No scenario deletion, no coverage reduction." The questions below are resolved from that decision and the evidence in 9.2. Only Q6 remains with the owner.

| # | Resolution | Basis |
|---|---|---|
| Q0 | **A.** | CNV-18 |
| Q1 | **Successor `l9.schema/fixture-ir@2`; `@1` byte-identical** (sha256 `8d9443ba…`, verified by `candidate/verify_successor.py`). | CNV-18 ("Preserve fixture-ir@1 … fixture-ir@2 successor"); lifecycle immutability; IR-schema precedent (section 3.1) |
| Q2 | **#304 takes `@2`.** The law-ir successor that `@1`'s `interim_law_input.follow_up` anticipates becomes the next successor of `@2`. The `@2` text already says "a successor of l9.schema/fixture-ir@2", so no number is reserved twice. | CNV-18 names `fixture-ir@2` for this delta; no `law_ir` schema exists to fold in |
| Q3 | **Keep the two `allowed_transitions` edges; no `stage-fixtures@2`.** Without the `law-ir/v1 → fixture-ir/v2` and `fixture-ir/v2 → conformance-ir/v1` edges, no declared transition produces or consumes a v2 document. The edges mirror v1's, as `591d9ea` did for `implementation-ir/v2`. Validation and the predicted subject are identical with and without them. A stage-projection successor is new projection machinery and falls outside the architecture freeze. `conformance-ir@1` consumes v2 unchanged. | precedent `591d9ea`; freeze; section 3.3/3.4, measured again in `candidate/` |
| Q4 | **`idempotency_key: {type: string}`**. | Gate SDK parameter name; opaque transport token (section 9.2) |
| Q5 | **No new rule.** The term is allowed wherever a Gate invocation context is, and `semantic_rules` and `enforcement` are unchanged (verified). | the "MINIMAL" clause of CNV-18; every Gate call carries a transport key; mutation-only is State's product meaning |
| Q6 | **Owner-reserved, not in this candidate.** Whether the `.github` reference suite should also check the undeclared-field part of `fixture_ir_adds_no_law_and_is_never_semantic_authority`, with a v1 negative for F-304-1, is a validator change rather than a schema successor, and CNV-18 asks for the minimal successor. F-304-1 is recorded as a witness: the reference suite accepts a v1 document carrying the key, and the engine refuses it (`candidate/evidence/witness.jsonl`). | CNV-18 scope; freeze |

### 9.2 Questions as prepared (2026-12-09)

| # | Question | Status | Evidence | Remaining owner decision |
|---|---|---|---|---|
| Q0 | Option A or B? | owner decision | sections 2 and 6: under B no State fixture can ever send a mismatched key (`driver.py:303`) | A or B |
| Q1 | Successor `@2`, or an in-place declared revision of `@1`? | evidence favors `@2` | `@1` is admitted (ADR-041:33-37); lifecycle `admitted_revision_content_is_immutable` (`lifecycle.yaml:35`); IR-schema precedent is successors (`be3bc27`, `591d9ea`); the structural-only consumer argument (section 3.1) | confirm `@2` |
| Q2 | `@1` reserves `l9.schema/fixture-ir@2` for replacing `law_index` with the law-ir reference | partly resolved | the reservation is in admitted `@1` (`fixture_ir.schema.yaml:34-35`), ADR-037:26 and `docs/campaigns/01-foundation-compiler-cto-campaign.md:290-307`. `@1` cannot be edited, so it keeps naming `@2`. No `law_ir` schema exists (`ls semantics/`), so that successor is not ready. The proposed `@2` text says "a successor of l9.schema/fixture-ir@2", which leaves the number open. | whether #304 takes `@2` (and the law-ir successor becomes the next one), or #304 waits for law-ir and both land as one `@2` |
| Q3 | `ir_catalog.yaml` edges for `l9.fixture-ir/v2`, and does `conformance-ir@1` consume v2 unchanged? | resolved except the edges | the `irs` record is required: RC-035 requires the const to be an `ir_catalog` id (`validate-semantics.py:17494-17542`). Edges or not, validation and the predicted subject are identical (section 3.3/3.4), and no declared revision is needed. `conformance_ir.schema.yaml` names v1 only in `purpose` prose (:20); its fields (`fixture_ir_digest` :61-67, :207-213) and rules (:227-241) refer to "the consumed fixture IR" with no version, and `compilation_profiles.yaml:189,264` name the class `fixture_ir`, so `conformance-ir@1` consumes v2 with no successor. | add the two edges (precedent `591d9ea`) or not; whether a `stage-fixtures@2` projection is wanted (section 7; default no) |
| Q4 | Term name and type | evidence supports `idempotency_key: string` | the Gate SDK parameter that builds the packet is `idempotency_key` (`l9-state` `driver.py:303`); State names it `header.idempotency_key` (`workflow-spec.yaml:66`). The other members are L9 names, not Gate field names (`budget_ms` becomes `timeout_ms`, `tenant_ref` becomes `tenant.org_id`, `driver.py:293,302`), and Foundation has no idempotency term (section 2). `string` and `semantic_ref` validate identically; `string` records that the key is an opaque transport token, not a semantic identity. | confirm the name and type |
| Q5 | Only on mutation actions (a new rule), or on any Gate action (no new rule)? | evidence supports no new rule | every Gate invocation carries a transport idempotency key (`driver.py:298-303` sets one for every call, reads included); only State's guard is mutation-only (`workflow-spec.yaml:158-170`). Restricting it would make the fixture IR state which actions take the key, which is Gate or product meaning, not fixture shape. | confirm no new rule |
| Q6 | Should undeclared context members be refused? | resolved for the engine | the engine already refuses them through the no-law check (`passes/fixture_ir.py:768-788`); the reference suite does not (`scripts/fixture_conformance_ir.py:117-121`). Closing this in the reference suite is a validator change, not a schema successor. | whether the `.github` reference suite should check the undeclared-field part of `fixture_ir_adds_no_law_and_is_never_semantic_authority`, with a v1 negative for F-304-1, in this release or later |

UNKNOWN: whether v3.55.0 is admitted unchanged (it fixes the admission base of section 3.4), and the State-authored literal of P1.

## Authority

`Quantum-L9/.github` owns `l9.fixture-ir`. This candidate is a proposal. It grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
