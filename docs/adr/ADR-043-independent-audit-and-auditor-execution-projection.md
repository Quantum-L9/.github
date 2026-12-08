# ADR-043 — Independent Audit Law and the Auditor Execution Projection

**Status:** Accepted for semantic-foundation v3.46.0. The repository owner admitted v3.46.0 on 2026-12-02 in the governed Claude Code session (`session_013kCcgKZEFHPYF58bB9JC5X`) that carries Quantum-L9/.github#299, writing "Approved. Admit" directly in that session for #299 at `13262400b8061a8e6ab94c1393f052d25ab6efd9`, after the independent audit passed at that head and the master CTO (`session_013kCcgLQDJ5e32dDYgTPMLB`) reviewed it and judged it safe to admit. This record is the explicit decision record that `semantics/authority_model.yaml#admission_rules` requires. It takes effect when Quantum-L9/.github#299 merges into `main`, and only while the merged `semantics/` tree is the approved tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143` named below. A merge that produces a different `semantics/` tree is outside this decision.

This record was drafted on 2026-12-01 under operator decisions D1–D5 (answered by the master CTO; the operator approved "all A"), relayed to the lane by CTO session `session_017xwbxwwt3vXzKi2TLeyo2b`.

**Date:** 2026-12-01
**Deciders:** The repository owner of `Quantum-L9/.github`, who holds `target_class_authority` for canonical global semantics: "Approved. Admit", 2026-12-02, in session `session_013kCcgKZEFHPYF58bB9JC5X`.
**Lane spec:** [`docs/candidates/auditor-execution-v1/LANE_SPEC.md`](../candidates/auditor-execution-v1/LANE_SPEC.md).
**Related:** ADR-020 (coding-agent execution projection, the model for this profile), ADR-022 (PR-audit projection, bound alongside and unchanged), ADR-034 (integration accountability, `L9-INTEGRATION-001`), ADR-029 (`l9.contract/validation-and-correctness@1` context).

## Subject

| Item | Value |
|---|---|
| Release | Semantic Foundation **v3.46.0**, additive successor to v3.45.0. |
| Pull request | Quantum-L9/.github#299, branch `claude-code-web/jolly-edison-cvj9au`, which supersedes #286. |
| Approved semantic tree | `semantics/` tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143`. It is identical at the audited candidate commit `13262400b8061a8e6ab94c1393f052d25ab6efd9` (#299 head when the decision was given) and at #286's head `6c12bf73aa1b1707924aa32280e5034ce5ff25e6`. The admission commit changes no `semantics/` file: it adds this decision, the index entry and the v3.46.0 status lines. |
| Subject digest | `sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44`, the canonical-JSON digest of the subject records below at that tree (`check_admission_closure.py` `digest(registration(...).records)`, admitted base v3.45.0 per D11). |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. The decision was given in session `session_013kCcgKZEFHPYF58bB9JC5X` on Quantum-L9/.github#299. |
| Effective revision | The `main` commit that merges #299. It is recorded on the merged pull request; it cannot be recorded inside the hashed bytes it admits. |

Admitted definitions:

- `L9-AUDIT-001` (`semantics/invariants.yaml`, scope `global`, owner `Quantum-L9/.github`). An audit of a candidate change is performed by a party that did not produce the change and never audits its own work. It is judged against correctness criteria independent of the candidate, and it is bound to the exact subject: repository, change, and exact revision or head. Every finding is an executable correctness criterion (a test). It is contributed to the subject's verification criteria, never to product implementation, and it fails on the audited revision. The producer resolves a finding only by changing the candidate until the criterion passes. The producer never weakens, skips or deletes the criterion. The auditor never produces product implementation and never merges. A verdict is evidence bound to its exact subject, and it is stale once the subject changes. A missing, stale or unresolved verdict precludes integration. A verdict confers no merge, publication, admission or execution authority.
- `l9.contract/independent-audit@1` (`semantics/contracts.yaml`). `source_invariants`: `L9-AUDIT-001`, `L9-CORRECTNESS-001`, `L9-VALIDATION-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-AUTH-001`. Outcomes are `accepted`, `rejected` and `unresolved`. It obliges a consumer to integrate an audited change through exactly one declared integration path. That path checks a current verdict for the exact head, proceeds only on an accepted current verdict for the exact revision being integrated, and treats a head change between that check and integration as invalidating the check. A rejected verdict precludes integration, as a missing, stale or unresolved one does (review finding on #286). The contract names no tool, command, skill, file path, host or adapter.
- `l9.projection/auditor-execution@1` (`semantics/projection_profiles.yaml`). Class `runtime`, consumer `Cursor-Governance`, output `l9.projection.auditor-execution/v1`. It selects by exact id 23 global invariants: the 19 of `coding-agent-execution@1`, plus `L9-AUDIT-001`, `L9-INTEGRATION-001`, `L9-HARD-001` and `L9-SCOPE-001`. It selects 14 global contracts: the 10 of `coding-agent-execution@1`, plus `independent-audit@1`, `revision-and-supersession@1`, `hard-constraint@1` and `conformance-resolution@1`. It also selects the four `authority_model` sections `agent_authority`, `human_authority`, `escalation_rules` and `admission_rules`. Its five `forbidden` categories are those of `coding-agent-execution@1`, and each resolves to the criterion ADR-020 already declared. No category stays unresolved.
- `l9.schema/auditor-execution-projection@1` (`semantics/auditor_execution_projection.schema.yaml`, `l9.schema-definition/v1`), in the shape of the coding-agent payload schema, listed in `generic_compiler_manifest.yaml#requires.artifact_schemas`.
- `l9.projection/contracts-conformance@2` (`semantics/projection_profiles.yaml`, class `domain`, consumer `semantic_domain.contracts_conformance`, `successor_of: l9.projection/contracts-conformance@1`). Same sources, selectors and forbidden set as @1, plus `$.invariants[?(@.id=="L9-AUDIT-001")]` in ledger order. Output `l9.projection.domain.contracts-conformance/v2`. Decision D6.
- `l9.compose/contracts-conformance@2` (`semantics/composition_profiles.yaml`), composing @2 under the source-class namespace strategy. Output `l9.composed-projection.domain.contracts-conformance/v2`. Decision D6.
- `l9.schema/domain-contracts-conformance-projection@2` (`semantics/domain_contracts_conformance_projection_v2.schema.yaml`) and `l9.schema/domain-contracts-conformance-composition@2` (`semantics/domain_contracts_conformance_composition_v2.schema.yaml`), both `l9.source-class-payload-schema/v1`, rendered by the pinned compiler. Decision D7.
- Derived coordinates rebound from final bytes: `contracts.yaml#derivation` (SC-004), `capabilities.yaml` (RC-001), `lifecycle.yaml` (RC-002), `receipt_catalog.yaml` (RC-011).

