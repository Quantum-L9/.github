<!-- Source of docs/semantic-foundation/v3.67.0/RELEASE_VALIDATION.md, which is the release record.
     Fill every <measure> at the subject commit, with v3.65.0 and v3.66.0 merged below it. -->
# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `<measure>`.
- Approved `semantics/` tree: `<measure>`. The release-record commit changes no `semantics/` file.
- Subject: `<measure>` with `discover_admission_subject.py`.
- Subject digest: `<measure>`, derived by `admission_runtime.derive_subject` with v3.66.0 assumed admitted.

## Coordinates that are not final

v3.62.1, v3.62.2, v3.63.0, v3.64.0, v3.65.0 and v3.66.0 are undecided. Each changes the tree or the predecessor of this release. `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have.

## Closure

- RC-054 holds the schema to `scripts/behavior_contract.py` (rules, operators, predicates, digests, outcome classes, limits) and to what it reuses from law-ir@1 and fixture-ir@2.
- RC-054 proves that `python-behavior@1` maps every construct of the grammar and no other.
- `python-gate-node@2`, `python-dependency-package@2` and `implementation-ir@3` each equal their predecessor plus the stated delta. The predecessors are pinned by digest.
- The suite under `docs/candidates/sce-br01-fs3/` holds 6 specimens, 100 hand-written examples and 168 falsifying cases, each a base document with stated edits. Every rule is falsified at least once, and each case is refused by exactly the rule it names. Four more documents at an edge are accepted.
- RC-054 also pins by digest what the schema, `python-behavior@1`, the added maps of both @2 bindings, the v3 witness and the topology fields say. 86 negative cases of RC-054 are rejected.
- 4,000 single random edits of the specimens and base documents and 400 of a document's text, the same on every run, make the reference check raise nothing, and every document it accepts has a digest.
- RC-047 now also reads `implementation-ir@3`. RC-040's case "transition dropped" removes a v2 transition by name; it removed the last list entry before, which is no longer a v2 one.

## Gate results

- `scripts/validate-semantics.py`: the pull request states the observed result at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
