# Release Validation v3.68.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `b3ad7719e2ef90e18e29aaeab6ab8d29e7cca782`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- `semantics/` tree: `b298f0540bd296e42a0590e78591b05b699f7e3b`.
- Subject digest with v3.67.0 as the admitted predecessor: `sha256:77bea9b7040a55a41096ab0b877dcd4d43e9bb4869a25bf7c4d1dd9ef656a8c7`, by `admission_runtime.derive_subject` with that predecessor supplied (`Quantum-L9/.github` #479 head `2ee81a3077545375771210a2a9124f0e165dbdc4`, its subject commit `809745697c2d93db2449f973d016402b972feedb`).
- Items (5): the changed canonical source `l9.source/domain-consumer-bindings@1`, one new projection profile, one new composition profile and two new payload schemas.

## When the coordinates change

v3.65.0, v3.66.0 and v3.67.0 are not admitted. The values hold only if v3.67.0 is admitted at the subject above, after the two before it. If its `semantics/` changes, or the owner decides this release without it, the base is merged in (never rebased) and the values above and `HASHES.sha256` are measured again before the owner is asked.

## Closure

- RC-034 passes, with 58 negative cases. It pins version 2 of the projection and the composition by digest.
- Predecessor equivalence, computed by `docs/candidates/specialist-bindings/tools/binding_equivalence.py` on the registered `pr-audit@2`: 96 predecessor nodes, 0 missing, 130 added.

### Observed with l9-semantic-compiler-engine v0.24.0 (`7bae74825690c3d70cb4fb6036387221ce348e3a`)

`docs/candidates/gar3-domain-successors/tools/render.py --member contracts-conformance@3`:

- `--check`: the two payload schemas equal a fresh compiler rendering, apart from `derivation`, which names temporary commits.
- `--produce`: the profile projects and composes with 8 receipts, every one `pass`, no unresolved criterion, and byte-identical output on a second run.

## Gate results

- `scripts/validate-semantics.py`: exit 0, observed on this record's tree in session. SC-008 passes for v3.68.0.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
