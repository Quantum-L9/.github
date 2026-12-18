# B3 — the two answers to Founder decision D1

**Candidate. Not admitted. Nothing here is applied to `semantics/`.** Base `Quantum-L9/.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd`.

**D1:** may a compiler-local pinned provider realize `logic-sat/v1`, or is it Gate / Reasoning-Plane only?

**Founder answer (recorded, not this lane's choice):** MC-A-MI-D1 = 1, variant (a) — a local pinned provider
(`LocalSATBinding`, z3-solver pinned and hashed, `validation_binding_only`). Typed by the Founder in the master
session, recorded in the master's ledger, and relayed to this lane as MC-A352 on 2026-12-15.

Consequences for this pack:

- Variant (a) below is the text carried into the admission subject. Its `version: UNRESOLVED` stays: the Founder
  fixed the provider and that it is pinned and hashed, not a version. The exact version and artifact digest are set
  by the compiler's lock under `pin_rule`, and every capability stays `unknown` (so the binding is
  `incompatible_until_resolved`) until it is cited and qualified. Nothing here asserts a vendor fact.
- Variant (b) is kept unchanged below as the record of the alternative the Founder did not select.
- Admission is still a separate decision; this answer selects text, it does not admit it.

## What the base revision says (observed)

| Anchor | Text |
| --- | --- |
| [`vocabulary.yaml:2006-2016`](../../../semantics/vocabulary.yaml) `stage_rules.reasoning_plane_rule` | `current_dependency_allowed: false`; `future_integration: {transport: Gate, packet: TransportPacket, compiler_dependency: validation_binding_only}`; rule: "Semantic Compiler MUST remain independent of the Reasoning Plane. Future Reasoning Plane capabilities may be reached through Gate via an applicable validation or synthesis binding without changing compiler semantic ownership." |
| [`solver_catalog.yaml:37-47`](../../../semantics/solver_catalog.yaml) | `logic-sat/v1`, class `satisfiability`, stage `laws`, handles `law_ir`, `registered/versioned/bounded/mechanically_checkable/receipt_capable: true` |
| [`compilation_profiles.yaml:164-177`](../../../semantics/compilation_profiles.yaml) | Stage 7 `laws`: `validation: {required: true, solver_ref: logic-sat/v1}` |
| [`binding_catalog.yaml:17-19`](../../../semantics/binding_catalog.yaml) | binding family `validation`: "Map a validation contract onto a mechanically checkable validator implementation without changing validation semantics." |
| [`binding_catalog.yaml:480-485`](../../../semantics/binding_catalog.yaml) | `validation_binding_families` lists `LocalSATBinding`. No binding with `class: validation` exists (the 8 bindings at lines 21-274 are 7 `target` and 1 `provider`). |
| [`binding_catalog.yaml:486-492`](../../../semantics/binding_catalog.yaml) | `unknown_capability: incompatible_until_resolved`; `provider_does_not_become_semantic_owner: true`; `binding_selection_does_not_transform_source_ir: true` |
| [`strategic_cognition_model.yaml:33-45`](../../../semantics/strategic_cognition_model.yaml) | `conceptual_plane: reasoning_plane`, `compiler_boundary_ref: vocabulary.yaml#stage_rules.reasoning_plane_rule`, `semantic_compiler_remains_independent_of_reasoning_plane: true` |
| [`strategic_value_model.yaml:179-180`](../../../semantics/strategic_value_model.yaml) | `ownership.formal_admissibility: Formal Reasoning` — the only Foundation anchor naming Formal Reasoning |
| [`vocabulary.yaml:790-796`](../../../semantics/vocabulary.yaml) | `transport_packet` — "Canonical Gate transport object used to carry routed work and metadata between L9 participants." |
| [`projection_profiles.yaml:234-253`](../../../semantics/projection_profiles.yaml) | `l9.projection/semantic-compiler-core@1` selects `vocabulary $.stage_rules`, so any text change to `reasoning_plane_rule` reaches the compiler's projection |
| `repository_registry.yaml` | No repository or node for a Reasoning Plane or Formal Reasoning is registered (grep `reason`: no hit). |

Inferred: the base text forbids a *current* compiler dependency on the Reasoning Plane and routes *future* Reasoning-Plane use through Gate. It does not say whether a provider that runs inside the compiler is a Reasoning-Plane capability. That gap is D1.

---

## Variant (a) — a compiler-local pinned provider may realize `logic-sat/v1`

Two text changes, both exact.

### (a.1) One `LocalSATBinding` entry, appended to `binding_catalog.yaml` `bindings:` (after `l9.binding/provider/mongodb@1`)

