# Release Validation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `17df77b27919668f9e0a000743f8ff99e7324e63`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- Approved `semantics/` tree: `c9961be4ea9aadf65636058b4d1e2c57b3e62add`.
- Subject digest, with v3.63.0 as the admitted predecessor: `sha256:987c6845ebf448200c79807bbc9bc1ad2d93f454f203153bee64a6f8f002fc4f`, by `admission_runtime.derive_subject`, measured on `main` `1a98aa83a5c71492ea8a5746ebea63de0495783b`, where the runtime resolves v3.63.0 as the admitted predecessor.
- Items (25):
  - 3 new canonical sources: `l9.source/requirement-model@2`, `l9.source/website-archetypes@1` and `l9.source/service-archetypes@1`;
  - 14 changed canonical sources: `affected-strategic-closure-schema@1`, `architecture-rules@1`, `authority-model@1`, `binding-catalog@1`, `compilation-profiles@1`, `domain-consumer-bindings@1`, `product-kinds@1`, `product-topology-schema@1`, `semantic-dependency-model@1`, `strategic-plan-graph-schema@1`, `strategic-plan-revision-candidate-schema@1`, `strategic-planning-episode-schema@1`, `technology-capabilities@1` and `vocabulary@1`;
  - contract `l9.contract/product-kind@1`;
  - schemas `architecture_break_test_projection.schema.yaml` and `architecture_break_test_composition.schema.yaml`;
  - vocabulary terms `website`, `service` and `direct_service_invocation` (new), `consumption_model` and `deployment_model` (changed).
- Declared revisions (5): `contracts:l9.contract/product-kind@1`, `vocabulary_terms:consumption_model`, `vocabulary_terms:deployment_model`, `schemas:architecture_break_test_projection.schema.yaml` and `schemas:architecture_break_test_composition.schema.yaml`. Each only gains values, except the definition of `consumption_model`, which is widened.
- `discover_admission_subject.py`, measured from the same commit, reports `pass` with exactly these items and revisions, no gap and no unclassified change. Every required dependency is admitted or in the subject. Five derivation digests change with `contracts.yaml` and are not subjects.

## When the coordinates change

The values hold while v3.63.0 (tree `df4fd546b830fc64f8b89f1ff216be401998ed04`) is the highest admitted release. If `semantics/` below this release changes first, `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have.

## Content

- Quantum-L9/.github#437 (`c392db71`), #444 (`55fdaa4a`), #460 (`0115e90f`) and #457 (`0310fe6a`) are brought in by ordinary merges on v3.63.0's head `4a1cfb55`. Their semantics are carried whole. The lines they add that differ here are three validator comments that named v3.68.0, the derivation digests, and the parts of RC-055 that the service extends. The release coordinates of ADR-054 and ADR-058 are edited to this release, and the four release drafts are replaced by this record.
- The service part is commit `17df77b2`, on top of the merges.

## Closure

- RC-034 resolves every consumer binding and names those that stay blocked by declared unknowns.
- RC-051 pins requirement-model @1 and @2 and the relations between them.
- RC-055 proves over every admitted kind that each ledger that decides by kind knows it, and pins what a website and a service are. 41 negative cases.
- RC-053 undoes the six service rules of the topology schema and requires the rest to equal v3.63.0's content by digest.
- RC-024, RC-025 and RC-026 pin the Strategic Plan declarations and the whole `strategic_authority` block.

### Observed with l9-semantic-compiler-engine v0.24.0

- `select_target_binding` on this release's catalog returns `python-gate-node@1` for node, `python-dependency-package@1` for dependency and `astro-static-website@1` for website, each the only candidate, and refuses service.
- All 64 projection profiles and the 31 composition profiles over one projection give the same result as on v3.63.0. Nine and one of them are refused on both. The first measurement found that the website rule made `l9.projection/architecture-break-test@1` refuse its source; the two payload schemas above are the repair.
- `product-lock` and `product-build` of two service topologies, with the pins moved in a scratch copy: ADR-059, "Qualified with a real product".

### Added-selection review of coding-agent@2 (owner decision)

`docs/candidates/specialist-bindings/tools/binding_equivalence.py --check` exits 0 on this tree: the committed evidence equals a fresh computation.

- 0 of 33 predecessor nodes (`l9.projection/coding-agent-execution@1`) are missing.
- The bound domains add 134 selections: 119 from source classes that state no authority or identity, and 15 that describe authority (`authority_model`, `actor_registry`, `surface_registry`, `identity_model`).
- Each of the eight bound domains forbids `execution_publication_or_merge_authority_grant`.
- Proposed verdict: the added selections are authority-neutral. The owner's ADMIT-SUBJECT record for this subject is the acceptance.

## Gate results

- `python3 scripts/validate-semantics.py`, observed on this record's tree in session: exit 0, 89 PASS lines, none failing. SC-008 passes for v3.64.0.
- `python3 ops/test-admit-profiles.py`: 27 tests, OK.
- `check_admission_closure.py`: the pull request states the verdict observed at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
