# ADR-052 — Admission of v3.60.0: gar@2 and strategic-planner@2 consumer bindings

**Status:** Proposed for semantic-foundation v3.60.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the operator. Not accepted. This record states the candidate, its admission subject and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Number

ADR numbering is fixed by the CTO ruling of lane FND-L6, 04:02Z: 049 is v3.57.1, 050 is v3.58.0, 051 is v3.59.0 and 052 is v3.60.0. This stack carries ADR-048 to ADR-051 (Quantum-L9/.github#391, #396, #394 and #395), so `docs/adr/` holds ADR-001 through ADR-051 and this record.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), read by the admission runtime (Quantum-L9/.github#383 `1b6acb01`) from `docs/semantic-foundation/v3.60.0/admission-decision.json`. That file is **not** committed here: under that runtime it is committed only after the owner's ADMIT-SUBJECT comment on this pull request (CTO NEXT WORK FND-L6 06:40Z). The packet's prepared field values are in `docs/candidates/founder-decisions/v3.60.0.md`. No wording in this file changes whether v3.60.0 is admitted.

## Context

FND-L9 prepared successor consumer bindings for the two consumers still bound to pre-D12 projections: `strategic-planner` (planner mode) and `gar` (the Global Architect, `l9-global-architect`). The candidate is Quantum-L9/.github#393 (lane FND-L6), stacked on Quantum-L9/.github#389 (FND-L10's successor-aware RC-034). It admits last in the order v3.57.0, v3.57.1, v3.58.0, v3.59.0, v3.60.0. In the reverse order it is refused, because its tree lacks v3.59.0's `autonomy@1` and `technical-coordination@3` profiles ("removed from the admitted base; additive admission cannot remove an admitted identity"; CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal). The detailed record is `docs/semantic-foundation/v3.60.0/RELEASE_VALIDATION.md`. The residual owner decisions R1 and R2 are in `docs/candidates/founder-decisions/FND-L6-gar-planner-admission.md` §3.

## Decision (proposed)

Admit one subject:

- `l9.domain-consumer-binding/strategic-planner@2`, successor of `@1`: FND-L3 variant B, `skill_version` `1.0.0`, naming `l9.projection/contracts-conformance@2` (ADR-043 D12).
- `l9.domain-consumer-binding/gar@2`, successor of `@1`: entrypoint `l9-global-architect` `0.8.4`, naming `l9.projection/contracts-conformance@2`.
- As built, both records declared `predecessor_migration_dispositions` unresolved, which blocks `consumer_migration` only, not `binding_activation`. With the owner's answers applied (R1 = A, FND-D20; R2 = yes, FND-D21; commit `2673c289f3a962b9d3d24c6a1b837801693a7b3b`), gar@2 keeps it and strategic-planner@2's `unresolved` is `[]`.

No invariant, contract, source class, profile or schema changes.

| Subject | Content | Records | Digest |
|---|---|---|---|
| gar@2 + strategic-planner@2 (R1 = A, R2 = yes) | 2 successor consumer bindings in `l9.source/domain-consumer-bindings@1` | 2 | `sha256:cd99e22e79d733d2e71cc807cb280c631947e2ef34a4847b9d44ea413ee603e6` |

## Owner decisions that precede the ADMIT-SUBJECT comment

R1 and R2 must be answered **before** the owner's ADMIT-SUBJECT comment. Their answers can change the subject:

- **R1** (gar@2, the 34 rows no record resolves): options A, B or C. A and C leave the record as built. B deletes `predecessor_migration_dispositions` from gar@2's `unresolved`.
- **R2** (strategic-planner@2, record the 14 retained rows): yes or no. No leaves the record as built. Yes deletes `predecessor_migration_dispositions` from strategic-planner@2's `unresolved`.

The operator answered R1 = A (FND-D20) and R2 = yes (FND-D21). R2 = yes is applied in commit `2673c289f3a962b9d3d24c6a1b837801693a7b3b`, and the tree, digest and owner line below are re-derived on it. As built (R2 = no) they were `586dde579d5e24e3832ceae5f1805df1d5b5710c` and `sha256:5da19b1c6099d473ab2d09fdd28224d8fd205831138797b76f764e75b50c5aeb`. The option texts, their consequences and the packet's recommendations are in `docs/candidates/founder-decisions/FND-L6-gar-planner-admission.md` §3.

## Subject

| Item | Value |
|---|---|
| Release | v3.60.0 |
| Candidate subject commit | `2673c289f3a962b9d3d24c6a1b837801693a7b3b` (decision commit applying R2 = yes on the release-cut commit `63beb6e4`; #393 head `63bfa0c3` and #389 head `cfd39eeb` merged on #397 `14cf0c08`) |
| Approved `semantics/` tree | `2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01` |
| Predecessor in the admission order | v3.59.0, `semantics/` tree `b48f67cf0998e10ce13d52e355c9774d54360db3`, admission pending |
| Admitted base today | v3.56.0, ADR-047, admission commit `8dfbd788cd76d92ee2861ddd891815f8237baaea` |
| Subject digest over v3.59.0 | `sha256:cd99e22e79d733d2e71cc807cb280c631947e2ef34a4847b9d44ea413ee603e6` (2 records) |
| Subject digest over v3.56.0 | `sha256:13068164e5bbcbc01b1ae1b39126457e0da5a2aedc175de0bba4c794212852e1` (34 records) |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The packet's `candidate_digest` is the subject over v3.59.0, the digest the runtime derives once v3.57.0 to v3.59.0 are admitted. If the owner decides v3.60.0 while an earlier release is still the latest admitted one, the runtime derives a different digest, and a packet quoting the 2-record digest does not match it.

The owner line this subject binds with R1 = A and R2 = yes, in the form the admission tooling fixes (`admission_runtime.owner_line`):

```
ADMIT-SUBJECT v3.60.0 2b26f847ee8bf613bb1b8cc54bbef710c1aa9a01 sha256:cd99e22e79d733d2e71cc807cb280c631947e2ef34a4847b9d44ea413ee603e6 verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision.

## Evidence

| Evidence | Where | Result |
|---|---|---|
| Subject over v3.59.0 | the admission runtime's steps at Quantum-L9/.github#383 `1b6acb01` (`discover`, `subject_document`, `registration`, `digest`), predecessor = #397 `14cf0c08` (tree `b48f67cf`), candidate = decision commit `2673c289` | discovery `pass`, registration `pass`, no gaps, `sha256:cd99e22e…` (2 records), equal to the pre-computed R1 = A/C, R2 = yes value (as built: `sha256:5da19b1c…`, the CTO's rehearsed value) |
| Subject over v3.56.0 | the same steps, predecessor = admission commit `8dfbd788` | discovery `pass`, registration `pass`, `sha256:13068164…` (34 records) |
| Validator and retained selections | `docs/semantic-foundation/v3.60.0/RELEASE_VALIDATION.md` | as recorded there |
| Release record | `scripts/validate-semantics.py` | exit 0 (SC-008 proves `docs/semantic-foundation/v3.60.0/HASHES.sha256`) |
| Admission closure and CI | this pull request | recorded on the pull request at its head |

## Consequences

- If admitted: gar@2 and strategic-planner@2 become admitted consumer bindings. `binding_activation` is open for both, so Cursor-Governance can bind and load their domains. strategic-planner@2's `consumer_migration` is open (R2 = yes); gar@2's stays blocked (R1 = A) until a later binding version.
- #389's specialist binding candidates (four candidate registrations: pr-audit@1, coding-agent@2, claude-code@3, cursor@2, under `docs/candidates/specialist-bindings/`) are **not** admitted by riding with v3.60.0. They are not in `semantics/`: #389 changes no `semantics/` file on this stack, and the v3.60.0 subject is exactly the two `l9.source/domain-consumer-bindings@1` records gar@2 and strategic-planner@2. Admitting v3.60.0 admits nothing of #389 beyond its `scripts/validate-semantics.py` RC-034 change carried as base; its candidates need their own closed release candidate and owner decision.
- `gar@1` and `strategic-planner@1` stay admitted and resolvable.
- Downstream: the Cursor-Governance apply (planner mode re-bind and the GAR consumer re-bind) and producer confirmation are downstream work and are not claimed here.
- Not claimed: producer adoption, consumer rebinding or any authority. A binding grants none.

## Links

- Candidate: Quantum-L9/.github#393; base Quantum-L9/.github#389.
- Predecessors: Quantum-L9/.github#391 (v3.57.0, ADR-048), Quantum-L9/.github#396 (v3.57.1, ADR-049), Quantum-L9/.github#394 (v3.58.0, ADR-050), Quantum-L9/.github#395 with #397 (v3.59.0, ADR-051).
- Founder decision packet: `docs/candidates/founder-decisions/v3.60.0.md`; residuals R1 and R2: `docs/candidates/founder-decisions/FND-L6-gar-planner-admission.md` §3.
- ADR-043 (D12 consumer re-binding), ADR-046 and ADR-030 (the 14 retained role-projection selections).
