# Release Validation v3.51.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.50.0 candidate tree, `6567e7a`): canonical source `l9.source/ir-catalog@1` (declared revision); schema `harness_surface_v2.schema.yaml` (new).
- **Validator**: every rule passes, including RC-035 (v2 registration, positive witness, h08-h19 rejected under the path rule (a trailing slash, a final `.` or `..` segment, or a normalisation that changes the final segment names a directory; the code at `594e45d` accepted h17-h19), uniqueness judged on canonical path identity (`posixpath.normpath` of a path that passed the path check), so h14 `docs/./product/product-topology.yaml` and h15 `contracts/x/../harness/receipt-count.yaml` are duplicates; the previous raw-string comparison accepted h14, h15 and h16, rule-set drift check over v2) and RC-041 (9 negative cases); SC-008 proves this release record: **125** canonical sources, **45** ADRs (ADR-045 admits v3.48.0), and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1: a product declares paths. Nothing is demanded that only realization can produce.
- Phase 2: the compiler emits exactly the declared files (rule declared; consumer not yet qualified).
- Phase 2 (owner: the compiler that emits `driver_factory.data_files`): emission of exactly the declared files. Negative witness: a file the driver reads but the surface does not declare is not emitted. **NOT RUN** here.
- Phase 3 (owner: the conformance runner that realizes the files; verified by a party other than the producer): **NOT RUN** here, and no realization is claimed by this record. Each declared file must be checked for:
  - containment: it resolves inside the product repository and outside the harness root (witnesses: a `..` escape after resolution, a path inside the harness root);
  - symlink refusal: a symlink, including one whose target escapes the repository, is refused rather than followed;
  - raw-byte digest binding: the realized file is bound by the sha256 of its raw bytes (witness: a digest that does not match the bytes);
  - missing-file refusal: a declared path naming no regular file is refused (witnesses: absent, a directory);
  - no inference: an undeclared file is never realized.
  Positive witness: l9-state (driver reading topology and harness contracts).
- Phase 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical to the integrated base, including v3.48.0's ADMITTED record (ADR-045, merged up from #325).
## Admission state
Not admitted. Depends on v3.50.0.
