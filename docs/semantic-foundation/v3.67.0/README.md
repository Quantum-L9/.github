# Semantic Foundation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

Two entries, both needed before a website can be compiled and judged on admitted law.

**1. `l9.binding/astro-static-website@2`**, successor of version 1, which stays as it is. Decision record: ADR-062 (Proposed).

- It says how a website's routes, pages, content and files reach the target binding: from one document the product owns, named by a contract of a provided capability and bound by digest.
- It says that a static site has no process of its own, so no composition root is owed.
- It takes templated files and copied assets as forms of itself. They are not target bindings.

**2. `l9.fixture-profile/core@3`** in the `admitted_profiles` ledger: the core conformance profile of a static client website. Its body belongs to `Quantum-L9/l9-conformance` (`bffaffca48e53336b4b1b7de6663f520e511039b`, `l9_conformance/catalog/fixture-profile-core-3.yaml`, `sha256:e19dbb8f855edcadc4969b15d075f821b569462f196bd46ac462f174345e4ca9`). It holds five obligations, each an existing law of `product_kinds.yaml` or `website_archetypes.yaml`, and adds no law.

No website vocabulary, content or design language enters Foundation.

## Owner decisions in this subject

1. Whether a product-owned contract, bound by digest, is the representation of a website. ADR-062 lists the alternatives.
2. Whether to accept the two rulings inside core@3: the verification class of each of its five obligations, and the kind and archetype requirements it leaves out. l9-conformance ADR-004 gives the reasons.

The two entries do not depend on each other. If one is declined, it is removed and the digest is measured again.

## Outstanding unknowns

- That any site is realized. Independent conformance on the exact emitted source decides it. Owner: `Quantum-L9/l9-conformance` with `Quantum-L9/Website-Bot`.
- Consumers of `binding_catalog` must rebind after admission, because its digest changes.
- Downstream confirmation and consumer activation are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
