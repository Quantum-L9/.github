# Lane spec — app-token environment for the two dormant org-wide workflows (app-token-environment-v1)

| Field | Value |
| --- | --- |
| Lane | `D19-app-token-environment` (pool agent `auditor-profile-01`) |
| CTO session | `session_017xwbxwwt3vXzKi2TLeyo2b` |
| Repository | `Quantum-L9/.github` |
| Base | `origin/main` @ `d0d292721046cc5e6e5083ee798aa652728d9af1` |
| Branch | `agent/d19/app-token-environment` |
| Audit | L5 publishes a failing test first (`audit/d19-app-token-environment`); this branch merges it unedited and makes it pass; L5 audits the result |
| Merge | **The operator's.** This turns two org-wide mutating workflows back on. Built and audited only (D19 = A). |

## Problem (evidence, L5 REST read at 2026-12-01T12:07Z, re-read here)

| Workflow | Runs ever | Successes ever | Failure since |
| --- | --- | --- | --- |
| `.github/workflows/sync-labels-all.yml` | 16 (all `schedule`) | **0** | 2026-08-17 |
| `.github/workflows/enforce-policies.yml` | 113 (99 `push`, 14 `schedule`) | **0** | first run 2026-08-10; scheduled since 2026-08-26 |

Both fail at `actions/create-github-app-token` with `The 'client-id' (or deprecated 'app-id') input must be set to a non-empty string`. Their jobs read `vars.GOVERNANCE_APP_ID` and `secrets.GOVERNANCE_APP_PRIVATE_KEY` (`sync-labels-all.yml:37-38`, `enforce-policies.yml:32-33`) but declare no `environment:`, and those two values exist only in the `governance-distribution` environment. `secret-drift.yml:49` and `registry-completeness.yml:45` declare `environment: governance-distribution` and resolve the App (id 4562073).

The 99 `push` failures of `enforce-policies.yml` are the earlier invalid-YAML zero-second failures recorded in its own comment (lines 41-43); they are not this defect.

**Neither workflow has ever completed once. Its first successful run is the first enforcement ever, not a resumption.**

## Change

1. `sync-labels-all.yml` job `sync` and `enforce-policies.yml` job `enforce`: add `environment: governance-distribution`, the same binding `secret-drift.yml` and `registry-completeness.yml` use.
2. `app-id:` → `client-id:` in the token steps of `sync-labels-all.yml`, `enforce-policies.yml`, `secret-drift.yml` and `continuous-sync.yml` (evidence in §3). The value is unchanged: `${{ vars.GOVERNANCE_APP_ID }}`. After this change no workflow in the repository passes `app-id:`.

`continuous-sync.yml` joined the lane by CTO answer on #294: L5's merged test requires `client-id` in every `create-github-app-token` step, and `continuous-sync.yml:75` was the last `app-id:`. Its job `sync` is manual only (`workflow_dispatch`; no schedule, no push), **already declares `environment: governance-distribution` (`:68`)**, and mints the seeder App token with `owner: Quantum-L9` (`:72-77`) to detect governance-file drift across the org: Preview (`dry_run: true`, the default) reports drift and writes nothing; Apply opens one reviewable PR per drifted repository. Only the input name at `:75` changes, so its behavior and when it runs do not.

Nothing else in any workflow changes. No workflow is dispatched by this lane.

## 1. What each workflow's first successful run changes across the org

Target set, both workflows (same filter, `sync-labels-all.yml:65-71`, `enforce-policies.yml:98-104`): every `Quantum-L9` repository from `GET /orgs/Quantum-L9/repos?type=all` that is not archived, not a fork, and not `.github`. On the last recorded listing (`ops/fixtures/org-listing-2026-11-17.json`: 61 repositories, 1 archived, 0 forks) that is **59 repositories**. The live count at the run's time is whatever the org holds then (UNKNOWN here: `orgs/Quantum-L9/repos` is not reachable from this session).

### 1a. `sync-labels-all.yml` — Monday 09:30 UTC (`cron: "30 9 * * 1"`)

