LANE TASK — FND-L8 · Settings-as-code correction (Cursor-Governance regression) and recurrence guard
CTO: session_017xwbxxRetfs6tkPoyirMe6 · campaign foundation-12-10 · operator-launched session.
Lane repositories (push): Quantum-L9/.github (declaration), Quantum-L9/l9-ci-core (applier engine tools/l9_settings). Read-only: Cursor-Governance, l9-repo-template (.github/workflows/settings-apply.yml).
First commit of the .github PR: docs/campaigns/foundation-12-10/lanes/FND-L8.md = this task block verbatim.

FACTS (CTO, 2026-12-11; verify)
- .github settings/repos/Cursor-Governance.yml was populated from live state at 2026-11-20 and never refreshed.
- Cursor-Governance's merge queue is a governed fact: Cursor-Governance ops/config/merge-queue.json lists Quantum-L9/Cursor-Governance main (and .github main); CANONICAL_LAW §6.2.17.
- settings-apply (l9-repo-template run 48732281055, schedule, 2026-12-11T06:56Z, success) and live ruleset main-protection updated_at 2026-12-11T06:57:12Z: live main-protection now equals the stale declaration and carries no merge_queue rule. Inference to confirm from the run's plan output: the applier overwrote post-11-20 live changes (merge queue, possibly more) with the stale file. Runs 12-08..12-10 failed; 12-10 dispatch succeeded.
- .github's own repo ruleset "merge-que" (29021788) is disabled while merge-queue.json lists .github main; .github has no settings/repos file.
- URGENT (CTO-verified 19:31Z): Cursor-Governance is now PUBLIC (operator change ~19:02Z), the declaration says visibility: private, and settings-apply's schedule (cron "41 6 * * *", 06:41Z ≈ 01:41 EST) APPLIES (dry_run false on schedule). Unguarded, the next scheduled run will flip Cursor-Governance back to private and keep the merge queue removed.

