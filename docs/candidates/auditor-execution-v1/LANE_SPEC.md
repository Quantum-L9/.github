# Lane spec: auditor-execution-v1

| Field | Value |
|---|---|
| Lane id | `auditor-profile-01/L1-semantics` |
| CTO session | `session_017xwbxwwt3vXzKi2TLeyo2b` |
| Master session | `session_017xwbxvaCHZNqUUPmnzzuNf` |
| Repository | `Quantum-L9/.github` (write, lane repository); `Quantum-L9/Cursor-Governance` (read-only); `Quantum-L9/l9-semantic-compiler-engine` (read-only, D7) |
| Branch | `agent/claude-code/auditor-profile-01-l1-semantics`, from `origin/main` `d0d292721046cc5e6e5083ee798aa652728d9af1` |
| Decision record | [ADR-043](../../adr/ADR-043-independent-audit-and-auditor-execution-projection.md), status Candidate |
| Status | Candidate. Not admitted. Target rung: `RELEASED_CANDIDATE`. |

## Objective (brief items 1–7)

1. Invariant `L9-AUDIT-001` in `semantics/invariants.yaml` (scope global, owner `Quantum-L9/.github`). An audit is performed by a party that did not produce the candidate, against independent correctness criteria, and is bound to the exact subject. Each finding is an executable correctness criterion (a test) placed in the verification criteria, and it fails on the audited revision. The producer resolves a finding only by changing the candidate, and never weakens, skips or deletes the criterion. The auditor never produces product implementation and never merges. A verdict is subject-bound evidence that goes stale when the subject changes. A missing, stale or unresolved verdict precludes integration, and a verdict confers no authority.
2. Contract `l9.contract/independent-audit@1` in `semantics/contracts.yaml`. `source_invariants` are `L9-AUDIT-001`, `L9-CORRECTNESS-001`, `L9-VALIDATION-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001` and `L9-AUTH-001`. Outcomes are `accepted`, `rejected` and `unresolved`. It states D3, and it obliges consumers to integrate through exactly one declared integration path that checks a current verdict for the exact head. It names no tool, command, skill, path, host or adapter.
3. Runtime profile `l9.projection/auditor-execution@1` in `semantics/projection_profiles.yaml`. Class `runtime`, consumer `Cursor-Governance`, output `l9.projection.auditor-execution/v1`. It reuses the five coding-agent forbidden categories and their existing criteria. No composition profile.
4. Payload schema `semantics/auditor_execution_projection.schema.yaml`, registered in `semantics/generic_compiler_manifest.yaml#requires.artifact_schemas`.
5. Check RC-037 in `scripts/validate-semantics.py`, modelled on RC-028 and pinned by digest, with negative cases (RC-037-NEG). Under the repository convention those are the tests.
6. Digest cascade, following `.claude/skills/l9-projection-admission/references/registration-surfaces.md`.
7. `docs/semantic-foundation/v3.46.0/` (README, MANIFEST, RELEASE_VALIDATION, HASHES) marked ADDITIVE SUCCESSOR CANDIDATE, and ADR-043 with status Candidate.

## Scope and non-goals

Scope: stages 1–5 of the admission skill (DISCOVER, RECONCILE, PREPARE, QUALIFY, RELEASE CANDIDATE).

Non-goals:
- AUTHORIZE, ADMIT or CONFIRM.
- Writing `Accepted`, or flipping any status to admitted.
- Edits to Cursor-Governance.
- Changing any admitted profile, `pr-audit@1` and `contracts-conformance@1` included.
- A new actor or surface identity.

## Exclusive write paths

- `semantics/invariants.yaml`, `semantics/contracts.yaml`, `semantics/projection_profiles.yaml`
- `semantics/auditor_execution_projection.schema.yaml`, `semantics/generic_compiler_manifest.yaml`
- `scripts/validate-semantics.py`
- `docs/semantic-foundation/v3.46.0/`
- `docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md`, `docs/adr/README.md`
- `docs/candidates/auditor-execution-v1/` (added by CTO directive), including `rehearse.py`, `evidence/` and `schema-grammar-domain-contracts-conformance-v2/`
- `semantics/composition_profiles.yaml` and the `domain_contracts_conformance` /v2 payload schemas (added by D6); `semantics/domain_consumer_bindings.yaml` only if the validator requires it (it does not)
- Digest-cascade files touched: `semantics/capabilities.yaml` (RC-001), `semantics/lifecycle.yaml` (RC-002), `semantics/receipt_catalog.yaml` (RC-011). `semantics/contracts.yaml#derivation` (SC-004) is part of the contracts path above.