## Context

`l9.projection/coding-agent-execution@1` governs the party that produces a change. Nothing canonical governs the party that audits it. `l9.contract/validation-and-correctness@1` already says that validation is observational. It also says that correctness criteria must be independent of the candidate (`candidate_is_not_mutated_by_validation_or_conformance`). It does not say who may audit, how a finding binds the producer, or when a verdict stops counting. `l9.projection/pr-audit@1` (ADR-022) projects the material a PR audit reads. It does not state the audit's own law, and it is not changed here.

## Decisions

- **D1 — new law plus a new runtime profile.** Add `L9-AUDIT-001` and `l9.contract/independent-audit@1`, and project them through the new runtime profile `l9.projection/auditor-execution@1`. `l9.projection/pr-audit@1` is bound alongside it, unchanged.
- **D2 — no composition at @1.** This is parity with `coding-agent-execution@1`. RC-037 fails closed if any composition profile composes `auditor-execution@1`.
- **D3 — audit criteria are a separate governing contribution.** Criteria the auditor contributes are governing criteria. They are the auditor's own contribution to the subject's verification criteria and never product implementation. The audit therefore does not mutate or repair the candidate. That keeps it consistent with `validation-and-correctness@1` `candidate_is_not_mutated_by_validation_or_conformance`. The contract states this in its purpose and in its guarantees.
- **D4 — one additive successor and one ADR.** v3.46.0 plus this ADR, in a single semantics lane. The admission flip happens only after the owner decides, and the admission step returns to the master CTO as a question first.
- **D5 — one-lane launch exception.** The lane child that drafted this release was launched with `Quantum-L9/.github` as its source, not `Quantum-L9/Cursor-Governance`. That departs from the 2026-11-20 source ruling. It is recorded here as an exception for this one lane only, and it sets no precedent.

### Operator decisions, verbatim (decisions.json, answered by the master CTO 2026-12-01, operator approved "all A")

