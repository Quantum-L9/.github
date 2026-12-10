# F-HIST-01: identities introduced unnamed and never admitted

Status: **CLOSED**. All ten are admitted by forward admission in ADR-046 (Semantic Foundation v3.55.0), effective at the `main` commit that merges ADR-046; see "Closure" below. No retroactive admission of these ten is recorded or implied: the releases that introduced them unnamed (v3.28.0, v3.32.0) and every admitted release from v3.33.0 to v3.48.0 keep the status they were verified with (Q1 = R1).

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

## Operator Q3: the twenty v3.33.0/v3.34.0 identities (census 7505169416)

Operator decision Q3 (13:50Z, 2026-12-08), relayed by the Foundation CTO in A44: "Recognize the historical v3.33/v3.34 decisions where the exact approved tree and decision text unambiguously determine the admitted subject, including count-based and descriptive naming. Record the five exact-ID cases as verifier defects, not historical admission gaps. This is not blanket retroactive admission. Preserve F-HIST-01's ten candidate identities and continue their forward admission."

Each of the twenty was introduced in its own admission commit, within the exact `semantics/` tree its ADR approves, and is unchanged on `main`. None of them is in F-HIST-01, and none is added to the F-HIST-01 forward subject.

### Verifier defects: the five exact-id cases

The decision named these by exact id. The verifier that missed them, at `main` `0203266`, read names only from an "Admitted definitions" block. ADR-030 and ADR-031 have no such block. Each owner decision there is a numbered `**G<n> — …**` bullet under `## Decision`, and the old verifier did not read those bullets. The fix is `3c4f3fa1b9d07f5fae182434487ee4ae657c0cbe` (F-AUD-01e, `_decision_g_bullets`).

| Release | Identity | ADR | Where the decision names it |
|---|---|---|---|
| v3.33.0 | `invariant:L9-GT-001` | ADR-030 | G1, by exact id |
| v3.33.0 | `contract:l9.contract/strategic-interaction-assessment@1` | ADR-030 | G2, by exact id |
| v3.33.0 | `projection profile:l9.projection/strategic-planner-interaction@1` | ADR-030 | G2, by exact id |
| v3.33.0 | `composition profile:l9.compose/strategic-planner-interaction@1` | ADR-030 | G2, by exact id |
| v3.34.0 | `contract:l9.contract/strategic-value-interaction-composition@1` | ADR-031 | G4, by exact id |

### Recognised by count, description or full naming (Q3)

The remaining fifteen are recognised by `f5be519ad5033a595f5a7b368f08ab58149d5bbc` (`_decision_coverage`). Recognition applies only when the approved `semantics/` tree is verified, and only from G<n> decision bullets. An ambiguous reading is unresolved, never covered.

| Release | Identity | How ADR-030 determines it |
|---|---|---|
| v3.33.0 | 12 `term:` keys: `actor_response_model`, `conditional_best_response`, `deviation_gain`, `equilibrium_assessment`, `incentive_bearing_commitment`, `incentive_compatibility`, `information_disclosure_decision`, `policy_exploitability`, `strategic_game_model`, `strategic_interaction`, `strategic_interaction_assessment`, `strategy_profile` | G2 says "12 vocabulary terms". The approved tree's vocabulary delta is exactly these twelve. |
| v3.33.0 | `schema:strategic_interaction_projection.schema.yaml`, `schema:strategic_interaction_composition.schema.yaml` | G3 names "the native YAML payload schemas" in an affirmative admitting sentence that contains no negation or exclusion (rule tightened by `8faedd0`, F-336-Q3-1). Both are also covered through their profiles, which G2 names. |
| v3.33.0 | `source_file:l9.source/projection-profiles@1` | The file has exactly two changed entries in the approved tree delta. Both are named in G2: `l9.projection/strategic-planner-interaction@1` and `sv_semantic_records_excluded_from_gt_projection`. |

### Measured at `f5be519ad5033a595f5a7b368f08ab58149d5bbc`

Measured against `main` `0203266`, with the scripts of this branch:

- **Per release.** Each admitted release's complete delta, measured from its predecessor state and run through `decision_scope`:
  - All 13 subject digests equal those at `0203266` and at `3584c76`.
  - v3.33.0 goes from 13 unnamed to 0: the 12 terms and `source_file:l9.source/projection-profiles@1`.
  - v3.34.0 stays at 0.
  - v3.28.0 and v3.32.0 still report the F-HIST-01 identities: 14 and 6 unnamed, unchanged.
- **Criterion (iii) at the v3.47.0 approved subject (589 identities).** It flags exactly the 19 F-HIST-01 keys and nothing else, with no attribution gaps. Before Q3 it also flagged the 12 v3.33.0 terms.
- **v3.48.0 on #335's landing model.** This is a local squash of #335 onto `main`, `cef640fc15aef025bc396f47329f2d273d246b4f`, with no ref. Status is `pass`, criterion (iii) is `applied` with nothing unadmitted, and the subject digest is unchanged.

Future decisions should bind a structured subject list instead of prose. See `docs/candidates/structured-admission-subject/README.md` (CANDIDATE).

## Requalification against the full release history at `main` `2dc0210` (2026-12-09)