## Acceptance criteria and required tests

- `make validate check test` passes.
- RC-037 passes, and all RC-037-NEG cases fail closed at their intended field (30 at this draft).
- `python3 .claude/skills/l9-projection-admission/scripts/check_admission_closure.py --checkout . --subject docs/candidates/auditor-execution-v1/evidence/subject.json --admitted-base v3.45.0 --require released` exits 0 with verdict `RELEASED_CANDIDATE`.
- The subject digest from `discover_admission_subject.py` is reported on the pull request.
- The skill suite passes: `python3 -m unittest discover -s .claude/skills/l9-projection-admission/tests`.

## Merge method

The master merges, through `stack_safe_merge.py`. The lane never merges.

## Dependency closure

| Source | Selected by exact id |
|---|---|
| `invariants` | `L9-AUTH-001`, `L9-AUTH-002`, `L9-OWNER-001`, `L9-MONOTONIC-001`, `L9-PROMOTION-001`, `L9-DERIVED-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-DEGRADE-001`, `L9-PROV-001`, `L9-COORD-001`, `L9-COMPAT-001`, `L9-REVISION-001`, `L9-ADMISSION-001`, `L9-PROJECTION-001`, `L9-VALIDATION-001`, `L9-CORRECTNESS-001`, `L9-GLOBALIZATION-001`, `L9-AUDIT-001`, `L9-INTEGRATION-001`, `L9-HARD-001`, `L9-SCOPE-001` (23) |
| `contracts` | `l9.contract/` `authority-boundary@1`, `monotonic-subordination@1`, `admission-and-promotion@1`, `derived-artifact@1`, `evidence-and-receipt@1`, `assurance-and-verification@1`, `unknown-and-degradation@1`, `provenance-and-coordinate@1`, `projection@1`, `validation-and-correctness@1`, `independent-audit@1`, `revision-and-supersession@1`, `hard-constraint@1`, `conformance-resolution@1` (14) |
| `authority_model` | `$.agent_authority`, `$.human_authority`, `$.escalation_rules`, `$.admission_rules` |

`source_invariants` closure, which RC-037 enforces: every invariant cited by a selected contract is selected.
- `hard-constraint@1` cites `L9-HARD-001` and `L9-UNKNOWN-001`.
- `revision-and-supersession@1` cites `L9-REVISION-001`, `L9-ADMISSION-001` and `L9-COORD-001`.
- `conformance-resolution@1` cites `L9-CORRECTNESS-001`, `L9-VALIDATION-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-PROV-001` and `L9-UNKNOWN-001`.
- `independent-audit@1` cites its seven listed above.

## Consumer coordinates (Cursor-Governance)

| Coordinate | Value |
|---|---|
| Profile ref | `l9.projection/auditor-execution@1` |
| Output schema | `l9.projection.auditor-execution/v1` (`l9.schema/auditor-execution-projection@1`) |
| Source classes | `invariants` → `l9.source/invariants@1`; `contracts` → `l9.source/contracts@1`; `authority_model` → `l9.source/authority-model@1` |
| Profile digest | Filled in at admission |
| Admitted revision | Filled in at admission |

## Operator decisions, verbatim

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

D1–D5 were answered by the master CTO on 2026-12-01; the operator approved "all A". D6 was answered by the master on 2026-12-01.

## Rendered payload schemas (decision D7)

