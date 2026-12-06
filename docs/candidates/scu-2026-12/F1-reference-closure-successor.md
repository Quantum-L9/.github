# F1 — Bounded selector reference-closure successor candidate

Campaign `scu-2026-12`, lane F1. Candidate only: `canonical: false`, admission not granted. Nothing under
`semantics/`, `scripts/`, `generated/**`, workflows or any admitted release record is edited by this lane. Every
`file:line` is at `main` `7ed3ac561c24443b4d687511beab8be940ef527f` unless it names another commit.

| File | Role |
|---|---|
| [F1-selector-model-successor.candidate.yaml](F1-selector-model-successor.candidate.yaml) | `l9.selector-model/global@2`: the seven operations verbatim plus `reference_closure` (F1-1) |
| [F1-successor-profiles.candidate.yaml](F1-successor-profiles.candidate.yaml) | `auditor-execution@2`, `strategic-planner-value@2`, `l9.compose/strategic-planner-value@2` (F1-3) |
| this file | Evidence F1-1 to F1-7 |

## F1-1 — The operation

Final names, which the compiler P2 lane binds to:

| Name | Value |
|---|---|
| Operation id | `reference_closure` |
| Opt-in field | `sources.invariants.selectors` of a successor projection profile |
| Opt-in value | `$.invariants[?(@.id in $sources.contracts[*].source_invariants)]` (exactly this string) |

The record is modelled on `membership_filter` (`semantics/selector_model.yaml:24-25`). It has the same shape as
the seven existing operations (`:11-25`): one key, `syntax`.

```yaml
reference_closure:
  syntax: '$.items[?(@.field in $sources.source[*].reference_field)]'
```

The successor document `l9.selector-model/global@2` (language `l9.selector` version 2) copies the seven
operations and the five rules (`:26-31`) verbatim. It adds the record above and four boolean rules in the existing
`rules` shape.

Semantics:

- **Roots:** every contract record that the same profile's `contracts` source selects, in any selector form
  (F1-2).
- **One hop:** the result is every invariant whose `id` is in `source_invariants` of a root. Nothing is walked
  transitively, `governed_by` is never traversed, and an invariant never makes a contract a root.
- **Fail closed:** a non-string entry, or an entry naming no record in `invariants.yaml`, makes the selector
  unresolvable. The projection fails under L9-UNKNOWN-001; the entry is never dropped and the result is never
  partial. A profile that uses the selector but has no `contracts` source is invalid.
- **Scope bound:** every invariant the closure admits must have scope `global` and owner `Quantum-L9/.github`.
  A closure that would admit any other invariant fails under L9-UNKNOWN-001; it is never admitted silently and
  never dropped (F1-8).
- **Union and order:** the closure result unions with the profile's other `invariants` selectors as one set, and
  is emitted in `invariants.yaml` ledger order, as `equality_filter` matches are.
- **Bounded grammar:** version 2 admits exactly one reference triple: `contracts.source_invariants` →
  `invariants.id`. Any other triple stays outside the grammar.

The current model cannot express this. All seven operations read one ledger, and none follows a reference into
another (F0-3).

## F1-2 — Roots and the closure state of every contract-selecting profile

**Root rule (corrected).** A profile's roots are the contracts its `contracts` source selects, under every form
in use at `7ed3ac5`. Counts are over the 41 profiles that select contracts.

| Form | Example | Selectors |
|---|---|---|
| exact id | `$.contracts[?(@.id=="…")]` | 118 |
| whole collection | `$.contracts`, `$.contracts[*]`, `$.contracts[*].<field>` | 5, 1, and 4–5 per field |
| scope filter | `$.contracts[?(@.scope=="…")]` | 2 |

The rule F0-3 used counted only exact id. That is the defect compiler audit F114-1 found.

**Closure state.** A profile is closed when its invariant selection contains the union of `source_invariants`
over its roots. All 41 profiles, at `semantics/projection_profiles.yaml:<line>`:

| Profile | Line | Contract roots (form) | Invariant selection (form) | Closure state |
|---|---|---|---|---|
| `gar-architecture-observer@1` | :160 | 32 (whole) | 45 (whole) | closed |
| `conformance-system@1` | :373 | 32 (whole) | 45 (whole) | closed |
| `cursor-governance-operating-plane@1` | :443 | 32 (whole) | 44 (scope filter) | closed |
| `cursor-governance-operating-plane@2` | :511 | 32 (whole) | 44 (scope filter) | closed |
| `stage-global-baseline@1` | :718 | 32 (scope filter) | 44 (scope filter) | closed |
| `stage-project-contracts@1` | :761 | 32 (scope filter) | 44 (scope filter) | closed |
| `stage-laws@1` | :802 | 32 (whole) | 45 (whole) | closed |
| `stage-ports@1` | :960 | 32 (whole) | 0 (none) | no invariant source (closure not applicable) |
| `stage-product-topology@1` | :1171 | 2 (exact id) | 0 (none) | no invariant source (closure not applicable) |
| `stage-product-topology@2` | :1212 | 2 (exact id) | 0 (none) | no invariant source (closure not applicable) |
| `stage-requirement-resolution@1` | :1256 | 1 (exact id) | 45 (whole) | closed |
| `stage-semantic-resolution@1` | :1287 | 1 (exact id) | 0 (none) | no invariant source (closure not applicable) |
| `stage-semantic-resolution@2` | :1332 | 1 (exact id) | 0 (none) | no invariant source (closure not applicable) |
| `stage-product-manifest@1` | :1379 | 1 (exact id) | 0 (none) | no invariant source (closure not applicable) |
| `coding-agent-execution@1` | :1495 | 10 (exact id) | 19 (exact id) | closed |
| `auditor-execution@1` | :1555 | 14 (exact id) | 23 (exact id) | closed |
| `architecture-intelligence@1` | :1626 | 32 (whole) | 45 (whole) | closed |
| `pr-audit@1` | :1987 | 16 (exact id) | 24 (exact id) | closed |
| `authority-resolution@1` | :2134 | 4 (exact id) | 12 (exact id) | closed |
| `evidence-assessment@1` | :2176 | 4 (exact id) | 9 (exact id) | closed |
| `semantic-change-context@1` | :2214 | 4 (exact id) | 8 (exact id) | closed |
| `architecture-break-test@1` | :2250 | 4 (exact id) | 11 (exact id) | closed |
| `globalization-assessment@1` | :2296 | 3 (exact id) | 9 (exact id) | closed |
| `work-state-continuity@1` | :2336 | 4 (exact id) | 10 (exact id) | closed |
| `strategic-planning-context@1` | :2380 | 3 (exact id) | 10 (exact id) | closed |
| `strategic-metacognition@1` | :2484 | 3 (exact id) | 9 (exact id) | closed |
| `identity-assurance@1` | :2539 | 4 (exact id) | 12 (exact id) | closed |
| `hard-constraint-context@1` | :2617 | 3 (exact id) | 7 (exact id) | closed |
| `strategic-planner-value@1` | :2652 | 4 (exact id) | 12 (exact id) | **NOT CLOSED**: misses `L9-DERIVED-001` (via `projection@1`); no successor |
| `strategic-planner-interaction@1` | :2724 | 1 (exact id) | 6 (exact id) | closed |
| `identity-assurance@2` | :2759 | 4 (exact id) | 12 (exact id) | closed |
| `strategic-planning-context@2` | :2842 | 3 (exact id) | 10 (exact id) | closed |
| `strategic-metacognition@2` | :2953 | 3 (exact id) | 9 (exact id) | closed |
| `strategic-value@1` | :3077 | 1 (exact id) | 15 (exact id) | closed |
| `governance@1` | :3184 | 4 (exact id) | 15 (exact id) | closed |
| `evidence-provenance@1` | :3233 | 5 (exact id) | 13 (exact id) | closed |
| `contracts-conformance@1` | :3284 | 32 (whole) | 33 (exact id) | **NOT CLOSED**: misses `L9-AUDIT-001` (via `$.contracts` → `independent-audit@1`); closed by `contracts-conformance@2` :3463 |
| `capabilities-dependencies@1` | :3356 | 2 (exact id) | 8 (exact id) | closed |
| `identity-attribution@1` | :3408 | 2 (exact id) | 13 (exact id) | closed |
| `contracts-conformance@2` | :3463 | 32 (whole) | 34 (exact id) | closed |
| `technical-coordination@1` | :3537 | 5 (exact id) | 22 (exact id) | closed |

