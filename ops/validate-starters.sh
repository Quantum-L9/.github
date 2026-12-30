#!/usr/bin/env bash
# ops/validate-starters.sh
# Runs the ops/test-*.js suites: seed payload selection, the rendered
# dependabot.yml (ops/render-dependabot.js, ADR 0019), the rendered
# .coderabbit.yaml (ops/render-coderabbit.js, ADR 0020; fetches CodeRabbit's
# schema with curl and validates with python3 jsonschema), the repo-class birth
# profile contract, the shared label taxonomy parser, the seed-branch safety
# gate, the branch guard inside both seed workflows and continuous-sync
# (including its class-aware PR-template and caller re-pin management and its
# Preview / Apply modes), the manual-only trigger contract of the distribution
# workflows, the Repo.mk phase partition (this suite's only run is repo-test;
# repo-validate keeps the SHA-pin audit and semantic closure), the
# governance-pr.yml PR-body refresh job, and the advisory
# governance-report.yml posture classification (no unverified all-clear) over
# the registry-derived governed census (needs python3 with PyYAML).
# Run from the root of the Quantum-L9/.github repo.
set -euo pipefail

PASS=0
FAIL=0

echo "=== Quantum-L9 Workflow Starter Validation ==="

# What `make setup` provides, this phase never fetches or installs: no composer
# fetch, no git network operation, no interpreter install. (One suite still
# downloads a schema with curl: ops/test-render-coderabbit.js, owned by #287.)
# ops/test-seed-pr-body.js composes seed PR bodies with the real
# PR-body renderer at the governance-pr.yml pin. Core's required run
# prefetches that pin and sets SEED_COMPOSER_ROOT; otherwise `make setup`
# (Repo.mk repo-setup) fetched it into .cache/composer, and this only checks
# it, offline. Anything missing is named and fails closed before a suite runs.
setup_missing=0
if [[ -z "${SEED_COMPOSER_ROOT:-}" ]]; then
  if bash ops/composer-pin.sh check .cache/composer; then
    export SEED_COMPOSER_ROOT=.cache/composer
  else
    echo "❌ pinned PR-body composer missing or stale in .cache/composer — run \`make setup\`"
    setup_missing=1
  fi
fi
if command -v python3 &>/dev/null; then
  for module in yaml:PyYAML jsonschema:jsonschema; do
    if ! python3 -c "import ${module%%:*}" &>/dev/null; then
      echo "❌ ${module##*:} is not importable by python3 — run \`make setup\`"
      setup_missing=1
    fi
  done
fi
if [[ "$setup_missing" -ne 0 ]]; then
  echo "❌ Validation FAILED — run \`make setup\` before \`make test\`; the test phase never fetches the composer or installs the interpreter"
  exit 1
fi

# The JS suites are most of this gate. A runner without node used to skip
# them and still report success; that is a failure, not a pass.
if ! command -v node &>/dev/null; then
  echo "❌ node not found — the ops/test-*.js suites cannot run"
  FAIL=$((FAIL+1))
else
  # The composer itself, and the governance-report suite, run under python3.
  if ! command -v python3 &>/dev/null; then
    echo "❌ python3 not found — the composer and the governance-report suite cannot run"
    FAIL=$((FAIL+1))
  fi
  for t in \
    ops/test-phase-partition.js \
    ops/test-build-seed-payload.js \
    ops/test-seed-payload-consumer-gates.js \
    ops/test-render-dependabot.js \
    ops/test-render-coderabbit.js \
    ops/test-repo-class-profile.js \
    ops/test-vulnerability-alerts-enforcement.js \
    ops/test-label-taxonomy.js \
    ops/test-seed-branch-safety.js \
    ops/test-seed-pr-body.js \
    ops/test-seed-workflow-branch-guard.js \
    ops/test-continuous-sync-branch-guard.js \
    ops/test-distribution-triggers.js \
    ops/test-governance-pr-body.js \
    ops/test-birth-bootstrap-workflow.js \
    ops/test-birth-registry-workflow.js \
    ops/test-org-admission-workflow.js \
    ops/test-registry-completeness.js \
    ops/test-secret-drift-workflow.js \
    ops/test-fetch-composer.js \
    ops/test-validate-starters-setup.js \
    ops/test-pr-test-budget.js \
    ops/test-read-token-boundary.js \
    ops/test-governance-report.js; do
    if node "$t"; then
      echo "✅ $t"
      PASS=$((PASS+1))
    else
      echo "❌ $t"
      FAIL=$((FAIL+1))
    fi
  done
  echo ""