| Item | Value |
|---|---|
| Engine | `Quantum-L9/l9-semantic-compiler-engine@eeac5d28f9f1a44e72287190b9087d06aeb4d574` (0.10.0), the revision that rendered the admitted @1 domain schemas. It was fetched read-only into a disposable checkout; nothing was written to the engine. |
| Engine executable digest | `sha256:f8a444ddb191c254f7d90151f155e0db60599355606df19cf3d2ef4b108d3a95` (sha256 of `git archive <revision> src`) |
| Render command | `<engine>/.venv/bin/python docs/candidates/auditor-execution-v1/rehearse.py --disposable <new dir> --compiler-root <engine> --emit`; `--check` reproduces all 16 emitted files with 0 differing |
| Rehearsal base | Parentless commit `68a0686b39b39a4a63a6c19af33efd4afa296912`: HEAD's `semantics/` tree without the two `/v2` schemas |
| Rehearsal commits | G1 `483e7f619ca157eb2bc10f335b2ac6c4e53e276b`, G2 `f6ac29cd25ddf6ae665dc23630c366de5389602a`, R `7ae944f6f1f99addd25868f135be6ee2bf71baf8` |
| `semantics/domain_contracts_conformance_projection_v2.schema.yaml` | sha256 `d3d441714b8248ad5aec0192f1a4f0cd70d60f648e337086b8665142b6f3613a` (`l9.schema/domain-contracts-conformance-projection@2`) |
| `semantics/domain_contracts_conformance_composition_v2.schema.yaml` | sha256 `92095f3f9e3c36bd33358b9ecf4b386537656b74316c762597e2716408185f6d` (`l9.schema/domain-contracts-conformance-composition@2`) |
| Result | 5 grammars written, 0 inexpressible; synthesis produced the pair. Projections over 5 sources and 1 composition, each `pass`: coverage complete, `unresolved_criteria` empty, payload schema pass. Two producer runs were byte-identical (12 files). |
| Evidence | `evidence/rehearsal.json` (sha256 `4ea435c3…`), `evidence/synthesis.tar.gz`, `evidence/producer.tar.gz`; grammar pack in `schema-grammar-domain-contracts-conformance-v2/` |

## Producer rehearsal of `auditor-execution@1` (stage A)

Stage A addresses review finding 4747948521 on #286. `rehearse.py` runs the real producer for `l9.projection/auditor-execution@1` at the same engine (`eeac5d28`) and the same rehearsal R commit `7ae944f6f1f99addd25868f135be6ee2bf71baf8`:

- **Projections.** Three: `invariants`, `contracts`, `authority_model`. Each receipt is `pass` with coverage complete and empty `unresolved_criteria`. Every criterion passes, including `payload_schema`, `selection_equivalence`, and all five declared forbidden categories.
- **Independent verification.** The compiler's `verify-projection` accepts every artifact (exit 0).
- **Replay.** Two runs, byte-identical (6 files).
- **Negative controls.** Eight. Each tampers one verified artifact and recomputes its `projection_digest` with the compiler's `envelope_digest`, so a semantic criterion has to reject it rather than the digest check alone. The verifier refuses all eight:

