# #299 admission-record re-audit (pre-written, not yet run)

The auditor (`session_013kCcgPPCbtdjyJpCyJxY9z`) wrote this script on
2026-12-01 for the one admission-record commit on Quantum-L9/.github#299,
which must sit directly on `13262400b8061a8e6ab94c1393f052d25ab6efd9`. The
commit was never written (see [HANDOFF_2026-12-01.md](HANDOFF_2026-12-01.md),
section 2), so the script has **not run against a real commit**.

- **Dry run:** it was run on a scratch simulation of the record commit. Every
  check passed except three that were expected to fail there: C0, C6b, and C5b.
  C5b failed on a path bug, which was then fixed, along with the same bug in
  C3d. The fixed snippets were re-run on the simulation; the whole script was
  not re-run after the fix.
- **Required rename:** ADR-043's `Proposed definitions:` must become
  `Admitted definitions:`. Main's checker only accepts identities listed under
  an ADR's "Admitted definitions" block (`verify_admission_evidence`
  `_admitted_block` / `decision_scope`). Without the rename, the post-merge
  evidence check fails on all 8 subject identities. Check C1f covers this.
- **Usage:** `bash reaudit_299_record.sh <NEW_HEAD_SHA>`.
  - Run it from the root of a full-history scratch clone checked out at the new
    head, never from the workspace.
  - It needs `origin/main` fetched, python3 with PyYAML and jsonschema, and
    `gh api` (REST).
  - It writes to no repository. Its only local side effect is the scratch
    branch `reaudit-simmain` that C8b creates.
  - A full run takes about 9 minutes.
- **Amended after review on #300** (CodeRabbit, 2026-12-01). These are CTO
  edits to the auditor's script. Only a syntax check was run on them, not the
  script:
  - C6a compares whole paths. Previously `grep -w` accepted a root
    `README.md` as a match for `docs/adr/README.md`.
  - C8 now fails on an unexpected exit code or verdict; it used to only print
    them.
  - C8b stops if the simulated merge cannot be built, instead of reusing a
    stale scratch branch.
  - New check C8c: the merge-result `semantics/` tree must equal the approved
    tree.

