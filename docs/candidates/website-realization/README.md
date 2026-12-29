# Candidate: a website realized from one product-owned contract

Not admitted. Decision record: `docs/adr/ADR-062-website-realization-binding.md`. Release record: `docs/semantic-foundation/v3.67.0/`.

Two new entries: `l9.binding/astro-static-website@2`, described here, and the conformance profile `l9.fixture-profile/core@3`, described in the release record. No schema, IR, kind, archetype, vocabulary or projection profile changes.

## Proof with the real compiler

Compiler: `Quantum-L9/l9-semantic-compiler-engine@16083ad8` (`main`, ADR-0024). Admitted authority: v3.64.0 (`bd9cf664`). Binding catalog: read from this candidate through the compiler's pending-admission gate `l9.semantic-compiler.gate/implementation-ir-v2-pending-foundation-admission@1`. The proof ran at candidate commit `36d2c760`, before this branch took in v3.66.0. The entry is the same at both.

At the stacked revision the gate refuses to run: v3.66.0 adds a technology, and the compiler reads a technology catalog only at its admitted revision (`REVISION_MISMATCH`, "the technology catalog differs at the candidate revision"). After v3.66.0 is admitted and the compiler's authority pin moves, the proof can run at this revision.

```bash
l9-semantic-compiler product-lock --topology product-topology.yaml --repository-spec repository-spec.yaml \
  --workflow-spec workflow-spec.yaml --authority-root <.github clone> \
  --authority-revision bd9cf6641f8cd11837c5abce220381539e862227 --output semantics.lock.yaml
l9-semantic-compiler package-build --source-root . --authority-root <.github clone> --output-dir <out> \
  --pending-admission-gate l9.semantic-compiler.gate/implementation-ir-v2-pending-foundation-admission@1 \
  --candidate-authority-root <this clone> --candidate-authority-revision <this candidate>
```

Two client sites, both in `Quantum-L9/Website-Bot` under `semantic/foundation-aligned/` (Website-Bot #561). They share no client fact.

| | Quantum AI Partners | Scrap Management |
| --- | --- | --- |
| Result | exit 0, `built_unrealized`, `pending_admission` | the same |
| Site files | 44 | 53 |
| Against Website-Bot's current compile path | byte-identical | byte-identical |
| Two clean source roots | byte-identical | byte-identical |
| `astro check` and `astro build`, output unedited | 0 errors, 6 pages | 0 errors, 6 pages |
| SEO-Bot content edited, contract unchanged | refused, digest mismatch, nothing written | not applicable, content is Website-Bot's own |
| SEO-Bot content edited, contract names it | one file changes, the one that reads it | not applicable |

Before this candidate, `package-build` refused both sites, because `@1` declares pages and routes unrepresented and does not say who owns the process.

Not proven here: any deployment. Independent conformance of both sites is recorded in `Quantum-L9/l9-conformance` `docs/campaigns/WB-SCE-CANONICAL-REALIZATION-01/README.md`.

## Impact

| Consumer | Effect of admission |
| --- | --- |
| Products that name another binding | None. The entry is selected only when named |
| `l9.binding/astro-static-website@1` | Unchanged, byte for byte |
| Projection profiles and their consumers | None select this entry |
| Compiler | Authority pin and the coordinates of `binding_catalog.yaml` move. No code change for this binding |
| Website-Bot | Its production path may move to the canonical compile once the compiler with that pin is released |
