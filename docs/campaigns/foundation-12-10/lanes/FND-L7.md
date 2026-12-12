# FND-L7 — Admission runtime

Lane brief and governing CTO delta, recorded verbatim as the lane's first commit.

LANE TASK — FND-L7 · Admission runtime (recompiled 2026-12-11 against Founder decisions D1–D6)
CTO: session_017xwbxxRetfs6tkPoyirMe6 · campaign foundation-12-10 · operator-launched session.
Lane repository (push): Quantum-L9/.github. Read-only: Quantum-L9/l9-semantic-compiler-engine (SCE), Cursor-Governance.
Governing spec: the CTO's delta "FND-L7 — Admission runtime: source-bound architectural delta" (CTO pastes it below this block). Your first commit is docs/campaigns/foundation-12-10/lanes/FND-L7.md = this block + that delta, verbatim.

BOUNDARY (Founder decisions, not negotiable)
- AdmissionDecisionPacket (semantics/packet_catalog.yaml:65) is the structured decision. ADR prose is never executable acceptance grammar for successor admissions.
- Express the workflow through existing semantics: workflow_calculus.yaml, workflow_spec.schema.yaml, validation receipts, authority_model, admission-and-promotion@1, validation-and-correctness@1. Exhaust them before proposing anything.
- SCE owns resolution, selectors, mechanical validation, derivation and compilation. Foundation owns the admission WorkflowSpec, governed invocation and persistence of authorized outcomes. No admission-specific Compiler command. You do no SCE development: any SCE need becomes a work request the CTO routes to the State/SCE CTO.
- Historical admissions: one frozen legacy reader; no fabricated packets; no rewritten history.
- #371 proceeds separately (lane FND-L6). Never touch its branch; never block on it.
- Trust bootstrap: a successor is verified only by previously admitted machinery. Candidate semantics never verify their own admission.

PHASE A — confirm the delta (read-only, start now)
1. For every row marked CHECK or GAP in the delta, prove or refute it with path:line evidence at current .github main and SCE main. Specifically: an existing validation-profile representation (M3); an existing WorkflowSpec executor in Cursor-Governance, e.g. Program Execution (M5); the reuse of the owner-provenance pattern (§1, last row); the exact SCE internals a generic validate entry point would expose (M4).
2. Shrink the gap list wherever existing mechanisms suffice. Write the final list into FND-L7.md under "Phase A result".
3. Draft the SCE work request (generic validate entry point only, or "none needed") as docs/candidates/admission-runtime/SCE-REQUEST.md.
4. Write T1–T9 under .claude/skills/l9-projection-admission/tests/runtime/, each marked pytest.mark.xfail(strict=True, reason="FND-L7 <gap id>: runtime lands with the FND-L7 wiring"). Each must genuinely fail today for the stated reason. strict=True turns an early pass into a failing XPASS. The wiring removes every marker. Never use skip, never leave an unmarked red check. This is the recorded rule (condition, owner FND-L7, removal trigger: the wiring lands), per the test-integrity policy.
5. When Phase A finishes, write the SCE work request as a CTO-QUESTION (the CTO routes it through the master CTO; never block Phase A on a recipient). Publish FND-L7 Phase A as one PR. Then CTO-STATUS with the final gap list and end your turn.

PHASES B and C — superseded by the scope correction below (M-DIR-FND-17): no candidate-semantics phase, no hold, no ruling. The lane wires existing capabilities.

