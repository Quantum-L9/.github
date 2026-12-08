# Release Validation v3.52.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.51.0 candidate tree, `58a0088`; `discover_admission_subject.py` status pass, no gaps, no revisions, no unclassified changes): canonical source `l9.source/repository-spec-schema@1` (new, `semantics/repository_spec.schema.yaml`). The registry entry in `canonical_sources.yaml` and the `semantic_catalogs` listing in `generic_compiler_manifest.yaml` are its registration surfaces.
- **Validator**: every rule passes, including RC-042 (exactly `schema` plus the six `validate_seed` keys declared and required, presence only: no seed key carries a type or a nested constraint, and a seed key of another JSON type is accepted; the nested grammar and value types a typed open item owned by the compiler engine; U-01 (`product_ref` = bound topology product id) a typed open item, never a semantic rule (Foundation CTO A38 Q1 (b): its one candidate citation, `product_kinds.yaml:163`, is scoped to a kind exception and admits no general rule); both engine witnesses and the l9-state@354a177e specimen byte-pinned and accepted; each `validate_seed` key's absence rejected in every specimen; an undeclared extension and a mission without statement accepted; 27 negative cases); SC-008 proves this release record: **126** canonical sources, **45** ADRs (ADR-045 admits v3.48.0), and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1: a repository authors its RepositorySpec seed. Nothing is demanded that only realization can produce.
- Phase 2: the compiler checks the seed's structure when it consumes it. The three semantic rules have no admitted solver (UNKNOWN).
- Phase 3: **NOT RUN** here. A structurally valid seed is never proof that its projections were realized or verified.
- Phase 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical to the integrated base, including v3.48.0's ADMITTED record (ADR-045, merged up from #325).
## Admission state
Not admitted. Depends on v3.51.0.
