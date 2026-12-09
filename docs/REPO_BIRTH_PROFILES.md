# Repo birth profiles

**Authority for what the organization requires.** How a repository is *born* is
owned by `Quantum-L9/l9-repo-template` (`make new-repo`). This repository owns
what the organization applies to it.

## The distinction that makes this work

The organization does not copy every `.github` file into every repository. It
applies every capability that is applicable to that repository's class.

Every surface the organization owns is in exactly one of four modes. This
document is the authority for what the modes mean. `policies/repo-classes.yml`
is the authority for which mode each class puts a surface in.

| Mode | Rule | Example |
| --- | --- | --- |
| **INHERIT** | GitHub supplies an organization-owned default live from `Quantum-L9/.github`. The repository should not carry a duplicate unless local bytes are genuinely required; a local copy replaces inheritance for that file entirely. | `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `.github/FUNDING.yml`, `.github/VULNERABILITY_REPORT.yml` |
| **MATERIALIZE** | The consumer requires repository-local bytes or consumer-specific content. Seeded missing-only, except the managed files (`.github/CODEOWNERS`, `.github/dependabot.yml`), which every seed replaces with the current org version. | `.github/CODEOWNERS` (managed; every class, root `CODEOWNERS` or not), `SECURITY.md` (advisory URLs rewritten per consumer), `.github/ISSUE_TEMPLATE/*` (`config.yml` carries consumer routing), `.github/pull_request_template.md`, `.github/PULL_REQUEST_TEMPLATE/release.md` |
| **REMOTE APPLY** | The realization is GitHub or API state rather than a repository file. | labels, repository settings |
| **FORBID** | A local copy would create a second owner, violate architecture, or distribute a centrally owned capability. A payload that would write one throws. | application CI (`.github/workflows/l9-analysis.yml`, `.github/workflows/governance.yml` for governed classes) — the paths each class lists under `forbid` in `policies/repo-classes.yml`. `AGENTS.md`, `Makefile`, `pyproject.toml`, Semantic Foundation files and IDE config are not FORBID: no seed category carries them, so no payload can write them. |

`.github/dependabot.yml` is **MANAGED-RENDERED**
([ADR 0019](adr/0019-dependabot-managed-rendered.md)). It is rendered per
repository root by `ops/render-dependabot.js`, from fragments, the root's
shape and the vendored Core list of Core-owned tools. It is a seed file like
the templates, wherever the class materializes it, and it is kept in sync
by every seed: `seed-governance.yml` and an `auto-seed-new-repo.yml` sweep add
it when missing and restore it when it drifted from the render, through the
same advisory PR. A manual `continuous-sync.yml` Apply does the same on demand.
`.l9/no-sync` is the only opt-out. (The sweep's weekly cron is disabled until
seeding is proven; it runs on dispatch.)

`.coderabbit.yaml` is **MATERIALIZE, rendered, missing-only**
([ADR 0020](adr/0020-coderabbit-central-config-seeded.md)): category
`coderabbit`, in every class that materializes `dependabot`. It is the
`ops/render-coderabbit.js` render (`inheritance: true`, exclusion-only
`reviews.path_filters`), written only when the repository has none. An
existing file is kept, never restored. `l9-repo-template` offspring
(`non_constellation_python`) are born with the template's own
`.coderabbit.yaml`, which does not set `inheritance: true`, so the seed never
writes and they receive no central exclusions until the template's file sets
it (a cross-repository operator step, ADR 0020).

Three surfaces are MATERIALIZE only because their bytes differ per consumer:
`SECURITY.md` and `.github/ISSUE_TEMPLATE/config.yml` carry the consumer's
advisory URL, and `.github/workflows/governance.yml` pins one org SHA
(`policies/governance-caller.yml`) that a repository then owns. The
remaining community-health surfaces are byte-identical everywhere, so they are
INHERIT and never copied. `.github/labels.yml` is a REMOTE APPLY surface
(`sync-labels-all.yml`); it is materialized only for the class whose template
requires the file locally, never as a universal copy.

## Why FORBID exists

`l9-repo-template` fails closed on repo-local organization CI distribution.
`scripts/inventory_check.py` `DENY_CI_DISTRIBUTION` names
`.github/workflows/l9-analysis.yml`, `l9-lint-test.yml`, `on-org-update.yml`,
`governance.yml`, and `.github/governance/`. Organization CI targeting belongs
to `l9-ci-core`, not to the repository.

The copy-first seed category `on-org-update` is retired and throws in
`ops/build-seed-payload.js`. Governed classes still list those
destinations under `forbid`, so a payload that names one fails in
`ops/repo-class-profile.js` even if a category regression tried to write it.

## The contract

`policies/repo-classes.yml` (JSON-in-YAML, so Node reads it without `js-yaml`
and Python reads it with either `json.loads` or `yaml.safe_load`).

A repository declares its own class in `.l9/org-birth-profile.yaml`:

```yaml
schema: l9.org-birth-profile-marker/v1
profile: non_constellation_python
authority: Quantum-L9/.github
```

The organization honours what the repository declares. An absent marker
resolves through `overrides`, then `default_class`. It never resolves to
something wider than the repository asked for.

Every distribution path makes this one decision through
`ops/repo-class-profile.js`: the weekly auto-seed, the dispatch seeder, the
manual shell sync, and Manual Update (`continuous-sync.yml`), which plans only
paths the class-filtered payload carries. None of them has a category list of its own; `all`
means the class's `seed_categories`, and an explicit category still passes
through the class, so INHERIT destinations drop and a FORBID destination is a
refusal with the class and path named.

## Classes

Path lists live in `policies/repo-classes.yml`. Every class remote-applies
labels and repository settings.

| Class | For | Materialize (`seed_categories`) | Inherit | Forbid |
| --- | --- | --- | --- | --- |
| `default` | No marker and no override | `codeowners`, `dependabot`, `coderabbit`, `governance`, `community-health` (`SECURITY.md` only), `issue-templates`, `pr-templates` (default + `release.md`) | `CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `.github/FUNDING.yml`, `.github/VULNERABILITY_REPORT.yml` | nothing |
| `non_constellation_python` | `l9-repo-template` offspring | `codeowners`, `dependabot`, `coderabbit`, `labels`, `community-health` (`SECURITY.md` only) | the passive community-health surfaces above, issue templates, PR templates | org CI distribution paths, the governance caller, retired CI pin files, `biome.json`, `.biomeignore` |
| `self_governed` | `l9-ci-core`, or an explicit marker | `codeowners` | every community-health surface including `SECURITY.md`, `.github/FUNDING.yml`, `.github/VULNERABILITY_REPORT.yml`, issue templates, PR templates | org CI distribution paths and the governance caller |
| `org_seeded_self_governed` | `l9-meta-injector`, `l9-constellation-topology` | `codeowners`, `dependabot`, `coderabbit`, `community-health` (`SECURITY.md` only), `issue-templates`, `pr-templates` | the passive community-health surfaces | org CI distribution paths and the governance caller |

`default` reproduces `DEFAULT_CATEGORIES` in `ops/build-seed-payload.js` and
inherits the passive community-health surfaces. `ops/test-repo-class-profile.js`
asserts both the materialized destination set and the exact inherit set.
Adding a class is how behavior changes. Editing `default` is not.

`community-health` is one category with one materialized file. `SECURITY.md`
is MATERIALIZE because its advisory URL is rewritten per consumer;
`non_constellation_python` lists the category for exactly that file. The
passive surfaces are INHERIT in every class.

`labels` is opt-in for `default` and materialized for
`non_constellation_python`. `.github/labels.yml` is required by
`l9-repo-template` and not part of the org-wide default seed. The class
decides.

`org_seeded_self_governed` enables reviewable organization file delivery
without transferring repository CI ownership. Its 13 destinations are
ownership, rendered Dependabot, the missing-only `.coderabbit.yaml`,
SECURITY.md, seven named issue forms and the two PR templates. No workflow is seeded. Existing consumer files are kept,
except the managed `.github/CODEOWNERS` and Dependabot render, which a seed
replaces with the org version unless `.l9/no-sync` opts out. The repository marker still outranks these two explicit
organization overrides, and `self_governed` receives only `.github/CODEOWNERS`.

### Assigning a class without a commit in the repo

`overrides` in `policies/repo-classes.yml` maps a repository name to a class.
`overrides` classifies a repository that has not declared one yet. An
override naming an undefined class fails at policy load.

### Resolution precedence

`profile_resolution` in `policies/repo-classes.yml` is the contract:
**marker > operator override > overrides > default_class**.

An operator override is the `repo_class` input of `repo-birth-bootstrap.yml`
or `auto-seed-new-repo.yml` (`workflow_dispatch`, or `client_payload.repo_class`
on `repository_dispatch`). It is an operator statement, not authority over the
repository: it must name a defined class, it chooses only where the repository
has not declared one, and a present marker that disagrees refuses.

### An explicit declaration fails closed

| Marker state | Outcome |
| --- | --- |
| absent | operator override, else override, else `default_class` |
| present, known class | that class (an operator override must agree) |
| present, unparseable, a contract key declared twice, or a wrong `schema` / `authority` | **refused — skipped and reported. Never `default`.** |
| present, unknown class | **refused — skipped and reported. Never `default`.** |
| present, disagrees with the operator override | **refused — the repository's declaration is not overruled.** |
| unreadable (anything but a 404) | **unresolved — skipped and reported. Never `default`.** |

A named class that is not defined never resolves to `default`
(`profile_resolution.unknown_class_defaults: false`). `default` is the widest
payload, so falling back to it on a malformed marker turns a typo into a broad
seed. An explicit declaration that cannot be honored is a fault to fix.

Absence is not malformation. A repository that never declared a class has made
no statement to contradict, so the override map and then the default apply.

The seeder probes the marker's existence before reading it. A failed fetch and
an absent file are otherwise indistinguishable, and treating a transient fetch
error as absent is the same fail-open. `auto-seed-new-repo.yml` and
`enforce-policies.yml` both probe first. Only a genuinely absent marker reaches
the override and default path.

## Consumers

| Surface | Uses |
| --- | --- |
| `ops/repo-class-profile.js` | resolver — load, parse marker, resolve, apply, waive |
| `ops/build-seed-payload.js` | executes the policy's `seed_categories` (sources, renders, transforms, managed set); `profile` option: class picks the categories; INHERIT drops, FORBID throws. `planConsumerSeed` is the manual-seed decision: class, payload, missing-only selection |
| `.github/workflows/auto-seed-new-repo.yml` | per-repo class resolution; reports the class per row |
| `.github/workflows/seed-governance.yml` | same per-repo class resolution; `all` means the class's categories; an explicit category a class forbids is a reported skip, never a write |
| `ops/sync-org-files.sh` | thin shell entrypoint over `planConsumerSeed`; same class decision, missing-only, refuses a FORBID request or a malformed marker |
| `.github/workflows/repo-birth-bootstrap.yml` | targeted REMOTE APPLY for one repo |
| `.github/workflows/enforce-policies.yml` | honours `mandatory_files_waive` |
| `l9-repo-template` `scripts/birth-runner/new_repo.py` | reads the same file to apply the profile locally, before creation |

## Birth is immediate, not weekly

`auto-seed-new-repo.yml` sweeps on dispatch and opens a PR; its weekly cron
(Monday 08:00 America/New_York) is disabled until seeding is proven. That is
the repair path for repositories that drift or predate their class.

A newborn does not wait for it. `make new-repo` dispatches
`repo-birth-bootstrap.yml` for exactly one repository and waits: labels and
settings are applied, then the remote is read back. Once that attestation
passes, it dispatches `repo_created` for exactly that repository, so
`auto-seed-new-repo.yml` opens the seed PR (including `dependabot.yml`) at
birth instead of on the next weekly sweep. A dry run dispatches nothing.

## Planned is not distributed

`birth_obligations` in `policies/repo-classes.yml` names the states a
repository passes through: `planned`, `created`, `remote_applied`,
`proposed`, `reconciled`, `conformance_verified`. Each is its own claim with its
own evidence. A seed PR that is open is `proposed`, not `reconciled`. A
FORBID entry keeps a path out of every payload; it does not remove one a
repository already carries. `repo-birth-bootstrap.yml` detects such a path at
birth and fails the attestation, and nothing removes it. A dry run stops at
`planned`.

## Adding a class

1. Add it to `policies/repo-classes.yml` with `seed_categories`, `inherit`,
   `forbid`, `remote_apply`, and `mandatory_files_waive`.
2. Extend `ops/test-repo-class-profile.js` with the invariant that class exists
   to protect — in particular, any consumer-side deny list it must never write.
3. `bash ops/validate-starters.sh`.
4. Have the consuming template write the matching `.l9/org-birth-profile.yaml`.

Upstream declares the capability. Downstream declares its class.
