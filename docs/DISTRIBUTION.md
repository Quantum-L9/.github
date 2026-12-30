# Distribution

Files leave this repository in three ways. CI does not. `on-org-update` is a
retired seed category and throws. Canonical CI is
`Quantum-L9/l9-ci-core/.github/workflows/org-ci.yml`, enforced by an
organization required-workflow ruleset.

Which files a repository is planned to receive is `policies/repo-classes.yml`:
`seed_categories` names every destination, its source or renderer, and its
realization (`managed` or `missing_only`); `surfaces` names how each mode is
delivered and reconciled; `birth_obligations` separates a plan from a
proposed seed PR, a reconciled repository and a conformance-verified one. A
plan or an open seed PR is never evidence that a repository received the
files. The mode names are `docs/REPO_BIRTH_PROFILES.md`.
`ops/test-repo-class-profile.js` checks the policy statements in this
document against the policy.

`l9-meta-injector` and `l9-constellation-topology` are explicitly assigned
`org_seeded_self_governed`: ownership, rendered Dependabot, SECURITY.md and
issue/PR templates materialize, while repository CI remains self-governed.
The org governance caller and copied CI workflows remain forbidden. This
assignment does not change the `self_governed` class used by `l9-ci-core`
(which receives only the org `.github/CODEOWNERS`), or override an explicit
consumer class marker. Manual seeding adds missing files, replaces the managed
files (`.github/CODEOWNERS`: the org rows with the repository's own lines
kept ahead of them; the rendered `.github/dependabot.yml`) when they differ
from the managed version, and opens one PR per target; it never merges one.

## Mechanisms

