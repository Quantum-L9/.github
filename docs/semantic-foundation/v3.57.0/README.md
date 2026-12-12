# Semantic Foundation v3.57.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for each exact subject. Its decision record is ADR-048, Proposed and not accepted; the executable decision is the AdmissionDecisionPacket `docs/semantic-foundation/v3.57.0/admission-decision.json`: `decision` `admit`, `authority_ref` the owner's ADMIT-SUBJECT comment 7651909924 on Quantum-L9/.github#391 (cryptoxdog, 2026-12-12T12:52:09Z). The release is admitted only when the admission runtime verifies that packet on `main`.
## What this release adds
Two disjoint subjects, stacked on the admitted v3.56.0 (Quantum-L9/.github#358, ADR-047). Each is qualified and decided on its own.
### fixture-ir@2 (CNV-18 option A)
Applies the fixture-ir@2 candidate (Foundation lane FND-L5; issue Quantum-L9/.github#304; candidate Quantum-L9/.github#346, completed by Quantum-L9/.github#356) under operator decision CNV-18, option A.
- `l9.schema/fixture-ir@2` (payload `l9.fixture-ir/v2`), the successor of `l9.schema/fixture-ir@1`: `@1` plus one optional invocation-context term, `idempotency_key: {type: string}`, the Gate transport idempotency key of a Gate action step or interface-action observation. No rule, requirement, enforcement or default changes. `@1` is byte-identical.
- The `l9.fixture-ir/v2` record in `semantics/ir_catalog.yaml`, with transitions that mirror v1's.
- Validator registration (RC-035) and RC-048, which proves `@2` is `@1` plus exactly this delta, plus the reference-suite witnesses for v2.
### CNV-17 product-authored source provenance
Applies `records/registration.diff` of the CNV-17 candidate (Quantum-L9/.github#359, head `621fe7c29e803ae247962dc0fca5aa3c6a2e6ea3`, `docs/candidates/cnv17-product-authored-provenance/`) verbatim, folded into this release by CTO decision FND-A35.
- `semantics/artifact_model.yaml#artifacts.product_authored_source`: a new artifact class, `authority_class: evidence`, for a file a product repository authored itself, in the role its owner-declared `repository_structure` root gives it (`semantic_contract`, `implementation` or `verification`), provenanced only by the raw-byte digest of the committed file at the commit bound to the product topology digest (digest basis `fixture_ir.schema.yaml#digest_bases.product_authored_file`, reused unchanged). Its eight rules keep it from granting authority, from covering compiler-attested paths, and from accepting self-claims or unattested bytes.
- `semantics/vocabulary.yaml#terms.product_authored_source` (`semantic_class: artifact`).
- No existing record is edited; `repository_spec.schema.yaml`, `provenance-and-coordinate@1` and `product_file_resolution` are unchanged.
### Common
No invariant, contract, source class, projection or composition profile, or compiler artifact is added or changed.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler producer run (downstream confirmation) at this head: **NOT RUN**. That is stage 8 (CONFIRM), after admission.
- fixture-ir@2: the compiler binding, `l9-conformance` and `l9-state` adoption of v2 are downstream work (candidate section 5). Q6 of the candidate (whether the reference suite also checks the undeclared-field part of `fixture_ir_adds_no_law_and_is_never_semantic_authority`) stays with the owner, outside this subject.
- CNV-17: the typed nested grammar of `repository_structure.*_roots` is owned by `Quantum-L9/l9-semantic-compiler-engine` and is not declared here; consumer adoption (`_attested_paths`) is downstream work (candidate section 5).
- This release does not claim runtime realization for either subject.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
