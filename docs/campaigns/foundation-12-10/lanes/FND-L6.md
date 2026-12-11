LANE TASK — FND-L6 · Foundation PR closure and Founder decision packets
CTO: session_017xwbxxRetfs6tkPoyirMe6 · campaign foundation-12-10 · operator-launched session.
Lane repository (push): Quantum-L9/.github. Read-only: Cursor-Governance, l9-conformance, l9-state.
First commit of your first PR: docs/campaigns/foundation-12-10/lanes/FND-L6.md = this task block verbatim.

FACTS (verified by the CTO 2026-12-11 ~18:40Z; re-verify before acting)
- main is red since #368 (8dfbd788): RealHistoryCriterionIII fails "predecessor v3.56.0: its decision record binds no approved semantics/ tree" (ADR-047 status-line sentence read as a disclaimer).
- #371 (claude/fnd-l5-admission-correction-v2 @52244386ef) is the fix; FND-D8 is the Founder decision on it. mergeable_state=clean; check "body / body" is CANCELLED at that head (not green); Codex review failed on usage limit (no findings).
- #369 (claude/fnd-l5-v3570-fixture-ir2-cnv17 @d8ad145489) = v3.57.0 candidate (fixture-ir@2 idempotency_key + CNV-17 product_authored_source); green at a head built before #371; measured from v3.56.0, so blocked until #371 lands.
- #359 (CNV-17 candidate) is folded into #369 (FND-A35). #352, #355 are 12-10 analysis docs with failing "check" and empty Problem sections.

SCOPE, in order
1. #371: own it to ready-to-merge at a live head: re-run/repair the cancelled check at its root cause, every check green, threads resolved. Do not change its accepted design (FND-A73/A78/A115/A122/A128). Lane FND-L7 will simplify that mechanism later; do not pre-empt it here.
2. Founder packet for #371: write docs/candidates/founder-decisions/FND-D8.md (#371 number, exact head SHA, required-check list with conclusions at that head, mergeable_state, what merging changes in admitted history (ADR-047 bytes + v3.56.0 HASHES entry only, admission commit unchanged), the exact merge instruction line the Founder would give). Commit it on #371's branch only if FND-D8.md is inside #371's existing paths; otherwise put it in your FND-L6 PR.
3. #369: the moment #371 merges, merge origin/main into #369's branch (never rebase), recompute release/ADR numbers if they moved, and run make validate check, discover_admission_subject.py --declared, check_admission_closure.py --require released. Produce docs/candidates/founder-decisions/v3.57.0.md: exact head, the ADMIT-SUBJECT line as the admission skill emits it (subject commit + sha256), closure result, every unresolved obligation named. Stop at RELEASED_CANDIDATE; never write an Accepted record or an ADR acceptance.
4. Disposition the rest of the .github open inventory except #362, #363, #364, #372, #361 (owned by FND-L9/FND-L10): #359 → close as superseded by #369 with a comment naming FND-A35 and #369 (closing a superseded candidate is within lane; never close any other PR). #352, #355 → qualify: fix the failing check at root cause if the content is still campaign record; if superseded, write CTO-QUESTION with the exact superseding artifact. Record each disposition in FND-L6.md.
5. HOLD: G8 conformance apply (FND-L5 task 2) belongs to FND-L10; do not start it.

DEPENDENCIES: steps 1, 2, 4 start immediately. Step 3 waits only on #371's merge (the Founder's). Never wait idle: do 4 while 3 waits.

ACCEPTANCE
- #371: every check green at one head; CTO-STATUS: ready-to-merge 371 <sha>; FND-D8 packet names that same sha.
- #369: merged-with-main head green; closure command output pasted in the PR; v3.57.0 packet names that head and its ADMIT-SUBJECT line byte-exact.
- Every remaining PR in scope has a recorded disposition; zero undispositioned PRs in scope.
- Founder packets contain facts and exact instruction lines only, no recommendation that pre-decides an owner decision.

PUBLICATION: PR_REMEDIATE=0 make pr for FND-L6 (brief + founder packets). Updates to #371/#369 are pushes to their existing open branches (allowed: advancing an open PR). One PR for FND-L6.

PROHIBITED: any merge; any admission record, Accepted status or ADMIT-SUBJECT authored as owner; edits to semantics/ outside #369's existing paths; reopening v3.55.0 or v3.56.0 admission; new admission machinery; touching #362/#363/#364/#372/#361; rebase or force-push.