- D1: A — new law (L9-AUDIT-001 + l9.contract/independent-audit@1) + new runtime profile l9.projection/auditor-execution@1; pr-audit@1 bound alongside, unchanged
- D2: A — none at @1 (parity with coding-agent-execution@1)
- D3: A — audit criteria are governing criteria added as a separate contribution, never product implementation; contract states it
- D4: A — one additive successor v3.46.0 + ADR-043, single semantics lane, admission flip after owner decision (admission step returns to master as CTO-QUESTION before it happens)
- D5: A — launch the lane child with source_url Quantum-L9/.github as a recorded exception to the 2026-11-20 source ruling (one-lane exception, recorded in ADR/lane notes)
- D6: A — within v3.46.0, register successor l9.projection/contracts-conformance@2 whose enumerated invariant list includes L9-AUDIT-001; @1 stays immutable and pinned to its admitted catalog revision, and RC-034 validates @2 against the live catalog. No in-place edit of any admitted profile. Register l9.compose/contracts-conformance@2 as successor of the composition rather than editing it. Record option C (selecting invariants by closure instead of enumeration) as a known follow-up. (Answered by the master 2026-12-01, relayed by the CTO.)
- D7: A — Quantum-L9/l9-semantic-compiler-engine joins the campaign repository set READ-ONLY; the two /v2 payload schemas of contracts-conformance@2 are rendered with payload_validation.registered_schema_documents() at the pinned engine commit; never hand-copy a descriptor. (Answered by the master 2026-12-01 01:03Z, relayed by the CTO.)
- D11: B — admission of the v3.46.0 candidate runs with an explicit `--admitted-base v3.45.0`; ADR-042 is not edited and no new record is added for it. (Answered 2026-12-01, relayed by the CTO.)
- D12: A — `contracts-conformance@1` is non-producible after v3.46.0; it stays admitted and addressable at its admitted catalog revision; new production uses @2; consumers re-bind at admission. (Answered by the master 2026-12-01, relayed by the CTO as campaign D12.)
- D13: A — #286 does not merge until the Cursor-Governance re-bind lane (G27) is a ready PR proven against the candidate; then #286 and G27 merge back to back, operator informed first, STALE window bounded. [lane later renumbered G28]

## Selection and closure

| Source | Selected by exact id |
|---|---|
| `invariants` (`l9.invariants/global@1`) | `L9-AUTH-001`, `L9-AUTH-002`, `L9-OWNER-001`, `L9-MONOTONIC-001`, `L9-PROMOTION-001`, `L9-DERIVED-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-DEGRADE-001`, `L9-PROV-001`, `L9-COORD-001`, `L9-COMPAT-001`, `L9-REVISION-001`, `L9-ADMISSION-001`, `L9-PROJECTION-001`, `L9-VALIDATION-001`, `L9-CORRECTNESS-001`, `L9-GLOBALIZATION-001`, `L9-AUDIT-001`, `L9-INTEGRATION-001`, `L9-HARD-001`, `L9-SCOPE-001` |
| `contracts` (`l9.contracts/global@1`) | `authority-boundary@1`, `monotonic-subordination@1`, `admission-and-promotion@1`, `derived-artifact@1`, `evidence-and-receipt@1`, `assurance-and-verification@1`, `unknown-and-degradation@1`, `provenance-and-coordinate@1`, `projection@1`, `validation-and-correctness@1`, `independent-audit@1`, `revision-and-supersession@1`, `hard-constraint@1`, `conformance-resolution@1` (all `l9.contract/…`) |
| `authority_model` (`l9.authority-model/global@1`) | `$.agent_authority`, `$.human_authority`, `$.escalation_rules`, `$.admission_rules` |

Closure: every selected contract's `source_invariants` is selected. `hard-constraint@1` needs `L9-HARD-001` and `L9-UNKNOWN-001`. `revision-and-supersession@1` needs `L9-REVISION-001`, `L9-ADMISSION-001` and `L9-COORD-001`. `conformance-resolution@1` needs `L9-PROV-001` and the correctness, validation, evidence, assurance and Unknown law. `independent-audit@1` needs `L9-AUDIT-001` and `L9-AUTH-001`. `L9-INTEGRATION-001` and `L9-SCOPE-001` are selected as direct law and are not required by closure.

Forbidden categories, each resolving to the criterion ADR-020 declared: `obligation_not_admitted_in_a_selected_source` (`source_authority`), `skill_command_or_routing_semantics`, `adapter_host_or_surface_specific_semantics`, `repository_local_policy_as_global_law` and `execution_publication_or_merge_authority_grant` (each `payload_excludes`).

## Deliberately excluded

- No actor or surface identity, and no domain consumer binding.
- No tool, command, skill, file path, host, adapter or verdict format in canonical text. How a verdict is encoded, where criteria live and which integration path a consumer declares are consumer decisions bounded by the contract.
- No composition profile (D2), and no change to `pr-audit@1` or any other admitted profile.

