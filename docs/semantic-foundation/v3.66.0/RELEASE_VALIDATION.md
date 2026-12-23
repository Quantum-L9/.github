# Release Validation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `6cb610111237fe5800ecd51c0420121116982a61`.
- Approved `semantics/` tree: `c8d97b8766b1d015e051c1faa78ca1a175a1ca17`. The release-record commit changes no `semantics/` file.
- Subject: canonical sources `l9.source/product-topology-schema@1` and `l9.source/semantic-dependency-model@1`. `discover_admission_subject.py`, measured from the v3.65.0 commit that this record assumes admitted (named below), reports these two and nothing else, with no gap, no revision and no required dependency. Measured from an older base it also reports what v3.65.0 adds.
- Subject digest: `sha256:3334fc4a7a4c0d9b6ca0afffa5ac9a40e52afb08f2d51839c0129179395e102c`, derived by `admission_runtime.derive_subject` with v3.65.0 assumed admitted.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0 and v3.65.0 are undecided. Each changes the tree or the predecessor of this release. `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. This measurement assumes v3.65.0 admitted at `5347f60828bc1ccbab19ef8f9b574e45dc774bc5`. An owner record made before that would name a tree this release will not have.

## Closure

- The revision is additive. Compared leaf by leaf with the v3.62.0 bytes (sha256 `2f3d9f8b92c3…`), one prior value changes: the `entry_shapes.purpose` sentence also names the provider binding list. `required` and `properties` are identical, so of the members that projection profiles select only `semantic_rules` grows, by three entries.
- `semantic_dependency_model.yaml` gains three names under `dependency_rules.product_topology.depends_on`: `technology_capabilities`, `binding_catalog` and `architecture_patterns`, the ledgers the new refusals read. The model stays acyclic, because none of the three is one of its rules.
- RC-053 removes the declared additions from the schema and requires the rest to equal the v3.62.0 content by digest, field types and required lists included. A second digest pins what the revision adds. It also checks that no new field is required, that the dependency model lists the three ledgers, that the evaluation and its sources resolve, that a pattern coordinate is made of `port_obligation_ir` fields, and that the declared codes equal those of `scripts/topology_provider_inputs.py`.
- The fixture suite `ops/fixtures/topology-provider-inputs/` holds 19 positive and 67 negative cases. Every declared code is falsified by at least one. 29 schema mutations are rejected.
- Each registered provider binding resolves through the new fields as semantically_compatible, and stops doing so without `server_version` or `provider_binding_ref`.

## Gate results

- `scripts/validate-semantics.py`: the pull request states the observed result at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
