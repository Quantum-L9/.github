# SCE-BR01 FS-2: drafts for the v3.66.0 release record

Not canonical, and not a release record. The change itself is in `semantics/product_topology.schema.yaml`; the decision record is ADR-056.

- `README.release-draft.md` and `RELEASE_VALIDATION.release-draft.md` become `docs/semantic-foundation/v3.66.0/README.md` and `RELEASE_VALIDATION.md` once v3.65.0 is merged below this candidate. Drop the leading comment, fill every `<measure>`, then generate `MANIFEST.md` and `HASHES.sha256`.
- SC-008 fails on this branch until that directory exists, because the highest release record (v3.64.0) does not inventory the changed ledger. With a provisional v3.66.0 record the validator exits 0; the record was removed again.

## Evidence at the subject commit `2d852370`

| Command | Result |
|---|---|
| `scripts/validate-semantics.py` with a provisional v3.66.0 record | exit 0 |
| `scripts/topology_provider_inputs.py suite` | 73 passed, 0 failed |
| 34 single-line mutants of the checker against the same fixtures (ad hoc, not committed) | 34 killed |
| `scripts/topology_provider_inputs.py check` on 25 existing product topologies | no refusal and no provider result in any |
| The compiler's topology schema check (`Quantum-L9/l9-semantic-compiler-engine` `877e3758`) on the same 25, old schema bytes against new | same verdict for all 25 |
| `discover_admission_subject.py --base d79811d0 --candidate 2d852370` | pass: one subject, `l9.source/product-topology-schema@1`; no gap, no revision |
| projection-admission tests `test_s*.py`, `test_i*.py`, `test_r*.py` | 147 passed |
| the rest of the projection-admission suite, `make test` | **NOT RUN** |
