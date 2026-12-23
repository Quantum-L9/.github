# Release Validation v3.65.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `a86f72e013ce93391a7290ac583c6e223ad1c80e`. The release-record commit changes no `semantics/` file.
- Approved `semantics/` tree: `8daeced630b7460135b20956b91519e8510f78b8`.
- Items: schema `structural_requirements_ir.schema.yaml` (new); canonical sources `l9.source/binding-catalog@1` and `l9.source/ir-catalog@1` (changed, additive). Discovery and registration report no gap.
- Subject digest: `sha256:c78314040d007becb5d4b68ff7ad905091bcf216c5b9d4ae99d61ee6222acb6e`, derived by `admission_runtime.derive_subject` from v3.64.0 at `d79811d0` (Quantum-L9/.github#444, open and not admitted; assumed for this measurement).

## Coordinates that are not final

These values bind #444 at `d79811d0` plus this candidate. v3.62.1, v3.62.2, v3.63.0 (#437) and v3.64.0 (#444) are undecided. v3.63.0 changes `semantics/`, so the tree above stops being the final one when it lands. The base is then merged in (never rebased), and the subject commit, tree, digest and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have.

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

- `scripts/validate-semantics.py` and the projection-admission tests: the pull request states the observed results at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
