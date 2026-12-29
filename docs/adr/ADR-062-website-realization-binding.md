# ADR-062 — A website is realized from one product-owned contract by the successor of its target binding

**Status:** Proposed (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of the release that carries it (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Context

ADR-058 admitted the kind `website` and `l9.binding/astro-static-website@1`, and left its realization a typed Unknown: `site_route_and_page_representation_unadmitted`. Nothing said how a site's routes and pages reach the binding.

`Quantum-L9/Website-Bot` already states both for every site, as a document it owns: the semantic inputs with their owner, revision and digest, and every output file with its pinned template or asset. `Quantum-L9/l9-semantic-compiler-engine` already renders such outputs with two forms, templated text and opaque asset, which it calls bindings in a file of its own. No ledger here admits them.

## What already carries a site

Measured with the compiler at `e4609d5` against v3.64.0 (`bd9cf664`) on the Quantum AI Partners site:

| Step | Existing mechanism | Result |
| --- | --- | --- |
| The product names the document | `capabilities.provides[].contract_refs` of the ProductTopology | resolves |
| The document is bound by digest | a RepositorySpec authoritative source surface with `coordinate` and `digest` | resolves |
| The manifest closes over it | `provenance.target_contract_closure_digest`, `provenance.repository_spec_digest` | ProductManifest resolved, nothing unresolved |
| The IR covers it | `provenance.manifest_digest`, `provenance.repository_spec_digest` | `l9.implementation-ir/v2`, one blocker: `composition_root` |

So the topology, manifest and IR need no new field. Two things are missing, and both belong to the binding: how it reads the document, and who owns the process of a site that has none.

## Decision (proposed)

One new entry, `l9.binding/astro-static-website@2`, successor of `@1`. `@1` is unchanged.

1. **Representation.** A site's routes, pages and files are stated by one product-owned site realization contract. The entry says what names it, binds it and closes it, and the three parts the binding reads: `semantic_inputs`, `outputs`, `routes`. The document is an instance the product owns. Its vocabulary, content and templates stay with the product. A route's path is the one the target serves its page or endpoint at, and a page or endpoint no route declares is refused, so the declared routes and the served pages are one set.
2. **Rendering.** An output is a pinned template with its placeholders filled, or a pinned asset copied byte for byte. These are forms of this binding. They are not target bindings, so no product can select one alone, and the compiler's own names for them carry no authority.
3. **No process.** The entry carries the rule `implementation_ir_v2.schema.yaml` already reads for a `consumer_owned` composition root. A static site has no process of its own; its host serves files.
4. **Freshness.** Every input, template and asset is read only at its declared digest. An input owned by another product, such as an SEO-Bot content package, names that owner. When it changes, the contract no longer matches it and the compile is refused.
5. **Selection.** The entry is selected only when a product names it, as the two other `@2` bindings are.

RC-055 pins all of this and rejects eight new negative cases. RC-054's list of bindings selected only by name gains this one.

## Alternatives

| Alternative | Why not |
| --- | --- |
| Route, page and content elements in a new ImplementationIR version | It would copy Website-Bot's vocabulary into global semantics, and the IR already covers the document by digest |
| One typed reference to the document in a new ImplementationIR version | It repeats what two provenance digests already cover. If the owner wants the IR to name the document itself, this is the change to ask for |
| `interfaces.public_programmatic_surfaces` | ADR-058: a site has no public programmatic contract |
| Admit templated text and opaque asset as target bindings | They have no product kind, so a product could select a renderer with no site law attached |
| Change `@1` in place | An admitted entry would change meaning under the same coordinate |

## What stays Unknown

- **That any site was realized.** `realization.status` is `declared`. Independent conformance on the exact emitted source decides it.
- **Hosting, domain and deployment.** Not selected here.
- **A second site technology.** It needs its own binding.

## Consequences

- A product moves from `@1` to `@2` by naming it.
- The compiler has the emitter for this binding since `16083ad8` (its ADR-0024), behind its pending-admission gate. After admission it needs only its authority pin. `docs/candidates/website-realization/README.md` records the proof.
- No projection profile selects this entry, so no projection changes.
