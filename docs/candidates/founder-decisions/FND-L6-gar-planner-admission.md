# FND-L6: gar@2 and strategic-planner@2 admission subject (v3.60.0 candidate)

Campaign `foundation-12-10`, lane FND-L6 (CTO ASSIGN, P0-D). **Admission: not granted.** This
packet holds facts and exact choices only. It continues
`docs/candidates/founder-decisions/FND-L9-gar-planner.md`, which stays the source for the
§2 settled items and the full option texts.

## 1. What the candidate is

| Item | Value |
| --- | --- |
| Records | `l9.domain-consumer-binding/strategic-planner@2` (variant B, `skill_version` `1.0.0`) and `l9.domain-consumer-binding/gar@2` (`l9-global-architect` `0.8.4`), appended before `validation_rules:` in `semantics/domain_consumer_bindings.yaml`. Both name `l9.projection/contracts-conformance@2` (ADR-043 D12). |
| Validator | Stacked on Quantum-L9/.github#389, whose RC-034 resolves a binding's declared successor version (BINDING-001, BINDING-002, COMPOSE-002). This PR adds the two ids to `DOMAIN_BINDING_IDS` and updates the bindings-count message. |
| How built | The records are the documented rebuild of `FND-L9-apply.diff` on main `88fa4077`. `planner-binding/tools/candidate.py apply --variant B` runs first, then `founder-decisions/tools/apply_gar2.py`. The output equals that diff byte for byte, except the base blob index of `scripts/validate-semantics.py`, because main moved. |
| Subject | `canonical_sources: [l9.source/domain-consumer-bindings@1]`. The own-subject digest is `sha256:5da19b1c6099d473ab2d09fdd28224d8fd205831138797b76f764e75b50c5aeb` (2 registration records). |
| Release | Directory `v3.60.0` (provisional number). Admission order, CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal; supersedes M-ANS-FND-205 for this candidate's position: v3.57.0 → v3.57.1 (#385) → v3.58.0 (#384) → autonomy@1 + technical-coordination@3 (#390, v3.59.0) → **this candidate** (with #389). Admission-position tree `586dde579d5e24e3832ceae5f1805df1d5b5710c`, own subject unchanged. The number is re-measured when the predecessors land: the candidate takes the next free version above the base it lands on (precedent `docs/candidates/req-sem-v1/SUCCESSOR.md` item 7). |

## 2. Rows resolved from recorded rulings or admitted evidence

### strategic-planner@2: all 14 omitted selections (packet Q2)

Each of the 14 is selected, by exactly the selector the predecessor used, by an admitted
projection profile whose consumer is `strategic-planner`:

- 2 `authority_model` nodes by `l9.projection/strategic-planner-value@2` (ADR-046, v3.55.0 admitted);
- 12 vocabulary terms by `l9.projection/strategic-planner-interaction@1` (ADR-030, v3.33.0 admitted).

Proof: `docs/candidates/founder-decisions/tools/planner_retained.py` reports 14/14 PASS against `semantics/projection_profiles.yaml`
at this head. The disposition `retained_role_projection` is therefore established by admitted
records for every row, and no row is left for evidence to settle.

### gar@2: 12 of the 46 rows (packet Q1)

The rows are `L9-AUTONOMY-001`, `-002` and `-003`, each with `id`, `owner`, `scope` and `statement`.
The operator ruling of M-ASN-FND-170 reads, verbatim: "Autonomy doesn't belong in [coordination]
it belongs as a separate profile/projection that should be included in LCTO mode like architect
and coordinate separately."

