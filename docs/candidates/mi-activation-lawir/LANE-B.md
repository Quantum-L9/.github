# MI-ACTIVATION Lane B — minimal LawIR (B1) and the LocalSATBinding / D1 boundary (B3)

**SUPERSEDED by #429 (LAW-IR-ADMIT).** #429 promotes this material as `semantics/law_ir.schema.yaml`, `scripts/law_ir.py` and `ops/fixtures/law-ir/`, the sole declaration of `l9.schema/law-ir@1`. The candidate schema here
declares no `artifact_id` (it records `candidate.candidate_for`) and no gate runs this pack; it is a historical record,
not normative (audit F-418-1, F-418-2, F-418-4). #418 stays a DO-NOT-MERGE draft.

**CANDIDATE — not registered, not admitted, not owner-reviewed.** Nothing in this directory is canonical, and no
Foundation file outside it changes. Base `Quantum-L9/.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd` (latest
admitted release v3.60.0). Brief: CTO_HANDOFF.md §6 Lane B and Architect investigation MC-A55, relayed by the
campaign master.

Labels: **observed** = read in the named file at the named revision; **inferred** = my reasoning from observed
facts; **UNKNOWN** = not established.

## Objective

The smallest Founder-reviewable candidate that lets Stage 7 (`laws`) lawfully validate one owner-authored State law,
using only nouns that already exist: IR `l9.law-ir/v1`, solver `logic-sat/v1`, binding family `LocalSATBinding`,
receipt `l9.receipt/validation@1`. No new IR id, primitive, registry, node or service.

## Contents

| Path | What |
| --- | --- |
| [`semantics/law_ir.schema.yaml`](semantics/law_ir.schema.yaml) | B1: `l9.schema/law-ir@1`, the structural and semantic contract of `l9.law-ir/v1` |
| [`scripts/law_ir.py`](scripts/law_ir.py) | B1: candidate reference validator; reuses `scripts/fixture_conformance_ir.py` `schema_violations` and `semantic_digest` unchanged |
| [`fixtures/positive/state_fence_001.law_ir.yaml`](fixtures/positive/state_fence_001.law_ir.yaml) | B1 specimen (i): STATE-FENCE-001, intended and weakened transitions over one declaration |
| [`fixtures/positive/l9_revision_001.law_ir.yaml`](fixtures/positive/l9_revision_001.law_ir.yaml) | B1 specimen (ii): the Foundation's own L9-REVISION-001, domain-neutral |
| [`fixtures/negative/`](fixtures/negative/) | 103 falsifying cases, each rejected under the rule it names |
| [`fixtures/ceiling/`](fixtures/ceiling/) | 12 law-level ceiling cases (`result_mapping.law_result`), decided from the document alone |
| [`B3-D1-VARIANTS.md`](B3-D1-VARIANTS.md) | B3: both D1 answers, exact text, not chosen |
| [`B4-HANDOVER.md`](B4-HANDOVER.md) | B4: handover packet |
| [`F8-CANONICAL-SOURCES.md`](F8-CANONICAL-SOURCES.md) | F8: consumed-but-unregistered census, report only |

Run: `python3 docs/candidates/mi-activation-lawir/scripts/law_ir.py suite --fixtures docs/candidates/mi-activation-lawir/fixtures --schema docs/candidates/mi-activation-lawir/semantics/law_ir.schema.yaml`

## B1 — design decisions (lane-local, recorded)

1. **Complete the declared id; no successor needed (inferred).** `l9.law-ir/v1` is declared in
   [`ir_catalog.yaml:29-32`](../../../semantics/ir_catalog.yaml) with a purpose and no schema (observed: no
   `law_ir*.schema.yaml` exists; [`fixture_ir.schema.yaml`](../../../semantics/fixture_ir.schema.yaml)
   `interim_law_input.statement` says "l9.law-ir/v1 has no structural schema"). No admitted instance, shape or
   consumer of a shape exists, so no prior meaning can be broken; the schema satisfies the declared purpose
   (machine-readable, normalized, deterministic, comparable, derivable). Under L9-REVISION-001 a successor is needed
   only when admitted meaning changes; here none exists. The Founder confirmed this on 2026-12-15 (MC-A-MI-D2 = 1:
   minimal LawIR completing the declared `l9.law-ir/v1`; see "Founder answers" below).
