# v3.55.0 cumulative admission packet (for owner review)

Prepared 2026-12-09 against `Quantum-L9/.github` main `d5e38fdcffb104ede3a98fadc117b5d388190061`. Every value below was computed there. The gate verdict is REGISTERED: everything passes except the full-suite CI obligation, which the admission PR's own Core run must satisfy (section 6).

## 1. Decision requested

> ADMIT-SUBJECT v3.55.0 4ab86c409d815ff912b5c2d5ceb8bea290281dd2 sha256:d9de38a8f78cb4237fcdcbc0d8f750dfd39c4f93e971cb26d81c28e3f83b59e0 verify=PASS
>
> Admit the cumulative v3.49.0–v3.55.0 meaning carried by that tree, including the ten F-HIST-01 identities by name, as recorded in ADR-046. Merge is conditional on the admission PR's own Core run satisfying the full-suite CI obligation. This grants no credentials, Memory access, domain bindings, execution authority or deployment authority.

## 2. Coordinates

| Item | Value |
|---|---|
| Release | v3.55.0, cumulative over the v3.49.0–v3.55.0 candidates |
| Approved semantic tree | `4ab86c409d815ff912b5c2d5ceb8bea290281dd2`, first on main at `067fb47bf59d70fe17042a6a84574adc3eb94ce1` (#327), unchanged through `d5e38fd` |
| Full subject digest | `sha256:d9de38a8f78cb4237fcdcbc0d8f750dfd39c4f93e971cb26d81c28e3f83b59e0`, 67 records, the same at `067fb47` and `d5e38fd` |
| Admitted base | v3.48.0 approved subject `62055483679ba84c9dc94a375a351f70e01a5939`, tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`, found by automatic resolution (#342) |
| Main at computation | `d5e38fdcffb104ede3a98fadc117b5d388190061`, tree `a719742d0fc1f84d62d0e27699075370f4350539` |

## 3. Subject (`subject.json`)

```json
{
  "schema": "l9.projection-admission-subject/v1",
  "description": "v3.55.0 cumulative admission subject: discovered on main d5e38fd against the approved v3.48.0 subject (62055483, tree 13fc1cf), plus the ten F-HIST-01 forward-admission identities",
  "vocabulary_terms": [
    "strict_descriptor_dialect"
  ],
  "canonical_sources": [
    "l9.source/repository-spec-schema@1",
    "l9.source/workflow-calculus@1",
    "l9.source/workflow-spec-schema@1",
    "l9.source/binding-catalog@1",
    "l9.source/ir-catalog@1",
    "l9.source/architecture-patterns@1",
    "l9.source/semantic-dependency-model@1"
  ],
  "source_classes": [
    "affected_strategic_closure_schema",
    "architecture_patterns",
    "semantic_dependency_model",
    "strategic_cognition_model",
    "strategic_plan_graph_schema",
    "strategic_plan_metacognitive_analysis_schema",
    "strategic_plan_model",
    "strategic_plan_revision_candidate_schema",
    "strategic_planning_episode_schema"
  ],
  "projection_profiles": [
    "l9.projection/auditor-execution@2",
    "l9.projection/strategic-planner-value@2"
  ],
  "composition_profiles": [
    "l9.compose/strategic-planner-value@2"
  ],
  "schemas": [
    "auditor_execution_projection_v2.schema.yaml",
    "harness_surface_v2.schema.yaml",
    "implementation_ir.schema.yaml",
    "implementation_ir_v2.schema.yaml",
    "port_obligation_ir.schema.yaml",
    "strategic_planner_value_composition_v2.schema.yaml",
    "strategic_planner_value_projection_v2.schema.yaml"
  ],
  "compiler_artifacts": [
    "l9.selector-model/global@2",
    "l9.compiler/generic@1"
  ],
  "revisions": [
    "vocabulary_terms:strict_descriptor_dialect",
    "compiler_artifacts:l9.compiler/generic@1"
  ]
}
```

- **New or changed since v3.48.0.** Discovery passes with no unclassified changes and no gaps.
- **Declared but unchanged.** Exactly the ten F-HIST-01 identities:
  - 7 strategic source classes, introduced with v3.28.0;
  - `architecture-patterns@1` and `semantic-dependency-model@1`, with their source classes;
  - `implementation_ir.schema.yaml`.
- **Compiler manifest.** The 10 lines added since the base are all registration entries. Each maps to a subject identity:
  - 3 canonical sources;
  - `selector_model_v2.yaml`, which is `l9.selector-model/global@2`;
  - 6 payload schemas.

  So there is no manifest revision, per your #343 ruling. The manifest bytes (`a8c496ff9f977f9500992e0691431636651413816b6c8f81b27d4260f877c799`) are bound at `v3.55.0/HASHES.sha256:107` and in the approved tree.

## 4. Criterion (iii): the 19 F-HIST-01 keys, all named in ADR-046

- `schema:implementation_ir.schema.yaml`
- `source_class:affected_strategic_closure_schema`
- `source_class:strategic_cognition_model`
- `source_class:strategic_plan_graph_schema`
- `source_class:strategic_plan_metacognitive_analysis_schema`
- `source_class:strategic_plan_model`
- `source_class:strategic_plan_revision_candidate_schema`
- `source_class:strategic_planning_episode_schema`
- `source_class_file:affected_strategic_closure_schema`
- `source_class_file:architecture_patterns`
- `source_class_file:semantic_dependency_model`
- `source_class_file:strategic_cognition_model`
- `source_class_file:strategic_plan_graph_schema`
- `source_class_file:strategic_plan_metacognitive_analysis_schema`
- `source_class_file:strategic_plan_model`
- `source_class_file:strategic_plan_revision_candidate_schema`
- `source_class_file:strategic_planning_episode_schema`
- `source_file:l9.source/architecture-patterns@1`
- `source_file:l9.source/semantic-dependency-model@1`

## 5. Verification results on main d5e38fd

| Check | Result |
|---|---|
| Discovery (automatic base) | pass, no unclassified changes |
| Scope against the declared subject | pass: nothing omitted, no undeclared or stale revisions |
| Registration and dependency closure | pass, no gaps |
| Release inventory | pass: 180 hashed files, 131 semantic files |
| Release sequence | pass: v3.55.0 is the only open candidate |
| Native validator | pass |
| `make validate` | 522 tests OK, 1 skipped |
| `make check` | pass |
| Criterion (iii) | 19 keys, all F-HIST-01, no extras |
| CI full suite | evaluated on this PR's own Core run (section 6) |
| Downstream (candidate rehearsal, `rehearsal/RECEIPT.md`) | compiler: both @2 profiles and the composition pass, the replay is byte-identical, and all negative controls are rejected. Gate verifier: `fail` on the 2 `invariants@1` closure artifacts because the verifier has no `reference_closure` evaluator. An independent recomputation matches. Candidate evidence only; downstream usability is UNKNOWN until activation. |

## 6. CI evidence

Core (`Analyze (central Core)`) runs only on pull_request events, so main `d5e38fd` has no Core run. Under the skill's rule, the candidate head's own PR run satisfies this obligation before merge: it is evaluated on the admission PR, and that PR must not merge unless the gate reaches RELEASED_CANDIDATE with the CI obligation satisfied. Supporting evidence on the same semantics tree is #333's Core receipt (run 48398072335): result pass, complete, 128 of 128 test files collected, all 5 obligations satisfied, with the real compiler at `7d14ca7`.

## 7. Issue coverage

| Item | Covered | Where |
|---|---|---|
| #305 Dependency realization | yes, semantics only | v3.50.0: `implementation-ir@2`, `l9.binding/python-dependency-package@1`, `ir_catalog` transitions. The issue stays open for compiler v2 emission and Cog's admitted Python ecosystem. |
| #306 harness-surface v2 | yes | v3.51.0: `harness_surface_v2.schema.yaml` |
| #304 fixture-context idempotency | no, tracked separately | `fixture_ir.schema.yaml` is unchanged; candidate #346; issue #304 stays open |
| G8 authoritative-state fixture profiles | no, tracked separately | Foundation admits the four profiles (candidate #347); downstream rebinds and qualifies State (Quantum-L9/l9-state#6) |

## 8. Unresolved limitations (recorded in the ADR, not resolved by admission)

ADR-046.proposed.md, section "Unresolved, not admitted as resolved", holds the full list. It is read against compiler `main` `2a8fc06` (0.20.0) and distinguishes three things: whether an implementation exists, whether it is activated on admitted inputs, and whether its realization is independently qualified. The key points:

- Implementation IR v2 emission (#138) and Dependency selection (#142) exist behind pending-admission gates. Neither is activated, because the compiler pin is still `575ed15e` (v3.48.0). Neither is qualified: the gated build refuses the compiler's own `dependency` product.
- The compiler evaluates `required_provenance` (0.20.0). The earlier "0.10.0 has no criterion" wording was stale gate-script vocabulary.
- Prerequisites for activation:
  - the `calculus_ref` divergence: compiler #157 relaxed it in the compiler's copy, while the admitted bytes keep it required;
  - the workflow bindings (#323);
  - the gate's downstream verifier learning `reference_closure`.
- Outstanding obligations after admission: #305, #306/G1-D, #304/G3 and G8, as in the ADR table.

## 9. After the decision

1. Finalize in this same PR (#345). It carries:
   - ADR-046, Accepted, quoting your decision;
   - the v3.55.0 status lines, ADR count and HASHES re-cut;
   - the F-HIST-01 ledger closure.
2. Pass the final head's Core run to the gate as `--ci-evidence`, and confirm RELEASED_CANDIDATE with CI satisfied.
3. You merge it.
4. Downstream: clear the activation prerequisites, switch the compiler's lock from `assumed_admitted_bundle` to v3.55.0, then run the producer over admitted inputs.

## 10. Proposed ADR-046

See `ADR-046.proposed.md` in this directory. It is a proposal only: it goes into `docs/adr/` as ADR-046 only after the owner decides.
