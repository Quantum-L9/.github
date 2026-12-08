# F0 — Foundation census (campaign scu-2026-12, lane F0)

**Status:** candidate analysis. Not canonical, not admitted. Read-only: no file under
`semantics/`, `generated/`, workflows, or any admitted profile, schema or release artifact is
changed by this lane. Nothing here is removed or proposed for removal in place; every change it
motivates is a successor the operator admits.

**Authority revision:** every `file:line` below is at `Quantum-L9/.github` `main` =
`7ed3ac561c24443b4d687511beab8be940ef527f` unless a commit is named.

**Method.** YAML parsed with `yaml.compose` (line marks) and `yaml.safe_load`; set comparisons
done mechanically. A claim is UNKNOWN where the evidence in this repository does not decide it.

## Summary

| Item | Finding |
|---|---|
| F0-1 | 24 payload schemas (12 projection/composition pairs) pin exact invariant and contract ids with `enum`/`const` plus `min_items` equal to the selection size: 48 pins. Every pin equals, as a set, the exact-id selectors of the governing projection profile. All 48 are SELECTION-MEMBERSHIP. A further 28 `enum`/`const` occurrences pin ids *inside* record content; those are UNKNOWN. That is 76 id-valued pins in all (48 membership + 28 record-content). No STRUCTURAL schema pins an id. Three of the 12 profiles already have `@2` successors whose schemas carry no id pin. |
| F0-2 | The auditor subject (ADR-043, v3.46.0) touched 9 semantic files plus the validator and release record. Of its 23 invariant selectors, 21 are exactly the `source_invariants` closure of its 14 selected contracts; `L9-INTEGRATION-001` and `L9-SCOPE-001` are explicit roots. The same 23-id list is repeated as a validator constant. |
| F0-3 | Every contract (32/32) carries `source_invariants` (186 references, 34 distinct invariants, all resolve). Neither `selector_model.yaml` nor `semantic_dependency_model.yaml` expresses a bounded record-level closure. The closure is enforced today only by per-profile validator code (RC-017, RC-028, RC-037). Two admitted profiles are not closed: `strategic-planner-value@1` (missing `L9-DERIVED-001`) and `contracts-conformance@1` (missing `L9-AUDIT-001`, through its whole `$.contracts` selection); the admitted `contracts-conformance@2` closes the second. |
| F0-4 | The edge `to` string-versus-list case is already resolved (ADR-028, v3.31.0). Four accidental shape splits remain: `examples`/`common_examples`, `layers` placement, `required_metadata`/`required_components` (UNKNOWN), and the single-`expression` wrapper family. The candidate grammars describe every variant; they resolve none. |
| F0-5 | None of the 7 inline `projection_profiles` views in `architecture_patterns.yaml` is named by any consumer binding in .github. Of the 5 `architecture_synthesis` outputs, 2 (`architecture_ir`, `selected_pattern_refs`) have declared stage producers and consumers; 3 have none. |

---

## F0-1 Duplicate-membership census

### Classification basis

- The pinned schemas state that membership is not theirs to prove. Each pinned
  `selected-payload` schema says: "Exact selected membership is independently governed by selector
  equivalence; the schema adds no authority" (for example `semantics/hard_constraint_context_projection.schema.yaml`
  `purpose`, and `semantics/authority_resolution_projection.schema.yaml:13-14`). The same holds for
  `strategic_interaction_projection.schema.yaml:14` and `strategic_planner_value_projection.schema.yaml:14`.
- 18 of the 24 pinned files declare `derivation.method: l9.schema-derivation/selected-payload@1`
  with `basis: selected_payload_observation_at_authority_revision` (for example
  `semantics/hard_constraint_context_projection.schema.yaml:17`). The id lists are therefore observed
  output of the selection, not an independently authored constraint.
- ADR-025 records exact membership as outside the payload schema:
  "Cardinality of any `string_list`, completeness of a payload through `payload_schema` alone, or exact
  membership. Those remain `selection_equivalence` and producer checks"
  (`docs/adr/ADR-025-admission-of-v3.28.0-projection-and-composition-profile-pairs.md:52`). ADR-020 says the
  same (`docs/adr/ADR-020-coding-agent-execution-projection-schema-and-forbidden-criteria.md:18`).
- Successor precedent: `semantics/identity_assurance_projection_v2.schema.yaml:13-35` (protocol
  `l9.payload-validation/source-class-dispatch@1`) types `invariants[].id` as `type: string` with no `enum`.
  The whole file has no `enum`/`const`/`min_items` occurrence, against 4 pins in its `@1`; the only text match
  is the substring in the property name `constellation_identity` (:234), which is not a key. The
  `strategic_metacognition` and `strategic_planning_context` `_v2` schemas carry no id pin either. The selection did
  not change (`identity-assurance@2` selects the same 12 invariants and 4 contracts as `@1`).