Summary:

- **Two admitted profiles are not closed.**
  - `strategic-planner-value@1` (:2652) selects `l9.contract/projection@1` (`contracts.yaml:458`), which cites
    `L9-DERIVED-001` (`:467`).
  - `contracts-conformance@1` (:3284) selects all of `$.contracts`. That includes
    `l9.contract/independent-audit@1` (`contracts.yaml:1454`), which cites `L9-AUDIT-001` (`:1471`), so the
    profile misses `L9-AUDIT-001`. The exact-id rule cannot see this.
- **`contracts-conformance@2` already resolves the gap.** It is `@1` plus `$.invariants[?(@.id=="L9-AUDIT-001")]`
  (:3463, `successor_of` :3534), admitted in v3.46.0 by ADR-043 D6
  (`docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md:53`). ADR-043 recorded closure by
  selection as "option C, a known follow-up"; F1 is that follow-up. No `contracts-conformance@3` is proposed.
- **Six stage profiles select contracts but no invariants:** `stage-ports@1`, `stage-product-topology@1/@2`,
  `stage-semantic-resolution@1/@2` and `stage-product-manifest@1`. Closure is not defined for them, because
  nothing is selected to close into. Whether their payloads should carry the invariants their contracts cite is
  open decision F1-D3. No successor is proposed for them.
- Every whole-collection and scope-filter profile other than `contracts-conformance@1` is closed. Each selects
  `$.invariants` whole (45), or the matching scope filter (44), or, for the two operating-plane profiles, an
  invariant set RC-017 already keeps closed.
- All 41 are admitted at v3.47.0 or earlier: v3.48.0, still a candidate, changes no profile
  (`docs/semantic-foundation/v3.48.0/README.md:5`).

## F1-3 — Successor profiles

The pattern is `l9.projection/identity-assurance@2` (`projection_profiles.yaml:2759-2841`): the `@1` entry copied
field for field, the output schema bumped to `/v2`, `successor_of: …@1`, and
`payload_validation: {protocol: l9.payload-validation/source-class-dispatch@1}`. The composition follows
`l9.compose/contracts-conformance@2` (`composition_profiles.yaml:463-479`).

In each `@2`, `invariants.selectors` becomes the explicit roots the closure does not derive, followed by the
closure selector. Every other source, selector list and `forbidden` entry is identical to `@1`.

| Successor | Contracts (unchanged) | Explicit roots kept | Closure derives | Derived set | `@1` explicit set | Added = missing in `@1` |
|---|---|---|---|---|---|---|
| `auditor-execution@2` (of :1555) | 14, exact id | `L9-INTEGRATION-001`, `L9-SCOPE-001` | 21 | 23 | 23 | none |
| `strategic-planner-value@2` (of :2652) | 4, exact id | none | 13 | 13 | 12 | `L9-DERIVED-001` |
| `l9.compose/strategic-planner-value@2` (of `composition_profiles.yaml:237`) | n/a | n/a | n/a | n/a | n/a | composes `@2`, output `/v2` |

The derived sets were computed with a reference evaluator of the operation over the live ledgers (F1-6, check 1).
`auditor-execution@2` changes one purpose sentence: "The profile selects admitted records by exact id." would be
false under closure, so it names the closure instead. `strategic-planner-value@2` keeps its purpose.

No other successor is needed:

- `contracts-conformance@1` is closed by `@2`;
- the six stage profiles have no invariant source;
- `coding-agent-execution@1` is closed and RC-028-guarded. A closure successor for it is optional and is not
  proposed.

Each successor still needs:

- its `/v2` payload schemas: `l9.projection.auditor-execution/v2`, `l9.projection.strategic-planner-value/v2` and
  `l9.composed-projection.strategic-planner-value/v2`. The compiler renders them; they are never hand-copied
  (ADR-043 D7). They are not authored here and are listed in the candidate.

