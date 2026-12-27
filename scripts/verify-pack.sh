#!/usr/bin/env bash
# Offline, deterministic v3.1 assertions. Makes no network calls.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
fail=0
ok(){ echo "OK  $*"; }
bad(){ echo "!!  $*"; fail=1; }

if grep -A4 '^      strict:' .github/workflows/governance-pr.yml | grep -q 'default: false'; then
  ok "PR governance defaults advisory"
else bad "PR governance does not default strict=false"; fi

if grep -q 'core.setFailed' .github/workflows/governance-issue.yml; then
  bad "issue governance contains core.setFailed"
else ok "issue governance cannot fail the run"; fi

# Every advisory ruleset stays evaluate. The one exception is the canonical
# CI ruleset (rulesets/l9-canonical-ci-required.json): it is the recorded
# state of the organization binding of every default branch to
# Quantum-L9/l9-ci-core main org-ci.yml, kept as code so a change to it is
# reviewable. Live can differ from it until the operator applies the file;
# rulesets/README.md says how. Nothing here reads the live ruleset.
for f in rulesets/*.json; do
  mode=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["enforcement"])' "$f")
  if [[ "$(basename "$f")" == l9-canonical-ci-required.json ]]; then
    [[ "$mode" == active ]] && ok "$(basename "$f") active (canonical CI)" || bad "$(basename "$f") must be active"
    python3 - "$f" <<'PYJ' || fail=1
import json, sys
doc = json.load(open(sys.argv[1]))
rules = {rule["type"]: rule["parameters"] for rule in doc["rules"]}
assert len(rules["workflows"]["workflows"]) == 1, "exactly one required workflow"
wf = rules["workflows"]["workflows"][0]
assert wf["path"] == ".github/workflows/org-ci.yml" and wf["ref"] == "refs/heads/main", "canonical workflow binding"
# 1285564308 is Quantum-L9/l9-ci-core. The path and ref alone would also match
# an org-ci.yml in any other repository.
assert wf["repository_id"] == 1285564308, "canonical workflow repository (Quantum-L9/l9-ci-core)"
assert rules["required_status_checks"]["strict_required_status_checks_policy"] is True, "strict required status checks"
assert [c["context"] for c in rules["required_status_checks"]["required_status_checks"]] == ["Analyze (central Core)"], "required check context"
refs = doc["conditions"]["ref_name"]
assert refs["include"] == ["~DEFAULT_BRANCH"] and refs["exclude"] == [], "default-branch target, no excluded ref"
# Every repository, .github included, and the pull-request rule live carries:
# applying the file replaces every rule, so a rule missing here is removed.
names = doc["conditions"]["repository_name"]
assert names["include"] == ["~ALL"] and names["exclude"] == [], "every repository is targeted"
assert "pull_request" in rules, "pull-request rule"
assert rules["pull_request"]["required_approving_review_count"] == 0, "pull-request rule requires no approval count"
# Bypass actors (rulesets/README.md). Org law decides which standing entries
# exist: policies/ORG_INVARIANTS.yaml L9-ORG-013 and bypass_policy deny every
# standing bypass except an entry bypass_policy.standing_entries lists for this
# file. Policy 4.1.0 has no such list, so under it the only passing record is [].
# This script grants nothing itself: an entry org law does not list fails here.
actors = doc["bypass_actors"]
admitted = []
if actors:
    try:
        import yaml
    except ImportError:
        raise AssertionError("bypass actors are recorded and PyYAML is unavailable, so org law cannot be read to admit them")
    policy = yaml.safe_load(open("policies/ORG_INVARIANTS.yaml", encoding="utf-8"))
    admitted = [
        {"actor_id": None, "actor_type": entry["actor_type"], "bypass_mode": entry["bypass_mode"]}
        for entry in (policy.get("bypass_policy") or {}).get("standing_entries") or []
        if entry.get("ruleset_record") == sys.argv[1]
    ]
denied = [actor for actor in actors if actor not in admitted]
assert not denied, f"bypass actors org law does not admit on the canonical CI ruleset: {denied}"
assert len(actors) == len({json.dumps(actor, sort_keys=True) for actor in actors}), "duplicate bypass actor"
print(f"OK  l9-canonical-ci-required.json binds l9-ci-core org-ci.yml@main with strict Analyze (central Core); bypass actors: {len(actors)}, each listed by org law")
PYJ
  else
    [[ "$mode" == evaluate ]] && ok "$(basename "$f") evaluate" || bad "$(basename "$f") is $mode"
  fi
done

if grep -rEi '\b(pytest|ruff|pyright|semgrep|codeql|npm test|tox)\b' .github/workflows/ | grep -vE '^[^:]+:[[:space:]]*#'; then
  bad "defaults workflow duplicates CI execution"
else ok "no CI execution duplicated in defaults workflows"; fi

if grep -q 'secret_scanning_push_protection_enabled_for_new_repositories=true' scripts/enable-secret-scanning.sh \
   && ! grep -q -- '--with-push-protection' scripts/enable-secret-scanning.sh; then
  bad "push protection can be enabled without explicit opt-in"
else ok "push protection guarded by explicit opt-in"; fi

for p in \
 .github/ISSUE_TEMPLATE/config.yml \
 .github/pull_request_template.md \
 .github/workflows/governance-report.yml \
 .github/dependabot.yml \
 policies/governance-caller.yml \
 docs/ADVISORY.md docs/BOUNDARIES.md; do
  [[ -f "$p" ]] && ok "present $p" || bad "missing $p"
done

for s in scripts/*.sh; do
  bash -n "$s" && ok "shell syntax $(basename "$s")" || bad "shell syntax $(basename "$s")"
done

python3 - <<'PY' || exit 1
import json, pathlib
try:
    import yaml
except ImportError:
    print('NOTE PyYAML unavailable; JSON validated, YAML validation skipped')
else:
    for p in list(pathlib.Path('.github/workflows').glob('*.yml')) + \
             list(pathlib.Path('.github/ISSUE_TEMPLATE').glob('*.yml')) + \
             list(pathlib.Path('templates').glob('*.yml')):
        yaml.safe_load(p.read_text())
        print('OK  yaml', p)
for p in pathlib.Path('rulesets').glob('*.json'):
    json.loads(p.read_text()); print('OK  json', p)
PY

[[ "$fail" == 0 ]] || exit 1
echo "PASS v3.1 pack is advisory (canonical CI active) and boundary-clean"
