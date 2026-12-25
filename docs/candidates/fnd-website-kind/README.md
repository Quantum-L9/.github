# Candidate: ProductKind `website` and its static-site target binding

Not admitted. Decision record: `docs/adr/ADR-058-website-product-kind-and-static-site-target-binding.md`.

The number **v3.69.0 is provisional**: it is the first one no open pull request holds, not the release's place in the order. The release follows v3.62.3 (#416) and the compiler releases re-cut above it (from v3.63.0). It is cut from #416's head `80b3dd0c` and uses nothing from #437, #439, #444 or #457.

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

## Regenerating the record

Run from the repository root after merging the release below this one. `V` is the final version, `P` its predecessor. Rename this release's directory and the version named in ADR-058, `README.md`, `RELEASE_VALIDATION.md` and this file first, and commit any `semantics/` merge before measuring.

```bash
V=v3.69.0 P=v3.62.3
python3 - "$V" "$P" <<'PY'
import hashlib, pathlib, re, sys
version, prior = sys.argv[1:]
S = pathlib.Path("semantics")
sha = lambda n: hashlib.sha256((S / n).read_bytes()).hexdigest()
for name in ("capabilities.yaml", "lifecycle.yaml", "receipt_catalog.yaml"):
    p = S / name
    p.write_text(re.sub(r"(- artifact: (\S+\.yaml)\n\s+artifact_id: \S+\n\s+sha256: )[0-9a-f]{64}",
                        lambda m: m[1] + sha(m[2]), p.read_text()))
m = pathlib.Path(f"docs/semantic-foundation/{version}/MANIFEST.md")
files = sorted(S.glob("*.yaml"))
text = re.sub(r"contains \*\*\d+\*\* canonical semantic YAML files:\n(?:- `semantics/.*`\n)+",
              f"contains **{len(files)}** canonical semantic YAML files:\n" + "".join(f"- `{f}`\n" for f in files),
              m.read_text())
adrs = len(list(pathlib.Path("docs/adr").glob("ADR-*.md")))
text = re.sub(r"contains \*\*\d+\*\* accepted ADRs", f"contains **{adrs}** accepted ADRs", text)
m.write_text(re.sub(r"docs/semantic-foundation/v[\d.]+/`, preserved", f"docs/semantic-foundation/{prior}/`, preserved", text))
PY
python3 .claude/skills/l9-projection-admission/scripts/discover_admission_subject.py --checkout . \
  --write-subject docs/candidates/fnd-website-kind/evidence/subject.json
( sha256sum ./semantics/*.yaml ./docs/adr/ADR-*.md ./docs/adr/README.md
  cd "docs/semantic-foundation/$V" && sha256sum ./MANIFEST.md ./README.md ./RELEASE_VALIDATION.md
) | LC_ALL=C sort -k2 > "docs/semantic-foundation/$V/HASHES.sha256"
python3 scripts/validate-semantics.py
```

The subject tree and digest in `RELEASE_VALIDATION.md` are then measured again; the HASHES step runs last, after that edit.
