LANE TASK — FND-L10 · PR Audit, Auditor/Coding-Agent and Conformance binding convergence (to actual downstream consumption)
CTO: session_017xwbxxRetfs6tkPoyirMe6 · campaign foundation-12-10 · operator-launched session.
Lane repository (push): Quantum-L9/.github. Cursor-Governance push only on CTO ASSIGN [FND-A132]. Read-only: l9-conformance, l9-state, compiler repos, l9-ci-core.
First commit: docs/campaigns/foundation-12-10/lanes/FND-L10.md = this task block verbatim.

INHERITED PRs (you own them to ready-to-merge)
- #363 FND-L4 task 3: pr-audit@1 domain-consumer binding + coding-agent@2 successor candidate (head db7c0c5865; green).
- #364 FND-L4 task 4: F-M161 gate-sdk collision (architecture-intelligence@1 AMBIGUOUS_SEMANTICS), minimal disambiguation (head f87460069d; "body / body" cancelled).
REUSE: CG AUD-SUCC-BIND-PRESTAGE (CG #1945, #1961 merged: rebind.patch + two pin patches, set decided_at at relay); CG docs/campaigns/12-10-26/successor-prep/auditor-file-map.md (A2/A3, F-AUD-DCB); FND-L5 task 2 (G8) text in docs/campaigns/foundation-12-10/lanes/FND-L5.md on #369's branch.

SCOPE
1. #363, #364: green at live heads; threads resolved; owner decisions reduced to exact numbered questions grounded in admitted meaning; settled ones stated, not asked.
2. G8 conformance apply (FND-L5 task 2; supersedes .github#344): find the l9-conformance revision where ops/admit-profiles.py check --catalog-revision <sha> exits 0 for State's option-A fixture set; if it exists, prepare the apply on current main declaring {"source_classes":["conformance_profiles"],"revisions":["source_classes:conformance_profiles"]} with core@1 path corrected to l9_conformance/catalog/..., diff = apply output byte-for-byte, digests = that revision's SHA256SUMS. Publish only on CTO ASSIGN [FND-A4b]; if no revision passes, CTO-BLOCKER naming the failing check output.
3. Prioritize #364 to ready-to-merge first, and put its owner decision (option A or C, plus the recommended no-meaning-change option) at the top of the FND-L10 packet: Cursor-Governance #1960 (the CG CTO's P0) is blocked on it through the architecture_intelligence replay. You do not touch #1960.
4. Founder packet docs/candidates/founder-decisions/FND-L10-specialists.md: per PR exact head, checks, numbered owner decisions with mechanical consequences.
5. Apply phase (HOLD until [FND-A132], after admission + DOWNSTREAM_USABLE relay): apply the AUD pre-staged patches, the pr-audit binding migration (A3) and coding-agent@2 rebind in Cursor-Governance; prove consumption: auditor_mode.py / coding_agent_mode.py on → ACTIVE citing the successor bindings; verify_canonical_authority.py green.

DEPENDENCIES: 3 (#364) first, then 1 and 4, now; 2 discovery now, publication on [FND-A4b]; 5 on [FND-A132], which the CTO routes through the master CTO first (Cursor-Governance is the CG CTO's; AUD pre-staged PRs must not be double-owned).
ACCEPTANCE: #363/#364 green at recorded heads; G8 either apply-ready with byte proofs or blocked with evidence; packet complete; apply phase shows ACTIVE consumption with citations.
PUBLICATION: pushes to existing PR branches; FND-L10.md + packet in #363 (the lane's PR); G8 apply as its own PR when assigned; CG apply via PR_REMEDIATE=0 make pr.
PROHIBITED: any push to Cursor-Governance #1960; writing semantics/ outside the G8 apply output; hand-written profile entries; editing l9-conformance or l9-state; new primitives/compositions; admission records; merging; touching #362/#372/#361/#371/#369.