- The pins are not exact either: `min_items: N` plus an `enum` of N values without uniqueness admits a
  payload that repeats one id N times. Selector equivalence, not the schema, carries exactness.

### Selection-membership pins (48)

Each row is one projection-schema pin and its byte-identical composition-schema twin (the composition
`enum` equals the projection `enum` in every row, element for element). "Equal" compares the pin with
the exact-id selector list of the governing profile.

| Projection-schema pin | Composition-schema twin | Collection | Selector that selects the same records | Pin vs selector | Class |
|---|---|---|---|---|---|
| `architecture_break_test_projection.schema.yaml:69` enum (11), `min_items: 11` :58 | `architecture_break_test_composition.schema.yaml:80`, `min_items` :69 | invariants | `l9.projection/architecture-break-test@1` `projection_profiles.yaml:2256` (11); `l9.compose/architecture-break-test@1` `composition_profiles.yaml:139` | equal, order differs | SELECTION-MEMBERSHIP |
| `architecture_break_test_projection.schema.yaml:108` enum (4), `min_items: 4` :91 | `architecture_break_test_composition.schema.yaml:124`, `min_items` :107 | contracts | `l9.projection/architecture-break-test@1` `projection_profiles.yaml:2269` (4); `l9.compose/architecture-break-test@1` `composition_profiles.yaml:139` | equal, order differs | SELECTION-MEMBERSHIP |
| `authority_resolution_projection.schema.yaml:31` enum (12), `min_items: 12` :21 | `authority_resolution_composition.schema.yaml:42`, `min_items` :32 | invariants | `l9.projection/authority-resolution@1` `projection_profiles.yaml:2140` (12); `l9.compose/authority-resolution@1` `composition_profiles.yaml:97` | equal | SELECTION-MEMBERSHIP |
| `authority_resolution_projection.schema.yaml:67` enum (4), `min_items: 4` :52 | `authority_resolution_composition.schema.yaml:83`, `min_items` :68 | contracts | `l9.projection/authority-resolution@1` `projection_profiles.yaml:2154` (4); `l9.compose/authority-resolution@1` `composition_profiles.yaml:97` | equal | SELECTION-MEMBERSHIP |
| `evidence_assessment_projection.schema.yaml:65` enum (9), `min_items: 9` :54 | `evidence_assessment_composition.schema.yaml:75`, `min_items` :64 | invariants | `l9.projection/evidence-assessment@1` `projection_profiles.yaml:2182` (9); `l9.compose/evidence-assessment@1` `composition_profiles.yaml:111` | equal, order differs | SELECTION-MEMBERSHIP |
| `evidence_assessment_projection.schema.yaml:102` enum (4), `min_items: 4` :85 | `evidence_assessment_composition.schema.yaml:117`, `min_items` :100 | contracts | `l9.projection/evidence-assessment@1` `projection_profiles.yaml:2193` (4); `l9.compose/evidence-assessment@1` `composition_profiles.yaml:111` | equal, order differs | SELECTION-MEMBERSHIP |
| `globalization_assessment_projection.schema.yaml:69` enum (9), `min_items: 9` :58 | `globalization_assessment_composition.schema.yaml:80`, `min_items` :69 | invariants | `l9.projection/globalization-assessment@1` `projection_profiles.yaml:2302` (9); `l9.compose/globalization-assessment@1` `composition_profiles.yaml:153` | equal, order differs | SELECTION-MEMBERSHIP |
| `globalization_assessment_projection.schema.yaml:106` enum (3), `min_items: 3` :89 | `globalization_assessment_composition.schema.yaml:122`, `min_items` :105 | contracts | `l9.projection/globalization-assessment@1` `projection_profiles.yaml:2313` (3); `l9.compose/globalization-assessment@1` `composition_profiles.yaml:153` | equal, order differs | SELECTION-MEMBERSHIP |
| `hard_constraint_context_projection.schema.yaml:65` enum (7), `min_items: 7` :54 | `hard_constraint_context_composition.schema.yaml:75`, `min_items` :64 | invariants | `l9.projection/hard-constraint-context@1` `projection_profiles.yaml:2622` (7); `l9.compose/hard-constraint-context@1` `composition_profiles.yaml:223` | equal, order differs | SELECTION-MEMBERSHIP |
| `hard_constraint_context_projection.schema.yaml:100` enum (3), `min_items: 3` :83 | `hard_constraint_context_composition.schema.yaml:115`, `min_items` :98 | contracts | `l9.projection/hard-constraint-context@1` `projection_profiles.yaml:2631` (3); `l9.compose/hard-constraint-context@1` `composition_profiles.yaml:223` | equal, order differs | SELECTION-MEMBERSHIP |
| `identity_assurance_projection.schema.yaml:73` enum (12), `min_items: 12` :62 | `identity_assurance_composition.schema.yaml:85`, `min_items` :74 | invariants | `l9.projection/identity-assurance@1` `projection_profiles.yaml:2545` (12); `l9.compose/identity-assurance@1` `composition_profiles.yaml:209` | equal, order differs | SELECTION-MEMBERSHIP |
| `identity_assurance_projection.schema.yaml:113` enum (4), `min_items: 4` :96 | `identity_assurance_composition.schema.yaml:130`, `min_items` :113 | contracts | `l9.projection/identity-assurance@1` `projection_profiles.yaml:2559` (4); `l9.compose/identity-assurance@1` `composition_profiles.yaml:209` | equal, order differs | SELECTION-MEMBERSHIP |
| `semantic_change_context_projection.schema.yaml:65` enum (8), `min_items: 8` :54 | `semantic_change_context_composition.schema.yaml:75`, `min_items` :64 | invariants | `l9.projection/semantic-change-context@1` `projection_profiles.yaml:2220` (8); `l9.compose/semantic-change-context@1` `composition_profiles.yaml:125` | equal, order differs | SELECTION-MEMBERSHIP |
| `semantic_change_context_projection.schema.yaml:101` enum (4), `min_items: 4` :84 | `semantic_change_context_composition.schema.yaml:116`, `min_items` :99 | contracts | `l9.projection/semantic-change-context@1` `projection_profiles.yaml:2230` (4); `l9.compose/semantic-change-context@1` `composition_profiles.yaml:125` | equal, order differs | SELECTION-MEMBERSHIP |
| `strategic_interaction_projection.schema.yaml:168` enum (6), `min_items: 6` :158 | `strategic_interaction_composition.schema.yaml:183`, `min_items` :173 | invariants | `l9.projection/strategic-planner-interaction@1` `projection_profiles.yaml:2744` (6); `l9.compose/strategic-planner-interaction@1` `composition_profiles.yaml:262` | equal | SELECTION-MEMBERSHIP |
| `strategic_interaction_projection.schema.yaml:199` const (1), `min_items: 1` :183 | `strategic_interaction_composition.schema.yaml:219`, `min_items` :203 | contracts | `l9.projection/strategic-planner-interaction@1` `projection_profiles.yaml:2752` (1); `l9.compose/strategic-planner-interaction@1` `composition_profiles.yaml:262` | equal | SELECTION-MEMBERSHIP |
| `strategic_metacognition_projection.schema.yaml:73` enum (9), `min_items: 9` :62 | `strategic_metacognition_composition.schema.yaml:85`, `min_items` :74 | invariants | `l9.projection/strategic-metacognition@1` `projection_profiles.yaml:2490` (9); `l9.compose/strategic-metacognition@1` `composition_profiles.yaml:195` | equal, order differs | SELECTION-MEMBERSHIP |
| `strategic_metacognition_projection.schema.yaml:110` enum (3), `min_items: 3` :93 | `strategic_metacognition_composition.schema.yaml:127`, `min_items` :110 | contracts | `l9.projection/strategic-metacognition@1` `projection_profiles.yaml:2501` (3); `l9.compose/strategic-metacognition@1` `composition_profiles.yaml:195` | equal | SELECTION-MEMBERSHIP |
| `strategic_planner_value_projection.schema.yaml:1228` enum (12), `min_items: 12` :1218 | `strategic_planner_value_composition.schema.yaml:1267`, `min_items` :1257 | invariants | `l9.projection/strategic-planner-value@1` `projection_profiles.yaml:2692` (12); `l9.compose/strategic-planner-value@1` `composition_profiles.yaml:237` | equal | SELECTION-MEMBERSHIP |
| `strategic_planner_value_projection.schema.yaml:1265` enum (4), `min_items: 4` :1249 | `strategic_planner_value_composition.schema.yaml:1309`, `min_items` :1293 | contracts | `l9.projection/strategic-planner-value@1` `projection_profiles.yaml:2706` (4); `l9.compose/strategic-planner-value@1` `composition_profiles.yaml:237` | equal | SELECTION-MEMBERSHIP |
| `strategic_planning_context_projection.schema.yaml:85` enum (10), `min_items: 10` :74 | `strategic_planning_context_composition.schema.yaml:100`, `min_items` :89 | invariants | `l9.projection/strategic-planning-context@1` `projection_profiles.yaml:2386` (10); `l9.compose/strategic-planning-context@1` `composition_profiles.yaml:181` | equal, order differs | SELECTION-MEMBERSHIP |
| `strategic_planning_context_projection.schema.yaml:123` enum (3), `min_items: 3` :106 | `strategic_planning_context_composition.schema.yaml:143`, `min_items` :126 | contracts | `l9.projection/strategic-planning-context@1` `projection_profiles.yaml:2398` (3); `l9.compose/strategic-planning-context@1` `composition_profiles.yaml:181` | equal | SELECTION-MEMBERSHIP |
| `work_state_continuity_projection.schema.yaml:73` enum (10), `min_items: 10` :62 | `work_state_continuity_composition.schema.yaml:85`, `min_items` :74 | invariants | `l9.projection/work-state-continuity@1` `projection_profiles.yaml:2341` (10); `l9.compose/work-state-continuity@1` `composition_profiles.yaml:167` | equal, order differs | SELECTION-MEMBERSHIP |
| `work_state_continuity_projection.schema.yaml:111` enum (4), `min_items: 4` :94 | `work_state_continuity_composition.schema.yaml:128`, `min_items` :111 | contracts | `l9.projection/work-state-continuity@1` `projection_profiles.yaml:2353` (4); `l9.compose/work-state-continuity@1` `composition_profiles.yaml:167` | equal, order differs | SELECTION-MEMBERSHIP |

