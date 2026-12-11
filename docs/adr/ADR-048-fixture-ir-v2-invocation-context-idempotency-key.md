# ADR-048 — fixture-ir@2: the invocation-context idempotency_key

**Status:** Proposed for semantic-foundation v3.57.0 (ADDITIVE SUCCESSOR CANDIDATE, stacked on the v3.56.0 candidate). Not accepted. This record states the candidate and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`), recorded here verbatim before the status changes. No agent writes that decision.

## Context

`l9.schema/fixture-ir@1` (admitted through v3.44.0, ADR-041) closes the Gate invocation context of a fixture step to `{tenant_ref, principal_ref, authorization_ref?, budget_ms?}`. A fixture case therefore cannot state the Gate transport idempotency key of an invocation. Quantum-L9/l9-state's case `state.create.transport_idempotency_key_must_match_operation` (State `354a177`, `fixtures/conformance/STATE_FIXTURE_CASES.yaml`) needs a key that differs from the request's own `operation_id`. It is `unresolved`, blocked by `urn:l9:state:unknown:FixtureContextTransportIdempotencyKey`. Because a conformance obligation is unresolved whenever any witnessing case is, the gap holds STATE-IDEMP-001, STATE-GATE-001 and STATE-PROBLEM-001 unresolved (Quantum-L9/.github#304).

The operator chose option A (decision CNV-18, 2026-12-10): "Proceed from your #346 candidate. Preserve fixture-ir@1; prepare the MINIMAL fixture-ir@2 successor that expresses the existing transport-idempotency obligation (context idempotency_key). No scenario deletion, no coverage reduction." The candidate is `docs/candidates/304-fixture-context-idempotency/` (Quantum-L9/.github#346, completed by Quantum-L9/.github#356). Its owner questions Q0–Q5 are resolved in its section 9.1, and Q6 stays with the owner, outside this subject.

## Decision (proposed)

Register `l9.schema/fixture-ir@2` (payload `l9.fixture-ir/v2`) as a successor of `@1`.

- `@2` is `@1` plus one optional property, `idempotency_key: {type: string}`, in each of the four Gate invocation-context descriptors: the given interface-action step, `when`, `when.steps[]` and `expect.observations[]`. `required` is unchanged in all four. The `harness.context` prose names the term: it is the Gate transport idempotency key of that invocation, and when it is absent the fixture does not constrain it.
- No default is declared. "Equals `request.operation_id`" is State's product-local working assumption, and declaring it would add law.
- `semantic_rules` (38) and `enforcement` are unchanged. The existing context rule already covers the term: it is allowed only on Gate action steps and interface-action observations, and its value is a fixture literal.
- `@1` stays byte-identical (sha256 `8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14`). A successor is used, not an in-place revision: `@1` is admitted, its member set is closed by its own prose, and consumers dispatch on the payload const, so only a new const makes a structural-only consumer fail closed (candidate section 3.1).
- `semantics/ir_catalog.yaml` gains the `l9.fixture-ir/v2` record and the transitions `l9.law-ir/v1 → l9.fixture-ir/v2` and `l9.fixture-ir/v2 → l9.conformance-ir/v1`, which mirror v1's (Q3, precedent `591d9ea`). `l9.schema/conformance-ir@1` consumes v2 unchanged, and no `stage-fixtures@2` projection is added.

Registration and enforcement:

- `semantics/generic_compiler_manifest.yaml` lists `fixture_ir_v2.schema.yaml` in `artifact_schemas`.
- `scripts/validate-semantics.py`: an `RC035_SCHEMAS` entry (same route and solver as `@1`), and RC-048, which pins `@1` by canonical-JSON digest (`sha256:60ca32af6efd5aa8f4cf55d25da60d2c9f1dc5d70822868fc69d61cf8ea77cee`) and proves that `@2` is `@1` plus exactly this delta, rejecting 11 mutations (the RC-041 pattern).
- `scripts/fixture_conformance_ir.py` loads `@2` beside `@1`. RC-035 validates the keyed and key-less v2 positives (`ops/fixtures/fixture-conformance-ir/positive/fixture_ir_v2.yaml`), rejects the negatives `i01`–`i05` (candidate witnesses N1, N2, N3a, N3b, N4), and checks that the v2 rule set equals v1's.

## Subject

Measured by `discover_admission_subject.py` from the admitted base v3.55.0 (ADR-046, admission commit `88f6f96c2c1d7b61d7be3ede05df603f2174110b`, `semantics/` tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2`) and again from its stack parent, the v3.56.0 candidate head `5bf26f004e10ac94a59ad84281ad4205775bffa9` (Quantum-L9/.github#358, ADR-047), with the same result (status `pass`, no gaps, no unclassified changes; `--declared` exits 0). It equals the subject the candidate predicted (`docs/candidates/304-fixture-context-idempotency/candidate/subject.json`).

- `schemas`: `fixture_ir_v2.schema.yaml` (new; `l9.schema/fixture-ir@2`)
- `canonical_sources`: `l9.source/ir-catalog@1` (changed ledger content; no declared revision is needed)

No invariant, vocabulary term, contract, source class, projection or composition profile, or compiler artifact changes. See `docs/semantic-foundation/v3.57.0/RELEASE_VALIDATION.md` for the approved tree, digests and gate verdicts.

| Item | Value |
|---|---|
| Candidate `semantics/` tree | `0eb39913f3c8aa0ece9679995a8cb23cc95c1d70` (stacked on v3.56.0; `b0016a9ae5f2e5979cac476cc64966c9a2dc924e` for this subject alone over main) |
| `fixture_ir_v2.schema.yaml` | sha256 `e513d69947877ac90c1d533f080ec80ecf87ec6ddf901ffd7e4d733ef5e3550f` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Consequences

- Good: the State case becomes expressible, and the transport-key guard gains a fixture-replay witness. No scenario is deleted and no coverage is reduced.
- Neutral: consumers move by binding `@2`. The compiler binding, `l9-conformance` and `l9-state` changes are downstream work (candidate section 5), after admission.
- Not claimed: any downstream realization, runtime behavior or authority. Q6 (whether the reference suite should also check the undeclared-field part of `fixture_ir_adds_no_law_and_is_never_semantic_authority`) stays with the owner.

## Links

- Candidate: Quantum-L9/.github#346 and #356 (`docs/candidates/304-fixture-context-idempotency/`); issue Quantum-L9/.github#304.
- ADR-041 (`@1` admitted), ADR-046 (admitted base). Precedents: `harness-surface@2` (`be3bc27`, RC-041) and `implementation-ir@2` (`591d9ea`).
