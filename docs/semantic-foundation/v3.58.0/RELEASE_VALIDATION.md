# Release Validation v3.58.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
First measured on `main` `31b8f3f2` plus this candidate, against the admitted v3.56.0 (ADR-047, admission commit `8dfbd788`, approved tree `8c8de16a`), by lane FND-L6: `discover_admission_subject.py` status `pass`, no gaps, no unclassified changes, `required_dependencies`, `superseded` and `changed_derived_coordinates` empty. Discovery names one revision, `schemas:implementation_ir_v2.schema.yaml`, and it is declared; `--declared` exits 0.

Re-cut by lane FND-L6 onto the v3.57.1 candidate (Quantum-L9/.github#385), which admits before this release (CTO ruling M-ANS-FND-205). The re-cut was measured with the FND-L7 admission runtime (Quantum-L9/.github#383 at `014be85e`, which carries #373, #381 and #382) on a simulated predecessor `main`: `main` `88fa4077` with #383, #391 (`717585d3`) and #385 (`69a6e02d`) merged, candidate commit `1e24e70e` (that simulated `main` plus #384 `b03b8565`). The simulated `main`'s `semantics/` tree is `4c74cd0c`, v3.57.1's approved tree.
### Subject 1: implementation-ir@2 composition-root `consumer_owned` (declared revision)
- schemas `implementation_ir_v2.schema.yaml` (changed; `l9.schema/implementation-ir@2`), revision `schemas:implementation_ir_v2.schema.yaml`.
- **Structural delta:** RC-040 passes. `@1` matches its canonical-JSON pin; `@2` equals `@1` plus the public programmatic surfaces of v3.55.0 plus exactly this delta (one composition-root enum value, `reason`, `owner_ref`, three rules and the renamed closed-disposition rule); the `consumer_owned` disposition text is required non-empty; the dependency binding must declare the consumer-owned process lifecycle; the added mutations are rejected.
- **Negative controls:** RC-040's composition-root clause accepts `p01`–`p03` and refuses `n01`–`n06`, each by exactly the rule it names: `consumer_owned` under `l9.binding/python-gate-node@1` (`n01`) or an unknown binding (`n02`); without a reason or owner_ref (`n03`) or with a blank reason (`n04`); a reason on a `generable` root (`n05`); `consumer_owned` on a port (`n06`).
- **Subject digest:** `sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac` (1 record). Measured from v3.57.1's tree `4c74cd0c` it is the same: discovery `pass`, no gaps, registration `pass`.
### Carried from v3.57.0 and v3.57.1
- v3.57.0's union subject (fixture-ir@2 and CNV-17) is unchanged: `sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90` (6 records), the digest recorded in `v3.57.0/RELEASE_VALIDATION.md`.
- v3.57.1's subject (F-M161) is unchanged: `sha256:161df5c8607431563f191e8b6a03db6047b8da6559e29e144e360dc8bb9eecb3`, the digest recorded in `v3.57.1/RELEASE_VALIDATION.md`.
### Release subject
- **Over v3.57.1 (admission order v3.57.0, v3.57.1, v3.58.0):** subject 1 alone, `sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac` (1 record). This is the subject the runtime derives once v3.57.1 is admitted on `main`.
- **Over the admitted v3.56.0 (today's `main`):** the runtime's `derive_subject` on the simulated `main` resolves predecessor v3.56.0 (neither v3.57.0 nor v3.57.1 is admitted there) and derives, with no refusal, `vocabulary_terms [product_authored_source]`, `canonical_sources [l9.source/artifact-model@1, l9.source/binding-catalog@1, l9.source/ir-catalog@1, l9.source/technology-capabilities@1]`, `schemas [fixture_ir_v2.schema.yaml, implementation_ir_v2.schema.yaml]`, `revisions [schemas:implementation_ir_v2.schema.yaml]`: 11 records, digest `sha256:8808007f677faf6bb530e57b74130cc547e965e927bf4e5cedca8fc091f5ecc9`. It replaces the 7-record `sha256:b6f5e500…` measured before #385 was in the tree.
- **Approved semantic tree (candidate):** `semantics/` tree `cc9297f35d828fbc6c72fb9b82d0f6666860541f`, v3.57.1's tree `4c74cd0c` plus subject 1. The release-cut commit changes no `semantics/` file after it.
- All digests are the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(Registration(...).records)`, registration `pass`, no gaps), the method ADR-046 used.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `check_admission_closure.py --require released`: see the pull request for the verdict at the release-cut head. `ci_verification` needs Core's required run bound to the head, and `ci_suite:l9-projection-admission` stays unresolved on this repository until Core supplies a trusted test-id universe (skill interim rule A35).
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1 and 2: the disposition, its fields and rules are declared, and the rules decidable from one document are proven over fragments. The compiler's adoption is downstream work, not claimed. No producer run at this head: **NOT RUN**.
- Phases 3 and 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure (`sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`). Prior release directories are byte-identical. The inventory counts **48** ADR records, ADR-048 (v3.57.0's decision record, Proposed) included; this re-cut adds no ADR. It was regenerated by the re-cut onto v3.57.1: the two v3.57.1 ledger entries (`binding_catalog.yaml`, `technology_capabilities.yaml`), the ADR-048 and ADR index entries carried from Quantum-L9/.github#391, and this release's own three records changed.
## Admission state
Not admitted. Admission needs the owner's explicit decision for the exact subject and digest above. Admitting v3.58.0 admits its whole approved tree, v3.57.0's and v3.57.1's subjects included.