The governing profiles start at: `architecture-break-test@1` `projection_profiles.yaml:2250`,
`authority-resolution@1` :2134, `evidence-assessment@1` :2176, `globalization-assessment@1` :2296,
`hard-constraint-context@1` :2617, `identity-assurance@1` :2539, `semantic-change-context@1` :2214,
`strategic-planner-interaction@1` :2724, `strategic-metacognition@1` :2484,
`strategic-planner-value@1` :2652, `strategic-planning-context@1` :2380, `work-state-continuity@1` :2336.

Successor coverage: `identity-assurance`, `strategic-metacognition` and `strategic-planning-context` have
`@2` profiles (`projection_profiles.yaml:2759`, :2953, :2842) with unpinned schemas. The other nine have none.

### Record-content id pins (28): UNKNOWN

These pin an id as the *value of a field inside a selected record*, not the membership of a collection.
Selector equivalence proves that the payload equals the source, so each pin restates canonical content.
The evidence does not decide whether any of them was meant as a normative guard. The derivation method of
the first group (observation) points to SELECTION-MEMBERSHIP-like duplication. RC-017's treatment of an
out-of-selection citation as a dangling reference (`scripts/validate-semantics.py:3204-3227`) points to
a NORMATIVE reference-closure reading for the second group.

| Pin(s) | What is pinned | Class |
|---|---|---|
| `strategic_metacognition_projection.schema.yaml:188`, :273; `strategic_metacognition_composition.schema.yaml:211`, :295; `strategic_planning_context_projection.schema.yaml:201`, :513; `strategic_planning_context_composition.schema.yaml:227`, :539 | `const` `invariant_ref` in `authority_model.strategic_cognition_authority` and `strategic_cognition_model.authority_separation` | UNKNOWN |
| `evidence_assessment_projection.schema.yaml:418`; `evidence_assessment_composition.schema.yaml:438` | `const` contract id in `receipts.admission.result_semantics_source` | UNKNOWN |
| `identity_assurance_projection.schema.yaml:639`, :651; `identity_assurance_composition.schema.yaml:707`, :929 | `const` contract id in `downstream_obligations.resolve_*_from_runtime_evidence_under` | UNKNOWN |
| `strategic_planner_value_projection.schema.yaml:56`, :833, :880, :927, :974, :1021, :1070; `strategic_planner_value_composition.schema.yaml:85`, :862, :909, :956, :1003, :1050, :1099 | `enum` of 12 invariant ids on `strategic_value_model.governed_by.invariants` and on `governing_invariants` of `L9-SV-015` to `L9-SV-020`. The 12 values equal the profile's 12 selected invariants as a set. The pin therefore states "references stay inside the selection" by enumerating the selection. | UNKNOWN (SELECTION-MEMBERSHIP by enumeration, NORMATIVE as reference closure) |

