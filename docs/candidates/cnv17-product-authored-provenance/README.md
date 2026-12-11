# CNV-17 candidate: product-authored source provenance

Status: **candidate, not registered, not admitted.** Baseline `Quantum-L9/.github@f45e1d3`
(main; v3.55.0 admitted at `88f6f96`, semantics tree `4ab86c4`). This pack changes nothing under
`semantics/` or `docs/semantic-foundation/`. It proposes the smallest Foundation-owned correction for
the gap State's K1 investigation reported, and predicts its admission subject. Operator bar (CNV-17):
reuse admitted meaning first, author only the smallest Foundation-owned correction, no new manifest
architecture, no duplicate ownership, no fabricated provenance, `repository_structure_realized` not
weakened.

## 1. Gap proof against admitted meaning

The consumer requirement is a provenance class that distinguishes product-authored files from
compiler-generated ones: hand-authored is not unprovenanced, and provenanced is not compiler-generated.
The admitted meaning was checked first:

| Admitted record (main `f45e1d3`) | What it says | Why it does not close the gap |
| --- | --- | --- |
| `semantics/artifact_model.yaml:58-65` `compiled_artifact` | Compiler output: `source_refs`, `compiler_version`, `compilation_profile_ref`, `artifact_digest` | The only artifact class for repository files. No class names a file the product authored. |
| `semantics/contracts.yaml:182-213` `l9.contract/derived-artifact@1` | Derived or generated artifacts need generation provenance | Applies to derived artifacts only. A product-authored file is not derived. |
| `semantics/contracts.yaml:361-391` `l9.contract/provenance-and-coordinate@1` | A derived result binds its authoritative inputs and their revisions or digests | Governs the result that consumes sources, which stays unchanged. It does not classify the sources. |
| `semantics/product_topology.schema.yaml:530-548` `product_file_resolution` | A product file ref resolves through one RepositorySpec `source_surfaces.authoritative` entry and is bound by raw-byte sha256 | `applies_to` covers only `conformance.fixture_case_refs` and `conformance.harness_surface_ref`. It is not a provenance class for repository files. |
| `semantics/fixture_ir.schema.yaml:58-64` `digest_bases.product_authored_file` | A product-authored file is bound by `sha256:` + hex sha256 of its raw bytes | A digest basis only. This candidate reuses it unchanged. |
| `semantics/repository_spec.schema.yaml:49-56` `nested_grammar` | Everything below the six top-level keys, `repository_structure.*_roots` included, is undeclared. Its owner is `Quantum-L9/l9-semantic-compiler-engine` (`validate_seed`) | Foundation must not declare that grammar (no duplicate ownership). |
| `semantics/artifact_header_model.yaml:37-45` | A header is a self-claim that grants nothing | A file's own claim is never provenance. |

Consumer evidence: `l9-semantic-compiler-engine@c45df60`
`src/l9_semantic_compiler/product/compiler.py:1502-1554` (`declared_root_failures`, `_attested_paths`)
treats a file as provenanced only when the node artifact manifest attests it. Its docstring
(`:1509-1514`) records a product-owned file as having "no admitted classification record". At
`l9-state@3ec2157` that fails `unprovenanced_root` on `contracts/` (31 of 31 files unattested),
`tests/` (26 of 26) and `src/` (5 of 27). The engine owns its `repository_structure` grammar but not
a global artifact class, so the classification it needs is Foundation's: **genuine gap.**

This narrows FND-L2b's earlier reading ("admitted meaning suffices"). That reading held for the
root grammar, which is the engine's to declare, and for the authoritative semantic surfaces, which
`source_surfaces.authoritative` already names. It did not hold for a global provenance class, which
only `artifact_model.yaml` can own.

## 2. Minimal delta

Two additive records. No existing record is edited, no contract successor is needed, and no schema
changes.

| Record | Change |
| --- | --- |
| `semantics/artifact_model.yaml#artifacts.product_authored_source` | New artifact class, `authority_class: evidence`. Required: `repository`, `commit`, `product_topology_digest`, `path`, `digest`, `role`, `declared_by`. Roles map from the owner-declared roots: `semantic_contract` from `semantic_roots`, `implementation` from `implementation_roots`, `verification` from `validation_roots`. Digest basis: `fixture_ir.schema.yaml#digest_bases.product_authored_file`. Eight rules: see `records/registration.diff`. |
| `semantics/vocabulary.yaml#terms.product_authored_source` | New term (`semantic_class: artifact`). |

The exact bytes are in `records/registration.diff` (base `f45e1d3`).

What was deliberately not changed:

- **`repository_spec.schema.yaml` (no `@2`).** Its `nested_grammar` owner is the engine. The class
  maps from the roots only once the owner declares them at an exact coordinate (rules
  `role_maps_only_from_the_owner_declared_repository_structure_root_that_contains_the_path` and
  `root_grammar_is_owned_by_the_repository_semantics_owner_and_is_not_declared_here`).
- **`provenance-and-coordinate@1`.** It already requires the consuming result to bind its
  authoritative inputs with digests, and a product-authored source record is such an input. It
  carries the requirement unchanged, so no successor.
