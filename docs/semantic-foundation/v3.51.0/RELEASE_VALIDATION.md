# Release Validation v3.51.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.50.0 candidate tree, `6567e7a`): canonical source `l9.source/ir-catalog@1` (declared revision); schema `harness_surface_v2.schema.yaml` (new).
- **Validator**: every rule passes, including RC-035 (v2 registration, positive witness, h08-h13 rejected under the path rule, rule-set drift check over v2) and RC-041 (9 negative cases); SC-008 proves this release record: **125** canonical sources, **44** ADRs, and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1: a product declares paths. Nothing is demanded that only realization can produce.
- Phase 2: the compiler emits exactly the declared files (rule declared; consumer not yet qualified).
- Phase 3: **NOT RUN** here. The runner binds each file by raw-bytes sha256 and refuses missing, symlinked or in-root files; positive witness l9-state (driver reading topology and harness contracts), negative witnesses an undeclared file, a path inside the harness root, an absolute path, a symlinked path.
- Phase 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical.
## Admission state
Not admitted. Depends on v3.50.0.