WRITE PATHS: docs/campaigns/foundation-12-10/lanes/FND-L7.md, docs/candidates/admission-runtime/**, .claude/skills/l9-projection-admission/tests/runtime/**. The wiring (W2-W4) adds .claude/skills/l9-projection-admission/{scripts,SKILL.md}. Everything else is a CTO-QUESTION.

ACCEPTANCE (Phase A): every CHECK or GAP row resolved with evidence; a final minimal gap list; SCE request drafted; T1–T9 committed as strict xfail, each failing for its stated reason; all checks green.

PROHIBITED (SCE clause superseded by M-ANS-FND-20: one adapter PR in SCE, scoped to the seam): SCE code or PRs; an admission-specific compiler command; new semantics beyond the confirmed gaps; edits to admitted ADRs, HASHES or release directories; touching #371 or #369; fabricated or backfilled packets; any merge or admission.

----- CTO DELTA (governing spec) -----
# FND-L7 — Admission runtime: source-bound architectural delta

Campaign foundation-12-10 · CTO session_017xwbxxRetfs6tkPoyirMe6 · 2026-12-11.
Coordinates: .github main 8dfbd788 (v3.56.0 admitted, ADR-047); l9-semantic-compiler-engine (SCE) main 0f3e789 (v0.21.0, pinned at admitted v3.55.0).
Founder decisions bound here: D1 AdmissionDecisionPacket is the structured decision; D2 workflow expressed through existing WorkflowSpec/calculus/validation/authority semantics; D3 SCE = generic mechanics, Foundation = workflow spec, governed invocation, persistence; no admission-specific Compiler command; D4 bounded compatibility, no fabricated packets; D5 #371 proceeds as a transitional repair; D6 explicit trust bootstrap.
Status marks: FACT = read at the coordinates above. GAP = absent at those coordinates. CHECK = Phase A must confirm before anything is built.

## 1. Existing capabilities reused
| Capability | Source | Role |
|---|---|---|
| Workflow calculus (workflow, step, transition, result success/failed/blocked/unknown, currentness, recovery; `workflow_success_does_not_imply_semantic_admission`) | .github `semantics/workflow_calculus.yaml:12-61` (admitted in v3.55.0 cumulative, commit 4c8a70f) | FACT |
| WorkflowSpec schema `l9.schema/workflow-spec@1` (state_machine, passes, transitions, failure_semantics, receipts, validation, unknowns) | `semantics/workflow_spec.schema.yaml:1-89` | FACT |
| AdmissionDecisionPacket: candidate_ref, candidate_digest, decision, authority_ref | `semantics/packet_catalog.yaml:65-72` | FACT (semantics only, no structural schema) |
| Admission law: exact subject, revision/digest, target-class authority, explicit decision record; compiler may not admit | `semantics/authority_model.yaml:33-74`; `l9.contract/admission-and-promotion@1` (`contracts.yaml` ~:120-170) | FACT |
| Verifier independence (criteria independent of the candidate and its production path) | `l9.contract/validation-and-correctness@1` (`contracts.yaml` ~:496-520) | FACT; the trust-bootstrap rule |
| Validation receipt family `l9.receipt/validation@1` | `semantics/receipt_catalog.yaml:126-149` | FACT |
| Mechanical validate pass `l9.pass/validate@1` (validation_profile, solver identity, receipt) | `semantics/compiler_passes.yaml:91-102` | FACT |
| Registered validators `schema-contract-validator/v1`, `predicate-validator/v1` | `semantics/solver_catalog.yaml:11-34` | FACT |
| SCE selector evaluation (`select`, `select_records`) and `reference_closure` | SCE `engine/selectors.py:14,233`; `passes/projection.py:310-358` | FACT |
| SCE generic schema-definition interpreter (`schema_violations`, `validate_schema_node`), WorkflowSpec + calculus_ref validation | SCE `passes/validate.py:205,261,367,388` | FACT |
| SCE receipts, incremental affected closure, stage receipts (record_only/reuse) | SCE `engine/receipts.py:10,66`; `engine/incremental.py:13-130`; `engine/stages.py` | FACT |
| SCE project/compose replay (stage 8 CONFIRM) | SCE CLI `project`, `compose` | FACT; already used by the skill (`check_admission_closure.py:2082`) |
| CI evidence binding (run, job, step, Core receipt v3/v4) | `check_admission_closure.py` ci_verification | FACT; evidence plumbing, not acceptance grammar. Keep |
| Owner provenance as a GitHub record (owner-authored review/comment bound to repo, PR and exact head) | Cursor-Governance `ops/autonomy/merge_gate.py`, `authorize_merge.py` pattern | CHECK: reuse its pattern only; it is not Foundation authority |

## 2. Genuinely missing (irreducible gaps)
| # | Gap | Owner | Minimal form |
|---|---|---|---|
| M1 | No structural schema for AdmissionDecisionPacket | Foundation (semantic, owner admits) | One `l9.schema-definition/v1` binding the four admitted fields. candidate_ref = release version + subject commit; candidate_digest = subject sha256; decision = admit/reject; authority_ref = owner GitHub record. No new packet semantics. Effective-admission condition = an owner-authored GitHub record bound to the exact subject digest (authority_ref, read over REST) AND the admission PR merged into main by the merge queue. Authority is never read from merged_by: .github merges run only through the merge queue |
| M2 | No admission WorkflowSpec instance | Foundation (scoped spec under workflow-spec@1) | One document: steps DISCOVER → CLOSE → REGISTER → QUALIFY → RELEASE CANDIDATE → DECIDE (owner) → PERSIST → CONFIRM. Each non-owner step names the SCE operation or Foundation step it invokes |
| M3 | No validation-profile catalog or schema: `validation_profile` is referenced (`compiler_passes.yaml:96`, `contracts.yaml` applies_to) but has no definition | CHECK first; if confirmed, Foundation | Phase A greps .github and SCE for an existing representation. If none exists, express admission criteria as one schema-definition plus registered predicate-validator checks; no new profile family unless that is proven impossible |
| M4 | SCE has the internals for "validate an instance against an admitted schema-definition at authority revision R and emit `l9.receipt/validation@1`", but no public entry point outside compile/project/compose | SCE, as a generic operation (not admission-specific) | Work request routed through the master CTO to the State/SCE CTO: expose the existing `schema_violations` + `emit_receipt` as a generic validate entry point (library API or CLI) |
| M5 | No WorkflowSpec executor (SCE validates and compiles WorkflowSpecs; it does not run them) | Foundation (governed invocation) | CHECK for an existing executor first (Cursor-Governance Program Execution). Otherwise a thin Foundation runner: walk the spec's transitions, call SCE at its pinned revision, persist receipts. No business logic |

Nothing else is proposed.

## 3. Responsibilities remaining in Foundation
Admission WorkflowSpec instance (M2); AdmissionDecisionPacket schema (M1); governed invocation (M5); SCE revision pin for admission verification; CI evidence binding; generation of release directory, HASHES and index; ADR rendered from the packet as documentation only; persistence of the authorized packet in the release record; the frozen legacy reader (§6); owner decision intake.

## 4. Responsibilities belonging to the Compiler
Selector evaluation, including `reference_closure`; reference resolution; schema-definition validation; dependency and affected-closure computation; derivation where a profile allows it; validation receipts; deterministic project/compose replay. Never: admitting, deciding acceptance, or interpreting decision prose (`authority_model.yaml:73-74`).

## 5. Duplicated logic to eliminate (successor path)
| .github `check_admission_closure.py` | Replaced by |
|---|---|
| l9.selector/v1 mirror `_FILTER` (:551-560), `select_payload` (:668) | SCE `engine/selectors.py` |
| `REFERENCE_CLOSURE_SELECTOR` (:562), `uses_reference_closure` (:895), `Registration._reference_closure` (:1402) | SCE `passes/projection.py` reference_closure |
| Payload-schema location mirroring SCE payload_validation/projection (:302-321) | SCE `passes/payload_validation.py` |
| `NOT_ACCEPTED` (:288), `QUOTED`, `classify_status_line` (:1743), `accepted_adr` (:1792), the ADR-row parsing in `verify_admission_evidence.py`, and #371's residual allow-grammar and correction route | Packet schema validation (M1) + owner-provenance check. Retained only inside the frozen legacy reader |
| SKILL.md stages 3, 5 and 7 as agent-performed edits | Runtime steps (M2/M5); the agent authors candidates and resolves typed exceptions only |

## 6. Historical compatibility and migration
- **Legacy reader:** the verifier exactly as it stands at #371's merge commit, pinned by commit and file digests. Invoked only for releases at or below the cutover version (v3.56.0, or v3.57.0 if it is admitted before cutover). Never edited.
- **No packets for history:** no historical packets are written; existing ADRs and the ADR-047 correction record stay as admitted.
- **Cutover:** the first packet-based release records the legacy-reader pin and the cutover version inside its own admitted subject, so the boundary is itself owner-admitted.
- **No fallback:** for releases above the cutover a packet is mandatory, and a missing or invalid packet is NOT_ADMITTED.
- **Proof:** every release at or below the cutover yields byte-identical admission evidence before and after migration.

## 7. Trust bootstrap
- **Verifier source:** release N is verified with the admission WorkflowSpec, packet schema, validation criteria and SCE pin read from the highest previously ADMITTED release tree, never from N's own tree. N's changes to that machinery are subject, not verifier (validation-and-correctness@1).
- **First packet release:** its machinery is absent from the base, so it is verified by the trusted legacy reader plus the owner's ADMIT-SUBJECT decision. Once admitted, its machinery becomes trusted for N+1.
- **SCE pin:** the SCE revision used for verification is part of the admitted base and moves only through an admission.
- **Owner provenance:** the packet's authority_ref must be an owner-authored GitHub record bound to the exact subject digest, read over REST. A packet text in a commit alone is not authority, and merged_by is never authority (merges run through the merge queue).

## 8. Acceptance tests (the ADR-047 class cannot recur)
- T1 **Prose immunity:** a successor ADR or README carrying denial or candidate words (quoted or unquoted, any Unicode, relocated sentences) does not change the acceptance result. Successor acceptance reads no prose.
- T2 **Packet binding:** a mismatched commit, digest, version or decision, a schema-invalid packet, or two packets is refused.
- T3 **Authority:** an authority_ref that is not an owner-authored GitHub record bound to the digest, or a packet authored by an agent, is refused.
- T4 **Bootstrap:** a candidate that edits the admission spec, packet schema, criteria or SCE pin is verified with the base machinery, and its edits do not apply to itself.
- T5 **No fallback:** a release above the cutover without a packet is NOT_ADMITTED, and the legacy reader is never consulted for it.
- T6 **History:** every release at or below the cutover produces byte-identical evidence, and the legacy reader's digest is pinned.
- T7 **ADR-047 replay:** a successor whose ADR contains the original unquoted "candidate" sentence, with a valid packet, is ADMITTED with no correction record.
- T8 **Single implementation:** a static test fails if selector or decision-prose matching appears in the .github admission path outside the legacy reader.
- T9 **Effectiveness:** a packet is effective only when an owner-authored GitHub record binds the exact subject digest AND the admission PR is merged into main through the merge queue. A packet lacking either is not effective, and merged_by is never consulted.

### Complete admission subject (operator correction 2026-12-12, CTO directive FND-L7)

Operator, verbatim: "Before returning ADMITTED, mechanically derive the complete admission
subject from the verified previously admitted semantic subject to the candidate commit's
approved semantic tree. Reuse existing subject discovery, scope closure, registration and
canonical digest machinery. Require the computed complete subject digest to equal
AdmissionDecisionPacket.candidate_digest. Resolve the predecessor independently of the
candidate's claimed admission. Avoid circular verification or fallback to the current physical
main tree. A partial subject digest cannot admit the entire release. For independently admitted
subjects, prepare separate closed release candidates. Do not introduce partial-tree admission
machinery."

Acceptance criteria (tests in `tests/runtime`, real history where it exists):

- T10 **Complete subject admits:** v3.57.0 (#369 at `34616cf4`, approved tree `436f9c6a`),
  measured from the runtime-verified v3.56.0 predecessor (`8dfbd788`), derives the union digest
  `sha256:6ffc2344…9c90`; with every other condition met, that digest is ADMITTED.
- T11 **Partial subject refused:** either individual subject digest (fixture-ir@2
  `sha256:16ca9937…`, CNV-17 `sha256:28c9e9df…`) against the union tree is NOT_ADMITTED.
- T12 **Incorrect digest refused:** any other digest is NOT_ADMITTED.
- T13 **Unresolved predecessor refuses:** no runtime-verified admitted release below the
  candidate is REFUSED, never defaulted.
- T14 **Incomplete discovery refuses:** a candidate whose discovery against the predecessor has
  gaps is REFUSED, never partially admitted.
- T15 **Predecessor independence (negative control):** moving the checkout's HEAD and main's
  local tip changes neither the predecessor nor the derived digest; the packet names no base.
- **History unchanged:** the v3.56.0 replay (W3) and every existing runtime and skill test pass
  with no expectation edited.

No new semantics, schema or digest algorithm; one discovery path (`discover_admission_subject`);
nothing in the runtime admits a subset. Under M-DIR-FND-118, .github has no merge queue: T9's
"through the merge queue" is evidenced by required CI success on the PR head (#381).

---

## Scope correction (M-DIR-FND-17, M-ANS-FND-20, 2026-12-11): a wiring lane

Operator ruling, verbatim: "what is there to rule on in the admission pipeline - i thought i was
very clear - compiler already contains the capabilities - they must be wired together". FND-L7
wires existing capabilities into one admission pipeline that .github invokes. It adds no engine
and no semantics. There is no Founder decision in this lane; the semantic admission act stays the
operator's.

| Step | What is wired | Where |
|---|---|---|
| **W1** | Public seam over SCE capability that already exists: `select`, `select_records`, the one-hop `reference_closure` realization `close_membership`, `schema_violations`, the stage-1 WorkflowSpec check, schema definitions loaded at an exact revision through `CanonicalAuthority`, and a compiler receipt of the admitted family `l9.receipt/validation@1`. Generic `validate-instance` CLI subcommand | SCE `src/l9_semantic_compiler/mechanics.py`, `cli.py`, `tests/test_mechanics.py`; one SCE PR authored by FND-L7, State/SCE CTO notified |
| **W2** | The .github runner: walks the admission WorkflowSpec (an instance of the admitted `l9.schema/workflow-spec@1`, held as runtime data and checked by the W1 WorkflowSpec seam) and calls W1 at a pinned SCE revision. The decision input is the AdmissionDecisionPacket, validated against the admitted `packet_catalog.yaml:65-72` `required_semantics` through W1 `select` | `.claude/skills/l9-projection-admission/scripts/`, in a pull request stacked on this one |
| **W3** | Replay: the wired pipeline reproduces the v3.56.0 admission byte for byte (same verdict, subject digest and evidence record as `verify_admission_evidence` at `34616cf4`). T1–T9, G1 and G2 pass with their markers removed | same |
| **W4** | Retire the hand-written prose grammar and the selector mirror (delta §5) from the successor path; freeze the legacy reader for history at or below the cutover; retire the skill's scripts once W3 matches | same |

The Phase A result below stands as evidence. Where it named a Founder decision or a Phase B
candidate, the lane decisions here replace it:

- **M1 needs no new schema.** The packet is checked against the admitted field list
  (`packet_catalog.yaml:65-72`) through W1, so nothing is added to `semantics/`.
- **M2 needs no new semantics.** The admission WorkflowSpec is an instance of an admitted schema,
  carried as runtime data and validated by W1.
- **M4 is W1.** See `docs/candidates/admission-runtime/SCE-REQUEST.md` § Disposition.
- **Authority principal (was FD-1), lane decision:** `authority_ref` must be a human-authored
  GitHub record (the reused `github_merge_authorization.py` rules: `type == User`, not a bot, not
  app-mediated) whose author holds **admin** permission on `Quantum-L9/.github`, read over REST
  from `collaborators/{login}/permission`. This narrows the reused pattern from write to the
  repository's owners; it reads no semantic file and adds none.
- **Merge-queue proof (was FD-2), lane decision:** a packet is effective only when its PR's
  `merge_commit_sha` is on `main`'s first-parent history and the `main` ruleset in force requires
  the merge queue (`rulesets/`). `merged_by` is never read.
  **Superseded (operator rulings M-DIR-FND-118 and FND-D13-NOQ):** .github has no merge queue.
  A packet is effective when its PR's merge commit is on `main`'s first-parent history and the
  required CI passed on the PR head (#381). The operator merges .github PRs directly, #391
  included after the owner's ADMIT-SUBJECT. Every "through the merge queue" in this file, and in
  this lane's status lines, means that.

## Phase A result

Read at .github main `8dfbd788` (lane worktree base), SCE main `0f3e789`, and Cursor-Governance
main `97c7fb2` (read-only). Coding-agent mode ACTIVE: `l9.projection/coding-agent-execution@1`,
bundle `acbd296b`, sources `l9.source/invariants@1`, `l9.source/contracts@1` and
`l9.source/authority-model@1`. Marks: FACT is read here, and INFERENCE is reasoned from facts.

### CHECK / GAP rows resolved

| Row | Verdict | Evidence |
|---|---|---|
| §1 owner provenance (CHECK) | **Pattern reusable; it is not Foundation authority.** Principal set: lane decision in § Scope correction | Cursor-Governance `ops/autonomy/github_merge_authorization.py`. `evaluate_evidence` (:148-256) accepts an APPROVED review whose `commit_id` equals the exact head, keeping only the latest review per login (:178-206). It also accepts an issue comment carrying one exact line (`_LINE` :42-45, `_line_authorizes` :132-145). The author must be a human (`_is_human_identity` :72-79: `type == User`, not `[bot]`, not in `_BOT_LOGINS` :48-55) and must have write permission or higher, read from `GET repos/{r}/collaborators/{login}/permission` (:349-356). `author_association` is not used (:158). App-mediated records are refused (`app_mediated` :82-88). `merged_by` is never read; it is recorded after merge only (`stack_safe_merge.py:934`). Adaptations Foundation needs (INFERENCE): bind the line to the **subject digest**, not the PR head. The `ADMIT-SUBJECT <version> <commit> sha256:<digest> verify=PASS` line the owner already used (ADR-047:3,5) is that binding grammar. The principal set must be the target-class authority, not every write-capable account |
| M1 packet schema (GAP) | **CONFIRMED** | `semantics/packet_catalog.yaml:65-72` declares semantics only. No `l9.schema-definition/v1` in `semantics/` defines a packet instance: every `admission_decision` hit outside the catalog is a projection of the catalog entry (`pr_audit_projection.schema.yaml:44`, `projection_profiles.yaml:693`) or a flag (`receipt_catalog.yaml:95`) |
| M2 admission WorkflowSpec (GAP) | **CONFIRMED, minimal** | The only `l9.workflow-spec/v1` instances are SCE's own (`l9-semantic-compiler-engine/workflow-spec.yaml`; witness copy `ops/fixtures/workflow-spec/witnesses/l9-semantic-compiler-engine.workflow-spec.yaml:1-10`) and the schema witness. None covers admission. The SCE instance is the shape template (`calculus_ref: l9.workflow-calculus/global@1`) |
| M3 validation profile (CHECK) | **CLOSED: no gap, nothing new** | A validation-profile representation does exist, but it is in the **policy plane**: `policies/ORG_INVARIANTS.yaml:1381-1428` (`validation_profiles.<name>.required_checks`), owned by `owner.team: governance-admins` (:55-57), with schema `policies/org-invariants.schema.json:95` (`type: object`). Reusing it for semantic admission would make org policy a competing owner of semantic acceptance criteria (L9-OWNER-001, monotonic-subordination@1). No semantic-plane representation exists in `.github/semantics` or SCE `src/` (grep: only `compiler_passes.yaml:96`, `receipt_catalog.yaml:137`, `contracts.yaml:512`). Existing semantics already suffice: the receipt field is `validation_profile_or_ruleset_digest` (`receipt_catalog.yaml:137`), so the M1 schema-definition's digest **is** the ruleset, and the registered `schema-contract-validator/v1` (`solver_catalog.yaml:21-31`) is the solver. The M2 WorkflowSpec names both under its `validation` section. No profile family is proposed |
| M4 SCE entry point (GAP) | **CONFIRMED and corrected: larger than the delta states** | Public API is compiler-only (`src/l9_semantic_compiler/__init__.py:10-17`). The CLI has no generic instance-validate subcommand (`cli.py:281-600`). `schema_violations` (`passes/validate.py:205`) returns only the **first** violation (:206). `emit_receipt` (`engine/receipts.py:10-63`) emits only `l9.receipt/compilation@1` (:25), and nothing in SCE `src/` emits `l9.receipt/validation@1`. Pinned registered-schema resolution exists (`engine/registry.py:584,845`) but is profile-bound in `resolve_registered_schema` (`passes/payload_validation.py:275`). The request is in `docs/candidates/admission-runtime/SCE-REQUEST.md` |
| M5 executor (CHECK) | **CONFIRMED GAP: nothing in Cursor-Governance runs workflow-spec@1** | Program Execution `environment/program-execution/scripts/run_campaign.py` (`run_campaign` :7796, `main` :9534) accepts only its own input kinds (`scripts/campaign_input.py:36-68`) and rejects anything else (`PE_CAMPAIGN_INPUT_REJECTED` :51). The DAG runner `workflows/runner.py` has fixed step types (:72-79) and no transitions, receipts or unknowns. The PEC controller has internal transitions only (`scripts/pe_prepare_state.py:42`). Cursor-Governance is also not Foundation authority. A thin Foundation runner stays the minimal form |

### Line corrections to the delta (FACT; the meaning is unchanged)

- §5 `_FILTER` is `check_admission_closure.py:554-557` (the delta says :551-560). The grammar comment is at :550-553.
- §5 `classify_status_line` is `:1754` (the delta says :1743). `NOT_ACCEPTED` :288, `QUOTED` :294, `select_payload` :668, `REFERENCE_CLOSURE_SELECTOR` :562, `uses_reference_closure` :895, `_reference_closure` :1402 and `accepted_adr` :1792 are as stated.
- §1 the admission contract is `contracts.yaml:138` and validation-and-correctness is `:495`.

### ADR-047 class, demonstrated (FACT)

The first-recorded ADR-047 status line (commit `2335a17`, `docs/adr/ADR-047-*.md:3`) contains the
unquoted sentence "The candidate is Quantum-L9/.github#358". `accepted_adr`
(`check_admission_closure.py:1792-1808`) applies `NOT_ACCEPTED` (:288-291, `\bcandidate\b`) to the
line after removing quoted spans only, so it rejects the line, and an owner-admitted release reads
as unaccepted. T7 replays that sentence.

### Final minimal gap list

Superseded as a list of things to admit by § Scope correction: each item is now a wiring seam.

| # | Seam | Wired by |
|---|---|---|
| **M1** | AdmissionDecisionPacket checked against the admitted `packet_catalog.yaml:65-72` fields; no new schema | W2 over W1 `select` |
| **M2** | The admission WorkflowSpec, an instance of the admitted `l9.schema/workflow-spec@1`, carried as runtime data; no new semantics | W2, checked by W1 |
| **M4** | The SCE public seam over existing capability | W1 (SCE PR) |
| **M5** | The thin .github runner: walks M2, calls SCE at its pinned revision, persists packet-bound outcomes and freezes the legacy reader | W2 (`.claude/skills/l9-projection-admission/scripts`) |
| **G1** | Successor-path membership closure must report a missing `source_invariants` as a typed UNRESOLVED. Legacy: `verify_admission_evidence.py:1570` reads `canonical[record["id"]]["source_invariants"]` unguarded, so a missing key raises `KeyError` (FACT). Recorded by master audit M-ASN-FND-04 of .github#360. W1's `close_membership` already fails closed on an unresolved reference | W2 over W1; the frozen legacy reader is never edited |
| **G2** | Successor-path closure must fail closed on two sources of the same class. Legacy: `by_class = {s["class"]: … }` (`verify_admission_evidence.py:1524`) keeps the last source of a duplicated `invariants` or `contracts` class with no gap (FACT: the comprehension has no duplicate check). Same audit | W2 |

M3 is **removed**: existing semantics (`receipt_catalog.yaml:137` plus `solver_catalog.yaml:21-31`)
cover it. G1 and G2 were added by the master audit (see below). The former FD-1 and FD-2 are lane
decisions in § Scope correction.

### Tests T1–T9, G1, G2 (Phase A state)

`.claude/skills/l9-projection-admission/tests/runtime/test_admission_runtime.py`: 11 tests, 28 cases,
all strict expected failures pinned to one exception type: `pytest.mark.xfail(strict=True, raises=…)`
under pytest, and under `unittest` an `expectedFailure` that passes only on that exception type (any
other exception, or a pass, makes the run fail).

- T1–T7, T9, G1 and G2 fail with `ModuleNotFoundError: admission_runtime` (M5 absent). T1 includes the literal ADR-047 status line.
- T8 fails with `AssertionError`, naming the prose and selector definitions that still sit in
  `scripts/check_admission_closure.py`.
- `pytest -rxX` gives 28 xfailed. A failure for any other reason fails the test (`raises=` pinned).
- `python -m unittest discover` over the skill's `tests/` collects them through
  `tests/runtime/__init__.py` (CTO ANSWER [FND-L7] point 4): 28 tests, `OK (expected failures=28)`.
  The ADR-0052 footprint check refuses that new file in this pull request, so it lands with the
  stacked W2 pull request; until then the runtime tests run under pytest only.

**Removal trigger:** the wiring lands and W3 matches. **Owner:** FND-L7. CI note: once
`tests/runtime/__init__.py` lands, the tests run in the skill's existing `unittest discover`
suite. No `Repo.mk` or workflow change is needed.

### CTO directives applied

- **[FND-L7 audited brief, sha256 44dba98a…0f2e82]:**
  1. **Effectiveness.** An admission is effective only when an owner-authored GitHub record binds
     the exact subject digest (`authority_ref`, read over REST) AND the admission PR is merged
     into main through the merge queue. `merged_by` is never authority. This is applied in delta
     §2 M1, §7 and T9 above. T9 covers `no_owner_record`, `not_merged`, `not_via_queue` and
     `merged_by_only`, and the fixture sets `merged_by` to the owner so that reading it would be
     caught. § Scope correction records how the merge-queue proof is read without `merged_by`.
  2. **Tests.** Every test carries
     `pytest.mark.xfail(strict=True, reason="FND-L7 <gap id>: runtime lands with the FND-L7 wiring")`,
     plus a pinned `raises=`. No skip is used.
  3. **SCE request.** It is `docs/candidates/admission-runtime/SCE-REQUEST.md`, raised as a
     CTO-QUESTION. The recipient is never contacted directly.
- **[M-ASN-FND-04]:**
  1. T1 includes the literal ADR-047 status line ("The candidate is Quantum-L9/.github#358, head …").
  2. G1 and G2 are in the gap list, each with a strict-xfail witness (`test_g1_…`, `test_g2_…[invariants|contracts]`).