## Consumer coordinates (Cursor-Governance)

| Coordinate | Value |
|---|---|
| Projection profile | `l9.projection/auditor-execution@1` (class `runtime`, consumer `Cursor-Governance`) |
| Output schema id | `l9.projection.auditor-execution/v1` |
| Payload schema | `l9.schema/auditor-execution-projection@1` (`semantics/auditor_execution_projection.schema.yaml`) |
| Source refs | `l9.source/invariants@1`, `l9.source/contracts@1`, `l9.source/authority-model@1` as registered in `semantics/canonical_sources.yaml` |
| Governing law | `L9-AUDIT-001`, `l9.contract/independent-audit@1` |
| Bound alongside | `l9.projection/pr-audit@1` (unchanged) |
| Usable from | Only after admission and downstream confirmation. Until then this is a candidate coordinate. |

## Validation

`scripts/validate-semantics.py` gains **RC-037**, which is modelled on RC-028. It checks:

- exact-id selection pinned to the sets above;
- `source_invariants` closure;
- registered, projectable, canonical ledgers;
- no skill reference;
- a canonical-JSON digest pin of the profile entry;
- every forbidden category resolving to a declared criterion;
- exactly one governing payload schema, listed once;
- no composition;
- `independent-audit@1` citing `L9-AUDIT-001`.

