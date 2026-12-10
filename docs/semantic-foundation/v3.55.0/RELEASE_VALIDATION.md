# Release Validation v3.55.0
Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-046, 2026-12-09).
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
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical. The inventory counts **46** ADRs (ADR-045 admits v3.48.0, merged up from Quantum-L9/.github#325; ADR-046 is this release's admission record).
## Admission state
Admitted by ADR-046 on 2026-12-09: the repository owner confirmed admission of the exact subject `ADMIT-SUBJECT v3.55.0 4ab86c409d815ff912b5c2d5ceb8bea290281dd2 sha256:d9de38a8f78cb4237fcdcbc0d8f750dfd39c4f93e971cb26d81c28e3f83b59e0 verify=PASS` at decision revision `d5e38fdcffb104ede3a98fadc117b5d388190061`, as the cumulative additive successor to v3.48.0 covering v3.49.0–v3.55.0 and the ten F-HIST-01 identities. Approved `semantics/` tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2` (first on `main` at `067fb47bf59d70fe17042a6a84574adc3eb94ce1`, unchanged through `d5e38fd`), subject digest `sha256:d9de38a8f78cb4237fcdcbc0d8f750dfd39c4f93e971cb26d81c28e3f83b59e0` (67 records, registration `pass`, no gaps), measured from the v3.48.0 approved subject `62055483679ba84c9dc94a375a351f70e01a5939` (tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`). Admission takes effect upon the operator-approved merge of ADR-046 following successful final qualification. v3.49.0–v3.54.0 stay candidate records; their meaning is admitted through this release's tree, not by their own records. Admission establishes no qualified compiler realization.
