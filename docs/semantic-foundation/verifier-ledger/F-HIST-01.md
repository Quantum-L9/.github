# F-HIST-01: identities introduced unnamed and never admitted

Status: **CANDIDATE**, all ten. No retroactive admission is recorded or implied here.

This ledger records a historical finding. It does not change a release record, an
ADR, a `semantics/` byte or any release's admission status. Admissions recorded on
or before `main` `0203266d336ec8a1b4fa89374f87d16fec74eecc` keep the status they were
verified with (Q1 = R1). From that commit on, the verifier applies criterion (iii)
(F-AUD-01c) to new admissions: an identity in the predecessor's subject that no
admitted ADR introduced by name, and that did not exist at the v3.27.0 baseline,
counts as introduced by the new release, which must name it.

## The ten identities

Each one landed in `semantics/` before the admission commit of the release named
below, was carried in that release's admitted tree, and was named by no admitted
release since. Bytes are the sha256 of the file at the admission commit. They are
identical in the admission commit's parent, and unchanged on `main` `0203266`.

| # | Key | Path | Release | Admission commit | Blob | sha256 |
|---|---|---|---|---|---|---|
| 1 | `source_class:strategic_cognition_model` (and `source_class_file:`) | `semantics/strategic_cognition_model.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `487df5978578df3a0a227465d3c465ff0c4c3219` | `af540e9607915878b66cb7632fd3ca63f57f80707b1c605fc21536d06ec81a7d` |
| 2 | `source_class:strategic_plan_model` (and `source_class_file:`) | `semantics/strategic_plan_model.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `5a17007f80d421363e617919efaab4e290c8d8c5` | `4fffeb59d95fa05158c718b3637288c20bad41243b58b9ed3be50121acae840a` |
| 3 | `source_class:strategic_plan_graph_schema` (and `source_class_file:`) | `semantics/strategic_plan_graph.schema.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `8e2c768b104939e32281aaad625d0c34606b733b` | `76bbf51d9233452d3e83e8bf4148a27eb6b8e29ff3126777c6c28d818ce1a885` |
| 4 | `source_class:affected_strategic_closure_schema` (and `source_class_file:`) | `semantics/affected_strategic_closure.schema.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `dfef44bf3489861584849c17ae93c687f6ef704d` | `09d7a4f945771bb785340c06bd554d83ef813a9f8674cb542ffdd08bf58c68f4` |
| 5 | `source_class:strategic_planning_episode_schema` (and `source_class_file:`) | `semantics/strategic_planning_episode.schema.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `2e8edfa2903a0424215a8d0074b3ad00ac21484d` | `017931d0f8a07e85124a6492e07f65c7781905ed86042c7978c7451a80ab8513` |
| 6 | `source_class:strategic_plan_revision_candidate_schema` (and `source_class_file:`) | `semantics/strategic_plan_revision_candidate.schema.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `822d3df06b3f46fcec1679f5ea467626d8533fe2` | `48fdecd1a015f13cd739e718b3ea48948ce7891c2905311201ea90bd7d56c0fc` |
| 7 | `source_class:strategic_plan_metacognitive_analysis_schema` (and `source_class_file:`) | `semantics/strategic_plan_metacognitive_analysis.schema.yaml` | v3.28.0 | `323260a23fe80a499311357912cc88654a5e8837` | `dd271638d2f5858347edc244fef81ebdcb80eb76` | `ae0f69362f82548968dab60b999ddd074c244ad9e6c78520ea9d653cfa1dc349` |
| 8 | `source_file:l9.source/architecture-patterns@1` | `semantics/architecture_patterns.yaml` | v3.32.0 | `64d8b8598300f94c3201f26866f73be6895dab60` | `34514b74f464b52133ce2d58c33416a9bf967c5d` | `c4adbeff6e953404aaafe275a13a387e9fdd0d9bd8dbe3adfa46af88cfe2a323` |
| 9 | `source_file:l9.source/semantic-dependency-model@1` | `semantics/semantic_dependency_model.yaml` | v3.32.0 | `64d8b8598300f94c3201f26866f73be6895dab60` | `247809b39b2162136fc998f6a6ec004118c8e20e` | `b6204c0128ba0493c6e70dfd6976fd409efdc6e8a68b70fac8ea9226833fcf9c` |
| 10 | `schema:implementation_ir.schema.yaml` | `semantics/implementation_ir.schema.yaml` | v3.32.0 | `64d8b8598300f94c3201f26866f73be6895dab60` | `79f41ae3b9acbc479cc8125a9ea830061091cf79` | `ecd8423b052edbf5496249464d3d1f567b328b1a37c0fceb40af93dfdccb08d6` |

