# Rulesets

Two kinds of ruleset live here, and the difference is the whole point.

## The canonical CI ruleset — `active`

`l9-canonical-ci-required.json` is **L9 canonical CI required** (org ruleset
id `21895545`, created 2026-08-31). As recorded, it binds the default branch of
every non-archived repository to the required workflow
`Quantum-L9/l9-ci-core` / `refs/heads/main` / `.github/workflows/org-ci.yml`,
requires the status check `Analyze (central Core)` with
`strict_required_status_checks_policy: true`, so a green check only counts
when it evaluated the head against the current base
(`l9-ci-core/.l9/release-plane.yaml` `admission_freshness`), and requires a
pull request (no approval count).

It is recorded here so that a change to it is a reviewed PR, not a UI click.
`scripts/apply-rulesets.sh` applies it exactly as recorded and refuses it in
any state but `active`; `scripts/verify-pack.sh` asserts the binding, the
strict policy, the check context, the pull-request rule, the targets and the
declared bypass set.

### Recorded and live, 2026-12-22

The operator removed the required workflow and the required check from the live
ruleset on 2026-12-21. The founder decided on 2026-12-22 to require them again
on every repository. This file records that decision. **Live does not enforce it
until the operator applies this file.** Live was read on 2026-12-22 through
`GET /repos/{owner}/{repo}/rulesets/21895545` (`updated_at`
2026-12-21T10:45:07Z):

| Field | Live | Recorded here |
| --- | --- | --- |
| `workflows` rule | absent | `org-ci.yml` at `l9-ci-core` `main` |
| Required checks | none (the rule is present and empty) | `Analyze (central Core)` |
| `pull_request` rule | present, no approval count | the same; without it, applying this file would remove the rule |
| `.github` | targeted | targeted |
| Bypass actors | `OrganizationAdmin`, `always` | the same (founder decision 2026-12-22, below) |

`.github` used to be excluded because `org-ci.yml` rejected that repository
name in `build-artifact-manifest`. `org-ci.yml` no longer calls that action,
and its `Analyze` job passed on this repository's pull requests on 2026-12-21
(run 50707687157).

### Bypass actors

Recorded: **`OrganizationAdmin`, `bypass_mode: always`**, exactly as live. The
founder decided on 2026-12-22 to keep it, so applying this file does not remove it.
An organization administrator can therefore merge without a passing
`Analyze (central Core)`. No team and no App may.

**This conflicts with org law as written, and this file does not resolve that.**
`policies/ORG_INVARIANTS.yaml` L9-ORG-013 allows a bypass only as break-glass: at
most PT4H, incident-linked, held by `break-glass-admins`. It is a critical
invariant, and `exemption_policy.critical_invariants_exemptible` is `false`, so no
exemption record can cover this entry. The open owner decision is one of:

- amend L9-ORG-013 to admit a standing administrator bypass; or
- remove this entry later, here and live.

`agent_may_bypass: false` is unchanged: an agent acting with an administrator's
credentials must not use it. Any other change to this entry must change the
declared set that `scripts/verify-pack.sh` asserts in the same PR.

### What it blocks

A merge whose head has no current passing `Analyze (central Core)`, or whose
`org-ci.yml` run failed in any job. What those jobs contain is decided in
`l9-ci-core`. On a pull request and in the merge queue they are test-free
(`l9-ci-core` `docs/test-phase-nightly.md`): the scanners and CodeQL on what
the change brings in, and the repository's own `make setup`, `make validate`
and `make check`. The test phase runs nightly.

A repository that Core lists in `contract-policy.json` `required_repositories`
and that has no `.l9/repo-workflow.json` fails `Analyze` on every pull request.
The list of those repositories, and the steps to apply this file, are in
`l9-ci-core`
`docs/campaigns/ci-selective-reuse-01/lanes/P2-LK-REQUIRE-CORE-CHECK.md`.

## The advisory rulesets — `evaluate`

| File | Targets | Rules |
| --- | --- | --- |
| `org-advisory-pr.json` | default branch, all repos except `.github` | PR required, `Governance / pr` reported |
| `org-advisory-hygiene.json` | all branches | deletion + force-push observed |

In evaluate mode a rule runs and reports to Insights **without blocking
anyone**. `evaluate` requires GitHub Enterprise Cloud; on lower plans
`apply-rulesets.sh` skips them rather than silently falling back to `active`.

### Promotion is a deliberate, dated decision

```bash
# observe for at least 4 weeks, then review Insights before touching this
jq '.enforcement = "active"' rulesets/org-advisory-pr.json > /tmp/r.json
```

Do not promote an advisory ruleset that has not produced 4 weeks of clean
evaluate data. See `docs/ADVISORY.md`.

## Warning

Never add `required_status_checks` to a ruleset that targets branch
**creation** — an org-wide rule doing so can block repository creation
entirely. The canonical ruleset sets `do_not_enforce_on_create: true` on both
rules for this reason.
