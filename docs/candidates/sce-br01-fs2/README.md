# SCE-BR01 FS-2: drafts and evidence for v3.66.0

Not canonical, and not a release record. The change itself is in `semantics/product_topology.schema.yaml` and `semantics/semantic_dependency_model.yaml`; the decision record is ADR-056.

`docs/semantic-foundation/v3.66.0/` is cut from `README.release-draft.md` and `RELEASE_VALIDATION.release-draft.md`: the leading comment is dropped and every `<measure>` is filled at the subject commit. It is cut again after each change below it. SC-008 says whether it is current: it fails while a file it lists has other bytes.

Each table below holds for the commit it names, not for a later one.

## Evidence at `2d852370`

| Command | Result |
|---|---|
| `scripts/validate-semantics.py` with a provisional v3.66.0 record | exit 0 |
| `scripts/topology_provider_inputs.py suite` | 73 passed, 0 failed |
| 34 single-line mutants of the checker against the same fixtures (ad hoc, not committed) | 34 killed |
| `scripts/topology_provider_inputs.py check` on 25 existing product topologies | no refusal and no provider result in any |
| The compiler's topology schema check (`Quantum-L9/l9-semantic-compiler-engine` `877e3758`) on the same 25, old schema bytes against new | same verdict for all 25 |
| `discover_admission_subject.py --base d79811d0 --candidate 2d852370` | pass: one subject, `l9.source/product-topology-schema@1`; no gap, no revision. v3.65.0 was not merged below this commit yet. |
| projection-admission tests `test_s*.py`, `test_i*.py`, `test_r*.py` | 147 passed |
| the rest of the projection-admission suite, `make test` | **NOT RUN** |

## Evidence at `575763e3`: a refused entry has no result

The second verification of the compiler found that an entry with an invalid input was refused and still called compatible (`l9-semantic-compiler-engine` `VERIFY-C1-C4.md`, D6). The reference checker did the same. It now reports a null result and names the refusals under `invalid`. The schema text does not decide this, so ADR-056 records it as a stated reading.

| Command | Result |
|---|---|
| `scripts/topology_provider_inputs.py suite` | 75 passed, 0 failed (15 positive, 60 negative) |
| The same suite with the new fixtures and the checker before the fix | 63 passed, 12 failed |
| 10 single-change mutants of the fix (ad hoc, not committed) | 10 killed |
| The compiler's resolver on all 75 cases, whole answer | equal |
| `scripts/validate-semantics.py` | exit 0; RC-053 passes |

## Evidence at `a5d6c4a9`: the six audit findings of Quantum-L9/.github#451

| Finding | Change | Before the change |
|---|---|---|
| F-451-1 | `3` and `3.0` are one version line, in the text and in the checker | 5 of 7 new cases fail |
| F-451-2 | a port or adapter with a new field and no ref is refused by place | 3 of 3 new cases fail |
| F-451-3 | the text names the port-obligation deriver as the reporter of an unplaced obligation | RC-053 fails |
| F-451-4 | RC-053 pins the content before the revision and the content it adds | 5 of 5 new mutations accepted |
| F-451-5 | these drafts | not applicable |
| F-451-6 | the dependency model lists the three ledgers the refusals read | RC-053 fails |

| Command | Result |
|---|---|
| `scripts/topology_provider_inputs.py suite` | 86 passed, 0 failed (19 positive, 67 negative) |
| `scripts/validate-semantics.py` | exit 1: only SC-008, for the three files whose bytes changed after the last cut |
| `scripts/topology_provider_inputs.py check` on 25 existing product topologies | no refusal and no provider result in any |
| `discover_admission_subject.py --base a1d3a1c1 --candidate a5d6c4a9` | pass: two subjects, `l9.source/product-topology-schema@1` and `l9.source/semantic-dependency-model@1`; no gap, no revision |
| The compiler's resolver on the new cases, projection-admission tests, `make test` | **NOT RUN** |
