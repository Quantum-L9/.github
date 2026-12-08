# F-HIST-01 forward-admission candidate

Status: **CANDIDATE** (not admitted). This is a subject-only candidate. It has no release slot and no release record, and it grants no admission, mutation, publication, merge or execution authority. The Foundation CTO decides the release slot (FND-CTO A41, option c).

Basis: `Quantum-L9/.github` main `0203266d336ec8a1b4fa89374f87d16fec74eecc`. Verifier: the approved-subject resolution and criterion (iii) of PR #336 at `3584c76c70491710c2fd4e6b0ba13c103fa73d60`. Cursor-Governance main `6ba3033522bed81621883d82bd99036921ff0472`, read locally.

## Scope

This candidate covers exactly the ten F-HIST-01 identities: identities that were introduced unnamed at v3.28.0 or v3.32.0, that no admitted release has named since, and whose bytes are unchanged on main (`docs/semantic-foundation/verifier-ledger/F-HIST-01.md`). The subject is [`forward-admission-subject.json`](forward-admission-subject.json).

- On main, the subject registers with status `pass`.
- Applying criterion (iii) to the subject, measured from the v3.47.0 approved subject, flags exactly 19 keys and no others: the `source_class` and `source_class_file` keys of identities 1–7, plus the `source_file`, `source_class_file` and `schema` keys of identities 8–10. Those 19 keys are F-HIST-01.
- The subject also carries four records that are already admitted: the `source:` and `source_class:` records of identities 8 and 9. They are included because they hold the class files; they introduce nothing.
- **Out of scope:** the twenty v3.33.0/v3.34.0 identities remain **PENDING Q3-a / Q3-b** (AUD-322W census comment 7505169416 on #322). This candidate neither includes nor excludes them.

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
- **10.** none directly
- **10 (additional).** `semantics/generic_compiler_manifest.yaml:102` lists it among the generic compiler's artifact schemas. `semantics/ir_catalog.yaml` defines `l9.implementation-ir/v1`, which `l9.projection/stage-implementation@1` selects. The v3.50.0 candidate (#316, `implementation-ir@2`) succeeds these bytes.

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
