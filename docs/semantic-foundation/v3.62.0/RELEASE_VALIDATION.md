# Release Validation v3.62.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on Quantum-L9/.github#425 `5b24498c` (v3.61.0 after its remediation cycle 1, with `main` `d039edf3` merged in) merged into this branch, no rebase (CTO routing 2026-12-18; re-cut 2026-12-18 after #425 moved from `43a90e53`), against the admitted v3.60.0 (packet `docs/semantic-foundation/v3.60.0/admission-decision.json`, admission commit `a30491ef`), by lane LAW-IR-ADMIT (campaign cg-drain-12-16).

`discover_admission_subject.py` reports status `pass`, no gaps, no required dependencies, no unclassified changes and no revisions. The `--declared` re-check of the discovered subject also passes.
### Subject: l9.schema/law-ir@1 and the LocalSATBinding
- schemas: `law_ir.schema.yaml` (new).
- canonical_sources (changed, additive): `l9.source/binding-catalog@1` (one new binding), `l9.source/ir-catalog@1` (`l9.law-ir/v1` gains `schema`; `global_rules.ir_schema_registration_scope`), `l9.source/vocabulary@1` (`stage_rules.reasoning_plane_rule.local_validation_provider`).
- **Own subject digest:** `sha256:9bbf7006cddef9cdbe691b6439f10c463c4d143dbbd4c302550d2db95a0e2b10` (7 registration records, registration `pass`, no gaps, no unresolvable declarations), the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(registration(...).records)`). It is unchanged by the merge of #425.
- **Cumulative subject over v3.60.0** (this subject plus v3.61.0's `l9.source/receipt-catalog@1`): 9 records, `sha256:13ef09921941377ea8de16be3e6e3d402bb913934ca74d5330cc3f320a2dd95f`; discovery `pass`, registration `pass`. #425's remediation changed `receipt_catalog.yaml`, so the earlier cumulative digest `sha256:df8b1cb0…` (measured on #425 `43a90e53`) is superseded.
- **Approved semantic tree (candidate):** `semantics/` tree `1643885ea5e6631ed9df2609b305f8ea23a5de87` on this stack (superseding `3f975d7a`, measured on #425 `43a90e53`; alone on main: `475bcf4f`). The release-record commits change no `semantics/` file.
- **Validator:** RC-049 PASS (registration closure; 13 negative cases rejected, six of them for the Q4 binding guard; one positive narrowing control accepted; law-IR suite 124 passed, 0 failed (122 fixture cases plus 2 resource-bound cases, F-429-1 and F-429-2)). Every other check is unchanged; no projection pin changed.
### Decisions applied
- **MC-A-MI-D1 = 1** (Founder, relayed as MC-A352): local pinned provider, #418 `B3-D1-VARIANTS.md` variant (a), both texts verbatim.
- **MC-A-MI-D2 = 1**: minimal LawIR completing the declared `l9.law-ir/v1`; no successor id.
- **Q1–Q4 (Founder answers, CTO ANSWER 2026-12-18; one commit each):**
  - Q1: `law_provenance` = the `law` and `provenance` members of the law-IR document (`law_ir.schema.yaml` `naming`).
  - Q2 = D: a manifest `artifact_schemas` entry with no `canonical_sources.yaml` registration; the other 89 files are not registered. The rule's enforced scope is stated in `ir_catalog.yaml` `global_rules.ir_schema_registration_scope`. A first attempt in `canonical_sources.yaml` `rules` was refused by discovery ("changed outside the admission kinds") and restored; the CTO accepted the `global_rules` placement (2026-12-18).
  - Q3: `l9.schema/fixture-ir@3` is reserved in `law_ir.schema.yaml` `downstream_follow_up` and not built. Correcting `fixture_ir.schema.yaml` in place would break RC-048's byte pin of admitted `@1`; the CTO kept the reservation there (option (b), 2026-12-18).
  - Q4 = D: `query_kinds` and `result_mapping` stay in `l9.schema/law-ir@1` (`query_kinds.placement`). `result_mapping.binding_guard` lets a binding only narrow PASS or FAIL to UNKNOWN, and RC-049 refuses an upgrade, a flip or a restated meaning. This closes F-418-7.
  - A different placement changes the records, after which the tree and digest are re-derived.
- The specimens STATE-FENCE-001 and L9-REVISION-001 stay `authoring: candidate_formalization`. Their owners have not reviewed them.
### Release placement
The release-sequence gate allows one new directory above every release on the base. `v3.62.0` follows #425's v3.61.0, on whose branch this candidate is stacked; admission order is v3.61.0, then v3.62.0 (CTO routing (a), 2026-12-18). #416 (v3.60.1) is not in this stack. If the base moves, the base is merged in (never rebased) and the record re-measured.
- Merge order with #416 (F-429-4, decided). This record pins `semantics/projection_profiles.yaml`, which #416 changes, so #416's v3.60.1 and this v3.62.0 cannot both land as cut. The order is #425 (v3.61.0), then #429 (v3.62.0), then #416. Once v3.62.0 is on `main`, #416 must re-cut its release record as a new version above v3.62.0, or be withdrawn: a v3.60.1 directory below the highest release fails the release-sequence gate. If #416 is admitted first, this branch merges the base in and re-cuts this record before it merges. Either way, the PR that lands second re-cuts, and `scripts/validate-semantics.py` must pass on the merged tree.
## Gate results
- `scripts/validate-semantics.py` (`make validate`): the pull request states the observed result at its head (SC-008 proves this record).
- `check_admission_closure.py --require released`: verdict `REGISTERED`, exit 2. `ci_verification` is unresolved until Core's required run is bound to the head. `ci_suite:l9-projection-admission` stays unresolved under interim rule A35. `release.sequence` fails with "docs/semantic-foundation on main holds non-version entries ['admission-evidence']", which `main` itself fails identically. Quantum-L9/.github#423 changes `check_admission_closure.py`, outside this lane's paths.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **53** ADR records (ADR-053 is #425's), and this release cut adds no ADR.
## Admission state
Not admitted; pending the Founder. No decision record is written before the owner's decision for the exact subject. The AdmissionDecisionPacket `docs/semantic-foundation/v3.62.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT comment for the subject digest and tree above.
