# Evidence for the gap

Read at `Quantum-L9/.github` main `a30754a60427402fd13bb99114f862acbf783a09`. The pack was
first written at `8f25fd24455a5e57afab437e982a63791dbe0527`; `git diff` between the two shows
no change to any file cited below. Each row was read directly; none is inferred.

| # | Finding | Where |
|---|---|---|
| 1 | The composition engine takes projection artifacts and one composition profile, and emits a `composed_projection` | `semantics/composition_engine_contract.yaml:8-27` |
| 2 | The namespaced strategy requires `composes.projection_profile`: one projection profile | `semantics/composition_engine_contract.yaml:56-61` |
| 3 | The subject of a composition is `<composition_profile_ref>#<projection_profile_ref>` | `semantics/composition_engine_contract.yaml:84-90` |
| 4 | A composed projection requires a `composition_profile` with `ref` and `digest` | `semantics/composed_projection.schema.yaml:5-17` |
| 5 | A binding "is not a projection profile" | `semantics/domain_consumer_bindings.yaml:23-27` |
| 6 | The domain model maps eight domains, each at version 1, to its own composition profile. It does not map `l9.projection/contracts-conformance@2`, which `strategic-planner@2` and `gar@2` bind. That profile's composition profile is `l9.compose/contracts-conformance@2`, found by `composes.projection_profile` | `semantics/domain_projection_model.yaml:64-256` (`composition_profile:` per domain); `semantics/domain_consumer_bindings.yaml:336,361`; `semantics/composition_profiles.yaml:463-469` |
| 7 | The only digest rule in the domain model is the profile digest (DOMAIN-009) | `semantics/domain_projection_model.yaml:299-300` |
| 8 | Provenance requires the binding id and binding digest to be recorded | `semantics/contracts.yaml:1433` |
| 9 | No ledger under `semantics/` defines a binding digest | `grep -n -i digest semantics/domain_consumer_bindings.yaml` returns nothing |
| 10 | Compatibility requires members of different claim classes to be kept distinct | `semantics/contracts.yaml:1392`, `:1405` |
| 11 | `claim_class` appears only in `contracts.yaml` (lines 274, 275, 1392, 1405); no envelope or model carries one | `grep -rn -i claim_class semantics/*.yaml` |
| 12 | The compatibility result "is a derived noncanonical artifact"; unresolved inputs remain unresolved in the result | `semantics/contracts.yaml:1397`, `:1391` |
| 13 | The receipt's `operation` enum has `composition`; its `result` enum is `pass, fail, unsat, invalid, unknown`; it has one `profile {ref, digest}` and a required `producer_identity {compiler, version}` | `semantics/compiler_receipt.schema.yaml:31-66` (operation 31-41, profile 48-52, result 60-66), `:69-73` |
| 14 | "No transport, publisher, index, or consumer may define a second digest, subject, or output form for a projection artifact or its receipt (ADR-021)." The rule names those four parties, not the producer, and covers a projection artifact or its receipt. The provenance contract forbids the same object. Neither names a binding-level result, which is a different kind of artifact | `semantics/projection_engine_contract.yaml:42-44`; `semantics/contracts.yaml:1444` |
| 15 | A receipt specialization must not define unowned global result semantics | `semantics/receipt_catalog.yaml:151` |
| 16 | ADR-033 lists evaluation over a binding's domain set as not established | `docs/adr/ADR-033-domain-projection-architecture-v1.md:91` |
| 17 | The candidate pack of v3.36.0 lists it as an open blocker owned by the compiler | `docs/candidates/domain-projection-architecture-v1/README.md` "Open blockers" |
| 18 | Both binding ledgers are `derivation_allowed: false` | `semantics/canonical_sources.yaml:297-308` |
| 19 | The four derived artifact kinds each require a profile ref: `projection_profile_ref`, `derivation_profile_ref`, `composition_profile_ref`, `compilation_profile_ref`. A binding-level result has none of them | `semantics/artifact_model.yaml:15-65` |
| 20 | The compilation receipt takes its result semantics from `compiler_contract.yaml` | `semantics/receipt_catalog.yaml:180-194` (`result_semantics_source` at 193) |
| 21 | The compiler contract defines composition as combining projections "under an explicit composition profile". It makes an undeclared transformation invalid | `semantics/compiler_contract.yaml:67-69`, `:41` |
| 22 | `failure_semantics`: unresolved source or profile, a digest mismatch, a semantic conflict, an unsupported operation and a missing binding are each `invalid`; only `validation_unknown` is `unknown`; nothing is `fail` | `semantics/compiler_contract.yaml:86-95` |
| 23 | The error taxonomy gives `SEMANTIC_CONFLICT` the result `INVALID` and `UNRESOLVED_SEMANTICS` the result `UNKNOWN` | `semantics/error_taxonomy.yaml:27-32` |
| 24 | Every composition profile declares `conflict_result: invalid` | `grep -c 'conflict_result: invalid' semantics/composition_profiles.yaml` equals the number of profiles |
| 25 | The compatibility contract makes an established authoritative conflict `incompatible` and a missing rule, coordinate or evidence `unresolved`, never `compatible` | `semantics/contracts.yaml:1395-1396` |
| 26 | The operation `resolution` is defined as establishing "a bounded semantic closure or explicit unresolved/incompatible/unsat/ambiguous result" | `semantics/compiler_contract.yaml:96-98` |
| 27 | Activation conditions are defined once and declared per conditional domain. Every one of the ten bindings has at least two conditional domains on `explicit_task_requirement`; `simple-plan@1` has four, `gar@1` and `gar@2` three | `semantics/domain_consumer_bindings.yaml:64-68`, `:363-369`; `evidence/probe.md` |
| 28 | An unresolved coordinate of a binding stays explicit and blocks what it names; `binding_activation` means the binding cannot be activated until it resolves | `semantics/domain_consumer_bindings.yaml:42`, `:69-71`, `:392-393` |
| 29 | The contract allows members at different revisions under "an explicit compatibility declaration between its revisions". No file under `semantics/` or `docs/adr/` defines such a declaration | `semantics/contracts.yaml:1388`; `grep -rn -i 'compatibility.declaration' semantics/*.yaml docs/adr/*.md` returns that line only |
| 30 | Provenance requires the projection and composition engine identity and version, and each contract's "catalog digest". No ledger defines "catalog digest" | `semantics/contracts.yaml:1434-1435`; `grep -rn -i 'catalog.digest' semantics/*.yaml` returns line 1434 and an unrelated `pattern_catalog_digest` |
| 31 | A projection artifact may carry `generated_by {compiler, version}`, covered by its digest | `semantics/projection_artifact.schema.yaml:28-32`; `semantics/projection_engine_contract.yaml:57-59` |

