# Release Validation v3.58.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Measured on `main` `31b8f3f2` plus this candidate, against the admitted v3.56.0 (ADR-047, admission commit `8dfbd788`, approved tree `8c8de16a`), by lane FND-L6: `discover_admission_subject.py` status `pass`, no gaps, no unclassified changes, `required_dependencies`, `superseded` and `changed_derived_coordinates` empty. Discovery names one revision, `schemas:implementation_ir_v2.schema.yaml`, and it is declared; `--declared` exits 0.
### Subject 1: implementation-ir@2 composition-root `consumer_owned` (declared revision)
- schemas `implementation_ir_v2.schema.yaml` (changed; `l9.schema/implementation-ir@2`), revision `schemas:implementation_ir_v2.schema.yaml`.
- **Structural delta:** RC-040 passes. `@1` matches its canonical-JSON pin; `@2` equals `@1` plus the public programmatic surfaces of v3.55.0 plus exactly this delta (one composition-root enum value, `reason`, `owner_ref`, three rules and the renamed closed-disposition rule); the `consumer_owned` disposition text is required non-empty; the dependency binding must declare the consumer-owned process lifecycle; the added mutations are rejected.
- **Negative controls:** RC-040's composition-root clause accepts `p01`–`p03` and refuses `n01`–`n06`, each by exactly the rule it names: `consumer_owned` under `l9.binding/python-gate-node@1` (`n01`) or an unknown binding (`n02`); without a reason or owner_ref (`n03`) or with a blank reason (`n04`); a reason on a `generable` root (`n05`); `consumer_owned` on a port (`n06`).
- **Subject digest:** `sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac` (1 record).
### Carried from v3.57.0
- Its union subject (fixture-ir@2 and CNV-17) is unchanged: `sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90` (6 records), the digest recorded in `v3.57.0/RELEASE_VALIDATION.md`.
### Release subject
- Cumulative over the admitted v3.56.0: `vocabulary_terms [product_authored_source]`, `canonical_sources [l9.source/artifact-model@1, l9.source/ir-catalog@1]`, `schemas [fixture_ir_v2.schema.yaml, implementation_ir_v2.schema.yaml]`, `revisions [schemas:implementation_ir_v2.schema.yaml]`: 7 records, digest `sha256:b6f5e50017185ad8cf81e42df8ac376e29ec6fa1d133fc24ed0807d9d998c418`.
- **Approved semantic tree (candidate):** `semantics/` tree `45e9791bb8c2979e86aa1b86a9297fc367b59a88`, v3.57.0's tree `436f9c6a` plus subject 1. The release-cut commit changes no `semantics/` file after it.
- All digests are the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(Registration(...).records)`, registration `pass`, no gaps), the method ADR-046 used.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `check_admission_closure.py --require released`: see the pull request for the verdict at the release-cut head. `ci_verification` needs Core's required run bound to the head, and `ci_suite:l9-projection-admission` stays unresolved on this repository until Core supplies a trusted test-id universe (skill interim rule A35).
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1 and 2: the disposition, its fields and rules are declared, and the rules decidable from one document are proven over fragments. The compiler's adoption is downstream work, not claimed. No producer run at this head: **NOT RUN**.
- Phases 3 and 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure (`sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`). Prior release directories are byte-identical. The inventory counts **47** ADR records; this candidate adds no ADR.
## Admission state
Not admitted. Admission needs the owner's explicit decision for the exact subject and digest above. Admitting v3.58.0 admits its whole approved tree, v3.57.0's subjects included.
