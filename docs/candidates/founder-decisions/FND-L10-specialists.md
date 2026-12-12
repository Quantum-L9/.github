# FND-L10 founder packet: gate-sdk collision, specialist bindings, G8, #305

Campaign `foundation-12-10`, lane FND-L10 (`docs/campaigns/foundation-12-10/lanes/FND-L10.md`).
Evidence and owner questions only. This packet edits nothing under `semantics/`, admits nothing,
records no disposition, and grants no merge or execution authority. Baseline: `Quantum-L9/.github`
main `8dfbd788cd76d92ee2861ddd891815f8237baaea`. The coding-agent mode was ACTIVE on
`l9.projection/coding-agent-execution@1`, bundle `acbd296b0714`. Views read: invariants,
contracts, authority model.

## 1. #364: `gate-sdk` identity collision (F-M161). Cursor-Governance #1960 waits on this

| | |
|---|---|
| PR | Quantum-L9/.github#364, head `f87460069d686ed7bd3ae9dd9b8547473bc20998` |
| Checks | all success at this head. `body / body` run 48685584509 had been cancelled by the `pr-body-…` concurrency group (`cancel-in-progress`, `.github/workflows/governance-pr.yml:85-87`) when a duplicate `pull_request` event arrived. Its re-run (attempt 2) completed with success. Required check `Analyze (central Core)` passed. |
| Threads | 0. The Codex review did not run because of its usage limit, so it produced no findings. |
| Re-verified at `8dfbd78` | `gate-sdk` is still at `semantics/technology_capabilities.yaml:86` and `semantics/repository_registry.yaml:418`. `l9.projection/architecture-intelligence@1` is still the only profile that selects both catalogs (`semantics/projection_profiles.yaml:1884`, `:1900`). v3.56.0 added no profile that selects both. I did NOT RUN a re-compose of the composition at `8dfbd78`. The PR's compose evidence is at `1755685`, compiler `00310d56`. |

What #364 blocks, as relayed by the CTO and not independently verified here:

- Cursor-Governance R1 (`auditor-execution@2`);
- the rebuild of the `architecture_intelligence` bundle that #1960 depends on.

Both need `l9.compose/architecture-intelligence@1` to compose at a current revision. At
`8dfbd78` it fails with `AMBIGUOUS_SEMANTICS`.

### FND-D9: answered A (operator, "5-a", relayed by the CTO on 2026-12-11)

- **A, chosen: lift the hold.** Foundation qualifies the `gate-sdk` fix on current main as its own
  admission line, after #371 and #369, and does not fold it into v3.57.0. It returns an exact
  admission packet, which is held for the operator.
- B, not chosen: keep the hold, and Cursor-Governance resolves R1 in its own scope.

#364 merged as candidate documentation only (main `e3b93518a0`, adding
`docs/candidates/specialist-bindings/GATE_SDK.md`). It changed no `semantics/` file, so the
collision is still on main.

### FND-D9 A: admission packet at main `67593473805a19fb7c6b878dab9e6e7219b7368c`, held for the operator

