# Lane spec: auditor-execution-v1

| Field | Value |
|---|---|
| Lane id | `auditor-profile-01/L1-semantics` |
| CTO session | `session_017xwbxwwt3vXzKi2TLeyo2b` |
| Master session | `session_017xwbxvaCHZNqUUPmnzzuNf` |
| Repository | `Quantum-L9/.github` (write, lane repository); `Quantum-L9/Cursor-Governance` (read-only) |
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
- `docs/candidates/auditor-execution-v1/` (added by CTO directive)
- Digest-cascade files touched: `semantics/capabilities.yaml` (RC-001), `semantics/lifecycle.yaml` (RC-002), `semantics/receipt_catalog.yaml` (RC-011). `semantics/contracts.yaml#derivation` (SC-004) is part of the contracts path above.

## Acceptance criteria and required tests

- `make validate check test` passes.
- RC-037 passes, and all RC-037-NEG cases fail closed at their intended field (25 at this draft).
- `python3 .claude/skills/l9-projection-admission/scripts/check_admission_closure.py --checkout . --subject subject.json --require released` exits 0 with verdict `RELEASED_CANDIDATE`.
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

All were answered by the master CTO on 2026-12-01; the operator approved "all A".

## Open items

1. **`contracts-conformance@1` closure.**
   - What fails: `contracts-conformance@1` selects `$.contracts` whole, so it now includes `independent-audit@1`. Its enumerated invariant list does not select `L9-AUDIT-001`, and RC-034 DOMAIN-006 fails.
   - What the CTO ruled: no in-place amendment of `contracts-conformance@1`.
   - Who decides: the master chooses the resolution.
   - State until then: RC-034 stays red and the gate stays closed.
2. **v3.45.0 lowercase status line.**
   - What happens: the v3.45.0 README reads `Release status: **admitted additive successor**`, so the admission tooling does not recognise v3.45.0 as admitted. It resolves the admitted base to v3.44.0 (`08b2d07`), and discovery also lists `l9.source/domain-consumer-bindings@1`, which ADR-042 admitted.
   - Why it is not fixed here: that release directory is immutable.
