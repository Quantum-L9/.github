# Release Validation v3.67.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `fdf611dbe6bb985e11d7023ca453ce50f42df8f5`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- `semantics/` tree: `32a0b0dace1bbcaf320f735a3b5af53849dc2613`.
- This candidate changes one canonical source, `semantics/binding_catalog.yaml`, by one new entry.
- Subject digest with v3.64.0 as the admitted predecessor: `sha256:e0fd44316c2113f4a8493fea387cd1ea99cf25c6f595da46bd4753f64a3cb68d`, by `admission_runtime.derive_subject`, measured on `main` `c5899802a670359742b71132445a5bec635e25eb`.

## The subject also holds v3.65.0 and v3.66.0

This candidate is stacked on the v3.66.0 candidate (#478), and v3.65.0 is on `main` without an admission. A subject measured from v3.64.0 therefore holds the items of all three, and admitting this release as measured would admit all three. To decide them apart, decide v3.65.0 and v3.66.0 first. The digest here is then measured again, and holds the binding catalog change alone.

If a release below this one changes, it is merged in (never rebased), and the digest and `HASHES.sha256` are measured again. This candidate shares no canonical entry with either.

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
