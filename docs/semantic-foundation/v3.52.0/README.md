# Semantic Foundation v3.52.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
RepositorySpec authority (Quantum-L9/.github#307, decision OWN-1 #307 (a)).
- `l9.schema/repository-spec@1` (`semantics/repository_spec.schema.yaml`, canonical source `l9.source/repository-spec-schema@1`), the structural contract of the seed the compiler already validates as `l9.repository-semantics/v1`. The payload id is unchanged.
- The field rule is the owner grammar and nothing else: `validate_seed` (`validate.py:341-385` at `Quantum-L9/l9-semantic-compiler-engine@fea45a69`) checks the payload id and the six top-level keys, by presence only, so the schema declares exactly `schema` and those six, all required, with no type on any seed key and nothing below them (operator audit R2 F03, ruling A as corrected). The nested grammar and the seed keys' value types are a typed open item (`witness.nested_grammar`: status undeclared, value_types undeclared, owner the compiler engine, product-owned extensions open). The two engine witnesses (vendored byte-identical under `ops/fixtures/repository-spec/witnesses/`) and the `Quantum-L9/l9-state@354a177e` specimen (`ops/fixtures/repository-spec/specimens/`, a mission without statement) are accepted.
- U-01, the `product_binding.product_ref` target, is folded in from Quantum-L9/.github#328 as a typed open item (`witness.product_ref`), not a constraint: "product_ref = bound topology product id; nested grammar undeclared; owner l9-semantic-compiler-engine; candidate citation product_kinds.yaml:163 is exception-scoped and not admitting" (Foundation CTO A38 Q1 (b), under F-AUD-03 ruling A). `subject_product_ref_equals_declared_product_id` is the kind_exception_model binding_requires entry, admitted with v3.21.0 (acceb274): exception-scoped, not admitting. #328 is superseded by this release.
- Three semantic rules both witnesses state (exact topology binding fails closed; no restated product semantics; derived surfaces are never authority). No admitted solver checks them: they stay UNKNOWN, owner the compiler that consumes the seed.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- WorkflowSpec (`l9.workflow-spec/v1`) authority is not part of this release.
- The compiler does not yet bind its seed check to this schema; that needs a candidate-only compiler run (phase 2).
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
