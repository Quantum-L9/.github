#!/usr/bin/env bash
# ops/fetch-composer.sh <dest>
#
# Fetch Cursor-Governance ops/scripts/compose_pr_body.py — the one PR-body
# renderer — and the module it imports (org_dotgithub.py) at the commit
# .github/workflows/governance-pr.yml pins, into <dest>/ops/scripts/. The pin
# and the freshness check come from ops/composer-pin.sh, the one copy of that
# logic, which this script sources. `make setup` (Repo.mk repo-setup) runs this
# fetch when SEED_COMPOSER_ROOT is unset; it is the composer's only git
# network operation. The required test phase never calls this script; it
# checks the composer with ops/composer-pin.sh, which runs no git. A
# pull-request check does not run this script either:
# .github/workflows/validate-starters-composer.yml checks the same pin out from
# the default branch. When L9_GITHUB_READ_TOKEN is set,
# git receives it as an Authorization header through GIT_CONFIG_*, never in
# argv or the remote URL. Unset, the fetch stays anonymous and a private
# repository fails closed.
set -euo pipefail

dest="${1:?usage: ops/fetch-composer.sh <dest>}"
# shellcheck source=ops/composer-pin.sh
source "$(dirname "${BASH_SOURCE[0]}")/composer-pin.sh"
pin="$(composer_pin)"
# compose_pr_body.py imports org_dotgithub at load; both are stdlib-only.
files=("${composer_files[@]}")
if composer_check "$dest" quiet; then
  exit 0
fi

mkdir -p "$dest"
repo="$dest/.git-fetch"
if [[ ! -d "$repo/.git" ]]; then
  git init -q "$repo"
fi
token="${L9_GITHUB_READ_TOKEN:-}"
unset L9_GITHUB_READ_TOKEN
export GIT_TERMINAL_PROMPT=0
if [[ -n "$token" ]]; then
  basic="$(printf 'x-access-token:%s' "$token" | base64 | tr -d '\n')"
  unset token
  count="${GIT_CONFIG_COUNT:-0}"
  export "GIT_CONFIG_KEY_${count}=http.https://github.com/.extraheader"
  export "GIT_CONFIG_VALUE_${count}=AUTHORIZATION: basic ${basic}"
  export GIT_CONFIG_COUNT="$((count + 1))"
  unset basic
fi
git -C "$repo" fetch -q --depth=1 --filter=blob:none \
  https://github.com/Quantum-L9/Cursor-Governance.git "$pin"
for f in "${files[@]}"; do
  mkdir -p "$(dirname "$dest/$f")"
  git -C "$repo" show "$pin:$f" > "$dest/$f.tmp"
  mv "$dest/$f.tmp" "$dest/$f"
done
printf '%s\n' "$pin" > "$dest/.pin"
