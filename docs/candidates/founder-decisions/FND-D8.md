# FND-D8 — Founder decision packet: Quantum-L9/.github#371

Campaign `foundation-12-10`, lane FND-L6 (step 2). Facts and instruction lines only. This
packet decides nothing and recommends nothing; the decision is the Founder's.

## Subject

| Field | Value |
|---|---|
| Pull request | Quantum-L9/.github#371 |
| Title | REQUIRES FOUNDER DECISION (FND-D8): admission-correction capability + ADR-047 status-line correction (supersedes #370) |
| Head branch | `claude/fnd-l5-admission-correction-v2` |
| Head SHA | `52244386efdd93f2456bcd33a25f4beb6d3bcee4` |
| Base | `main` @ `8dfbd788cd76d92ee2861ddd891815f8237baaea` (equals the merge base) |
| `mergeable_state` | `clean` (`mergeable: true`), read 2026-12-11 |
| Review threads | 1 thread, resolved |

## Checks at `52244386efdd93f2456bcd33a25f4beb6d3bcee4`

Required by the `main` ruleset (`required_status_checks`): `Analyze (central Core)` — success.

All check runs at that head: 25 success, 2 skipped, 0 failure, 0 cancelled.

| Check | Conclusion |
|---|---|
| Analyze (central Core) (required) | success |
| CodeQL (2), Analyze (python) (2), Analyze (javascript-typescript) (2), Analyze (actions) | success |
| Biome, actionlint (2), pip-audit, npm-audit, gitleaks, sha-pins, no-bytecode | success |
| check (PR gates, 2 runs) | success |
| body / body (2 runs) | success |
| body / gates (2 runs) | skipped (`gates: false` in `pr-files.yml`) |
| ops/test-register-org-repository.py, ops/test-register-birth.py, ops/test-admit-profiles.py | success |
| semgrep-cloud-platform/scan, GitGuardian Security Checks | success |

`body / body` in run 48763280482 was `cancelled` at first: two `pull_request` events at
2026-12-11T10:24:09Z started two `PR files touched` runs in the same
`pr-body-<repo>-<pr>` concurrency group (`cancel-in-progress: true`), and the older run's job
was cancelled while the other (run 48763280692) succeeded. FND-L6 re-ran the cancelled job
(`rerun-failed-jobs`); it completed `success` (job 150265752183). No code changed.

## Regression guard (master audit M-ASN-FND-04)

`RealHistoryCriterionIII.test_only_the_never_admitted_identity_is_reclassified`, from
`.claude/skills/l9-projection-admission/tests`:

| Tree | Result |
|---|---|
| `main` @ `8dfbd788` | FAIL — `predecessor v3.56.0: its decision record binds no approved semantics/ tree` (4 entries) |
| #371 @ `52244386` | OK (1 test, 93.5 s) |
| #371 @ `52244386`, whole suite (`unittest discover`) | OK — 607 tests, 1 skipped, 1189.5 s |

Run posted on #371: comment 7633715589.

### Which part of #371 clears which refusal (CTO directive, master M-ST-FND-10)

Reproduced with `_predecessor_subject` and `_unadmitted_in_predecessor` from
`verify_admission_evidence.py`, using the verifier code as it was at `8dfbd788` (the session clone at
`8dfbd788`), against tree `8dfbd788` and against `main` `34616cf4`:

| Predecessor | At `8dfbd788` (code and tree) | Cleared at `52244386` by |
|---|---|---|
| v3.56.0 | refused: `predecessor v3.56.0: its decision record binds no approved semantics/ tree` (all 4 of the test's gaps name it) | Three parts, all from commit `0726a75` ("governed admission correction; correct ADR-047; real-history test reads HEAD") and hardened in `d82197c`, `7392c66`, `2d5d81b`, `b616104`, `91523f5`, `333ec55`: (1) the ADR-047 bytes, where the status-line sentence "The candidate is …#358…" moves to its own paragraph and an `## Admission correction` table is appended; (2) the verifier rule `_admission_correction` (`.claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py` lines 1082–1235 at `52244386`, called from `release_admission` at line 1267), which reads the admission commit's ADR, accepts the corrected bytes only when the correction table, the owner's quoted ADMIT-SUBJECT block and the residual allow-grammar (`_residual_grammar_gaps`, `_correction_shape_gaps`, `_pin_gaps`, `_admitted_denial_gaps`) hold, and lets the accepting status line bind the approved tree; (3) the v3.56.0 `HASHES.sha256` entry for ADR-047. With the 8dfbd788 verifier code, `origin/main` at `34616cf4` (which carries the corrected ADR) still refuses v3.56.0, so the ADR bytes alone do not clear it: the verifier rule is required. |
| v3.47.0 | **Not refused.** `_predecessor_subject(…, "v3.47.0")` returns `refusal=None` at `8dfbd788`, with the 8dfbd788 code and with the #371 code, and at `34616cf4`. | Nothing in #371 clears a v3.47.0 refusal, because none was observed. The directive's description (v3.47.0 `HASHES.sha256` lists `./docs/adr/README.md`, absent at approved tree `c2780e75`) was not reproduced locally. Whether CI's checkout sees it differently is UNKNOWN. |

The test change, `RealHistoryCriterionIII` reading `HEAD` instead of `origin/main`
(`.claude/skills/l9-projection-admission/tests/test_admission_evidence.py`, 4 lines in
`0726a75`), clears no refusal. It makes the test read the tree under test. In a
`pull_request` run `origin/main` is the base without the change, so with `origin/main`
#371's own CI could not have shown the correction passing. On `main` after the merge,
`HEAD` and `origin/main` are the same commit.

Tests that fail at `8dfbd788` and pass at `52244386`:

| Refusal | Test | At `8dfbd788` | At `52244386` |
|---|---|---|---|
| v3.56.0 | `test_admission_evidence.RealHistoryCriterionIII.test_only_the_never_admitted_identity_is_reclassified` | FAIL (4 gaps, all v3.56.0) | OK |
| v3.56.0 correction rule | `test_admission_correction` (new in `0726a75`; absent at `8dfbd788`) | absent | OK, within the 607-test run |
| v3.47.0 | none: no refusal at either tree | — | — |

## What merging changes

In admitted history (release records and decision records):

| Path | Change |
|---|---|
| `docs/adr/ADR-047-autonomy-activation-successors-technical-coordination-v2-and-operating-plane-v3.md` | Status line: the sentence "The candidate is Quantum-L9/.github#358, head `5bf26f00…`." moves to its own paragraph below the owner's quoted decision; an `## Admission correction` table is appended. The quoted `ADMIT-SUBJECT` block, subject table and definitions are unchanged. sha256 `1186cb16…049644` → `393a2893…11e10e`. |
| `docs/semantic-foundation/v3.56.0/HASHES.sha256` | The one ADR-047 entry: `1186cb163f53918affb80ac8afe818b871c3cb4b80f478c6716ea3c981049644` → `393a289374b38ca6fc45f98dc0cfbed23ff75032637c2ccaf7c0c9ddab11e10e`. No other entry changes. |

Unchanged: the v3.56.0 admission commit (`8dfbd788cd76d92ee2861ddd891815f8237baaea`), the
admitted subject (`ADMIT-SUBJECT v3.56.0 8c8de16a2547f3cb7df86d148dd919ae66d487c7
sha256:a7a15350aa62bc975ba70bd06bd5fe3fac909fbf8ea4c7a55aba3784f848c963`), every `semantics/`
file, and every other release record.

Outside admitted history, the same merge adds the admission-correction capability to the
projection-admission skill: `.claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py`
(+606 lines), `.claude/skills/l9-projection-admission/tests/test_admission_correction.py` (new),
and `.claude/skills/l9-projection-admission/tests/test_admission_evidence.py` (6 lines).

## Instruction lines

Merge queue: the `merge-que` ruleset (id 29021788, rules `pull_request` and `merge_queue`) has
`enforcement: disabled`, so a queue merge is not possible today. Lane FND-L8 owns that
reconciliation; the operator decides how to merge.

Queue form (only once ruleset 29021788 is enforced):

```text
merge Quantum-L9/.github#371 at head 52244386efdd93f2456bcd33a25f4beb6d3bcee4 through the merge queue
```

Direct form (chat instruction):

```text
merge Quantum-L9/.github#371 at head 52244386efdd93f2456bcd33a25f4beb6d3bcee4
```

GitHub record form (comment on #371):

```text
authorize merge Quantum-L9/.github#371@52244386efdd93f2456bcd33a25f4beb6d3bcee4
```

Either line binds this exact head. A new commit on #371 voids it and needs a new packet.

## Outcome

The operator merged #371 at `52244386efdd93f2456bcd33a25f4beb6d3bcee4` (merge commit
`4eeb77b495275a23811c87ae4516b49f2cb5f237`, 2026-12-11T20:19:50Z). At `main` `34616cf4`,
`verify_admission_evidence.py --release v3.56.0` reports `status: pass`, no gaps.