2. **The repository's own schema dialect.** `l9.schema-definition/v1`, interpreted by
   [`scripts/fixture_conformance_ir.py:230-287`](../../../scripts/fixture_conformance_ir.py), reused unchanged. That
   interpreter has no `integer` type (observed: `_type_ok` accepts only string, semantic_ref, semantic_digest, any,
   array, boolean, object), so integer fields are `type: any` and integrality is a semantic rule — the same pattern
   `fixture_ir.schema.yaml` uses for `budget_ms`.
3. **Fragment: QF_LIA over bounded domains.** Booleans, declared enums (eq/ne only), and integers that must declare
   finite bounds. Sixteen operators; `scale` takes an integer-literal coefficient, so every term is linear. Anything
   else — quantifiers, `mul` of two variables, `div`, `mod`, any solver-native name — is refused and must be listed in
   `unresolved`.
4. **Transition model.** Ordered guarded branches plus a mandatory `otherwise`; every state variable is updated or
   framed exactly once per branch (explicit frame conditions); observation variables take ordered values per step
   (ordered reason/result observations). Guards, updates and observation values read only pre-state and input;
   step invariants read pre, post, input and observations.
5. **Queries carry no meaning of their own.** Five kinds — consistency, initial invariant, inductive preservation,
   bounded reachability with explicit `k`, directional refinement — each with its encoding and SAT/UNSAT meaning
   fixed in the schema (`query_kinds`). A query carries exactly `id`, `kind` and a subset of its kind's parameters;
   every other field (`sat_means`, `verdict`, `result`, `proven`, another kind's parameter) is rejected. Every
   mapping the schema declares is closed too (no top-level `admitted`, `canonical`, `verdict`), and expression
   nodes are closed per kind. The reused interpreter is open-world, so closure is a semantic rule checked by
   `law_ir.py`. This keeps the candidate from defining its own correctness (L9-CORRECTNESS-001).
6. **Result mapping** onto `error_taxonomy.yaml` `result_domains.validation` (PASS FAIL UNSAT INVALID UNKNOWN,
   observed at [`error_taxonomy.yaml:11-17`](../../../semantics/error_taxonomy.yaml)) and `l9.receipt/validation@1` ([`receipt_catalog.yaml:125-149`](../../../semantics/receipt_catalog.yaml)).
   SAT is FAIL for violation-search queries. UNSAT is PASS for initial invariant, preservation and refinement only
   when the law IR records no `unbounded_domain` entry, otherwise UNKNOWN (`within_declared_bounds`); bounded
   reachability UNSAT is always UNKNOWN (`bounded_k`, k recorded), since it says nothing beyond k. Consistency SAT is
   PASS (non-vacuous) and UNSAT FAIL, and never establishes the law. Unknown and timeout are UNKNOWN, never PASS.
   `result_mapping.law_result` aggregates: the law is PASS only with an empty `unresolved`, every query PASS and
   every obligation realized by at least one initial-invariant, preservation or refinement query; otherwise UNKNOWN
   (or FAIL/INVALID). Every `receipt_catalog.yaml` validation field is filled, `validator_or_solver_version` and
   `result` included. `law_ir.py ceiling` reports the highest law result the document alone still allows; both
   specimens are capped at UNKNOWN. The domain's own `UNSAT` value is not used as a verdict because its meaning
   depends on the query kind — flagged for the owner.
7. **Deterministic digest.** `law_ir_digest` is the semantic digest (the existing `semantic_digest`) of a normal form
   that sorts declarations and commutative operands and flattens nested and/or; branch order is kept because it is
   semantic. The suite proves order independence on both specimens.
8. **Vacuity in two layers.** The schema rejects any initial, invariant or guard that folds to a constant, and a
   branch guard that repeats an earlier one (unreachable). Semantic vacuity (a guard unsatisfiable within bounds) is
   a solver obligation, decided by the `consistency` query, not by the schema.
9. **Provenance.** `law.source` binds owner, artifact, locator, full 40-hex revision and semantic digest of the owner
   record; `law.supporting` binds the owner contract sections the formalization reads; `provenance.ir_transition` is
   the catalog's `l9.contract-ir/v1 -> l9.law-ir/v1` with operations `derivation, formalization`
   ([`ir_catalog.yaml:139-143`](../../../semantics/ir_catalog.yaml)); `authoring` is `stage_derived` or
   `candidate_formalization`. Both specimens are `candidate_formalization`.
10. **Location.** Everything stays under `docs/candidates/mi-activation-lawir/`, as R5-F1 did before its
    registration step, so no registered noun or `semantics/` file changes in this candidate.
11. **Bounds escape is a rule (F-418-1).** The bounded model drops a step whose update leaves the bounds. An int
    state update is bounds-safe only when it is a constant within bounds, a read of an int variable whose bounds lie
    within the target's, or an `ite` of bounds-safe values (syntactic, conservative); any other update requires an
    `unbounded_domain` entry, or the law IR is INVALID. That entry caps every UNSAT at UNKNOWN, so a PASS never rests on
    a step the bounds excluded: the false law "an ever-incrementing counter never exceeds 3" is now rejected, and
    with the entry it can only reach UNKNOWN.
12. **Depth limit (F-418-5).** A document nesting deeper than 256 levels is INVALID before any other check.

### Naming: `semantic_law_ir`, `law_ir`, `law_provenance`

| Name | Where | Relation |
| --- | --- | --- |
| `l9.law-ir/v1` | `ir_catalog.yaml:29-32` | The IR id. semantic_class `law_ir`. (observed) |
| `law_ir` | `ir_catalog.yaml:30`, `solver_catalog.yaml:41` | The semantic class `logic-sat/v1` handles. (observed) |
| `semantic_law_ir` | `vocabulary.yaml:144-149`; Stage 7 `produces`, Stage 8 `consumes` (`compilation_profiles.yaml:174,181`) | The vocabulary term. Its definition is the `l9.law-ir/v1` purpose word for word (observed), so it names an artifact of that IR (inferred). |
| `law_provenance` | Stage 8 `consumes` only (`compilation_profiles.yaml:182`; `vocabulary.yaml:1810`) | Defined nowhere; produced by no stage (observed). Candidate reading for the owner: the `law` and `provenance` members of the same law IR document. Not applied; B1 does not edit `compilation_profiles.yaml`. |

## STATE-FENCE-001 — obligation to model map

Owner law (observed, `Quantum-L9/l9-state@54d9eead`): [`invariants.yaml:28`](https://github.com/Quantum-L9/l9-state/blob/54d9eead304c1ed0d69ae85538a73cb2625e5589/invariants.yaml#L28)
"Fence lineage is monotonic and stale claims never authorize mutation." Read with
`contracts/STATE_OPERATION_SEMANTICS.yaml` `claims` (lines 278-292) and `guards` (lines 80-194, the claim guard at
174-186). That contract file is `status: candidate` at that revision (observed, line 11): the guard order the model
follows is the owner's candidate text, not admitted owner law.

| Owner obligation | Model element (specimen) |
| --- | --- |
| Fence lineage is monotonic | step invariant `fence_never_decreases` (post.highest_fence ≥ pre.highest_fence); queries `q_preserve_intended`, `q_reach_intended` |
| claim sets fencing_token = highest_fence + 1 | branch `c_grant` updates; step invariant `claim_issues_next_fence` |
| renew keeps the token; release keeps highest_fence | `a_release` frames `highest_fence`, `current_fence`; `otherwise` (renew) frames all |
| stale claims never authorize mutation | step invariant `stale_claim_never_authorizes_mutation` (a write whose presented fence ≠ pre.current_fence leaves revision unchanged and is not committed); branch `g_stale` |
| claimed-request guard order: lineage → stale fence → holder → active → unexpired | branches `g_lineage`, `g_stale`, `g_holder`, `g_inactive`, `g_expired` in that order, shared by write, renew and release (the owner's `claim_holder_guard` is `same_as` the claimed-request guard) |
| an expired claim does not authorize fenced writes | branch `g_expired`; expiry itself is `unresolved:u_storage_clock` |
| a claim on an active unexpired claim conflicts | branch `c_active` |
| coherent fence state | state invariants `current_fence_le_highest`, `active_claim_holds_highest_fence`; `q_initial` |

The **weakened** transition `fence.weakened` is identical except branch `g_stale`, whose guard accepts any fence not
above the highest issued (`presented_fence > highest_fence` rejects; the intended guard is
`presented_fence ≠ current_fence`). Same variables, sorts, inputs and observations: identical capability
declarations.

### Abstraction limits (all recorded in the specimen's `unresolved`)

- Expiry is a free Boolean input per step; the storage clock and `ttl_seconds` are not modelled (`external_time_authority`).
- Holder identity is a free Boolean `principal_is_holder` (`identity_semantics`).
- Claimless writes (`CLAIM_REQUIRED`), the object/lifecycle/revision/digest/schema guards before the claim guard,
  `OBJECT_ERASED`, tombstoned claimability and scope authorization (STATE-CLAIM-001) are not modelled.
- Fences and revisions are bounded to 0..6; results hold within those bounds only (`unbounded_domain`). Under the
  revised `result_mapping` that entry makes every UNSAT below UNKNOWN, not PASS; the law-level ceiling is UNKNOWN.
- One object lineage, one step at a time; concurrency is modelled as interleaving of single steps.

### Evidence beyond the schema (scratch, not part of the candidate)

To check that the specimens mean what this document says, I ran a throwaway exhaustive enumerator over the bounded
domains, evaluating each query exactly as `query_kinds` encodes it. **It is not a solver, not `logic-sat/v1`, and is
not in this pack.** Output (observed):

| Query | Raw answer | Verdict under the revised `result_mapping` | Witness |
| --- | --- | --- | --- |
| `q_consistency_intended`, `q_consistency_weakened` | SAT | PASS (non-vacuous only) | — |
| `q_initial` | UNSAT | UNKNOWN (`within_declared_bounds`) | — |
| `q_preserve_intended` (all five invariants) | UNSAT | UNKNOWN (`within_declared_bounds`) | — |
| `q_reach_intended` (k=4) | UNSAT | UNKNOWN (`bounded_k`) | — |
| `q_preserve_weakened` | SAT | FAIL | pre {highest 1, current 1, active}, write presenting fence 0, holder, unexpired → committed, revision 0→1 |
| `q_reach_weakened` (k=4) | SAT | FAIL | claim → claimed; write with a superseded fence → committed (2 steps) |
| `q_refine_weakened_in_intended` | SAT | FAIL | the two transitions differ in observations on an assumed state |
| L9-REVISION-001: consistency SAT; initial, preserve, reach (k=3) UNSAT | | consistency PASS; the rest UNKNOWN | |

The raw answers are the earlier enumerator's; the verdict column only applies the revised mapping to them and was not
re-run.

So the weakened model is distinguishable from the intended one under identical declarations, which is what Stage 7
needs to be able to show. The refinement witness is over states satisfying the assumed invariants and is not
necessarily reachable; reachability is what `q_reach_weakened` shows.

## B1 acceptance (observed, verbatim tail of the run)

```
PASS positive l9_revision_001.law_ir.yaml
PASS digest-order-independence l9_revision_001.law_ir.yaml
PASS positive state_fence_001.law_ir.yaml
PASS digest-order-independence state_fence_001.law_ir.yaml
PASS rule-catalog parity (schema-only [], code-only [])
PASS every semantic rule has a negative case (uncovered [])
PASS every ceiling value has a case (missing [])
122 passed, 0 failed
```

At commit `5a0bbed` (the F-ra418 repair; see B4-HANDOVER.md for the subject trees this run describes). No CI job
runs this suite (F-pr418-8, F-ra418-8); the result is author-run.

The 103 negative cases cover the brief's list: untyped refs (`untyped_variable`, `variable_names_undeclared_sort`,
`untyped_symbol`), incompatible operands (`int_compared_with_bool`, `enum_compared_with_int`, `ordering_over_bool`,
`content_compared_with_request`), undeclared vars, missing provenance (`missing_provenance`,
`provenance_wrong_ir_transition`, `missing_source_digest`, `source_revision_is_a_branch_name`), invalid guards and
updates (reads of post-state or observations, `at` misuse, non-Boolean guard), malformed transitions (no
`otherwise`, no branches, frame gaps, double assignment, observation order), vacuity (constant guard, tautological
invariants, constant initial, repeated guard), unsupported operators (`mul`, `div`, `mod`, `forall`, `exists`, a
solver-native name, non-literal `scale`), closed key sets (query `verdict`/`result`/`proven`/stray `k`, top-level
`admitted`/`verdict`/`canonical`, extra expression-node keys), obligation-id uniqueness and unresolved entries naming
undeclared obligations, bounds escape without `unbounded_domain`, a 3000-deep expression, non-name `var` nodes in
int state updates and `ite` arms, and a stray parameter on `initial_consistency`. The ceiling cases also cover a vacuous
Initial and a vacuous assume set (F-ra418-7), which cap the law at UNKNOWN without a non-vacuity witness.

## Findings for the owner (not fixed here)

1. **`fixture_ir.schema.yaml` names a successor id that is already taken (observed).** `interim_law_input.follow_up`
   says that when a law IR schema is admitted "a successor l9.schema/fixture-ir@2 replaces law_index". `fixture-ir@2`
   was since admitted for `idempotency_key` (`ir_catalog.yaml:37-41`; RC-048). The law-IR follow-up therefore needs a
   different successor (inferred: `@3`). Out of this lane's scope.
2. **`law_provenance` is consumed and never produced or defined** (observed; see the naming table).
3. **The validation result domain's `UNSAT` value is ambiguous as a verdict** (inferred; see design decision 6).
4. **F8:** 89 consumed `semantics/` files are unregistered, including every IR schema; see `F8-CANONICAL-SOURCES.md`.
5. **Placement of the query and verdict semantics is pending an owner decision (audit F-418-7).** `query_kinds` and
   `result_mapping` fix the satisfiability procedure and verdicts inside the IR structural schema
   `l9.schema/law-ir@1`. Whether they stay there or move to a `logic-sat/v1` solver or validation contract is a
   reserved Founder/owner decision for admission; this pack keeps them in the schema and does not move them.

## Not done, by design

No `semantics/` file, admission record or held PR (#411–#416) is touched. The schema header is `canonical: false`
with `authority_class: candidate`; admission would set both to canonical. No solver is added. Nothing is admitted,
released or merged.

## Founder answers (recorded 2026-12-15, relayed as MC-A352)

| Item | Answer | Effect on this pack |
| --- | --- | --- |
| MC-A-MI-D1 | 1 — local pinned provider (`LocalSATBinding`, z3-solver pinned and hashed, `validation_binding_only`) | `B3-D1-VARIANTS.md` variant (a) is the selected text; (b) kept as record |
| MC-A-MI-D2 | 1 — minimal LawIR (QF Bool + LIA), completing the declared `l9.law-ir/v1` | Design decision 1 is confirmed by the Founder; no successor id |
| MC-A-MI-D3B.2 | 1 — candidate push granted: DO-NOT-MERGE draft PR, no merge, queue, auto-merge or admission | PR #418 retitled with the `DO-NOT-MERGE` prefix and converted to draft |

A merge still needs an independent auditor PASS at the exact head and a separate, explicit Founder approval.
