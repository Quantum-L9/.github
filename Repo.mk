# Repository implementation for Core Repository Execution V2 (make-v1).
#
# The root Makefile is the Core-owned make-v1 facade, reproduced byte-for-byte
# from Quantum-L9/l9-ci-core tools/l9_repo/facades/make-v1.mk; it defines
# help/setup/validate/check/test and includes this file. Everything this
# repository runs lives here. Do not redefine a facade target in this file.
#
#   make setup     repo-setup     the toolchain the gates need (node, git, curl,
#                                 PyYAML, jsonschema) and the pinned PR-body
#                                 composer in .cache/composer (fetched with
#                                 git here, never in the test phase; skipped
#                                 when Core provides SEED_COMPOSER_ROOT)
#   make validate  repo-validate  SHA pins and semantic-foundation closure (no
#                                 starter suite); in CI, also the
#                                 projection-admission suite when it applies
#   make check     repo-check     the decision packets a change brings, and
#                                 for such a change the semantic closure; no
#                                 other static subset (the SHA-pin audit runs
#                                 once, in validate; tracked bytecode is a
#                                 Core org check)
#   make test      repo-test      test subset: ops/validate-starters.sh suites,
#                                 the suite's only run; no composer fetch, no
#                                 git network operation and no setup step, so
#                                 it needs `make setup` first
#
# `make validate` no longer runs the starter suite; `make test` runs it once.
# Core runs setup and check, in order, on a pull request and in the merge queue,
# and validate and test nightly (l9-ci-core docs/test-phase-nightly.md), so each
# check runs in exactly one phase, with one exception: `make check` also runs the
# semantic closure on a change that carries a decision packet. On a pull request that changes the Foundation or
# the admission code, .github/workflows/projection-admission-tests.yml runs the
# semantic closure and the admission suite. repo-validate also runs scripts/verify-pack.sh
# (offline): it is the only gate on the recorded canonical CI ruleset. Tracked
# Python bytecode is a Core org check, so repo-check does not
# grow a local guard. The registration tool suites (register-birth, register-org-repository,
# admit-profiles; ~170s, each re-runs the semantic validator over a copy of the
# tree) run in .github/workflows/registration-e2e.yml when their inputs change,
# and nightly: not in the required test phase.
.PHONY: repo-setup repo-validate repo-check repo-test \
        activate preflight sync-labels sync-labels-all \
        seed-dry seed-apply birth-bootstrap birth-seed \
        apply-rulesets set-properties pin-actions audit-pins enforce-dry enforce-apply \
        clean

# ─── Core Repository Execution V2 phases ─────────────────────────────────────
# PyYAML for every python3 a gate runs: the system python3 when it has PyYAML,
# otherwise the .venv repo-setup creates. Recipes that reach python3 (directly,
# or through the ops/*.js suites that shell out to `python3`) start with
# $(USE_VENV), so a runner whose python3 lacks PyYAML (Core) sees the same one.
USE_VENV = if [ -x .venv/bin/python3 ]; then export PATH="$(CURDIR)/.venv/bin:$$PATH"; fi;

repo-setup: ## Check node and git; provide a PyYAML + jsonschema interpreter (.venv if needed) and the pinned PR-body composer
	@set -euo pipefail; \
	for tool in node git python3 curl; do \
	  command -v "$$tool" >/dev/null 2>&1 || { echo "❌ $$tool not found — make validate cannot run" >&2; exit 1; }; \
	done; \
	if ! python3 -c 'import yaml, jsonschema' >/dev/null 2>&1 \
	   && ! { [ -x .venv/bin/python3 ] && .venv/bin/python3 -c 'import yaml, jsonschema' >/dev/null 2>&1; }; then \
	  python3 -m venv .venv; \
	  .venv/bin/pip install --disable-pip-version-check --only-binary=:all: "pyyaml==6.0.2" "jsonschema==4.23.0"; \
	fi; \
	if [ -z "$${SEED_COMPOSER_ROOT:-}" ]; then \
	  bash ops/fetch-composer.sh .cache/composer; \
	fi

# The one phase GitHub requires on a pull request and in the merge queue (Core's Analyze), so
# an invalid admission decision stops here, and so does one whose semantics do not validate:
# the packet gate runs scripts/validate-semantics.py when a change brings valid packets. A
# change without a packet costs a git diff.
repo-check: ## Refuse an invalid admission decision packet; SHA-pin audit runs once in repo-validate
	@$(USE_VENV) python3 .claude/skills/l9-projection-admission/scripts/packet_gate.py
	@echo "repo-check: SHA-pin audit runs once in repo-validate; tracked bytecode is a Core org check"

# No prerequisite: the test phase runs no setup step, no composer fetch and no
# git network operation. `make setup` (which Core runs first) provides the
# interpreter and the composer; without them ops/validate-starters.sh names
# what is missing and fails closed. (One suite still downloads a schema with
# curl: ops/test-render-coderabbit.js, owned by #287.)
repo-test: ## The starter suite (ops/validate-starters.sh), its only run; needs `make setup` first
	@$(USE_VENV) bash ops/validate-starters.sh