| Item | Effect |
| --- | --- |
| Repositories | the target set above (59 on the 2026-11-17 listing) |
| Labels | the 35 labels parsed from `.github/labels.yml` by `ops/label-taxonomy.js`: `type:bug`, `type:feature`, `type:task`, `type:incident`, `sev:S1`–`sev:S4`, `sev:untriaged`, `priority:P0`–`priority:P3`, `scope:S`, `scope:M`, `scope:L`, `scope:XL`, `needs:triage`, `needs:info`, `needs:external`, `pinned`, `stale`, `advisory`, `regression`, `breaking`, `dependencies`, `env:prod`, `area:ci`, `area:governance`, `area:ops`, `area:issue-templates`, `area:community-health`, `area:ci-self`, `security:possible-leak`, `good first issue` |
| Created | each of the 35 a repository does not have (`POST …/labels`) |
| Updated | each of the 35 a repository already has (HTTP 422 on create): its **color and description are overwritten** with the taxonomy's (`PATCH …/labels/{name}`) — a repository-local color or description on a same-named label is lost |
| Renamed | none |
| Deleted | **none** (additive only, `sync-labels-all.yml:3`); labels outside the taxonomy are left alone |
| Failure handling | a failed update or a non-422 create error is counted as `skipped`; it does not fail the run |

Dry run: dispatch only (`workflow_dispatch`, input `dry_run: true`; default is **false**). It makes no write but reports only `dry-run` per repository: it does **not** list which labels would be created or overwritten. Invoke after merge, from `main`:

```
gh api -X POST repos/Quantum-L9/.github/actions/workflows/sync-labels-all.yml/dispatches \
  -f ref=main -f 'inputs[dry_run]=true' [-f 'inputs[repo_filter]=<substring>']
```

A scheduled run always applies.

### 1b. `enforce-policies.yml` — Wednesday 13:00 UTC (`cron: "0 13 * * 3"`)

**A scheduled run writes.** `DRY_RUN: ${{ inputs.dry_run || 'false' }}` (`enforce-policies.yml:49`): a scheduled run has no inputs, so `DRY_RUN` is `false`. Only a manual dispatch defaults to `dry_run: true`.

Per repository, unless it carries `.l9/no-policy-enforcement` (read fail-closed: an unreadable marker blocks the repository and fails the run, `:116-133`):

**Settings (written).** It reads `GET /repos/Quantum-L9/{repo}` and, for each key of `policies/repo-settings.yml` `defaults` merged with that repository's `overrides`, except `default_branch` (`:152`), compares and, if different, `PATCH /repos/Quantum-L9/{repo}` with the expected value:

| Setting | Org default | Overrides | Effect where a repository differs |
| --- | --- | --- | --- |
| `has_issues` | `true` | — | enables Issues |
| `has_wiki` | `false` | `true` for `Quantum-Website-Cursor`, `quantum-dashboard` | **disables the wiki** elsewhere |
| `has_projects` | `false` | `true` for `l9-assurance` | **disables Projects** elsewhere |
| `allow_squash_merge` | `true` | — | enables squash merge |
| `allow_merge_commit` | `false` | `true` for `l9-assurance` | **disables merge commits** elsewhere |
| `allow_rebase_merge` | `false` | — | **disables rebase merge** everywhere |
| `delete_branch_on_merge` | `true` | — | head branches are deleted on merge |
| `allow_auto_merge` | `false` | — | **disables auto-merge** everywhere |
| `has_vulnerability_alerts` | `true` | — | see the defect below: reported as drift on every repository, every run |
| `default_branch` | `main` | — | skipped, never changed |

Which of the 59 repositories currently differ, and in which setting, is UNKNOWN from this session (it can read only this repository). For reference, `Quantum-L9/.github` itself (excluded from the target set) currently reads `allow_merge_commit: true`, `allow_rebase_merge: true`, `delete_branch_on_merge: false`, `has_projects: true`, `has_wiki: true`. If other repositories match it, the first run turns their merge commits, rebase merges, wiki and Projects off and turns branch deletion on.