| Control | Source | Verifier result |
|---|---|---|
| `drop-audit-invariant` | `l9.source/invariants@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |
| `drop-independent-audit-contract` | `l9.source/contracts@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |
| `inject-publication-authority` | `l9.source/authority-model@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |
| `retarget-profile` | `l9.source/invariants@1` | exit 2, `l9.semantic-compiler.error/REVISION_MISMATCH` |
| `stale-source-digest` | `l9.source/contracts@1` | exit 2, `l9.semantic-compiler.error/REVISION_MISMATCH` |
| `strip-audit-forbidden` | `l9.source/contracts@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |
| `strip-human-authority` | `l9.source/authority-model@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |
| `weaken-audit-invariant` | `l9.source/invariants@1` | exit 2, `l9.semantic-compiler.error/SEMANTIC_DIVERGENCE` |

Evidence: `evidence/auditor-producer.tar.gz`, plus `auditor_execution` in `evidence/rehearsal.json`.

## Admitted base for admission (decision D11)

| Item | Value |
|---|---|
| Flag | `--admitted-base v3.45.0`, passed to `discover_admission_subject.py` and to `check_admission_closure.py` |
| Reason | ADR-042, which admits v3.45.0, carries no decision reference. Default discovery therefore skips v3.45.0 and resolves the admitted base to v3.44.0 (`08b2d072651083011a708c1ffd07497fc0d0e6b3`), even with #284's status parser. Measured from v3.44.0, the subject would wrongly include `l9.source/domain-consumer-bindings@1`, which ADR-042 admitted. ADR-042 is not edited, and no new record is added for it. |
| Resolved base | `9257e4566fcb7c4e70c36ac03cf2779e302e68d0` (the v3.45.0 admission commit, PR #278). The verification gap stays in the report as `admitted_base.verification_gaps`: "ADR-042-manus-host-admission.md: the decision record carries no decision reference". |
| Scripts | The release-status parser of #284 (`fix/admission-status-parser`, head `cbfd9986821ae4e91e7c2326024376c140482549`), run read-only against this checkout. On `main` at `d0d2927`, before #284, `--admitted-base v3.45.0` fails: discovery returns UNRESOLVED ("v3.45.0 is not ADMITTED on d0d292721046"). After #284 merges, the in-tree scripts give the same result. |
| Discovery | `discover_admission_subject.py --checkout . --admitted-base v3.45.0 --write-subject evidence/subject.json` exits 0 with `status: pass` and no gaps. Subject: `L9-AUDIT-001`; `l9.contract/independent-audit@1`; `l9.projection/auditor-execution@1`; `l9.projection/contracts-conformance@2`; `l9.compose/contracts-conformance@2`; and the three payload schemas. `--declared` exits 0. |
| Closure | `check_admission_closure.py --checkout . --subject evidence/subject.json --admitted-base v3.45.0 --require released` exits 0 with verdict **`RELEASED_CANDIDATE`**. Registration, validator, release and scope pass, and `make` validate, check and test all exit 0. Admission fails only because the subject is not admitted. |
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

## Open items

1. **`contracts-conformance@1` closure (resolved by D6 and D12).**
   - What fails: `contracts-conformance@1` selects `$.contracts` whole, so it now includes `independent-audit@1`. Its enumerated invariant list does not select `L9-AUDIT-001`, and RC-034 DOMAIN-006 fails.
   - What the CTO ruled: no in-place amendment of `contracts-conformance@1`.
   - Who decides: the master chooses the resolution.
   - Resolution (D6): successor `@2` and `l9.compose/contracts-conformance@2`; @1 is pinned to its admitted catalog in RC-034.
2. **v3.45.0 lowercase status line (resolved by #284, superseded by #298, and D11; see Admitted base for admission).**
   - What happens: the v3.45.0 README reads `Release status: **admitted additive successor**`, so the admission tooling does not recognise v3.45.0 as admitted. It resolves the admitted base to v3.44.0 (`08b2d07`), and discovery also lists `l9.source/domain-consumer-bindings@1`, which ADR-042 admitted.
   - Why it is not fixed here: that release directory is immutable.
3. **`contracts-conformance@2` payload schemas (resolved by D7).** Rendered by the pinned compiler; see Rendered payload schemas.
4. **OPEN FINDING: the v3.45.0 evidence gap (owner: operator).**
   - What happens: ADR-042, which admits v3.45.0, carries no decision reference. Every discovery and closure run with `--admitted-base v3.45.0` reports it in `admitted_base.verification_gaps` as "ADR-042-manus-host-admission.md: the decision record carries no decision reference".
   - Why it is not fixed here: ADR-042 is an admitted, immutable record, and editing it is a hard stop for this lane (decision D11).
   - Who decides: the operator. The gap stays reported until the operator decides how the v3.45.0 decision reference is recorded.
5. **OPEN FINDING: audit findings that are not executable criteria (owner: operator).**
   - What happens: `L9-AUDIT-001` requires every audit finding to be an executable correctness criterion (a test). Today's audits also produced findings that are not tests, such as PR-body evidence gaps (F-298-1) and Cursor-Governance U1.
   - What it needs: after the auditor binding (G26), each such finding needs a testable form or a named exception.
   - Who decides: the operator.
6. **OPEN FINDING: verdict currency for docs-only changes and pure merges (owner: operator).**
   - What happens: under `L9-AUDIT-001`, a missing or stale verdict precludes integration. The law does not say what a docs-only change or a pure merge of `main` requires. MODE v6 carries the verdict to the new head when the trees are equal.
   - What it needs: the consumer binding must define both cases. This is design input for G26.
   - Who decides: the operator.

## Deferred: consumer-binding rows (CTO decision, acceptance check 18, option A)

Neither `semantics/domain_consumer_bindings.yaml` (seven rows: `manus@2`, `gar@2`, `strategic-planner@2`, `cursor@2`, `coding-agent@2`, `simple-plan@2`, `claude-code@3`) nor `strategy/alignment/agent_views.yaml` (three `global_profiles` rows: `cto`, `architect`, `coding_agent`) changes in this candidate. The reasons:

- ADR-043 (Deliberately excluded) puts no domain consumer binding in this release.
- ADR-043 (Blast radius) records that the binding catalog is not edited in this lane.
- D12 re-binds consumers at admission, not before it.
- Editing them would widen the subject and touch `l9.source/domain-consumer-bindings@1`, which v3.45.0 admitted.
- Live views must not point at an unadmitted @2: ADR-043 (Consumer coordinates) makes @2 usable only after admission and downstream confirmation.

The rows stay PENDING. Their executor at admission is the admission-record step together with the Cursor-Governance lanes G28 and G26.
