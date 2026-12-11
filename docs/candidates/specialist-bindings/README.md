# Specialist bindings — FND-L4 candidate pack (not admitted)

Campaign `foundation-12-10`, lane FND-L4 (`docs/campaigns/foundation-12-10/lanes/FND-L4.md`).
Docs-only candidate evidence. Nothing here edits `semantics/`, admits, or records a disposition.
The apply into shared files (`semantics/domain_consumer_bindings.yaml`,
`scripts/validate-semantics.py`, release records) is the Foundation CTO's, by a later ASSIGN.

## Task 2 — GAR: gar@1 → gar@2

### What is blocked today

`l9.domain-consumer-binding/gar@1` (`semantics/domain_consumer_bindings.yaml`) declares
`predecessor_migration_dispositions` unresolved, blocking `consumer_migration`: the selections
of `gar-architecture-observer@1` and `architecture-intelligence@1` that no bound domain carries
have no disposition, and there is no disposition vocabulary.

The WP-09 receipt `docs/candidates/domain-projection-architecture-v1/evidence/migration_equivalence.json`
is STALE on main (`migration_equivalence.py --check` exits 1 at `1755685`). Regenerated here
from main as `evidence/migration_equivalence.json`, byte-for-byte what that tool writes. gar@1
now has **143** undisposed nodes (667 old, 163 new, 52 added), not 123.

### Disposition vocabulary (proposed; existing admitted meaning only)

| Value | Admitted meaning it reuses |
|---|---|
| `carried` | L9-PROJECTION-001: a profile the successor binding requires or conditionally activates selects the node, or an ancestor, from the same canonical source. |
| `removed` | PROJECTION-014: an exact, declared removal with explicit consumer migration, in the form `breaking_changes.removed_selections` already takes (`cursor-governance-operating-plane@2`). |
| `unresolved` | L9-UNKNOWN-001: no disposition. `predecessor_migration_dispositions` stays unresolved and keeps blocking `consumer_migration`, as gar@1 was admitted. |

No other value is proposed. "Relocated to its owner" (the operating-plane@2 conformance case) has no
gar node to apply to: every gar node's canonical owner is this repository.

### Decision table — OWNER DECISION

Every row is a proposal. The per-node table (143 rows, each with its node, proposed disposition,
rationale and every registered domain profile that would carry it) is
`evidence/gar_dispositions.json`. Bulk recommendation per source class:

| Source class | Nodes | Proposed | Bulk rationale |
|---|---:|---|---|
| `vocabulary` | 45 | removed | Glossary terms and relationship flows read whole; bound domains select the terms their records use; any other term resolves from the ledger on demand. |
| `invariants` | 24 | 4 carried, 20 unresolved | `L9-AUDIT-001` is carried by `contracts-conformance@2`. The whole-ledger read (`$.invariants`) and the named records `L9-AUTONOMY-001..003`, `L9-INTEGRATION-001`, `INV-VALIDATION-MONOTONICITY` need the owner to decide which global law an architect holds. |
| `technology_capabilities` | 11 | removed | Technology registry entries and binding rules: realization, not architecture judgement. |
| `authority_model` | 9 | unresolved | Admission, promotion, publication and product authority; removing it changes what an architect can report about authority (L9-AUTH-002). |
| `capabilities` | 8 | removed | Catalog metadata and realization-model sections; capabilities-dependencies carries the capability records. |
| `product_manifest` | 7 | removed | ProductManifest schema body: compilation input; architecture carries topology and kinds. |
| `repository_registry` | 7 | unresolved | Repository inventory and lifecycle; the lifecycle is in motion (Quantum-L9/.github#348). |
| `technology_profiles` | 5 | removed | Realization-time binding input. |
| `product_kinds` | 4 | removed | Catalog metadata and exception model; architecture carries the kinds. |
| `lifecycle` | 3 | removed | Catalog-level rules. |
| `product_topology` | 3 | removed | Schema metadata (`governed_by`, `purpose`, `type`). |
| `contracts` | 2 | unresolved | `$.outcome_semantics`, `$.derivation`: how conformance outcomes are read; owner chooses removal or a contracts-conformance successor that selects them. |
| `architecture_patterns`, `binding_catalog`, `identity_model`, `port_catalog` | 2 each | removed | Catalog metadata or realization sections. |
| `architecture_rules`, `artifact_model`, `capability_resolution`, `dependency_archetypes`, `node_archetypes`, `requirement_model`, `resolution_model` | 1 each | removed | Catalog metadata (`governed_by`, `authority_classes`). |
| **Total** | **143** | 101 removed, 38 unresolved, 4 carried | |

No registered domain profile other than `contracts-conformance@2` would carry any of the 143
(`would_be_carried_by` is empty on 139 rows), so no further domain change helps without new
domain semantics, which the frozen architecture excludes.

Owner decision needed: accept, amend or reject each class row. Accepted `removed` rows become
the successor's declared removals; any `unresolved` row left keeps `predecessor_migration_dispositions`
unresolved on gar@2.

### gar@2 candidate binding

`gar2_binding.candidate.yaml`: `l9.domain-consumer-binding/gar@2`, `successor_of` gar@1 (bindings
are immutable; successor only). Consumer, entrypoint, predecessors, every other required and
conditional domain, and authority are gar@1's unchanged. The one change is
`contracts-conformance@1 → @2` (carries `L9-AUDIT-001`). `predecessor_migration_dispositions`
stays unresolved until the owner decides the table.

**Blocker for the apply (CTO question raised):** RC-034 hard-codes `@1` for a binding's domain
profiles (`scripts/validate-semantics.py` BINDING-001 and COMPOSE-002, `removesuffix("@1")`), and
`domain_projection_model.yaml` maps `l9.domain/contracts-conformance@1` to profile @1 only. With
the candidate applied, `validate-semantics.py` fails BINDING-001 and COMPOSE-002 for gar@2. The
fallback (gar@2 on `contracts-conformance@1`, `L9-AUDIT-001` stays undisposed) validates clean
apart from the expected SC-008 release-HASHES mismatch, which release sequencing regenerates.

### Predicted subject (reproducible)

```bash
python3 docs/candidates/specialist-bindings/tools/gar_dispositions.py --check
python3 docs/candidates/specialist-bindings/tools/predict_subject.py --scratch "$SCRATCH/gar2" \
  --candidate docs/candidates/specialist-bindings/gar2_binding.candidate.yaml --out "$SCRATCH/subject.json"
```

`evidence/gar2_predicted_subject.json`, discovered against the admitted base
`88f6f96c` (v3.55.0) at main `1755685`: `canonical_sources: [l9.source/domain-consumer-bindings@1]`.
A binding is not one of the nine admission item kinds; the subject is the binding catalog's
canonical source.
