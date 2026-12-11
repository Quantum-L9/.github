# gar@1 → gar@2 dispositions: derivation against admitted reference paths

Status: **derivation, not registered, not admitted.** Foundation lane FND-L2e, CTO ASSIGN FND-A48.
Docs only. This pack edits nothing under `semantics/` and decides no disposition. It reads
Quantum-L9/.github#362's inputs and the admitted ledgers on main `8dfbd78` (v3.56.0 admitted;
`semantics/` tree `8c8de16`, the tree ADR-047 approves; regenerated on main `34616cf`, tree `436f9c6`, with identical rows), and replaces #362's node-by-node owner
table with a derivation.

**Convergence (FND-L9):** #362's files are carried into this PR byte-identical from its frozen
head `e232eb9c` (`../README.md`, `../gar2_binding.candidate.yaml`, `../evidence/`, `../tools/`;
`tools/gar_dispositions.py --check` reports `current`). Since then, `../README.md` has gained one
banner marking its standalone validator delta superseded (Codex review on #375). Its other bytes
are unchanged. This PR is the single gar@2 candidate:
#362's binding draft, RC-034 validator delta, predicted subject and proposed vocabulary stand as
written there; its per-node decision table is superseded by this derivation. #362 is closed as
superseded.

Principle (founder): preserve GAR's architectural reasoning and its access to applicable canonical
law, without carrying legacy projection contents.

Reproduce from the repository root of a full-history checkout (writes nothing):

```
python3 -I docs/candidates/specialist-bindings/gar-derivation/tools/derive.py > gar_derivation.json
python3 -m unittest discover -s docs/candidates/specialist-bindings/gar-derivation/tests
```

`gar_derivation.json` is that output. It holds every one of the 143 rows with its derived
disposition, basis and file:line citation. The output depends only on the pack files, the old
receipt at `c908eca` (on main) and the `semantics/` tree it records as `inputs.semantics_tree`;
it records no checkout head, so main and this branch (same `semantics/` tree) regenerate it
byte-identically. `tests/test_derive_reproducible.py` asserts that, and fails, naming both trees,
when the `semantics/` tree moves (L9-COORD-001).

## 1. Reconciliation: 123 vs 143

| Receipt | Ref | Old nodes | New nodes | Added | Undisposed |
| --- | --- | ---: | ---: | ---: | ---: |
| WP-09 (`domain-projection-architecture-v1/evidence/migration_equivalence.json`) | `c908eca` (2026-11-11) | 642 | 163 | 52 | **123** |
| Regenerated (#362 `evidence/migration_equivalence.json`) | main `1755685` | 667 | 163 | 52 | **143** |

**The delta is +20 and −0. All 20 are `invariants`; every other source class is unchanged.**

A gar@1 predecessor selects the whole invariants ledger (`$.invariants`). Five invariant records
were added to `semantics/invariants.yaml` after the old receipt. Each one adds its record node to
`old_nodes` (5 × 5 = +25: 642 → 667) and its four leaf fields (`id`, `owner`, `scope`, `statement`)
to the undisposed set (5 × 4 = +20: 123 → 143). New nodes (163) and added (52) are unchanged, and
nothing left the set.

| Record | Introduced by |
| --- | --- |
| `L9-INTEGRATION-001` | `360c5d3` (integration accountability, v3.37.0) |
| `L9-AUTONOMY-001`, `-002`, `-003` | `7418bd5` (bounded decision autonomy, v3.38.0) |
| `L9-AUDIT-001` | `f3bd184` (independent audit, auditor-execution@1) |

All three commits come after `c908eca` (`reconciliation.invariants_added`, `after_old_receipt: true`).

## 2. Derivation

### Admitted reference paths a gar binding can use

| Mechanism | Declared | What it can carry for gar@2 |
| --- | --- | --- |
| Exact-id selector (`l9.selector` equality filter) | `semantics/selector_model_v2.yaml:23` | A record a bound domain profile selects by id. gar@2's bound domains select **40 of the 45** global invariants this way, including every invariant any contract cites. |
| `reference_closure` (selector v2, admitted v3.55.0) | `semantics/selector_model_v2.yaml:27`; scope `:37`, one hop `:36` | Only `contracts.source_invariants` → `invariants`, by id, inside the profile that declares it. Its users are `auditor-execution@2` and `strategic-planner-value@2`, and **neither is a gar-bound domain**. Every contract-cited invariant is already carried by exact id, so it would add nothing even in a bound domain. |
| Binding scope | `semantics/domain_consumer_bindings.yaml:32` (`a_binding_selects_domain_projection_profiles_only`) | A binding cannot bind a non-domain profile such as `technical-coordination@2` or `auditor-execution@2`, nor read a source directly. |

No admitted contract or source exposes any of the uncarried records to a gar binding by any other
path.

**Result:** no row is carried by reference today. `carried_by_reference` is also not expressible.
No admitted record defines a migration disposition value at all: `carried`, `removed` and
`unresolved` are #362's proposal, and gar@1 has only the `predecessor_migration_dispositions`
coordinate (`domain_consumer_bindings.yaml:130`). That is G2.

### The 38 rows #362 left unresolved

| Rows | Derived | Basis |
| --- | --- | --- |
| `invariants $.invariants` (1) | unresolved, G1 | It reduces to five records. The other 40 ledger records are carried by exact id in bound domains (`coverage`). |
| 5 records: `L9-AUTONOMY-001..003`, `L9-INTEGRATION-001` (4 fields each), `INV-VALIDATION-MONOTONICITY` (3) (19) | unresolved, G1 | Admitted global law (`invariants.yaml:218` for INV-VALIDATION-MONOTONICITY). No bound domain selects them, and no contract cites them, so `reference_closure` cannot reach them. Their only selectors are non-domain profiles (`technical-coordination@1/@2`, `auditor-execution@1/@2`); INV-VALIDATION-MONOTONICITY has none. |
| `authority_model` (9) | unresolved, G1 | Canonical authority sections. Bound domains select 6 other sections (`governance@1`). `reference_closure` does not apply to this source class. |
| `contracts $.outcome_semantics` (1) | unresolved, G1 | How contract outcomes are read: an interpretive rule (`contracts.yaml:22`). |
| `contracts $.derivation` (1) | **removed** | SC-004 bookkeeping (source digest and count, `contracts.yaml:12`). Not law and not needed by GAR. |
| `repository_registry` (7) | unresolved, G3 | Inventory and lifecycle. The lifecycle is an open owner decision (#348). |

### The 101 rows #362 proposed as `removed`

Re-checked against the same principle:
- **92 stay removed.** They are catalog metadata (`governed_by`, `purpose`, `type`, `catalog_status`),
  realization inputs (technology registry and profiles, the ProductManifest schema body, binding
  catalog), or glossary terms and relationship flows. None is a rule GAR needs, and none has a
  canonical successor GAR needs.
  - Finding on #362's vocabulary rationale ("any other term resolves from the ledger on demand"):
    that is not an admitted access path. The removal is justified because terms are definitions,
    not law, not by on-demand access.
- **9 move to unresolved (G1).** They are rule-bearing sections of canonical ledgers that
  architecture judgement reads, with no admitted path from a bound domain:
  - `artifact_model $.authority_classes`
  - `product_kinds $.kind_exception_model`
  - `lifecycle $.global_rules`, `$.state_semantics`, `$.lifecycle_relations`
  - `architecture_patterns $.validation_rules`
  - `capabilities $.catalog_authority_boundaries`, `$.state_dimension_rules`, `$.effect_class_model`

  The judgement is listed in `tools/derive.py` (`LAW_BEARING_REMOVED`) so it can be reviewed.

### Tally

| Derived | Rows | vs #362 |
| --- | ---: | --- |
| carried | 4 | unchanged (`L9-AUDIT-001` by `contracts-conformance@2`) |
| removed | 93 | 101 − 9 law-bearing + 1 (`contracts $.derivation`) |
| unresolved | 46 | 38 − 1 + 9: G1 39, G3 7 |
| carried by reference | 0 | no admitted reference path reaches any row |
| **Total** | **143** | |

### Required domain profile change: `contracts-conformance@1` → `@2` (FND-L9, CTO M-ASN-FND-06)

| Field | Value |
| --- | --- |
| Change | `requires`: `l9.projection/contracts-conformance@1` (gar@1, main `8dfbd78` `semantics/domain_consumer_bindings.yaml:117`) → `l9.projection/contracts-conformance@2` (`../gar2_binding.candidate.yaml`) |
| Settled by | ADR-043 D12 (v3.46.0): `contracts-conformance@1` is non-producible after v3.46.0; new production uses @2; consumers re-bind at admission. ADR-043 "Consumer re-bind readiness" lists `.github` binding `gar@1` (`:117`) with re-bind step "`gar@2` naming @2". |
| Selection change | ADR-043 D6: @2 is `successor_of` @1 with the same sources, selectors and forbidden set, plus `$.invariants[?(@.id=="L9-AUDIT-001")]` (`semantics/projection_profiles.yaml` @1 `:3284`, @2 `:3463`). Every @1 node stays selected. The one added node is why `L9-AUDIT-001`'s 4 rows derive `carried` (§Tally). |
| Validator | RC-034 maps @2 to the same domain record (`DOMAIN_SUCCESSORS`). The binding-side successor resolution is the CTO's shared-file apply (`../../founder-decisions/FND-L9-apply.diff`). |
| Owner decision | None. It is settled by an admitted record. |

## 3. Residue (owner decisions), by semantic concern

### G1: canonical law GAR reads that no bound domain carries (39 rows)

The five invariant records and the whole-ledger read, nine authority_model sections, contract
outcome semantics, and nine rule sections of `artifact_model`, `product_kinds`, `lifecycle`,
`architecture_patterns` and `capabilities`.

**Recommendation:** carry them by exact id or exact section in domain successors, using the
admitted selector grammar only. No new selector, vocabulary or domain. Each record goes into the
successor of the domain whose scope already covers its concern:
- `governance@2`: the five invariants, the authority_model sections, `artifact_model $.authority_classes`
  and `contracts $.outcome_semantics`;
- `architecture@2`: `product_kinds $.kind_exception_model`, the lifecycle rules and
  `architecture_patterns $.validation_rules`;
- `capabilities-dependencies@2`: the three capabilities sections.

gar@2 then binds those successors, and its G1 rows become `carried`.

**Consequences:**
- Up to three domain successors (PROJECTION-014), each with a re-rendered payload schema, plus
  the RC-034 successor mapping #362 already proposes.
- Other bindings keep their `@1` domains unchanged.
- A larger admission subject.

**Alternative:** accept removal. That drops GAR's access to bounded-autonomy and integration law
and to authority rules (L9-AUTH-002), contrary to the principle, so it is not recommended.

### G2: migration disposition semantics (all rows)

No admitted disposition vocabulary exists. `carried_by_reference` is not expressible, and #362's
three values are a proposal.

**Recommendation:** admit #362's three values unchanged as binding-migration dispositions, with
`carried` defined as "selected by a bound domain profile by exact id, or by an admitted reference
closure in that profile". This covers reference carriage without a fourth value.

**Consequence:** a vocabulary addition and a `predecessor_migration_dispositions` shape in
`domain_consumer_bindings.yaml`, needed by every binding with that coordinate (gar@1, and
`strategic-planner@1` at `:164`).

### G3: repository inventory and lifecycle (7 rows)

`repository_registry` `$.repositories`, `$.repository_lifecycle`, `$.global_rules`, `$.aliases`,
`$.does_not_own`, `$.downstream_obligations`, `$.purpose`.

**Recommendation:** decide with #348 (the registry lifecycle).
- Carry `$.repositories`, `$.repository_lifecycle`, `$.global_rules` and `$.downstream_obligations`
  through `architecture@2`, since the cross-repository architecture judgement reads them.
- Remove `$.aliases`, `$.does_not_own` and `$.purpose` as metadata.

**Consequence:** gar@2's `consumer_migration` stays blocked until #348 settles the lifecycle shape.
