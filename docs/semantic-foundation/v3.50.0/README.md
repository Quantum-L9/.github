# Semantic Foundation v3.50.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
Generic dependency target binding (Quantum-L9/.github#305, decision 305-Q1 = (a)).
- `l9.schema/implementation-ir@2` (`semantics/implementation_ir_v2.schema.yaml`, `successor_of` @1) for the new IR id `l9.implementation-ir/v2`: @1 plus the optional `interfaces.public_programmatic_surfaces`, item shape `{id, capability_ref, contract_ref}` taken only from the Cog W2 witness (`Quantum-L9/semantic-compiler-engine` `fea45a69` `docs/evidence/cog-rebirth-01/W2/run1/product/product-topology.yaml:154-157`), and one exact-preservation lowering rule. `implementation_ir.schema.yaml` (@1) is byte-identical.
- `l9.binding/python-dependency-package@1`: a Python target binding that consumes v2 only, applies only to product kind `dependency`, renders installable metadata only through `l9.binding/repository-operations-pyproject@1`, and refuses Gate realization (no Gate SDK transport, registration, composition root or runtime identity).
- Three `ir_catalog.yaml` transitions mirroring v1's: provider-binding-ir and product-manifest-ir to implementation-ir/v2, and implementation-ir/v2 to target-ir.
- A phase-1 `selection` block on the binding. It reads only declared paths: `product.kind`, `product.kind_exception_ref`, `interfaces.actions`, and the Python ecosystem resolved by `technology.language_constraints` containing `technology_capabilities.yaml#technologies[python]` or `build.target_binding_refs` naming this binding. Free-string artifact forms and entry modes do not resolve it. An undecidable predicate is a typed unknown with an owner. `installable_artifact` is realized only through `l9.binding/repository-operations-pyproject@1`, and only when that same ecosystem predicate resolves. A declared kind exception (the hosted-Memory exception) is not selected and keeps `installable_artifact` and `public_programmatic_contract` as unresolved realizations.
- implementation-ir@2 adds one rule: a public surface entry that lacks one of `id`, `capability_ref`, `contract_ref`, or carries any other key, is an unresolved realization, never lowered, truncated or completed.
- RC-040 enforces the contract at phase 2 and the selection at phase 1. The selection is checked over the byte-exact Cog W2 witness relay (`ops/fixtures/python-dependency-package/w2-product-topology.yaml`, sha256 `ad01c86c32abc52767d72e96e6b05eefd7d42de01bea55f06b707379c328531d`, relayed by the Foundation CTO from `Quantum-L9/l9-semantic-compiler-engine@fea45a69`). It is witness evidence, not admitted meaning.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler realization is claimed: stage implementation does not yet emit v2 and no producer run exists (phase 3).
- `implementation_ref` on a public surface and a surface-to-inbound-port cross-reference are not added; each needs its own witness.
- The ProductTopology `interface_entry_list` still has no item shape, and it is not tightened here. A malformed topology entry is caught at lowering as an unresolved realization. Owner of a topology successor: Quantum-L9/.github.
- Cog W2 does not select this binding as relayed. It declares no admitted Python ecosystem: its `python_package` / `python_api` strings are not admitted vocabulary. The result is the typed unknown `python_ecosystem_unresolved`, owned by its semantic owner `Quantum-L9/l9-cognitive-runtime-next`, which can declare the language constraint or the target binding.
- No admitted artifact-form vocabulary exists (`artifact_form_vocabulary_unadmitted`, owner Quantum-L9/.github), so a declared distribution form neither selects nor refuses the binding.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