### Not pinned (STRUCTURAL only)

`auditor_execution_projection.schema.yaml:21-55`, `coding_agent_execution_projection.schema.yaml` and every
`l9.schema-candidate-synthesis` / `source-class-dispatch` schema (26 files, including all `domain_*` and `_v2`
files) type `id` as `string` and require identity fields only. `pr_audit_projection.schema.yaml:57` and :72 carry
`min_items: 1` against selections of 24 and 16, which is non-emptiness, not selection size: STRUCTURAL.

---

## F0-2 Auditor admission change surface

Subject: `L9-AUDIT-001` + `l9.contract/independent-audit@1` + `l9.projection/auditor-execution@1`
(ADR-043, v3.46.0), merged as #299 (`acbd296`). That PR also carried the unrelated
`contracts-conformance@2` pair (commits `7ef057e`, `62fb45c`, `fe9e2a4`). Those are excluded here.

| File | Record / hunk | Commit | Derivable from the selected contracts' `source_invariants`? |
|---|---|---|---|
| `semantics/invariants.yaml:359` | new record `L9-AUDIT-001` | `f3bd184` | No. Authored law. |
| `semantics/contracts.yaml:1454` | new record `independent-audit@1` (`source_invariants` at :1470); amended by `0070984` (+2 requires, +1 guarantee, +2 forbidden) | `f3bd184`, `0070984` | No. Authored law. |
| `semantics/contracts.yaml:12-17` | `derivation.source_digest_sha256`, `source_invariant_count` 44→45 | `f3bd184` | Not from references. Mechanically derivable from `invariants.yaml` bytes. |
| `semantics/capabilities.yaml`, `semantics/lifecycle.yaml`, `semantics/receipt_catalog.yaml` | `derivation.source_artifacts[*].sha256` / `item_count` cascade (twice) | `f3bd184`, `0070984` | Not from references. Mechanically derivable (digest cascade). |
| `semantics/projection_profiles.yaml:1570-1594` | 23 exact-id invariant selectors | `f3bd184` | **21 of 23: yes.** The closure of the 14 selected contracts is exactly 21 invariants, all selected. `L9-INTEGRATION-001` (:1592) is cited by no contract at all. `L9-SCOPE-001` (:1594) is cited only by `semantic-ownership@1` (`contracts.yaml:73`), which the profile does not select. Both are explicit roots. |
| `semantics/projection_profiles.yaml:1595-1610` | 14 exact-id contract selectors | `f3bd184` | No. These are the roots. |
| `semantics/projection_profiles.yaml:1611-1616` | 4 `authority_model` section selectors | `f3bd184` | No. |
| `semantics/auditor_execution_projection.schema.yaml:1-55` | new payload schema, no id pin | `f3bd184` | Nothing to derive: shape only. |
| `semantics/generic_compiler_manifest.yaml` | +1 `requires.artifact_schemas` entry | `f3bd184` | No (registration). |
| `semantics/composition_profiles.yaml` | none: ADR-043 D2, "no composition at @1" (`docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md:41`) | — | n/a |
| `scripts/validate-semantics.py:10218-10229` | `AUDITOR_INVARIANT_IDS` (the same 23 ids as `CODING_INVARIANT_IDS` :9545-9565 + 4) and `AUDITOR_CONTRACT_IDS` | `ef259c8` | Invariant tuple: 21 of 23 yes, as above. Contract tuple: no. |
| `scripts/validate-semantics.py:10236-10238` | `AUDITOR_PROFILE_DIGEST` canonical-JSON pin | `ef259c8` | Mechanically derivable from the profile entry. |
| `scripts/validate-semantics.py:10462-10485` | RC-037 closure loop (selected contract cites unselected invariant → fail) | `ef259c8` | This *is* the closure, hand-coded for one profile. |
| `docs/semantic-foundation/v3.46.0/*`, ADR-043, `docs/candidates/auditor-execution-v1/*` | release record, counts pinned by RC-037-REC (`validate-semantics.py:11009-11057`) | several | No. Evidence. |

