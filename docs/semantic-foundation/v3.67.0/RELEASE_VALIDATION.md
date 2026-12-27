# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `36d2c7605abbff234730d7cd4df91f7b94bdce4a`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- `semantics/` tree: `9a51e34527440f5c8026c72f74834df24b156919`.
- This candidate changes one canonical source, `semantics/binding_catalog.yaml`, by one new entry.
- Subject digest with v3.64.0 as the admitted predecessor: `sha256:b8c82b0dfd1b08d8b51e2d2ecc00aa4c607e1660aaf910a391b0fbea09e15db1`, by `admission_runtime.derive_subject`, measured on `main` `c5899802a670359742b71132445a5bec635e25eb`.

## The subject also holds v3.65.0

v3.65.0 is on `main` without an admission, so a subject measured from v3.64.0 holds its 18 items too. Admitting this release as measured would admit both. To decide them apart, decide v3.65.0 first. The digest here is then measured again, and holds the binding catalog change alone.

The same is true of v3.66.0 if FND-COMPOSITIONAL-REALIZATION-01 lands it first: `main` is merged in (never rebased), and the digest and `HASHES.sha256` are measured again. The two candidates share no canonical entry.

## Closure

- RC-055 passes, with eight new negative cases for this entry. RC-054 passes with the entry in its list of bindings selected only by name.
- No projection profile, composition, schema or IR selects or names the entry.

### Observed with l9-semantic-compiler-engine `16083ad82b87ca2de86b3f8c99265b3b35e49ca5`

Two client sites build from this candidate's catalog. Method and results: `docs/candidates/website-realization/README.md`.

## Gate results

- `scripts/validate-semantics.py`: exit 0, observed on this record's tree in session. SC-008 passes for v3.67.0.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
