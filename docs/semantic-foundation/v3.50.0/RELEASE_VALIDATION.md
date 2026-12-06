# Release Validation v3.50.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.49.0 candidate tree, `ad53cb103c906ef8ded011aeb19f0376c220698c`): canonical sources `l9.source/ir-catalog@1` and the binding catalog (declared revisions); schema `implementation_ir_v2.schema.yaml` (new); binding `l9.binding/python-dependency-package@1`.
- **Validator**: every rule passes, including RC-040 (16 negative cases rejected); SC-008 proves this release record: **124** canonical sources, **44** ADRs, and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1 (selection): the binding is selected by `applies_to.product_kind: dependency`; no realization evidence is demanded there.
- Phase 2 (compilation contract): RC-040.
- Phase 3 (independent verification): **NOT RUN.** Needs a candidate-only compiler run emitting implementation-ir v2 for the Cog witness and verifying exact preservation.
- Phase 4 (acceptance): not claimed.
## Finding (phase 2/4), carried from #307
Admitted `implementation-ir@1` (and therefore @2) requires `provenance.repository_spec_digest` and `workflow_spec_digest`, digests of schemas this repository has not admitted: a declaration accepted as authority. Owner: Quantum-L9/.github (#307).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical.
## Admission state
Not admitted. Depends on v3.49.0.