Mechanical basis: the closure was computed over `contracts.yaml` at the authority revision. For
`coding-agent-execution@1` (`projection_profiles.yaml:1495`) the 19 invariants equal the closure of
its 10 contracts exactly, so the auditor's predecessor needed no explicit invariant root at all.

---

## F0-3 Closure grounding

### References that exist

- `semantics/contracts.yaml`: field `source_invariants` on **32 of 32** contracts (first at :37, last at
  :1470). That is **186** references to **34** distinct invariants, all of which resolve in
  `invariants.yaml` (45 records). 11 invariants govern no contract: `INV-VALIDATION-MONOTONICITY`,
  `L9-AUTONOMY-001..003`, `L9-INTEGRATION-001`, `L9-SIGNAL-001..004`, `L9-SVQ-001`, `L9-SVQ-002`.
- `governed_by.invariants` / `governed_by.contracts` appear in 19 non-schema ledgers (for example
  `semantics/domain_consumer_bindings.yaml:11-22`). RC-027 resolves them
  (`scripts/validate-semantics.py:9236-9330`, `_rc027_governed_by` :9318).

### What the models express

- `semantics/selector_model.yaml:11-25` defines seven operations: `root`, `field`, `nested_field`, `all_items`,
  `item_field`, `equality_filter`, `membership_filter`. None follows a reference from one ledger into another.
  Its rules (:26-31) require determinism and non-execution. **No closure is expressible in a selector.**
- `semantics/semantic_dependency_model.yaml:11-162` is artifact-granular (`requirement_closure.depends_on: [invariants, contracts, …]`
  at :64-75). Invalidation is unbounded and transitive: `Affected(change) = TransitiveDependents(changed_semantics)` (:170).
  **It expresses no record-level closure from selected contracts to their governing invariants.**
- Closure exists only as validator code, per profile: RC-017 `_rc017_cited_invariants`
  (`scripts/validate-semantics.py:3204-3227`, operating-plane profile), RC-028 `_rc028_closure` (:9873),
  and RC-037 (:10462-10485). Each is a copy bound to one profile id.

### Observed closure state of every profile whose payload carries contract `source_invariants`

The closure is the union of `source_invariants` over the profile's selected contracts, whatever the
selector form (exact id, scope filter or whole collection). The first two rows of an earlier draft
covered exact-id contract selectors only; the not-closed and no-invariants conclusions below hold for every
selector form.

