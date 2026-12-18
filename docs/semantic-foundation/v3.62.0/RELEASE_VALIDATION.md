# Release Validation v3.62.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `56e0bb25` plus this candidate, against the admitted v3.60.0 (packet `docs/semantic-foundation/v3.60.0/admission-decision.json`, admission commit `a30491ef`), by lane LAW-IR-ADMIT (campaign cg-drain-12-16).

`discover_admission_subject.py` reports status `pass`, no gaps, no required dependencies, no unclassified changes and no revisions. The `--declared` re-check of the discovered subject also passes.
### Subject: l9.schema/law-ir@1 and the LocalSATBinding
- schemas: `law_ir.schema.yaml` (new).
- canonical_sources (changed, additive): `l9.source/binding-catalog@1` (one new binding), `l9.source/ir-catalog@1` (`l9.law-ir/v1` gains `schema`; `global_rules.ir_schema_registration_scope`), `l9.source/vocabulary@1` (`stage_rules.reasoning_plane_rule.local_validation_provider`).
- **Subject digest:** `sha256:9bbf7006cddef9cdbe691b6439f10c463c4d143dbbd4c302550d2db95a0e2b10` (7 registration records, registration `pass`, no gaps, no unresolvable declarations), the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(registration(...).records)`).
- **Approved semantic tree (candidate):** `semantics/` tree `475bcf4f5ebfc095147037a039cdf6a98c20f0d9`. The release-record commits change no `semantics/` file.
- **Validator:** RC-049 PASS (registration closure; 13 negative cases rejected, six of them for the Q4 binding guard; one positive narrowing control accepted; law-IR suite 122 passed, 0 failed). Every other check is unchanged; no projection pin changed.
### Decisions applied
- **MC-A-MI-D1 = 1** (Founder, relayed as MC-A352): local pinned provider, #418 `B3-D1-VARIANTS.md` variant (a), both texts verbatim.
- **MC-A-MI-D2 = 1**: minimal LawIR completing the declared `l9.law-ir/v1`; no successor id.
- **Q1–Q4 (Founder answers, CTO ANSWER 2026-12-18; one commit each):**
  - Q1: `law_provenance` = the `law` and `provenance` members of the law-IR document (`law_ir.schema.yaml` `naming`).
  - Q2 = D: a manifest `artifact_schemas` entry with no `canonical_sources.yaml` registration; the other 89 files are not registered. The rule's enforced scope is stated in `ir_catalog.yaml` `global_rules.ir_schema_registration_scope`. A first attempt in `canonical_sources.yaml` `rules` was refused by discovery ("changed outside the admission kinds") and restored.
  - Q3: `l9.schema/fixture-ir@3` is reserved in `law_ir.schema.yaml` `downstream_follow_up` and not built. Correcting `fixture_ir.schema.yaml` in place would break RC-048's byte pin of admitted `@1`; that is open with the CTO.
  - Q4 = D: `query_kinds` and `result_mapping` stay in `l9.schema/law-ir@1` (`query_kinds.placement`). `result_mapping.binding_guard` lets a binding only narrow PASS or FAIL to UNKNOWN, and RC-049 refuses an upgrade, a flip or a restated meaning. This closes F-418-7.
  - A different placement changes the records, after which the tree and digest are re-derived.
- The specimens STATE-FENCE-001 and L9-REVISION-001 stay `authoring: candidate_formalization`. Their owners have not reviewed them.
### Release placement
The release-sequence gate allows one new directory above every release on `main`. `v3.62.0` follows main's v3.60.0. Quantum-L9/.github#425 also cuts `v3.62.0`, and #416 cuts `v3.60.1`. The later to land takes the next free version above its base and is re-measured after merging that base in.
## Gate results
- `scripts/validate-semantics.py` (`make validate`): the pull request states the observed result at its head (SC-008 proves this record).
- `check_admission_closure.py --require released`: verdict `REGISTERED`, exit 2. `ci_verification` is unresolved until Core's required run is bound to the head. `ci_suite:l9-projection-admission` stays unresolved under interim rule A35. `release.sequence` fails with "docs/semantic-foundation on main holds non-version entries ['admission-evidence']", which `main` itself fails identically. Quantum-L9/.github#423 changes `check_admission_closure.py`, outside this lane's paths.
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure. Prior release directories are byte-identical. The inventory counts **52** ADR records, and the release cut adds no ADR.
## Admission state
Not admitted; pending the Founder. No decision record is written before the owner's decision for the exact subject. The AdmissionDecisionPacket `docs/semantic-foundation/v3.62.0/admission-decision.json` is committed only after the owner's ADMIT-SUBJECT comment for the subject digest and tree above.
