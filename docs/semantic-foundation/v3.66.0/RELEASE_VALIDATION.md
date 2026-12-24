# Release Validation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.65.0 (Quantum-L9/.github#450): this release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445), v3.63.0 (#437), v3.64.0 (#444) and v3.65.0 (#450) are admitted.**

## Subject

- Candidate subject commit: `f407c8606632c7cd2152337bf2a5e30150f3ec71`, the merge of #450's head `18627006` into this branch. The candidate's own last `semantics/` change is `6cb61011`.
- Approved `semantics/` tree: `2dc0f9ea5bdc56c532bc441bc5b7a6a509384df5`. The release-record commit changes no `semantics/` file.
- Subject: canonical sources `l9.source/product-topology-schema@1` and `l9.source/semantic-dependency-model@1`. `discover_admission_subject.py`, measured from the v3.65.0 commit that this record assumes admitted (named below), reports these two and nothing else, with no gap, no revision and no required dependency. Measured from an older base it also reports what v3.65.0 adds.
- Subject digest, with v3.65.0 as the admitted predecessor: `sha256:3334fc4a7a4c0d9b6ca0afffa5ac9a40e52afb08f2d51839c0129179395e102c` (4 registration records), by the calls `admission_runtime.derive_subject` makes, measured from #450 at `186270060ac99b01654e9659caa08182dec25ed2`. It equals the digest measured before v3.63.0 was placed below, because no item of this subject changed.
- Subject digest today, from the admitted v3.62.0: `sha256:a96b555c26a3616b013d11743477ad610ce605879a7377c0f8135891a049740b` (15 records). It also counts the changes of v3.62.1 to v3.65.0, so it is not a digest to admit.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0 and v3.65.0 are undecided. This measurement assumes v3.65.0 admitted at `186270060ac99b01654e9659caa08182dec25ed2` (Quantum-L9/.github#450), which contains #444's head `55fdaa4a` and #437's head `c392db71`, so every release below is already under this record. The values are a forecast: they hold if each is admitted with the `semantics/` it has there. If one of them changes `semantics/` first, the base is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have. The earlier tree `c8d97b8766b1d015e051c1faa78ca1a175a1ca17` is superseded.

## Closure

- The revision is additive. Compared leaf by leaf with the v3.62.0 bytes (sha256 `2f3d9f8b92c3…`), one prior value changes: the `entry_shapes.purpose` sentence also names the provider binding list. `required` and `properties` are identical, so of the members that projection profiles select only `semantic_rules` grows, by three entries.
- `semantic_dependency_model.yaml` gains three names under `dependency_rules.product_topology.depends_on`: `technology_capabilities`, `binding_catalog` and `architecture_patterns`, the ledgers the new refusals read. The model stays acyclic, because none of the three is one of its rules.
- RC-053 removes the declared additions from the schema and requires the rest to equal the v3.62.0 content by digest, field types and required lists included. A second digest pins what the revision adds. It also checks that no new field is required, that the dependency model lists the three ledgers, that the evaluation and its sources resolve, that a pattern coordinate is made of `port_obligation_ir` fields, and that the declared codes equal those of `scripts/topology_provider_inputs.py`.
- The fixture suite `ops/fixtures/topology-provider-inputs/` holds 19 positive and 67 negative cases. Every declared code is falsified by at least one. 29 schema mutations are rejected.
- Each registered provider binding resolves through the new fields as semantically_compatible, and stops doing so without `server_version` or `provider_binding_ref`.

## Gate results

- `python3 scripts/validate-semantics.py`, observed on this record's tree in session: exit 0, 87 rules PASS, none failing. SC-008 passes for v3.66.0.
- `check_admission_closure.py --require released`: the pull request states the verdict observed at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner, and held behind #443, #445, #437, #444 and #450.
