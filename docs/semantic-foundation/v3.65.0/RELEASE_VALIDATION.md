# Release Validation v3.65.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.64.0 (Quantum-L9/.github#444): this release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445), v3.63.0 (#437) and v3.64.0 (#444) are admitted.**

## Subject

- Candidate subject commit: `cd1b8dad550690d05fc614ae408f5c17fe203813`, the merge of #444's head `55fdaa4a` into this branch. The candidate's own last `semantics/` change is `a86f72e0`. The release-record commit changes no `semantics/` file.
- Approved `semantics/` tree: `2690627d39d8e02d3e5adee83a63b738e0fa1034`.
- Items: schema `structural_requirements_ir.schema.yaml` (new); canonical sources `l9.source/binding-catalog@1` and `l9.source/ir-catalog@1` (changed, additive). Discovery and registration report no gap.
- Subject digest, with v3.64.0 as the admitted predecessor: `sha256:c78314040d007becb5d4b68ff7ad905091bcf216c5b9d4ae99d61ee6222acb6e` (5 registration records), by the calls `admission_runtime.derive_subject` makes, measured from #444 at `55fdaa4ae9b02dab3fa11eeaa28b86e95c23c092` (open and not admitted; assumed for this measurement). It equals the digest measured before v3.63.0 was placed below, because no item of this subject changed.
- Subject digest today, from the admitted v3.62.0: `sha256:5105f6262e07d2cc8b418117d5aaae2d61d865de8503e94924a0f92921e3d0e8` (11 records). It also counts the changes of v3.62.1 to v3.64.0, so it is not a digest to admit.

## Coordinates that are not final

These values bind #444 at `55fdaa4a` plus this candidate. That head contains #437's head `c392db71` and `main` `a30754a6`, so v3.63.0 and the re-measured v3.64.0 are already below this record. v3.62.1, v3.62.2, v3.63.0 (#437) and v3.64.0 (#444) are undecided. The values are a forecast: they hold if each is admitted with the `semantics/` it has at `55fdaa4a`. If one of them changes `semantics/` first, the base is merged in (never rebased), and the subject commit, tree, digest and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have. The earlier tree `8daeced630b7460135b20956b91519e8510f78b8` is superseded.

## Release placement

The release-sequence gate allows one new directory numbered above every release on `main`. This record follows v3.64.0, on whose branch it is stacked, so it lands after #437 and #444.

## Closure

- RC-052 pins `l9.binding/json-schema-2020-12@1` to its admitted bytes, compares the grammar as the schema, the reference validator and the binding state it, decides the date-time pattern against the calendar (every day of 11 years and 29 February of all 10,000), pins `@2` and the schema by digest, rejects 43 mutations and runs the specimen suite.
- The specimen suite covers four specimens that together use every construct, and 83 falsifying cases, each refused under exactly the rule it names. Every semantic rule has at least one.

## Measured outside the tree

The scripts are not committed. They support two claims of the text and are not a gate. Both were measured before the audit of Quantum-L9/.github#450, which made the text refuse more and settled which form is rendered; they were not repeated.

- Pattern dialect: 40,000 generated patterns, of which the reference validator accepts 27,082. Node 22 compiles every accepted one with the `u` flag, and Node and Python `re.search` agree on all 433,312 decisions once `$` is rendered as the binding states. With `$` unrendered they differ on 699.
- Binding @2: 12,000 generated documents and 168,000 values. An evaluator written from the grammar text, `jsonschema` 4.26.0 and `ajv` 8.20.0 give the same answer on every value for the rendered schema.
- Of 247 distinct patterns in 20 organization repositories, 218 are in the dialect. The others use an unescaped dot (18), `\d` (6) or `\s`/`\S` (5) and can be restated as classes.

## Gate results

- `python3 scripts/validate-semantics.py`, observed on this record's tree in session: exit 0, 86 rules PASS, none failing. SC-008 passes for v3.65.0.
- `check_admission_closure.py --require released` and the projection-admission tests: the pull request states the results observed at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner, and held behind #443, #445, #437 and #444.