Observations for the owner. Nothing in this pack changes an admitted file.

- **O1.** `scripts/fixture_conformance_ir.py` `schema_violations` applies `required` and
  `properties` only when a descriptor declares `type: object` (lines 257-268). Two admitted
  schemas declare `required` on an `items` block that has no `type`:
  `semantics/composed_projection.schema.yaml:22-25` (`components`) and
  `semantics/compiler_receipt.schema.yaml:44-47` (`inputs`). Through that interpreter a
  composed projection with `components: [null, {}]` is accepted (`evidence/probe.md`). The
  first version of this pack copied the pattern; the candidate schema no longer does.

Observed downstream, outside this repository (not authority):

- `Quantum-L9/l9-semantic-compiler-engine` main `d248848`: no file under `src/` references
  `domain_consumer_binding` or `domain-consumer-binding`
  (`git grep -l -i -E 'domain.consumer.binding' origin/main -- src` returns nothing).
- `Quantum-L9/Cursor-Governance` `governance/authority-bindings/coding-agent-domain-binding.yaml`
  already records a `binding_digest` described as the canonical-JSON digest of the binding
  entry. That is a local convention, which D2 would make canonical or replace.

Not verified here: whether a kind of `artifact_model.yaml` other than the four in row 19 could
classify the result. UNKNOWN; an admission lane must check it.