SCOPE
0. FIRST, before 00:30 EST (05:30Z): confirm from the declaration and the settings-apply schedule whether the next scheduled run will re-apply the stale Cursor-Governance.yml (visibility private, merge queue removed). If it will, write CTO-BLOCKER with the exact single-step operator guard that prevents it (for example disabling that workflow's schedule, or narrowing the run to exclude Cursor-Governance), naming the repository, workflow and exact action. You never perform the guard yourself.
1. Root cause (first CTO-STATUS): from run logs/plan and ruleset history, list every live setting the 06:56Z apply changed, with before/after. Name the intended state for each from governed sources (merge-queue.json, CANONICAL_LAW, operator decisions), never from preference.
2. .github PR: correct settings/repos/Cursor-Governance.yml to the intended state (set visibility to the live public value the operator chose; restore merge_queue on main-protection with the parameters the governed sources fix; anything undetermined stays UNKNOWN, never guessed); refresh observed.at; ops/validate-settings.py and make validate pass. If .github itself should be declared, raise it as CTO-QUESTION with the evidence (merge-que disabled vs merge-queue.json).
3. l9-ci-core PR (recurrence guard). l9-ci-core belongs to the CORE/CI CTO: its merge is that CTO's, and the master CTO coordinates; record that coordination note in the PR. The guard: the applier must fail closed instead of writing when a managed live ruleset/setting changed after the declaration's observed.at and differs from the declaration (drift = report + refuse that repository, never overwrite). dry_run plan prints the drift. Tests: stale-declaration overwrite is refused; matching declaration applies; UNKNOWN never written. No weakening of the applier's existing protections.
4. Restoration plan: exact steps for the operator to bring live Cursor-Governance back (settings-apply workflow_dispatch, dry_run=true first, plan must show only the intended delta, then dry_run=false), written into FND-L8.md. You never run a non-dry apply.

DEPENDENCIES: all steps start immediately. The .github PR and l9-ci-core PR are independent; the restore runs after the .github declaration merges (Founder).

ACCEPTANCE: root-cause table with evidence; declaration diff limited to Cursor-Governance.yml + FND-L8.md; validator green; Core guard tests fail on current Core main and pass with the fix; both PRs CI green; restore plan exact.

PUBLICATION: one PR per repository via PR_REMEDIATE=0 make pr (l9 pr from each checkout).
PROHIBITED: any live settings mutation, workflow dispatch with dry_run=false, ruleset API writes, bypass-actor changes, relaxing required checks, editing l9-repo-template, merging.

---

## Record (builder, 2026-12-11)

### Step 0: next scheduled run

Resolved without an operator guard. l9-repo-template #105 ("scheduled run is
plan-only until FND-L8 (temporary)") merged 2026-12-11T19:53:59Z. On its main,
`.github/workflows/settings-apply.yml` passes
`dry-run: ${{ github.event_name != 'workflow_dispatch' || inputs.dry_run }}`,
so the 06:41Z schedule plans only. #105 names its own revert: once this
declaration is corrected.

### Step 1: root cause (evidence)

Run 48732281055 (l9-repo-template, `schedule`, 2026-12-11T06:56:44Z, head
`012f5c96`), job 149804251478, Core `75a521f8`, stage `apply`, `dry-run: false`.
Log lines 06:57:12.7256Z–.7269Z (plan) and .7286Z–.7299Z (`applied ~`). Every
write landed on Quantum-L9/Cursor-Governance; the other three repositories
planned no change. Live main-protection (ruleset 20855699) `updated_at`
2026-12-11T06:57:12.248Z matches. Ruleset version history is unreadable on
this surface (`rulesets/20855699/history`: HTTP 403).

| Setting | Before (live) | After (applied) | Intended | Source |
|---|---|---|---|---|
| visibility | public | private | public | operator (public again at 2026-12-11T19:02:32Z, repo `updated_at`) |
| merge.allow_auto_merge | true | false | UNKNOWN | no governed source; §6.2.17 governs the enqueue route, not this flag |
| main-protection `merge_queue` rule | MERGE, ALLGREEN, build 15, min 1, max 30, wait 2, timeout 40 | removed | present: MERGE, ALLGREEN, build 15, min 1, max 30, wait 2, timeout 40; strict stays ON | presence: `ops/config/merge-queue.json` (CG main), CANONICAL_LAW §6.2.17 / operator M10 (MERGE). Every parameter: the pre-apply live value on the left side of run 48732281055's `rulesets[main-protection]` plan line (06:57:12.7268Z), which also shows `strict_required_status_checks_policy: true`. CTO ANSWER 2026-12-11 21:00Z: restore the operator's last live configuration (option b), not runbook §3 values |
| main-protection `deletion` rule | absent | present | present (unchanged from live) | no governed source for removal; runbook §3 (12-01) records it present |
| main-protection `require_extra_approval_for_unattributed_changes` | false | true | true (unchanged from live) | no governed source |

Mechanism: the applier treats every live difference as drift to converge. It
had no notion of a declaration older than the live change. The declaration was
observed 2026-11-20, and the queue (activated after 2026-12-01, M10) and later
operator changes postdate it. Runs 12-01..12-10 (schedule) failed before this
one; the 12-10 dispatch and the 12-11 schedule succeeded and wrote.

Recurrence guard: Quantum-L9/l9-ci-core#550. A write to a managed live object
whose `updated_at` is later than `observed.at` refuses the whole repository and
prints the drift. It reaches settings-apply only when l9-repo-template's Core pin
moves to a commit containing it.

Pre-check (builder, 2026-12-11 ~21:05Z, read-only): Core #550's engine
(`python3 -m tools.l9_settings … --repository Cursor-Governance plan`) against
live state with this declaration planned exactly one change:
`PUT rulesets[main-protection]`, live rules `non_fast_forward, pull_request,
required_status_checks, deletion` → declared rules, the same plus `merge_queue`.
drift `[]`, unreadable `[]`, refused `[]`. No write was made.

### Step 4: restoration plan (operator; after this PR merges)

Nothing here is run by an agent. Each step names the repository, workflow and
exact action.

1. Confirm this PR is merged on Quantum-L9/.github `main` (the settings-runner
   checks out `.github` main).
2. Quantum-L9/l9-repo-template → Actions → "Settings apply"
   (`.github/workflows/settings-apply.yml`, workflow 425343175) → Run workflow
   on `main` with `dry_run` = true and `repo` = `Cursor-Governance`.
3. Read the plan in the run summary. It must contain exactly one change line:
   `~ Quantum-L9/Cursor-Governance rulesets[main-protection]: …` whose right-hand
   side differs from live only by the added `merge_queue` rule with the merge
   method, grouping strategy and numeric parameters this declaration states. No
   `visibility` line (live public = declared public), no `merge.*` line
   (allow_auto_merge is UNKNOWN), no Unreadable section. Notes may list the
   unmanaged org ruleset and the `actions.access_level` public-repository note.
   If any other change line appears, stop: live moved after `observed.at`,
   so re-observe the declaration first.
4. Run the same workflow again with `dry_run` = false and `repo` =
   `Cursor-Governance`. The job log must show one `applied ~ … rulesets[main-protection]` line.
5. Verify read-only: `GET repos/Quantum-L9/Cursor-Governance/rulesets/20855699`
   carries a `merge_queue` rule with the declared parameters; `GET
   repos/Quantum-L9/Cursor-Governance` shows `visibility: public`.
6. Only after step 5: revert l9-repo-template #105 (its own revert note) so the
   schedule applies again.
7. `allow_auto_merge` remains a separate decision. To set it, declare the value
   in this file through a PR, then repeat steps 2–5.

### .github merge queue (CTO directive, evidence and candidate only)

Evidence (read 2026-12-11 ~20:25Z):

- `.github` is declared: `settings/repos/.github.yml` (observed 2026-11-20). It
  lists only the ruleset "Code Quality Copilot review for default branch".
- Live ruleset `merge-que` (29021788): created 2026-12-08T13:37:10Z, updated
  2026-12-09T19:23:57Z, `enforcement: disabled`, target `~DEFAULT_BRANCH`.
  Rules: `pull_request` (0 approvals, thread resolution false, merge/squash/rebase)
  and `merge_queue` (MERGE, ALLGREEN, build 5, min 1, max 20, wait 0, timeout 60).
  Active rules on `main` are only the org ruleset 21895545 (`workflows`,
  `required_status_checks`).
- settings-apply never wrote it. The 12-10 19:09Z dispatch (dry run) and the
  12-11 06:56Z apply both log "Quantum-L9/.github ruleset 'merge-que' is not
  declared (left alone)". The engine never writes an undeclared ruleset, and no
  settings-apply run exists near 12-09 19:23Z (schedule runs 12-09 06:56Z and
  12-10 06:57Z failed). Who disabled it is UNKNOWN: ruleset history returns HTTP 403 here.

Candidate declaration (NOT committed to `settings/`, never applied), appended to
`settings/repos/.github.yml` `rulesets:` with `observed.at` refreshed:

```yaml
- name: merge-que
  target: branch
  enforcement: active
  conditions:
    ref_name:
      exclude: []
      include:
      - ~DEFAULT_BRANCH
  rules:
  - type: pull_request
    parameters:
      required_approving_review_count: 0
      dismiss_stale_reviews_on_push: false
      required_reviewers: []
      require_code_owner_review: false
      dismissal_restriction:
        enabled: false
        allowed_actors: []
      require_last_push_approval: false
      required_review_thread_resolution: false
      require_extra_approval_for_unattributed_changes: false
      allowed_merge_methods:
      - merge
      - squash
      - rebase
  - type: merge_queue
    parameters:
      merge_method: MERGE
      max_entries_to_build: 5
      min_entries_to_merge: 1
      max_entries_to_merge: 20
      min_entries_to_merge_wait_minutes: 0
      grouping_strategy: ALLGREEN
      check_response_timeout_minutes: 60
  bypass_actors: []
```