fi

# The registration tool suites (ADR-039 birth registration, ADR-040
# organization-repository admission, lane K profile admission) run the real
# tools and the full semantic validator against a copy of this tree (~170s).
# They run in .github/workflows/registration-e2e.yml when an input they read
# changes, and nightly; not here, on every pull request's required check.

# GitHub settings as code: the offline validator against this tree, then the
# suite against copies with one defect each (needs python3 with PyYAML and
# jsonschema).
if python3 ops/validate-settings.py && python3 ops/test-validate-settings.py; then
  echo "✅ ops/validate-settings.py + ops/test-validate-settings.py"
  PASS=$((PASS+1))
else
  echo "❌ ops/validate-settings.py + ops/test-validate-settings.py"
  FAIL=$((FAIL+1))
fi

# The per-ledger corpus copies the semantic validator gives its negative cases are as
# independent as a whole-corpus deep copy, and a check that changes the shared corpus
# fails the run (needs PyYAML).
if python3 ops/test-validate-semantics-corpus.py; then
  echo "✅ ops/test-validate-semantics-corpus.py"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-validate-semantics-corpus.py"
  FAIL=$((FAIL+1))
fi

# The semantic validator runs its checks in worker processes: the output equals the
# serial run's whatever the order, and a check whose worker raised or died is a named
# failure (needs PyYAML).
if python3 ops/test-validate-semantics-parallel.py; then
  echo "✅ ops/test-validate-semantics-parallel.py"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-validate-semantics-parallel.py"
  FAIL=$((FAIL+1))
fi

# When `make validate` runs the projection-admission suite (needs PyYAML).
if python3 ops/test-admission-suite-scope.py; then
  echo "✅ ops/test-admission-suite-scope.py"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-admission-suite-scope.py"
  FAIL=$((FAIL+1))
fi

# The projection-admission tests that replay this repository's own releases, each release
# once. Core runs `make test` only at night, never on a pull request. They read the full
# history, which the nightly's `make validate` has already fetched, and fail without it.
if python3 ops/test-admission-history.py; then
  echo "✅ ops/test-admission-history.py"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-admission-history.py"
  FAIL=$((FAIL+1))
fi

if bash ops/test-ci-signal-output.sh; then
  echo "✅ ops/test-ci-signal-output.sh"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-ci-signal-output.sh"
  FAIL=$((FAIL+1))
fi

if bash ops/test-sync-org-files.sh; then
  echo "✅ ops/test-sync-org-files.sh"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-sync-org-files.sh"
  FAIL=$((FAIL+1))
fi

if bash ops/test-activate-all.sh; then
  echo "✅ ops/test-activate-all.sh"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-activate-all.sh"
  FAIL=$((FAIL+1))
fi
# The canonical PR template's machine contract. node is required here, not
# optional: every governed PR body is composed from this one file.
if node ops/test-pr-template.js; then
  echo "✅ ops/test-pr-template.js"
  PASS=$((PASS+1))
else
  echo "❌ ops/test-pr-template.js"
  FAIL=$((FAIL+1))
fi
if command -v yamllint &>/dev/null; then
  echo ""
  echo "=== yamllint (distributed labels) ==="
  if yamllint -c .yamllint.yml .github/labels.yml; then
    echo "✅ yamllint labels.yml"
    PASS=$((PASS+1))
  else
    echo "❌ yamllint labels.yml"
    FAIL=$((FAIL+1))
  fi
fi

echo ""
echo "================================"
echo "Results: $PASS passed, $FAIL failed"
echo "================================"

if [ "$FAIL" -gt 0 ]; then
  echo "❌ Validation FAILED — fix issues above before committing"
  exit 1
else
  echo "✅ All starters validated successfully"
  exit 0
fi
