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

> **Superseded (FND-L9): do not apply the standalone delta below.** It is incomplete. It adds
> `contracts-conformance@2` to `domain_profile_ids` but leaves the BINDING-001 predicate
> `ref.removeprefix("l9.projection/").removesuffix("@1") not in profiles`
> (`scripts/validate-semantics.py:16640` at main `8dfbd78`), so `contracts-conformance@2` still
> fails BINDING-001. The apply-ready delta is
> `../founder-decisions/FND-L9-apply.diff`. It changes that predicate to
> `domain_profile_ids[ref] not in profiles` and carries gar@2 together with strategic-planner@2.
> With it applied to main `8dfbd78`, RC-034 and RC-034-NEG pass, and only SC-008 and SC-010 fail.
> The rest of this section is kept as #362 wrote it, for provenance.

**Validator delta for the apply (CTO ANSWER [FND-A16]: @2 is primary; the delta is a
shared-file change the CTO folds into the binding apply PR).** Today RC-034 accepts only `@1`
domain profiles in a binding: `_rc034_bindings` builds `domain_profile_ids` from
`DOMAIN_NAMES` at `@1` (BINDING-001), and COMPOSE-002 derives the domain name with
`removesuffix("@1")`. So `contracts-conformance@2` fails BINDING-001, and the cross-domain
references of the bound domains fail COMPOSE-002. The minimal delta is the diff below
(against main `1755685`, `scripts/validate-semantics.py` only, +14/−3):

1. `DOMAIN_BINDING_IDS` gains `l9.domain-consumer-binding/gar@2`.
2. `domain_profile_ids` also maps each successor already declared in `DOMAIN_SUCCESSORS`
   (`contracts-conformance@2`) to its domain name. No new successor is admitted by this.
3. COMPOSE-002 reads the bound domains through that map (`bound_domains`), so a declared
   successor binds its domain. COMPOSE-001 keeps its per-profile keys and so compares
   `contracts-conformance@2`'s own records.

```diff
diff --git a/scripts/validate-semantics.py b/scripts/validate-semantics.py
--- a/scripts/validate-semantics.py
+++ b/scripts/validate-semantics.py
@@ -15512,6 +15512,7 @@ DOMAIN_BINDING_IDS = tuple(
     # host has exactly the surfaces claude-code-cli and claude-code-web. The
     # admitted @1 stays unedited (bindings_are_versioned_and_immutable_once_admitted).
     "l9.domain-consumer-binding/claude-code@2",
+    "l9.domain-consumer-binding/gar@2",
 )
 DOMAIN_BINDING_VERSION = re.compile(
     r"^(l9\.domain-consumer-binding/[a-z0-9-]+)@([1-9]\d*)$"
@@ -16558,7 +16559,11 @@ def _rc034_bindings(
         or []
         if isinstance(r, dict)
     }
-    domain_profile_ids = {f"l9.projection/{n}@1": n for n in DOMAIN_NAMES}
+    domain_profile_ids = {f"l9.projection/{n}@1": n for n in DOMAIN_NAMES} | {
+        f"l9.projection/{n}@{v}": n
+        for n, versions in DOMAIN_SUCCESSORS.items()
+        for v in versions
+    }
     sources = _rc034_source_docs(docs)
     bindings = [b for b in catalog.get("bindings") or [] if isinstance(b, dict)]
     ids = [b.get("id") for b in bindings]
@@ -16809,13 +16814,19 @@ def _rc034_bindings(
             for r in list(requires) + conditional
             if isinstance(r, str)
         }
+        # A declared domain successor binds its domain (DOMAIN_SUCCESSORS).
+        bound_domains = {
+            domain_profile_ids[r]
+            for r in list(requires) + conditional
+            if r in domain_profile_ids
+        }
         for ref in requires:
-            name = str(ref).removeprefix("l9.projection/").removesuffix("@1")
+            name = domain_profile_ids.get(ref, "")
             for other in (
                 _mapping(records.get(name)).get("cross_domain_references") or []
             ):
                 other_name = str(other).removeprefix("l9.domain/").removesuffix("@1")
-                if other_name not in bound:
+                if other_name not in bound_domains:
                     _rc034_fail(
                         path,
                         f"{field}.requires",
```

With the candidate and the delta applied in a scratch clone of main, `validate-semantics.py`
passes RC-034 (including the 47 RC-034-NEG cases) and every other rule except SC-008, the
v3.55.0 `HASHES.sha256` row for `semantics/domain_consumer_bindings.yaml`, which release
sequencing regenerates. One message string, "must declare exactly the seven v1 bindings and
the claude-code@2 successor once each", goes stale with gar@2 added; the CTO may reword it in
the same apply.

**Fallback (kept as an alternative):** gar@2 on `contracts-conformance@1` needs only step 1. It
validates with the same single SC-008 row, and `L9-AUDIT-001` is left to its owner.

### Predicted subject (reproducible)

```bash
python3 docs/candidates/specialist-bindings/tools/gar_dispositions.py --check
python3 docs/candidates/specialist-bindings/tools/predict_subject.py --scratch "$SCRATCH/gar2" \
  --candidate docs/candidates/specialist-bindings/gar2_binding.candidate.yaml --out "$SCRATCH/subject.json"
# the validator delta replaces predict_subject's one-line DOMAIN_BINDING_IDS edit;
# save the ```diff block above as "$SCRATCH/delta.patch":
git -C "$SCRATCH/gar2" restore scripts/validate-semantics.py
git -C "$SCRATCH/gar2" apply "$SCRATCH/delta.patch"
(cd "$SCRATCH/gar2" && python3 scripts/validate-semantics.py)   # only SC-008 fails
```

`evidence/gar2_predicted_subject.json`, discovered against the admitted base
`88f6f96c` (v3.55.0) at main `1755685`: `canonical_sources: [l9.source/domain-consumer-bindings@1]`.
A binding is not one of the nine admission item kinds; the subject is the binding catalog's
canonical source.