**Mandatory files (report only).** For each entry of `policies/mandatory-files.yml` (`.github/CODEOWNERS` or root `CODEOWNERS`, `.github/dependabot.yml`, `.github/workflows/governance.yml`, `README.md`), after class waivers from `policies/repo-classes.yml`, it reports `missing:` or `unverified:` in the job summary. It writes no file and opens no PR (`mandatory-files.yml:3-4`). `Cursor-Governance` is exempt (`exceptions`).

Dry run: dispatch, `dry_run: true` (the dispatch default). It writes nothing and lists, per repository, each drifting setting as `key=actual→expected`, plus the file findings. This is the plan to read before the first scheduled run:

```
gh api -X POST repos/Quantum-L9/.github/actions/workflows/enforce-policies.yml/dispatches \
  -f ref=main -f 'inputs[dry_run]=true' [-f 'inputs[repo_filter]=<substring>']
```

#### Pre-existing defect found while reading it (not changed by this lane)

`has_vulnerability_alerts` is not a field of the `GET /repos/{owner}/{repo}` response (verified on `Quantum-L9/.github`: the key is absent). So `current.data.has_vulnerability_alerts !== true` holds for every repository on every run: the dry run reports `has_vulnerability_alerts=undefined→true` everywhere, and an applying run sends it in the PATCH and reports `settings fixed: has_vulnerability_alerts` whatever the true state. Dependabot alerts are read and enabled through `GET`/`PUT /repos/{owner}/{repo}/vulnerability-alerts`. CodeRabbit raised the same defect on #294 (Major, `enforce-policies.yml:167-168`).

