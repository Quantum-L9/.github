# Quantum-L9 Organization — Copilot Instructions

## Architecture

This organization uses a governed CI constellation. All CI pipelines are owned by
`l9-ci-core` (central CI orchestrator) and `l9-ci-sdk` (execution engine). Never write
CI workflows at all — canonical CI is `Quantum-L9/l9-ci-core/.github/workflows/org-ci.yml`,
enforced by an organization required-workflow ruleset.

`Quantum-L9/.github` `policies/ORG_INVARIANTS.yaml` is the canonical location of
organization policy. Its current revision, 4.1.0, is a candidate and is not
owner-admitted (`Quantum-L9/.github` `policies/ORG_INVARIANTS.yaml` header, line 6).
Admission is determined only by `Quantum-L9/.github` `policies/verify_release.py
--subject policies/ORG_INVARIANTS.yaml`, which checks the owner-signed
`policies/ADMISSION.yaml` (absent until the owner signs) against
`policies/admission-trust.yaml`. Do not treat 4.1.0 as admitted policy
until that verifier succeeds on the default branch. Read admission state from the
verifier, never from a document's status line:
`policies/OWNER_ADMISSION_PACKET.md` is non-authoritative owner guidance, and its
`Status` line is informational. No admitted record states which policy revision
is in force while 4.1.0 is a candidate; the header (lines 4-5) and
`policies/DECISION_RECORD.md` (Predecessor) only name its predecessor,
`Quantum-L9/Cursor-Governance` `ORG_INVARIANTS.yaml` 4.0.0 at
`59c0b3e0fae7418c67b7e3be76c4e3f412ad49dd`. Which revision is in force until
admission is an owner decision that is not yet recorded; do not state either
revision as in force.
Organization semantics remain authoritative over local operating law.
`CANONICAL_LAW.md` in `Quantum-L9/Cursor-Governance` is not the organization
policy source; it is local operating law. `rules/*.mdc` are local operating rules.

## Language & Tooling

### Python
- **Formatter/linter:** ruff (format + check). Never use Black or isort.
- **Type checker:** mypy (strict, blocking). Never use Pyright.
- **Test framework:** pytest with pytest-cov. Never use unittest directly.
- **Package manager:** uv preferred, pip acceptable. Never use Poetry or Pipenv.
- **Build system:** setuptools with `pyproject.toml`. Never use hatchling or flit.
- **Dependency pins:** exact versions (`==`). CI tool versions (ruff, mypy, pytest) are Core-owned: install them via `Quantum-L9/l9-ci-core/.github/actions/install-consumer-ci@<full-sha>`; never copy a Core pin file into a consumer.

### TypeScript / JavaScript
- **Formatter/linter:** Biome (format + lint + import organization). Never use Prettier.
- **Supplemental linting:** ESLint only for framework-specific plugins Biome lacks.
  Never use ESLint for formatting.
- **Type checker:** `tsc --noEmit`.
- **Test framework:** vitest.

## CI Conventions

- All GitHub Actions MUST be pinned to full 40-character commit SHAs. Never use
  floating refs like `@main`, `@v1`, or `@latest`.
- Workflow permissions MUST be least-privilege (`contents: read` default). Only
  grant `write` scopes on the specific job that needs them.
- Immutable checkout: use raw `git fetch --depth=1` of `github.sha`, not
  `actions/checkout` with default settings.
- CI tool versions are pinned centrally in `l9-ci-core` `toolchain-lock.json` and installed through `install-consumer-ci`; a consumer carries no CI tool pin file.

## Repository Standards

- Every repo MUST have `.github/CODEOWNERS` with `@Quantum-L9/platform` as default owner.
- Every repo MUST have `.github/dependabot.yml` for automated dependency updates.
- Type checking is required and blocking. No global `--ignore-missing-imports`.
- Coverage threshold is advisory (`0`) unless explicitly raised per-repo.

## Forbidden Patterns

- Never suggest auto-merge for Dependabot PRs.
- Never generate CI that duplicates `l9-ci-core`'s analysis pipeline (semgrep,
  normalize, publish).
- Never restore `workflow-templates/`. Organization CI is the l9-ci-core required workflow.
- Never add Sonar, Prettier, Poetry, or PacketEnvelope to any repo.
- Never reference `cryptoxdog/golden-repo` — it is superseded.

## Security

- Secret scanning is enabled org-wide (alerts only, advisory).
- Push protection is NOT enabled — do not assume secrets are blocked at push time.
- Never commit secrets, tokens, or credentials. Use GitHub Secrets or environment
  variables.
- Report vulnerabilities via SECURITY.md (coordinated disclosure, not public issues).

## Code Style

- Prefer explicit over implicit.
- Prefer composition over inheritance.
- All public functions must have type annotations (Python) or TypeScript types.
- Docstrings on all public APIs (Google style for Python).
- Error messages must include the actual value that failed validation.
