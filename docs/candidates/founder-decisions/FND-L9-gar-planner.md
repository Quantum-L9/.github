# FND-L9 founder packet: gar@2 and strategic-planner@2 consumer bindings

Campaign `foundation-12-10`, lane FND-L9 (`docs/campaigns/foundation-12-10/lanes/FND-L9.md`).
**Admission: not granted.** Docs only. Nothing here writes `semantics/`, `scripts/`, a release
directory, `HASHES.sha256` or an ADR number. Authority base: `Quantum-L9/.github` main
`8dfbd788cd76`. v3.56.0 is admitted (ADR-047), with approved `semantics/` tree `8c8de16a2547`.

There are **two owner questions** (§3). Everything else is settled by an admitted record or a
recorded decision (§2), and is stated rather than asked.

## 1. Pull requests: exact heads and check state

Recorded 2026-12-11. The CTO-STATUS line that carries this packet's own head is authoritative
for the heads that move after this commit.

| PR | Role | Head | Check state | Disposition |
|---|---|---|---|---|
| Quantum-L9/.github#372 | gar@1 → gar@2 derivation (FND-L2e) and the single gar@2 candidate | `1c87ede9e6ec` before FND-L9; FND-L9's commits stack on it (§4) | **Red:** required `Analyze (central Core)` fails `make validate` (main defect below). Everything else green. | **Keep.** This is the single gar@2 candidate. |
| Quantum-L9/.github#362 | gar@2 disposition table and binding candidate (FND-L4 task 2) | `e232eb9c1119` | Green except `body / body` **cancelled**: the duplicate run of that job; its sibling `body / body` passed. | **Close as superseded.** All of its files are carried byte-identical into the #372 line (§4). |
| Quantum-L9/.github#361 | strategic-planner@2 binding candidate (FND-L3) | `9fb9909d612f` | Re-running on the new head. Expected red on `Analyze (central Core)` from the same main defect. | **Keep.** The resolved candidate is `records/strategic-planner@2.variant-B.yaml`. |