| Relation | Profiles |
|---|---|
| invariant selection **=** closure | `coding-agent-execution@1`, `pr-audit@1`, `authority-resolution@1`, `evidence-assessment@1`, `architecture-break-test@1`, `globalization-assessment@1`, `work-state-continuity@1`, `identity-assurance@1`, `identity-assurance@2`, `hard-constraint-context@1`, `strategic-planner-interaction@1`; and, through a whole `$.contracts` selection, `contracts-conformance@2` |
| selection **⊋** closure (extra explicit roots) | `auditor-execution@1` (+2), `semantic-change-context@1` (+`L9-COMPAT-001`), `strategic-planning-context@1/@2` (+`L9-STRATEGY-001`, `L9-UNKNOWN-001`), `strategic-metacognition@1/@2` (+`L9-STRATEGY-001`), `strategic-value@1` (+3), `governance@1` (+5), `evidence-provenance@1` (+4), `capabilities-dependencies@1` (+2), `identity-attribution@1` (+5), `technical-coordination@1` (+8) |
| closure **⊄** selection (**not closed**) | `strategic-planner-value@1` (`projection_profiles.yaml:2652`), missing `L9-DERIVED-001`: it selects `l9.contract/projection@1`, which cites `L9-DERIVED-001`, but it does not select `L9-DERIVED-001`. `contracts-conformance@1` (:3284), missing `L9-AUDIT-001`: it selects the whole `$.contracts` collection, which includes `l9.contract/independent-audit@1` (`source_invariants` at `contracts.yaml:1470` cites `L9-AUDIT-001`), and its 33 exact invariant selectors omit `L9-AUDIT-001`. Each payload carries a citation it does not resolve. This is the condition RC-017 fails for the operating plane. Its admitted `@2` successor (:3463) adds `L9-AUDIT-001` and is closed (ADR-043 D6; see the first row). |
| selects contracts but no invariants | `stage-ports@1` (:960, whole `$.contracts`), `stage-product-topology@1/@2`, `stage-semantic-resolution@1/@2`, `stage-product-manifest@1` |

Also a superset, but by whole-collection or scope selection rather than explicit roots: `stage-requirement-resolution@1`
(:1256; one exact contract, but the whole `$.invariants` collection, :1279-1280), `stage-laws@1` (:802),
`stage-global-baseline@1` (:718), `stage-project-contracts@1` (:761), `cursor-governance-operating-plane@1` (:443) and
`@2` (:511), and `architecture-intelligence@1` (:1626). They select every invariant, or every global one, so
their closure holds without naming it.

Consequences: (a) closure is the dominant intent, since 11 exact-id profiles (and `contracts-conformance@2`) are
exactly closed; (b) explicit
invariant roots are real, since 12 profiles carry them; (c) the stage profiles show that "no invariants"
is also a valid choice. So closure must be **opt-in per successor profile**, never retrofitted, because
it would change the membership of `strategic-planner-value@1`, `contracts-conformance@1` and the stage profiles.

### Smallest successor shape

One bounded operation, defined once, used by successor profiles that opt in:

- **Roots:** every contract the profile's `contracts` source selects, in any selector form, plus any explicit
  invariant selectors it keeps (for example `L9-INTEGRATION-001` for an auditor successor).
- **One hop:** add every invariant named in `source_invariants` of a selected root contract. Nothing
  else: no transitive walk through invariants, no `governed_by` traversal, no cross-ledger recursion.
  An unresolvable reference fails closed (L9-UNKNOWN-001); it is not dropped.
- **Ownership:** the operation lives in a successor of `l9.selector-model/global@1` (`semantics/selector_model.yaml`),
  as one named operation alongside the seven. Using it is a successor projection profile's choice.
- **Reuse:** the closure loop already written three times (RC-017, RC-028, RC-037) becomes the single
  check for that operation; RC-027's reference resolution supplies the fail-closed lookup.

---

## F0-4 Pattern representation census

Ledger: `semantics/architecture_patterns.yaml` (24 patterns, `patterns:` at :56).

### Already resolved

- **Edge `to` string versus list** in `l9.pattern/reference-model-conformance@1`: split into two scalar edges
  by ADR-028 Option A (`docs/adr/ADR-028-single-kind-architecture-pattern-fields.md:11`, :37), released in
  v3.31.0 (`docs/semantic-foundation/v3.31.0/README.md:17`). Today every edge in the ledger is
  `{from: scalar, relation: scalar, to: scalar}` (for example :230-235).
- **`lifecycle` list versus object**: normalized to `lifecycle.stages` by the same ADR (:38). See :368-373.
- ADR-028's own open finding still stands: "No release check pins that a pattern field has one kind
  across patterns" (:44).

### Remaining shape splits