## F1-4 — Check reuse

The same closure loop exists three times, each bound to one profile. A fourth function supplies the lookup.

| Check | Location (`scripts/validate-semantics.py`) | Roots | Selection checked |
|---|---|---|---|
| RC-017 | `_rc017_cited_invariants` :3204-3228 | every contract (whole collection) | cited invariants must be in the `scope=="global"` selection of the operating plane |
| RC-028 | `_rc028_closure` :9873-9901 | exact-id contracts of `coding-agent-execution@1` | every `source_invariants` entry selected; a non-string entry fails closed |
| RC-037 | closure loop in `_rc037_sources` :10442-10485 | exact-id contracts of `auditor-execution@1` | same as RC-028 |
| RC-027 | `_rc027_contract_citations` :9285-9315 | all contracts | every `source_invariants` entry is a declared invariant id: the fail-closed lookup |

They map onto one check for `reference_closure`. For a profile using the opt-in value:

1. Compute roots with the selector evaluator.
2. Resolve each `source_invariants` entry through the RC-027 lookup, failing under L9-UNKNOWN-001 on a miss,
   and on a resolved invariant whose scope is not `global` or whose owner is not `Quantum-L9/.github` (F1-8).
3. Assert that the profile's evaluated invariant selection equals the explicit selection ∪ the one-hop set.

RC-028 and RC-037 then reduce to "the profile is closed", i.e. this check applied to their profile. RC-017 is the
same check with whole-collection roots.

The successor extends `scripts/validate-semantics.py`:

- the selector evaluator `_rc034_nodes` (:15657-15703, grammar `DOMAIN_SELECTOR_FILTER` :15618-15620), so the new
  syntax resolves;
- a new RC for the operation, with negative cases in the RC-028-NEG/RC-037-NEG style;
- `DOMAIN_010_LATER_PROFILES` / `_COMPOSITIONS` (:15596-15605), naming the three new ids;
- RC-037 or a successor of it, because `_rc037_selection` requires exact-id invariant selectors (:10390-10399) and
  is bound to `@1`.

The admission skill keeps its own copy of the l9.selector/v1 grammar in
`.claude/skills/l9-projection-admission/scripts/check_admission_closure.py:389-412`, so it needs the same
extension.

**Finding:** with the candidate applied, no existing rule evaluates the `@2` profiles. RC-037 checks only `@1`
and RC-034 only domain profiles, so nothing rejects or checks them. The admission tool is what rejects them
(F1-6, check 4).

## F1-5 — Compatibility

Nothing admitted changes:

- `semantics/selector_model.yaml` and every `@1` profile and composition stay byte-identical;
- the admission tool reports `projection_profiles` and `composition_profiles` `changed: []`, with only the three
  ids `new` (F1-6, check 3);
- the candidate records `_rc034_digest` predecessor pins for the three `@1` entries:

| `@1` entry | Digest |
|---|---|
| `auditor-execution@1` | `67dc9b09…4937` |
| `strategic-planner-value@1` | `0ccf2184…14a5` |
| `l9.compose/strategic-planner-value@1` | `d2227cf3…fd14` |

The digest function reproduces the pinned `contracts-conformance@1` value `b94e40e8…d312`
(`scripts/validate-semantics.py:15610-15611`). The `auditor-execution@1` value equals the one Cursor-Governance
recorded independently (`docs/campaigns/12-01-26/CG_Governance_Friction_Campaign_v1/lanes/G28_CONTRACTS_CONFORMANCE_V2_REBIND.md:194`
at Cursor-Governance `2ff6c4a`).

Every consumer binding that pins an affected `@1` is unaffected:

