# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.66.0 (Quantum-L9/.github#451): this release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445), v3.63.0 (#437), v3.64.0 (#444), v3.65.0 (#450) and v3.66.0 (#451) are admitted.**

## Subject

- Candidate subject commit: `e97947da672e062265b487ccf177a39750cb254d`, the merge of #451's head `beaf09a7` into this branch. The candidate's own last `semantics/` change is `0cef0a04`.
- Approved `semantics/` tree: `f6f3990fb9e823d08da0989a7592d57d66488577`. The release-record commit changes no `semantics/` file.
- Items: schemas `behavior_contract.schema.yaml` and `implementation_ir_v3.schema.yaml` (new); canonical sources `l9.source/binding-catalog@1`, `l9.source/ir-catalog@1` and `l9.source/product-topology-schema@1` (changed, additive).
- Subject digest, with v3.66.0 as the admitted predecessor: `sha256:5b1251cc151f54c56084042d86a40a9bbeaae0203ab3a44a283500ace47d6d32` (8 registration records), by the calls `admission_runtime.derive_subject` makes, measured from #451 at `beaf09a7f410d859d1c1b75f124956d597bfa793`. It equals the digest measured before v3.63.0 was placed below, because no item of this subject changed.
- Subject digest today, from the admitted v3.62.0: `sha256:da9eb6d9400929af36ddeaa234bcd90aebd654709b2a8cf011dfc0fba787ad2e` (17 records). It also counts the changes of v3.62.1 to v3.66.0, so it is not a digest to admit.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0, v3.65.0 and v3.66.0 are undecided. This measurement assumes v3.66.0 admitted at `beaf09a7f410d859d1c1b75f124956d597bfa793` (Quantum-L9/.github#451), which contains #450's head `18627006`, #444's head `55fdaa4a` and #437's head `c392db71`, so every release below is already under this record. The values are a forecast: they hold if each is admitted with the `semantics/` it has there. If one of them changes `semantics/` first, the base is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have. The earlier tree `252cfa287dfc98a985aacda7d13988c3a2de1674` is superseded.

## Closure

- RC-054 holds the schema to `scripts/behavior_contract.py` (rules, operators, predicates, digests, outcome classes, limits) and to what it reuses from law-ir@1 and fixture-ir@2.
- RC-054 proves that `python-behavior@1` maps every construct of the grammar and no other.
- `python-gate-node@2`, `python-dependency-package@2` and `implementation-ir@3` each equal their predecessor plus the stated delta. The predecessors are pinned by digest.
- The suite under `docs/candidates/sce-br01-fs3/` holds 6 specimens, 100 hand-written examples and 169 falsifying cases, each a base document with stated edits. Every rule is falsified at least once, and each case is refused by exactly the rule it names. Four more documents at an edge are accepted.
- RC-054 also pins by digest what the schema, `python-behavior@1`, the added maps of both @2 bindings, the v3 witness and the topology fields say. 87 negative cases of RC-054 are rejected.
- 4,000 single random edits of the specimens and base documents and 400 of a document's text, the same on every run, make the reference check raise nothing, and every document it accepts has a digest.
- RC-047 now also reads `implementation-ir@3`. RC-040's case "transition dropped" removes a v2 transition by name; it removed the last list entry before, which is no longer a v2 one.

## Gate results

- `python3 scripts/validate-semantics.py`, observed on this record's tree in session: exit 0, 88 rules PASS, none failing. SC-008 passes for v3.67.0.
- `check_admission_closure.py --require released`: the pull request states the verdict observed at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner, and held behind #443, #445, #437, #444, #450 and #451.
