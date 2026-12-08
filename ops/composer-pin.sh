#!/usr/bin/env bash
# ops/composer-pin.sh pin
# ops/composer-pin.sh check <dest>
#
# The one place that knows the pinned PR-body composer: the
# `COMPOSER: Quantum-L9/Cursor-Governance@<sha>` line in
# .github/workflows/governance-pr.yml, and whether a composer directory holds
# that pin. Network-free by construction: it runs no git and no downloader, so
# the required test phase (ops/validate-starters.sh) may call it.
# ops/fetch-composer.sh sources it for the same pin, and stays the only
# script that fetches; the test phase never calls it.
#
#   pin            print the pin (exactly one 40-hex line, else exit 1)
#   check <dest>   exit 0 when <dest> holds both composer files and
#                  <dest>/.pin names the pin; otherwise name what is missing
#                  or stale and exit 1
#
# Run from the root of the Quantum-L9/.github repo. Sourced, it defines
# composer_pin, composer_files and composer_check and runs nothing.

composer_files=(ops/scripts/compose_pr_body.py ops/scripts/org_dotgithub.py)

# Print the pin governance-pr.yml names; exit 1 unless it names exactly one.
composer_pin() {
  local wf=".github/workflows/governance-pr.yml"
  local pin
  pin="$(sed -n 's/^ *COMPOSER: Quantum-L9\/Cursor-Governance@\([0-9a-f]\{40\}\) *$/\1/p' "$wf")"
  if [[ -z "$pin" || "$(printf '%s\n' "$pin" | wc -l)" -ne 1 ]]; then
    echo "❌ $wf: expected exactly one 'COMPOSER: Quantum-L9/Cursor-Governance@<40-hex sha>' line" >&2
    return 1
  fi
  printf '%s\n' "$pin"
}

# composer_check <dest> [quiet]: 0 when <dest> is fresh at the pin. Unless a
# second argument is given, name each missing file and a stale .pin on stderr.
composer_check() {
  local dest="${1:?usage: composer_check <dest>}"
  local quiet="${2:-}"
  local pin
  pin="$(composer_pin)" || return 1
  local missing=() stale="" f
  for f in "${composer_files[@]}"; do
    [[ -f "$dest/$f" ]] || missing+=("$dest/$f")
  done
  if [[ ! -f "$dest/.pin" ]]; then
    missing+=("$dest/.pin")
  elif [[ "$(cat "$dest/.pin")" != "$pin" ]]; then
    stale="$dest/.pin names $(head -c 40 "$dest/.pin"), the pin is $pin"
  fi
  if [[ "${#missing[@]}" -eq 0 && -z "$stale" ]]; then
    return 0
  fi
  if [[ -z "$quiet" ]]; then
    if [[ "${#missing[@]}" -gt 0 ]]; then
      echo "❌ composer missing: ${missing[*]}" >&2
    fi
    if [[ -n "$stale" ]]; then
      echo "❌ composer stale: $stale" >&2
    fi
  fi
  return 1
}

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
  set -euo pipefail
  case "${1:-}" in
    pin) composer_pin ;;
    check) composer_check "${2:?usage: ops/composer-pin.sh check <dest>}" ;;
    *)
      echo "usage: ops/composer-pin.sh pin | check <dest>" >&2
      exit 2
      ;;
  esac
fi