| Mechanism | What moves | Credential | How an edit propagates |
| --- | --- | --- | --- |
| **Inheritance** | The passive community-health surfaces: `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `.github/FUNDING.yml`, `.github/VULNERABILITY_REPORT.yml`. For `self_governed` repositories, `SECURITY.md` and the templates as well. | None | Live from `main`. These are never in the seed payload. One local copy blocks inheritance for that file. There is no merge. |
| **Reference** | `governance-pr.yml` and `governance-issue.yml`, called from the consumer's `.github/workflows/governance.yml` | None for the callee | The caller pins a full commit SHA (`policies/governance-caller.yml`). Moving a tag does not retarget a caller that already pins a SHA. Missing-only seed does not overwrite an existing caller. |
| **Physical copy** | `.github/CODEOWNERS`, `.github/dependabot.yml`, `.coderabbit.yaml`, the governance caller where the class allows it, `SECURITY.md`, `.github/ISSUE_TEMPLATE/*`, `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/release.md`. Default categories: `codeowners`, `dependabot`, `coderabbit`, `governance`, `community-health`, `issue-templates`, `pr-templates`. `labels` is opt-in. | Governance App token | Missing-only pull request, except the managed files (`MANAGED_SEED_PATHS`: `.github/CODEOWNERS` and the rendered `.github/dependabot.yml`), which every seed replaces with the managed version when they differ: CODEOWNERS is the org rows with the repository's own lines kept ahead of them, and is not written (the repository fails) when the platform-team lookup fails ([ADR 0019](adr/0019-dependabot-managed-rendered.md), revision 2026-12-16); dependabot.yml is the render for the repository root. `.coderabbit.yaml` is rendered but missing-only ([ADR 0020](adr/0020-coderabbit-central-config-seeded.md)). |
| **Remote apply** | Labels and repository settings | Governance App token | API state, not a file. `sync-labels-all.yml`, `enforce-policies.yml`, `repo-birth-bootstrap.yml`. |

Seed sources that are also this repository's own files are read from those
files. Consumer-only files live in `policies/`:

- `policies/CODEOWNERS` → `.github/CODEOWNERS` (managed; seeded whether or not the consumer has a root `CODEOWNERS`, which `.github/CODEOWNERS` then shadows)
- `policies/governance-caller.yml` → `.github/workflows/governance.yml`
- `.github/dependabot.yml` (rendered per repository root by `ops/render-dependabot.js`, not copied), `.github/labels.yml` (opt-in)
- `.coderabbit.yaml` (`coderabbit`; rendered by `ops/render-coderabbit.js` from `policies/coderabbit/`, missing-only, never restored)
- `SECURITY.md` (`community-health`; advisory URLs rewritten to the consumer)
- `.github/ISSUE_TEMPLATE/` — seven named forms (`1-bug.yml`, `2-feature.yml`, `3-task.yml`, `4-incident.yml`, `ci-failure.yml`, `gov-violation.yml`, `config.yml`), never a directory sweep; `config.yml` advisory URL rewritten to the consumer
- `.github/pull_request_template.md` and `.github/PULL_REQUEST_TEMPLATE/release.md` (`pr-templates`, named files, never a directory copy)

`community-health` copies `SECURITY.md` only. It is the one community-health
file whose bytes differ per consumer. `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`,
`SUPPORT.md`, `FUNDING.yml` and `VULNERABILITY_REPORT.yml` are inherited and a
seeded copy would create a second owner. CI is never in the payload; the
`on-org-update` and `l9-ci-pack` categories throw.

Physical copy has three entrypoints and one decision. `auto-seed-new-repo.yml`
(dispatch; its weekly cron is disabled until seeding is proven),
`seed-governance.yml` (dispatch) and `ops/sync-org-files.sh`
(manual, local checkout) all resolve the target's class through
`ops/repo-class-profile.js` and build the payload through
`ops/build-seed-payload.js`. `all` means the class's categories. An explicit
category list is filtered by the class: INHERIT drops, FORBID is refused with
the class and path named. Every entrypoint is missing-only for unmanaged
files; the shell path reports each existing file as kept and a second run is
byte-identical. Every entrypoint also replaces the managed seed files
(`MANAGED_SEED_PATHS`) when they differ from the managed version, in the
same advisory PR: `.github/CODEOWNERS` (the `policies/CODEOWNERS` rows with
the repository's own lines kept ahead of them, so the org rows win every path
they name; seeded into every class and whether or not the repository has a root
`CODEOWNERS`; GitHub reads `.github/CODEOWNERS` first, so the managed file is
the one that applies; not written, and the repository failed, when the
platform-team lookup fails — ADR 0019, revision 2026-12-16) and `.github/dependabot.yml` (rendered for the repository
root, ADR `docs/adr/0019-dependabot-managed-rendered.md`). `.l9/no-sync` keeps
them missing-only.

Targets are every active Quantum-L9 repository. `extra_targets` in
`policies/repo-classes.yml` names repositories outside the org
(`cryptoxdog/IB-Odoo_19`). The workflows cannot reach those: an installation
token works only in the organization the App is installed on. Every
`seed-governance.yml` run reports each one as `NOT_SEEDED` in the summary and as
a warning, and does not fail for it. Seed one from a local checkout with
`ops/sync-org-files.sh`.

Every source a requested category names is required: a missing one fails the
build before any consumer is touched, so the payload never shrinks silently.
Only a 404 reads as "absent" on a consumer; a 403, 409, 5xx, or a directory
where a file belongs fails that repository instead of planning a write or
falling back to `default`. Before writing, both seeders list the consumer's
other open PRs; one already changing a planned path (including a rename's
previous name) leaves the repository `BLOCKED_CONFLICT` with nothing written,
and a listing that cannot be read is `BLOCKED_PERMISSION` or `UNREACHABLE`.
Both seeders pin the default-branch commit before the first policy read; root
`CODEOWNERS`, the class marker and every destination are read at that commit,
and a branch that cannot be pinned plans nothing. The default branch is
re-read before the seed branch moves; if it moved, the
run stops for that repository (`BASE_MOVED`) and the next one replans. This
narrows the race with other writers; it does not close it. An empty repository
is reported `UNINITIALIZED_NOT_SEEDED` by both seeders and retried; no other 409
is treated that way.

**Seed branch.** A leftover seed branch (`chore/auto-seed-governance` for the
sweep, `chore/seed-governance` for the dispatch seeder) is rebuilt only
when its single commit ahead of the default branch is the seeder's own: the
seeder subject, the seeder's identity, and a verified signature. GitHub signs
an App's API commits itself, so that identity reads as committer `web-flow` with
the App's bot as author. Branches the seeders left behind under the account they
used before the App (`FORMER_SEEDER_LOGINS`) carry no signature; one is rebuilt
only when its diff adds or modifies seed paths and nothing else. Anything else on
the branch is left alone. Each seed commit carries a `Seed-Payload: sha256:…` trailer over the
exact paths and bytes it writes; when the latest seed PR was closed without
merging and carries the payload the run would propose again, the repository is
reported `DECLINED` and skipped until the payload changes.

`continuous-sync.yml` (Manual Update) restores the managed files on demand,
without adding anything else. Manual Update restores `.github/CODEOWNERS` to the org rows with the
repository's own lines kept ahead of them, and
`.github/dependabot.yml` to the render for the repository's root shape, when
they drift. It skips a repository with `.l9/no-sync`, and acts only where the
repository's class materializes the file: it resolves the class first and
plans from the same class-filtered payload the seeders build, so a
`self_governed` repository gets `.github/CODEOWNERS` but never
`dependabot.yml`, a root `CODEOWNERS` does not stop it, and a malformed marker
gets nothing. It runs only when dispatched: nothing
schedules it and no push starts it. `dry_run=true` (Preview, the default)
reports drift and writes nothing; `dry_run=false` (Apply) opens one reviewable
PR per drifted repository. Any value other than an explicit `false` previews.

`.github/dependabot.yml` is MANAGED-RENDERED
([ADR 0019](adr/0019-dependabot-managed-rendered.md)). `ops/render-dependabot.js`
renders it from:

- the fragments in `policies/dependabot/`;
- the repository root, read at the pinned base:
  - `github-actions` always;
  - `uv` when there is a `uv.lock`;
  - otherwise `pip` for a root `requirements*.txt` or a PEP 621 `pyproject.toml`;
  - `pre-commit` when there is a `.pre-commit-config.yaml`;
  - `npm` when there is a root `package.json`;
- Core's `core-owned-tools.json`, vendored at
  `policies/vendor/l9-ci-core/` and digest-checked.

`.coderabbit.yaml` is RENDERED, MISSING-ONLY
([ADR 0020](adr/0020-coderabbit-central-config-seeded.md)).
`ops/render-coderabbit.js` renders one file from `policies/coderabbit/`:
top-level `inheritance: true` and a `reviews.path_filters` list of exclusions
only. A fragment pattern without a leading `!` throws, because one include
pattern turns CodeRabbit's list into an allowlist and every unnamed file is
skipped; so do a double negation (`!!glob`) and a match-everything exclusion
(`!**`, `!**/*`), which would silence review. The same bytes are this repository's `.coderabbit.yaml`, the central
configuration in `Quantum-L9/coderabbit`, and the seed. A consumer's existing
file is never replaced: it keeps its own `path_instructions` and tools, and
with `inheritance: true` CodeRabbit appends the central exclusions to it.
`continuous-sync.yml` does not touch it.

The rendered file ignores Core-owned tools and the Core, SDK and `.github`
action pins. Every entrypoint passes the shape to the one builder. A root that
cannot be listed is `UNREACHABLE` (or `BLOCKED_PERMISSION`), never an
actions-only render.

**Rollout.** ADR 0019 (revised 2026-11-03) automates it through the
`auto-seed-new-repo.yml` sweep, whose weekly cron is disabled until seeding is
proven: the sweep runs on dispatch and opens, per repository, one advisory PR
that adds or restores the render; nothing merges without review, and a
repository that keeps its own file opts out with `.l9/no-sync`. The renderer covers `npm` (a root `package.json`) as
well, so JavaScript repositories get a real entry instead of an actions-only
file.

The `.github` repository must be public. A private one disables inheritance,
and cross-repo `workflow_call` needs the callee to be readable.

## Credentials

The workflows that seed, register, sync or enforce write with a short-lived
installation token of the governance App (`l9-governance-seeder`), minted from
`GOVERNANCE_APP_ID` (variable) and `GOVERNANCE_APP_PRIVATE_KEY` (secret). Both
are defined on the `governance-distribution` environment, not the repository
or organization, so the job must run in that environment. Before it did, every
run failed at token minting with `Input required and not supplied: app-id`.
Branch provenance is checked against the App's own `<app-slug>[bot]` identity.

The birth, seed and admission workflows ask for exactly these permissions
(pinned by `ops/test-distribution-triggers.js`):

| Token | Repositories | Permissions |
| --- | --- | --- |
| `auto-seed-new-repo.yml` and `seed-governance.yml`, `seed` job | the target, or the whole installation for a sweep | Contents, Pull requests and Workflows: write; Administration: read (the platform-team lookup) |
| `repo-birth-bootstrap.yml`, `token` | the newborn | Contents and Pull requests: write (labels; GitHub shows merge settings only to a token that can write contents) |
| `repo-birth-bootstrap.yml`, `settings-token` | the newborn | Administration: write (repository settings) |
| `repo-birth-bootstrap.yml`, `dispatch-token` | `.github` | Contents: write (`repo_created`) |
| `pr-token` in the `register` and both `admit` jobs | `.github` | Contents and Pull requests: write |
| `projection-admission-tests.yml`, `deliver-evidence` job | `.github` | Contents and Pull requests: write (the admission-evidence pull request) |
| `projection-admission-tests.yml`, `notify-consumers` job | the consumers it names (`Cursor-Governance`) | Contents: write (`repository_dispatch`) |
| `registry-admission.yml`, `decide` job | `.github` | Contents: write (the decision packet on the pull request's branch; the packet names that pull request) |

A permission the installation lacks fails the token step with `The permissions
requested are not granted to this installation`. An organization owner grants it
in the App's settings and then accepts it on the installation; no API accepts
it. `settings-token` is the one step a birth survives without: the other checks
still run and the `repo_settings` check fails, naming the permission. Without
Workflows: write, a Manual Update Apply cannot move a sync branch whose commit
re-pins `.github/workflows/governance.yml`: that repository is not updated and
the run summary reports it blocked (`BLOCKED_PERMISSION` for a new branch,
`BLOCKED_POLICY` for a rebuilt one).

The org secret `GH_TOKEN` is a read-only token for every Quantum-L9 repository.
Only steps that read use it: the clones in `repo-birth-bootstrap.yml`
(`register`) and `profile-admission.yml`, the Observe step of
`auto-seed-new-repo.yml` (`admit`), and the listing in
`registry-completeness.yml`. The personal token it used to hold is retired.

## Steady state

| Change | What to do |
| --- | --- |
| Contributing guide, code of conduct, support, funding, vulnerability report form | Edit the file and merge. Every repo with no local copy inherits it live. Nothing to seed. |
| Security policy | Edit `SECURITY.md` and merge. `self_governed` repos inherit it. Repos that were seeded a copy keep the old file; seed will not overwrite it. |
| PR or issue template | Edit and merge. The seed sources are `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/release.md`, and `.github/ISSUE_TEMPLATE/*`. The seeders never overwrite a seeded copy; a dispatched `continuous-sync.yml` replaces a divergent `.github/pull_request_template.md` (Appendix C). |
| Governance gate rule | Edit `governance-pr.yml` or `governance-issue.yml`, then re-pin the SHA in `policies/governance-caller.yml` and update consumers that already have a caller. |
| CODEOWNERS or dependabot | Edit `policies/CODEOWNERS`, or the fragments in `policies/dependabot/` (then regenerate `.github/dependabot.yml` with `node ops/render-dependabot.js > .github/dependabot.yml`), and merge. A new Core list is vendored with its commit and sha256 in `policies/dependabot/core-owned-tools.source.json`. Dispatch `seed-governance.yml` (or `continuous-sync.yml`) to open a PR wherever either file differs from its new managed version (for CODEOWNERS, the new org rows with the repository's own lines kept ahead of them). |
| CodeRabbit exclusions | Edit the fragments in `policies/coderabbit/path-filters/` (exclusions only), regenerate with `node ops/render-coderabbit.js > .coderabbit.yaml`, and merge. Commit the same render to `.coderabbit.yaml` in `Quantum-L9/coderabbit`: that file reaches every repository that inherits. Seeded copies are not overwritten, so an added exclusion reaches them through inheritance but a removed one does not: it stays in every copy seeded before the removal until that repository deletes it from its own `.coderabbit.yaml`. |
| New repository | `auto-seed-new-repo.yml`, or `workflow_dispatch` on `seed-governance.yml`. `l9-repo-template` `make new-repo` dispatches `repo-birth-bootstrap.yml` for one repo. |

## Appendix A — secrets and called workflows

`governance-issue.yml` uses the automatic `GITHUB_TOKEN` only. The body job's
composer checkout in `governance-pr.yml` uses the named secret
`L9_GITHUB_READ_TOKEN` to read `Quantum-L9/Cursor-Governance`
`ops/scripts/compose_pr_body.py`, the one renderer `make pr` uses.
`policies/governance-caller.yml` and `pr-files.yml` pass that secret by name.
`continuous-sync.yml` adds the same named pass to a consumer caller when it
re-pins. A called workflow does not receive the caller's secrets unless the
caller passes them by name. Do not use `secrets: inherit`.

If a secret is omitted, the callee sees an empty string and fails at the point
of use.

## Appendix B — Actions access policy (the rollout trap)

Cross-repo `workflow_call` is subject to the **consumer** repo's Actions
policy, not just this repo's visibility. Under *Allow OWNER actions and
reusable workflows*, or a narrower allow-list, a caller referencing
`Quantum-L9/.github/...` fails before any step runs.

Because both repos are in the same org and this one is public, the default
*Allow all* and *Allow OWNER* settings both work. It breaks when:

- Actions are **disabled** entirely on a consumer repo.
- `allowed_actions` is `local_only`.
- `allowed_actions` is `selected` and the allow-list omits `Quantum-L9/*`.
- An **enterprise-level** policy overrides the org. Enterprise, then org, then
  repo. A setting locked at repo level is set at org level; locked there, it
  is set at the enterprise level.

Diagnose per repo:

```bash
gh api repos/Quantum-L9/<repo>/actions/permissions
# -> {"enabled": true, "allowed_actions": "all"}          OK
# -> {"enabled": false}                                    caller will never run
# -> {"allowed_actions": "selected"}                       check the allow-list:
gh api repos/Quantum-L9/<repo>/actions/permissions/selected-actions
```

Remediate:

```bash
gh api -X PUT repos/Quantum-L9/<repo>/actions/permissions \
  -F enabled=true -f allowed_actions=all
```

Or at org level once:

```bash
gh api -X PUT orgs/Quantum-L9/actions/permissions \
  -f enabled_repositories=all -f allowed_actions=all
```

`scripts/preflight.sh` checks this for every repo before seeding. The weekly
governance report names repos whose Actions policy would stop the caller, and
points here.

### When this repository becomes private

This repository stays public. The steps below are the record for a later
visibility change. They are not done here.

`uses: Quantum-L9/.github/...` is resolved with the caller's `GITHUB_TOKEN`
before any secret exists. A private reusable workflow needs this repository's
Actions access set to repositories in the `Quantum-L9` organization. The
organization secret `L9_GITHUB_READ_TOKEN` does not authenticate that `uses:`
lookup.

A later full git clone of a private `.github` can use `L9_GITHUB_READ_TOKEN`
only when that credential is allowed to read this repository. A
selected-repository secret does not gain this repository when its visibility
changes. Confirm the access list in the organization secret settings before
the visibility change. The secret value stays out of that check.

## Appendix C — PR template, PR body, and caller pins

The PR template is organization-managed: one canonical file,
`.github/pull_request_template.md` in this repository, and no divergent copy
anywhere else. `continuous-sync.yml` extends its exception to missing-only
(above) to two more paths, decided per repository by `policies/repo-classes.yml`:

| Path | Class rule | Sync action |
| --- | --- | --- |
| `.github/pull_request_template.md` | class seeds `pr-templates` | carry the canonical bytes; a divergent copy is replaced |
| `.github/pull_request_template.md` | class INHERITS it | carry no copy; a local copy byte-identical to the org template blocks inheritance and is removed; a divergent one is `BLOCKED_OWNERSHIP` and left in place |
| `.github/workflows/governance.yml` | class seeds `governance` | re-pin only: the `governance-pr.yml` / `governance-issue.yml` `uses:` SHAs follow `policies/governance-caller.yml`; everything else in the consumer's caller (e.g. `strict: true`) is kept |

Alternate templates (a `PULL_REQUEST_TEMPLATE/` directory, root or `docs/`
copies) are reported per repository and never edited. Each run's summary gives
every repository one status: `INHERITED`, `CANONICAL_COPY`, `UPDATE_PR_OPEN`,
`UPDATE_PENDING_MERGE`, `DRIFT` (Preview), `BLOCKED_PERMISSION`,
`BLOCKED_POLICY`, `BLOCKED_OWNERSHIP`, `BLOCKED_CONFLICT` (another open PR
changes a planned path), `BASE_MOVED`, `UNINITIALIZED` (no commits),
`OPTED_OUT`, `UNREACHABLE`, or `UNVERIFIED`. Every planning read, the
`.l9/no-sync` opt-out included, is pinned to the default-branch commit read
first, and that commit is re-checked before the sync branch moves, so an
opt-out committed mid-run stops publication (`BASE_MOVED`). A `.l9/no-sync`
that is a directory, like a class marker that is one, is `UNREACHABLE` with
nothing planned, never read as absent. Any repository
left `UNREACHABLE`, `BLOCKED_PERMISSION`, or `UNVERIFIED` fails the run. A
change to the template, the caller, CODEOWNERS, dependabot, or the class policy
reaches consumers only when an operator dispatches the workflow. Preview first,
then Apply. Each repository gets one
atomic commit, moved onto the sync branch through the seeders' guarded path
(`ops/seed-branch-safety.js`): only when the branch holds nothing but this
workflow's own verified commit (subject, `<app-slug>[bot]` committer,
signature), and as a server-side compare-and-swap on the inspected sha.

**PR body.** The template's machine-owned regions (`PROTECTED-ROOT-PATHS`,
`EVIDENCE`, `CHANGES-BY-INTENT`, `FILES-TOUCHED`) are filled by one renderer,
Cursor-Governance `ops/scripts/compose_pr_body.py`: at publication by `make pr`,
and on every later PR event by the `body` job in `governance-pr.yml`, which
runs that composer at the commit pinned in the job (`COMPOSER` and the checkout
`ref`, moved together). The job checks the org template out itself, sparse to `.github/pull_request_template.md`, and hands it
to the composer as a local file (`--template`); the composer, which runs the
PR's own code, holds no credential and makes no network read, and without that
checkout the job fails closed. This repository's own PRs compose from the
template at their own head. Reviewer text outside the regions is never rewritten;
an unchanged body is never PATCHed; a head no local gate measured is marked
`STALE` in Evidence, never claimed. On such a head the Protected-root paths are
remeasured with the repository's own `validate_root_file_protection.py` (or
marked not measured when it cannot run), and an Edit mode, Why or Proof that
described an earlier head's path set is withdrawn as unverified rather than
carried forward; a reviewer's own justification text is left as written. This
repository's own PRs get the same job through `pr-files.yml`.

Seed and Manual Update PRs are composed the same way, at creation, in every
consumer class (with or without the governance caller): `auto-seed-new-repo.yml`,
`seed-governance.yml` and `continuous-sync.yml` check the composer out at the
`governance-pr.yml` pin, fetch the published seed commit and its base, and
render the org template with `compose_pr_body.py --remote`
(`ops/seed-pr-body.js`). Nothing is hand-built and nothing is edited after.
The template goes to the composer unchanged: the seeder writes only the seed
commit, whose body carries the Problem paragraph and the Fix details the
composer reads, and every other section is measured from the commit range
(Reviewer focus is a machine-owned region, refreshed on every push). Seed
commits use `ci(governance): …`, which ticks "CI / governance change". When the composer still reports a field that
needs an author, no PR opens and the repository is reported failed; its branch
stays the seeder's own, so the next run rebuilds it.
`ops/test-seed-pr-body.js` renders seed, restore and Manual Update bodies with
the real pinned composer and requires them complete and gate-clean, and
`ops/test-distribution-triggers.js` keeps every composer checkout on the one pin.

The template's visible order puts the inventory first (Files touched, then
Changes by intent) and Protected-root last; the `L9_PROTECTED_ROOT_PR` stamp
stays the first line. It carries no placeholder the composer cannot honestly
complete: no bare `Closes #`, no sample paths, no sample evidence. The
composer marks each receipt `BOUND`, `STALE` or `UNVERIFIED` against the tree
it describes, ticks a Gate box only from a bound receipt or a diff measurement
that established it, and derives every other field (Type of Change, Risk,
Semantic change, Reviewer focus) from the measured range, saying so where a
fact cannot be measured rather than leaving a field for an author. No PR needs a repository-wide manifest or per-file metadata header:
the body's regions are the inventory.

**One job, superseded runs cancelled (2026-12-29).** `governance-pr.yml` runs
one job, `body`; a consumer sees one check, `pr / body`. The gates are its last
step, `Governance gates`, with the script the former `gates` job ran. The step
runs whatever the refresh concluded, skips a draft, and is off when the caller
passes `gates: false`. The job's concurrency group is the pull request, with
`cancel-in-progress`: a newer event cancels the run of an older one, and
nothing cancels the newest, so the body each event carries is judged by the run
that event starts. Before, every event started two jobs, and the gates job of a
superseded run still ran to the end. `pr / gates` is no longer reported at a
pin from this change on; it was never a required context
(`rulesets/`, `docs/ADVISORY.md`) and must not become one. This repository's
own `pr-gates.yml` has the same group, per pull request. A consumer gets the
change only when its caller is re-pinned, below.

**Shipping a body or gate change to consumers.** Merge the
`governance-pr.yml` change, set the merged commit as the pin in
`policies/governance-caller.yml`, and merge that. Then dispatch
`continuous-sync.yml`: Preview lists the callers it would re-pin, and Apply
re-pins every eligible consumer caller through a reviewable PR. A consumer's
run still reflects its previous pin until that PR merges; the run summary lists
who is pending.
