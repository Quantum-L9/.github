# Release Validation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `ac6b8fe2c88198c30818e1ef123c1c01e0f8237e`.
- Approved `semantics/` tree: `caab622b2de529c22ea735ef4100b9fa6377c8f5`. The release-record commit changes no `semantics/` file.
- Subject: canonical source `l9.source/product-topology-schema@1`. `discover_admission_subject.py` measured from the v3.64.0 candidate `d79811d0` reports it as the only subject, with no gap, no revision and no required dependency.
- Subject digest: `sha256:a4cf678c5f6ab642519f3f122594bba93f90d3295a159f2340f02dc46d30a77c`, derived by `admission_runtime.derive_subject` with v3.65.0 assumed admitted.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0 and v3.65.0 are undecided. Each changes the tree or the predecessor of this release. `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. This measurement assumes v3.65.0 admitted at `705cbd6a06a290dc9b674c97fce1c080be70289e`. An owner record made before that would name a tree this release will not have.

## Closure

- The revision is additive. Compared leaf by leaf with the v3.62.0 bytes (sha256 `2f3d9f8b92c3…`), one prior value changes: the `entry_shapes.purpose` sentence also names the provider binding list. `required` and `properties` are identical, so of the members that projection profiles select only `semantic_rules` grows, by three entries.
- RC-053 checks that every prior entry-shape field, requirement and rule is kept, that no new field is required, that the evaluation and its sources resolve, that a pattern coordinate is made of `port_obligation_ir` fields, and that the declared codes equal those of `scripts/topology_provider_inputs.py`.
- The fixture suite `ops/fixtures/topology-provider-inputs/` holds 15 positive and 58 negative cases. Every declared code is falsified by at least one. 21 schema mutations are rejected.
- Each registered provider binding resolves through the new fields as semantically_compatible, and stops doing so without `server_version` or `provider_binding_ref`.

## Gate results

- `scripts/validate-semantics.py` and `check_admission_closure.py --require released`: the pull request states the observed results at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
