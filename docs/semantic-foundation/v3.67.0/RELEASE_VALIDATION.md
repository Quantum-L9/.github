# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `809745697c2d93db2449f973d016402b972feedb`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- `semantics/` tree: `d443c1237fae240aac17e71d1c213134e01c1fc8`.
- This candidate changes two canonical sources, `semantics/binding_catalog.yaml` and `semantics/projection_profiles.yaml`, by one new entry each.
- Subject digest with v3.64.0 as the admitted predecessor: `sha256:8401419c8b3cbd27cec9da0735cf6409ffe27dc67fd3e737a329df428af99d33`, by `admission_runtime.derive_subject`, measured on `main` `bd636be8`.

## The subject also holds v3.65.0 and v3.66.0

This candidate is stacked on the v3.66.0 candidate (#478). Both it and v3.65.0 are on `main` without an admission. A subject measured from v3.64.0 therefore holds the items of all three, and admitting this release as measured would admit all three. To decide them apart, decide v3.65.0 and v3.66.0 first. The digest here is then measured again, and holds the two entries of this candidate alone.

If a release below this one changes, it is merged in (never rebased), and the digest and `HASHES.sha256` are measured again. This candidate shares no canonical entry with either.

## Closure

- RC-055 passes, with eight new negative cases for this entry. RC-054 passes with the entry in its list of bindings selected only by name.
- No projection profile, composition, schema or IR selects or names the binding entry.
- `ops/admit-profiles.py check` reports `admissible`, with no gap, for core@3 and both client sites. The tool also wrote the ledger entry.
- **How that check was fed.** Its input is `birth-requirements.json` from l9-semantic-compiler-engine 0.25.0. That command cannot yet run on the sites as they are: it reads binding law at v3.64.0, and it wants a closure built by the compiler, while a website's closure is built in l9-conformance. So each site was compiled from a scratch copy of its topology with three edits: a record naming core@3 as its core profile, binding version 1, and `final_conformance_required: false`. The check reads only the class, the profile name and the scope (kind and archetype). The class and scope are the sites' own. Website-Bot does not declare the profile name yet.
- Both sites meet all five obligations in l9-conformance, graded a rehearsal until this release is admitted: `Quantum-L9/l9-conformance` `docs/campaigns/WB-SCE-CANONICAL-REALIZATION-01/README.md`.

### Observed with l9-semantic-compiler-engine `16083ad82b87ca2de86b3f8c99265b3b35e49ca5`

Two client sites build from this candidate's catalog. Method and results: `docs/candidates/website-realization/README.md`.

## Gate results

- `scripts/validate-semantics.py`: exit 0, observed on this record's tree in session. SC-008 passes for v3.67.0.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
