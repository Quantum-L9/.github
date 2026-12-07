# Semantic Foundation v3.57.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
U-01, the RepositorySpec `product_binding.product_ref` target, as ruled by the Foundation CTO.
- `l9.schema/repository-spec@1` (`semantics/repository_spec.schema.yaml`, the v3.52.0 candidate, Quantum-L9/.github#320) states a fourth semantic rule, `product_ref_equals_bound_topology_product_id`: `product_binding.product_ref` names the exactly bound ProductTopology's `product.id`, never an identity dimension.
- Grounding: this follows the one admitted equality for a product ref, `semantics/product_kinds.yaml:163` `subject_product_ref_equals_declared_product_id` (`kind_exception_model.binding_requires`), which binds a product ref to `product.id`. `product_topology.schema.yaml` types `product.id` as a `semantic_ref`. No admitted file defines a `l9.product/<name>` form.
- Representation choice the admitted semantics already determine: the rule extends the schema's existing `semantic_rules` list and its recorded disposition, so no new field, type or requirement is added and both byte-pinned witnesses still pass structurally. After the F03 ruling A merge-up (#320 @fc4fddb), `product_ref` itself is not declared: it lies in the undeclared nested grammar (`witness.nested_grammar`, owner the compiler engine), and the rule applies where a seed carries it.
## Lifecycle phases
- Phase 1: nothing new. A product authors `product_ref`; selection demands no realization evidence.
- Phase 2: the rule is checked when the compiler resolves the exact topology binding (it reads the bound topology). No admitted solver evaluates it here: UNKNOWN, owner `Quantum-L9/l9-semantic-compiler-engine`, like the other three rules.
- Phases 3 and 4: not claimed.
## Owner findings
Both vendored witnesses (`ops/fixtures/repository-spec/witnesses/`, bytes unchanged) carry `product_ref` in the undefined `l9.product/<name>` form and do not conform until they carry their topology's `product.id`:
- `cog-rebirth-01-w2.repository-spec.yaml:13`, `product_ref: l9.product/l9-cognitive-runtime`. Owner: Quantum-L9/l9-cognitive-runtime-next (Cog).
- `l9-semantic-compiler-engine.repository-spec.yaml:12`, `product_ref: l9.product/l9-semantic-compiler`. Owner: Quantum-L9/l9-semantic-compiler-engine.
The bound topologies' `product.id` values are not vendored here, so the conforming value for each is UNKNOWN in this repository. The owner reads it from its own `product-topology.yaml`.
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns this schema. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