**Known defect and merge-sequencing dependency (CTO answer on #294).** The fix is not in this PR: it goes to the master as its own lane, with a failing test first. Because this PR is what makes the defect reachable (it lets enforce-policies run), **#294 must not merge before that fix lands, unless the operator explicitly accepts merging with the defect.**

## 2. Does `governance-distribution` require approval for, or block, scheduled runs?

**UNKNOWN from the API.** `GET /repos/Quantum-L9/.github/environments/governance-distribution` and `GET /repos/Quantum-L9/.github/environments` are refused through this session's proxy (HTTP 403, "Access to this GitHub API path is not permitted through this proxy"). The operator reads the protection rules (required reviewers, wait timer, deployment branches and tags) at:

`https://github.com/Quantum-L9/.github/settings/environments` → `governance-distribution`

or `gh api repos/Quantum-L9/.github/environments/governance-distribution --jq '.protection_rules, .deployment_branch_policy'`.

Indirect evidence (observed, not the rules themselves): `registry-completeness.yml` binds the same environment on a daily schedule from `main`. Its scheduled run 46585696698 (2026-12-01T05:48:47Z) has an empty approvals list (`GET …/actions/runs/46585696698/approvals` → `[]`), its job started 3 s after it was created, it succeeded, and it recorded deployment 8187495199 to `governance-distribution` on `main`. Its previous scheduled runs show the same pattern daily since at least 2026-11-26. So scheduled runs from `main` have not waited for approval or been blocked to date. A required-reviewer rule added later would pause both workflows' scheduled runs until approved.

## 3. `app-id` → `client-id` evidence

Pinned action in all four workflows: `actions/create-github-app-token@64ab729a6294000f5aa4a4bc0b73d1f32bc45510` (`# v3.3.0`).

- `action.yml` at that sha declares `client-id` ("GitHub App Client ID", `required: false`) and `app-id` ("GitHub App ID", `required: false`, `deprecationMessage: "Use 'client-id' instead."`).
- The code that runs (`runs.main: dist/main.cjs`) reads `const clientId = getInput("client-id") || getInput("app-id");` (`dist/main.cjs:24219`) and passes it as `createAppAuth({ appId: clientId, … })` (`dist/main.cjs:24001`); source `main.js:21`, `lib/main.js:36-37`.

Both inputs therefore reach the same parameter. Moving `${{ vars.GOVERNANCE_APP_ID }}` from `app-id` to `client-id` is behavior-identical and removes the deprecation warning. The variable still holds the numeric App ID: `@octokit/auth-app` accepts an App ID or a Client ID as `appId`. Renaming the variable to a Client ID is not needed and is out of scope.

## Scope

Exclusive write paths:

- `.github/workflows/sync-labels-all.yml`
- `.github/workflows/enforce-policies.yml`
- `.github/workflows/secret-drift.yml` (the `client-id` rename only)
- `.github/workflows/continuous-sync.yml` (the `client-id` rename at `:75` only; CTO answer on #294)
- `docs/candidates/app-token-environment-v1/**`
- L5's guard test, merged unedited from `audit/d19-app-token-environment`

Non-goals: no workflow is dispatched; `registry-completeness.yml` and every other workflow untouched; no `semantics/` file; no change to `policies/*.yml`, `.github/labels.yml` or the scripts the workflows call; the `has_vulnerability_alerts` defect is reported, not fixed; no merge.

## Acceptance criteria

- A1 Both token-minting jobs declare `environment: governance-distribution`.
- A2 No `app-id:` input remains in any workflow; the four token-minting workflows pass `client-id: ${{ vars.GOVERNANCE_APP_ID }}`.
- A3 L5's test passes, merged unedited.
- A4 `make validate` and `make check` exit 0; the starter suite (`bash ops/validate-starters.sh` after `make setup`) passes; actionlint is clean.
- A5 CI green on everything the lane can affect; `Analyze (central Core)` reported as blocked-by-Core.

## Merge sequencing

- The `has_vulnerability_alerts` fix (its own lane) lands first, or the operator explicitly accepts #294 without it (§1b).
- Dependabot #282 bumps `create-github-app-token` from `64ab729a…` (v3.3.0) to `f418cff3…` (v3.4.0) in five workflows, four of them in this PR. L5's test records only `64ab729a` in `APP_TOKEN_PINS` and fails closed on any other pin. The master decides the order between #282 and #294.

## Decisions

- **D19:** A — build and audit; the merge is the operator's, because it turns two org-wide mutating workflows back on after about three months dormant.
- L-1 `client-id` rename taken (§3): the pinned action supports it and maps it to the same parameter.
- L-3 `continuous-sync.yml:75` renamed in this lane (CTO answer on #294): the same concern, required by L5's test.
- L-4 `has_vulnerability_alerts` not fixed here (CTO answer on #294): a separate lane, and a merge-sequencing dependency of this PR.
- L-2 The environment protection rules are recorded as UNKNOWN with the operator's path (§2), not inferred from the indirect evidence.

## Amendment (2026-12-08): #282's pins and the scheduled-mutation HOLD

From the Foundation CTO's instructions (FND-D1920):

- **Pins.** The four workflows in this PR now pin `create-github-app-token@f418cff3…`
  (v3.4.0). Their lines are byte-identical to #282's, so #282 and this PR merge cleanly
  in either order. #282 still merges first; it alone carries the `actions/attest` v3.2.0
  pin (`e59cbc1a…`), in `policy-provenance.yml`. `APP_TOKEN_PINS` now records v3.4.0.
  Its `action.yml` declares `client-id` and deprecates `app-id`, and its `main.js` reads
  `client-id || app-id`.
- **HOLD.** Binding the token makes `sync-labels-all.yml` and `enforce-policies.yml` able
  to reach every repository. In both, `DRY_RUN` is now `'true'` for every event except a
  `workflow_dispatch` with `dry_run=false`. A scheduled run therefore reports and never
  writes. The `enforce-policies.yml` lines are identical to #295's. L5's test (#293) pins
  this as the HOLD block in `ops/test-distribution-triggers.js`. Lifting the hold is a
  separate operator decision.
- **Dry-run evidence** for `enforce-policies.yml`, generated offline from the real script
  with injected REST responses, is in #295:
  `docs/candidates/enforce-vulnerability-alerts-v1/DRY_RUN_EVIDENCE.md`.
