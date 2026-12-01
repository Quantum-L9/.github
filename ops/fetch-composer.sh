#!/usr/bin/env bash
# ops/fetch-composer.sh <dest>
# ops/fetch-composer.sh --check <dest>
#
# Fetch Cursor-Governance ops/scripts/compose_pr_body.py — the one PR-body
# renderer — and the module it imports (org_dotgithub.py) at the commit
# .github/workflows/governance-pr.yml pins, into <dest>/ops/scripts/. The pin is read from that workflow,
# so there is no second copy of it to drift. `make setup` (Repo.mk
# repo-setup) runs the fetch when SEED_COMPOSER_ROOT is unset; it is the only
# network step, so the required test phase reaches none. A pull-request check
# does not run this script: .github/workflows/validate-starters-composer.yml
# checks the same pin out from the default branch. When L9_GITHUB_READ_TOKEN
# is set, git receives it as an Authorization header through GIT_CONFIG_*,
# never in argv or the remote URL. Unset, the fetch stays anonymous and a
# private repository fails closed.
#
# --check <dest> runs no git and touches no network: it exits 0 when both
# composer files are in <dest> and <dest>/.pin names the pin, and otherwise
# names what is missing or stale and exits 1. ops/validate-starters.sh uses
# it so the test phase never fetches.
set -euo pipefail

check=0
if [[ "${1:-}" = "--check" ]]; then
  check=1
  shift
fi
dest="${1:?usage: ops/fetch-composer.sh [--check] <dest>}"
wf=".github/workflows/governance-pr.yml"
pin="$(sed -n 's/^ *COMPOSER: Quantum-L9\/Cursor-Governance@\([0-9a-f]\{40\}\) *$/\1/p' "$wf")"
if [[ -z "$pin" || "$(printf '%s\n' "$pin" | wc -l)" -ne 1 ]]; then
  echo "❌ $wf: expected exactly one 'COMPOSER: Quantum-L9/Cursor-Governance@<40-hex sha>' line" >&2
  exit 1
fi

# compose_pr_body.py imports org_dotgithub at load; both are stdlib-only.
files=(ops/scripts/compose_pr_body.py ops/scripts/org_dotgithub.py)
fresh=1
missing=()
for f in "${files[@]}"; do
  if [[ ! -f "$dest/$f" ]]; then
    fresh=0
    missing+=("$dest/$f")
  fi
done
stale=""
if [[ ! -f "$dest/.pin" ]]; then
  fresh=0
  missing+=("$dest/.pin")
elif [[ "$(cat "$dest/.pin")" != "$pin" ]]; then
  fresh=0
  stale="$dest/.pin names $(head -c 40 "$dest/.pin"), the pin is $pin"
fi
if [[ "$fresh" = 1 ]]; then
  exit 0
fi
if [[ "$check" = 1 ]]; then
  if [[ "${#missing[@]}" -gt 0 ]]; then
    echo "❌ composer missing: ${missing[*]}" >&2
  fi
  if [[ -n "$stale" ]]; then
    echo "❌ composer stale: $stale" >&2
  fi
  exit 1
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
