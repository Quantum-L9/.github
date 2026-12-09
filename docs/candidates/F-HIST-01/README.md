# F-HIST-01 forward-admission candidate

Status: **CANDIDATE** (not admitted). This is a subject-only candidate. It has no release slot and no release record, and it grants no admission, mutation, publication, merge or execution authority. The Foundation CTO decides the release slot (FND-CTO A41, option c).

Basis: `Quantum-L9/.github` main `0203266d336ec8a1b4fa89374f87d16fec74eecc`. Verifier: the approved-subject resolution, criterion (iii) and Q3 recognition of PR #336 at `4aa5c89b4051307d03906f44adca9d1a4a48f784`. Re-measured at that head, criterion (iii) at v3.47.0 still flags exactly the 19 keys below. Cursor-Governance main `6ba3033522bed81621883d82bd99036921ff0472`, read locally.

## Re-measurement at main `2dc0210` (2026-12-09)

Re-measured against one immutable revision, `Quantum-L9/.github` main `2dc02100293666bac908462ae96eec81557e1587` (after #316, #317, #320, #321, #324, #326, #327 and #329 merged), with the #336 verifier at `4ef0a604d0c28472203c3c3566eda258847f2488`. Nothing below is hardcoded; each figure was recomputed.

- **Criterion (iii).** It still flags the same 19 keys at v3.47.0 (admission commit `95015fc`) and at v3.48.0 (`575ed15`), over a 765-identity approved subject, with no findings. Those keys are the same ten identities: identities 1–7 (`source_class` + `source_class_file`), 8–9 (`source_file` + `source_class_file`) and 10 (`schema`).
  - At v3.47.0 the verifier also reports six attribution gaps (`no admitted state`), none of them F-HIST-01 keys: the identity-assurance projection and composition schemas, the actor and surface registry source classes, and their two sources. v3.48.0 has none.
- **Bytes.** All ten identity files have the sha256 in the table below at `2dc0210`. Nothing an identity names changed.
- **Consumers** (one-key method, section F-338-1, every line under `semantics/`). Identities 1, 2 and 4–9 are unchanged from `0203266`. Two counts moved, and both are explained by material that merged after the basis:
  - **Identity 3, `strategic_plan_graph_schema`:** 57 lines / 16 files → 61 / 18. The four new lines are `output_is_not_strategic_plan_graph_content`, a guard declaring the output is *not* that content, in the two `strategic_planner_value_*_v2.schema.yaml` schemas #326 added (composition 498, 524; projection 480, 506). They match the search key as a substring but do not reference the identity, so they add no consumer.
  - **Identity 10, `implementation_ir.schema.yaml`:** 31 / 13 → 53 / 14. The new lines are #316's v3.50.0 `l9.schema/implementation-ir@2` material:
    - the new `semantics/implementation_ir_v2.schema.yaml`;
    - its entries in `binding_catalog.yaml`, `ir_catalog.yaml` and `generic_compiler_manifest.yaml`.

    `@2` declares `successor_of: l9.schema/implementation-ir@1` (line 8), so it is a real downstream consumer of identity 10. It becomes CANDIDATE-dependent under the Status section below. The remaining differences are line shifts.
- **#338** is folded into this branch: its two commits are ancestors of this head. Nothing of it remains to merge separately.

## Scope

This candidate covers exactly the ten F-HIST-01 identities: identities that were introduced unnamed at v3.28.0 or v3.32.0, that no admitted release has named since, and whose bytes are unchanged on main (`docs/semantic-foundation/verifier-ledger/F-HIST-01.md`). The subject is [`forward-admission-subject.json`](forward-admission-subject.json).

- On main, the subject registers with status `pass`.
- Applying criterion (iii) to the subject, measured from the v3.47.0 approved subject, flags exactly 19 keys and no others: the `source_class` and `source_class_file` keys of identities 1–7, plus the `source_file`, `source_class_file` and `schema` keys of identities 8–10. Those 19 keys are F-HIST-01.
- The subject also carries four records that are already admitted: the `source:` and `source_class:` records of identities 8 and 9. They are included because they hold the class files; they introduce nothing.
- **Out of scope:** the twenty v3.33.0/v3.34.0 identities in [Historically admitted per operator Q3](#historically-admitted-per-operator-q3). They are not in this subject.

## The ten identities

| # | Identity (subject entry) | Path | Introduced by | sha256 at introduction | sha256 at main `0203266` |
|---|---|---|---|---|---|
| 1 | `strategic_cognition_model` (source_classes) | `semantics/strategic_cognition_model.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `af540e9607915878b66cb7632fd3ca63f57f80707b1c605fc21536d06ec81a7d` | `af540e9607915878b66cb7632fd3ca63f57f80707b1c605fc21536d06ec81a7d` |
| 2 | `strategic_plan_model` (source_classes) | `semantics/strategic_plan_model.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `4fffeb59d95fa05158c718b3637288c20bad41243b58b9ed3be50121acae840a` | `4fffeb59d95fa05158c718b3637288c20bad41243b58b9ed3be50121acae840a` |
| 3 | `strategic_plan_graph_schema` (source_classes) | `semantics/strategic_plan_graph.schema.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `76bbf51d9233452d3e83e8bf4148a27eb6b8e29ff3126777c6c28d818ce1a885` | `76bbf51d9233452d3e83e8bf4148a27eb6b8e29ff3126777c6c28d818ce1a885` |
| 4 | `affected_strategic_closure_schema` (source_classes) | `semantics/affected_strategic_closure.schema.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `09d7a4f945771bb785340c06bd554d83ef813a9f8674cb542ffdd08bf58c68f4` | `09d7a4f945771bb785340c06bd554d83ef813a9f8674cb542ffdd08bf58c68f4` |
| 5 | `strategic_planning_episode_schema` (source_classes) | `semantics/strategic_planning_episode.schema.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `017931d0f8a07e85124a6492e07f65c7781905ed86042c7978c7451a80ab8513` | `017931d0f8a07e85124a6492e07f65c7781905ed86042c7978c7451a80ab8513` |
| 6 | `strategic_plan_revision_candidate_schema` (source_classes) | `semantics/strategic_plan_revision_candidate.schema.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `48fdecd1a015f13cd739e718b3ea48948ce7891c2905311201ea90bd7d56c0fc` | `48fdecd1a015f13cd739e718b3ea48948ce7891c2905311201ea90bd7d56c0fc` |
| 7 | `strategic_plan_metacognitive_analysis_schema` (source_classes) | `semantics/strategic_plan_metacognitive_analysis.schema.yaml` | v3.28.0 (admission commit `323260a23fe80a499311357912cc88654a5e8837`) | `ae0f69362f82548968dab60b999ddd074c244ad9e6c78520ea9d653cfa1dc349` | `ae0f69362f82548968dab60b999ddd074c244ad9e6c78520ea9d653cfa1dc349` |
| 8 | `l9.source/architecture-patterns@1` (canonical_sources) | `semantics/architecture_patterns.yaml` | v3.32.0 (admission commit `64d8b8598300f94c3201f26866f73be6895dab60`) | `c4adbeff6e953404aaafe275a13a387e9fdd0d9bd8dbe3adfa46af88cfe2a323` | `c4adbeff6e953404aaafe275a13a387e9fdd0d9bd8dbe3adfa46af88cfe2a323` |
| 9 | `l9.source/semantic-dependency-model@1` (canonical_sources) | `semantics/semantic_dependency_model.yaml` | v3.32.0 (admission commit `64d8b8598300f94c3201f26866f73be6895dab60`) | `b6204c0128ba0493c6e70dfd6976fd409efdc6e8a68b70fac8ea9226833fcf9c` | `b6204c0128ba0493c6e70dfd6976fd409efdc6e8a68b70fac8ea9226833fcf9c` |
| 10 | `implementation_ir.schema.yaml` (schemas) | `semantics/implementation_ir.schema.yaml` | v3.32.0 (admission commit `64d8b8598300f94c3201f26866f73be6895dab60`) | `ecd8423b052edbf5496249464d3d1f567b328b1a37c0fceb40af93dfdccb08d6` | `ecd8423b052edbf5496249464d3d1f567b328b1a37c0fceb40af93dfdccb08d6` |

For every identity, the bytes are identical in the admission commit's parent, at the admission commit, and on main. They landed before the admission and were carried into it unnamed.

## Unchanged-digest table across the 13 admitted releases

Each cell gives the first 12 hex characters of the sha256 of the file in that release's verified approved `semantics/` subject: the approved tree its ADR binds, not the physical admission commit. A column is unchanged from the release that introduced its identity onward.

| Release | 1 | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|---|
| v3.28.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `7f41711e742d` | `d48ad347e3c3` | absent |
| v3.32.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.33.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.34.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.35.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.36.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.37.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.38.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.39.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.44.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.45.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.46.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |
| v3.47.0 | `af540e960791` | `4fffeb59d95f` | `76bbf51d9233` | `09d7a4f94577` | `017931d0f8a0` | `48fdecd1a015` | `ae0f69362f82` | `c4adbeff6e95` | `b6204c0128ba` | `ecd8423b052e` |

Identities 8–9 had other bytes at v3.28.0 (`7f41711e742d`, `d48ad347e3c3`), before v3.32.0 introduced the current bytes. Identity 10 did not exist at v3.28.0.

## Historically admitted per operator Q3

The twenty identities below are **historically admitted per operator Q3 (13:50Z), recognised by #336 at `4aa5c89b4051307d03906f44adca9d1a4a48f784`**. Census: AUD-322W comment 7505169416 on #322. Q3, relayed in Foundation CTO A44, is not blanket retroactive admission. It recognises the v3.33.0/v3.34.0 decisions whose exact approved tree and decision text unambiguously determine the subject, including count-based and descriptive naming. Exact ids that the old verifier missed are recorded as verifier defects in `docs/semantic-foundation/verifier-ledger/F-HIST-01.md` on #336. None of the twenty is added to this subject.

| Release | Key | How the decision names it | Recognised by |
|---|---|---|---|
| v3.33.0 | `invariant:L9-GT-001` | exact id, ADR-030 G1 | exact id (verifier defect, fixed at `3c4f3fa`) |
| v3.33.0 | `contract:l9.contract/strategic-interaction-assessment@1` | exact id, G2 | exact id (verifier defect, fixed at `3c4f3fa`) |
| v3.33.0 | `projection profile:l9.projection/strategic-planner-interaction@1` | exact id, G2 | exact id (verifier defect, fixed at `3c4f3fa`) |
| v3.33.0 | `composition profile:l9.compose/strategic-planner-interaction@1` | exact id, G2 | exact id (verifier defect, fixed at `3c4f3fa`) |
| v3.33.0 | `schema:strategic_interaction_projection.schema.yaml` | description, G3 | its profile named in G2; G3 "payload schemas" |
| v3.33.0 | `schema:strategic_interaction_composition.schema.yaml` | description, G3 | its profile named in G2; G3 "payload schemas" |
| v3.33.0 | `source_file:l9.source/projection-profiles@1` | every change named in G2 | ledger file: both changed entries named in G2 |
| v3.33.0 | 12 `term:` keys (`actor_response_model` … `strategy_profile`) | count, G2 "12 vocabulary terms" | count equals the 12-term approved tree delta |
| v3.34.0 | `contract:l9.contract/strategic-value-interaction-composition@1` | exact id, ADR-031 G4 | exact id (verifier defect, fixed at `3c4f3fa`) |

## Dependency closure

### Upstream

- **1. `strategic_cognition_model`:** canonical source `l9.source/strategic-cognition-model@1` (`semantics/strategic_cognition_model.yaml`). Source class `strategic_cognition_model` has canonical artifact `strategic_cognition_model.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **2. `strategic_plan_model`:** canonical source `l9.source/strategic-plan-model@1` (`semantics/strategic_plan_model.yaml`). Source class `strategic_plan_model` has canonical artifact `strategic_plan_model.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **3. `strategic_plan_graph_schema`:** canonical source `l9.source/strategic-plan-graph-schema@1` (`semantics/strategic_plan_graph.schema.yaml`). Source class `strategic_plan_graph_schema` has canonical artifact `strategic_plan_graph.schema.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **4. `affected_strategic_closure_schema`:** canonical source `l9.source/affected-strategic-closure-schema@1` (`semantics/affected_strategic_closure.schema.yaml`). Source class `affected_strategic_closure_schema` has canonical artifact `affected_strategic_closure.schema.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **5. `strategic_planning_episode_schema`:** canonical source `l9.source/strategic-planning-episode-schema@1` (`semantics/strategic_planning_episode.schema.yaml`). Source class `strategic_planning_episode_schema` has canonical artifact `strategic_planning_episode.schema.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **6. `strategic_plan_revision_candidate_schema`:** canonical source `l9.source/strategic-plan-revision-candidate-schema@1` (`semantics/strategic_plan_revision_candidate.schema.yaml`). Source class `strategic_plan_revision_candidate_schema` has canonical artifact `strategic_plan_revision_candidate.schema.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **7. `strategic_plan_metacognitive_analysis_schema`:** canonical source `l9.source/strategic-plan-metacognitive-analysis-schema@1` (`semantics/strategic_plan_metacognitive_analysis.schema.yaml`). Source class `strategic_plan_metacognitive_analysis_schema` has canonical artifact `strategic_plan_metacognitive_analysis.schema.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **8. `l9.source/architecture-patterns@1`:** canonical source `l9.source/architecture-patterns@1` (`semantics/architecture_patterns.yaml`). Source class `architecture_patterns` has canonical artifact `architecture_patterns.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **9. `l9.source/semantic-dependency-model@1`:** canonical source `l9.source/semantic-dependency-model@1` (`semantics/semantic_dependency_model.yaml`). Source class `semantic_dependency_model` has canonical artifact `semantic_dependency_model.yaml`. These are ledger records in `semantics/canonical_sources.yaml` and `semantics/projection_profiles.yaml` `source_classes`. Neither record depends on another subject identity.
- **10. `implementation_ir.schema.yaml`:** schema identity `l9.implementation-ir/v1` (artifact `l9.schema/implementation-ir@1`). It references the contracts `derived-artifact@1`, `product-manifest@1`, `provenance-and-coordinate@1`, `technology-binding@1`, `unknown-and-degradation@1` and `validation-and-correctness@1`, plus `l9.compilation/product-build@1`. None of these is an F-HIST-01 identity.

### Downstream: `.github` profiles on main

Profiles whose declaration references the identity, computed from `semantics/projection_profiles.yaml` at `0203266`. A19 (comment 7504893918) gives which of them are admitted.

- **1.** `l9.projection/strategic-metacognition@1`, `l9.projection/strategic-metacognition@2`, `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`, `l9.projection/technical-coordination@1`
- **2.** `l9.projection/strategic-metacognition@1`, `l9.projection/strategic-metacognition@2`, `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`
- **3.** `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`
- **4.** `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`
- **5.** `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`
- **6.** `l9.projection/strategic-planning-context@1`, `l9.projection/strategic-planning-context@2`
- **7.** `l9.projection/strategic-metacognition@1`, `l9.projection/strategic-metacognition@2`
- **8.** `l9.projection/architecture-intelligence@1`, `l9.projection/architecture@1`, `l9.projection/gar-architecture-observer@1`, `l9.projection/pr-audit@1`, `l9.projection/semantic-compiler-core@1`, `l9.projection/stage-architecture@1`, `l9.projection/stage-ports@1`, `l9.projection/stage-provider-bindings@1`, `l9.projection/stage-provider-bindings@2`, `l9.projection/stage-semantic-resolution@1`, `l9.projection/stage-semantic-resolution@2`
- **9.** `l9.projection/architecture-intelligence@1`, `l9.projection/capabilities-dependencies@1`, `l9.projection/conformance-system@1`, `l9.projection/evidence-provenance@1`, `l9.projection/pr-audit@1`, `l9.projection/semantic-change-context@1`, `l9.projection/semantic-compiler-core@1`, `l9.projection/stage-product-manifest@1`, `l9.projection/work-state-continuity@1`
- **10.** none by profile id. `l9.projection/stage-implementation@1` selects it by class (`semantics/projection_profiles.yaml:1095`, `:1101`, `:1102`); see the full enumeration below.
- **10 (additional).** `semantics/generic_compiler_manifest.yaml:102` lists it among the generic compiler's artifact schemas. `semantics/ir_catalog.yaml` defines `l9.implementation-ir/v1`, which `l9.projection/stage-implementation@1` selects. The v3.50.0 candidate (#316, `implementation-ir@2`) succeeds these bytes.

### Downstream: every `semantics/` reference on main (F-337-1, F-337-2, F-338-1)

AUD-322W (comment 7519015993) found that the profile list above misses consumers that are not profiles, for identity 10 first of all. This section lists every line under `semantics/` at `0203266` that references each identity. Each line is given with its enclosing record: a list entry's `id`, a mapping key, or a schema's `artifact_id`. It was generated by `git grep` over main, not by hand.

All ten identities are matched by one search key (F-337-2, F-338-1): the union of three fields, each a substring with `_` and `-` interchangeable and no word boundaries, counted once per line:

- **class name**: the source class name (identity 10 is a payload schema and has none);
- **file stem**: the file name before `.yaml` or `.schema.yaml`;
- **artifact-id stem**: the `<stem>` of the file's `artifact_id`, as in `l9.schema/<stem>@1`.

For 3–7 the class name ends in `_schema`, so the file stem and artifact-id stem reach references the class name alone misses, such as `semantics/strategic_cognition_model.yaml:102` and the `const: l9.schema/<stem>@1` selectors in the strategic-metacognition and strategic-planning-context schemas. The singular `architecture[_-]pattern` is not identity 8: it names the separate `lifecycles.architecture_pattern` class (`semantics/lifecycle.yaml:60`) and would add 11 lines in 6 more files; it is excluded. A line is a reference by name. Whether a consumer depends on the bytes, on the class, or only mentions the name is stated per record kind:

- **Projection profiles** select the source class or IR.
- **Payload schemas** declare fields named after the class, or `const` / selector values. The domain_* schema fields at `implementation_ir` are the shape of identity 9's `dependency_rules.implementation_ir` entry.
- **Ledger records** cite the class in a rule, an example or a stage.

Re-checking identities 1–9 for the same gap: each has consumers outside the profile list above. The tables below are the complete set for 1–10.

#### 1. `strategic_cognition_model`

Key: class `strategic_cognition_model`, file stem `strategic_cognition_model`, artifact-id stem `strategic-cognition-model`. 77 lines in 23 files: 33 consuming records, plus 6 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/affected_strategic_closure.schema.yaml:14` | schema `l9.schema/affected-strategic-closure@1` |
| `semantics/authority_model.yaml:216` | `strategic_authority` → `strategy_concept_ref` |
| `semantics/authority_model.yaml:224` | `strategic_cognition_authority` → `detailed_model` |
| `semantics/projection_profiles.yaml:2407` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2510` | `projection_profiles` → `l9.projection/strategic-metacognition@1` |
| `semantics/projection_profiles.yaml:2869` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/projection_profiles.yaml:2979` | `projection_profiles` → `l9.projection/strategic-metacognition@2` |
| `semantics/projection_profiles.yaml:3592` | `projection_profiles` → `l9.projection/technical-coordination@1` |
| `semantics/strategic_metacognition_composition.schema.yaml:44`, `semantics/strategic_metacognition_composition.schema.yaml:45`, `semantics/strategic_metacognition_composition.schema.yaml:46`, `semantics/strategic_metacognition_composition.schema.yaml:61`, `semantics/strategic_metacognition_composition.schema.yaml:184`, `semantics/strategic_metacognition_composition.schema.yaml:208`, `semantics/strategic_metacognition_composition.schema.yaml:228`, `semantics/strategic_metacognition_composition.schema.yaml:545`, `semantics/strategic_metacognition_composition.schema.yaml:548` | schema `l9.schema/strategic-metacognition-composition@1` |
| `semantics/strategic_metacognition_composition_v2.schema.yaml:192`, `semantics/strategic_metacognition_composition_v2.schema.yaml:193` | schema `l9.schema/strategic-metacognition-composition@2` |
| `semantics/strategic_metacognition_projection.schema.yaml:44`, `semantics/strategic_metacognition_projection.schema.yaml:45`, `semantics/strategic_metacognition_projection.schema.yaml:46`, `semantics/strategic_metacognition_projection.schema.yaml:161`, `semantics/strategic_metacognition_projection.schema.yaml:185`, `semantics/strategic_metacognition_projection.schema.yaml:469`, `semantics/strategic_metacognition_projection.schema.yaml:472` | schema `l9.schema/strategic-metacognition-projection@1` |
| `semantics/strategic_metacognition_projection_v2.schema.yaml:192`, `semantics/strategic_metacognition_projection_v2.schema.yaml:193` | schema `l9.schema/strategic-metacognition-projection@2` |
| `semantics/strategic_plan_graph.schema.yaml:13` | schema `l9.schema/strategic-plan-graph@1` |
| `semantics/strategic_plan_metacognitive_analysis.schema.yaml:12`, `semantics/strategic_plan_metacognitive_analysis.schema.yaml:13` | schema `l9.schema/strategic-plan-metacognitive-analysis@1` |
| `semantics/strategic_plan_model.yaml:31` | `subject` → `concept_ref` |
| `semantics/strategic_plan_model.yaml:60` | `reused_concepts` → `strategy` |
| `semantics/strategic_plan_model.yaml:66` | `reused_concepts` → `strategic_intent` |
| `semantics/strategic_plan_revision_candidate.schema.yaml:12` | schema `l9.schema/strategic-plan-revision-candidate@1` |
| `semantics/strategic_planning_context_composition.schema.yaml:44`, `semantics/strategic_planning_context_composition.schema.yaml:45`, `semantics/strategic_planning_context_composition.schema.yaml:46`, `semantics/strategic_planning_context_composition.schema.yaml:73`, `semantics/strategic_planning_context_composition.schema.yaml:200`, `semantics/strategic_planning_context_composition.schema.yaml:224`, `semantics/strategic_planning_context_composition.schema.yaml:244`, `semantics/strategic_planning_context_composition.schema.yaml:814`, `semantics/strategic_planning_context_composition.schema.yaml:1233`, `semantics/strategic_planning_context_composition.schema.yaml:1491`, `semantics/strategic_planning_context_composition.schema.yaml:2116` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:192`, `semantics/strategic_planning_context_composition_v2.schema.yaml:193` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:44`, `semantics/strategic_planning_context_projection.schema.yaml:45`, `semantics/strategic_planning_context_projection.schema.yaml:46`, `semantics/strategic_planning_context_projection.schema.yaml:174`, `semantics/strategic_planning_context_projection.schema.yaml:198`, `semantics/strategic_planning_context_projection.schema.yaml:723` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:192`, `semantics/strategic_planning_context_projection_v2.schema.yaml:193` | schema `l9.schema/strategic-planning-context-projection@2` |
| `semantics/strategic_planning_episode.schema.yaml:12` | schema `l9.schema/strategic-planning-episode@1` |
| `semantics/strategic_value_model.yaml:39` | `identity` → `strategic_plan_owner_ref` |
| `semantics/technical_coordination_composition.schema.yaml:260`, `semantics/technical_coordination_composition.schema.yaml:261` | schema `l9.schema/technical-coordination-composition@1` |
| `semantics/technical_coordination_projection.schema.yaml:260`, `semantics/technical_coordination_projection.schema.yaml:261` | schema `l9.schema/technical-coordination-projection@1` |
| `semantics/vocabulary.yaml:1183` | `terms` → `strategy` |
| `semantics/vocabulary.yaml:1189` | `terms` → `strategic_cognition` |
| `semantics/vocabulary.yaml:1194` | `terms` → `strategic_plan` |
| `semantics/vocabulary.yaml:1198` | `terms` → `strategic_intent` |
| `semantics/vocabulary.yaml:1208` | `terms` → `plan_keeper` |
| `semantics/vocabulary.yaml:1214` | `terms` → `strategic_plan_metacognitive_reasoner` |
| `semantics/vocabulary.yaml:1219` | `terms` → `current_meta_view` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:231,232`; `semantics/generic_compiler_manifest.yaml:49`; `semantics/projection_profiles.yaml:143,144`; `semantics/strategic_cognition_model.yaml:1`; `semantics/strategic_cognition_model.yaml:2`; `semantics/strategic_cognition_model.yaml:10`.

#### 2. `strategic_plan_model`

Key: class `strategic_plan_model`, file stem `strategic_plan_model`, artifact-id stem `strategic-plan-model`. 45 lines in 15 files: 19 consuming records, plus 6 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/affected_strategic_closure.schema.yaml:12` | schema `l9.schema/affected-strategic-closure@1` |
| `semantics/projection_profiles.yaml:2415` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2516` | `projection_profiles` → `l9.projection/strategic-metacognition@1` |
| `semantics/projection_profiles.yaml:2877` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/projection_profiles.yaml:2985` | `projection_profiles` → `l9.projection/strategic-metacognition@2` |
| `semantics/strategic_metacognition_composition.schema.yaml:48`, `semantics/strategic_metacognition_composition.schema.yaml:49`, `semantics/strategic_metacognition_composition.schema.yaml:50`, `semantics/strategic_metacognition_composition.schema.yaml:62`, `semantics/strategic_metacognition_composition.schema.yaml:413` | schema `l9.schema/strategic-metacognition-composition@1` |
| `semantics/strategic_metacognition_composition_v2.schema.yaml:302`, `semantics/strategic_metacognition_composition_v2.schema.yaml:303` | schema `l9.schema/strategic-metacognition-composition@2` |
| `semantics/strategic_metacognition_projection.schema.yaml:48`, `semantics/strategic_metacognition_projection.schema.yaml:49`, `semantics/strategic_metacognition_projection.schema.yaml:50` | schema `l9.schema/strategic-metacognition-projection@1` |
| `semantics/strategic_metacognition_projection_v2.schema.yaml:302`, `semantics/strategic_metacognition_projection_v2.schema.yaml:303` | schema `l9.schema/strategic-metacognition-projection@2` |
| `semantics/strategic_plan_graph.schema.yaml:12` | schema `l9.schema/strategic-plan-graph@1` |
| `semantics/strategic_planning_context_composition.schema.yaml:48`, `semantics/strategic_planning_context_composition.schema.yaml:49`, `semantics/strategic_planning_context_composition.schema.yaml:50`, `semantics/strategic_planning_context_composition.schema.yaml:74`, `semantics/strategic_planning_context_composition.schema.yaml:569`, `semantics/strategic_planning_context_composition.schema.yaml:811`, `semantics/strategic_planning_context_composition.schema.yaml:1227` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:390`, `semantics/strategic_planning_context_composition_v2.schema.yaml:391` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:48`, `semantics/strategic_planning_context_projection.schema.yaml:49`, `semantics/strategic_planning_context_projection.schema.yaml:50` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:390`, `semantics/strategic_planning_context_projection_v2.schema.yaml:391` | schema `l9.schema/strategic-planning-context-projection@2` |
| `semantics/vocabulary.yaml:1224` | `terms` → `strategic_goal` |
| `semantics/vocabulary.yaml:1229` | `terms` → `strategic_target` |
| `semantics/vocabulary.yaml:1234` | `terms` → `strategic_hypothesis` |
| `semantics/vocabulary.yaml:1239` | `terms` → `strategic_commitment` |
| `semantics/vocabulary.yaml:1245` | `terms` → `affected_strategic_closure` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:237,238`; `semantics/generic_compiler_manifest.yaml:50`; `semantics/projection_profiles.yaml:145,146`; `semantics/strategic_plan_model.yaml:1`; `semantics/strategic_plan_model.yaml:2`; `semantics/strategic_plan_model.yaml:10`.

#### 3. `strategic_plan_graph_schema`

Key: class `strategic_plan_graph_schema`, file stem `strategic_plan_graph`, artifact-id stem `strategic-plan-graph`. 57 lines in 16 files: 14 consuming records, plus 4 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/affected_strategic_closure.schema.yaml:13` | schema `l9.schema/affected-strategic-closure@1` |
| `semantics/domain_strategic_value_composition.schema.yaml:96` | schema `l9.schema/domain-strategic-value-composition@1` |
| `semantics/domain_strategic_value_projection.schema.yaml:96` | schema `l9.schema/domain-strategic-value-projection@1` |
| `semantics/projection_profiles.yaml:2422` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2884` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/strategic_plan_revision_candidate.schema.yaml:13`, `semantics/strategic_plan_revision_candidate.schema.yaml:66`, `semantics/strategic_plan_revision_candidate.schema.yaml:98` | schema `l9.schema/strategic-plan-revision-candidate@1` |
| `semantics/strategic_planner_value_composition.schema.yaml:484`, `semantics/strategic_planner_value_composition.schema.yaml:510` | schema `l9.schema/strategic-planner-value-composition@1` |
| `semantics/strategic_planner_value_projection.schema.yaml:455`, `semantics/strategic_planner_value_projection.schema.yaml:481` | schema `l9.schema/strategic-planner-value-projection@1` |
| `semantics/strategic_planning_context_composition.schema.yaml:52`, `semantics/strategic_planning_context_composition.schema.yaml:53`, `semantics/strategic_planning_context_composition.schema.yaml:54`, `semantics/strategic_planning_context_composition.schema.yaml:75`, `semantics/strategic_planning_context_composition.schema.yaml:750`, `semantics/strategic_planning_context_composition.schema.yaml:769`, `semantics/strategic_planning_context_composition.schema.yaml:785`, `semantics/strategic_planning_context_composition.schema.yaml:800`, `semantics/strategic_planning_context_composition.schema.yaml:851`, `semantics/strategic_planning_context_composition.schema.yaml:1222`, `semantics/strategic_planning_context_composition.schema.yaml:1228`, `semantics/strategic_planning_context_composition.schema.yaml:1230`, `semantics/strategic_planning_context_composition.schema.yaml:1494`, `semantics/strategic_planning_context_composition.schema.yaml:2119`, `semantics/strategic_planning_context_composition.schema.yaml:2260`, `semantics/strategic_planning_context_composition.schema.yaml:2372`, `semantics/strategic_planning_context_composition.schema.yaml:2381` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:514`, `semantics/strategic_planning_context_composition_v2.schema.yaml:515`, `semantics/strategic_planning_context_composition_v2.schema.yaml:834`, `semantics/strategic_planning_context_composition_v2.schema.yaml:1452` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:52`, `semantics/strategic_planning_context_projection.schema.yaml:53`, `semantics/strategic_planning_context_projection.schema.yaml:54`, `semantics/strategic_planning_context_projection.schema.yaml:730`, `semantics/strategic_planning_context_projection.schema.yaml:732`, `semantics/strategic_planning_context_projection.schema.yaml:735`, `semantics/strategic_planning_context_projection.schema.yaml:1571`, `semantics/strategic_planning_context_projection.schema.yaml:1821`, `semantics/strategic_planning_context_projection.schema.yaml:1830` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:514`, `semantics/strategic_planning_context_projection_v2.schema.yaml:515`, `semantics/strategic_planning_context_projection_v2.schema.yaml:834`, `semantics/strategic_planning_context_projection_v2.schema.yaml:1452` | schema `l9.schema/strategic-planning-context-projection@2` |
| `semantics/strategic_planning_episode.schema.yaml:13` | schema `l9.schema/strategic-planning-episode@1` |
| `semantics/strategic_value_model.yaml:261` | `comparisons` → `output_is_not_strategic_plan_graph_content` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:243,244`; `semantics/generic_compiler_manifest.yaml:52`; `semantics/projection_profiles.yaml:147,148`; `semantics/strategic_plan_graph.schema.yaml:2,6,10,38`.

#### 4. `affected_strategic_closure_schema`

Key: class `affected_strategic_closure_schema`, file stem `affected_strategic_closure`, artifact-id stem `affected-strategic-closure`. 50 lines in 15 files: 13 consuming records, plus 4 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/projection_profiles.yaml:2437` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2900` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/strategic_metacognition_composition.schema.yaml:454`, `semantics/strategic_metacognition_composition.schema.yaml:456`, `semantics/strategic_metacognition_composition.schema.yaml:474` | schema `l9.schema/strategic-metacognition-composition@1` |
| `semantics/strategic_metacognition_composition_v2.schema.yaml:328` | schema `l9.schema/strategic-metacognition-composition@2` |
| `semantics/strategic_metacognition_projection.schema.yaml:394`, `semantics/strategic_metacognition_projection.schema.yaml:396`, `semantics/strategic_metacognition_projection.schema.yaml:414` | schema `l9.schema/strategic-metacognition-projection@1` |
| `semantics/strategic_metacognition_projection_v2.schema.yaml:328` | schema `l9.schema/strategic-metacognition-projection@2` |
| `semantics/strategic_plan_graph.schema.yaml:139` | schema `l9.schema/strategic-plan-graph@1` |
| `semantics/strategic_plan_model.yaml:86`, `semantics/strategic_plan_model.yaml:90` | `reasoning_concepts` → `affected_strategic_closure` |
| `semantics/strategic_planning_context_composition.schema.yaml:56`, `semantics/strategic_planning_context_composition.schema.yaml:57`, `semantics/strategic_planning_context_composition.schema.yaml:58`, `semantics/strategic_planning_context_composition.schema.yaml:76`, `semantics/strategic_planning_context_composition.schema.yaml:718`, `semantics/strategic_planning_context_composition.schema.yaml:720`, `semantics/strategic_planning_context_composition.schema.yaml:738`, `semantics/strategic_planning_context_composition.schema.yaml:1168`, `semantics/strategic_planning_context_composition.schema.yaml:1186`, `semantics/strategic_planning_context_composition.schema.yaml:1202`, `semantics/strategic_planning_context_composition.schema.yaml:1217`, `semantics/strategic_planning_context_composition.schema.yaml:1227`, `semantics/strategic_planning_context_composition.schema.yaml:1286` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:452`, `semantics/strategic_planning_context_composition_v2.schema.yaml:786`, `semantics/strategic_planning_context_composition_v2.schema.yaml:787` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:56`, `semantics/strategic_planning_context_projection.schema.yaml:57`, `semantics/strategic_planning_context_projection.schema.yaml:58`, `semantics/strategic_planning_context_projection.schema.yaml:651`, `semantics/strategic_planning_context_projection.schema.yaml:653`, `semantics/strategic_planning_context_projection.schema.yaml:671` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:452`, `semantics/strategic_planning_context_projection_v2.schema.yaml:786`, `semantics/strategic_planning_context_projection_v2.schema.yaml:787` | schema `l9.schema/strategic-planning-context-projection@2` |
| `semantics/vocabulary.yaml:1240` | `terms` → `affected_strategic_closure` |

Own file and registration (not consumers): `semantics/affected_strategic_closure.schema.yaml:2,6,10,12,41,80`; `semantics/canonical_sources.yaml:249,250`; `semantics/generic_compiler_manifest.yaml:53`; `semantics/projection_profiles.yaml:149,150`.

#### 5. `strategic_planning_episode_schema`

Key: class `strategic_planning_episode_schema`, file stem `strategic_planning_episode`, artifact-id stem `strategic-planning-episode`. 42 lines in 9 files: 8 consuming records, plus 4 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/projection_profiles.yaml:2412`, `semantics/projection_profiles.yaml:2451` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2874`, `semantics/projection_profiles.yaml:2915` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/strategic_cognition_model.yaml:97`, `semantics/strategic_cognition_model.yaml:102` | `reasoning_artifacts` → `strategic_planning_episode` |
| `semantics/strategic_cognition_model.yaml:146` | `roles` → `plan_keeper` |
| `semantics/strategic_planning_context_composition.schema.yaml:60`, `semantics/strategic_planning_context_composition.schema.yaml:61`, `semantics/strategic_planning_context_composition.schema.yaml:62`, `semantics/strategic_planning_context_composition.schema.yaml:77`, `semantics/strategic_planning_context_composition.schema.yaml:473`, `semantics/strategic_planning_context_composition.schema.yaml:476`, `semantics/strategic_planning_context_composition.schema.yaml:496`, `semantics/strategic_planning_context_composition.schema.yaml:1432`, `semantics/strategic_planning_context_composition.schema.yaml:1450`, `semantics/strategic_planning_context_composition.schema.yaml:1466`, `semantics/strategic_planning_context_composition.schema.yaml:1481`, `semantics/strategic_planning_context_composition.schema.yaml:1491`, `semantics/strategic_planning_context_composition.schema.yaml:1551` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:346`, `semantics/strategic_planning_context_composition_v2.schema.yaml:958`, `semantics/strategic_planning_context_composition_v2.schema.yaml:959` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:60`, `semantics/strategic_planning_context_projection.schema.yaml:61`, `semantics/strategic_planning_context_projection.schema.yaml:62`, `semantics/strategic_planning_context_projection.schema.yaml:447`, `semantics/strategic_planning_context_projection.schema.yaml:450`, `semantics/strategic_planning_context_projection.schema.yaml:470` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:346`, `semantics/strategic_planning_context_projection_v2.schema.yaml:958`, `semantics/strategic_planning_context_projection_v2.schema.yaml:959` | schema `l9.schema/strategic-planning-context-projection@2` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:255,256`; `semantics/generic_compiler_manifest.yaml:54`; `semantics/projection_profiles.yaml:151,152`; `semantics/strategic_planning_episode.schema.yaml:2,6,10,12,44`.

#### 6. `strategic_plan_revision_candidate_schema`

Key: class `strategic_plan_revision_candidate_schema`, file stem `strategic_plan_revision_candidate`, artifact-id stem `strategic-plan-revision-candidate`. 42 lines in 9 files: 8 consuming records, plus 4 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/projection_profiles.yaml:2413`, `semantics/projection_profiles.yaml:2465` | `projection_profiles` → `l9.projection/strategic-planning-context@1` |
| `semantics/projection_profiles.yaml:2875`, `semantics/projection_profiles.yaml:2930` | `projection_profiles` → `l9.projection/strategic-planning-context@2` |
| `semantics/strategic_cognition_model.yaml:108`, `semantics/strategic_cognition_model.yaml:113` | `reasoning_artifacts` → `strategic_plan_revision_candidate` |
| `semantics/strategic_cognition_model.yaml:147` | `roles` → `plan_keeper` |
| `semantics/strategic_planning_context_composition.schema.yaml:64`, `semantics/strategic_planning_context_composition.schema.yaml:65`, `semantics/strategic_planning_context_composition.schema.yaml:66`, `semantics/strategic_planning_context_composition.schema.yaml:78`, `semantics/strategic_planning_context_composition.schema.yaml:474`, `semantics/strategic_planning_context_composition.schema.yaml:502`, `semantics/strategic_planning_context_composition.schema.yaml:522`, `semantics/strategic_planning_context_composition.schema.yaml:2056`, `semantics/strategic_planning_context_composition.schema.yaml:2074`, `semantics/strategic_planning_context_composition.schema.yaml:2090`, `semantics/strategic_planning_context_composition.schema.yaml:2105`, `semantics/strategic_planning_context_composition.schema.yaml:2116`, `semantics/strategic_planning_context_composition.schema.yaml:2175` | schema `l9.schema/strategic-planning-context-composition@1` |
| `semantics/strategic_planning_context_composition_v2.schema.yaml:330`, `semantics/strategic_planning_context_composition_v2.schema.yaml:1422`, `semantics/strategic_planning_context_composition_v2.schema.yaml:1423` | schema `l9.schema/strategic-planning-context-composition@2` |
| `semantics/strategic_planning_context_projection.schema.yaml:64`, `semantics/strategic_planning_context_projection.schema.yaml:65`, `semantics/strategic_planning_context_projection.schema.yaml:66`, `semantics/strategic_planning_context_projection.schema.yaml:448`, `semantics/strategic_planning_context_projection.schema.yaml:476`, `semantics/strategic_planning_context_projection.schema.yaml:496` | schema `l9.schema/strategic-planning-context-projection@1` |
| `semantics/strategic_planning_context_projection_v2.schema.yaml:330`, `semantics/strategic_planning_context_projection_v2.schema.yaml:1422`, `semantics/strategic_planning_context_projection_v2.schema.yaml:1423` | schema `l9.schema/strategic-planning-context-projection@2` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:261,262`; `semantics/generic_compiler_manifest.yaml:55`; `semantics/projection_profiles.yaml:153,154`; `semantics/strategic_plan_revision_candidate.schema.yaml:2,6,10,12,41`.

#### 7. `strategic_plan_metacognitive_analysis_schema`

Key: class `strategic_plan_metacognitive_analysis_schema`, file stem `strategic_plan_metacognitive_analysis`, artifact-id stem `strategic-plan-metacognitive-analysis`. 47 lines in 9 files: 8 consuming records, plus 4 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/projection_profiles.yaml:2515`, `semantics/projection_profiles.yaml:2520` | `projection_profiles` → `l9.projection/strategic-metacognition@1` |
| `semantics/projection_profiles.yaml:2984`, `semantics/projection_profiles.yaml:2989` | `projection_profiles` → `l9.projection/strategic-metacognition@2` |
| `semantics/strategic_cognition_model.yaml:119`, `semantics/strategic_cognition_model.yaml:126` | `reasoning_artifacts` → `strategic_plan_metacognitive_analysis` |
| `semantics/strategic_cognition_model.yaml:178` | `roles` → `strategic_plan_metacognitive_reasoner` |
| `semantics/strategic_metacognition_composition.schema.yaml:52`, `semantics/strategic_metacognition_composition.schema.yaml:53`, `semantics/strategic_metacognition_composition.schema.yaml:54`, `semantics/strategic_metacognition_composition.schema.yaml:63`, `semantics/strategic_metacognition_composition.schema.yaml:377`, `semantics/strategic_metacognition_composition.schema.yaml:379`, `semantics/strategic_metacognition_composition.schema.yaml:404`, `semantics/strategic_metacognition_composition.schema.yaml:486`, `semantics/strategic_metacognition_composition.schema.yaml:504`, `semantics/strategic_metacognition_composition.schema.yaml:520`, `semantics/strategic_metacognition_composition.schema.yaml:535`, `semantics/strategic_metacognition_composition.schema.yaml:545`, `semantics/strategic_metacognition_composition.schema.yaml:607` | schema `l9.schema/strategic-metacognition-composition@1` |
| `semantics/strategic_metacognition_composition_v2.schema.yaml:250`, `semantics/strategic_metacognition_composition_v2.schema.yaml:348`, `semantics/strategic_metacognition_composition_v2.schema.yaml:349` | schema `l9.schema/strategic-metacognition-composition@2` |
| `semantics/strategic_metacognition_projection.schema.yaml:52`, `semantics/strategic_metacognition_projection.schema.yaml:53`, `semantics/strategic_metacognition_projection.schema.yaml:54`, `semantics/strategic_metacognition_projection.schema.yaml:355`, `semantics/strategic_metacognition_projection.schema.yaml:357`, `semantics/strategic_metacognition_projection.schema.yaml:382`, `semantics/strategic_metacognition_projection.schema.yaml:428`, `semantics/strategic_metacognition_projection.schema.yaml:444`, `semantics/strategic_metacognition_projection.schema.yaml:459`, `semantics/strategic_metacognition_projection.schema.yaml:469`, `semantics/strategic_metacognition_projection.schema.yaml:531` | schema `l9.schema/strategic-metacognition-projection@1` |
| `semantics/strategic_metacognition_projection_v2.schema.yaml:250`, `semantics/strategic_metacognition_projection_v2.schema.yaml:348`, `semantics/strategic_metacognition_projection_v2.schema.yaml:349` | schema `l9.schema/strategic-metacognition-projection@2` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:267,268`; `semantics/generic_compiler_manifest.yaml:56`; `semantics/projection_profiles.yaml:155,156`; `semantics/strategic_plan_metacognitive_analysis.schema.yaml:2,6,10,12,43`.

#### 8. `l9.source/architecture-patterns@1`

Key: class `architecture_patterns`, file stem `architecture_patterns`, artifact-id stem `architecture-patterns`. 62 lines in 21 files: 30 consuming records, plus 7 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/architecture_break_test_composition.schema.yaml:418`, `semantics/architecture_break_test_composition.schema.yaml:427` | schema `l9.schema/architecture-break-test-composition@1` |
| `semantics/architecture_break_test_projection.schema.yaml:207` | schema `l9.schema/architecture-break-test-projection@1` |
| `semantics/architecture_intelligence_composition.schema.yaml:32`, `semantics/architecture_intelligence_composition.schema.yaml:281` | schema `l9.schema/architecture-intelligence-composition@1` |
| `semantics/architecture_rules.yaml:18` | `global_rules` → `architecture_patterns_remain_separate_catalog` |
| `semantics/compilation_profiles.yaml:205` | `profiles` → `l9.compilation/product-build@1` |
| `semantics/conformance_model.yaml:35` | `requirement_derivation_inputs` |
| `semantics/contracts.yaml:741` | `contracts` → `l9.contract/semantic-resolution@1` |
| `semantics/dependency_archetypes.yaml:35`, `semantics/dependency_archetypes.yaml:56`, `semantics/dependency_archetypes.yaml:72`, `semantics/dependency_archetypes.yaml:91`, `semantics/dependency_archetypes.yaml:108` | `archetypes` |
| `semantics/domain_architecture_composition.schema.yaml:14`, `semantics/domain_architecture_composition.schema.yaml:15`, `semantics/domain_architecture_composition.schema.yaml:344`, `semantics/domain_architecture_composition.schema.yaml:1598`, `semantics/domain_architecture_composition.schema.yaml:1618`, `semantics/domain_architecture_composition.schema.yaml:1652` | schema `l9.schema/domain-architecture-composition@1` |
| `semantics/domain_architecture_projection.schema.yaml:14`, `semantics/domain_architecture_projection.schema.yaml:15`, `semantics/domain_architecture_projection.schema.yaml:344`, `semantics/domain_architecture_projection.schema.yaml:1598`, `semantics/domain_architecture_projection.schema.yaml:1618`, `semantics/domain_architecture_projection.schema.yaml:1652` | schema `l9.schema/domain-architecture-projection@1` |
| `semantics/domain_capabilities_dependencies_composition.schema.yaml:408` | schema `l9.schema/domain-capabilities-dependencies-composition@1` |
| `semantics/domain_capabilities_dependencies_projection.schema.yaml:408` | schema `l9.schema/domain-capabilities-dependencies-projection@1` |
| `semantics/node_archetypes.yaml:20` | `global_rules` → `archetypes_compose_architecture_patterns` |
| `semantics/node_archetypes.yaml:37` | `archetypes` → `l9.node-archetype/semantic-capability@1` |
| `semantics/node_archetypes.yaml:105` | `archetypes` → `l9.node-archetype/authoritative-state@1` |
| `semantics/pr_audit_composition.schema.yaml:28`, `semantics/pr_audit_composition.schema.yaml:291` | schema `l9.schema/pr-audit-composition@1` |
| `semantics/product_kinds.yaml:255`, `semantics/product_kinds.yaml:257`, `semantics/product_kinds.yaml:259`, `semantics/product_kinds.yaml:261`, `semantics/product_kinds.yaml:263`, `semantics/product_kinds.yaml:265`, `semantics/product_kinds.yaml:267` | `kind_exceptions` → `l9.product-kind-exception/memory-hosted-service@1` |
| `semantics/projection_profiles.yaml:207` | `projection_profiles` → `l9.projection/gar-architecture-observer@1` |
| `semantics/projection_profiles.yaml:270` | `projection_profiles` → `l9.projection/semantic-compiler-core@1` |
| `semantics/projection_profiles.yaml:922` | `projection_profiles` → `l9.projection/stage-architecture@1` |
| `semantics/projection_profiles.yaml:975` | `projection_profiles` → `l9.projection/stage-ports@1` |
| `semantics/projection_profiles.yaml:1023` | `projection_profiles` → `l9.projection/stage-provider-bindings@1` |
| `semantics/projection_profiles.yaml:1064` | `projection_profiles` → `l9.projection/stage-provider-bindings@2` |
| `semantics/projection_profiles.yaml:1314` | `projection_profiles` → `l9.projection/stage-semantic-resolution@1` |
| `semantics/projection_profiles.yaml:1360` | `projection_profiles` → `l9.projection/stage-semantic-resolution@2` |
| `semantics/projection_profiles.yaml:1814` | `projection_profiles` → `l9.projection/architecture-intelligence@1` |
| `semantics/projection_profiles.yaml:2092` | `projection_profiles` → `l9.projection/pr-audit@1` |
| `semantics/projection_profiles.yaml:3021` | `projection_profiles` → `l9.projection/architecture@1` |
| `semantics/semantic_dependency_model.yaml:90` | `dependency_rules` → `architecture_resolution` |
| `semantics/vocabulary.yaml:1818` | `semantic_build_stages` → `architecture` |

Own file and registration (not consumers): `semantics/architecture_patterns.yaml:1`; `semantics/architecture_patterns.yaml:2`; `semantics/architecture_patterns.yaml:6`; `semantics/architecture_patterns.yaml:10`; `semantics/canonical_sources.yaml:45,46`; `semantics/generic_compiler_manifest.yaml:18`; `semantics/projection_profiles.yaml:75,76`.

#### 9. `l9.source/semantic-dependency-model@1`

Key: class `semantic_dependency_model`, file stem `semantic_dependency_model`, artifact-id stem `semantic-dependency-model`. 46 lines in 14 files: 19 consuming records, plus 7 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/architecture_intelligence_composition.schema.yaml:44`, `semantics/architecture_intelligence_composition.schema.yaml:619` | schema `l9.schema/architecture-intelligence-composition@1` |
| `semantics/domain_capabilities_dependencies_composition.schema.yaml:214`, `semantics/domain_capabilities_dependencies_composition.schema.yaml:215` | schema `l9.schema/domain-capabilities-dependencies-composition@1` |
| `semantics/domain_capabilities_dependencies_projection.schema.yaml:214`, `semantics/domain_capabilities_dependencies_projection.schema.yaml:215` | schema `l9.schema/domain-capabilities-dependencies-projection@1` |
| `semantics/domain_evidence_provenance_composition.schema.yaml:382`, `semantics/domain_evidence_provenance_composition.schema.yaml:383` | schema `l9.schema/domain-evidence-provenance-composition@1` |
| `semantics/domain_evidence_provenance_projection.schema.yaml:382`, `semantics/domain_evidence_provenance_projection.schema.yaml:383` | schema `l9.schema/domain-evidence-provenance-projection@1` |
| `semantics/pr_audit_composition.schema.yaml:33`, `semantics/pr_audit_composition.schema.yaml:478` | schema `l9.schema/pr-audit-composition@1` |
| `semantics/projection_profiles.yaml:303` | `projection_profiles` → `l9.projection/semantic-compiler-core@1` |
| `semantics/projection_profiles.yaml:436` | `projection_profiles` → `l9.projection/conformance-system@1` |
| `semantics/projection_profiles.yaml:1401` | `projection_profiles` → `l9.projection/stage-product-manifest@1` |
| `semantics/projection_profiles.yaml:1974` | `projection_profiles` → `l9.projection/architecture-intelligence@1` |
| `semantics/projection_profiles.yaml:2119` | `projection_profiles` → `l9.projection/pr-audit@1` |
| `semantics/projection_profiles.yaml:2236` | `projection_profiles` → `l9.projection/semantic-change-context@1` |
| `semantics/projection_profiles.yaml:2372` | `projection_profiles` → `l9.projection/work-state-continuity@1` |
| `semantics/projection_profiles.yaml:3250` | `projection_profiles` → `l9.projection/evidence-provenance@1` |
| `semantics/projection_profiles.yaml:3377` | `projection_profiles` → `l9.projection/capabilities-dependencies@1` |
| `semantics/semantic_change_context_composition.schema.yaml:40`, `semantics/semantic_change_context_composition.schema.yaml:41`, `semantics/semantic_change_context_composition.schema.yaml:42`, `semantics/semantic_change_context_composition.schema.yaml:52`, `semantics/semantic_change_context_composition.schema.yaml:167` | schema `l9.schema/semantic-change-context-composition@1` |
| `semantics/semantic_change_context_projection.schema.yaml:40`, `semantics/semantic_change_context_projection.schema.yaml:41`, `semantics/semantic_change_context_projection.schema.yaml:42` | schema `l9.schema/semantic-change-context-projection@1` |
| `semantics/work_state_continuity_composition.schema.yaml:52`, `semantics/work_state_continuity_composition.schema.yaml:53`, `semantics/work_state_continuity_composition.schema.yaml:54`, `semantics/work_state_continuity_composition.schema.yaml:63`, `semantics/work_state_continuity_composition.schema.yaml:524` | schema `l9.schema/work-state-continuity-composition@1` |
| `semantics/work_state_continuity_projection.schema.yaml:52`, `semantics/work_state_continuity_projection.schema.yaml:53`, `semantics/work_state_continuity_projection.schema.yaml:54` | schema `l9.schema/work-state-continuity-projection@1` |

Own file and registration (not consumers): `semantics/canonical_sources.yaml:123,124`; `semantics/generic_compiler_manifest.yaml:31`; `semantics/projection_profiles.yaml:103,104`; `semantics/semantic_dependency_model.yaml:1`; `semantics/semantic_dependency_model.yaml:2`; `semantics/semantic_dependency_model.yaml:6`; `semantics/semantic_dependency_model.yaml:10`.

#### 10. `implementation_ir.schema.yaml`

Key: class none (a payload schema), file stem `implementation_ir`, artifact-id stem `implementation-ir`. 31 lines in 13 files: 16 consuming records, plus 2 own records (the identity's own file or registration).

| Path:line | Consuming record |
|---|---|
| `semantics/binding_catalog.yaml:156`, `semantics/binding_catalog.yaml:174` | `bindings` → `l9.binding/python-gate-node@1` |
| `semantics/compilation_profiles.yaml:325`, `semantics/compilation_profiles.yaml:332` | `profiles` → `l9.compilation/product-build@1` |
| `semantics/domain_capabilities_dependencies_composition.schema.yaml:290` | schema `l9.schema/domain-capabilities-dependencies-composition@1` |
| `semantics/domain_capabilities_dependencies_projection.schema.yaml:290` | schema `l9.schema/domain-capabilities-dependencies-projection@1` |
| `semantics/domain_evidence_provenance_composition.schema.yaml:458` | schema `l9.schema/domain-evidence-provenance-composition@1` |
| `semantics/domain_evidence_provenance_projection.schema.yaml:458` | schema `l9.schema/domain-evidence-provenance-projection@1` |
| `semantics/ir_catalog.yaml:60`, `semantics/ir_catalog.yaml:61` | `irs` → `l9.implementation-ir/v1` |
| `semantics/ir_catalog.yaml:162` | `allowed_transitions` → `from: l9.provider-binding-ir/v1` |
| `semantics/ir_catalog.yaml:169` | `allowed_transitions` → `from: l9.implementation-ir/v1` |
| `semantics/ir_catalog.yaml:218` | `allowed_transitions` → `from: l9.product-manifest-ir/v1` |
| `semantics/projection_profiles.yaml:1095`, `semantics/projection_profiles.yaml:1101`, `semantics/projection_profiles.yaml:1102` | `projection_profiles` → `l9.projection/stage-implementation@1` |
| `semantics/semantic_dependency_model.yaml:132`, `semantics/semantic_dependency_model.yaml:140` | `dependency_rules` → `implementation_ir` |
| `semantics/solver_catalog.yaml:109` | `solvers` → `implementation-contract-validator/v1` |
| `semantics/vocabulary.yaml:255` | `terms` → `target_binding` |
| `semantics/vocabulary.yaml:1941` | `semantic_build_stages` → `implementation` |
| `semantics/vocabulary.yaml:1946` | `semantic_build_stages` → `target_artifacts` |

Own file and registration (not consumers): `semantics/generic_compiler_manifest.yaml:102`; `semantics/implementation_ir.schema.yaml:6,7,10,19,45,294,306,312`.

### Downstream: Cursor-Governance bundles

Read locally from `generated/governance/*/bundle.lock.json` at `6ba3033522bed81621883d82bd99036921ff0472`. A lock is listed when it binds an identity's sha256 at main.

| Bundle lock | Identities bound |
|---|---|
| `generated/governance/architecture_intelligence/bundle.lock.json` | `l9.source/architecture-patterns@1`, `l9.source/semantic-dependency-model@1` |
| `generated/governance/domain_architecture/bundle.lock.json` | `l9.source/architecture-patterns@1` |
| `generated/governance/domain_capabilities_dependencies/bundle.lock.json` | `l9.source/semantic-dependency-model@1` |
| `generated/governance/domain_evidence_provenance/bundle.lock.json` | `l9.source/semantic-dependency-model@1` |
| `generated/governance/pr_audit/bundle.lock.json` | `l9.source/architecture-patterns@1`, `l9.source/semantic-dependency-model@1` |
| `generated/governance/strategic_planning_context/bundle.lock.json` | `affected_strategic_closure_schema`, `strategic_cognition_model`, `strategic_plan_graph_schema`, `strategic_plan_model`, `strategic_plan_revision_candidate_schema`, `strategic_planning_episode_schema` |
| `generated/governance/technical_coordination/bundle.lock.json` | `strategic_cognition_model` |

The consumers of these bundles, as listed in A19, are:
- `governance/auditor-mode/MODE.yaml`;
- `skills/l9-pr-audit/integrations/CANONICAL_AUTHORITY_BINDING.yaml`;
- `skills/l9-global-architect/integrations/ARCHITECTURE_INTELLIGENCE_BINDING.yaml`;
- `governance/projection-bindings/{architecture,capabilities-dependencies,evidence-provenance,strategic-planning-context,technical-coordination}.yaml`;
- the `l9-projection-bundle-{verify,trusted-replay}` workflows.

### Downstream: `Quantum-L9/l9-semantic-compiler-engine`

**READ by AUD-322W, not by this lane** (comment 7505254054), at `9294e4ef50621e922fb3d68335c1f9d36a004a0a`:

| Engine path | Blob | sha256 | Identity |
|---|---|---|---|
| `authority/admitted/.github/architecture_patterns.yaml` | `34514b74f464b52133ce2d58c33416a9bf967c5d` | `c4adbeff6e953404aaafe275a13a387e9fdd0d9bd8dbe3adfa46af88cfe2a323` | 8 |
| `authority/admitted/.github/implementation_ir.schema.yaml` | `79f41ae3b9acbc479cc8125a9ea830061091cf79` | `ecd8423b052edbf5496249464d3d1f567b328b1a37c0fceb40af93dfdccb08d6` | 10 |

The engine's `semantics.lock.yaml` treats both as admitted, in mode `assumed_admitted_bundle`, citing v3.47.0. Its consumers are `passes/pattern_port_obligations.py` and `product/compiler.py`.

This lane's own read was refused. `gh api repos/Quantum-L9/l9-semantic-compiler-engine/contents/authority/admitted/.github/architecture_patterns.yaml` returned `GitHub access to this repository is not enabled for this session. … (HTTP 403)` (2026-12-08). The blobs and sha256 values above are therefore AUD-322W's reading; this lane has not confirmed them.

## Status

Every identity here, and every consumer that relies on one as admitted, stays CANDIDATE until a release that names this subject is admitted by the repository owner's explicit decision. Nothing here is ADMITTED.
