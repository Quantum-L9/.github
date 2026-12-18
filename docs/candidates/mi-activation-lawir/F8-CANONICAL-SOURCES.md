# F8 — semantics files the compiler consumes that `canonical_sources.yaml` does not register

**Report only. Nothing was registered or changed to make a check green.**
Foundation `Quantum-L9/.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd`; compiler `Quantum-L9/l9-semantic-compiler-engine@1e332de5d2c415e818a00f81e4f2cd9f6d5ae7bf`.

**Answer: 89 of the 139 files in `semantics/` are not registered in `canonical_sources.yaml`, and the compiler loads all 89.** The 50 registered files are exactly the manifest's `semantic_catalogs` list.

## How the compiler chooses what it reads (observed)

Paths below are relative to `src/l9_semantic_compiler/` in the compiler.

| Mechanism | Evidence | Registry check? |
| --- | --- | --- |
| Manifest path is hard-coded | `engine/registry.py:202` `DEFAULT_COMPILER_MANIFEST_PATH = "semantics/generic_compiler_manifest.yaml"`; loaded at `registry.py:614-616` | no |
| `requires.contracts`, `requires.artifact_schemas`, `requires.compiler_catalogs` loaded eagerly | `registry.py:624-635` | no |
| Source registry named by `compiler_contract.yaml` `inputs.canonical_sources.registry` | `registry.py:637-642` | it *is* the registry |
| Profile catalogs named by `compiler_contract.yaml` `inputs.profiles` | `registry.py:643-650` | no |
| Source artifacts reached through a profile's `canonical_artifact` | `registry.py:914-922` raises `UnresolvedReference("source artifact is not a registered canonical source")` | **yes, only here** |
| `canonical_sources.yaml` named directly | `passes/operator_source.py:17` `REGISTRY_REL = "semantics/canonical_sources.yaml"` | — |

Inferred: [`canonical_sources.yaml`](../../../semantics/canonical_sources.yaml) `canonical_sources_must_be_registered: true` is enforced only for source artifacts. Contracts, compiler catalogs, profile catalogs and schemas come from the manifest or the compiler contract with no registry check.

## The 89 unregistered files, by how the compiler reaches them

Line numbers are in [`generic_compiler_manifest.yaml`](../../../semantics/generic_compiler_manifest.yaml) unless stated.

| Group | Count | Files (manifest line) |
| --- | --- | --- |
| Loaded directly | 1 | `generic_compiler_manifest.yaml` (`registry.py:202`) |
| The registry itself | 1 | `canonical_sources.yaml` (manifest `requires.canonical_sources`, line 10; `registry.py:637-642`) |
| `requires.contracts` | 3 | `compiler_contract.yaml` (69), `projection_engine_contract.yaml` (70), `composition_engine_contract.yaml` (71) |
| `requires.compiler_catalogs` | 5 | `compiler_passes.yaml` (63), `derivation_profiles.yaml` (64), `composition_profiles.yaml` (65), `selector_model.yaml` (66), `selector_model_v2.yaml` (67) |
| `requires.artifact_schemas` | 79 | every `*.schema.yaml` in `semantics/` (manifest lines 73-151), including the IR schemas `fixture_ir` (111), `fixture_ir_v2` (112), `conformance_ir` (113), `harness_surface` (114), `harness_surface_v2` (115), `port_obligation_ir` (116), `implementation_ir` (109), `implementation_ir_v2` (110), and `compiler_receipt` (75), `projection_artifact` (73), `composed_projection` (74) |

Method (observed, reproducible): the registered set is every `path: semantics/<file>` in `canonical_sources.yaml` (50 entries); the unregistered set is `ls semantics/` minus that set (89); each unregistered file was then looked up as a `- <file>` line in the manifest (88 found; the 89th is the manifest itself).

## What this means for this lane

- The candidate `law_ir.schema.yaml` would join the 79 unregistered `artifact_schemas`, which is how every admitted IR schema is carried today. Registering it in `canonical_sources.yaml` would break that convention; leaving it out continues the gap this report names. That is an owner decision, not a lane-local one.
- Every Foundation file this lane's B3 text touches *is* registered: `vocabulary.yaml` (10), `invariants.yaml` (16), `compilation_profiles.yaml` (34), `ir_catalog.yaml` (64), `solver_catalog.yaml` (70), `binding_catalog.yaml` (76), `receipt_catalog.yaml` (112), `error_taxonomy.yaml` (118) — line numbers in `canonical_sources.yaml`.

## Not determined

- **UNKNOWN:** whether every registered file is reachable through some profile; only `projection_profiles.yaml` was traced.
- **UNKNOWN:** whether `compiler_contract.yaml` `inputs.catalogs` and the manifest's `requires.semantic_catalogs` are meant to be read; the compiler code reads neither (`registry.py:624-650`).
- The compiler pins Foundation `88f6f96c` (`product/compiler.py:167`); the helper reported no diff to the manifest, compiler contract or registry between that commit and `56e0bb25`. Not re-run by me.

## Evidence provenance

A read-only helper produced the first census. I re-ran these myself and they matched: `registry.py:202, 612-650, 914-924`, `product/compiler.py:165-176`, `passes/operator_source.py:17`, the 50/139 counts, and the 89-file set difference with its manifest line numbers. The `88f6f96c` diff claim is the helper's alone.
