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

---

## Lane record (builder, appended below the verbatim brief)

Coding-agent mode ACTIVE: `l9.projection/coding-agent-execution@1`, `ADMITTED_AND_CURRENT`,
bundle `@acbd296b0714` at authority main `8dfbd788cd76`.

1. **#372 Analyze:** this is a main defect, not #372's. It reproduces on unmodified main
   `8dfbd78`: `NOT_ACCEPTED` in `check_admission_closure.py:288` matches "candidate" in ADR-047's
   status line, so v3.56.0 has no accepting ADR. The fix is owned by #371 (FND-D8), which this
   lane may not touch. #372 goes green when that fix reaches main and main is merged in.
2. **#362 vs #372: converged.** #362 still carried needed content: the gar@2 binding draft, the
   RC-034 validator delta, the predicted subject, the 143-row inputs and the regenerated receipt.
   #372 also read those inputs by a commit reachable only through #362's branch. All seven #362
   files under `docs/candidates/specialist-bindings/` are carried byte-identical from `e232eb9c`,
   and `tools/gar_dispositions.py --check` reports `current`. #362's `FND-L4.md` is already on main,
   byte-identical. #372's derivation supersedes #362's per-node table. #362 is closed as superseded.
3. **#361: OD-1..OD-4 reduced to one owner question.** OD-1 is settled by the Cursor-Governance
   CTO's Q1 answer (`1.0.0`), and the resolved record is in `variant-B.yaml`. OD-4 is settled by
   ADR-043 D12 (`@2`). OD-2 and OD-3 merge into packet Q2.
4. **Packet:** `docs/candidates/founder-decisions/FND-L9-gar-planner.md`. It asks two owner
   questions, states nine settled items, and carries one combined apply-ready diff.
5. **Reproducibility:** `derive.py` reads the pack from the tree and records the `semantics/`
   tree in place of the checkout head.
   `gar-derivation/tests/test_derive_reproducible.py` asserts byte-identity on main and this line
   (both at `semantics/` tree `436f9c6`, main `34616cf`). Regenerated when main moved from `8c8de16`: only `inputs.semantics_tree` changed; every disposition row is byte-identical. The repository's `make validate` does not collect
   `docs/candidates/*/tests`. Wiring it in means touching `Repo.mk`, which is outside this lane.
6. **Publication:** new files on an open PR are a scope expansion. CANONICAL_LAW §6.2.10
   (2026-10-04) item 2 and the `make pr` footprint gate route them to a stacked child PR on #372
   (`PR_STACK=auto`), not a direct push.
7. **Apply phase:** on HOLD until CTO ASSIGN [FND-A131]. No Cursor-Governance push before it.
