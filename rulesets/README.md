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
strict policy, the check context, the pull-request rule, the targets and that
org law lists every bypass actor.

### Recorded and live, 2026-12-24

**This file is not what is live.** The operator removed the required workflow
and the required check from the live ruleset on 2026-12-21. The founder decided
on 2026-12-22 to require them again on every repository. This file records that
decision. Live does not enforce it until the operator applies this file.

Live was read on 2026-12-24 through
`GET /repos/Quantum-L9/.github/rulesets/21895545` (`updated_at`
2026-12-21T10:45:07Z) and `GET /repos/Quantum-L9/.github/rules/branches/main`.
That view is the one this repository gets. It does not return the organization
ruleset's `repository_name` condition, so which other repositories live targets
was not read.

| Field | Live `21895545` | Recorded here |
| --- | --- | --- |
| `workflows` rule | absent | `org-ci.yml` at `l9-ci-core` `main` |
| Required checks | none (the rule is present and empty) | `Analyze (central Core)` |
| `pull_request` rule | present, no approval count | the same; without it, applying this file would remove the rule |
| `.github` | targeted (its rules reach this repository's `main`) | targeted |
| Other repositories | not read | every repository (`~ALL`, no exclusion) |
| Bypass actors | `OrganizationAdmin`, `always` | only what org law lists for this file; under policy 4.1.0 that is none (`[]`) |

A second organization ruleset is live that no file here records: **L9 Core CI
required on .github** (id `30371789`, created 2026-12-23T22:35:07Z, `active`).
On this repository's default branch it requires the same workflow and the same
check, strict, with no bypass actor. So on `.github` Core's check is required
today, through that ruleset and not through this one. Whether it targets any
other repository was not read. Applying this file does not change it.

`.github` used to be excluded because `org-ci.yml` rejected that repository
name in `build-artifact-manifest`. `org-ci.yml` no longer calls that action,
and its `Analyze` job passed on this repository's pull requests on 2026-12-21
(run 50707687157).

### Bypass actors

Recorded: **only the standing entries org law lists for this file.** Under
policy 4.1.0 there are none, so the record is `"bypass_actors": []`.

Org law decides which standing entries may exist, and this file follows it.
`policies/ORG_INVARIANTS.yaml` L9-ORG-013 and `bypass_policy` allow a bypass
only as break-glass: at most PT4H, incident-linked, held by
`break-glass-admins`. L9-ORG-013 is a critical invariant, and
`exemption_policy.critical_invariants_exemptible` is `false`, so no exemption
record can cover a standing entry. `agent_may_bypass` is `false`.

`scripts/verify-pack.sh` admits a recorded bypass actor only when
`bypass_policy.standing_entries` in that policy lists it for this file. Policy
4.1.0 has no such list, so under it the only record that passes is `[]`. The
script runs in `make validate`, which Core runs every night, not on a pull
request, so an entry org law does not list turns that night's run red. An entry
is added here only in a pull request that also amends org law, and that amendment needs the owner's authorization (`L9-ORG-007`).

**Live differs under policy 4.1.0.** Live carries `OrganizationAdmin` with
`bypass_mode: always`, so an organization administrator can merge without the
checks of ruleset `21895545`. The founder decided on 2026-12-22 to keep that
entry. Policy 4.1.0 does not admit it, so the record under 4.1.0 does not carry
it, and two things follow:

- Until the record and live agree, the live entry is drift from the reviewed
  record.
- Applying a record with `"bypass_actors": []` removes the live entry. Do not
  apply it before the owner has decided the amendment, unless removing the
  entry is intended.

Quantum-L9/.github#453 proposes the amendment: policy 4.2.0 with one standing
entry, `SBE-001`, and the matching entry in this file. It is a proposal and
takes effect only if the owner authorizes it.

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

### `observed/l9-core-ci-required-on-selective-ci.json` (ruleset `30479387`)

`observed/l9-core-ci-required-on-selective-ci.json` records **L9 Core CI
required on the selective-CI repositories** (org ruleset id `30479387`, created
2026-12-25T05:05:57Z, last updated 2026-12-29T19:34:05Z, `active`). Like the
record above it describes live state and nothing here applies it.

It was read on 2026-12-29 and re-read on 2027-01-02 through
`GET /repos/Quantum-L9/l9-ci-sdk/rulesets/30479387` and
`GET /repos/Quantum-L9/<repository>/rules/branches/main`, and normalised the
same way. The rule fields are unchanged since 2026-12-25; what changed is
membership (below). What it enforces on a targeted repository's default branch:

- the required workflow `Quantum-L9/l9-ci-core` (repository id `1285564308`) /
  `refs/heads/main` / `.github/workflows/org-ci.yml`;
- the status check `Analyze (central Core)`, with
  `strict_required_status_checks_policy: false`;
- the bypass actor `OrganizationAdmin`, `bypass_mode: always`.

The `repository_name` condition could not be read, for the reason given above.
Which repositories it reaches was read one repository at a time. On
2026-12-29 it reached `main` of `l9-ci-sdk`, `l9-semantic-compiler-engine`
and `Cursor-Governance`, and not `l9-ci-core` or `l9-deploy`. **Re-read on
2027-01-02, it reaches `main` of 19 repositories:** the three above plus
`l9-ci-core`, `l9-deploy`, `l9-ci-debt-resolver`, `l9-ci-debt-intelligence`,
`Cognitive.Engine.Graphs`, `Enrichment.Inference.Engine`, `l9-assurance`,
`l9-harness`, `l9-ci-debt-lsp`, `l9-constellation-topology`, `l9-conformance`,
`l9-state`, `l9-meta-injector`, `l9-graphiti-memory`, `l9-repo-template` and
`l9-command-center` — every batch below, plus the two repositories this
record previously listed as not in a batch. The extension landed
2026-12-29T19:34:05Z (`updated_at`); strict policy is still off.

#### Where Core's check is not required (read 2026-12-29)

On every other repository read, `21895545` is the only ruleset that reaches
`main` with a check rule, and live it lists no check. Several of those
repositories skip their own lint, type and test jobs on a pull request into
`main` because Core's check was required there until 2026-12-21. With the local
job skipped and Core's check absent, such a pull request merges with no code
check. Three repositories run their lint and type jobs again in the meantime:
l9-deploy#243, l9-ci-debt-resolver#140, l9-ci-debt-intelligence#228.

#### Readiness to be added to `30479387` (historical; applied 2026-12-29)

Adding a repository is an owner action on the live ruleset; nothing in this
repository does it. Evidence of readiness is Core's own nightly full suite,
which runs each repository's `setup`, `validate`, `check` and `test` phases
through the same action the required check uses. In run `52274056172`
(2026-12-28) every leg passed except `l9-repo-template`, whose fix is
l9-repo-template#174. **All five batches below were applied by 2026-12-29**
(verified 2027-01-02, above), as were `l9-ci-core` and `l9-command-center`.

| Batch | Repositories | Why this order |
| --- | --- | --- |
| 1 | l9-deploy, l9-ci-debt-resolver, l9-ci-debt-intelligence | no code check on a pull request into `main` before the three pull requests above; the deploy control plane is among them |
| 2 | Cognitive.Engine.Graphs, Enrichment.Inference.Engine, l9-assurance | local lint, type or test jobs skip on a pull request into `main` |
| 3 | l9-harness, l9-ci-debt-lsp, l9-constellation-topology | local tests skip or are dispatch-only on a pull request |
| 4 | l9-conformance, l9-state, l9-meta-injector, l9-graphiti-memory | Core's scanners and CodeQL do not run on their pull requests; l9-conformance and l9-state keep lint, types or tests nightly-only |
| 5 | l9-repo-template | after l9-repo-template#174 merges and one green nightly leg |

Was not in a batch: `l9-ci-core` (control-plane attestation item l9-ci-core#771
asks for it with `strict` on, a separate decision — it was added 2026-12-29
without strict) and `l9-command-center` (not in Core's nightly plan, so no
readiness evidence — added anyway). Still not targeted: `l9-wip` and
`odoo-enterprise` (no `.l9/repo-workflow.json`); neither was re-read on
2027-01-02. Turning `strict_required_status_checks_policy` on remains the
open decision (ledger R-02).

After each batch, check one repository with
`GET /repos/Quantum-L9/<repository>/rules/branches/main` (it lists
`.github/workflows/org-ci.yml` under ruleset `30479387`) and confirm the next
pull request there shows `Analyze (central Core)`. Roll back by removing the
repository from the ruleset. What Core's check runs on a pull request is
`setup` and `check`, the scanners and CodeQL; tests stay nightly.
