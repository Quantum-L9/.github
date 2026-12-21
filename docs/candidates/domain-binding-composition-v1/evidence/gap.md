# Evidence for the gap

Read at `Quantum-L9/.github` main `8f25fd24455a5e57afab437e982a63791dbe0527`. Each row was read
directly; none is inferred.

| # | Finding | Where |
|---|---|---|
| 1 | The composition engine takes projection artifacts and one composition profile, and emits a `composed_projection` | `semantics/composition_engine_contract.yaml:8-27` |
| 2 | The namespaced strategy requires `composes.projection_profile`: one projection profile | `semantics/composition_engine_contract.yaml:56-61` |
| 3 | The subject of a composition is `<composition_profile_ref>#<projection_profile_ref>` | `semantics/composition_engine_contract.yaml:84-90` |
| 4 | A composed projection requires a `composition_profile` with `ref` and `digest` | `semantics/composed_projection.schema.yaml:5-17` |
| 5 | A binding "is not a projection profile" | `semantics/domain_consumer_bindings.yaml:23-27` |
| 6 | Each of the eight domains has its own composition profile over one domain profile | `semantics/domain_projection_model.yaml` (`composition_profile:` per domain) |
| 7 | The only digest rule in the domain model is the profile digest (DOMAIN-009) | `semantics/domain_projection_model.yaml:299-300` |
| 8 | Provenance requires the binding id and binding digest to be recorded | `semantics/contracts.yaml:1433` |
| 9 | No ledger under `semantics/` defines a binding digest | `grep -n -i digest semantics/domain_consumer_bindings.yaml` returns nothing |
| 10 | Compatibility requires members of different claim classes to be kept distinct | `semantics/contracts.yaml:1392`, `:1405` |
| 11 | `claim_class` appears only in `contracts.yaml` (lines 274, 275, 1392, 1405); no envelope or model carries one | `grep -rn -i claim_class semantics/*.yaml` |
| 12 | The compatibility result "is a derived noncanonical artifact"; unresolved inputs remain unresolved in the result | `semantics/contracts.yaml:1397`, `:1391` |
| 13 | The receipt's `operation` enum has `composition`; its `result` enum is `pass, fail, unsat, invalid, unknown`; it has one `profile {ref, digest}` | `semantics/compiler_receipt.schema.yaml:30-63` |
| 14 | No second digest, subject or output form may be defined outside the engine contract | `semantics/projection_engine_contract.yaml:42-44`; `semantics/contracts.yaml:1444` |
| 15 | A receipt specialization must not define unowned global result semantics | `semantics/receipt_catalog.yaml:151` |
| 16 | ADR-033 lists evaluation over a binding's domain set as not established | `docs/adr/ADR-033-domain-projection-architecture-v1.md:91` |
| 17 | The candidate pack of v3.36.0 lists it as an open blocker owned by the compiler | `docs/candidates/domain-projection-architecture-v1/README.md` "Open blockers" |
| 18 | Both binding ledgers are `derivation_allowed: false` | `semantics/canonical_sources.yaml:297-308` |

Observed downstream, outside this repository (not authority):

- `Quantum-L9/l9-semantic-compiler-engine` main `bcc4686`: no file under `src/` references
  `domain_consumer_binding`.
- `Quantum-L9/Cursor-Governance` `governance/authority-bindings/coding-agent-domain-binding.yaml`
  already records a `binding_digest` described as the canonical-JSON digest of the binding
  entry. That is a local convention, which D2 would make canonical or replace.

Not verified here: whether `artifact_model.yaml` could classify the result under an existing
artifact kind. UNKNOWN; an admission lane must check it.
