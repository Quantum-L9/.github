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

---

## CTO DIRECTIVE received (step 1a)

`CTO DIRECTIVE [FND-L6 audited brief, sha256 5980f6d7…dda774]`, from session
`session_017xwbxxRetfs6tkPoyirMe6`, master audit M-ASN-FND-04 of #368:

1a. Confirm at #371's head that `RealHistoryCriterionIII` passes and paste the run in #371. A PR
touching `docs/adr/**` or `docs/semantic-foundation/**` must trigger
`.claude/skills/l9-projection-admission/tests`; a trigger outside #371's paths goes in this PR.
Optional: correct the "successor candidate" wording at `scripts/validate-semantics.py:15604-15605`
and `:15612`.

## Record

| Item | Disposition | Evidence |
|---|---|---|
| #371 | Owned to ready-to-merge. Cancelled `body / body` (run 48763280482) was a superseded duplicate under the `pr-body-*` concurrency group; job re-run, `success`. No design change. | `docs/candidates/founder-decisions/FND-D8.md` |
| #371 regression guard | `RealHistoryCriterionIII` FAIL on `main` @ `8dfbd788`, OK at #371 @ `52244386`. | FND-D8.md; comment on #371 |
| CI gap (1a) | `.github/workflows/projection-admission-tests.yml` runs the admission suite on PRs and `main` pushes touching `docs/adr/**`, `docs/semantic-foundation/**`, `semantics/**`, `scripts/validate-semantics.py` or the skill. | this PR |
| Wording (1a, optional) | `scripts/validate-semantics.py` DOMAIN_010 comments for technical-coordination@2 (projection and composition) and cursor-governance-operating-plane@3 now read `v3.56.0 (ADR-047)`. | this PR |
| #359 | Closed as superseded by #369 (FND-A35); comment names FND-A35 and #369. Branch kept. | #359 comment 7633197561 |
| #352 | Still campaign record (FND-L1 task 1 adopted it; no superseding artifact on `main`). `check` failed because every unchecked Gates reason (`— n/a — no code change`) had no token of 4+ characters after a marker, which `pr-gates.yml` requires. Body Gates lines changed to `— n/a — reason: …`; documents untouched. `check` success at 2026-12-11T20:10:36Z. | PR body |
| #355 | Still campaign record (roadmap analysis; no superseding artifact on `main`). Same root cause and repair as #352; documents untouched. `check` success at 2026-12-11T20:10:37Z. | PR body |
| #352, #355 (outcome) | Merged by the operator (`3fa7b24`, `d69468f`). | `main` |
| #371 (outcome) | Merged by the operator at `52244386` (`4eeb77b`). v3.56.0 admission evidence `pass` at `main` `34616cf4`. | FND-D8.md |
| #369 | Merged by the operator at its pre-#371 head `d8ad1454` (`34616cf`), so step 3's main-merge on its branch never ran. On `main` the v3.57.0 record failed SC-008 (stale ADR-047 and ADR-index hashes). Repaired in #380 (the ADR-0052 footprint check refused it in #377): `docs/semantic-foundation/v3.57.0/` regenerated (5 HASHES entries; text names v3.56.0 as the admitted base). | `docs/candidates/founder-decisions/v3.57.0.md` |
| Local test topology | `RealHistoryCriterionIII` reads `HEAD`'s first-parent history. On this branch's own HEAD (first parent: this branch) it refuses v3.56.0; on the merge CI tests (first parent `main`) it passes. Classified as an environment artifact of local branch topology, not a product defect; verified on a local merge with first parent `main` `6759347`. | v3.57.0.md |
| #380 (outcome) | v3.57.0 record refresh and founder packet. Merged by the operator at `a38d5c55` (`31b8f3f2`, 2026-12-11T22:49:04Z). Drift cause: #368 commit `52754a06` changed the ADR index; #368 commits `52754a06`, `2335a173` and `b7e9e5d9`, then #371 commit `0726a757`, changed ADR-047. Subject digest unchanged (`sha256:6ffc2344…`). | `docs/candidates/founder-decisions/v3.57.0.md` |
| v3.57.0 closure | `check_admission_closure.py --require released --ci-evidence` exits 0 with verdict **RELEASED_CANDIDATE** and no unresolved obligation, at #380 head `e8f2dcfa` (same record files as `a38d5c55`). CI evidence: Core run 48880438299 attempt 1, tested merge `5033e65c`, `CORE_SHA` `e0b464aa` (identical to l9-ci-core `main`), receipt `l9-core-analyze-receipt-48880438299-1-org-semgrep` (artifact 16573630605, `sha256:ca84fbbb…`), 203/203 suite tests. Stops at RELEASED_CANDIDATE: admission needs the operator's ADMIT-SUBJECT and an ADR-048 finalize. | closure JSON, reproducible from those REST records |
| Closure guard (M-BLK-FND-16) | The guard exists already. Core's `org-ci.yml` (at `e0b464aa`) runs on `merge_group`, and its required `Analyze (central Core)` runs `repo-validate` (`scripts/validate-semantics.py`, SC-001..SC-010). A second workflow run is forbidden by `ops/test-phase-partition.js` (`assertNoWorkflowReRunsAnalyze`): a `release-records` job added here failed that test in Core's `test` phase, run 48892929133, and was removed. This repository has no merge queue (operator ruling 2026-12-11, M-DIR-ALL-121), so the `merge_group` trigger never fires here: a release record is closed against the base its last run saw, and updating the branch with current `main` gives it a fresh run. | `projection-admission-tests.yml` header |
| #361, #362, #363, #364, #372 | Out of scope (FND-L9/FND-L10). | — |
| #373, #374 | Out of scope: opened after this brief by lanes FND-L7 and FND-L10. | — |