**RC-037-NEG** carries 30 mutations, and each one fails closed at its intended field. `DOMAIN_010_LATER_PROFILES` names `auditor-execution@1`, so the DOMAIN-010 predecessor digest stays exact. This is validation tooling, not admitted meaning (ADR-041's classification).

## Admitted base for admission (decision D11)

| Item | Value |
|---|---|
| Flag | `--admitted-base v3.45.0`, passed to `discover_admission_subject.py` and to `check_admission_closure.py` |
| Reason | ADR-042, which admits v3.45.0, carries no decision reference. Default discovery therefore skips v3.45.0 and resolves the admitted base to v3.44.0 (`08b2d072651083011a708c1ffd07497fc0d0e6b3`), even with #284's status parser. Measured from v3.44.0, the subject would wrongly include `l9.source/domain-consumer-bindings@1`, which ADR-042 admitted. ADR-042 is not edited, and no new record is added for it. |
| Resolved base | `9257e4566fcb7c4e70c36ac03cf2779e302e68d0` (the v3.45.0 admission commit, PR #278). The verification gap stays in the report as `admitted_base.verification_gaps`: "ADR-042-manus-host-admission.md: the decision record carries no decision reference". |
| Scripts | The release-status parser of #284 (`fix/admission-status-parser`, head `cbfd9986821ae4e91e7c2326024376c140482549`), run read-only against this checkout. On `main` at `d0d2927`, before #284, `--admitted-base v3.45.0` fails: discovery returns UNRESOLVED ("v3.45.0 is not ADMITTED on d0d292721046"). After #284 merges, the in-tree scripts give the same result. |
| Discovery | `discover_admission_subject.py --checkout . --admitted-base v3.45.0 --write-subject docs/candidates/auditor-execution-v1/evidence/subject.json` exits 0 with `status: pass` and no gaps. Subject: `L9-AUDIT-001`; `l9.contract/independent-audit@1`; `l9.projection/auditor-execution@1`; `l9.projection/contracts-conformance@2`; `l9.compose/contracts-conformance@2`; and the three payload schemas. `--declared` exits 0. |
| Closure | `check_admission_closure.py --checkout . --subject docs/candidates/auditor-execution-v1/evidence/subject.json --admitted-base v3.45.0 --require released` exits 0 with verdict **`RELEASED_CANDIDATE`**. Registration, validator, release and scope pass, and `make` validate, check and test all exit 0. Admission fails only because the subject is not admitted. |
| Subject digest | `sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44` (canonical-JSON digest of the subject's registration records at `34451f6c92f07006d8882233cc3430f2d9c58841`) |

## Pinned consumers after admission (decision D12, condition 1)

Evidence comes from the committed Cursor-Governance bundle `generated/governance/domain_contracts_conformance`, read at Cursor-Governance `943a7e7`. Its lock pins authority `f8e44d1536cb218de41dde4685c606a4d6460915`, `contracts-conformance@1` `sha256:b94e40e8…` and compose @1 `sha256:2335519e…`. It was checked with Cursor-Governance's own binding verifier (`skills/l9-global-architect/scripts/verify_architecture_intelligence.py --binding governance/projection-bindings/contracts-conformance.yaml`). The authority was disposable clones of `Quantum-L9/.github` in scratch. Nothing was written to Cursor-Governance; its worktree had 0 changes after every run.

| Case | Authority | Result |
|---|---|---|
| E1: pinned bundle verified at its own revision (candidate mode, `--expect-revision f8e44d1`) | main `d0d2927` | `BUNDLE_VERIFIED`, exit 5. The lock, digests and receipts verify. |
| E2: load gate today (admitted mode) | main `d0d2927` (v3.45.0) | `ADMITTED_AND_CURRENT`, exit 0 |
| E3: load gate after the v3.46.0 merge, with no re-bind (admitted mode) | main = candidate head `6763d2ee62a27a512e4afc312e83fb658669cea9` | `STALE`, exit 4, `NOT_CURRENT_AT_AUTHORITY_MAIN`, cause `SOURCE_DIGEST_NOT_CURRENT` on `l9.source/invariants@1` (bundle `sha256:d3eb316e…`, current `sha256:a2d454c1…`) |
| E4: the consumer advances its pinned revision to the merge without re-binding (candidate mode, `--expect-revision 6763d2e`) | same | `STALE`, exit 4, `AUTHORITY_REVISION_MISMATCH` (bundle `f8e44d1`, expected `6763d2e`) |
| E5: coding-agent mode (`coding_agent_mode.py status`), same two authorities | `d0d2927` / `6763d2e` | `ACTIVE` / `BLOCKED`, with `coding-agent-execution@1` `STALE`: "changed on local origin/main @6763d2ee62a2 … since the bundle: ['invariants', 'contracts']" |

Verifier commands, one per row. Paths are absolute as run; Cursor-Governance was read at `943a7e7` and never written:

```bash
CG=/root/.cursor-governance                      # Cursor-Governance checkout, read-only
# AUTH_A: disposable clone of Quantum-L9/.github; origin URL https://github.com/Quantum-L9/.github;
#         HEAD = refs/remotes/origin/main = d0d292721046cc5e6e5083ee798aa652728d9af1 (main before v3.46.0)
# AUTH_B: disposable clone of Quantum-L9/.github; origin URL https://github.com/Quantum-L9/.github;
#         HEAD = refs/remotes/origin/main = 6763d2ee62a27a512e4afc312e83fb658669cea9 (candidate, stands in for the v3.46.0 merge),
#         set with: git -C "$AUTH_B" fetch origin "+agent/claude-code/auditor-profile-01-l1-semantics:refs/remotes/origin/main"
AUTH_A=/tmp/claude-0/-home-user/24b0ae6a-b63c-5310-a50a-ea5bd158654e/scratchpad/authA
AUTH_B=/tmp/claude-0/-home-user/24b0ae6a-b63c-5310-a50a-ea5bd158654e/scratchpad/authB
VERIFY="$CG/.venv/bin/python -B $CG/skills/l9-global-architect/scripts/verify_architecture_intelligence.py \
  --binding $CG/governance/projection-bindings/contracts-conformance.yaml \
  --bundle $CG/generated/governance/domain_contracts_conformance"

$VERIFY --mode candidate --authority-root "$AUTH_A" --expect-revision f8e44d1536cb218de41dde4685c606a4d6460915   # E1 -> BUNDLE_VERIFIED, exit 5
$VERIFY --mode admitted  --authority-root "$AUTH_A"                                                               # E2 -> ADMITTED_AND_CURRENT, exit 0
$VERIFY --mode admitted  --authority-root "$AUTH_B"                                                               # E3 -> STALE, exit 4
$VERIFY --mode candidate --authority-root "$AUTH_B" --expect-revision 6763d2ee62a27a512e4afc312e83fb658669cea9   # E4 -> STALE, exit 4
"$CG/.venv/bin/python" "$CG/ops/autonomy/coding_agent_mode.py" status --workspace /home/user/.github --authority-root "$AUTH_A"   # E5 -> ACTIVE
"$CG/.venv/bin/python" "$CG/ops/autonomy/coding_agent_mode.py" status --workspace /home/user/.github --authority-root "$AUTH_B"   # E5 -> BLOCKED (STALE)
```

What a pinned consumer sees:
- **Its bundle is unchanged and still verifies at its pinned revision (E1).** The admitted @1 profile digests are byte-identical at the candidate head (`b94e40e8…`, `2335519e…`), so @1 stays addressable at its admitted catalog revision.
- **Every Cursor-Governance load gate in admitted mode fails closed at the v3.46.0 merge.** That covers CTO mode, architect mode, the Cursor host binding and coding-agent mode. Each gate resolves the authority's main independently, so it fails with or without a pin advance, by name (`STALE`), never silently (E3, E5).
- **The cause is general, not specific to @1.** `invariants.yaml` and `contracts.yaml` change, and all 14 committed Cursor-Governance bundles project at least one of them.
- **What restores the gates.** Re-producing the 13 other bundles at the merge revision does; their selections are unchanged. `contracts-conformance@1` cannot be re-produced at the live catalog (D12), so its consumers re-bind to @2.
- **Admission must therefore be sequenced with the Cursor-Governance re-bind and re-production lane (G28).** If v3.46.0 merges first, CTO, architect and coding-agent sessions stop loading until G28 lands.

## Standing admission-procedure finding (decision D13)

Any merge that changes a projected source, `invariants.yaml` or `contracts.yaml` in particular, puts every admitted-mode consumer gate `STALE` at authority main. This happens whether or not the consumer has pinned its bundle (E3, E5): the gate resolves the authority's main independently and compares whole-source digests. The finding therefore applies to every future semantics change, not only to this release.

**Proposed follow-up (proposal only; not done in this lane):** the admission checklist should require that the consumer re-production PR is ready and proven against the candidate before the semantics PR merges. The checklist is the lifecycle in the `l9-projection-admission` skill plus its registration-surfaces reference. Changing the skill or its references would widen this lane's scope, so neither is edited here.

## Consumer re-bind readiness (decision D12, condition 2)

| Consumer of `contracts-conformance@1` | Re-bind step at admission | Readiness |
|---|---|---|
| `.github` binding `manus@1` (`domain_consumer_bindings.yaml:88`) | new binding version `manus@2` requiring @2 | PENDING |
| `.github` binding `gar@1` (`:117`) | `gar@2` naming @2 | PENDING |
| `.github` binding `strategic-planner@1` (`:150`) | `strategic-planner@2` naming @2 | PENDING |
| `.github` binding `cursor@1` (`:179`) | `cursor@2` naming @2 | PENDING |
| `.github` binding `coding-agent@1` (`:214`) | `coding-agent@2` naming @2 | PENDING |
| `.github` binding `simple-plan@1` (`:251`) | `simple-plan@2` naming @2 | PENDING |
| `.github` binding `claude-code@1` (`:275`) | none; already superseded by `claude-code@2` | READY |
| `.github` binding `claude-code@2` (`:302`) | `claude-code@3` naming @2 | PENDING |
| `.github` domain record `l9.domain/contracts-conformance@1` (`domain_projection_model.yaml:205-208`) | none required by RC-034, which maps @2 to this record; whether a successor record is added is an owner decision | UNKNOWN |
| `.github` agent views `cto`, `architect`, `coding_agent` (`strategy/alignment/agent_views.yaml:108`, `:139`, `:162`) | `@1` becomes `@2` | PENDING |
| `.github` `l9.compose/contracts-conformance@1` (`composition_profiles.yaml:411`) | none; stays bound to @1 | READY |
| Cursor-Governance `governance/projection-bindings/contracts-conformance.yaml` (`:27`, `:31`, `:33`, `:34`, `:59`, `:66`) | refs, payload schemas (`/v2`), candidate digests and admission decisions for @2 | PENDING (G28) |
| Cursor-Governance `governance/cto-mode/MODE.yaml:68` | `ref` becomes @2 | PENDING (G28) |
| Cursor-Governance `governance/architect-mode/MODE.yaml:70` | `ref` becomes @2 | PENDING (G28) |
| Cursor-Governance `governance/host-bindings/cursor.yaml:63` | `ref` becomes @2 | PENDING (G28) |
| Cursor-Governance `governance/planner-mode/MODE.yaml:49` | comment text only | PENDING (G28) |
| Cursor-Governance `governance/authority-bindings/coding-agent-domain-binding.yaml:43` | pin @2 `sha256:9d403d41…`, rebind `binding_digest` | PENDING (G28) |
| Cursor-Governance `generated/governance/domain_contracts_conformance/` | re-produce under @2 and compose @2 at the admitted revision | PENDING (G28) |
| Cursor-Governance `tools/authority/produce_projection_bundle.py:81-83` | map @2 to `l9.compose/contracts-conformance@2` | PENDING (G28) |
| Cursor-Governance tests (`tests/ops/autonomy/test_cto_mode.py:75`, `test_host_binding.py:27`, `test_planner_mode.py:51`) | expected id becomes @2 | PENDING (G28) |
| Cursor-Governance docs (`commands/architect.md:21`, `commands/lcto.md:46`, `skills/l9-strategic-plan/references/l9-consumer-binding.md:21`) | id becomes @2 | PENDING (G28) |
| Cursor-Governance's other 13 committed bundles (E3/E5 scope) | re-produce at the merge revision (selections unchanged) | PENDING (G28) |
| Consumers outside these two repositories | not enumerated | UNKNOWN |

G28 stays PENDING until it is proven against the candidate coordinates below.

## Candidate coordinates (decision D12, condition 3)

| Coordinate | Value |
|---|---|
| Candidate commit (#286 head) | recorded on the pull request: it cannot be recorded inside the bytes it hashes |
| `l9.projection/auditor-execution@1` | `sha256:67dc9b094ae69554c40349213122739777dc9b78391a2b4708d880e52b854937`, output `l9.projection.auditor-execution/v1` |
| `l9.projection/contracts-conformance@2` | `sha256:9d403d41c7dfabf9c29eb8e53a20c6056a565f54a8846c6aeef2c91b36ab38df`, output `l9.projection.domain.contracts-conformance/v2` |
| `l9.compose/contracts-conformance@2` | `sha256:a7f9598045a7e04e053f33bdf6f312f0ec46afe382ed5f72860cf70d588387ce`, output `l9.composed-projection.domain.contracts-conformance/v2` |
| `l9.contract/independent-audit@1`, `L9-AUDIT-001` | records in `semantics/contracts.yaml` and `semantics/invariants.yaml`, bound by the subject digest |
| Unchanged @1 pair | `contracts-conformance@1` `sha256:b94e40e8e76cc9b7db97d5a1c15e9e64d090d9ba7869638796a85cd954a5d312`, compose @1 `sha256:2335519ed06fb37316baad61e7b57b80c38728c983711a1cafc48f6dd4a17056` |

Profile digests were computed by `CanonicalAuthority.resolve_profile` of the pinned compiler (`eeac5d28`). The subject digest and the closure verdict (`--admitted-base v3.45.0`, `--require released`) are reported with the head commit on the pull request.

## Consequences

- `l9.projection/contracts-conformance@1` (a domain profile) selects the whole contract catalog (`$.contracts`) but an enumerated invariant list. RC-034 DOMAIN-006 requires that list to close over every selected contract's `source_invariants`, and `independent-audit@1` cites `L9-AUDIT-001`. Per D6, v3.46.0 registers:
  - `l9.projection/contracts-conformance@2` (`successor_of` @1), which adds `L9-AUDIT-001` in ledger order and emits `l9.projection.domain.contracts-conformance/v2`;
  - `l9.compose/contracts-conformance@2`, which emits `l9.composed-projection.domain.contracts-conformance/v2`.
- @1 and compose @1 are unchanged. RC-034 now declares domain successors (`DOMAIN_SUCCESSORS`) and checks @1 against the contract catalog it was admitted with (`DOMAIN_V1_CONTRACT_CATALOG`, 31 contracts), and @2 against the live catalog. Negative cases D33–D46 cover the successor path.
- Consumers re-project. Nothing here mutates another repository.

## Known follow-up: option C

Option C would select a domain profile's invariants by computed closure instead of an enumerated list. It is not taken here. The reason: every future contract that cites a new invariant breaks the same closure in every whole-catalog domain profile, and each time that forces another successor version. Adopting it needs a selector or closure semantics the compiler supports, and the owner's decision.

## Blast radius: consumers of `l9.projection/contracts-conformance@1`

Every consumer of @1 stays valid: @1 and `l9.compose/contracts-conformance@1` are unchanged. RC-034 checks @1 against the contract catalog it was admitted with. A consumer that wants the live catalog, which now includes `independent-audit@1` and `L9-AUDIT-001`, re-binds to @2 at admission. Verified at `.github` `d0d2927` and Cursor-Governance `a993170`.

### `Quantum-L9/.github`

| Consumer | Location | What it must do to re-bind at admission |
|---|---|---|
| `l9.domain-consumer-binding/manus@1` | `semantics/domain_consumer_bindings.yaml:88` | Admitted bindings are immutable. A `manus@2` binding that requires `contracts-conformance@2` is needed. |
| `l9.domain-consumer-binding/gar@1` | `semantics/domain_consumer_bindings.yaml:117` | A `gar@2` binding naming @2. |
| `l9.domain-consumer-binding/strategic-planner@1` | `semantics/domain_consumer_bindings.yaml:150` | A `strategic-planner@2` binding naming @2. |
| `l9.domain-consumer-binding/cursor@1` | `semantics/domain_consumer_bindings.yaml:179` | A `cursor@2` binding naming @2. |
| `l9.domain-consumer-binding/coding-agent@1` | `semantics/domain_consumer_bindings.yaml:214` | A `coding-agent@2` binding naming @2. |
| `l9.domain-consumer-binding/simple-plan@1` | `semantics/domain_consumer_bindings.yaml:251` | A `simple-plan@2` binding naming @2. |
| `l9.domain-consumer-binding/claude-code@1` | `semantics/domain_consumer_bindings.yaml:275` | Already superseded by `claude-code@2`. No action. |
| `l9.domain-consumer-binding/claude-code@2` | `semantics/domain_consumer_bindings.yaml:302` | A `claude-code@3` binding naming @2. |
| Domain record `l9.domain/contracts-conformance@1` | `semantics/domain_projection_model.yaml:205-208` | Names `projection_profile` @1 and `composition_profile` @1. RC-034 maps @2 to the same record. Whether the model gains a successor record is an owner decision. |
| Agent views `cto`, `architect`, `coding_agent` | `strategy/alignment/agent_views.yaml:108`, `:139`, `:162` (`global_profiles`) | Replace `@1` with `@2`. |
| Composition `l9.compose/contracts-conformance@1` | `semantics/composition_profiles.yaml:411` | None. It stays bound to @1, and `l9.compose/contracts-conformance@2` composes @2. |

The binding catalog is not edited in this lane. RC-034 does not require a binding to name @2, and every binding change is a new immutable version for each consumer.

### `Quantum-L9/Cursor-Governance` (read-only here; re-binds at admission)

| Consumer | Location | What it must do |
|---|---|---|
| Projection binding | `governance/projection-bindings/contracts-conformance.yaml:27`, `:31`, `:33`, `:34`, `:59`, `:66` | Point `projection_profile_ref`, `composition_profile_ref`, both payload schema ids (`/v2`) and the candidate refs at @2. |
| Architect mode | `governance/architect-mode/MODE.yaml:70` | `ref` becomes @2. |
| CTO mode | `governance/cto-mode/MODE.yaml:68` | `ref` becomes @2. Every CTO mode session depends on it. |
| Planner mode | `governance/planner-mode/MODE.yaml:49` | Comment only: states that @1 is not selected. Update the text. |
| Cursor host binding | `governance/host-bindings/cursor.yaml:63` | `ref` becomes @2, following the canonical `cursor@2` binding once it exists. |
| Coding-agent domain authority binding | `governance/authority-bindings/coding-agent-domain-binding.yaml:43` | Replace the pin `sha256:b94e40e8…` with the @2 profile digest at the admitted revision, and rebind `binding_digest`. |
| Generated bundle | `generated/governance/domain_contracts_conformance/` (bundle lock, five projections, receipts, `composed.json`) | Re-produce from the admitted revision under @2 and compose @2. |
| Bundle producer | `tools/authority/produce_projection_bundle.py:81-83` | Map @2 to `l9.compose/contracts-conformance@2`. |
| Tests | `tests/ops/autonomy/test_cto_mode.py:75`, `test_host_binding.py:27`, `test_planner_mode.py:51` | Expected profile id becomes @2. |
| Docs | `commands/architect.md:21`, `commands/lcto.md:46` | Profile id becomes @2. |
| Strategic-plan migration guide | `skills/l9-strategic-plan/references/l9-consumer-binding.md:21` | Says to preserve the conditional `contracts-conformance@1` in a future `strategic-planner@2` binding. That planned binding should name @2. |

Other consumers beyond these two repositories: UNKNOWN (not enumerated).

## Outstanding

- **contracts-conformance@2 payload schemas.** Resolved by D7: rendered at engine `eeac5d28` (0.10.0); see the lane spec's Rendered payload schemas section for the command and digests.
- **v3.45.0 admission is not machine-recognised (resolved by #284 plus D11).** The v3.45.0 README status line is lowercase (`Release status: **admitted additive successor**`), so the admission tooling resolves the admitted base to v3.44.0 (`08b2d07`). As a result, discovery also lists `l9.source/domain-consumer-bindings@1`, which ADR-042 already admitted. That historical record is immutable and is not edited here.

## What this record does not establish

It admits v3.46.0 as recorded above and nothing more. It establishes no merge, publication, deployment or execution authority: the merge stays held until the Cursor-Governance re-bind lane G28 is ready (D13). It creates no new actor or surface identity, and no consumer binding. It makes no change to any admitted profile, `pr-audit@1` included. It does not migrate Cursor-Governance.
