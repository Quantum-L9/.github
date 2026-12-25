# ADR-058 — Website is a ProductKind, realized by one static-site target binding

**Status:** Proposed for semantic-foundation v3.64.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject of that release (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket, committed only after the owner's ADMIT-SUBJECT record.

## Context

`Quantum-L9/Website-Bot` states the Quantum AI Partners website as three Foundation roots (`semantic/foundation-aligned/quantumaipartners_com/`). The compiler refuses to lock it: "target ProductKind has no admitted archetype catalog". The specimen names two causes owned here: no ProductKind for a client website (U-01), so no archetype (U-02). It also records that no target binding realizes a static website.

## Why no existing kind fits

ADR-011 decides kind by canonical consumption and deployment, and by nothing else. Each existing kind was tested on those two facts first.

| Question | Node | Dependency | A client website |
| --- | --- | --- | --- |
| Canonical consumption | `remote_invocation` through canonical Constellation communication | `local_composition` inside another product | a person's browser retrieves public pages |
| Canonical deployment | `independent_runtime` with its own identity, health and Gate admission | `consumer_bound_artifact` | files published at an origin |

- **Node plus an archetype:** refused by `product_kinds.yaml#kinds.node`. Its definition and `requires` demand Constellation communication, Gate-routed work, runtime identity and runtime admission. A static site has none.
- **Dependency plus an archetype:** refused by `kinds.dependency`. `requires` demands an installable artifact with a public programmatic contract, and `forbidden` names remote invocation as canonical consumption. A site is not installed into a consumer.
- **An archetype that bends either kind:** refused by `global_rules.archetype_specializes_kind_without_redefining_kind`.
- **A product-kind exception:** it binds one exact product and cannot displace `installable_artifact` or `public_programmatic_contract` (`kind_exception_model.protected_requirements`). A site has neither, and every client site would need its own exception.

## Decision (proposed)

1. **Kind `website`:** consumption `public_web_retrieval`, deployment `published_site_artifact`. It has product and release identity, and no runtime or Constellation identity. It is forbidden Gate registration and may not be another product's capability endpoint. It requires no architecture pattern, because no admitted pattern describes a published site and none is needed to resolve the kind.
2. **Archetype `l9.website-archetype/static-client-site@1`** in the new ledger `semantics/website_archetypes.yaml`. No L9-owned code runs when a page is requested. It requires conformance class `core`, as every Dependency archetype does.
3. **Target binding `l9.binding/astro-static-website@1`**, the only target binding for the kind, so the compiler selects exactly one. Its technology is `astro`, now registered.

Rule `l9.arch-rule/product-kind-website@1`, the vocabulary term `website`, one guarantee of `l9.contract/product-kind@1`, the source registration, the two stages that resolve archetypes, and the invalidation edges carry the kind through every ledger that decides by kind. RC-055 fails if any admitted kind is missing from one of them.

## What stays Unknown

- **Realization.** `l9.implementation-ir/v2` has no route, page or content element. Neither has `l9.implementation-ir/v3` (v3.63.0), which this binding does not read. The binding therefore states `realization.status: unknown`. Selecting it does not claim that a site can be generated from it.
- **Astro capabilities.** Only two are registered, both from Astro's documentation, read 2026-12-24. File-based routes: "Astro leverages a routing strategy called file-based routing" (docs.astro.build/en/basics/astro-pages/). Static prerendering: "By default, your entire Astro site will be prerendered, and static HTML pages will be sent to the browser." (docs.astro.build/en/guides/on-demand-rendering/). Every other capability is absent, which `technology_capabilities.yaml` reads as not assumed.
- **Hosting.** No hosting provider, domain or deployment is selected.
- **The site's own facts.** Its capability effect class (specimen U-03), content, claims, contracts and conformance belong to `Quantum-L9/Website-Bot`.

## Choices that need the owner's eye

- **Astro rather than plain HTML.** The binding's target is what Website-Bot builds and publishes: its template sets `output: "static"` and declares the framework `astro`. A second site technology needs a second binding, and then the product names the one it uses.
- **Declared revision.** `l9.contract/product-kind@1` gains one guarantee. Nothing it guaranteed changes.

## Subject

This decision is one part of release v3.64.0, which has one subject: the union of its parts. `docs/semantic-foundation/v3.64.0/RELEASE_VALIDATION.md` states the release's commit, tree, digest and predecessor, once.

| Item | Value |
|---|---|
| Release | v3.64.0 |
| Predecessor | v3.63.0 (Quantum-L9/.github#461) |
| This decision's part | kind `website`, the new source `l9.source/website-archetypes@1`, `l9.binding/astro-static-website@1`, technology `astro`, and the ledger entries the decision names |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

## Consequences

- Node, Dependency and the Memory exception are unchanged, record for record.
- The compiler needs a change of its own before any product can use this: its authority pin, and a pin for the new catalog. `docs/candidates/fnd-website-kind/README.md` states it.
- The admitted stage projection profiles select the Node and Dependency archetype catalogs and stay byte-identical. A projection consumer that needs website archetypes needs successor profiles, which this release does not add.
- SDK remains unresolved. ADR-011's reading that two kinds are admitted holds until this record is admitted.
