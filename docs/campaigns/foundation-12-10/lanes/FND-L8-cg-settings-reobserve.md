# FND-L8 · re-observe Cursor-Governance settings (M-ASN-FND-174)

CTO ASSIGN as received, verbatim:

CTO ASSIGN [FND-L8, M-ASN-FND-174, LOW priority, after the R4b HELD PR is green].

Background: the CI CTO's settings-apply dry run for the Cursor-Governance merge-queue restore was refused by your #550 drift guard. CG's live rulesets[main-protection] changed at 2026-12-12T01:06:26Z, after the declaration was observed at 2026-12-11T20:08:37Z. The plan diff is two rules:
- (a) `deletion`, which live lacks;
- (b) `merge_queue`.

Task:
1. Work in a fresh worktree from origin/main (agent_worktree_start.sh --agent-id fnd-l8 --task-id cg-settings-reobserve).
2. Re-observe settings/repos/Cursor-Governance.yml with the existing observation tooling, refreshing `observed.at`. Do not hand-edit the timestamp.
3. Keep BOTH the `deletion` rule and `merge_queue` as declared. Deletion protection on main is a safety rule; do not drop it to match live.
4. In the PR body, name what changed at 01:06:26Z: read the org audit log via `gh api` if that endpoint is reachable from this session. Otherwise write UNKNOWN and quote the API's refusal text.
5. Publish via PR_REMEDIATE=1 make pr, titled "HELD — do not merge: re-observe Cursor-Governance settings (keep deletion + merge_queue)". Get it green and clean.
6. Send me ONE line: PR, head, and the expected dry-run diff, which must be exactly those two rules.

The operator merges it; CI then re-runs the dry run and applies only that two-rule diff. Do not dispatch settings-apply yourself, and do not touch l9-repo-template.

## Record (builder, 2026-12-12)

Observation tooling. `.github` has no observation script: `settings/README.md`
says the files hold observed live values, and no repository in the organization
carries an observe or populate tool. The only reader of live settings is the
engine itself, `tools.l9_settings` in Quantum-L9/l9-ci-core. The observation
was its read-only `plan` stage, run at l9-ci-core `origin/main` 39f4fd5 (which
contains the #550 drift guard) against this file, started at
2026-12-12T01:58:35Z (`date -u` captured immediately before the run).
`observed.at` is that start time. It was written into the file from the
recorded run, since no tool writes the field.

Observation result (plan at 01:58:35Z, declaration unchanged):

- `unreadable: []`: every declared setting was read.
- `changes: []`, `drift`: one entry, `rulesets[main-protection]` live changed
  at 2026-12-12T01:06:26.729Z, after the 2026-12-11T20:08:37Z observation.
- The withheld change was exactly two added rules, `deletion` and
  `merge_queue`. Every other declared value (visibility, merge settings,
  Actions, environments, every other rule parameter) equals live.

Plan after the refresh (same engine, read-only): `drift: []`, `refused: 0`,
`unreadable: []`, one change, `rulesets[main-protection]`, adding exactly
`deletion` and `merge_queue` and removing nothing.

What changed at 01:06:26Z. Live main-protection (ruleset 20855699, updated
2026-12-12T01:06:26.729Z) no longer has the `deletion` rule that it had at the
2026-12-11T06:57:12Z apply and at the 20:08:37Z observation. Who or what made
the change is UNKNOWN. Both readers were refused:

- Org audit log, `GET orgs/Quantum-L9/audit-log`: "This GitHub API path is not
  available: sessions are bound to their configured repositories. Use
  repository-scoped endpoints (repos/{owner}/{repo}/...)." (HTTP 403)
- Ruleset history, `GET repos/Quantum-L9/Cursor-Governance/rulesets/20855699/history`:
  "Resource not accessible by integration" (HTTP 403)
