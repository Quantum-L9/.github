# Semantic Foundation v3.56.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
WorkflowSpec authority (Quantum-L9/.github#307, RG-07), the outstanding unknown v3.52.0 recorded.
- `l9.schema/workflow-spec@1` (`semantics/workflow_spec.schema.yaml`, payload `l9.workflow-spec/v1`) and `l9.workflow-calculus/global@1` (`semantics/workflow_calculus.yaml`). `implementation_ir.schema.yaml:262` and `implementation_ir_v2.schema.yaml:290` already require a `workflow_spec_digest`, but no canonical source defined a WorkflowSpec.
- Witness (witness only, not an admission source): the compiler consumes both today from its `assumed_admitted_bundle` (`Quantum-L9/l9-semantic-compiler-engine@289ef2366a7401459b5bb95fea433f3991310664`, `authority/admitted/semantic-compiler-foundation/semantics/`, assumption basis `explicit_user_instruction`, baseline `31b4f4f6`). sha256 `a0094d1b…` (calculus) and `547e6e3b…` (schema), vendored byte-identical under `ops/fixtures/workflow-spec/witnesses/`.
- The candidate sources adopt those bytes verbatim, so the lock's assumed digests equal the candidate's and nothing the compiler consumes changes. Both already declare `Quantum-L9/.github` as owner.
- Phase guards kept: a workflow definition is never execution authority, workflow success never implies semantic admission, and receipts are evidence, not authority.
- Positive instance witness: the engine's own WorkflowSpec (`workflow-spec.yaml` at the engine root, 289ef236, sha256 `b3b95a0a…`), which the compiler's `validate-seeds` accepts. It is vendored byte-identical as `ops/fixtures/workflow-spec/witnesses/l9-semantic-compiler-engine.workflow-spec.yaml`. It passes the schema under this repository's existing schema-definition interpreter (`scripts/fixture_conformance_ir.py`, unchanged), and its `calculus_ref` resolves to `l9.workflow-calculus/global@1`.
- No admitted solver evaluates any of the 15 stated rules (5 calculus rules, 4 recovery rules, 6 schema semantic rules), including `calculus_ref_must_resolve`. Each stays UNKNOWN, owner `Quantum-L9/l9-semantic-compiler-engine`. RC-046 requires a recorded disposition for every rule.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- The lock also binds `l9.binding/workflow-spec-to-semantic-compiler-plan@1` and `l9.binding/workflow-stage-context@1`, defined by the engine's `authority/admitted/semantic-compiler-foundation/patches/binding_catalog.patch` (sha256 `025ba02e…`, 832 bytes; base revision `e24c0c2d`, an ancestor of this repository's `main` that differs from our current `binding_catalog.yaml`).
  - Applied verbatim to `bindings`, both entries fail SC-006: `target.technology: l9-semantic-compiler` is not registered in `technology_capabilities.yaml`, neither here nor at `e24c0c2d`.
  - Making them pass would need new meaning (a technology registration) that the patch does not carry, so they are not in this release and nothing was hand-merged.
  - Disposition (Foundation CTO, option 2): the bindings stay compiler-local, blocked on the Quantum-L9/.github#323 identity-collision owner decision; no technology registration is witnessed. `l9-semantic-compiler` is already the `semantic_owner` id at `semantics/authority_model.yaml:61` and `:198`, so registering it as a technology needs that owner decision first. No follow-up PR is opened.
  - Owner: the compiler lane, routed through the Foundation CTO.
- The compiler's lock still records these as assumed. Switching it to this release needs admission first and then a compiler change (phase 2).
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
