#!/usr/bin/env bash
# FND-L3 witnesses: apply each candidate case to a fresh scratch clone of BASE and record
# the RC-034 / make validate outcome. Writes only under SCRATCH; never touches this checkout.
#
#   bash docs/candidates/planner-binding/tools/witness.sh SCRATCH [BASE]
#
# BASE defaults to origin/main. Each case prints `CASE <name> expect=<pass|fail> rc=<n>`;
# the script exits 1 when any case's outcome differs from its expectation.
set -euo pipefail
SCRATCH="${1:?usage: witness.sh SCRATCH [BASE]}"
BASE="${2:-origin/main}"
REPO="$(git rev-parse --show-toplevel)"
CAND="$REPO/docs/candidates/planner-binding"
TOOL="$CAND/tools/candidate.py"
BASE_SHA="$(git -C "$REPO" rev-parse "$BASE")"
mkdir -p "$SCRATCH"
echo "BASE $BASE_SHA"

fresh() { # fresh <dir>: a clean clone of BASE
  rm -rf -- "${SCRATCH:?}/$1"
  git clone -q --no-hardlinks "$REPO" "$SCRATCH/$1"
  git -C "$SCRATCH/$1" checkout -q --detach "$BASE_SHA"
}

status=0
run_case() { # run_case <name> <expect> <block> <variant> [mutation-sed]
  local name="$1" expect="$2" block="$3" variant="$4" mutation="${5:-}"
  fresh "$name"
  local blockfile="$SCRATCH/$name.block.yaml"
  cp "$block" "$blockfile"
  if [ -n "$mutation" ]; then sed -i -e "$mutation" "$blockfile"; fi
  python3 "$TOOL" apply --checkout "$SCRATCH/$name" --block "$blockfile" --variant "$variant" >/dev/null
  local rc=0
  (cd "$SCRATCH/$name" && make validate >"$SCRATCH/$name.validate.log" 2>&1) || rc=$?
  # A semantic change to a released file always fails SC-008 against the latest release's
  # HASHES.sha256 until a release directory is cut; the release version is the CTO's, so the
  # candidate witnesses "pass" as: RC-034 passes and the only other failures are that
  # SC-008 line for semantics/domain_consumer_bindings.yaml and its SC-010 closure summary.
  local log="$SCRATCH/$name.validate.log" outcome=fail
  local other
  other="$(grep -E '^FAIL' "$log" | grep -v -E '^FAIL SC-008 .*\./semantics/domain_consumer_bindings\.yaml=' | grep -v -c -E '^FAIL semantic-foundation closure: 1 unresolved' || true)"
  if [ "$rc" -eq 0 ] || { grep -q '^PASS RC-034 ' "$log" && [ "$other" = "0" ]; }; then outcome=pass; fi
  echo "CASE $name expect=$expect outcome=$outcome make_validate_rc=$rc $(grep -m1 -E '^FAIL RC-034' "$log" | cut -c1-220)"
  [ "$outcome" = "$expect" ] || status=1
}

STRUCT="$SCRATCH/structural"
mkdir -p "$STRUCT"
# Structural witness only: a placeholder MAJOR.MINOR.PATCH, never a pin.
python3 "$TOOL" render --variant B --structural-skill-version 1.0.0 --out "$STRUCT/B.yaml"
python3 "$TOOL" render --variant A --structural-skill-version 1.0.0 --out "$STRUCT/A.yaml"

run_case current-A pass "$CAND/records/strategic-planner@2.variant-A.yaml" A
run_case current-B pass "$CAND/records/strategic-planner@2.variant-B.yaml" B
run_case structural-A pass "$STRUCT/A.yaml" A
run_case structural-B pass "$STRUCT/B.yaml" B
# Negative controls (each must fail RC-034).
run_case neg-identity-renamed fail "$STRUCT/B.yaml" B 's/identity: strategic-planner/identity: l9-strategic-plan/'
run_case neg-skill-version-missing fail "$STRUCT/B.yaml" B '/skill_version:/d'
run_case neg-successor-without-resolution fail "$STRUCT/B.yaml" A
run_case neg-wrong-predecessor fail "$STRUCT/B.yaml" B 's#successor_of: l9.domain-consumer-binding/strategic-planner@1#successor_of: l9.domain-consumer-binding/gar@1#'
run_case neg-unregistered-repository fail "$STRUCT/B.yaml" B 's/#cursor-governance/#l9-strategic-plan/'
run_case neg-grants-permissions fail "$STRUCT/B.yaml" B 's/binding_grants_permissions: false/binding_grants_permissions: true/'
run_case neg-skill-carries-actor fail "$STRUCT/B.yaml" B 's#^    kind: skill#    kind: skill\n    actor_ref: l9.actor-registry/global@1\#claude-code#'
# Predicted admission subject of the candidate as committed (variant B), against the
# verified admitted base; BASE stands in for the main ref because the scratch clone's
# origin is this checkout.
python3 "$REPO/.claude/skills/l9-projection-admission/scripts/discover_admission_subject.py" \
  --checkout "$SCRATCH/current-B" --main-ref "$BASE_SHA" \
  --write-subject "$SCRATCH/subject.current-B.json" >"$SCRATCH/discover.current-B.json" || status=1
echo "SUBJECT $(tr -d '\n ' <"$SCRATCH/subject.current-B.json")"
for c in current-A current-B structural-A structural-B; do
  echo "DIGEST $c $(sha256sum "$SCRATCH/$c/semantics/domain_consumer_bindings.yaml" | cut -d' ' -f1)"
done
exit "$status"
