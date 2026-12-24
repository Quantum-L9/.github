# Rulesets

Two kinds of ruleset live here, and the difference is the whole point.

## The canonical CI ruleset — `active`

`l9-canonical-ci-required.json` is **L9 canonical CI required** (org ruleset
id `21895545`, active since 2026-08-31). It binds the default branch of every
non-archived repository except `.github` to the required workflow
`Quantum-L9/l9-ci-core` / `refs/heads/main` / `.github/workflows/org-ci.yml`
and requires the status check `Analyze (central Core)` with
`strict_required_status_checks_policy: true`, so a green check only counts
when it evaluated the head against the current base
(`l9-ci-core/.l9/release-plane.yaml` `admission_freshness`).

It is recorded here so that a change to it is a reviewed PR, not a UI click.
`scripts/apply-rulesets.sh` applies it exactly as recorded and refuses it in
any state but `active`; `scripts/verify-pack.sh` asserts the binding, the
strict policy, the check context and the declared bypass set. `.github` is excluded because
`org-ci.yml` rejects the repository name `.github` in
`build-artifact-manifest`.

Bypass actors: **none** (`"bypass_actors": []`). No person, team or App
may bypass this ruleset as a standing entry: org law denies standing bypass of
required CI (`policies/ORG_INVARIANTS.yaml` L9-ORG-013 and `bypass_policy`:
break-glass only, at most PT4H, incident-linked, held by `break-glass-admins`;
`agent_may_bypass: false`). Adding an entry needs a recorded owner
authorization (L9-ORG-007) and a break-glass entry or a scoped, expiring
exemption (L9-ORG-012), and must change the declared set that
`scripts/verify-pack.sh` asserts in the same PR. If live ever carries an entry
this file does not, live has drifted from the reviewed source of truth.

What it blocks: a merge whose head has no current passing
`Analyze (central Core)`. What that check contains is decided in
`l9-ci-core` (`docs/ACTIVATION.md` there): Semgrep technical gate, Core's
Biome check, and the repository's own `make setup/validate/check/test` once
it declares the Repository Execution V2 contract.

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

## Observed live, not applied from here — `observed/`

`observed/l9-core-ci-required-on-dotgithub.json` records **L9 Core CI required
on .github** (org ruleset id `30371789`, created 2026-12-23T22:35:07Z, last
updated 2026-12-23T22:35:07Z, `active`). It describes live state. It does not
apply or change it, and nothing in this repository applies it.

What it enforces on this repository's default branch (`main`):

- the required workflow `Quantum-L9/l9-ci-core` (repository id `1285564308`) /
  `refs/heads/main` / `.github/workflows/org-ci.yml`;
- the status check `Analyze (central Core)` with
  `strict_required_status_checks_policy: true`;
- no bypass actor (`"bypass_actors": []`; the platform answered
  `current_user_can_bypass: never`).

It was read on 2026-12-24 through
`GET /repos/Quantum-L9/.github/rulesets/30371789` and
`GET /repos/Quantum-L9/.github/rules/branches/main`. The file holds the fields
that read returned, normalised like `l9-canonical-ci-required.json`: name,
target, enforcement, conditions, bypass actors and rules, without the
platform's ids, timestamps and links.

What could not be read: the ruleset's `repository_name` condition. The
repository view does not return it, and the organization endpoint
(`/orgs/Quantum-L9/rulesets/30371789`) is not reachable from the session that
made this record. So the file has no `repository_name`, and whether the ruleset
targets any repository besides `.github` is unknown. Its name is not evidence
of that.

Relation to `21895545` (**L9 canonical CI required**), read live the same day
(`updated_at` 2026-12-21T10:45:07Z): that ruleset also reaches this
repository's `main`, but live its `required_status_checks` rule lists no check,
it has no `workflows` rule, and it carries the bypass actor `OrganizationAdmin`
with `bypass_mode: always`. So on `.github` today, Core's workflow and
`Analyze (central Core)` are required through `30371789` and not through
`21895545`, and the administrator bypass of `21895545` does not bypass them.
`l9-canonical-ci-required.json` above is the reviewed record of `21895545` and
differs from that live state.

Why it sits in `observed/` and not beside the other files:
`scripts/apply-rulesets.sh` and `scripts/verify-pack.sh` read `rulesets/*.json`.
Every file there is one this repository applies, and exactly one of them may be
`active`. This record is incomplete (no `repository_name`), so it must never be
sent to the platform, and it is `active`, so `verify-pack.sh` would rightly
reject it there. Neither script reads `observed/`. To make this ruleset one the
repository applies, read the full ruleset from the organization endpoint, move
the complete file up, and extend both scripts in the same reviewed pull
request.
