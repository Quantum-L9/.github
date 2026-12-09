# Boundaries — what this repo does not do

`Quantum-L9/.github` owns org-level governance metadata, advisory reporting,
and the organization-level Semantic Foundation (`semantics/`, ADR-001).
It does not execute, lint, test, scan, or remediate code.

## Ownership map

| Concern | Owner | This repo's role |
| --- | --- | --- |
| Test execution, lint, typecheck, code scanning | `l9-ci-core` (`org-ci.yml`, organization required workflow) and `l9-ci-sdk` | none. The `on-org-update` seed category fails closed. Scope rule: the root `docs/` is never generic code-quality scope ([ADR 0021](adr/0021-documentation-is-not-code-quality-scope.md)); security scanning and explicit validators keep it. |
| CI failure diagnosis | `l9-ci-debt-resolver` | none |
| CI debt measurement | `l9-ci-debt-intelligence` | consume as a link, never recompute |
| PR and issue description quality | **this repo** | advisory gates |
| Passive community-health files (`CODE_OF_CONDUCT.md`, `CONTRIBUTING.md`, `SUPPORT.md`, `FUNDING.yml`, `VULNERABILITY_REPORT.yml`) | **this repo** | INHERIT: GitHub serves them live; never seeded |
| `SECURITY.md` | **this repo** | MATERIALIZE: seeded missing-only because it carries consumer-specific advisory routing |
| Issue templates, default PR template, release PR template | **this repo** | MATERIALIZE: seeded missing-only; `ISSUE_TEMPLATE/config.yml` carries consumer-specific routing |
| CODEOWNERS | **this repo** | MANAGED: `policies/CODEOWNERS`, seeded as `.github/CODEOWNERS` into every class and restored when it differs, root `CODEOWNERS` or not ([ADR 0019](adr/0019-dependabot-managed-rendered.md), revision 2026-11-05) |
| Governance caller | **this repo** | MATERIALIZE: `policies/governance-caller.yml` |
| dependabot | **this repo** (renderer); tool versions stay Core-owned | MANAGED-RENDERED ([ADR 0019](adr/0019-dependabot-managed-rendered.md)): `ops/render-dependabot.js` per repository root, seeded and restored by every seed (the weekly `auto-seed-new-repo.yml` sweep is paused; seeding runs on dispatch); ignores Core-owned tools and Core/SDK/`.github` pins |
| CodeRabbit config | **this repo** (renderer); central copy in `Quantum-L9/coderabbit` | RENDERED, MISSING-ONLY ([ADR 0020](adr/0020-coderabbit-central-config-seeded.md)): `ops/render-coderabbit.js`, `inheritance: true`, exclusion-only `reviews.path_filters`; seeded as `.coderabbit.yaml` where absent, never restored |
| Labels, repository settings | **this repo** | REMOTE APPLY: API state, never a seeded file |
| Semantic Foundation (`semantics/`) | **this repo** | owned here, never in the seed payload |
| Which capabilities a class receives | **this repo** | `policies/repo-classes.yml` |
| How a repository is born | `l9-repo-template` | `make new-repo` declares the class; this repo applies it |
| Org rulesets, secret scanning posture | **this repo** | advisory / evaluate |
| Cross-repo governance reporting | **this repo** | read-only weekly report |

## The rule

If a proposed addition would run a test, parse a build log, or decide whether
code is correct, it belongs in `l9-ci-core`, `l9-ci-sdk`, or
`l9-ci-debt-resolver`. This repo only asks whether the governance metadata and
its own canonical semantic artifacts are present and coherent. Structural
semantic-foundation validation (`scripts/validate-semantics.py`, run by
`make validate`) stays inside that boundary: it checks this repository's
ledgers, release record, and reference closure, never product code.

## Explicitly rejected

- Copied CI workflows as an enforcement mechanism. Canonical CI is
  `Quantum-L9/l9-ci-core/.github/workflows/org-ci.yml`, reached through an
  organization required-workflow ruleset. No copied workflow, no
  consumer-selected Core pin.
- Seeding `on-org-update`. That category throws.
- Seeding the passive community-health files. A local copy of an inherited
  file is a second owner that drifts from the org default.
- Seeding Semantic Foundation files, `AGENTS.md`, `Makefile`, `pyproject.toml`,
  or IDE/tooling config. None is in any seed category.
- A second code scanner. `l9-ci-core` already runs analysis.
- CI-failure triage or auto-fix. `l9-ci-debt-resolver` owns bounded recovery.

## What this repo does ship

`policies/governance-caller.yml` is a thin `workflow_call` caller for
`governance-pr.yml` and `governance-issue.yml`. It is governance metadata. The
`default` class materializes it. `self_governed` and `non_constellation_python`
forbid `.github/workflows/governance.yml`.