```bash
#!/usr/bin/env bash
# Read-only re-audit of the #299 admission-record commit (lane AUD, CTO assign 2026-12-01).
# Usage (run from the root of a full-history scratch clone checked out at NEW, never the
# workspace; origin/main fetched): bash reaudit_299_record.sh <NEW_HEAD_SHA>
# Needs python3 with PyYAML + jsonschema, and gh api (REST). Writes nothing to any repository.
#
# Expected values were measured at 13262400 and on a scratch SIMULATION of the record commit
# (sim record commit + sim merge into main, never pushed) on 2026-12-01.
set -uo pipefail
NEW="${1:?usage: $0 <new head sha>}"
BASE=13262400b8061a8e6ab94c1393f052d25ab6efd9          # audited PASS
TREE=aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143          # approved semantics/ tree
DIGEST=sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44
M15='"Once you review and bless it as safe to merge - I APPROVE Admission!"'
RELAY=session_013kCcgLQDJ5e32dDYgTPMLB
ADR=$(ls docs/adr/ADR-043-*.md)
REL=docs/semantic-foundation/v3.46.0
SUB=docs/candidates/auditor-execution-v1/evidence/subject.json
CHK=.claude/skills/l9-projection-admission/scripts/check_admission_closure.py
ROOT=$(git rev-parse --show-toplevel)
FAILS=0; ok(){ echo "PASS $*"; }; bad(){ echo "FAIL $*"; FAILS=$((FAILS+1)); }

[ "$(git rev-parse HEAD)" = "$NEW" ] || { echo "UNRESOLVED: clone HEAD is not $NEW"; exit 2; }

# C0 shape: exactly one commit on BASE (a later pure merge of main is checked separately)
[ "$(git rev-parse "$NEW^")" = "$BASE" ] && [ "$(git rev-list --count "$BASE..$NEW")" = 1 ] \
  && ok "C0 one commit on $BASE" || bad "C0 not exactly one commit on $BASE: $(git log --oneline "$BASE..$NEW" | tr '\n' ';')"

# C1 ADR-043 decision record (ADR-025 shape; verify_admission_evidence.py rules)
st=$(grep -m1 '^\*\*Status:\*\*' "$ADR")
[[ "$st" == '**Status:** Accepted for semantic-foundation v3.46.0'* ]] && ok "C1a Status Accepted for v3.46.0" || bad "C1a Status: $st"
grep -qF -- "$M15" "$ADR" && ok "C1b M15 quoted verbatim" || bad "C1b M15 quote missing/altered"
grep -q '2026-12-01' <<<"$st" && ok "C1c date 2026-12-01 in Status" || bad "C1c date missing in Status"
grep -qF "$RELAY" <<<"$st" && ok "C1d relay $RELAY in Status (DECISION_REF)" || bad "C1d relay session not in Status paragraph"
dec=$(grep -m1 '^\*\*Deciders:\*\*' "$ADR")
grep -qi 'repository owner' <<<"$dec" && ! grep -qi 'pending' <<<"$dec" && ok "C1e $dec" || bad "C1e $dec"
grep -qE '^(#+\s*)?Admitted definitions\b' "$ADR" && ! grep -q '^Proposed definitions' "$ADR" \
  && ok "C1f 'Admitted definitions' block present" || bad "C1f no 'Admitted definitions' heading (post-merge decision_scope would fail on all 8 identities)"
grep -qE "^\| Approved semantic tree \|.*${TREE}" "$ADR" && ok "C1g approved tree $TREE" || bad "C1g subject table does not bind tree $TREE"
grep -qiE '^\| Target class( and authority)? \|\s*\**canonical global semantics' "$ADR" && ok "C1h target class" || bad "C1h target class row"
grep -qE '^\| Release \|.*v3\.46\.0' "$ADR" && ok "C1i release row names v3.46.0" || bad "C1i release row"
diff <(git show "$BASE:$ADR" | grep -E '^- D(1|2|3|4|5|6|7|11|12|13):') <(grep -E '^- D(1|2|3|4|5|6|7|11|12|13):' "$ADR") >/dev/null \
  && ok "C1j D1-D13 lines byte-identical" || bad "C1j D1-D13 text changed"

# C2 ADR index
grep -qE '^- ADR-043: Independent Audit Law and the Auditor Execution Projection$' docs/adr/README.md \
  && ok "C2a index lists ADR-043 without '(Candidate...)'" || bad "C2a index entry: $(grep '^- ADR-043' docs/adr/README.md)"
grep -q 'ADR-001 through ADR-043' docs/adr/README.md && ! grep -q 'ADR-043 is a' docs/adr/README.md \
  && ok "C2b count sentence: ADR-001 through ADR-043 accepted" || bad "C2b index count sentence"

# C3 admitted status lines, exact forms used by v3.44.0 / v3.45.0
r=$(grep -m1 -iE '^(release )?status:' $REL/README.md); m=$(grep -m1 -iE '^(release )?status:' $REL/MANIFEST.md); v=$(grep -m1 -iE '^(release )?status:' $REL/RELEASE_VALIDATION.md)
LONG='\(ADR-043, 2026-12-01\)\. Admission takes effect at the `main` commit that merges the pull request carrying ADR-043\.$'
grep -qE "^Status: \*\*ADMITTED ADDITIVE SUCCESSOR\*\* \(ADR-043, 2026-12-01\)\.$|^Release status: \*\*admitted additive successor\*\* $LONG" <<<"$r" \
  && ok "C3a README: $r" || bad "C3a README: $r"
grep -qE '^Release status: \*\*ADMITTED ADDITIVE SUCCESSOR\*\* \(ADR-043, 2026-12-01\)$' <<<"$m" && ok "C3b MANIFEST: $m" || bad "C3b MANIFEST: $m"
grep -qE "^Release status: \*\*admitted additive successor\*\* $LONG" <<<"$v" && ok "C3c RELEASE_VALIDATION: $v" || bad "C3c RELEASE_VALIDATION: $v"
rs=$(cd .claude/skills/l9-projection-admission/scripts && python3 -I -c "
import sys,pathlib;sys.path.insert(0,'.');import check_admission_closure as c
print(c.release_status(c.Tree(pathlib.Path('$ROOT'),'HEAD'),'v3.46.0'))")
[ "$rs" = ADMITTED ] && ok "C3d parser reads v3.46.0 ADMITTED" || bad "C3d parser: $rs"
sec=$(sed -n '/^## Admission state/,/^## /p' $REL/RELEASE_VALIDATION.md)
if grep -q 'Not admitted' <<<"$sec"; then bad "C3e Admission state still says Not admitted"
elif grep -qF "$DIGEST" <<<"$sec" && grep -qF "$TREE" <<<"$sec"; then ok "C3e Admission state names decision, digest and tree (v3.44.0 shape)"
else bad "C3e Admission state lacks digest/tree"; fi
grep -q 'does not admit itself' $REL/MANIFEST.md && bad "C3f MANIFEST still says ADR-043 'does not admit itself'" || ok "C3f MANIFEST candidate sentence updated"
grep -q 'contains \*\*43\*\* accepted ADRs' $REL/MANIFEST.md && ok "C3g MANIFEST 43 accepted ADRs" || bad "C3g ADR count"

# C4 HASHES reproduce (v3.21.0 procedure)
( sha256sum ./semantics/*.yaml ./docs/adr/ADR-*.md ./docs/adr/README.md; cd $REL && sha256sum ./MANIFEST.md ./README.md ./RELEASE_VALIDATION.md ) \
  | LC_ALL=C sort -k2 | cmp -s - $REL/HASHES.sha256 && ok "C4 HASHES reproduce" || bad "C4 HASHES do not reproduce"

# C5 approved tree and subject digest unchanged
[ "$(git rev-parse HEAD:semantics)" = "$TREE" ] && ok "C5a semantics tree $TREE" || bad "C5a semantics tree $(git rev-parse HEAD:semantics)"
d=$(cd .claude/skills/l9-projection-admission/scripts && python3 -I -c "
import sys,pathlib;sys.path.insert(0,'.');import check_admission_closure as c
t=c.Tree(pathlib.Path('$ROOT'),'HEAD');s=c.load_subject(pathlib.Path('$ROOT/$SUB'));r=c.registration(t,s);print(r['status'],c.digest(r['records']))")
[ "$d" = "pass $DIGEST" ] && ok "C5b subject digest $DIGEST" || bad "C5b subject digest: $d"

# C6 fence: only the record files (+ LANE_SPEC open findings); no tag, no release
ALLOWED="$ADR docs/adr/README.md $REL/HASHES.sha256 $REL/MANIFEST.md $REL/README.md $REL/RELEASE_VALIDATION.md docs/candidates/auditor-execution-v1/LANE_SPEC.md"
extra=$(git diff --name-only "$BASE" "$NEW" | while read -r f; do tr ' ' '\n' <<<"$ALLOWED" | grep -qxF -- "$f" || echo "$f"; done)
[ -z "$extra" ] && ok "C6a changed files within record set: $(git diff --name-only "$BASE" "$NEW" | tr '\n' ' ')" || bad "C6a out-of-fence files: $extra"
ls_del=$(git diff "$BASE" "$NEW" -- docs/candidates/auditor-execution-v1/LANE_SPEC.md | grep -cE '^-[^-]')
ls_of=$(git diff "$BASE" "$NEW" -- docs/candidates/auditor-execution-v1/LANE_SPEC.md | grep -E '^\+.*OPEN FINDING' | grep -ci 'operator')
[ "$ls_del" = 0 ] && [ "$ls_of" = 2 ] && ok "C6b LANE_SPEC: +2 OPEN FINDINGS owner=operator, 0 lines removed" \
  || bad "C6b LANE_SPEC: removed=$ls_del open-findings(operator)=$ls_of (inspect by hand if the owner is on a following line)"
tags=$(gh api 'repos/Quantum-L9/.github/git/matching-refs/tags/v3.46' --jq 'length' 2>/dev/null)
rels=$(gh api 'repos/Quantum-L9/.github/releases?per_page=100' --jq '[.[]|select(.tag_name|test("3\\.46"))]|length' 2>/dev/null)
[ "${tags:-x}" = 0 ] && [ "${rels:-x}" = 0 ] && ok "C6c no v3.46 tag, no release" || bad "C6c tags=$tags releases=$rels"

# C7 validator
VS=$(mktemp); python3 scripts/validate-semantics.py > "$VS" 2>&1 && ok "C7 validate-semantics exit 0 ($(grep -c '^PASS' "$VS") PASS lines)" || bad "C7 validator: $(grep '^FAIL' "$VS" | head -3)"

# C8 main's checker on the branch. Expected (measured on the simulation):
#   --admitted-base v3.45.0 --require released -> exit 0, RELEASED_CANDIDATE,
#        admission.reason "no admitted release on main covers the subject"
#   --admitted-base v3.45.0 --require admitted -> exit 1, same report
#   default base --require released            -> exit 1, REGISTERED: base resolves to v3.44.0
#        (ADR-042 gap); scope fails on l9.source/domain-consumer-bindings@1 (why D11 names the base)
# After the merge (simulated with the merge commit as --main-ref):
#   default base --require admitted            -> exit 0, ADMITTED; admitted_base v3.46.0,
#        admission_commit = the record commit, subject_digest $DIGEST
#   --admitted-base v3.45.0                    -> exit 2 UNRESOLVED "v3.45.0 is older than the
#        verified admitted base v3.46.0; name a newer one" (drop the D11 flag after merge)
cmp -s "$CHK" <(git show origin/main:"$CHK") && ok "C8a in-tree checker == main's" || bad "C8a in-tree checker differs from main"
for spec in "0|RELEASED_CANDIDATE|--admitted-base v3.45.0 --require released" "1|RELEASED_CANDIDATE|--admitted-base v3.45.0 --require admitted" "1|REGISTERED|--require released"; do
  IFS='|' read -r want_rc want_v args <<<"$spec"
  out=$(python3 "$CHK" --checkout . --subject "$SUB" --main-ref origin/main $args 2>/dev/null); rc=$?
  got_v=$(python3 -c 'import json,sys;print(json.loads(sys.stdin.read())["verdict"])' <<<"$out" 2>/dev/null)
  echo "C8 [$args] exit=$rc $(python3 -c 'import json,sys;d=json.loads(sys.stdin.read());print("verdict="+d["verdict"],"| admission:",(d.get("admission") or {}).get("reason"),"| scope:",(d.get("scope") or {}).get("gaps"))' <<<"$out" 2>/dev/null)"
  [ "$rc" = "$want_rc" ] && [ "$got_v" = "$want_v" ] && ok "C8 [$args] exit $rc verdict $got_v as expected" \
    || bad "C8 [$args] expected exit $want_rc verdict $want_v, got exit $rc verdict ${got_v:-none}"
done
# C8b post-merge simulation (scratch only): merge-tree of origin/main + NEW as a local branch,
# then --require admitted with that as --main-ref. Expected exit 0, ADMITTED.
export GIT_AUTHOR_NAME=sim GIT_AUTHOR_EMAIL=sim@local GIT_COMMITTER_NAME=sim GIT_COMMITTER_EMAIL=sim@local
git branch -D reaudit-simmain >/dev/null 2>&1
if MT=$(git merge-tree --write-tree origin/main HEAD) && SM=$(git commit-tree "$MT" -p origin/main -p HEAD -m "SIM merge (scratch)") \
   && git branch reaudit-simmain "$SM" >/dev/null; then
  [ "$(git rev-parse "reaudit-simmain:semantics")" = "$TREE" ] && ok "C8c merge-result semantics tree $TREE" \
    || bad "C8c merge-result semantics tree $(git rev-parse reaudit-simmain:semantics) is not the approved tree; stop and return to the owner"
  out=$(python3 "$CHK" --checkout . --subject "$SUB" --main-ref reaudit-simmain --require admitted 2>/dev/null); rc=$?
else
  out='{}'; rc=99; bad "C8b simulated merge with origin/main could not be created (conflict?); C8b not evaluated"
fi
echo "C8b [post-merge sim, default base, --require admitted] exit=$rc $(python3 -c 'import json,sys;d=json.loads(sys.stdin.read());a=d.get("admission") or {};t=(a.get("tried") or [{}])[0];print("verdict="+d["verdict"],"| base:",(d.get("admitted_base") or {}).get("release"),"| first-tried:",t.get("release"),t.get("reason"),t.get("subject_digest"))' <<<"$out")"
[ "$rc" = 0 ] && ok "C8b post-merge simulation reaches ADMITTED" || bad "C8b post-merge simulation exit $rc"
echo "RESULT failures=$FAILS"
```

Verdicts this auditor issued in the campaign:

| PR and head | Verdict |
|---|---|
| X1 #297@`fbdd9271` | PASS |
| #284@`cbfd9986` | FAIL (1, F-284-1) |
| #298@`b46b05e2` | FAIL (1, F-298-1, PR body only) |
| #299@`8b49046d` | FAIL (1, F-299-1) |
| #299@`6fa06f02` | PASS |
| #299@`8e0ba7b5` | PASS |
| #299@`13262400` | PASS |

The F-298-1 PR-body fix was checked by the CTO, not by the auditor. The CTO
confirmed the justification at line 180 of the PR body.
