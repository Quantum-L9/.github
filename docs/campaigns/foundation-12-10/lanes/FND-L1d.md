# FND-L1d — autonomy successors APPLY (Quantum-L9/.github)

Campaign `foundation-12-10`, CTO ASSIGN `[FND-A5]`, Lane 1 P0. The operator authorized this lane
to go ahead of G8; the dependency on G8 concerns numbering only (first ready, first cut). The
builder holds no admission or merge authority.

## Scope

From `origin/main` (`f45e1d34`), on branch `fnd-l1d/autonomy-successors-apply`, apply the merged
#353 candidate (`docs/candidates/autonomy-activation-successors/`) through the
l9-projection-admission PREPARE, QUALIFY and RELEASE CANDIDATE stages:

- register `l9.projection/technical-coordination@2`, `l9.compose/technical-coordination@2` and
  `l9.projection/cursor-governance-operating-plane@3`, with their three payload schemas;
- add the manifest `artifact_schemas` entries and the `DOMAIN_010_LATER_PROFILES` /
  `_COMPOSITIONS` bookkeeping;
- cut one release directory with regenerated HASHES;
- propose an ADR, never Accepted.

## Write paths

- `semantics/projection_profiles.yaml` (appended block only)
- `semantics/composition_profiles.yaml`
- the three new schema files
- `semantics/generic_compiler_manifest.yaml`
- `scripts/validate-semantics.py` (DOMAIN_010 block only)
- `docs/semantic-foundation/<computed>/**`
- `docs/adr/ADR-0NN-*.md`
- `docs/adr/README.md`
- this file

## Decisions resolved without escalation

- **Release number v3.56.0.** Every additive-successor candidate record so far has raised the
  minor version (v3.49.0 through v3.55.0). `ops/admit-profiles.py` raises the patch, but only for
  conformance-profile admissions. The highest release on main is v3.55.0 (admitted), and the
  gate's `release.sequence` requires the single new directory to sort above it. When G8 cuts its
  release, its tool reads the highest directory and follows that.
- **TC@2 schemas re-rendered at this base**, through the compiler's `registered_schema_documents()`
  at compiler `c45df60d`. The descriptors are byte-equal to #353's. Only
  `derivation.candidate_digest` differs, because it binds the authority revision.
- **ADR-047 is Proposed.** SC-008 counts every `ADR-*.md`, so the MANIFEST count includes it and
  says so.

## Acceptance (doc 04 §7)

- The six autonomy records and `bounded_autonomy` are byte-unchanged.
- The successors add exactly the five selectors.
- Compose @2 behavior equals @1.
- `make validate check` exits 0.
- `discover_admission_subject --declared` exits 0.
- `check_admission_closure --require released` reaches RELEASED_CANDIDATE, or stops short only on
  the CI obligations, which are stated.
