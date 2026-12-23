# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `a492338cc6f4fb822efcbb30fcd5bb9f340f3bac`.
- Approved `semantics/` tree: `d15e828833b07d0f54b0a71d2e3e28454ac5a940`. The release-record commit changes no `semantics/` file.
- Items: schemas `behavior_contract.schema.yaml` and `implementation_ir_v3.schema.yaml` (new); canonical sources `l9.source/binding-catalog@1`, `l9.source/ir-catalog@1` and `l9.source/product-topology-schema@1` (changed, additive).
- Subject digest: `sha256:2b21e332462c700b33cfe15684e51a34ce309dd6e58de792646dc330bc17322e`, derived by `admission_runtime.derive_subject` with v3.66.0 assumed admitted.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0, v3.65.0 and v3.66.0 are undecided. Each changes the tree or the predecessor of this release. `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. This measurement assumes v3.66.0 admitted at `c09ef231b852d9ca20c00a18c6da22dade95e75a`. An owner record made before that would name a tree this release will not have.

## Closure

- RC-054 holds the schema to `scripts/behavior_contract.py` (rules, operators, predicates, digests, outcome classes, limits) and to what it reuses from law-ir@1 and fixture-ir@2.
- RC-054 proves that `python-behavior@1` maps every construct of the grammar and no other.
- `python-gate-node@2`, `python-dependency-package@2` and `implementation-ir@3` each equal their predecessor plus the stated delta. The predecessors are pinned by digest.
- The suite under `docs/candidates/sce-br01-fs3/` holds 6 specimens, 100 hand-written examples and 165 falsifying cases, each a base document with stated edits. Every rule is falsified at least once, and each case is refused by exactly the rule it names.
- 40 negative cases of RC-054 are rejected.
- 4,000 single random edits of the specimens and base documents and 400 of a document's text, the same on every run, make the reference check raise nothing, and every document it accepts has a digest.
- RC-047 now also reads `implementation-ir@3`. RC-040's case "transition dropped" removes a v2 transition by name; it removed the last list entry before, which is no longer a v2 one.

## Gate results

- `scripts/validate-semantics.py` and `check_admission_closure.py --require released`: the pull request states the observed results at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
