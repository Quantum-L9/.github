# Release Validation v3.55.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.54.0 candidate tree, `b286f25`): canonical sources `l9.source/workflow-spec-schema@1` and `l9.source/workflow-calculus@1` (new). The registry entries in `canonical_sources.yaml` and the `semantic_catalogs` listings in `generic_compiler_manifest.yaml` are their registration surfaces.
- **Validator**: every rule passes, including RC-046. The byte-pinned instance witness passes the schema under the existing interpreter (unchanged), its `calculus_ref` resolves, and dropping any top-level required key is rejected. 24 negative cases are rejected:
  - witness bytes altered or missing;
  - instance witness bytes altered or missing;
  - the schema demanding a field the instance lacks, or typing a field it carries otherwise;
  - the instance's calculus left unresolvable;
  - either candidate source diverging from its witness;
  - an artifact id renamed or declared twice;
  - the payload id renamed;
  - `calculus_ref` made optional;
  - the owner changed;
  - either source unregistered, registered derivable or registered at another path;
  - absent from the manifest;
  - each of the three phase guards dropped;
  - a rule or recovery rule added without a recorded disposition.
- SC-008 proves this release record.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1: a product authors its WorkflowSpec and names its calculus. Nothing is demanded that only realization can produce.
- Phase 2: the compiler checks a WorkflowSpec's structure when it consumes one. The 15 stated rules have no admitted solver (UNKNOWN). `calculus_ref_must_resolve` is witnessed for the one instance only. No candidate-only compiler run at this head: **NOT RUN**.
- Phase 3: **NOT RUN**. A structurally valid WorkflowSpec, a workflow's success and its receipts are never proof of realization or admission.
- Phase 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical. The inventory counts **45** ADRs (ADR-045 admits v3.48.0, merged up from Quantum-L9/.github#325).
## Admission state
Not admitted. Depends on v3.54.0.