| # | Locations | Shapes | Class | Evidence |
|---|---|---|---|---|
| 1 | `common_examples`: :94 (`semantic-core-provider-adapter@1`), :518 (`federated-authority-graphs@1`). `examples`: :318, :340, :441, :458, :580 | two keys, both `string_list` of illustrative cases | **ACCIDENTAL** | Same content kind under two names. The `architect_agent` and `human_architecture_doc` views include only `common_examples` (:802-809, :817-823). `gar-architecture-observer@1` selects only `$.patterns[*].common_examples` (`projection_profiles.yaml:160`), so the 5 patterns' `examples` never reach `l9-global-architect` through that profile. |
| 2 | `structure.layers` at :329-331 (`global-plus-domain-layering@1`) versus top-level `layers` at :544-548 (`capability-owner-admission-projection@1`) | the same ordered `string_list` of layer names at two paths | **ACCIDENTAL** | Same kind and meaning, different nesting. Any `$.patterns[*].structure` selection (for example `stage-ports@1`, `projection_profiles.yaml:960`) sees one and misses the other. |
| 3 | `required_metadata` :310-314 (`canonical-source-derived-projections@1`) versus `required_components` :615-621 (`proof-carrying-stage-state@1`) | two `string_list` keys naming the coordinates an artifact must bind (digests, profile identity, provenance) | **UNKNOWN** | The contents overlap in kind (digest and profile coordinates) but not in members. The ledger does not say whether "metadata" and "components" are one relationship. |
| 4 | single-key `{expression: …}` objects under seven names: `invariant` (:415, :453, :531), `composition.expression` (:332, :678), `validity` (:572), `admission_rule` (:375), `solver_selection` (:650), `runtime_identity` (:159), `lifecycle.expression` (:157), and `formula.<name>.expression` (:589-600, :630-632) | constraint expressions wrapped under a role name | **SEMANTIC** (the role names differ in meaning) with one **ACCIDENTAL** collision | The role names carry meaning, so they are not normalized. The collision: `composition` is `{expression}` in two patterns (:332, :678) but a binding `{profile_ref, output_authority_class, …}` in `federated-authority-graphs@1` (:488-492). One key name holds two relationships. |
| 5 | `structure.edges` (7 patterns) versus `relations` (:549-555, an implication map) versus `canonical_roles` (:348-354, a role→owner map) | three ways to state relationships | **SEMANTIC** | Graph edges, non-implication facts and ownership assignments are different relationships. |
| 6 | `workflow` (:633, :691) versus `lifecycle.stages` (:368-373) | ordered `string_list` | **SEMANTIC** | Steps versus states. |
| 7 | `atomic_unit` (:410-414) versus `structure.nodes` | `string_list` | **SEMANTIC** | Atomic commit set versus participating components. |

A data–rule mismatch that is not a shape split, recorded because it bears on F3:
`ARCH-PATTERN-004` (:844) and `ARCH-PATTERN-006` (:848) require every pattern to declare `preconditions`
and `forbidden`. Only 9 and 11 of 24 do. `scripts/validate-semantics.py` contains no `ARCH-PATTERN`
check, so neither rule is enforced.

### Candidate grammars

`docs/candidates/schema-grammar-architecture-intelligence/grammars/architecture_patterns.yaml` types every
variant above side by side: `structure.layers` :63 and top-level `layers` :157, `common_examples` :73
and `examples` :93, and `composition` with both `expression` and `profile_ref` fields at :95-108. Its README
says that layer is "Scaffolded from the pinned source bytes … Carries no normative constraint"
(`docs/candidates/schema-grammar-architecture-intelligence/README.md`, "Two layers per grammar"). The grammars
**describe** the splits; they **resolve none**. The `schema-grammar-domain-architecture` grammar
(`docs/candidates/schema-grammar-domain-architecture/grammars/architecture_patterns.yaml`) is scaffolded the same way.

---

## F0-5 Pattern consumer map (.github only)

### Inline views, `architecture_patterns.yaml:779-836`

The views have no id, no consumer field and no version. A repository-wide search of `semantics/` for each
view name finds a reference outside the ledger for one name only, `impact_analysis`: the vocabulary term at
`vocabulary.yaml:775`, the selector `$.terms.impact_analysis` in `pr-audit@1` (`projection_profiles.yaml:2024`), and the
`pr_audit_projection` and `pr_audit_composition` payload schemas. All of those are the same-named vocabulary term,
not a consumer of the inline view, so no view has a consumer. Only `architecture-intelligence@1` selects
`$.projection_profiles` as data (`projection_profiles.yaml:1626`), and that is a predecessor profile of
`l9.domain-consumer-binding/gar@1` (`domain_consumer_bindings.yaml:110-112`). The domain profile that
replaces it, `architecture@1` (`projection_profiles.yaml:3013`), does not select `$.projection_profiles`.

