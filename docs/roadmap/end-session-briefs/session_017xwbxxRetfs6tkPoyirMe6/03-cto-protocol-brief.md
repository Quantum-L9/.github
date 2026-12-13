# CTO protocol brief — Foundation CTO (update, session continues)

Written by hand: `session_debt.py handoff` writes 01 and 02 only for this /lcto session.

## run_outcome
- The admission-runtime stack is final and independently verified: #373 596564cd → #381 e660e2f0 → #382 8f159514 → #383 1d58cf64.
  - Audit F01–F05 closed, plus three fail-closed follow-ups found by the independent verifier: receipt-less Core, duplicate contexts, packet tamper including an authority_ref rewrite. One pre-merge false refusal (A′) was also fixed.
  - C2 was shown for every witness. V1: 706 tests; runtime suites 103, 104 and 109. The v3.56.0 replay is byte-identical.
  - End-to-end rehearsal: v3.57.0 → v3.59.0 are all ADMITTED.
- Final approval packets are green and HELD:
  - v3.57.0 #391
  - v3.57.1 #396 (+#385)
  - v3.58.0 #394 (+#384)
  - v3.59.0 #395 (+#390) and #397 (ADR-051 index)
  - v3.60.0 #398 (+#389, #393)
- Docs-only PRs #387 and #392 are ready. 17 open .github PRs; all green and clean, none red.
- Merged overnight: none. All .github merges are the operator's.

## coordination_stalls
- Lanes idled up to 36 minutes after their input landed because no one told them (FND-L8 twice). Fixed by naming the new head in the same turn as each publish.
- Two classifier refusals: R4b `git am`/`git apply`, and FND-L8's stacked worktree. Rerouted without bypass: FND-L7 implemented in its own PR, and FND-L8 moved to a verifier role.
- The classifier refused a CTO overlap waiver (FND-D19) as "Undermining Oversight". Resolved by removing the overlap itself; the waiver was never used.
- The registry mirror is still claimed by the dead prior CTO session, so the ledger is local only.

## waste
- Several ordering passes before the rehearsal: order A refused v3.60.0, and squash broke the chain. A simulated end-to-end rehearsal should come before any admission line is published.
- Advisory mode was relayed swarm-wide by mistake and corrected within minutes.

## scaled
- The independent verifier lane (FND-L8) caught three fail-open gaps the implementer missed.
- Rehearsal by simulation turned the admission procedure into a mechanically exact operator script.
- The 20-minute sweeps, with read-only subagents extracting the lane transcripts.

## protocol_gaps
- No sanctioned import path for an agent-authored recovered patch (R4b).
- There is no first-class "retarget stacked PR base" step in make pr. A lane used a raw REST PATCH once; it was stopped.
- tick still prints AWAITING_AUDIT while auditor launches are forbidden.
- The dead CTO's registry claim cannot be released.
- session_debt handoff omits brief 03 for /lcto.

## ranked_changes
1. Admission runtime merged and in use: #373 → #383 (operator merge).
2. A make-pr base retarget for stacked PRs — ops/scripts/open_pr_after_gate.sh (CG).
3. A sanctioned import route for agent-authored recovered patches with provenance — ops/autonomy/worktree_isolation_gate.py (CG).
4. Release a dead CTO's registry claim — ops/autonomy/cto_campaign.py (CG).

## lcto_vs_lcto_pec
- /lcto fit this work: semantic, admission-critical, verification-heavy.
- PEC would suit the mechanical re-cuts (HASHES, ADR index, retargets).