Main has moved past `34616cf4` (#369) to `6759347` (#364, #361). Each row below was re-run at
`6759347` on a scratch clone carrying exactly the two-line diff below (scratch commit
`d42cbcd2e88f934416b9c45be80ad420f857c631`; nothing pushed). Compiler: l9-semantic-compiler-engine
`0f3e789fc55a27614cf43920f2b20bb0a689e835` (v0.21.0).

| | |
|---|---|
| Owner decision this packet asks for | **FND-D9.1. Admit the option C subject below as its own release line: yes or no.** **Answered yes from recorded decision FND-D9 = A** (ledger FND-D9; operator, "5-a", relayed by the master 2026-12-11T20:53Z; ledger: canonical memory `dot-github` decision record `8af73262-81b8-4cc8-9af2-3e600345d186`, "Foundation qualifies the gate-sdk fix on current main as its own admission line … not folded into v3.57.0"). It is the only path that changes admitted meaning and makes `l9.compose/architecture-intelligence@1` compose at a current revision. **FND-D9.2. `l9.binding/python-gate-node@1`: keep @1 with the changed `transport_technology` value (recommended; discovery requires no successor), or cut a `python-gate-node@2` successor.** **Answered by ruling FND-D14-PGN = B** (ledger FND-D14-PGN, master M-ANS-FND-141: "use @2 if @2 is the newest"). No `python-gate-node@2` exists as an admitted or candidate version (none in `semantics/` at main or on any `origin` branch; checked 2026-12-12), so under that ruling the subject keeps `python-gate-node@1` with the changed `transport_technology` value. |
| The no-meaning-change path (#364's recommendation) | It admits nothing. Both `gate-sdk` records stay as admitted, and `architecture-intelligence@1` stays non-composable at current main (L9-REVISION-001). Its consumer leaves only through gar@2 (#362, FND-L9). That unblocks neither Cursor-Governance R1 nor the `architecture_intelligence` bundle rebuild. So under A it is recorded, not proposed. |
| Semantic diff (sha256 `836d41eda48ba9213f4854f7afb22dfcb300a888b7ea55998285f9223f29df9b`, `git diff` output) | `semantics/technology_capabilities.yaml:86` `id: gate-sdk` → `gate-sdk-transport`; `semantics/binding_catalog.yaml:160` `transport_technology: gate-sdk` → `gate-sdk-transport`. Same two lines as at `8dfbd78`. |
| Exact admission subject | `{"schema":"l9.projection-admission-subject/v1","canonical_sources":["l9.source/binding-catalog@1","l9.source/technology-capabilities@1"]}`. `discover_admission_subject.py --base 6759347`: `status: pass`, `gaps: []`, `changed_derived_coordinates: []`. Changed: those 2 canonical sources. Unchanged: 48 sources, 62 projection profiles, 31 composition profiles, 32 contracts, 45 invariants, 9 compiler artifacts. No revisions to declare (declaring them fails closure, as found at `8dfbd78`). |
| Downstream proof | `check_admission_closure.py --require downstream` on `l9.projection/architecture-intelligence@1` plus `l9.compose/architecture-intelligence@1` at the scratch commit: **downstream `pass`**. 24 projection artifacts and 1 composition (content digest `sha256:16159de3470134218b212287d7f4ea92c85e3bcc238a8b2f8fc9775dd0633da6`). 125 of 125 negative controls rejected. The second run passed and replayed byte-identically (50 files). Receipt sha256 `eb2e4ca719700f782ec3a8adda453eb33ff3395fdacbaf654741a177150fd33c` (local scratch; not committed). Gate verdict `REGISTERED`: `admission`, `release`, `validator` and `make` fail because no release record has been cut, and `ci_verification` is unresolved until CI runs on the line's PR. |
| Control at main `6759347` without the diff | The same composition returns no artifacts list (closure verdict `UNRESOLVED`). Its typed failure was `AMBIGUOUS_SEMANTICS` (`semantic_identity_collision`, id `gate-sdk`) at `1755685` (#364). I did not re-capture it at `6759347`: a swarm child may not set `PYTHONPATH` to call the compiler directly. |
| Validator at `6759347` with the diff | 78 PASS, 5 FAIL. Two of the failures are SC-008 for the edited files against the v3.57.0 `HASHES.sha256` rows. Only the release record this line cuts clears them. **The other two SC-008 failures, and part of SC-010, are on main itself, independent of this diff:** v3.57.0 `HASHES.sha256` no longer matches `docs/adr/ADR-047-…md` (`1aa6ab5b…` recorded, `393a2893…` delivered) or `docs/adr/README.md` (`c20d22bc…` recorded, `317c0b88…` delivered). Those files were changed by `b7e9e5d` and `0726a75` after the v3.57.0 hashes at `d8ad145` (#369). That has to be corrected before this line can pass its validator. |
| Admitted base the gate reads | v3.56.0, admission commit `8dfbd788cd76d92ee2861ddd891815f8237baaea`, ADR-047. v3.57.0 is cut on main but not admitted, so this line's release number is computed once v3.57.0's admission and the HASHES defect are settled. |
| Mechanical consequences on admission | <ul><li>`l9.binding/python-gate-node@1` changes its `target.transport_technology` value (FND-D9.2).</li><li>The artifacts of `stage-architecture@1`, `stage-provider-bindings@1/@2`, `repository-operations-compiler@1` and `architecture-intelligence@1` are recomputed.</li><li>`architecture-intelligence@1` composes again, which is what Cursor-Governance R1 (`auditor-execution@2`) and the `architecture_intelligence` bundle rebuild need. Their rebuild is a Cursor-Governance change.</li><li>ADR-026's candidate text is amended before any admission of its content.</li><li>`repository_registry.yaml` and the `scripts/validate-semantics.py` repository pins (`6039`, `7168`, `7353`) are untouched (`repository_id_is_immutable`).</li></ul> |
| Not done here | No `semantics/` edit on any published branch, no release record, no ADR, no admission record (lane prohibition). The line's PR, release cut and ADR are produced only on the operator's FND-D9.1 yes. |

### Earlier version of this packet, at `8dfbd78` (superseded by the table above)

| | |
|---|---|
| Candidate documentation | #364 head `f87460069d686ed7bd3ae9dd9b8547473bc20998`. All checks are green (see the table above). It changes no `semantics/` file. |
| Semantic fix the line would admit | #364's option C (that PR's internal label): the technology id `gate-sdk` becomes `gate-sdk-transport` at `semantics/technology_capabilities.yaml:86`, and `transport_technology` changes to match at `semantics/binding_catalog.yaml:160`. The whole diff at `8dfbd78` is those two lines (below the table). |
| Why not the no-meaning-change path | It admits nothing. Both records stay, and `architecture-intelligence@1` stays non-composable at current main (L9-REVISION-001). The consumer leaves only through gar@2 (#362, FND-L9). Under FND-D9 A, that path unblocks neither R1 nor the bundle rebuild. |
| Why the repository id does not move | `repository_id_is_immutable` (`repository_registry.yaml:31`), and the id is derived from the coordinate `Gate_SDK`. |
| Admission subject (discovered at `8dfbd78`) | `{"schema":"l9.projection-admission-subject/v1","canonical_sources":["l9.source/binding-catalog@1","l9.source/technology-capabilities@1"]}`. `discover_admission_subject.py --base 8dfbd78`: `status: pass`, no required dependency, no changed derived coordinate, no unclassified change. |
| Revisions | none to declare. Declaring both sources as revisions **fails** closure with "semantic ownership: canonical_sources:l9.source/… is declared as a revision but does not change an admitted identity" (exit 1). This corrects #364's own text, which says "declared revision of `l9.source/technology-capabilities@1`". The tool treats the change as a canonical-source change, not a redefinition of an admitted identity. |
| Validator at `8dfbd78` with the diff | 77 PASS and 3 FAIL. The 3 failures are SC-008 for the two edited files (the v3.56.0 `HASHES.sha256` rows) and the SC-010 closure count that follows from them. Only the release record that the line cuts clears them. |
| Mechanical consequences | <ul><li>`l9.binding/python-gate-node@1` changes its `target.transport_technology` value. Discovery reports no successor requirement. Whether the owner still wants a `python-gate-node@2` successor is part of authorizing this exact subject.</li><li>The artifacts of `stage-architecture@1`, `stage-provider-bindings@1/@2`, `repository-operations-compiler@1` and `architecture-intelligence@1` are recomputed.</li><li>ADR-026's candidate text is amended before any admission of its content.</li><li>`scripts/validate-semantics.py` pins are untouched (`6039`, `7168`, `7353`).</li></ul> |
| Not run here | `check_admission_closure --require downstream` at `8dfbd78`. #364 records a pass at `1755685`, compiler `00310d56`. The qualifying lane re-runs it at the line's base. |
| Order | after #371 and #369. The release number is computed then. |

The whole semantic diff at `8dfbd78`, which reproduces the subject above:

```diff
--- a/semantics/binding_catalog.yaml
+++ b/semantics/binding_catalog.yaml
@@ -157,7 +157,7 @@ bindings:
-    transport_technology: gate-sdk
+    transport_technology: gate-sdk-transport
--- a/semantics/technology_capabilities.yaml
+++ b/semantics/technology_capabilities.yaml
@@ -83,7 +83,7 @@ technologies:
-  - id: gate-sdk
+  - id: gate-sdk-transport
```

#364's option A, an admitted contract revision of the `source_class_namespace` identity rule,
changes contract meaning for every composition, and no delta for it is drafted. #364's option B
is a new composition primitive, which the freeze excludes. Neither is the subject under FND-D9 A.

## 2. #363: Auditor and Coding-Agent consumer bindings (FND-L4 task 3)

| | |
|---|---|
| PR | Quantum-L9/.github#363. Inherited head `db7c0c5865425f96b8d0c1b071e2c26d9c6bea9c`. This lane adds two documentation-only commits on top of it (the FND-L10 lane file and this packet). |
| Checks at `db7c0c5` | all success. `body / gates` was skipped by design. |
| Threads | 0. The Codex review did not run because of its usage limit. |
| Re-verified at `8dfbd78` | `tools/binding_equivalence.py --check` on a scratch clone at `8dfbd78` printed `current`, exit 0. Main has not changed `domain_consumer_bindings.yaml` since the PR's base. |

Settled, so not asked here: the 2026-12-11 comment on #363 records that the `coding-agent@2`
content is "not needed under CNV-20". The existing coding-agent MODE binding,
`l9.projection/coding-agent-execution@1`, stays in use. The candidate is kept for a founder
revisit, and `pr-audit@1` continues to the v3.58.0 apply. This packet does not re-open that.

**D2. Who closes `pr-audit@1`'s `entrypoint` coordinate, and with which version?**
`skills/l9-pr-audit/SKILL.md` in Cursor-Governance declares no `skill_version`. BINDING-003
requires an exact path, name and version. Until it is closed, the binding stays
`unresolved … blocks: binding_activation`, and the v3.58.0 apply can admit the binding but not
activate it.
Mechanical consequence of either answer: Cursor-Governance declares the version. That is a
Cursor-Governance change, done under [FND-A132] or by the CG CTO. The candidate's `entrypoint`
then becomes `{path, skill_name: l9-pr-audit, skill_version: <declared>}` before the apply.
Answered: Cursor-Governance declared `version: "1.0.0"` in #2034 (main
`541a04f4c9b0e8588c3da39c041bd344f2f02631`, M-ASN-CG-140). The candidate's `entrypoint` is now
`{path: skills/l9-pr-audit/SKILL.md, skill_name: l9-pr-audit, skill_version: 1.0.0}`, and the
`entrypoint` coordinate is no longer unresolved.

**D3. Dispositions for the 33 `pr-audit@1` nodes that no domain carries**
(`evidence/pr_audit_equivalence.json`): 27 `vocabulary`, 2 `lifecycle`, and one each in
`artifact_model`, `authority_model`, `capabilities` and `error_taxonomy`.

- **D3a = `unresolved` (proposed).** `consumer_migration` stays blocked. The predecessor
  `pr-audit@1` stays the audit's knowledge source for those nodes.
- **D3b = `removed`.** The audit no longer receives those terms, including `authority`,
  `provenance` and `receipt`. It would then cite undefined terms.
- **D3c = carried by a domain successor that selects them.** This is new domain selection, not
  new semantics. Each affected domain profile needs a successor and a release.

Per the CTO's (a)3 answer, D3 is the CTO's owner disposition, not the operator's. The source is
`.github`'s own evidence: `evidence/pr_audit_equivalence.json` at `0ad190c7`, on main since #363
(`88fa4077`). Cursor-Governance has no `evidence/pr_audit_equivalence.json`.

`SPECIALISTS.md` ("Dispositions of the 33 …") records one row per node. For all 33 the evidence
decides `would_be_carried_by: []`, and for none does it decide between D3b and D3c, so all 33
are listed for the CTO.

**Resolution sweep (CTO answer, 03:05Z, 2026-12-12): 0 of 33 resolved; one residual decision,
FND-D18-PRAUDIT-DISP.** Sources searched, all at `.github` main `88fa4077`:

- `evidence/pr_audit_equivalence.json` (`0ad190c7`): every one of the 33 rows records
  `proposed_disposition: unresolved` with a rationale that says removal changes what an audit
  can cite. The evidence proposes no removal for any node.
- `semantics/domain_consumer_bindings.yaml`: no admitted binding records a predecessor migration
  disposition. Four admitted bindings carry the same unresolved coordinate
  (`blocks: consumer_migration`): `gar@1` (:132), `strategic-planner@1` (:166), `cursor@1`
  (:198) and `coding-agent@1` (:230).
- `evidence/gar_dispositions.json`: class recommendations are proposals, not rulings, and its
  `authority_model` recommendation is also `unresolved`.
- The ledger (FND-D9, D15, D16, D17) and the master answers: none rules on predecessor migration
  dispositions.

FND-D18-PRAUDIT-DISP options (one choice for all 33, or per source class):

| Option | Mechanical consequence |
|---|---|
| **A = `unresolved` (recommended)** | No semantics change. The binding admits as drafted in #389: the coordinate stays, RC-034 counts it in `migration_blocked` only (`scripts/validate-semantics.py:16898`), and neither admission nor `binding_activation` is blocked. The CG [FND-A132] rebind can activate; the predecessor `pr-audit@1` cannot be retired until a later decision. |
| B = `removed` | A new binding revision in #389 records 33 `removed` dispositions and drops the coordinate. The audit stops receiving the 27 terms (including `authority`, `provenance`, `receipt`) and the six rule sets, and cites them undefined. Re-run closure; the subject digest changes. |
| C = carried by domain successors | New domain selection: a successor of each affected domain profile that selects the nodes, each its own registration, closure and release, ahead of #389. Changes the admission order. |

Recommendation A: it is the no-meaning-change option, it is the state the four admitted bindings
already carry, and it unblocks the [FND-A132] apply. B and C stay available later as a
successor of `pr-audit@1`.

**D7. `contracts-conformance@1` vs `@2` across consumers.**

Facts at `8dfbd78`:

- Every domain-consumer binding pins `l9.projection/contracts-conformance@1`
  (`semantics/domain_consumer_bindings.yaml`):
  - `manus@1` :88, `gar@1` :117, `strategic-planner@1` :150, `cursor@1` :179,
    `coding-agent@1` :214, `simple-plan@1` :251, `claude-code@1` :275, `claude-code@2` :302.
- `contracts-conformance@2` is registered (`projection_profiles.yaml:3463`, `7ef057e`).
- Cursor-Governance's CTO and architect modes bind `@2`
  (`governance/cto-mode/MODE.yaml:68`, `governance/architect-mode/MODE.yaml:70`). A mode is not a
  domain-consumer binding, so it has no coordinate in this ledger.
- This lane's candidates select `@2` under FND-D11-CC2 (CTO REMEDIATE, 2026-12-11):
  `coding_agent_binding.candidate.yaml:17` and `pr_audit_binding.candidate.yaml:11`. The
  regenerated equivalence evidence (`tools/binding_equivalence.py --write`, `--check` exit 0)
  differs from the `@1` run only in the selecting profile id and in one added node,
  `$.invariants[?(@.id=="L9-AUDIT-001")]`, which `@2` carries (pr-audit added 116 → 117,
  coding-agent 133 → 134). Like the host successors below, they need the `contracts-conformance@2`
  domain registration before RC-034 accepts them.

**Settled, so not asked:** operator decision FND-D11-CC2, as relayed by the CTO (verbatim): "use
@2 if @2 is the newest". `@2` is admitted (v3.46.0, ADR-043 D6) and is the newest. The successor
candidates `claude-code@3` and `cursor@2` (Quantum-L9/.github#376, stacked on this PR) change only
that selection.

**Finding (Unknown that remains, owner: Foundation).** At `8dfbd78` those candidates fail RC-034
in three ways:

- BINDING-001: no domain record names `contracts-conformance@2`.
  `semantics/domain_projection_model.yaml:205-208` registers only `l9.domain/contracts-conformance@1`.
- COMPOSE-002: `architecture@1` (`:77`), `governance@1` (`:168`) and `evidence-provenance@1`
  (`:193`) cross-reference `l9.domain/contracts-conformance@1`.
- RC-034 accepts only `@1` domain profiles (`scripts/validate-semantics.py:16634`).

Executing FND-D11-CC2 for any domain-consumer binding first needs a `contracts-conformance@2`
domain registration. Its shape is the owner's choice, and it is not drafted (see
`docs/candidates/specialist-bindings/CC2-SUCCESSORS.md` on #376).

**Drafted for the auditor-chain subject (2026-12-12): candidate registrations, not registered.**
#389 does not change `semantics/domain_consumer_bindings.yaml`. The four bindings below take
effect only when the operator admits #389's subject. The proposed registration is
`docs/candidates/specialist-bindings/records/pr-audit-registration.diff`. It adds no domain record,
because ADR-043:177 already maps `@2` to `l9.domain/contracts-conformance@1`.

Per the CTO's answer, the literal was not swapped. BINDING-001 and COMPOSE-002 now derive the
version from each binding's declared reference (`DOMAIN_PROFILE_ID`) and resolve it against the
registered profiles. That change is committed in `scripts/validate-semantics.py` with D47, D48, D49
and a successor-selection witness, so the diff carries only the binding appends and their ids.

Per CTO ruling 2, the diff covers all four candidate bindings: `pr-audit@1`,
`coding-agent@2`, `claude-code@3` and `cursor@2` (sha256 `05c696cf…`). In a **scratch clone**
(`41c4dff` plus the diff, on main `88fa4077`; not this PR's tree), RC-034 passes with 12 bindings,
RC-034-NEG passes with 50 cases, and the closure tool reports the subject
`[l9.source/domain-consumer-bindings@1]` as `REGISTERED` for that scratch tree, with digest
`sha256:3d05172436f5c9ba586d42bfade89a27621f31aea9ece67fee07b8ef28c3dff3` and applied semantics
tree `a1e4c6a801d4ecb5e63f7db3457365963eb69682`. That verdict shows the subject would close once
applied; it registers nothing. The reproducible command is in `SPECIALISTS.md`, "Proposed
registration". The only failure is SC-008, which clears when the release carrying this subject
records the applied bytes.

**The `auditor` org-policy role (M-ANS-FND-139 (d)): dropped from the `.github` subject;
Cursor-Governance-owned (CTO answer, routed to the master for CG).** `ROLE_UNKNOWN:
auditor` comes from Cursor-Governance, not from org policy. `ops/autonomy/org_policy_binding.py:26`
declares `ROLES = ("session", "cto", "architect", "planner", "coding-agent")`, and its `roles` map
lives in Cursor-Governance's local consumer binding
`governance/authority-bindings/org-invariants.yaml` (`authority_class: local_consumer_binding`).
`policies/ORG_INVARIANTS.yaml` in `.github` has no roles section, and it is not a semantics
source class, so no admission subject can carry a role. Adding `auditor` is a Cursor-Governance
change: an `auditor` entry in that binding's `roles` map and in `ROLES`. It belongs to the
[FND-A132] apply or to the CG CTO, and it is not in this PR.

## 3. G8: the four authoritative-state fixture profiles (FND-L5 task 2, supersedes #344)

### Re-checked at `.github` main `67593473805a19fb7c6b878dab9e6e7219b7368c` (2026-12-11)

`ops/admit-profiles.py check` at main `6759347` exits 0 with all four
`l9.fixture-profile/authoritative-state-{core,capability,runtime,adapter}@1` admissible and 0
gaps, at each of the three revisions. The reports are byte-identical to the ones at `8dfbd78`
below. The result is the same with either birth-requirements input:
the K3 rehearsal file (`dd31de57…`), or the file the 0.21.0 compiler (`0f3e789`) compiles from
l9-state `7cdb55b` (`501060a1…`).

| l9-conformance revision | catalog `SHA256SUMS` sha256 | Report sha256 | Profile digests |
|---|---|---|---|
| main `6478f850` | `c98496bf4d4f…` | `cf48d4170188…` | core `f7bb8d7c`, capability `e5cff395`, runtime `cdd05004`, adapter `43dbf28c` |
| #25 head `7827c16b` | `c98496bf4d4f…` (byte-identical to main) | `cf48d4170188…` | same as main |
| #26 head `37e8ec3d` (K3) | `5c1ac77dff68…` | `3e7c3ee2acbd…` | core `327bccd0`, capability `4ece51cd`, runtime `ec3b9bfd`, adapter `75ad18ce` (all four differ from main) |

This supersedes any earlier "no passing revision" relay.

**D8. Which l9-conformance revision G8 admits (owner decision).** **Answered: FND-D15-G8REV = B**
(ledger FND-D15-G8REV, master M-ANS-FND-141). G8 admits the l9-conformance main sha produced by
merging #26 (CONF-G8-REISSUE): never an unmerged PR head, and never `6478f850`. **Pending that
merge sha**; `check` and `apply` are run again at it.

- **D8a = main `6478f850` (bodies before fixture-ir@2).** It is merged and admissible now. G8
  can be admitted before v3.57.0. Consequence: the four admitted profiles bind State's v1
  fixture set (`STATE_FIXTURE_CASES` `90e55346…`). Under CNV-22 they must be reissued for
  fixture-ir@2, so this admits four profiles that need a successor revision after v3.57.0, and
  their digests leave the admitted set again at that point.
- **D8b = #26 `37e8ec3d` (recommended once its holds clear).** Its bodies are reissued for
  fixture-ir@2, as CNV-22 requires. Consequence: it waits for v3.57.0's admission (#369, and
  main's v3.57.0 `HASHES.sha256` defect fixed by FND-L6), for l9-state#37 to merge, and for #26
  to re-pin to that merge commit. The re-pin changes all four digests, so `check` and `apply` are
  run again at #26's final head. Release placement follows D4.

Recommendation: D8b once v3.57.0 is admitted and #26 merges. Choose D8a only if G8 must be
admitted before v3.57.0.

### The profile-admission workflow's compiler pin (FIX-FIRST)

`.github/workflows/profile-admission.yml:93` does not pin the compiler itself. It reads
`scripts/birth-runner/semantic-compiler.pin.json` from `Quantum-L9/l9-repo-template` (read at
`e629f9c8`). That pin is engine `6fa635d948d5…` (0.18.0), `authority_revision`
`95015fcb19fa…`. Its own text says a pin moves only by a reviewed factory commit, and
`make pins-check` proves it agrees with the engine's `_CANONICAL_AUTHORITY_REVISION`.

`birth-closure --target-binding l9.binding/python-gate-node@1 --source-revision 7cdb55b`, run on
l9-state `7cdb55b` the way the workflow runs it:

| Engine | Exit | Result |
|---|---|---|
| `6fa635d` (current pin) | 2 | `status: refused`, `typed_failure: UNSATISFIED_PRECONDITION`. Blockers: `resolved_manifest_gate_failed` (`unresolved_hard_semantic_gaps_empty` false), `harness_surface` shape (expected `l9.harness-surface/v1`), and `UNRESOLVED_REFERENCE` (implementation authority catalogs not bound at one pinned revision). |
| `0f3e789` (0.21.0) | 0 | `status: closure_compiled`. The four admission candidates are the authoritative-state @1 profiles. `birth-requirements.json` sha256 `501060a1…`. |

So the fix is a factory-pin change in l9-repo-template, not a `.github` edit: the pin moves to
`0f3e789fc55a27614cf43920f2b20bb0a689e835`, version `0.21.0`, and `authority_revision` moves to
that engine's `_CANONICAL_AUTHORITY_REVISION`, `88f6f96c2c1d7b61d7be3ede05df603f2174110b`.
l9-repo-template is outside this lane's write set, so that PR waits on the CTO's routing.

**Not admitted at `8dfbd78`.** `semantics/projection_profiles.yaml:110` admits only
`l9.fixture-profile/core@1`. v3.55.1 exists only as a scratch rehearsal, and no
`docs/semantic-foundation/v3.55.1` exists on main.

**The two G8 inputs, reconciled.** The CTO's directive carried two conflicting statements. I ran
`ops/admit-profiles.py check` myself, read-only, with these inputs:

- the tool from `.github` main `8dfbd78`;
- birth requirements from `l9-semantic-compiler-engine@c45df60`
  `docs/evidence/realization-fidelity-w4/STATE/rehearsal-354a177/closure/birth-requirements.json`,
  sha256 `dd31de57…408c`, the same input K3 used;
- each catalog checked out by `git archive` of the named revision.

| l9-conformance revision | What it is | `check` | Report sha256 | Profile digests |
|---|---|---|---|---|
| `6478f850a6c1b69381d4274306f66485f8011f83` | main | exit 0, `admissible`, 0 gaps | `cf48d417…403c` | core `f7bb8d7c…`, capability `e5cff395…`, runtime `cdd05004…`, adapter `43dbf28c…` |
| `7827c16b388b6b92399a8d95fe9e781ae43f964b` | PR #25 head (fixture-ir@2 accept path) | exit 0, `admissible`, 0 gaps | `cf48d417…403c` (same report as main) | same as main |
| `37e8ec3d1857db58e81636662d2f06aacc6acaba` | PR #26 head (K3 G8 reissue for option A) | exit 0, `admissible`, 0 gaps | `3e7c3ee2…2065` (equal to the value K3 recorded) | core `327bccd0…`, capability `4ece51cd…`, runtime `ec3b9bfd…`, adapter `75ad18ce…` |

STN-L1's report is correct. The older refusal (e273995: `class_assignment` and
`product_fixture_sets` gaps; 42dcd69: catalog unreadable) is superseded:

- The catalog-root fix located the catalog at `l9_conformance/catalog/INDEX.yaml`.
- The reissued bodies record no `unresolved` entry. `class_assignment` stays Route 1a, which
  l9-conformance ruled out of scope in conformance#18.

At every revision, each profile digest equals the line for that profile in that revision's
`SHA256SUMS`.

**Option A means PR #26.** CNV-18 = A moves State's fixture set to `l9.fixture-ir/v2`
(`STATE_FIXTURE_CASES.yaml` sha256 `e84efed3…`). Only #26 binds it. Main and #25 bind the v1 set
(`90e55346…`), which option A makes stale. Three holds still apply to #26:

- l9-conformance itself marks #26 HELD until fixture-ir@2 is admitted (.github#369, v3.57.0) and
  l9-state#37 lands.
- #26 pins l9-state `996852a`. #37's head has since moved to `ef6abaab`, and the PR is unmerged.
  State main still carries the v1 bytes.
- #26 will re-pin to #37's merge commit. That changes the four digests, so `check` and `apply`
  are run again at that revision.

**The apply is prepared at `37e8ec3d` and not published.** It waits for [FND-A4b]. The run was:
`apply` on a scratch clone of `8dfbd78`, exit 0, with the semantic validator passing inside
`apply`.

- The diff adds 20 lines to `semantics/projection_profiles.yaml` (the four entries,
  `distribution_path l9_conformance/catalog/…`) and the record `docs/semantic-foundation/v3.56.1/`,
  which `apply` computed as patch+1.
- `apply` output diff sha256: `377c212f…da94` (`evidence/fnd-l10/g8-apply-37e8ec3d18.diff`).
- `discover_admission_subject.py --base 8dfbd78 --declared` with
  `{"source_classes":["conformance_profiles"],"revisions":["source_classes:conformance_profiles"]}`
  returned `status: pass`.
- The same run at main `6478f85` also passes (diff sha256 `dec71a65…6554`), but it binds the v1
  set.

**D4. Release placement for the G8 subject.** **Answered: FND-D16-G8REL = A** (ledger
FND-D16-G8REL, master M-ANS-FND-141). G8 ships as its own patch subject after v3.57.0 (for example
`v3.57.1`), not folded in, so D4b's `apply` version-argument change is not needed.

- **D4a = its own release.** `apply` cuts patch+1 of the highest release directory present when
  it runs:
  - `v3.56.1` on today's main;
  - `v3.57.1` if it runs after #369 merges.
  The serial order is #369 → re-pin #26 → `apply`.
- **D4b = fold into v3.57.0 (#369).** `apply` does not take a version, and it would create a
  second directory next to `v3.57.0`. Folding means #369's owner merges a hand-assembled release.
  That conflicts with "diff = `apply` output byte for byte". If D4b is chosen, the tool needs a
  version argument, which is a Foundation tool change outside this lane.

**D5. The `core@1` `distribution_path` correction.** **Answered: FND-D17-CORE = A** (ledger
FND-D17-CORE, master M-ANS-FND-141): the correction is a separate subject; the G8 apply stays pure
`apply` output. `projection_profiles.yaml:113` reads
`catalog/fixture-profile-core-1.yaml`. At l9-conformance `6478f85` the bytes are at
`l9_conformance/catalog/fixture-profile-core-1.yaml`, with the same digest `3d2cb01a…`. `apply`
does not produce that correction, so the brief's two requirements conflict: "core@1 path
corrected" versus "diff = apply output byte for byte, no hand-written profile entries".

- **D5a (recommended).** The G8 apply is pure `apply` output. The `core@1` path correction is its
  own subject: a declared revision of `source_classes:conformance_profiles` in a separate change.
- **D5b.** Extend `ops/admit-profiles.py` to emit the path migration for already-admitted ids
  whose bytes moved. That is a tool change with its own tests.
- **D5c.** Hand-edit line 113 in the G8 PR. This breaks both the byte-for-byte rule and the "no
  hand-written entries" rule. It is not recommended.

Not an owner decision, recorded for the record: no Foundation semantics assigns archetype
requirements to conformance classes (`semantics/node_archetypes.yaml`). The conformance-side
ruling, Route 1a, removed this from the profiles. It is not a gap at any of the three revisions.
Route 1b would be new meaning and is not proposed.

## 4. #305: the admitted `dependency` ProductKind has no realizable target (STN-Q3)

Disposition: **partly delivered, still open.**

- Delivered and admitted in v3.55.0 (ADR-046, content from v3.50.0):
  - `l9.binding/python-dependency-package@1` (`semantics/binding_catalog.yaml:188`,
    `applies_to.product_kind: dependency`);
  - `l9.schema/implementation-ir@2`.
- Still open: a schema conflict that is Foundation's, surfaced by SCE#167. That PR is open at
  `424ee3c`. It types the Unknown and invents no disposition.
  - The binding forbids a composition root:
    `emits_no_composition_root_process_entrypoint_or_lifecycle_control_because_the_consumer_owns_the_process_lifecycle`
    (`binding_catalog.yaml:262`).
  - Both admitted Implementation IR schemas require one: `composition.root` with
    `binding_map: const composition_root` and `disposition ∈ {generable, bound, unresolved}`
    (`implementation_ir.schema.yaml:192-202`, `implementation_ir_v2.schema.yaml:220-230`).
  - So every `dependency` IR stays `unresolved` on its root, and final conformance `core` cannot
    pass.

**D6. How does a consumer-lifecycle binding satisfy the required `composition.root`?** The owner
picks the shape. This packet invents no binding or disposition.

- **D6a.** An `implementation-ir@3` successor in which `composition.root` is optional or
  kind-conditional for `dependency`. This follows the same successor precedent as
  `implementation-ir@2` and `harness-surface@2`. It needs an IR schema, an `ir_catalog`
  transition, an RC and a release. Afterwards the compiler emits v3 for `dependency`.
- **D6b.** A new admitted `disposition` value for a root that the consumer owns, added in a
  successor schema. This is new meaning, with its own subject.
- **D6c.** Keep the conflict. `dependency` realization stays impossible, and #305 stays open by
  decision.

Until D6 is decided, SCE#167's typed Unknown is the correct compiler state.

## 5. Queued and not started: FND-D10 (rebuild of `conformance-system@2`)

The CTO confirmed FND-D10 (M-ANS-FND-08), and it is queued after #364, #363 and G8. It will be a
`docs/candidates/` candidate in its own PR. The successor is a byte-copy of `@1` plus
`payload_validation` source-class-dispatch@1 plus a candidate-v2 payload schema. The 26 nodes are
typed under the recorded option A: 18 vocabulary terms with the open shape `{semantic_class,
definition}`, and 5 packets and 3 `authority_model` sections as open objects. Option A is
**recommended, not yet chosen**. Nothing has been drafted yet.

## Reproduce

```bash
# G8 check (RUNNER_TEMP holds closure/birth-requirements.json and catalog/ = git archive <rev>)
RUNNER_TEMP="$T" python3 ops/admit-profiles.py check --catalog-revision <rev>
RUNNER_TEMP="$T" python3 ops/admit-profiles.py apply --catalog-revision <rev>   # scratch clone only
python3 .claude/skills/l9-projection-admission/scripts/discover_admission_subject.py \
  --checkout . --base 8dfbd788cd76d92ee2861ddd891815f8237baaea \
  --declared docs/candidates/founder-decisions/evidence/fnd-l10/g8-declared-scope.json
python3 docs/candidates/specialist-bindings/tools/binding_equivalence.py --check
```

Evidence: `docs/candidates/founder-decisions/evidence/fnd-l10/`. It holds the three `check`
reports, the two `apply` results and their subject closures, the declared scope, and the `apply`
diff at `37e8ec3d`.

## Authority

This packet is evidence and a set of owner questions. It grants no admission, publication, merge
or execution authority (L9-AUTH-002, L9-EVIDENCE-001). Every unresolved item stays explicit
(L9-UNKNOWN-001).