**Main defect (not these PRs; owned by #371, FND-D8).** On unmodified main `8dfbd78`,
`.claude/skills/l9-projection-admission/tests/test_admission_evidence.py::RealHistoryCriterionIII::test_only_the_never_admitted_identity_is_reclassified`
fails. Root cause: `check_admission_closure.py:288` `NOT_ACCEPTED` matches the bare word
`candidate` anywhere on an ADR status line. ADR-047's line contains "The candidate is
Quantum-L9/.github#358", so `accepted_adr()` drops it, and v3.56.0 has no accepting ADR
("no ADR accepting exactly this version existed at the admission commit 8dfbd788cd76"). Every
PR's `make validate` therefore fails until #371's correction lands on main. No other ADR is
affected: ADR-019's trailing "candidate" is already excluded by `(?!\s+candidate)`.

**Update 2026-12-11: #371 merged (`4eeb77b`), and main `34616cf` merged into all three PRs.** A
second main defect remains, and it is not in these PRs either. On unmodified main `34616cf`,
`make validate` fails SC-008 and SC-010 for `docs/semantic-foundation/v3.57.0/HASHES.sha256`.
That file pins `docs/adr/README.md` and the ADR-047 file. #369 (v3.57.0) hashed both, and
#371 then changed them, so their delivered bytes no longer match the pinned hashes. The repair
belongs to a release directory or an ADR, which this lane may not write. The gar derivation was
regenerated on `34616cf` (`semantics/` tree `436f9c6`). Only `inputs.semantics_tree` changed,
and every disposition row is byte-identical. `FND-L9-apply.diff` still passes
`git apply --check` on `34616cf`.

## 2. Settled by admitted records or recorded decisions (not asked)

| Item | Settled as | Record |
|---|---|---|
| contracts-conformance version in both successors | `@2` | ADR-043 D12 (v3.46.0): `contracts-conformance@1` is non-producible, and consumers re-bind to @2 at admission. Its re-bind table names "`gar@2` naming @2" and "`strategic-planner@2` naming @2". Planner variant A (@1) is therefore not admissible. D6 shows @2 keeps every @1 selection and adds only `L9-AUDIT-001`. Each candidate's migration table records this change: gar in `specialist-bindings/gar-derivation/README.md`, and the planner in #361 `evidence/migration_dispositions.json` `domain_profile_changes`. |
| strategic-planner@2 `skill_version` (former OD-1) | `1.0.0` | The Cursor-Governance CTO answered Q1, recorded on Cursor-Governance main in `docs/campaigns/convergence-12-10/lanes/PLANNER-SUCC-PRESTAGE.md` (Quantum-L9/Cursor-Governance#1974). It lands as `od1-skill-version.patch` (sha256 `3db883d7…`) in the same apply PR. Bindings are immutable once admitted, so the record carries the resolved entrypoint. |
| gar@2 entrypoint | `skills/l9-global-architect/SKILL.md`, `l9-global-architect` `0.8.4` | Unchanged from gar@1. Cursor-Governance main still declares `version: 0.8.4`. |
| Consumer identities | `strategic-planner` (skill `l9-strategic-plan`); `l9-global-architect` | RC-034 `a_successor_binding_names_its_predecessor_version_of_the_same_consumer`. The FND-L3 witness `neg-identity-renamed` fails closed. |
| Disposition vocabulary | **None proposed for admission** | No admitted record defines migration disposition values. The binding schema has no disposition field: a disposition is recorded by the admission ADR (the explicit decision record `authority_model#admission_rules` requires), and the binding drops `predecessor_migration_dispositions` from `unresolved`. #362's `carried`/`removed`/`unresolved` (gar G2) are evidence labels, not vocabulary. |
| What blocks what | `predecessor_migration_dispositions` blocks `consumer_migration`, not `binding_activation` | `domain_consumer_bindings.yaml` `global_rules.an_unresolved_consumer_coordinate_stays_explicit_and_blocks_activation`, and each coordinate's declared `blocks:`. |
| gar G3 dependency on #348 | Lapsed | Quantum-L9/.github#348 closed unmerged. The registry lifecycle stays as admitted, so the seven `repository_registry` rows are decided with Q1 like any other row. |
| 123 vs 143 undisposed gar rows | +20/−0, all `invariants` | Five records added after the WP-09 receipt (`gar-derivation/README.md` §1). This is a fact, not a decision. |
| Admission subject | `canonical_sources: [l9.source/domain-consumer-bindings@1]` for either binding | FND-L3 `evidence/subject.json` and #362 `evidence/gar2_predicted_subject.json`. A binding is not an admission item kind. Release version and sequencing are the CTO's. |

## 3. Owner questions

### Q1. gar@1 → gar@2: the 46 rows no bound domain carries

The derivation (`specialist-bindings/gar-derivation/gar_derivation.json`, reproducible) finds:
4 rows `carried` (admitted exact-id selection in a bound domain); 93 `removed` (catalog metadata,
realization inputs, glossary terms); and 46 that no admitted path reaches. Of the 46, 39 are
canonical law GAR reads: `L9-AUTONOMY-001..003`, `L9-INTEGRATION-001`,
`INV-VALIDATION-MONOTONICITY`, the whole-ledger read, nine `authority_model` sections,
`contracts $.outcome_semantics`, and nine rule sections of `artifact_model`, `product_kinds`,
`lifecycle`, `architecture_patterns` and `capabilities`. The other 7 are `repository_registry`.

**Which disposition does the owner record for those 46 rows?** (Under every option the 4
`carried` and 93 `removed` are recorded as derived.)

| Option | Mechanical consequence |
|---|---|
| **A. Leave them unresolved.** | gar@2 is admitted with `predecessor_migration_dispositions` in `unresolved`. `binding_activation` is not blocked, so Cursor-Governance can bind and load gar@2's domains. `consumer_migration` stays blocked: GAR keeps `ARCHITECTURE_INTELLIGENCE_BINDING.yaml` on `architecture-intelligence@1` (Cursor-Governance gar-file-map B-DISP), and a later binding version is needed to finish migration. |
| **B. Record them as removed.** | The coordinate leaves `unresolved`, and both activation and migration are unblocked. GAR loses projected access to those 46 rows, including the bounded-autonomy and integration invariants and the `authority_model` sections (L9-AUTH-002 reporting). The ADR records each removal. |
| **C. Carry them through domain successors.** | `governance@2`, `architecture@2` and `capabilities-dependencies@2` select the rows by exact id or section (admitted selector grammar only). That is a separate projection-profile admission subject with re-rendered payload schemas, outside this campaign's frozen scope. Until it is admitted, gar@2 behaves as in A. |

### Q2. strategic-planner@1 → @2: the 14 omitted selections

All 14 are selected by admitted role projections of the same consumer: 2 `authority_model` nodes
by `strategic-planner-value@2` (ADR-046), and 12 GT terms by `strategic-planner-interaction@1`
(ADR-030). Both are retained per task (`#361` `evidence/migration_dispositions.json`).

**Does the owner record those 14 as retained by those admitted role projections?**

| Option | Mechanical consequence |
|---|---|
| **A. Yes.** | The admission ADR records the 14 dispositions, and `predecessor_migration_dispositions` is deleted from the record's `unresolved` list, which becomes empty. Cursor-Governance's apply pre-check passes (PLANNER-SUCC-PRESTAGE apply pre-checks, "`entrypoint` and `predecessor_migration_dispositions` are no longer in `unresolved`"). Planner mode re-binds from `strategic-planner@1` to `@2`. |
| **B. No (leave unresolved).** | strategic-planner@2 is admitted with the coordinate unresolved. `binding_activation` is not blocked, but Cursor-Governance's own pre-check stops at "a disposition is still open", so planner mode stays on `@1`, and a later binding version is needed. |

## 4. Apply-ready proposal (the CTO's shared surface)

`FND-L9-apply.diff` (sha256 `44df6d35…`) applies cleanly to main `8dfbd78`
(`git apply --check`). It adds both successor bindings before `validation_rules:` in
`semantics/domain_consumer_bindings.yaml`, and makes one successor-aware RC-034 change in
`scripts/validate-semantics.py`: `DOMAIN_SUCCESSORS` ids resolve to their domain for BINDING-001
and the COMPOSE-002 bound set, and both ids join `DOMAIN_BINDING_IDS`. With it applied,
`validate-semantics.py` passes RC-034 and RC-034-NEG. It fails only SC-008 for
`semantics/domain_consumer_bindings.yaml` (delivered digest `fc6a6a4e…`) plus its SC-010 summary,
until a release is cut.

That one delta replaces the two overlapping deltas proposed separately in #362 and #361. As
proposed, it keeps `predecessor_migration_dispositions` in both records. Answering Q1 B and/or
Q2 A deletes that entry from the corresponding record before the apply.

Rebuild it:

```
# scratch clone of main 8dfbd78
python3 docs/candidates/planner-binding/tools/candidate.py apply --checkout SCRATCH \
  --block docs/candidates/planner-binding/records/strategic-planner@2.variant-B.yaml --variant B
python3 docs/candidates/founder-decisions/tools/apply_gar2.py --checkout SCRATCH
git -C SCRATCH diff        # equals FND-L9-apply.diff
```

The planner tool and record are #361's; run the first line from a checkout that has them.

## 5. After the owner answers

The admission subject and release are cut by the CTO. Cursor-Governance's apply waits for CTO
ASSIGN [FND-A131], which follows DOWNSTREAM_USABLE and is routed through the master CTO. Its
proof is planner mode and the GAR consumer reporting ACTIVE against the admitted bundle with the
new binding cited.