`l9.projection/autonomy@1` (Quantum-L9/.github#390, admitted before this candidate) selects exactly these three
records and `$.terms.bounded_autonomy`. Under the ruling, the 12 rows are carried by that
separate profile, which the mode binds beside the role. They are not carried by gar@2's domains.
This resolution holds once autonomy@1 is admitted. In the rehearsed order autonomy@1 is admitted
before this candidate, so no interval exists in which the 12 rows behave as packet Q1 option A.

### Not resolvable from any record (searched)

- The `dot-github` canonical memory and the FND-D ledger in `docs/candidates/founder-decisions/`
  hold no owner answer to packet Q1 or Q2. The decisions recorded are FND-D8, D9 / D9.1 / D9.2,
  D11-CC2, D13-NOQ, D14-PGN and D16-G8REL, and none names gar or planner dispositions.
- `L9-INTEGRATION-001` (4 rows) is selected by `technical-coordination@2/@3`, whose consumer is
  `technical_coordination_role`, not `l9-global-architect`. No admitted profile of GAR's consumer
  selects it.

## 3. Residual owner decisions (the smallest set)

Both residuals sit in this one packet (CTO ruling M-ANS-FND-205). The option texts and their
mechanical consequences come from `docs/candidates/founder-decisions/FND-L9-gar-planner.md`
(Q1 and Q2 tables), narrowed to the rows left after §2.

### R1: gar@2, the 34 rows no record resolves

The 34 rows are:

- 24 G1 rule-section rows:
  - `architecture_patterns $.validation_rules`;
  - `artifact_model $.authority_classes`;
  - the nine `authority_model` sections;
  - three `capabilities` sections;
  - `contracts $.outcome_semantics`;
  - the whole-ledger `$.invariants` read;
  - `INV-VALIDATION-MONOTONICITY` (3 fields);
  - `L9-INTEGRATION-001` (4 fields);
  - three `lifecycle` sections;
  - `product_kinds $.kind_exception_model`.
- 7 G3 `repository_registry` rows.

| Option | Exact effect on the record | Consequence |
| --- | --- | --- |
| **A. Leave unresolved** | None. The record stays as built, and the 12 autonomy rows are noted as carried by autonomy@1. | `binding_activation` is not blocked, so Cursor-Governance can bind and load gar@2's domains. `consumer_migration` stays blocked, so GAR keeps `ARCHITECTURE_INTELLIGENCE_BINDING.yaml` on `architecture-intelligence@1`, and a later binding version is needed to finish migration. GAR's access to the 34 rows is unchanged. |
| **B. Record as removed** | The finalize deletes `predecessor_migration_dispositions` from gar@2's `unresolved`, and the subject digest is recomputed. | Activation and migration are both unblocked. GAR loses projected access to the 34 rows, among them `L9-INTEGRATION-001`, `INV-VALIDATION-MONOTONICITY` and the `authority_model` sections (L9-AUTH-002 reporting). The ADR records each removal. |
| **C. Carry through domain successors** | None in this subject. `governance@2`, `architecture@2` and `capabilities-dependencies@2` are a separate projection-profile subject with re-rendered payload schemas. | That subject is outside this campaign's frozen scope. gar@2 behaves as A until it is admitted. |

**Recommendation: A.** It is the only option that removes no canonical law from GAR and opens no
new subject. B drops 34 canonical reads GAR uses today. C needs a projection-profile subject
outside the frozen scope ("no new admission mechanism", P0). A leaves migration blocked, and that
block is visible in the record and recoverable by a later binding version.

### R2: strategic-planner@2, whether to record the 14 as retained

| Option | Exact effect on the record | Consequence |
| --- | --- | --- |
| **yes** | The admission ADR records the 14 as `retained_role_projection` (§2). The finalize deletes `predecessor_migration_dispositions` from the record's `unresolved`, which becomes empty, and the subject digest is recomputed. | Cursor-Governance's apply pre-check passes (PLANNER-SUCC-PRESTAGE: "`entrypoint` and `predecessor_migration_dispositions` are no longer in `unresolved`"), and planner mode re-binds from `strategic-planner@1` to `@2`. |
| **no** | None. The record stays as built. | `binding_activation` is not blocked, but Cursor-Governance's pre-check stops at "a disposition is still open", so planner mode stays on `@1`, and a later binding version is needed. |

**Recommendation: yes.** All 14 rows are already established by admitted records (ADR-046,
ADR-030). `planner_retained.py` reports 14/14 PASS at this head, so no row is left for judgment.

As built, both records keep the coordinate. A yes to R2 or a B to R1 changes exactly one entry,
`predecessor_migration_dispositions`, and the subject digest is then recomputed.

## 4. Dependencies

- **Quantum-L9/.github#389** (FND-L10 RC-034, "derives bound domain profile version") is this
  candidate's base. This PR is stacked on #389 and merges its head in, never rebased. The last
  merge is #389 head `f669d4f8`. #389 carries four candidate registrations: pr-audit@1,
  coding-agent@2, claude-code@3 and cursor@2. They are candidates, not registered bindings: a
  binding is registered only by admission, so they become registered only when the operator admits
  #389's subject (audit finding F05). Until then this candidate's base holds them as candidate
  records.
  - The three conflicting RC-034 hunks of FND-L9-apply.diff are resolved by keeping #389's
    successor-aware resolution (`_rc034_profile_key`).
  - This PR's own validator change is therefore only its two `DOMAIN_BINDING_IDS` entries and the
    bindings-count message.
  - #389 merges first.
- Admission order (CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal; supersedes M-ANS-FND-205 for this candidate's position): v3.57.0 → v3.57.1 (#385) → v3.58.0 (#384) →
  autonomy@1 + technical-coordination@3 (#390, v3.59.0) → this candidate (with #389). The reverse order is refused. Each predecessor
  that lands changes the base. The release number, HASHES and subject digest are then re-measured
  and re-qualified by merging the base in, never by rebasing.
- No dependency on #373–#383.