| Pin | Where | Effect |
|---|---|---|
| `strategic-planner-value@1` | `domain_consumer_bindings.yaml:140` (binding `strategic-planner@1` :133); `strategic_planner_value_projection.schema.yaml:12`; `strategic_planner_value_composition.schema.yaml:12-13` | unaffected (`@1` bytes unchanged). Moving the binding to `@2` is a later binding successor, not this lane |
| `l9.compose/strategic-planner-value@1` | `composition_profiles.yaml:237`, the composition schema above | unaffected |
| `auditor-execution@1` | `auditor_execution_projection.schema.yaml:12`; Cursor-Governance `generated/governance/auditor_execution/bundle.lock.json:45` and the trusted-replay workflow `.github/workflows/l9-projection-bundle-trusted-replay.yml:85` | unaffected |
| `contracts-conformance@1` (not succeeded here) | `domain_consumer_bindings.yaml:88, :117, :150, :179, :214, :251, :275, :302` (all eight bindings) | unaffected. All eight still pin the unclosed `@1`, not the admitted `@2`; that is a rebind question (Cursor-Governance lane G28), outside F1 |
| `l9.selector-model/global@1` | 18 payload schemas (`ref`, `path: semantics/selector_model.yaml`, e.g. `identity_assurance_projection.schema.yaml`) plus `generic_compiler_manifest.yaml:63` and `compiler_contract.yaml:22` | unaffected if `@2` is a new file (F1-D1) |

## F1-6 — Validation

Every run applied the candidate to a scratch git repository built from a `git archive` of `7ed3ac5`, never to
this checkout. The application:

- adds `semantics/selector_model_v2.yaml`;
- appends the two projection profiles before `projection_engine_contract_ref`;
- appends the composition before `l9.compose/technical-coordination@1`;
- lists `selector_model_v2.yaml` after `selector_model.yaml` in `generic_compiler_manifest.yaml` and
  `compiler_contract.yaml`.

| # | Command | Tree | Result |
|---|---|---|---|
| 1 | reference evaluator of `reference_closure` (scratch script, not a repository validator) | live ledgers + candidate | derived sets as in F1-3. Negative cases: an undeclared id (`L9-NOPE-001`) and a non-string entry in `projection@1.source_invariants` each refuse under L9-UNKNOWN-001 |
| 2 | `python3 scripts/validate-semantics.py` | scratch, candidate applied | exit 1, 63 PASS. 10 FAIL: 7 SC-008 release-record pins (v3.48.0 `MANIFEST.md`/`HASHES.sha256` for the new file and the four changed ledgers), 2 RC-034 DOMAIN-010 (new non-domain ids not registered), the SC-010 summary |
| 2b | same, plus the three ids added to `DOMAIN_010_LATER_PROFILES`/`_COMPOSITIONS` in a separate scratch commit | scratch | exit 1, 65 PASS. Only the 7 SC-008 lines and the SC-010 summary remain. RC-028 and RC-037 PASS for the `@1` profiles, and RC-034 PASS |
| 3 | `discover_admission_subject.py --checkout <scratch> --base main --candidate <applied>` | scratch | exit 1, `status: fail`. Subject: 2 new projection profiles and 1 new composition, `changed: []` everywhere. Gaps: the three `/v2` schemas do not resolve. `selector_model_v2.yaml`, `compiler_contract.yaml` and `generic_compiler_manifest.yaml` are "changed outside the eight admission kinds; this skill cannot admit it" |
| 4 | `check_admission_closure.py --checkout <scratch> --subject <3> --require registered` | scratch | exit 1, verdict **INCOMPLETE**. Registration gaps: the closure selector "is outside the l9.selector/v1 grammar" for both `@2` profiles, and no registered schema declares the three `/v2` outputs. Unresolvable declarations: the four `required_provenance` entries the composition copies from `@1` (`composition_profiles.yaml:257`) have "no criterion in compiler 0.10.0" |
| 5 | `python3 scripts/validate-semantics.py` | this branch (candidate files under `docs/candidates/` only) | exit 0, 68 PASS, 0 FAIL. The candidate files do not affect the validator |

What this shows:

- Registration is blocked exactly where F1-4 says it must be extended: the selector grammar, in both the
  validator and the admission tool, and the admission skill's kinds. Admitting it also needs the `/v2` schemas
  from the compiler and a new release record (SC-008).
- The `required_provenance` finding is inherited from `l9.compose/strategic-planner-value@1`. Whether the tool
  reports the same for `@1` was NOT RUN.
- `verify_admission_evidence.py`: NOT RUN, because there is no release record or ADR to verify.

## F1-7 — Corrections to #310 (F0)