The verifier at #336's head `8c79e10` (main `2dc0210` merged) was run, read-only, against every release directory from v3.28.0 to v3.55.0. It measured each release as the predecessor of a hypothetical next admission: its admission commit, approved subject, unadmitted identities (criterion (iii)) and attribution gaps. The admission regression suite (`test_admission_evidence.py`) passes on the same head: 101 tests OK.

| Release | Measured | Subject identities | Unadmitted keys | Attribution gaps | Findings |
|---|---|---|---|---|---|
| v3.28.0 | yes | 591 | 14 | 37 | 0 |
| v3.29.0 – v3.31.0 | refused: no admission commit on main | | | | |
| v3.32.0 | yes | 620 | 19 | 33 | 0 |
| v3.33.0 | yes | 642 | 19 | 33 | 0 |
| v3.34.0 | yes | 643 | 19 | 33 | 1 |
| v3.35.0 | yes | 664 | 19 | 33 | 0 |
| v3.36.0 | yes | 732 | 19 | 34 | 0 |
| v3.37.0 | yes | 735 | 19 | 34 | 0 |
| v3.38.0 | yes | 741 | 19 | 34 | 0 |
| v3.39.0 | yes | 747 | 19 | 34 | 1 |
| v3.40.0 – v3.43.0 | refused: no admission commit on main (candidate status) | | | | |
| v3.44.0 | yes | 750 | 19 | 18 | 0 |
| v3.45.0 | yes | 750 | 19 | 17 | 1 |
| v3.46.0 | yes | 762 | 19 | 7 | 0 |
| v3.47.0 | yes | 765 | 19 | 6 | 0 |
| v3.48.0 | yes | 765 | 19 | 0 | 0 |
| v3.49.0 – v3.55.0 | refused: no admission commit on main (candidate status) | | | | |

Every refusal is correct: each refused release reads as a candidate in its own README, and the verifier does not measure a predecessor that was never admitted.

The unadmitted set is stable. v3.28.0 carries the 14 keys of identities 1–7 (one `source_class:` and one `source_class_file:` key each). v3.32.0 adds five: `schema:implementation_ir.schema.yaml`, `source_file:l9.source/architecture-patterns@1`, `source_file:l9.source/semantic-dependency-model@1`, `source_class_file:architecture_patterns` and `source_class_file:semantic_dependency_model`. The same 19 keys persist unchanged through v3.48.0, matching the ten identities above. No later release adds or clears one.

Three findings concern the decision records of admitted releases, not the verifier. They are recorded here and left unrepaired: admitted records are immutable, and their admission status stands (Q1 = R1):

- v3.34.0, ADR-031: "the subject table does not name the target authority class" (its G-bullets name the admitted contract; see the F-AUD-01e row above).
- v3.39.0, ADR-036: "names candidate 3f9b90a6a980, which does not carry the approved semantics/ tree".
- v3.45.0, ADR-042: "the decision record carries no decision reference".

A future admission whose predecessor is one of these releases inherits the finding as evidence, not as a refusal. Whether to amend any of them by a successor decision is the owner's call.

## Closure: forward admission by ADR-046 (v3.55.0)

ADR-046 (`docs/adr/ADR-046-admission-of-v3.55.0-cumulative-successor-and-f-hist-01-identities.md`) records the repository owner's decision for the exact subject `ADMIT-SUBJECT v3.55.0 4ab86c409d815ff912b5c2d5ceb8bea290281dd2 sha256:d9de38a8f78cb4237fcdcbc0d8f750dfd39c4f93e971cb26d81c28e3f83b59e0 verify=PASS`, at decision revision `d5e38fdcffb104ede3a98fadc117b5d388190061`. It admits Semantic Foundation v3.55.0 as the cumulative additive successor to v3.48.0, covering v3.49.0–v3.55.0 and the ten identities of this ledger, and names each of them in its "Admitted definitions":

- identities 1–7: the source classes `strategic_cognition_model`, `strategic_plan_model`, `strategic_plan_graph_schema`, `affected_strategic_closure_schema`, `strategic_planning_episode_schema`, `strategic_plan_revision_candidate_schema`, `strategic_plan_metacognitive_analysis_schema`;
- identities 8–9: `l9.source/architecture-patterns@1` and `l9.source/semantic-dependency-model@1`, with their source classes `architecture_patterns` and `semantic_dependency_model`;
- identity 10: `implementation_ir.schema.yaml`.

These are exactly the 19 criterion (iii) keys measured above, declared unchanged in bytes: the subject (`docs/candidates/v3.55.0-cumulative-admission/subject.json`) lists them, scope reports them as the declared-but-unchanged set, and the approved tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2` carries each file at the sha256 recorded in the table above.

From the `main` commit that merges ADR-046, each of the ten is admitted. For every consumer in "Consumer closure (A19)", the semantic dependency it relies on is then admitted; the consumer itself is not admitted, qualified or otherwise changed in status by this closure. A successor admission measured from v3.55.0 should report no F-HIST-01 key under criterion (iii). Admission grants no credential, Memory access, namespace, domain binding, execution, merge or deployment authority, and establishes no qualified compiler realization.