The three other v3.32.0 identities that were unnamed there
(`l9.source/binding-catalog@1`, `product-topology-schema@1`, `product-manifest-schema@1`)
are not in this ledger: v3.44.0 revised their bytes and its decision names them.
Whether that decision admits their full bytes or only the delta is open
(A19, counterexample 5).

## Consumer closure (A19)

Source: AUD-322W witness A19, `Quantum-L9/.github` comment 7504893918 (basis `.github`
`aa10386`, Cursor-Governance `e01b2b6`), with the engine addendum in comment
7505254054. These are the dependants that rely on the ten as admitted.

- **Later admitted releases.** v3.33.0 to v3.47.0 carry all ten unchanged in their
  admitted states.
- **`.github` admitted profiles:** `strategic-planning-context@1/@2`,
  `strategic-metacognition@1/@2`, `technical-coordination@1` (identities 1–7);
  `architecture@1`, `capabilities-dependencies@1`, `evidence-provenance@1`,
  `pr-audit@1`, `architecture-intelligence@1`, `semantic-compiler-core@1`,
  `stage-provider-bindings@1/@2` (identities 8–9).
  `semantics/generic_compiler_manifest.yaml` lists identity 10.
- **Cursor-Governance bundles** binding these exact bytes: `pr_audit`,
  `architecture_intelligence`, `domain_architecture`,
  `domain_capabilities_dependencies`, `domain_evidence_provenance`,
  `strategic_planning_context`, `technical_coordination`; consumed by
  `governance/auditor-mode/MODE.yaml`, `skills/l9-pr-audit/…`,
  `skills/l9-global-architect/…`, `governance/projection-bindings/*.yaml` and the
  `l9-projection-bundle-{verify,trusted-replay}` workflows.
- **`l9-semantic-compiler-engine`** `9294e4ef50621e922fb3d68335c1f9d36a004a0a`:
  `authority/admitted/.github/architecture_patterns.yaml` and
  `implementation_ir.schema.yaml` are byte-identical to identities 8 and 10, and its
  lock treats them as admitted (assumed-admitted mode, citing v3.47.0). READ
  (comment 7505254054).

A forward admission naming these ten is the remedy. Until it is admitted, each one
and every consumer that relies on it as admitted stays CANDIDATE.

## Pending Q3-a / Q3-b (census 7505169416)

The twenty v3.33.0 and v3.34.0 identities below are listed here, and are neither
included in F-HIST-01 nor excluded from it, until the operator answers Q3-a and Q3-b
from census comment 7505169416. Each was introduced in its own admission commit,
inside the exact `semantics/` tree its ADR approves, and is unchanged to `main`.

| Release | Key | How the ADR names it | Verifier after F-AUD-01e |
|---|---|---|---|
| v3.33.0 | `invariant:L9-GT-001` | exact id, ADR-030 Decision G1 | named |
| v3.33.0 | `contract:l9.contract/strategic-interaction-assessment@1` | exact id, G2 | named |
| v3.33.0 | `projection profile:l9.projection/strategic-planner-interaction@1` | exact id, G2 | named |
| v3.33.0 | `composition profile:l9.compose/strategic-planner-interaction@1` | exact id, G2 | named |
| v3.33.0 | `schema:strategic_interaction_composition.schema.yaml` | description, G3 | named through its profile (G2) |
| v3.33.0 | `schema:strategic_interaction_projection.schema.yaml` | description, G3 | named through its profile (G2) |
| v3.33.0 | `source_file:l9.source/projection-profiles@1` | not named | unnamed |
| v3.33.0 | `term:actor_response_model` | count, G2 "12 vocabulary terms" | unnamed (count outside an admitted-definitions block) |
| v3.33.0 | `term:conditional_best_response` | count | unnamed |
| v3.33.0 | `term:deviation_gain` | count | unnamed |
| v3.33.0 | `term:equilibrium_assessment` | count | unnamed |
| v3.33.0 | `term:incentive_bearing_commitment` | count | unnamed |
| v3.33.0 | `term:incentive_compatibility` | count | unnamed |
| v3.33.0 | `term:information_disclosure_decision` | count | unnamed |
| v3.33.0 | `term:policy_exploitability` | count | unnamed |
| v3.33.0 | `term:strategic_game_model` | count | unnamed |
| v3.33.0 | `term:strategic_interaction` | count | unnamed |
| v3.33.0 | `term:strategic_interaction_assessment` | count | unnamed |
| v3.33.0 | `term:strategy_profile` | count | unnamed |
| v3.34.0 | `contract:l9.contract/strategic-value-interaction-composition@1` | exact id, ADR-031 Decision G4 | named |

The "verifier" column is evidence for Q3-b, not a decision. It reports which of the
twenty the verifier reads as named once it recognises the G<n> decision layout. It
deliberately does not recognise a count stated outside an "Admitted definitions"
block, so that it does not decide Q3-a.
