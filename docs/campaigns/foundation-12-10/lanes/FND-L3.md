# FND-L3 — Planner consumer binding convergence (Quantum-L9/.github)

Campaign `foundation-12-10`, Foundation CTO session `session_01X2K62JEPCnCdPGWqxz7JPJ`.
The builder holds no CTO, coordination, integration, admission or merge authority. Every
Foundation merge needs an explicit PR-specific operator instruction.

## Scope

This lane is the `.github`-side successor of `l9.domain-consumer-binding/strategic-planner@1`, as an
exact-subject **candidate**: a docs-only PR from current `origin/main`. Governing scope:
Quantum-L9/Cursor-Governance `docs/campaigns/12-10-25/planner-agent/04-…` (A2, C2) and
`01-…` (the 14 migration selections). `05-…` is Cursor-Governance-side and outside this lane.

1. Read @1 (`semantics/domain_consumer_bindings.yaml` ~:133-166) and the admitted Planner profiles.
2. Draft the successor: keep `consumer.identity: strategic-planner`, name `l9-strategic-plan`,
   resolve the entrypoint and `skill_version` per doc 04 C2, keep the projection selections, and
   disposition all 14 omissions by admitted meaning, or list them as OWNER DECISION.
3. Predict the subject with `discover_admission_subject.py` in a scratch tree with the delta
   applied, run `make validate` there, and record that RC-034 passes.

The apply into shared files is a later CTO ASSIGN.

Non-goals: no Meta-Planner, no new repository, no new strategic primitive, domain, pattern or
projection machinery; no `semantics/` or `scripts/` edit; no release version; no admission record.

## Write paths

`docs/candidates/planner-binding/**`, this file.

## Acceptance

- The successor keeps the predecessor's consumer identity and every predecessor selection, or
  gives each one a disposition by an admitted record or an explicit OWNER DECISION.
- RC-034 passes for the candidate (identity kept, `l9-strategic-plan` named, `skill_version`
  present once pinned).
- No new strategic primitive, repository or Meta-Planner.
- The predicted subject is reproducible from committed files (`tools/witness.sh`). In the scratch
  tree, `make validate` has no failure other than the release-hash pin SC-008, which only a
  CTO-sequenced release clears. CI is green at the live head.
