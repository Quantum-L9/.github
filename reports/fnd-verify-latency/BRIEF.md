# Foundation verification latency: measurement record

This folder is the measurement record for the admission-latency change on
`agent/cursor/fnd-verify-latency`, published as
https://github.com/Quantum-L9/.github/pull/412.

## Which head each measurement belongs to

The record was first written against #412 head `53cd6c4` (the merge onto
`main` after PR 407). #412 then landed `3bd7ed4`, which replaced the
process-lifetime caches measured at `53cd6c4` with one invocation scope and
changed how committed absence is decided. Measurements below are labelled with
their head. A figure labelled `53cd6c4` or earlier does not describe `3bd7ed4`.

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

The change reuses that identical work at the admission owner. As of
`3bd7ed4`:

- committed blob bytes and committed directory listings are reused for the
  same resolved repository, commit, and path, within one invocation scope
  (`reuse_scope`, opened by `evaluate_release`, `legacy_evidence` and the
  closure CLI `main`); outside a scope nothing is reused. At `53cd6c4` and
  earlier this reuse was process-wide.
- committed reads try `git show` first. Absence is decided by the commit's
  own tree (`ls-tree`); an entry whose object cannot be read is UNRESOLVED and
  is not stored. Defect F-pr412-1 (fixed on the #412 branch in `06b54e9`):
  for an absent path that contains a glob character (`*`, `?`, `[`),
  `git show <commit>:<rel>` without `--` exited 0 with no output, so the
  committed read returned empty bytes instead of absence. The read now ends
  with `--`, and `CommittedReadGlobAbsence` in `test_admission_runtime.py`
  pins it. The timings in this record were taken before that fix; it adds no
  extra git call.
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

### Development heads up to `53cd6c4`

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

Local suite time after the merge was about 77.3% below the 4233.556s
current-main baseline. That 77% figure belongs to `53cd6c4`, whose reuse was
process-wide. It is not reproduced at `3bd7ed4` (see below). Local successful
verification remained above 300s.

On the `53cd6c4` candidate, the first `v3.60.0` call was ADMITTED in 78.527s.
The identical second call took 0.026s and did not repeat the git shows.

### Audit sandbox, #412 head `3bd7ed4`

Collected by the independent audit on a 4-CPU sandbox, in paired runs whose
load was not perfectly matched. The raw logs are not in this folder.

| Sample | Suite time |
|---|---|
| Base (`main`) | 1658.8s |
| #412 at `3bd7ed4` | 1368.3s |
| #414 (head `62b5001`) | 939.8s |
| #412 and #414 merged | 934.8s |

At `3bd7ed4` alone the local suite was about 17% below its paired base, not
77%.

## Hosted measurements

| Sample | Result |
|---|---|
| PR 412 `Analyze (central Core)`, job `151179805249`, head `3bd7ed4` | 781 tests in 1053.9s, OK. About 3% slower than the PR 407 Analyze suite (1018.746s), so the `53cd6c4` hosted gain is not reproduced at `3bd7ed4`. |
| Hosted standalone admission suite, #412 with #414 (head `62b5001`) | About 1002.3s, versus the 1123.594s and 1144.934s standalone baselines below: about 11% to 12% faster. The job id was not recorded in this folder. |
| PR 412 `Analyze (central Core)`, run `49126473993`, job `151119294455`, head `53cd6c4` (superseded) | SUCCESS. Job wall 715s. Verification 694.934s. 774 tests in 634.569s, OK. Test phase 5.5s of 37s. |
| PR 407 Analyze, job `150913973317` | SUCCESS. Job wall 1116s. Verification 1093.142s. 763 tests in 1018.746s. |
| Main-push standalone suite after PR 407, job `150919224632` | 760 tests in 1123.594s, OK, skipped=1 |
| Standalone baseline run `49059038365`, job `150905996221` | 760 tests in 1144.934s, OK, skipped=1 |
| PR 412 `released-successors`, job `151119294292`, head `53cd6c4` | SUCCESS. Job 41s. Evaluation step 34s. v3.57.0 through v3.60.0 ADMITTED. |

The hosted comparison with PR 407 is observational, because that run was a
different head. Local timings explain the cause. They are not a substitute
for the hosted sample.

## Still open

- At #412 head `3bd7ed4`, hosted Analyze ran the suite in 1053.9s (job
  `151179805249`), far above the 300s target and the 180s aim. The 715s job
  wall and 634.569s suite from `53cd6c4` are superseded and were also above
  both targets.
- F-pr412-1 (absent glob-character path read as empty bytes) is fixed on the
  #412 branch (`06b54e9`); see "What was done".
- The standalone `admission-suite` job is skipped on a default-base pull
  request, because that suite already runs inside Analyze. A hosted
  standalone after-measurement for this head is therefore still unavailable
  until a push to main or a pull request whose base is not `main`.
- One hosted Analyze observation exists for each of `53cd6c4` and
  `3bd7ed4`. A second comparable sample per head was not collected.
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
  the local attribution runs. `profile_admission_suite.py` was later fixed
  to count each subprocess once; before the fix it counted one
  `subprocess.run` several times (the `run`/`check_output` wrappers and every
  `Popen.wait`). `profile/attribute-candidate-legacy.json` was produced by the
  pre-fix profiler, so its process `counts` and `times` are inflated and were
  not regenerated. The headline attribution (`attribute-main.json`) came from
  `attribute_admission_suite.py`, which wraps `subprocess.run` only, and is
  unaffected.
- Workstation paths in the logs are redacted to `<local>` and `<local-tmp>`,
  and commit-author emails in hosted run metadata to `<redacted>`.

Process id files and the empty aborted `baseline-main.log` were left out.
The aborted profiled baselines, successor probes, and runtime-module run
did not finish, so they are not measurement samples.