| View | Declared consumer binding in .github | Nearest registered profile with the same selection (not a binding of the view) |
|---|---|---|
| `architecture_stage` :780 | none | `stage-architecture@1` `projection_profiles.yaml:904` (same fields plus `architecture_synthesis`) |
| `semantic_compiler` :792 | none | `semantic-compiler-core@1` :234 (consumer `l9-semantic-compiler`) |
| `architect_agent` :802 | none | `gar-architecture-observer@1` :160 (consumer `l9-global-architect`; predecessor in `gar@1`) |
| `code_compilation` :810 | none | none. Its fields `required_structure`, `required_ports`, `provider_binding_requirements` and `required_conformance` exist in no pattern; `selected_pattern_refs` is a synthesis output. UNKNOWN source. |
| `human_architecture_doc` :817 | none | none |
| `conformance` :824 | none | none (no conformance-stage profile selects `architecture_patterns`) |
| `impact_analysis` :831 | none | none. Its field `dependencies` exists in no pattern. |

All seven views name `pattern_id`; the record field is `id`. `composition_rules` in three views is a
top-level section, not a pattern field.

### `architecture_synthesis.output`, :773-778

| Output | Producer declared | Consumers declared |
|---|---|---|
| `architecture_ir` | stage `architecture` `compilation_profiles.yaml:195`, produces at :211; mirrored in `vocabulary.yaml:1827` (`semantic_build_stages` :1654) | stages `ports` (:219), `conformance` (:267), `product_manifest` (:297); `ir_catalog.yaml:44`; `solver_catalog.yaml:74`; `projection_profiles.yaml:954` |
| `selected_pattern_refs` | stage `architecture` `compilation_profiles.yaml:212`; `vocabulary.yaml:1828` | stage `conformance` `compilation_profiles.yaml:268`; `vocabulary.yaml:1880` |
| `rejected_pattern_refs` | none | none |
| `unresolved_pattern_gaps` | none | none |
| `architecture_validation_requirements` | none | none |

None of the five is named in `domain_consumer_bindings.yaml`. Cross-repository consumption is UNKNOWN here
and belongs to other lanes.

---

## F0-6 Foundation successors required

Only successors the evidence above makes necessary. Each is a candidate for the operator to admit. None
amends an admitted artifact.

1. **Bounded reference-closure operation** (feeds F1). Owner: a successor of `l9.selector-model/global@1`
   (`semantics/selector_model.yaml`). Necessity: F0-3. Closure is the intent of 11 exact-id profiles and
   `contracts-conformance@2`, is inexpressible in the selector language, and is enforced by three profile-bound
   copies of one loop. Two admitted profiles violate it: `strategic-planner-value@1` {`L9-DERIVED-001`}, which no
   check detects, and `contracts-conformance@1` {`L9-AUDIT-001`}, whose gap ADR-043 D6 resolved by the admitted
   `contracts-conformance@2`. The operation's roots are every contract the `contracts` source selects, in any form. Reuses: the RC-017/RC-028/RC-037
   closure loop as its single check, and RC-027 reference resolution for fail-closed lookup.
2. **Closure-using successor profiles** (feeds F1). Owner: `semantics/projection_profiles.yaml`, as new
   `@n+1` entries only. First candidates by evidence: `auditor-execution@2` (roots: 14 contracts plus
   `L9-INTEGRATION-001`, `L9-SCOPE-001`; 21 invariants derived) and `strategic-planner-value@2` (closes the
   `L9-DERIVED-001` gap). `contracts-conformance@1` needs no new successor: its admitted `@2` (:3463) is already
   closed (selection = closure). Reuses: the successor pattern of `identity-assurance@2` (:2759) and the
   `l9-projection-admission` subject-closure tooling.
3. **Unpinned payload schemas for the nine pinned `@1` pairs without a successor** (feeds F2). The pairs are
   architecture-break-test, authority-resolution, evidence-assessment, globalization-assessment,
   hard-constraint-context, semantic-change-context, strategic-planner-interaction, strategic-planner-value
   and work-state-continuity. Owner: new `semantics/*_v2.schema.yaml` files governed by the successor
   profiles. Scope: SELECTION-MEMBERSHIP pins only (the 48 above). The 28 UNKNOWN record-content pins
   need an owner decision first. Reuses: `l9.payload-validation/source-class-dispatch@1` and the compiler
   rendering already used for the `_v2` schemas (ADR-043 D7).
4. **Pattern representation normalization** (feeds F3). Owner: `semantics/architecture_patterns.yaml`, by the
   ADR-028 route (representation-only change, or `@2` where the owner judges it material). Scope: splits 1
   and 2, and the `composition` key collision in split 4. Split 3 waits on an owner decision. Reuses: ADR-028
   Option A and the existing candidate grammars as the closed-grammar check.

Not proposed, because the evidence does not require it: any change to the inline pattern views (no binding
consumes them; whether to retire or bind them is a CTO and consumer question, outside the Foundation), and
any consumer inventory in .github.