```yaml
- id: l9.binding/validation/local-sat-law-ir@1
  class: validation
  family: LocalSATBinding
  solver_ref: logic-sat/v1
  stage: laws
  source_ir: law_ir
  schema_ref: l9.schema/law-ir@1
  provider:
    placement: compiler_local
    candidate: Z3 SMT solver, Python binding (PyPI z3-solver)
    version: UNRESOLVED
    pin_rule: The provider is pinned by exact version and artifact digest in the compiler's own lock before this
      binding is selectable; an unpinned or floating provider is not this binding.
    semantic_ownership:
      implied: false
  required_capabilities:
    decides_qf_lia_bounded:
      status: unknown
      fact_basis: none
    returns_model_on_sat:
      status: unknown
      fact_basis: none
    reports_unknown_on_resource_limit:
      status: unknown
      fact_basis: none
    deterministic_for_identical_input_and_version:
      status: unknown
      fact_basis: none
  capability_rule: Every required capability is unknown at this revision, so the binding is
    incompatible_until_resolved (compatibility.unknown_capability). Each capability is resolved only by a vendor
    citation recorded the way l9.binding/provider/mongodb@1 records its facts, plus an executed runtime
    qualification; neither exists yet.
  encoding:
    input: An l9.law-ir/v1 document that l9.schema/law-ir@1 accepts. A rejected document is INVALID and is never sent.
    lowering: Each query is encoded exactly as law_ir.schema.yaml#query_kinds states. The lowering lives in the
      compiler, produces provider input only, and never rewrites the law IR.
    result_mapping: law_ir.schema.yaml#result_mapping. unknown, timeout and resource limit are UNKNOWN, never PASS.
  receipt: l9.receipt/validation@1, one per query, with validator_or_solver_ref logic-sat/v1 plus this binding id and
    the pinned provider version.
  rules:
  - provider_does_not_become_semantic_owner
  - binding_does_not_change_validation_semantics
  - validation_is_observational_and_does_not_repair_the_law_ir
  - the_provider_runs_inside_the_compiler_process_and_reaches_no_network_gate_or_reasoning_plane_participant
  - an_unpinned_or_unqualified_provider_leaves_stage_7_validation_unknown
  - this_binding_is_not_a_reasoning_plane_capability
```

No `class: validation` binding exists to copy, so the field set above (`family`, `solver_ref`, `stage`, `schema_ref`, `required_capabilities`, `encoding`, `receipt`) is new within a binding entry (inferred: it reuses the provider binding's `status`/`fact_basis` fact form and the target bindings' `source_ir`). The candidate provider is named only. This entry adds no solver to the Foundation, installs nothing, and states no vendor fact: every capability is `unknown`, so under the base revision's own rule it is `incompatible_until_resolved` until cited and qualified.

### (a.2) Clarified `vocabulary.yaml` `stage_rules.reasoning_plane_rule` (replaces lines 2006-2016)

```yaml
  reasoning_plane_rule:
    current_dependency_allowed: false
    future_integration:
      transport: Gate
      packet: TransportPacket
      compiler_dependency: validation_binding_only
    local_validation_provider:
      allowed: true
      requires: a_registered_validation_binding_of_the_stage_solver_declared_by_the_canonical_compilation_profile
      placement: compiler_local_pinned
      is_reasoning_plane_capability: false
    rule: 'Semantic Compiler MUST remain independent of the Reasoning Plane. Future Reasoning Plane capabilities
      may be reached through Gate via an applicable validation or synthesis binding without changing compiler semantic
      ownership. A pinned provider that runs inside the compiler to realize a stage solver through a registered
      validation binding is a validation dependency of the compiler, not a Reasoning Plane capability: it confers no
      semantic ownership, reaches no participant through Gate, and an unknown result from it remains UNKNOWN.

      '
```

Impact (inferred): `current_dependency_allowed` stays `false`, so `semantic_compiler_remains_independent_of_reasoning_plane: true` ([`strategic_cognition_model.yaml:45`](../../../semantics/strategic_cognition_model.yaml)) keeps its truth value. `l9.projection/semantic-compiler-core@1` selects `$.stage_rules` ([`projection_profiles.yaml:249`](../../../semantics/projection_profiles.yaml)), so its projection digest changes and any pin of it must be recomputed. `binding_catalog.yaml` is registered ([`canonical_sources.yaml:76`](../../../semantics/canonical_sources.yaml)); profiles selecting its `bindings` change digest the same way.

---

## Variant (b) — `logic-sat/v1` is realized only through Gate, by the Reasoning Plane

No `LocalSATBinding` entry is registered, and `reasoning_plane_rule` is not edited. The predecessor statement below is recorded with the release as its decision text:

> **D1-b predecessor statement.** `logic-sat/v1` is realized only by the Formal Reasoning capability of the Reasoning Plane. The compiler reaches it only through Gate, carrying the law IR and its query in a `TransportPacket` ([`vocabulary.yaml:790-796, 2010`](../../../semantics/vocabulary.yaml)), and its only dependency is a registered binding of class `validation` that names that Gate action (`compiler_dependency: validation_binding_only`). `LocalSATBinding` stays listed in `validation_binding_families` with no binding registered under it. No compiler-local provider may realize `logic-sat/v1`. Until a Formal Reasoning owner, its Gate action and that validation binding are registered, Stage 7 `validation.required: true` cannot be satisfied: every Stage 7 result is UNKNOWN, never PASS, and Stage 8 may not treat `semantic_law_ir` as validated.

Named owner and transport:

| Item | Value | Label |
| --- | --- | --- |
| Capability owner | Formal Reasoning (`strategic_value_model.yaml:180`, `ownership.formal_admissibility`) | observed (name only) |
| Owning repository or node | **UNKNOWN** — no Reasoning-Plane repository or node is registered in `repository_registry.yaml` at the base revision | observed absence |
| Transport | Gate, `TransportPacket` | observed (`vocabulary.yaml:2009-2010`) |
| Gate action and its contract | **UNKNOWN** — not declared anywhere in the Foundation | observed absence |
| Validation binding id | **UNKNOWN** — would be a `class: validation` binding naming the Gate action, not a local provider | inferred |

Variant (b) needs the Founder to name the owning repository (or node) and admit its Gate action before Stage 7 can ever return PASS. It changes no `semantics/` file in this release.

---

## What both variants share

- The B1 law IR schema is identical under (a) and (b); it names no solver or placement.
- Result meanings and the UNKNOWN rule are fixed by `law_ir.schema.yaml#query_kinds` and `#result_mapping`, not by the provider.
- `l9.receipt/validation@1` is the receipt in both.
- Nothing here admits anything. The Founder's D1 answer selects which text is carried into the admission subject.
