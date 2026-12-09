# Release Validation v3.49.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (`discover_admission_subject.py --base 62055483679ba84c9dc94a375a351f70e01a5939`, the v3.48.0 tree): canonical source `l9.source/ir-catalog@1` (changed, declared revision); projection profiles `l9.projection/auditor-execution@2`, `l9.projection/strategic-planner-value@2`; composition profile `l9.compose/strategic-planner-value@2`; schema `port_obligation_ir.schema.yaml`. F1 and F5 are separate subject entries and separate commits. No changed derived coordinates.
- **Open discovery gaps (not PASS):** the three `/v2` output schemas do not resolve until the candidate-only compiler render; three files sit outside the eight admission kinds (`selector_model_v2.yaml`, `compiler_contract.yaml`, `generic_compiler_manifest.yaml`) and are owner-declared in the admission ADR rather than by extending the skill's kinds.
- **Validator**: every rule passes, including RC-035, RC-038 and RC-039; SC-008 proves this release record: **123** canonical sources, **45** ADRs (ADR-045 admits v3.48.0), and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI); the admission-skill suite and the reference-closure tests pass.
## Independent checks
- auditor-execution@2 selects the same 23 invariants as @1 (explicit roots `L9-INTEGRATION-001`, `L9-SCOPE-001`, 21 by closure); strategic-planner-value@2 selects 13, i.e. @1 plus `L9-DERIVED-001`. Verified by an independent evaluator outside RC-038.
## Rehearsal
**NOT RUN.** No producer run, independent verification, replay or negative-control result is claimed. Downstream usability is Unknown until a candidate-only compiler run at a clean revision.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical, except that v3.48.0's record flips its status lines to ADMITTED, changes its ADR count and hashes to include ADR-045, and corrects its Admission state section to match ADR-045 (approved subject commit `62055483`, tree `13fc1cf1`, digest `sha256:5cc91e42…5901`).
## Admission state
Not admitted. Its predecessor v3.48.0 is admitted (ADR-045).
