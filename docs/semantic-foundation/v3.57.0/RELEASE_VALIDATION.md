# Release Validation v3.57.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
Re-measured on `main` `34616cf4` against the admitted v3.56.0 (ADR-047, admission commit `8dfbd788`, approved tree `8c8de16a`) by lane FND-L6: `discover_admission_subject.py` status `pass`, no gaps, no unclassified changes, the same union subject as below; `--declared` exits 0 with `required_dependencies`, `revisions`, `superseded` and `changed_derived_coordinates` empty.

Measured against `main` `e2e0bab9` (the v3.56.0 candidate, Quantum-L9/.github#358, merged on the admitted v3.55.0 base, ADR-046, admission commit `88f6f96c`; the same subjects were measured against #358's head `5bf26f00` before it merged), with `discover_admission_subject.py`: status `pass`, no gaps, no unclassified changes. The release subject is the union of two disjoint subjects, each qualified separately below. For each, `required_dependencies`, `revisions`, `superseded` and `changed_derived_coordinates` are empty, no declared revision is needed, and `--declared` exits 0.
### Subject 1: fixture-ir@2
- schemas `fixture_ir_v2.schema.yaml` (new; `l9.schema/fixture-ir@2`); canonical sources `l9.source/ir-catalog@1` (changed ledger content). Equal to the candidate's prediction (`docs/candidates/304-fixture-context-idempotency/candidate/subject.json`), and measured identically against `88f6f96c` before the stack.
- **Structural delta:** RC-048 passes. `@1` matches its canonical-JSON pin `sha256:60ca32af6efd5aa8f4cf55d25da60d2c9f1dc5d70822868fc69d61cf8ea77cee` (file sha256 `8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14`, unchanged), `@2` equals `@1` plus exactly the optional `idempotency_key` in the four context descriptors, and 11 mutations are rejected. The candidate's own `verify_successor.py` passes.
- **Witnesses:** RC-035 validates the keyed and key-less v2 positives and rejects `i01`–`i05` (N1, N2, N3a, N3b, N4) under the rule each names, and the v2 rule set equals v1's. The candidate's `witness.py` reproduces its reference column 9/9; its engine column is **NOT RUN** in-session (recorded by FND-L1c against compiler `c45df60d` in `candidate/evidence/witness.jsonl`).
- **Subject digest:** `sha256:16ca9937353cc5518a2cf6098146ff3f3036137264777e92a9d346020c1941c5` (3 records).
### Subject 2: CNV-17 product_authored_source
- vocabulary terms `product_authored_source` (new); canonical sources `l9.source/artifact-model@1` (changed ledger content: the new `artifacts.product_authored_source` class). Equal to the candidate's prediction (Quantum-L9/.github#359 `docs/candidates/cnv17-product-authored-provenance/evidence/subject.json`). The ledger bytes are `records/registration.diff` at `621fe7c2`, applied verbatim (`git apply --check` clean).
- The class's `digest_basis` resolves to `fixture_ir.schema.yaml#digest_bases.product_authored_file`, an admitted record left unchanged.
- **Subject digest:** `sha256:28c9e9dfcf64a35c7d529489aef11fc0db7b8b2818f649325c0661b8d917584a` (3 records), equal to the candidate's predicted digest.
### Release subject
- The union (`vocabulary_terms [product_authored_source]`, `canonical_sources [l9.source/artifact-model@1, l9.source/ir-catalog@1]`, `schemas [fixture_ir_v2.schema.yaml]`): 6 records, digest `sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90`.
- **Approved semantic tree (candidate):** `semantics/` tree `436f9c6a9930bed519c2e9633514e2b4166cc8ed`, the v3.56.0 candidate's tree plus both subjects. The release-cut commits change no `semantics/` file after it.
- All digests are the canonical-JSON digest of the subject's registration records (`check_admission_closure.py` `digest(Registration(...).records)`, registration `pass`, no gaps), the method ADR-046 used.
## Gate results
- `scripts/validate-semantics.py`: exit 0, no failure line (SC-008 proves this record).
- `check_admission_closure.py --require released`: see the pull request for the verdict at the release-cut head. Registration, release and local validation (`validate-semantics.py`, `make validate`, `make check`) are the in-session obligations. `ci_verification` needs Core's required run bound to the head, which does not run while the pull request's base is not `main`, and `ci_suite:l9-projection-admission` stays unresolved on this repository until Core supplies a trusted test-id universe (skill interim rule A35, Core#447/#486).
- The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1: fixture-ir@2's key is a fixture literal declared by `@2`; CNV-17's class is a declared provenance record shape.
- Phase 2: the compiler binding to `@2` and the engine's adoption of `product_authored_source` are downstream work, not claimed here. No producer run at this head: **NOT RUN**.
- Phases 3 and 4: not claimed.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure (`sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`). Prior release directories are byte-identical, except the ADR-047 entry of `v3.56.0/HASHES.sha256`, which Quantum-L9/.github#371 corrected. The inventory counts **47** ADR records, ADR-047 (Accepted for v3.56.0) included; this candidate adds no ADR. The file was regenerated with the same procedure on `main` `34616cf4` (lane FND-L6), after Quantum-L9/.github#368 and #371 changed `docs/adr/ADR-047-…md` and `docs/adr/README.md`; those two entries and this release's own three records changed, nothing else.
## Admission state
Not admitted. The decision record (naming both subjects) is written by the v3.57.0 finalize. Admission needs the owner's explicit decision for each exact subject and digest above.
