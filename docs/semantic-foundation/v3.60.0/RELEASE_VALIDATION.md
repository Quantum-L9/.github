# Release Validation v3.60.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `88fa4077` plus this candidate, against the admitted v3.56.0 (ADR-047, admission commit `8dfbd788`), by lane FND-L6.

`discover_admission_subject.py` reports status `pass` and no gaps. The discovered subject is `canonical_sources [l9.source/domain-consumer-bindings@1]` plus the unadmitted v3.57.0 items, and it contains no revisions.

Re-cut by lane FND-L6 onto the v3.59.0 stack (Quantum-L9/.github#397 `14cf0c08`, which carries #395, #394, #396, #391, #385, #384 and #390), with #389 `cfd39eeb` and then #393 `63bfa0c3` merged in, no rebase (CTO NEXT WORK FND-L6 06:40Z). Measured with the admission runtime's machinery at Quantum-L9/.github#383 `1b6acb01` (`discover`, `registration`, `digest`) against the real stacked predecessor tree, not a simulation.
### Subject: gar@2 + strategic-planner@2 consumer bindings
- canonical_sources `l9.source/domain-consumer-bindings@1` (`semantics/domain_consumer_bindings.yaml`, two appended successor bindings).
- **Subject digest:** `sha256:5da19b1c6099d473ab2d09fdd28224d8fd205831138797b76f764e75b50c5aeb` (2 registration records).
- **Reproduction:** the records are the documented rebuild of `docs/candidates/founder-decisions/FND-L9-apply.diff`. Running the rebuild on main `88fa4077` gives an output identical to that diff except the `scripts/validate-semantics.py` base blob index.
- **Validator:** RC-034 PASS ("10 domain consumer bindings resolve…; 1 binding(s) blocked for activation and 6 for migration by declared unresolved coordinates"). RC-034-NEG PASS (50 negative cases fail closed), on the stack over Quantum-L9/.github#389 (head `0197414` merged in), whose RC-034 resolution replaces the FND-L9 diff's three RC-034 hunks.
- **Retained selections:** `docs/candidates/founder-decisions/tools/planner_retained.py` reports 14/14 of strategic-planner@2's omitted selections selected by an admitted profile of consumer `strategic-planner` (ADR-046, ADR-030).
### Release placement and order
The release-sequence gate allows one new directory above every release on `main`. The admission order (CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal; supersedes M-ANS-FND-205 for this candidate's position) is v3.57.0 (on `main`), v3.57.1 (#385), v3.58.0 (#384), autonomy@1 + technical-coordination@3 (#390, v3.59.0), then this candidate with #389. In the other order this candidate is refused: "removed from the admitted base; additive admission cannot remove an admitted identity", because its tree lacks #390's `autonomy@1` and `technical-coordination@3` profiles. The rehearsed trees contain no G8 change. The directory number `v3.60.0` is provisional. When the predecessors land, this candidate takes the next free version above its base, and its HASHES and digests are re-measured by merging that base in. The digest is valid only at the base it was measured on.

When a predecessor lands, `main` is merged into this branch, never rebased. The inventory is then re-cut, and the subject and closure are re-measured.
### Release subject
- Cumulative over the admitted v3.56.0 (admission commit `8dfbd788`), measured on this stack: this subject plus the subjects of v3.57.0, v3.57.1, v3.58.0 and v3.59.0. That is 34 records, digest `sha256:daef15beaa175ecd9a4867cebadbbd2a7a0ad7756c0bf540edc3621fa19aa587`.
- **Approved semantic tree (candidate):** `semantics/` tree `586dde579d5e24e3832ceae5f1805df1d5b5710c` on this stack (v3.59.0's tree `b48f67cf` plus #389 plus this candidate). The release-cut commit changes no `semantics/` file. Quantum-L9/.github#393 alone, on #389 without the v3.57.0–v3.59.0 stack, has tree `fea02439`.
- **Subject over v3.59.0, measured on this stack:** predecessor tree `b48f67cf` (#397 `14cf0c08`), discovery `pass`, registration `pass`, no gaps, 2 records, `sha256:5da19b1c6099d473ab2d09fdd28224d8fd205831138797b76f764e75b50c5aeb`. It equals the rehearsed value below.
- **At the admission position** (re-derived by lane FND-L6 with the FND-L7 admission runtime's machinery, Quantum-L9/.github#383 `014be85e`, on a stacked base: `main` `88fa4077` + #383 + #391 `717585d3` + #385 `69a6e02d` + #394 `45b8edb` (carries #384) + #390 `1515f6fe`, then #389 `f669d4f8` and this branch `affc52ac`): approved `semantics/` tree `586dde579d5e24e3832ceae5f1805df1d5b5710c`; this subject measured from v3.59.0's stacked tree `b48f67cf` is discovery `pass`, registration `pass`, no gaps, 2 records, `sha256:5da19b1c6099d473ab2d09fdd28224d8fd205831138797b76f764e75b50c5aeb`, equal to the own-subject digest. Both values are re-measured at landing.
- All digests are the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(Registration(...).records)`, registration `pass`, no gaps).
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `check_admission_closure.py --require released`: the pull request states the verdict. `ci_verification` needs Core's required run bound to the head. `ci_suite:l9-projection-admission` stays unresolved under interim rule A35.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. It was regenerated by the re-cut onto the v3.59.0 stack: the ledger entries of v3.57.1–v3.59.0, ADR-048 to ADR-051 and the ADR index carried from #397, and this release's own three records changed. The inventory counts **51** ADR records; the release cut adds no ADR.
## Admission state
Not admitted. Admission needs the owner's explicit decision for the exact subject and digest above, plus answers to R1 and R2 (`docs/candidates/founder-decisions/FND-L6-gar-planner-admission.md` §3). Admitting v3.60.0 admits its whole approved tree, including the subjects of the releases that precede it.
