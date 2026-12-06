# Semantic Foundation v3.50.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
Generic dependency target binding (Quantum-L9/.github#305, decision 305-Q1 = (a)).
- `l9.schema/implementation-ir@2` (`semantics/implementation_ir_v2.schema.yaml`, `successor_of` @1) for the new IR id `l9.implementation-ir/v2`: @1 plus the optional `interfaces.public_programmatic_surfaces`, item shape `{id, capability_ref, contract_ref}` taken only from the Cog W2 witness (`Quantum-L9/semantic-compiler-engine` `fea45a69` `docs/evidence/cog-rebirth-01/W2/run1/product/product-topology.yaml:154-157`), and one exact-preservation lowering rule. `implementation_ir.schema.yaml` (@1) is byte-identical.
- `l9.binding/python-dependency-package@1`: a Python target binding that consumes v2 only, applies only to product kind `dependency`, renders installable metadata only through `l9.binding/repository-operations-pyproject@1`, and refuses Gate realization (no Gate SDK transport, registration, composition root or runtime identity).
- Three `ir_catalog.yaml` transitions mirroring v1's: provider-binding-ir and product-manifest-ir to implementation-ir/v2, and implementation-ir/v2 to target-ir.
- RC-040 enforces the above at lifecycle phase 2.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler realization is claimed: stage implementation does not yet emit v2 and no producer run exists (phase 3).
- `implementation_ref` on a public surface and a surface-to-inbound-port cross-reference are not added; each needs its own witness.
- The ProductTopology `interface_entry_list` still has no item shape; only the implementation-ir v2 item is fixed here.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
