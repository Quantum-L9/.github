# FND-L1 — Foundation backlog remediation (Quantum-L9/.github)

Campaign `foundation-12-10`, Foundation CTO session `session_01X2K62JEPCnCdPGWqxz7JPJ`.
The builder holds no CTO, coordination, integration, admission or merge authority. Every
Foundation merge needs an explicit PR-specific operator instruction, and the CTO executes it.

## Scope (in order; stacking base for each is current `origin/main`)

1. **#352 PR-body gate.** Adopt Quantum-L9/.github#352 (`docs/campaigns-12-10-26`, head
   `17a420db`) and repair its body so `.github/workflows/pr-gates.yml` `check` passes, without
   changing the four analysis documents.
2. **#348 rebuild.** HOLD until CTO ASSIGN `[FND-A3]`. Rebuild as a registry-only candidate on
   current main: `semantics/repository_registry.yaml` (L9_Original_Repo lifecycle → retired),
   `scripts/validate-semantics.py` (`RC023_REPOSITORY_LIFECYCLES`) and its own
   `docs/semantic-foundation/<version>/` records, with regenerated HASHES. Carries nothing from #344.
3. **Autonomy activation successors.** Governing scope: Quantum-L9/Cursor-Governance
   `docs/campaigns/12-10-26/autonomy/03-…` and `04-pr-scope-activate-existing-l9-bounded-autonomy.md`
   at `2b7e557b18f729cf93e906a24d08011f56a5ff9e`. Activation, not development: five added
   selectors across two existing families.
   - `l9.projection/technical-coordination@2` (successor of @1; adds
     `$.terms.bounded_replanning` and `$.invariants[?(@.id=="L9-AUTONOMY-003")]`) and
     `l9.compose/technical-coordination@2` (behavior of @1 preserved).
   - `l9.projection/cursor-governance-operating-plane@3` (successor of @2; adds
     `$.terms.decision_resolution_class`, `$.terms.material_decision_escalation`,
     `$.terms.bounded_replanning`; no composition).
   - CTO ruling: the operating-plane@3 id belongs to this successor; the unadmitted,
     unregistered SV/Signal pack at the repository root is not touched.
   - **3a** (this lane's first publication): docs-only candidate pack at
     `docs/candidates/autonomy-activation-successors/`.
   - **3b** HOLD until CTO ASSIGN `[FND-A5]` (after #349 and G8 merge): apply on a fresh branch
     from `origin/main` through the l9-projection-admission PREPARE / QUALIFY / RELEASE CANDIDATE
     stages; stop at `--require released`. AUTHORIZE is the owner's.

Task 3 outranks task 2.

Non-goals: no `semantics/` edit outside tasks 2 and 3b; no `Accepted` admission record; no
other PR; no claim of universal runtime activation.

## Write paths

| Task | Paths |
|---|---|
| 1 | the PR #352 body only |
| 2 | `semantics/repository_registry.yaml`, `scripts/validate-semantics.py`, `docs/semantic-foundation/<assigned version>/**`, this file |
| 3a | `docs/candidates/autonomy-activation-successors/**`, this file |
| 3b | `semantics/projection_profiles.yaml` (appended profile block only), `semantics/composition_profiles.yaml`, the three payload schemas, `semantics/generic_compiler_manifest.yaml`, `scripts/validate-semantics.py` (DOMAIN_010 block only), `docs/semantic-foundation/<next version>/**`, `docs/adr/ADR-0NN-*.md`, `docs/adr/README.md` |

## Acceptance

- **#352:** every check-run at the live head is success or skipped; `pr-gates.yml` `check`
  passes; the four documents are byte-identical to `17a420db`.
- **Autonomy (doc 04 §7):** the six records L9-AUTONOMY-001/002/003,
  `decision_resolution_class`, `material_decision_escalation` and `bounded_replanning` (and
  `bounded_autonomy`) are byte-unchanged; TC@2 and operating-plane@3 carry exactly the five added
  selectors and every predecessor selection; compose TC@2 behavior and forbidden categories
  equal @1; schemas and registrations resolve; `make validate check` and required CI pass;
  `discover_admission_subject.py --declared` exits 0; `verify_admission_evidence.py
  --require released` passes at 3b; the diff contains nothing unrelated.
- **#348 (when assigned):** the diff against main touches only the task-2 write paths;
  `scripts/validate-semantics.py` and `make check` pass; HASHES regenerated and verified; no file
  from #344 is present; the release version equals the one the CTO assigns.
