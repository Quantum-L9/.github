---
name: l9-projection-admission
description: Discover, validate, register, admit and confirm downstream use of new Quantum-L9/.github semantics (invariants, vocabulary, contracts, sources, projection or composition profiles, payload schemas). Use when a candidate must land in semantics/, a subject's dependency closure must be computed, a release must be cut or admitted, or admitted semantics must be proven to compile for consumers. Not for generic wiring (l9-wire-into-repo) or consumer bundles.
metadata:
  skill_schema: 1
  layer: control_plane
  role: skill_entrypoint
  tags: [l9, semantics, admission, projection, release, closure]
  owner: Quantum-L9/.github
  status: active
  version: "2.2.0"
  updated: "2026-12-20"
  license: Proprietary
  tier: strong
---

# L9 Projection Admission

This skill takes new canonical semantics in `Quantum-L9/.github` from a candidate to "admitted and usable downstream" without faking any rung. The repository owns the skill because it owns the language the skill admits.

The skill prepares, validates and verifies admission. It never grants canonical authority to itself. `semantics/authority_model.yaml#admission_rules` forbids the compiler or a candidate artifact from admitting its own global law. Admission needs the exact subject identity, the exact revision or digest, target-class authority and an explicit decision record.

## Activate / reject

| Activate when | Route elsewhere when |
| --- | --- |
| A candidate pack (`docs/candidates/<X>/` on a candidate branch) must land in `semantics/` | Wiring an arbitrary artifact into a repo: `l9-wire-into-repo` |
| You must know everything a change affects before an owner decides | Building or verifying a consumer bundle: that consumer repository's own workflow |
| A successor `docs/semantic-foundation/vX.Y.Z/` must be cut, validated or admitted | Changing the compiler itself: `l9-semantic-compiler-engine` |
| Someone asks "is X admitted / registered / usable by the compiler?" | Editing an admitted profile in place: refuse, propose `@N+1` |

## Authority (highest first)

1. The owner's explicit decision for an exact subject. Nothing below substitutes for it.
2. `semantics/authority_model.yaml#admission_rules` and `semantics/lifecycle.yaml`.
3. Accepted ADRs (`docs/adr/`) and the highest release record (`docs/semantic-foundation/`).
4. The native validator (once) and `make check`, CI evidence bound to the candidate, and the real compiler's receipts. That CI run covers `make test` only when it ran a test phase; Core leaves that phase to its nightly today (see Test phase left to the nightly). These are evidence, not authority.
5. Candidate-pack evidence. It describes a rehearsal and never covers the admission revision.

When two sources conflict, the higher one wins. Report the lower one as stale.

## Capabilities: plan and verify versus apply