- **`product_file_resolution`.** Unchanged.

`authority_class: evidence` is the admitted class that attests a declared observation and grants no
authority (`artifact_model.yaml` `authority_classes.evidence`). That is what a provenance record of
committed bytes is, and it matches "carries no authority".

## 3. Predicted subject

Scratch tree: main `f45e1d3` plus the delta, committed as `8c9e870` (never pushed). Semantics tree
`034644cf01cd2516dafdc6d9f26f743bd390fe45`. Scratch successor record cut by
`tools/cut_scratch_release.py` as `v3.56.0`, for prediction only: the number is assigned at
registration, and G8's `v3.55.1` may precede it.

- `discover_admission_subject.py --candidate HEAD` (base `88f6f96`, the admitted v3.55.0) → exit 0,
  `status: pass`. Subject: `vocabulary_terms: [product_authored_source]`,
  `canonical_sources: [l9.source/artifact-model@1]` (`evidence/subject.json`).
- `--declared evidence/subject.json` → exit 0, `status: pass`. No gaps, no undeclared revisions, no
  required dependencies, no unclassified changes (`evidence/declared-closure.json`).
- `scripts/validate-semantics.py` on the scratch tree with the scratch record → exit 0. Without a
  successor record it fails only SC-008, because the release hashes pin the old ledger bytes.
- `check_admission_closure.py --subject evidence/subject.json --require registered` → exit 0,
  verdict `REGISTERED`, registration `pass` with no gaps (`evidence/closure-registered.json`).
  - Inside that run, the semantic validator, `make validate` and `make check` all exit 0.
  - The unresolved obligations are only `ci_verification` and `ci_suite:l9-projection-admission`.
    No CI evidence was supplied for a scratch tree; a real run on the registration head discharges
    them.
- **Predicted subject digest:** `sha256:28c9e9dfcf64a35c7d529489aef11fc0db7b8b2818f649325c0661b8d917584a`
  (3 records, registration `pass`). It is computed as ADR-046 defines it: the gate's own
  `digest(registration(tree, subject).records)`. Scratch semantics tree:
  `034644cf01cd2516dafdc6d9f26f743bd390fe45`. Both bind only this exact delta: any change is a new
  subject (L9-ADMISSION-001).

## 4. Witnesses

`tools/witnesses.py` is a non-normative reference reading of the class. It reads only the
owner-declared roots, the bound topology digest, the committed bytes and the compiler's own
attestation record.

- `python3 -I tools/witnesses.py` builds throwaway repositories and checks the synthetic witnesses,
  all decided as required (`evidence/witnesses.txt`). Results:
  - **Positive:** a State-like hand-authored repository is provenanced as `semantic_contract`,
    `implementation` and `verification`.
  - A compiler-attested path stays `compiled_artifact`.
  - **Negative, hand-written manifest claim:** a repository-authored claim list, even with the
    file's true digest, provenances nothing.
  - **Negative, unattested file:** a file in a root but not committed is unprovenanced. A forged
    record carrying its true digest does not change that.
  - **Negative, digest mismatch:** a record that does not match the committed bytes is
    unprovenanced.
  - **Negative, other cases:** bytes edited after the commit are unprovenanced, and a commit not
    bound to the topology digest decides nothing (unresolved).
- `python3 -I tools/witnesses.py --repo <l9-state checkout>` at `3ec2157`, with topology
  `sha256:6c4084c8…` bound at that commit, gives `evidence/state-witness-3ec2157.txt`:
  - 31 `semantic_contract`, 26 `verification`, 5 `implementation`, 22 `compiled_artifact`;
  - 0 unprovenanced.
  - These are exactly the 31 + 26 + 5 files the engine now reports as unprovenanced.

## 5. What the owners do after admission

- **l9-semantic-compiler-engine:** declare the typed nested grammar of
  `repository_structure.{semantic,implementation,validation}_roots` (list of repository-relative
  directory paths) at an exact coordinate. Then let `_attested_paths` add product_authored_source
  records computed from the bound commit's bytes. Unattested, untracked, modified or
  digest-mismatched files still fail `unprovenanced_root`. `missing_root`, `root_escapes_repository`,
  `not_a_directory`, `empty_root` and `placeholder_only_root` are unchanged, so
  `repository_structure_realized` is not weakened.
- **l9-state:** none. Its RepositorySpec already declares the roots.

## Files

| Path | What it is |
| --- | --- |
| `records/registration.diff` | The proposed ledger delta (`semantics/` only) |
| `evidence/subject.json`, `evidence/discover.json`, `evidence/declared-closure.json` | Discovery and declared-closure outputs on the scratch tree |
| `evidence/closure-registered.json` | `check_admission_closure.py --require registered` report on the scratch tree |
| `evidence/witnesses.txt`, `evidence/state-witness-3ec2157.txt` | Witness outputs |
| `tools/witnesses.py` | Reference reading and witnesses |
| `tools/cut_scratch_release.py` | Scratch successor record for prediction (same inventory rule as `ops/admit-profiles.py cut_release`) |
