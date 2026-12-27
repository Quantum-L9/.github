# Semantic Foundation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. `admission-decision.json` is committed here only after the owner's ADMIT-SUBJECT comment.

## What this release adds

Decision record: ADR-062 (Proposed). Stacked on the v3.66.0 candidate (#478). One entry, `l9.binding/astro-static-website@2`, successor of version 1, which stays as it is.

- It says how a website's routes, pages, content and files reach the target binding: from one document the product owns, named by a contract of a provided capability and bound by digest.
- It says that a static site has no process of its own, so no composition root is owed.
- It takes templated files and copied assets as forms of itself. They are not target bindings.

No website vocabulary, content or design language enters Foundation.

## Owner decisions in this subject

1. Whether a product-owned contract, bound by digest, is the representation of a website. ADR-062 lists the alternatives.

## Outstanding unknowns

- That any site is realized. Independent conformance on the exact emitted source decides it. Owner: `Quantum-L9/l9-conformance` with `Quantum-L9/Website-Bot`.
- Consumers of `binding_catalog` must rebind after admission, because its digest changes.
- Downstream confirmation and consumer activation are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
