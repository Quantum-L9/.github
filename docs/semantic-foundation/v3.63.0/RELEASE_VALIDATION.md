# Release Validation v3.63.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.62.3 (Quantum-L9/.github#416). This release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445) and v3.62.3 (#416) are admitted.**

## Subject

- Candidate subject commit: `2eaac7b3de23cb18da50f99d143deec1ed597be3`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- Approved `semantics/` tree: `df4fd546b830fc64f8b89f1ff216be401998ed04`.
- Items: schemas `behavior_contract.schema.yaml`, `implementation_ir_v3.schema.yaml` and `structural_requirements_ir.schema.yaml` (new); canonical sources `l9.source/binding-catalog@1`, `l9.source/ir-catalog@1`, `l9.source/product-topology-schema@1` and `l9.source/semantic-dependency-model@1` (changed, additive). `discover_admission_subject.py`, measured from #416 at `80b3dd0c`, reports these seven and nothing else, with no gap, no revision and no required dependency.
- Subject digest, with v3.62.3 as the admitted predecessor: `sha256:b5005c13a53aed3a6c9d481a841cd5e77bcef1fd7f1d103d481709640530711c` (11 registration records), by `admission_runtime.derive_subject`, measured from #416 at `80b3dd0cee024ef620874aee267177c0ae7607f2` (open and not admitted; assumed for this measurement).

## Coordinates that are not final

v3.62.1, v3.62.2 and v3.62.3 are undecided. The values hold if v3.62.3 is admitted with the `semantics/` it has at `80b3dd0c` (tree `cd0942cb1747f42593b2be6dbbc96cd372b2d7e8`). If `semantics/` below this release changes first, `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have.

## Content

`semantics/`, the fixtures and the reference checkers are the own changes of Quantum-L9/.github#450 (`55fdaa4a..18627006`), #451 (`18627006..beaf09a7`) and #452 (`beaf09a7..fa749fa7`), line for line. Edited for this release: the release coordinates of ADR-055, ADR-056 and ADR-057, the two labels of `TOPOLOGY_REVISIONS` in `scripts/validate-semantics.py`, and the notes in `docs/candidates/sce-br01-fs2/` and `docs/candidates/sce-br01-fs3/`. The release drafts of those two directories are not carried.

## Closure

- RC-052 pins `l9.binding/json-schema-2020-12@1` to its admitted bytes, compares the structural grammar as the schema, the reference validator and the binding state it, pins `@2` and the schema by digest, and runs the specimen suite.
- RC-053 removes the declared additions of ADR-056 and ADR-057 from the topology schema and requires the rest to equal the v3.62.0 content by digest. It runs the fixture suite and falsifies every declared code.
- RC-054 holds the behavior-contract schema to `scripts/behavior_contract.py`, proves that `python-behavior@1` maps every construct and no other, and holds each `@2` binding and `implementation-ir@3` to its predecessor plus the stated delta. It runs the specimens and falsifying cases.

## Gate results

- `python3 scripts/validate-semantics.py`, observed on this record's tree in session: exit 0, 87 PASS lines, none failing. SC-008 passes for v3.63.0.
- `check_admission_closure.py`: the pull request states the verdict observed at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`.

## Admission state

Not admitted; pending the repository owner, and held behind #443, #445 and #416.
