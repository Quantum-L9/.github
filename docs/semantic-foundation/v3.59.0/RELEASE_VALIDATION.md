# Release Validation v3.59.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `88fa4077` plus this candidate, against the admitted v3.56.0 (ADR-047, admission commit `8dfbd788`), by lane FND-L6. `discover_admission_subject.py` reports status `pass` and no gaps. The discovered subject is this release's own items plus the unadmitted v3.57.0 items (`product_authored_source`, `l9.source/artifact-model@1`, `l9.source/ir-catalog@1`, `fixture_ir_v2.schema.yaml`). It contains no revisions, so nothing needs a `revisions` declaration. PROJECTION-014's break is declared in the profile itself.

Re-cut by lane FND-L6 onto the v3.58.0 final approval packet (Quantum-L9/.github#394 `45b8edb`, which carries #391, #385 and #384), with #390 `2f895570` merged in, no rebase. Measured with the FND-L7 admission runtime (Quantum-L9/.github#383 `014be85e`) on a simulated predecessor `main`: `main` `88fa4077` with #383, #391 and #385 merged, then #394 and this candidate (candidate tree `b48f67cf`).
### Subject: autonomy@1 + technical-coordination@3
- projection_profiles `l9.projection/autonomy@1` and `l9.projection/technical-coordination@3`; composition_profiles `l9.compose/autonomy@1` and `l9.compose/technical-coordination@3`; schemas `autonomy_projection.schema.yaml`, `autonomy_composition.schema.yaml`, `technical_coordination_v3_projection.schema.yaml` and `technical_coordination_v3_composition.schema.yaml`.
- **Subject digest:** `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759` (21 registration records).
- **Compiler pipeline** (l9-semantic-compiler-engine `0f3e789fc55a27614cf43920f2b20bb0a689e835`, executable digest `sha256:f376df2c23440597cf669c865e18cac245b9bd96d32cccac1b4f59c302342a9c`, the sha256 of `git archive <rev> src`, in an isolated venv):
  - G1 `tools/build_schema_grammar_candidate.py grammars` at authority `6a127ead`: 2 and 5 grammars, 0 inexpressible, committed as `bbd98a9d`.
  - G2 `… catalog`: 2 and 5 bindings, committed as `94b3c70d`.
  - S `… request` then `l9-semantic-compiler schema-synthesize`: both exit 0.
  - R `registered_schema_documents()` gives candidate digests:

    | Schema | Candidate digest |
    | --- | --- |
    | autonomy projection | `sha256:aded85ff7f6ee46feb9ae649d7ed69a5b10471dc5774a9d8f7bbda36c8fdfe0a` |
    | autonomy composition | `sha256:3cb8dae5c9e1f06f5b3b3d9ff52131067ff4874bffede7373d9b9191c44bd023` |
    | TC@3 projection | `sha256:953b0e581fd5f01b9cc19415f47860d887377e575bfff04e03fff713dc59d0a9` |
    | TC@3 composition | `sha256:26f0997a3a324f9b1fd64354a4759fd0d3bf6d0e0ac0aa7cdb9340a205509d8d` |

  - Against `@2`, the rendered TC@3 projection schema differs only in its ids and refs, the removed `bounded_autonomy` descriptor, and `derivation.candidate_digest`.
- **Negative controls** (`docs/candidates/autonomy-profile-split/tools/negative_controls.py`, run with the compiler's `project_profile()` at the schemas commit `19c62cb9`, including registered payload-schema validation), all PASS:
  - tc@3 selects no `L9-AUTONOMY` id and not `bounded_autonomy`.
  - autonomy@1 selects all three `L9-AUTONOMY` ids and `bounded_autonomy`.
  - tc@3 and autonomy@1 are disjoint.
  - tc@3 ∪ autonomy@1 = tc@2 exactly. Counts:

    | Profile | Selected records | Leaf nodes |
    | --- | --- | --- |
    | tc@2 | 58 | 210 |
    | tc@3 | 54 | 195 |
    | autonomy@1 | 4 | 15 |
    | union of tc@3 and autonomy@1 | — | 210 (missing 0, extra 0) |
### Release placement and order
- The release-sequence gate (`check_admission_closure.py` `release_sequence`) allows one new directory above every release on `main`. On `main` the highest release is the open candidate v3.57.0.
- Admission order (CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal; supersedes the M-ANS-FND-205 position of this candidate): v3.57.0 → v3.57.1 (Quantum-L9/.github#385) → v3.58.0 (Quantum-L9/.github#384, packet #394) → this candidate (v3.59.0) → gar@2 + strategic-planner@2 (Quantum-L9/.github#393, v3.60.0, with Quantum-L9/.github#389). In the reverse order v3.60.0 is refused: its tree lacks this candidate's `autonomy@1` and `technical-coordination@3` profiles, and additive admission cannot remove an admitted identity. The rehearsed trees contain no G8 change. The directory number `v3.59.0` is provisional. When the predecessors land, this candidate takes the next free version above the base it lands on (precedent `docs/candidates/req-sem-v1/SUCCESSOR.md` item 7). Its HASHES and digests are then re-measured by merging that base in, never by rebasing. A digest is valid only at the base it was measured on.
- When a predecessor lands, `main` is merged into this branch, never rebased. The inventory (`MANIFEST.md`, `HASHES.sha256`) is then re-cut, and the subject and closure are re-measured.
- The subject's own records are not files those predecessors touch. Its digest changes only if one of them changes a record of this subject.
- Nothing is folded into another subject, and there is no partial admission.
### Release subject
- **Over v3.58.0 (admission order v3.57.0, v3.57.1, v3.58.0, v3.59.0):** this subject alone, 21 records, `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759`, measured from v3.58.0's stacked tree `cc9297f3`. This is the subject the runtime derives once v3.58.0 is admitted on `main`.
- **Over the admitted v3.56.0 (today's `main`):** the runtime's `derive_subject` on the simulated `main` resolves predecessor v3.56.0 (none of v3.57.0, v3.57.1 or v3.58.0 is admitted there) and derives, with no refusal, 32 records, `sha256:8ceec159c17f9c19f677570ebced0c28b5595e0c82435e15af57e0920b4cca63`: this subject plus v3.58.0's 11-record cumulative. It replaces the 27-record `sha256:62e3bcfd…` measured on `main` alone.
- **Approved semantic tree (candidate):** `semantics/` tree `b48f67cf0998e10ce13d52e355c9774d54360db3`, v3.58.0's tree `cc9297f3` plus this subject (on #390's own branch, `main` plus this candidate, the tree is `6d761bc1`). The release-cut commit changes no `semantics/` file after it.
- **At the admission position** (re-derived by lane FND-L6 with the FND-L7 admission runtime's machinery, Quantum-L9/.github#383 `014be85e`, on a stacked base: `main` `88fa4077` + #383 + #391 `717585d3` + #385 `69a6e02d` + #394 `45b8edb` (which carries #384), then this branch `1515f6fe`): approved `semantics/` tree `b48f67cf0998e10ce13d52e355c9774d54360db3`; this subject measured from v3.58.0's stacked tree `cc9297f3` is discovery `pass`, registration `pass`, no gaps, 21 records, `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759`, equal to the digest above. Both values are re-measured at landing.
- All digests are the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(Registration(...).records)`, registration `pass`, no gaps), the method ADR-046 used.
### Re-measure after v3.58.0 landed
`main` `c4037484` (v3.58.0 admitted, Quantum-L9/.github#394) merged into this branch, no rebase. The admission runtime on that `main` resolves the admitted predecessor v3.58.0 (admission commit `c4037484`, subject commit `f6de3edd`) and derives this release's subject at the merged head: `semantics/` tree `b48f67cf0998e10ce13d52e355c9774d54360db3`, `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759`, no refusal, equal to the owner's ADMIT-SUBJECT line (issue comment 7651916740). The merge changed no `semantics/` file; `HASHES.sha256` was regenerated for ADR-048 and ADR-050 as merged on `main` and ADR-051's predecessor rows.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `check_admission_closure.py --require downstream`: the pull request states the verdict at the release-cut head. Downstream needs admission. `ci_verification` needs Core's required run bound to the head. `ci_suite:l9-projection-admission` stays unresolved on this repository until Core supplies a trusted test-id universe (skill interim rule A35).
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure (`sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`). Prior release directories are byte-identical. The inventory counts **49** ADR records: ADR-047 (Accepted, v3.56.0) and the Proposed ADR-048 (v3.57.0) and ADR-050 (v3.58.0); this re-cut adds no ADR. It was regenerated by the re-cut onto #394: the v3.57.1 ledger entries, v3.58.0's schema, the ADR-048 and ADR-050 entries, and this release's own three records changed. It was regenerated again by the final approval packet to add `docs/adr/ADR-051-…md` (this candidate's decision record, Proposed); that run added the ADR-051 entry and changed this release's own three records, nothing else. The inventory then counts **50** ADR records. It was regenerated again when #394 re-stacked on v3.57.1's packet (Quantum-L9/.github#396) and this packet merged #394's re-stacked head `f6de3edd` (CTO directive FND-L6 04:22Z, overlap option iii): that run added the `docs/adr/ADR-049-…md` entry, the ADR index's ADR-049 and ADR-050 lines carried from #394, the ADR-050 text change, and changed this release's own three records. The inventory now counts **51** ADR records. The ADR index's ADR-051 line is added by this packet's stacked child pull request ("ADR-051 index line (v3.59.0)", CTO ruling FND-L6 05:21Z, ADR-0052 route), which merges immediately after this one and re-cuts this file's index hash.
## Admission state
Not admitted. Ready for the owner's decision, after v3.57.0, v3.57.1 and v3.58.0. The decision record is ADR-051 (Proposed). The owner decided on issue comment 7651916740. The executable decision is the AdmissionDecisionPacket `docs/semantic-foundation/v3.59.0/admission-decision.json` (decision `admit`, `authority_ref` 7651916740), carried by the stacked child Quantum-L9/.github#403 and merged into this branch before this pull request merges; `docs/candidates/founder-decisions/v3.59.0-admission-decision.json` is the earlier draft, which the runtime does not read. Admitting v3.59.0 admits its whole approved tree, including the subjects of the releases that precede it.