# ─── One-Shot Activation ─────────────────────────────────────────────────────
activate: ## Run full activation (secret scanning, rulesets, labels, seed, preflight)
	@bash ops/activate-all.sh

# ─── Validation ──────────────────────────────────────────────────────────────
preflight: ## Run preflight health check (read-only)
	@bash scripts/preflight.sh

# Local validate is the SHA-pin audit and semantic-foundation closure.
# The projection-admission suite runs here only in CI, and only when
# ops/admission_suite_scope.py says so: every night. On a pull request Core does not
# run this phase; the admission-suite job of projection-admission-tests.yml runs the
# suite there. The tests that replay past releases are not in it: they run nightly in
# repo-test (ops/test-admission-history.py).
repo-validate: repo-setup ## Validate SHA pins and semantic-foundation closure (no starter suite)
	@set -euo pipefail; $(USE_VENV) \
	bash ops/audit-sha-pins.sh; \
	bash scripts/verify-pack.sh; \
	if python3 -c 'import yaml' >/dev/null 2>&1; then \
	  PY=python3; \
	else \
	  python3 -m venv .venv; \
	  .venv/bin/pip install --disable-pip-version-check --only-binary=:all: "pyyaml==6.0.2"; \
	  PY=.venv/bin/python; \
	fi; \
	"$$PY" scripts/validate-semantics.py; \
	if [ "$${GITHUB_ACTIONS:-}" = true ] \
	   && [ "$$("$$PY" ops/admission_suite_scope.py || echo run)" != skip ]; then \
	  if [ "$$(git rev-parse --is-shallow-repository)" = true ]; then \
	    echo "repo-validate: shallow checkout; fetching full history for the admission tests"; \
	    git fetch --quiet --unshallow origin; \
	  fi; \
	  "$$PY" -m unittest discover -s .claude/skills/l9-projection-admission/tests; \
	fi

# ─── Fan-out Operations ──────────────────────────────────────────────────────
sync-labels: ## Sync org label taxonomy to one repo (REPO=owner/name)
	@test -n "$(REPO)" || (echo "usage: make sync-labels REPO=owner/name (org-wide: make sync-labels-all)" >&2; exit 2)
	@bash scripts/sync-labels.sh "$(REPO)"

sync-labels-all: ## Sync org label taxonomy to every active repo (weekly sweep, on demand)
	@gh workflow run sync-labels-all.yml

seed-dry: ## Dry-run: show which repos would be seeded
	@gh workflow run auto-seed-new-repo.yml -f dry_run=true

seed-apply: ## Seed governance files into all unseeded repos
	@gh workflow run auto-seed-new-repo.yml -f dry_run=false

# ─── Repo Birth ──────────────────────────────────────────────────────────────
birth-bootstrap: ## REMOTE APPLY + attest one newly created repo (REPO=name [CLASS=...])
	@test -n "$(REPO)" || (echo "usage: make birth-bootstrap REPO=<repo-name> [CLASS=<repo-class>]" >&2; exit 2)
	@gh workflow run repo-birth-bootstrap.yml \
		-f target_repo="$(REPO)" \
		-f repo_class="$(CLASS)" \
		-f dry_run=false

birth-seed: ## Seed one newly created repo's applicable files (REPO=name [CLASS=...])
	@test -n "$(REPO)" || (echo "usage: make birth-seed REPO=<repo-name> [CLASS=<repo-class>]" >&2; exit 2)
	@gh workflow run auto-seed-new-repo.yml \
		-f target_repo="$(REPO)" \
		-f repo_class="$(CLASS)" \
		-f dry_run=false

# ─── Rulesets ────────────────────────────────────────────────────────────────
apply-rulesets: ## Apply org rulesets (advisory: evaluate; canonical CI: active)
	@bash scripts/apply-rulesets.sh

# ─── Custom Properties ───────────────────────────────────────────────────────
set-properties: ## Auto-detect and set custom properties on all repos
	@bash ops/set-repo-properties.sh --apply

# ─── SHA Pinning ─────────────────────────────────────────────────────────────
pin-actions: ## Pin floating action refs to current SHA
	@bash ops/pin-actions-sha.sh

audit-pins: ## Audit this repo for floating action refs
	@bash ops/audit-sha-pins.sh

# ─── Policy Enforcement ──────────────────────────────────────────────────────
enforce-dry: ## Dry-run: show policy drift without fixing
	@gh workflow run enforce-policies.yml -f dry_run=true

enforce-apply: ## Enforce policies (auto-correct settings, report missing files)
	@gh workflow run enforce-policies.yml -f dry_run=false

# ─── Cleanup ─────────────────────────────────────────────────────────────────
clean: ## Remove generated artifacts
	@rm -f /tmp/requirements-consumer-ci.txt
	@echo "clean"
