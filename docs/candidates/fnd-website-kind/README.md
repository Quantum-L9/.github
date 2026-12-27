# Candidate: ProductKind `website` and its static-site target binding

Not admitted. Decision record: `docs/adr/ADR-058-website-product-kind-and-static-site-target-binding.md`.

The release record is `docs/semantic-foundation/v3.64.0/`. This change was first cut as v3.69.0 (Quantum-L9/.github#460) on #416's head `80b3dd0c` and is carried there with its semantics unchanged. The proof below was observed on that first cut, with a compiler older than v0.24.0.

## Proof with the real compiler

Compiler: `Quantum-L9/l9-semantic-compiler-engine@933c3c1a` (`origin/main`). Specimen: `Quantum-L9/Website-Bot@71e91ade`, `semantic/foundation-aligned/quantumaipartners_com/`. Everything ran in scratch copies. Command, with `R` the authority revision:

```bash
l9-semantic-compiler product-lock --topology product-topology.yaml \
  --repository-spec repository-spec.yaml --workflow-spec workflow-spec.yaml \
  --authority-root <.github clone> --authority-revision "$R" --output semantics.lock.yaml
```

| # | Compiler | Foundation | Specimen | Result |
| --- | --- | --- | --- | --- |
| 1 | as released | its pin `218057b0` (v3.62.0) | as committed | exit 2, `UNRESOLVED_REFERENCE`, "target ProductKind has no admitted archetype catalog", `kind: unknown` |
| 2 | as released | this candidate | kind declared | exit 2, `REVISION_MISMATCH` |
| 3 | pins moved, no new entry | this candidate | kind declared | exit 2, `UNRESOLVED_REFERENCE`, `catalog: website_archetypes.yaml` |
| 4 | pins moved to #416 | #416 | kind declared | exit 2, `UNRESOLVED_REFERENCE`, `kind: website`, `catalog: null` |
| 5 | pins moved, new entry | this candidate | as committed | exit 2, `UNRESOLVED_REFERENCE`, `kind: unknown` |
| 6 | pins moved, new entry | this candidate | kind declared | **exit 0, `status: generated`**, 13 catalogs locked |

Run 6 also passes the compiler's own `verify_product_lock` with no failure, and `select_target_binding` returns `l9.binding/astro-static-website@1` as the only candidate.

- "Kind declared" is `evidence/specimen-topology.diff`: five values, all following from U-01, U-02 and the binding note. U-03 stays `unknown` and does not block the lock.
- "Pins moved, new entry" is `evidence/scratch-compiler-pins.diff`.

## The compiler change this needs

This release alone cannot make product-lock pass. `src/l9_semantic_compiler/product/compiler.py` at `933c3c1a` holds two closed pins:

1. **Line 212**, `_CANONICAL_AUTHORITY_REVISION`, checked at line 2443: any other Foundation revision is refused. Every admitted release needs this move, together with the changed catalog coordinates in `_CANONICAL_CATALOG_PINS` (line 229) and in `engine/solver_profile.py` line 49.
2. **`_CANONICAL_CATALOG_PINS` keys**, checked at line 2320: a kind whose `archetype_catalog` is not a key is refused. The new entry is `website_archetypes.yaml`. The compiler's convention also lists a catalog first pinned now in `_REPLAY_UNPINNED_CATALOGS`, and needs replay entries for the catalogs whose bytes move.

No kind name, archetype or consumption model is hard-coded on the product-lock path. Later stages do name kinds: `passes/node_birth.py:696` accepts only `node` and `dependency`, and no pass renders a website.

## Existing kinds

Compared between #416 and this candidate with the compiler's own code, on `tests/specimens/l9-state` (Node) and the compiler's own roots (Dependency):

| Compared | Node | Dependency |
| --- | --- | --- |
| Kind entry, archetype closure and selected binding (digests) | identical | identical |
| Set of locked catalogs | identical | identical |
| Locked catalogs whose coordinates move | `product_kinds`, `binding_catalog`, `technology_capabilities`, `compilation_profiles` | the same four |
| `product-build` gate results and unresolved list | identical | identical |
| ProductManifest | only revision, lock path, profile digest and its own digest differ | the same |

Both `product-build` runs exit 2 before and after, for the same specimen-owned reasons.