| Capability | Tool | Writes canonical files? |
| --- | --- | --- |
| **Plan**: compute the complete subject and its closure | `scripts/discover_admission_subject.py` | No |
| **Verify** a rung: registration, qualification, release, admission, downstream | `scripts/check_admission_closure.py` | No |
| **Verify** admission evidence for one release | `scripts/verify_admission_evidence.py` | No |
| **Decide** whether a release is admitted: from its AdmissionDecisionPacket above the cutover, from the frozen legacy reader at or below it | `scripts/admission_runtime.py` (`evaluate_release`) | No |
| **Complete** an admission after its merge: capture, require and corroborate the evidence | `scripts/verify_released.py --capture-missing DIR --require-evidence --corroborate` | No |
| **Deliver** captured evidence to main: one queued pull request per release | `scripts/deliver_evidence.py` (CI's `deliver-evidence` job) | Opens the evidence pull request only. Evidence, never authority. |
| **Resolve** what consumers may bind to: the newest evidence-ready release and what waits above it | `scripts/check_admission_closure.py` (`admitted_head`) | No |
| **Apply**: edit `semantics/`, cut the release, write the ADR, flip the status, merge | You, through the governed PR path | Yes. Admission steps need the owner's decision first. |

A passing plan or verify step never leads automatically to apply. Technical qualification is not authorization.

## Lifecycle

| # | Stage | What happens | Gate |
| --- | --- | --- | --- |
| 1 | DISCOVER | Resolve the admitted base (the verified approved semantic subject of the highest verified admitted release, never its admission commit's `semantics/`), then compute the complete subject from the exact base→candidate diff. | `discover_admission_subject.py --write-subject subject.json` |
| 2 | RECONCILE | Review the discovery. Check ownership, irreducibility, compatibility and every listed revision. Declare each intended revision in `revisions`. Resolve every `required_dependencies` entry. | `discover_admission_subject.py --declared subject.json` exits 0 |
| 3 | PREPARE | On a fresh branch from freshly fetched `origin/main` in an isolated worktree, add each item to every surface in `references/registration-surfaces.md`, then rebind the digest cascade. | `--require registered` |
| 4 | QUALIFY | Two separate obligations. Targeted local validation: the native validator, run once, and `make check`, run by the gate. `make validate` is not run: it repeats the validator and runs this skill's suite, which CI owns. The CI obligation: Core's required run on the candidate head, passed to the gate as `--ci-evidence` (see CI evidence below). It attests `make test`, the full suite, only when that run executed a test phase. When Core left the phase to its nightly it attests `setup`, `validate` and `check`, and no evidence of `make test` on the candidate exists before the merge (see Test phase left to the nightly). Then the payload schemas and a rehearsal producer run with negative controls. | `--require registered` (`local_validation` and `ci_verification` are reported) |
| 5 | RELEASE CANDIDATE | Cut exactly one successor directory as `ADDITIVE SUCCESSOR CANDIDATE` and generate the full `HASHES.sha256`. | `--require released` |
| 6 | AUTHORIZE | **Owner only.** Present the subject digest, the approved `semantics/` tree, the discovery and the evidence. Get the owner's explicit decision for that exact subject. | No tool decides this |
| 7 | ADMIT | Write the ADR in the ADR-025 shape (`references/admission-lifecycle.md`), index it, flip the status lines, regenerate hashes, and merge through `make pr`. | On `main`: `--require admitted` |
| 7a | DELIVER EVIDENCE | **Automatic.** The push that lands the admission captures the GitHub records that prove it; CI opens and queues the one pull request that adds `docs/semantic-foundation/admission-evidence/vX.Y.Z.json`. Until it lands, readers without a token report `UNRESOLVED (evidence_pending)` and consumers stay on the previous release with `activation_pending` (`references/admission-lifecycle.md`). The admission is not complete before this. | On `main`, with no GitHub token: `verify_released.py` exits 0 |
| 8 | CONFIRM | On a clean checkout whose HEAD is `origin/main`, run the real producer twice, verify every artifact independently, then hand off to consumers. | `--require downstream --compiler-src <engine> --output-root <scratch>` |

Commands for each stage:

```bash
S=.claude/skills/l9-projection-admission/scripts
python3 $S/discover_admission_subject.py --checkout . --write-subject subject.json   # 1
python3 $S/discover_admission_subject.py --checkout . --declared subject.json        # 2
python3 $S/check_admission_closure.py --checkout . --subject subject.json --require released \
  --ci-evidence ci.json                                                                        # 3-5
python3 $S/verify_admission_evidence.py --checkout . --subject subject.json --release vX.Y.Z    # 7
python3 $S/check_admission_closure.py --checkout . --subject subject.json --require downstream \
  --compiler-src ../l9-semantic-compiler-engine --output-root "$SCRATCH/out"                   # 8
```

## Successor admission: the packet, not the prose (FND-L7)

`admission_runtime.py` decides admission. The cutover is `CUTOVER_VERSION` (v3.56.0).

- **At or below the cutover:** the release goes to the frozen legacy reader. That reader is `verify_admission_evidence.py` exactly as pinned in `LEGACY_READER_PIN` (commit and file sha256s). It is extracted from git and digest-checked, never run from the working copy, and run against main's history (`MAIN_REF`, `origin/main`). Its evidence for every such release is byte-identical to before (T6, W3). No packet is written for history.
- **Above the cutover:** a release is admitted only by exactly one AdmissionDecisionPacket in its release directory (`admission-decision.json`). Its fields are read from the *base* `semantics/packet_catalog.yaml`, never the candidate's (trust bootstrap). Admission also needs two GitHub records, read over REST:
  - an owner-authored record (a human with admin permission, not an app) carrying exactly `ADMIT-SUBJECT <version> <semantics tree> sha256:<digest> verify=PASS`, where the tree is the approved `semantics/` tree of the packet's `candidate_ref.commit`;
  - the admission PR merged into main, its merge commit carrying exactly that tree, and the merge evidenced by every required check succeeding on the commit GitHub tested for that PR. The default branch has a merge queue (ruleset `merge-que`, active; #434 merged through it), so the evidence is the queue's own `merge_group` run on the commit that landed. The runtime reads which applies from the rulesets recorded at verification: a merge with no queue demonstrably active is evidenced by the required checks on the pull request's tested commit instead. The earlier "no merge queue" ruling (M-DIR-FND-118) is superseded by the active ruleset. `merged_by` is never read.
  - candidate-first releases: when the release's semantics were merged to main as a candidate and a later candidate was merged on top before the decision, no merge can carry the approved tree again. The decision then binds when the approved subject commit is an ancestor of the admission merge, that merge changes no `semantics/`, and a release above this one was already recorded on main before it (`admission_runtime.binding_problems`). The semantics main holds beyond the approved tree belong to that later release, which stays pending until its own decision. The owner's line is the same: the tree is the subject commit's, not main's.

  `merged_by` is never read. With no packet the release is `NOT_ADMITTED`, and the legacy reader is not consulted. No ADR or README wording changes the result.
- **Legacy grammar:** the decision-prose grammar (status lines, `Accepted for vX`) and the hand-written `l9.selector/v1` mirror live only under `scripts/legacy/`. They are frozen: add nothing there. `tests/runtime` T8 fails if they reappear elsewhere.

Every entry point decides a successor through the runtime. `check_admission_closure.py`, `verify_admission_evidence.py` and `discover_admission_subject.py` call `release_status`, `release_decision`, `admission_commit` and `release_admission`. Above the cutover, each of those returns the runtime's verdict (`check_admission_closure.successor_verdict`): the release is `ADMITTED` or a `CANDIDATE`, and a verdict whose evidence could not be read is raised as `UNRESOLVED <version> (<failure>)`, never a candidate; its decision record is its packet, and its admission commit is the admission PR's merge commit. The README status line and the ADR are documentation there. The make target (`repo-validate`) runs this suite only under `GITHUB_ACTIONS` (#405), and only when `ops/admission_suite_scope.py` does not print `skip`. It prints `skip` on a `push`, and on a pull request or merge group that changes no path in the `pull_request` list of `.github/workflows/projection-admission-tests.yml`, read as the change has it and as its base has it. Everything else runs the suite: such a pull request or merge group that changes a listed path, Core's nightly (a `schedule` event), any other event, and any run whose changed files cannot be established. `docs/candidates/**` is listed, so an admission pull request that holds only its record runs the suite, and Core's receipt can prove it, before the owner decides. In CI the suite runs once per context: inside Core's required Analyze check for those pull requests to main, while a ruleset requires that check, and in `projection-admission-tests` for stacked pull requests and for pushes to main that change a listed path. The recipe names the suite's command whether or not a run reached it, so recipe text, a CI run's `executed_scope` included, never shows that the suite ran: only Core's receipt for that run does. That workflow also runs `scripts/verify_released.py`, which evaluates every released successor on main with the runtime, requires and corroborates its admission evidence, and hands a fresh capture to the `deliver-evidence` job, and `tests/runtime` `EntryPointsUseThePacketRuntime` fails if any entry point reaches the legacy grammar for a successor.

## Verdicts

`check_admission_closure.py` prints one JSON report. Its `verdict` field is the highest rung every lower rung supports.

| Verdict | Meaning | Where to look |
| --- | --- | --- |
| `INCOMPLETE` | A registration gap. Causes: a missing surface, an ambiguous registry (duplicate source id or path, duplicate output-schema id), a type-specific rule, an unresolved selector, or an admitted profile edited in place. | `registration.gaps` |
| `REGISTERED` | Registered, but a qualification gate fails or is unresolved. Causes: targeted local validation (the validator, `make check`); the full-suite CI evidence (`ci_verification.status` other than `satisfied`); release coverage, the full inventory or the sequence; or, when not yet admitted, the subject's closure (an omitted subject, an undeclared revision, an unadmitted dependency). | `local_validation`, `validator`, `make`, `ci_verification.reasons`, `release.gaps`, `scope.gaps` |
| `RELEASED_CANDIDATE` | Every gate passes and the subject is closed, but no admitted release covers it. This is ready for an owner decision. | `admission.tried[*].reason` |
| `ADMITTED` | Admission evidence verifies, the decision covers what the release introduced, and the records are unchanged at admission, on main and at HEAD. | `admission.evidence`, `admission.decision_scope` |
| `DOWNSTREAM_USABLE` | Admitted, HEAD is main, and the real compiler at an exact clean revision produces PASS with empty unresolved criteria, twice, byte-identical. Every artifact and receipt verifies independently, and every negative control is rejected. A profile selecting with the `l9.selector/v2` `reference_closure` triple is verified against the selectors the producer executes (the explicit invariant selectors, then one exact-id selector per invariant the selected contracts cite, one hop), and the closure target's receipt must also bind the contracts roots source. Whether the closure resolves is registration's own judgement; an unresolved closure fails the artifact. | `downstream.verification`, `downstream.deterministic_replay` |

Exit codes: 0 means the `--require` rung was reached. 1 means it was not. 2 means UNRESOLVED: an unreadable input or ref, a rung not reached while an obligation is unresolved (`unresolved_obligations`), a missing compiler, `make`, Makefile or receipt interpreter, or malformed producer output. Never report exit 2 as a pass. A subject with no profile reports `downstream.status: not_applicable` and stays at `ADMITTED`.

## CI evidence (the full-suite obligation)

`check_admission_closure.py` never runs `make test` or any test runner. It reads GitHub's own records of one run attempt, given with `--ci-evidence FILE` (`l9.projection-admission-ci-evidence/v1`). The envelope only groups REST bodies as GitHub returns them:

- `run`: `GET /repos/{o}/{r}/actions/runs/{id}/attempts/{n}`.
- `jobs`: its `/jobs`.
- `job_log`: `{job_id, text}` from `GET /repos/{o}/{r}/actions/jobs/{id}/logs`. Absent when GitHub has expired the log.
- `workflow_definition`: `repository`, `ref` (the workflow commit) and `content`, from `GET /repos/{o}/{r}/contents/{path}?ref=<ref>`.
- `workflow_ancestry`: `GET /repos/{workflow repo}/compare/{ref}...main`, for a workflow outside this repository.
- `tested_revision`: `GET /repos/{o}/{r}/git/commits/{sha}`, for a `pull_request` or `merge_group` run.
- `test_artifacts` (optional): a list of `{artifact, archive_base64}`. `artifact` is a body of `GET /repos/{o}/{r}/actions/runs/{id}/artifacts` (or `.../actions/artifacts/{id}`); `archive_base64` is the zip from `GET .../actions/artifacts/{id}/zip`, whose sha256 is the artifact's `digest`. The run attempt record must carry `run_started_at` and `updated_at`.

Set `recorded: true` on data captured earlier.

**Capture it; never assemble it by hand.** One command writes the envelope for a candidate head:

```bash
python3 $S/capture_ci_evidence.py --head-sha <candidate head, 40 hex> --pr <number> --out ci.json
```

It takes the latest `Analyze (central Core)` check run from GitHub Actions on that head and groups the records above behind it, with Core's receipt artifact (`l9-core-analyze-receipt-<run>-<attempt>-*`) and its archive. Every request is `gh api --method GET`. It judges nothing: `check_admission_closure.py` decides. It fails closed and writes no file unless every record was read whole and names the head. Exit 1: no such run, a run that is not completed or not `success`, or a run or pull request at another revision. Exit 2: a failed or malformed read, a truncated listing, an empty log, no single `CORE_SHA` or `REVISION` in the log, no receipt of the attempt, an expired artifact, an archive that does not hash to its digest, or an `--out` path that already exists. `--pr` is optional and only checks that the pull request is at that head.

The required run defaults to Core's `.github/workflows/org-ci.yml`, job `Analyze (central Core)`, step `Run repository verification contract`. These are the ruleset's required check. Override them with `--ci-workflow-repository`, `--ci-workflow-path`, `--ci-job` and `--ci-step`. `--ci-workflow-blob` additionally pins the definition blob.

| `ci_verification.status` | When |
| --- | --- |
| `satisfied` | **Subject.** `run.head_sha` and `head_commit.tree_id` are HEAD's commit and tree. A push run tested HEAD. A pull-request run tested a merge whose parents are exactly `[current main, HEAD]` and whose tree is git's merge of the two. **Workflow.** The run path and the definition's repository and path are the required ones. The workflow commit is the log's `CORE_SHA` and is on its repository's main; for a workflow in this repository it is HEAD, and the blob is HEAD's own. **Scope.** Exactly one required job completed. Its required step ran. Core's log reports `PASS (required; …; setup + validate + check + test)`, with no scoped or skipped test phase (Core's `pr-test-scope: base …; record only` line records how the scope base was proven and is not a scope). Or it reports `setup + validate + check`, and says Core left the test phase to its nightly for this run's event (see Test phase left to the nightly). **Coordinates.** Every job and the log carry the run's id, attempt and head. The run, the job and the step all concluded `success`. |
| `not_satisfied` | Another, unrelated or superseded revision or tree, a stale merge base, another repository or workflow (path, blob or commit), a workflow commit off main, or a narrower test scope. |
| `failed` | The run, the job or the step concluded `failure`, `timed_out` or `startup_failure`. |
| `unresolved` | No evidence, incomplete or incoherent records, an expired log, a run or job still in progress, a cancelled run, a missing job or step, a skipped step (partial scope), a missing ancestry or merge record, or a pull-request or merge-group log with no `REVISION` line, or with any `REVISION` line other than the merge record (Core echoes it once per env block; equal echoes are one claim). |

**Test phase left to the nightly.** Since 2026-12-21 Core runs no test phase on a pull request, merge group or push; its nightly runs `make test` (l9-ci-core `docs/test-phase-nightly.md`). `test` may be absent only when Core's own log carries `TEST-NIGHTLY: no test phase on <event>; the nightly full suite runs it` for the run's event. `test_scope.test_phase` is then `nightly`, the obligation and its receipt claim `setup`, `validate` and `check` only, and `executed_scope` is the `repo-validate` recipe. The starter suite (`make test`) is not attested before the merge. The admission suite is judged as strictly as before: it runs in `validate`, and only Core's receipt satisfies it. The receipt must record `selected_suite.action` `nightly` exactly when the log does. Such a receipt never reads `pass`: its verdict is `incomplete` and `tests_passed` is `unknown`, because the test phase did not run. That is accepted only when `tests_passed` is the single open obligation; the suite's own phase is still judged from its status, counts and completeness.

**Executed scope.** A satisfied run attests only what it executed. `ci_verification.binding.executed_scope` (also in the receipt's `governing_coordinates` and `claim`) names it: for Core, the commands of the candidate's `Repo.mk` `repo-test` recipe that `make test` runs, or of its `repo-validate` recipe when Core left the test phase to its nightly (see above); for an in-repository workflow, the commands of the required step's `run:` text. Comments are stripped, each command is split into words (`argv`), and `scripts` lists the repository scripts a command invokes. In this repository `repo-test` is `bash ops/validate-starters.sh`, the starter suite. It is recipe text, not a trace: a command under a shell condition is named whether or not the run reached it, and the receipt's `claim` says the run passed, not that each named command ran. Each suite in `CI_SUITES` that exists in the candidate (the l9-projection-admission tests) has its own obligation in `ci_suite_obligations`. `executed_scope` is a description only. A suite ran and completed only when a structured result artifact proves it. The artifact must be an Actions artifact of the bound run: its `workflow_run.id`, `head_sha` and `repository_id` are the run's, it was created inside the attempt's `run_started_at`..`updated_at` window, it is not expired, and its archive bytes hash to its `digest`. Every report in it must be consistent with itself. For JUnit-XML, each `<testsuite>` declares `tests`, `failures`, `errors` and `skipped` equal to what its testcases show. For pytest-json, `summary.total` and every outcome count equal its tests, and `summary.deselected` equals its deselected collected items. A malformed, truncated or self-contradicting report is rejected, and so is an archive whose members cannot be read: corrupt, encrypted, or compressed with an unsupported method. Reading an archive (open, list, read, decompress) is one boundary: any exception from it rejects the artifact with its type and message, and nothing escapes as a traceback. A rejected or defective piece of the bound run's evidence is kept as evidence, never dropped. An artifact of the bound run rejected for anything but its binding (expired, digest, unreadable), or a defective report in an accepted artifact, leaves the whole suite `unresolved`, whatever the other reports say. An artifact of another run, head, repository or attempt is not the bound run's evidence: it neither satisfies the suite nor taints it. Failures or errors under the suite are `not_satisfied`. So is a report with testcases under the suite that declares a failure or error (`failures`, `errors`, summary `failed` or `error`), even when its testcases show none. A collector that did not pass, or a failure the bound log shows, is also `not_satisfied`. No test under the suite (none reported, zero tests, or only reports of another suite) is `unresolved`, `not executed in any CI`, followed by any rejection reason. Satisfied binds to the complete collected set, so it needs a collection reference: a pytest-json report with `collectors`. JUnit, or pytest-json without collectors, leaves the suite `unresolved`, because partial execution cannot be ruled out. Against that reference the result is `unresolved` in each of these cases: any collected item or the summary is deselected (`-k`, `-m`, `--deselect`); a selected item did not run (partial); a test ran that was not collected; a `test_*.py` module the candidate holds under the suite was not collected; the exit code is not 0; or any test did not pass (a skip included). Every account must agree node for node: two reports, or a report and the bound log's per-test lines, that disagree on tests or outcomes are `unresolved` (contradictory). **Interim rule (A35), fail closed: no result report alone satisfies a full suite.** Evidence that clears every check above is still `unresolved`, and its first reason is `collection completeness unverified: no trusted test-id universe outside the result report (pending Core#447)` (`CI_COLLECTION_UNVERIFIED`). The collected set those checks compare against is the report's own, so a run that collected only the passing function of every module (all modules present, every test passed, none deselected, exit 0) would otherwise pass while omitting every failing test. Completeness needs a test-id universe from outside the report. Core#447 is to supply one; this script does not collect tests, infer the universe from the report or glob test functions. **Core receipt consumer (A35a, A42), implemented and qualified on recorded real receipts.** Core#449 (merged at `2ec625781a3f652cca2770526b1c68a772b79d04`, closing Core#447) defines the Core Analyze receipt v3 (`l9.core-analyze-receipt/v3`), and Core#521 (merged at `6581cdad`) its successor v4 (`l9.core-analyze-receipt/v4`, Core `.l9/core-analyze-receipt.schema.json`), which Core now emits. A receipt is read under the version it names; v3 receipts of earlier runs stay readable. An artifact of the bound run named `l9-core-analyze-receipt-<run_id>-<attempt>-<matrix_id>` is read by `core_receipt_verdict`, and it is the only evidence that can satisfy a suite. The receipt is first checked against Core's schema for every field this script reads (required keys, types, non-negative integer counts, 64-hex digests); a missing or mistyped field is `unresolved`, never read as zero or skipped. It must then name the bound run, attempt, event, repository, tested revision, Core commit, workflow path and blob (and the base for a merge), and every attachment must match its sha256 and byte size. The schema check also covers the enumerated values and required members: each phase status is one of `pass`, `fail`, `not_run`, `unknown`; `selected_suite.action` is one of Core's actions (`full`, `scoped`, `none`, `nightly`, `not_run`, `unknown`); `errors` is a list of strings; `raw_report` holds exactly `phases`, `test_scope` and `expected_tests`. All five obligations must be satisfied, `verdict.result` must be `pass`, `verdict.job_status` must be `success` (`failure` is `not_satisfied`), and `completeness` must record a whole full run against declared roots with nothing missing, uncovered or partial: `complete` true with status `complete` in v3, or status `unscoped` in v4 (v4's full-run status). v4's `complete_scoped` is complete only against its own scoped or empty selection, so it never attests the full suite; `omitted`, `incomplete` and `unknown` never do. The measured phase (`completeness.phase`) must appear exactly once, with its measuring report attached. As in Core's `tests_passed`, both the measured phase and the final phase must have status `pass`; `fail` in either is `not_satisfied`. Core's scope binds only the final phase, because an earlier phase always runs whole. A measured final phase must therefore have `selected_suite.action` `full`, while an earlier measured phase (such as `validate`) may sit beside a scoped final phase. The measured counts must be known, with failed, errored, skipped and deselected exactly 0. The receipt must not contradict itself: collected = expected - missing; the phase collected at least as many items as completeness counts expected tests (items may exceed identities, for example parametrized tests); executed = passed; passed is at least collected; and expected equals the attached expected set's size. A result report or bound-log account that contradicts another account of the suite (`(contradictory)`) keeps the suite `unresolved` even beside an accepted receipt. An absent or merely incomplete legacy report does not. Finally the suite must lie inside the attached `l9.analyze-expected-tests/v1` set for the tested revision. Only `complete=true` qualifies; `false` and `unknown` stay `unresolved`. A failed run is `not_satisfied`. Two receipts for one attempt are `unresolved`. **Qualified (A42, FND-L2c):** `tests/recorded_core_receipts/` holds real receipt artifacts of this repository, byte-exact with the REST records that bind each (run attempt, tested merge and its parents, Core's `org-ci.yml` at the receipt's `core_sha`, the tested tree's test modules). The v4 full-run receipt of run 48645474775 (`complete` true, `unscoped`, 129 expected = collected) satisfies the suite and failed first against the v3-only consumer; the v3 receipt of run 48441125672 still satisfies it; the recorded counterexamples (v4 `unknown`, run 48661037560; v3 `incomplete`/false, run 48390279562; v3 `unknown`, run 48376649651) stay `unresolved`. The tests that construct receipts follow Core's v4 schema. Failures and errors stay `not_satisfied` and defects stay `unresolved`, as above. Log text is forgeable (`echo` prints pytest's lines as well as pytest does) and shell text proves nothing ran, so `log_evidence` and `executed_scope` only describe the run or narrow it: a failure the bound log shows under the suite makes it `not_satisfied`. Today's CI uploads no such artifact (Core run 47999410778 emitted none), and even an artifact could not yet satisfy it (interim rule above), so on this repository the suite obligation is honestly `unresolved`; producing the artifact belongs to the CI-scope lane, not this script. An unresolved suite obligation is named in `unresolved_obligations` (`ci_suite:<name>`) and keeps the verdict at `REGISTERED`.

Anything but `satisfied` keeps the verdict at `REGISTERED`. When the `--require` rung is not reached and the obligation is `unresolved`, the exit code is 2 and `unresolved_obligations` names it. Pre-merge readiness needs only the candidate head's own pull-request run; no post-merge run is required. The outcome is also emitted as an `l9.receipt/validation@1` record (`ci_verification.receipt`). An unreadable evidence file is UNRESOLVED (exit 2).

## Judgment rules

- **The subject is computed, not remembered.** Admitting a release admits its whole approved tree. An identity that changed since the admitted base and is missing from the subject fails closure. Every new or changed identity must be named.
- **A redefinition is declared or it is refused.** A changed invariant, term, contract, source-registry entry, source class, schema or compiler artifact needs a `revisions` entry. Admitted profiles never change in place: register `@N+1` (PROJECTION-013).
- **A candidate release is still checked.** SC-008 validates the highest directory whether or not it is admitted. If another candidate release is open, ask the owner whether to fold into it or follow it. The sequence gate allows only that open candidate to change.
- **UNKNOWN is not PASS.** An undefined forbidden category, a `rules` entry, an `output` key other than `schema`, or `required_provenance` cannot be evaluated by compiler 0.10.0. Registration lists these under `unresolvable_declarations`, and downstream stays non-PASS. Prove the declared facts independently, then let the owner choose to drop the declaration or implement the criterion. Deleting a declaration to get green is forbidden.
- **A gate PASS is evidence, never a decision.** Write `Accepted` only when quoting a real owner decision for the exact subject. Record that decision's reference, the approved tree and the subject in the ADR.
- **Evidence goes stale when the subject changes.** Rerun discovery and the gate after any edit to a covered file. Rerun the producer after any wording, profile or base change.

## Failure handling

State the exact gap from the report: its file, its id and the rung it blocks. Fix the narrowest cause. Never weaken a validator check, edit a historical release, or hand-edit a digest you did not recompute. When owner authority is missing, stop at `RELEASED_CANDIDATE` and say who must decide what.

## Resources

- `references/subject-closure.md`: discovery, the closure report and subject schemas, the dependency graph, and the scope rules.
- `references/registration-surfaces.md`: type-specific registration policy, entry shapes, the digest cascade and the successor release record.
- `references/admission-lifecycle.md`: authority, rungs, the ADR-025 precedent, the admission evidence schema, and what an agent must never do.
- `references/downstream-confirmation.md`: the producer run, independent verification, replay, negative controls, consumers and wording.
- `scripts/`: the deterministic, read-only tools above, and `deliver_evidence.py`, the one tool that writes to GitHub (the evidence pull request, nothing else). `scripts/legacy/` holds the frozen pre-cutover grammar. `scripts/admission_errors.py` holds the shared error types.
- `tests/`: synthetic rung, closure, evidence and adversarial tests, plus real-repository integration tests. Run them with `python3 -m unittest discover -s .claude/skills/l9-projection-admission/tests`.
