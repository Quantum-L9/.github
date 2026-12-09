# ADR-0021: Documentation is never generic code-quality scope

## Status

Accepted

**Date:** 2026-12-09
**Deciders:** Quantum-L9 platform owners (operator decision; merge of the PR that adds this record)
**Related:** ADR-0019, ADR-0020 (organization-wide distribution, same series);
`docs/BOUNDARIES.md` (lint, typecheck, test and scanning belong to `l9-ci-core`);
`Quantum-L9/l9-ci-core` `AGENTS.md` §67 (the realization, Quantum-L9/l9-ci-core#505);
`Quantum-L9/Cursor-Governance` #1807 (that repository's own repair, the regression witness)

---

## Context and Problem Statement

Generic code-quality CI read documentation as code. In
`Quantum-L9/Cursor-Governance`, `main` and every merge group went red on tests
that read files under `docs/` after those files were deleted, and the merge
queue ejected #1733 because a `=======` prose divider under `docs/` matched the
conflict-marker scan. The same failure shapes recur wherever `docs/` holds
archived Python (invalid syntax, duplicate module names under mypy),
test-shaped examples that test discovery collects, or decorative separators.
Each repository then carries its own exclusion list, and the next one forgets.

## Decision Drivers

- Documentation must not become executable validation scope by accident.
- One organization rule, realized once by the owner of executable CI
  (`l9-ci-core`), not an exclusion maintained in every repository.
- Security scanning and explicitly registered validators of machine-consumed
  artifacts must keep their coverage.
- A defect in executable source must stay detectable.

## Decision Outcome

Every Quantum-L9 repository excludes its root `docs/` tree, recursively
(`docs/**`), from generic code-quality scanning:

| Excluded from `docs/**` | Not changed by this decision |
| --- | --- |
| linting and formatting | secret scanning (gitleaks), CodeQL, Semgrep |
| static type checking | dependency audits (pip-audit, npm-audit) |
| conflict-marker detection | workflow and action checks (actionlint, sha-pins, no-bytecode) |
| automatic test and executable discovery | a validator explicitly registered for a machine-consumed artifact under `docs/` |

- **Root-anchored.** Only the repository's top-level `docs/` is
  documentation. A package or test directory named `docs` elsewhere is
  executable source and stays in scope.
- **Realization owner.** `l9-ci-core` realizes this rule in its stamped tool
  presets and central `org-ci.yml` checks and distributes it by its existing
  stamp, inheritance and pin-advance mechanisms. This repository records the
  rule and runs no code-quality tool (`docs/BOUNDARIES.md`).
- **No per-repository list.** A repository does not maintain its own
  `docs/` exclusion for a Core-run check. Where a repository still runs
  local, unstamped tool configuration, conforming it is that repository's
  change, and stamping retires it.
- **Explicit validation stays.** Moving a file under `docs/` never exempts it
  from a validator that names it explicitly.

### Consequences

- Good, because documentation edits can no longer turn `main` or a merge
  group red through a generic linter, type checker, test collector or
  conflict-marker scan.
- Good, because the rule is realized once and reaches stamped and
  configuration-inheriting repositories without per-repository edits.
- Bad, because code placed under the root `docs/` (an executable example) is
  no longer linted or collected; such code belongs outside `docs/`, or under
  an explicit validator.
- Neutral, because required status-check contexts and check names are
  unchanged.
