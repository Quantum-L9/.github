# Foundation verification latency: measurement record

This folder is the measurement record for the admission-latency change on
`agent/cursor/fnd-verify-latency`, published as
https://github.com/Quantum-L9/.github/pull/412.

The raw logs and attribution files live under `profile/`. They were collected
in the mutation worktree while the change was built. They are the basis for
the reuse change, and they remain the record of what those runs found.

## What was done

Foundation required check `Analyze (central Core)` spent most of its time in
the projection-admission suite inside `make validate` when `GITHUB_ACTIONS`
is true. Measurement showed that cost was repeated deterministic work:
identical committed `git show` and `git cat-file` reads, repeated successor
evaluation of the same resolved inputs, repeated live GitHub GET bodies, and
repeated legacy and pin-file reads.

The change reuses that identical work at the admission owner:

- committed blob bytes and committed directory listings are reused for the
  same resolved repository, commit, and path
- committed reads try `git show` first, and still treat a missing path as
  absent
- identical committed evaluations reuse an ADMITTED or NOT_ADMITTED verdict
  on the same reader, keyed with the evidence fingerprint
- one live GitHub reader is reused per checkout
- identical legacy evidence bytes and digest-checked pin-file bytes are reused

Working-copy reads stay live. REFUSED and unresolved results are not reused.
Callers receive copies of cached verdicts. Negative controls still fail closed.
The released-successors job was left in place.

Changed source paths:

- `.claude/skills/l9-projection-admission/scripts/admission_runtime.py`
- `.claude/skills/l9-projection-admission/scripts/check_admission_closure.py`
- `.claude/skills/l9-projection-admission/tests/runtime/test_admission_runtime.py`

## Why

The attributed main suite ran 716 tests in 5411.972s. `git show` took
1789.724s and `git cat-file` took 1944.763s, about 69% of that attributed
wall. One `v3.60.0` evaluation made 2684 `git show` calls, of which 1846
were repeats, and 2676 `git cat-file` calls, of which 1848 were repeats.
The identical second `v3.60.0` call took 134.822s and repeated the same
counts. Cross-call `evaluate_release` repeats were not the dominant suite
cost: 210 calls, with 26 extra repeats of the same key.

The hottest baseline tests were
`RealHistoryCriterionIII.test_only_the_never_admitted_identity_is_reclassified`
at 1082.270s, `RealTree.test_every_release_record_resolves` at 428.898s, and
the t6 legacy-history witness at 204.191s.

## Local measurements

| Sample | Result |
|---|---|
| Local `make validate` on detached main, without `GITHUB_ACTIONS` | 29.15s. This is not Analyze time. |
| Unprofiled suite on main `a30491e` | 716 tests in 8686.104s, OK, skipped=1 |
| Attributed suite on main `a30491e` | 716 tests in 5411.972s, OK, skipped=1 |
| Current main `56e0bb2` after PR 407 | 760 tests in 4233.556s, OK, skipped=1 |
| Candidate after first committed-evaluation reuse | 723 tests in 4145.028s, OK, skipped=1 |
| Candidate after committed-blob reuse | 724 tests in 1376.374s, OK, skipped=1 |
| Candidate after legacy reuse | 725 tests in 1295.341s, OK, skipped=1 |
| Candidate after show-first reads | 727 tests in 948.561s, OK, skipped=1 |
| Candidate after merge onto current main | 771 tests in 961.758s, OK, skipped=1 |
| Merged candidate `GITHUB_ACTIONS=true make validate` | 963.90s wall, suite 771 tests in 935.579s, OK, skipped=1 |

Local suite time after the merge is about 77.3% below the 4233.556s
current-main baseline. Local successful verification remains above 300s.

On the candidate, the first `v3.60.0` call was ADMITTED in 78.527s. The
identical second call took 0.026s and did not repeat the git shows.

## Hosted measurements

| Sample | Result |
|---|---|
| PR 412 `Analyze (central Core)`, run `49126473993`, job `151119294455`, head `53cd6c4` | SUCCESS. Job wall 715s. Verification 694.934s. 774 tests in 634.569s, OK. Test phase 5.5s of 37s. |
| PR 407 Analyze, job `150913973317` | SUCCESS. Job wall 1116s. Verification 1093.142s. 763 tests in 1018.746s. |
| Main-push standalone suite after PR 407, job `150919224632` | 760 tests in 1123.594s, OK, skipped=1 |
| Standalone baseline run `49059038365`, job `150905996221` | 760 tests in 1144.934s, OK, skipped=1 |
| PR 412 `released-successors`, job `151119294292` | SUCCESS. Job 41s. Evaluation step 34s. v3.57.0 through v3.60.0 ADMITTED. |

The hosted comparison with PR 407 is observational, because that run was a
different head. Local timings explain the cause. They are not a substitute
for the hosted sample.

## Still open

- Hosted Analyze on PR 412 took 715s, and verification took 694.934s. Both
  remain above the 300s target and above the 180s aim.
- The Core-hosted admission suite on that run took 634.569s, above the
  five-minute suite target and the three-minute stretch target.
- The standalone `admission-suite` job is skipped on a default-base pull
  request, because that suite already runs inside Analyze. A hosted
  standalone after-measurement for this head is therefore still unavailable
  until a push to main or a pull request whose base is not `main`.
- Only one successful hosted candidate observation exists for head
  `53cd6c4`. A second comparable candidate sample was not collected.
- Git, REST, and process counts are not printed in the hosted logs. The
  local counters in `profile/` are the available evidence for those counts.
- PR 412 is open. Merge remains an operator decision. This record does not
  merge Foundation, and it does not change Core.

## Files

- `profile/*.log` and `profile/*.json`: local suite, attribution, targeted
  test, and validation measurements
- `profile/hosted/`: hosted job metadata and logs for the baseline and for
  PR 412
- `profile/profile_admission_suite.py` and
  `profile/attribute_admission_suite.py`: the temporary profilers used for
  the local attribution runs

Process id files and the empty aborted `baseline-main.log` were left out.
The aborted profiled baselines, successor probes, and runtime-module run
did not finish, so they are not measurement samples.
