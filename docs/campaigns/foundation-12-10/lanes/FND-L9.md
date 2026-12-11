LANE TASK — FND-L9 · GAR and Planner consumer-binding convergence (to actual downstream consumption)
CTO: session_017xwbxxRetfs6tkPoyirMe6 · campaign foundation-12-10 · operator-launched session.
Lane repository (push): Quantum-L9/.github. Cursor-Governance push only on CTO ASSIGN [FND-A131] (apply phase). Read-only: l9-ci-core, compiler repos as needed.
First commit: docs/campaigns/foundation-12-10/lanes/FND-L9.md = this task block verbatim.

INHERITED PRs (you own them to ready-to-merge; prior builders are gone)
- #372 FND-L2e gar@1→gar@2 derivation against admitted reference paths (head 1c87ede9e6; required "Analyze (central Core)" FAILS; mergeable blocked). Supersedes the per-node table of #362.
- #362 FND-L4 task 2 gar@2 disposition table + binding candidate (head e232eb9c11; "body / body" cancelled). #372 read it at frozen head e232eb.
- #361 FND-L3 strategic-planner@2 consumer binding candidate (head be29682c80; "body / body" cancelled); owner decisions OD-1..OD-4.
REUSE: CG pre-staged Planner patches (lane PLANNER-SUCC-PRESTAGE; CG #1947 d871dae8, #1974 0f5b14d6: od1, sv2, g28-repin, dcb + founder test patch, spec §4); CG docs/campaigns/12-10-26/successor-prep/{gar,planner}-file-map.md; admitted SPV@2 (ADR-046), SPI@1 (ADR-030).

SCOPE
1. #372: fix the Analyze failure at its root cause; green.
2. #362 vs #372: decide by evidence whether #362 is still needed (binding draft) or fully superseded. Either converge them into one candidate (keep #372, carry #362's still-needed content into it, close #362 as superseded with a comment) or keep both with disjoint scope stated. Record in FND-L9.md.
3. #361: green; reduce OD-1..OD-4 to the minimal exact owner decisions with options grounded only in admitted meaning.
4. Founder packet docs/candidates/founder-decisions/FND-L9-gar-planner.md: per PR exact head + check state; every OWNER DECISION as one numbered question with its options and the mechanical consequence of each; which decisions are already settled by admitted records (state them, do not ask).
5. Reproducibility: the derivation (gar_derivation.json via tools/derive.py) must regenerate byte-identically from main in CI or a test.
6. Apply phase (HOLD until CTO ASSIGN [FND-A131], issued after the Founder admits the bindings and the CTO relays DOWNSTREAM_USABLE; the CTO routes [FND-A131] through the master CTO first, because Cursor-Governance is the CG CTO's and CG #1947/#1974 must not be double-owned): apply the pre-staged CG Planner patches and the gar@2 consumer binding in Cursor-Governance; prove consumption by running planner mode / the GAR consumer against the admitted bundle (mode JSON ACTIVE with the new binding cited).

DEPENDENCIES: 1–5 start now, in parallel. Registration of bindings into semantics/ (domain_consumer_bindings.yaml etc.) is the CTO's shared surface: propose it as an apply-ready diff in the candidate dir, do not write semantics/.
ACCEPTANCE: #372/#361 (and #362 unless closed) green at recorded heads; one disposition per PR; derivation reproducible; packet complete; apply phase proves ACTIVE consumption.
PUBLICATION: pushes to the existing PR branches; FND-L9.md + packet in #372 (the lane's PR). Apply phase: one CG PR via PR_REMEDIATE=0 make pr.
PROHIBITED: writing semantics/, scripts/validate-semantics.py, release dirs, HASHES or ADR numbers; inventing disposition vocabulary beyond admitted meaning; merging; touching #363/#364/#371/#369.