F1-2 shows these F0 statements are wrong. #310 is unchanged, as instructed: it is fixed only if its audit asks.

1. **F0-3, summary row and "Observed closure state" table.** "One admitted profile, `strategic-planner-value@1`,
   is not closed" is wrong: two are, the other being `contracts-conformance@1`, unclosed through `$.contracts`
   and closed by its admitted `@2`. The table was titled "by id" and covered exact-id profiles only.
2. **F0-3, "selects contracts but no invariants" row.** It lists `stage-requirement-resolution@1`, which selects
   `$.invariants` whole (`projection_profiles.yaml:1279-1280`) and is closed. It omits `stage-ports@1`
   (:960, `$.contracts` whole, no invariant source).
3. **F0-3, "Smallest successor shape", Roots bullet.** "The records the profile already selects by exact id" is
   the wrong root rule. Roots are every contract the `contracts` source selects, in any form (F1-2).
4. **F0-6 item 1.** "One admitted profile (`strategic-planner-value@1`) violates it undetected" inherits error 1.
   `contracts-conformance@1`'s gap was detected and resolved by ADR-043 D6.

F0-6 item 2's numbers (auditor roots 14 + 2, 21 derived) are correct. So is F0-3's claim that 11 exact-id
profiles are exactly closed: the corrected rule changes no exact-id result.

## F1-8 — Scope bound of the one hop (compiler audit F117-2)

Finding: `reference_closure` follows `contracts[*].source_invariants` one hop, which could reach an invariant
whose scope is not `global`; the compiler cites `INV-VALIDATION-MONOTONICITY`. The `@1` payload schemas refuse
such a record, because they pin `scope: global` and `owner: Quantum-L9/.github` on every invariant record (for
example `strategic_planner_value_projection.schema.yaml:1243-1246`, inside its `invariants` member). The
same pair of consts at :1272-1275 sits inside the `contracts` member and pins contract records, not invariant records. The `/v2` schemas
(`source-class-dispatch@1`) do not carry those consts.

Check at `7ed3ac5` (parsed with `yaml.safe_load`):

| Fact | Value |
|---|---|
| invariants with scope `global` and owner `Quantum-L9/.github` | 44 of 45 |
| the other invariant | `INV-VALIDATION-MONOTONICITY` (`invariants.yaml:218-222`), scope `semantic_foundation_release`, no `owner` |
| `source_invariants` entries naming a non-global invariant, across all 32 contracts | 0 of 186 |

No contract cites a non-global invariant, so the one hop cannot reach one today. That is recorded as an F1
invariant, with a fail-closed rule for the day it stops holding:

- **Invariant.** Every invariant the closure admits has scope `global` and owner `Quantum-L9/.github`.
- **Rule.** `reference_closure_target_outside_global_scope_or_owner_fails_closed_under_l9_unknown_001`
  (`F1-selector-model-successor.candidate.yaml`, rules and `semantics.scope_bound`). A contract that later adds a
  non-global invariant to `source_invariants` makes every profile whose closure reaches it unresolvable under
  L9-UNKNOWN-001, instead of admitting it unchecked into a `/v2` payload.
- **Check.** F1-4's single check gains one step after step 2: refuse any resolved invariant whose scope is not
  `global` or whose owner is not `Quantum-L9/.github`.

No admitted profile or derived set in F1-3 changes, because none of their closures reaches a non-global invariant.
Widening the bound later (for example to `semantic_foundation_release`) would be a new successor, not a change
to this one.

## Open decisions (operator)

- **F1-D1:** `l9.selector-model/global@2` as a new file `semantics/selector_model_v2.yaml` (proposed), or an
  in-place additive append to `selector_model.yaml` under a new release?
- **F1-D2:** in successor profiles, keep only the explicit roots the closure does not derive (proposed), or keep
  every `@1` explicit selector and add the closure? Both derive the same set; they differ only in how much of the
  closure stays hand-enumerated.
- **F1-D3:** should the six stage profiles with contracts but no invariant source carry the invariants their
  contracts cite?
- **F1-D4:** which RC number, and whether RC-028/RC-037 are re-expressed through the new check or kept as they
  are for their `@1` profiles?
