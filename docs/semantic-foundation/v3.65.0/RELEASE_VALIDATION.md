# Release Validation v3.65.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `754f2f24402dcdb96a2bb7171f66ebe0edf95853`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- Approved `semantics/` tree: `800e51f7e6acdb088309cf3cb022b86e23bbfd23`.
- Subject digest, with v3.64.0 as the admitted predecessor: `sha256:efefe4004d33decf179eab72e58a5d24c7c92042cf919df4f4215cd145c457fa`, by `admission_runtime.derive_subject`, measured on `main` `cbcbd643bd4c723a6d761eafc4d3ca9818ef1f45`.
- Items (18):
  - 2 changed canonical sources: `l9.source/capability-resolution@1` and `l9.source/domain-consumer-bindings@1`;
  - 4 new projection profiles and 4 new composition profiles: `architecture@2`, `governance@2`, `evidence-provenance@2` and `capabilities-dependencies@2`;
  - 8 new payload schemas, one projection and one composition schema for each.
- `discover_admission_subject.py` reports `pass` with exactly these items, no declared revision, no gap and no unclassified change.

## When the coordinates change

The values hold while v3.64.0 is the highest admitted release. If `semantics/` below this release changes first, `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again.

## Closure

- RC-034 passes, with 54 negative cases. It pins the four version 1 projections and compositions by digest, and requires each successor to add exactly its declared sections.
- The first draft of `governance@2` carried the two excluded `authority_model` sections; RC-034 refused it under DOMAIN-007. That is why five selections stay open.

### Observed with l9-semantic-compiler-engine v0.24.0 (`7bae74825690c3d70cb4fb6036387221ce348e3a`)

`docs/candidates/gar3-domain-successors/tools/render.py`:

- `--check`: the eight payload schemas equal a fresh compiler rendering, apart from `derivation`, which names temporary commits.
- `--produce`: each new profile projects and composes with every receipt `pass`, no unresolved criterion, and byte-identical output on a second run.

The two version 1 profiles that select `capability_resolution` and have a composition, `architecture-intelligence@1` and `capabilities-dependencies@1`, still project and compose with `pass`. `semantic-compiler-core@1` and `stage-semantic-resolution` @1 and @2 are refused on this tree and on v3.64.0 alike.

## Gate results

- `scripts/validate-semantics.py`: exit 0, 89 PASS lines, none failing, observed on this record's tree in session. SC-008 passes for v3.65.0.
- `ops/test-admit-profiles.py`: 27 tests, OK.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
