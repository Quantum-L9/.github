# Release Validation v3.66.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). It must not merge before the owner's own ADMIT-SUBJECT record.

## Subject

- Candidate subject commit: `1eb7a4f9a13b40520a6d29a5c2867bd22910915d`, the last commit of this candidate that changes `semantics/`. No later commit changes it.
- Approved `semantics/` tree: `607215233c0b1bd7a8b60eb18af5332ed9edfc14`.
- Subject digest by `admission_runtime.derive_subject`, measured on `main` `c5899802a670359742b71132445a5bec635e25eb`:

| Admitted predecessor | Digest | Holds |
|---|---|---|
| v3.64.0 | `sha256:e2ed8d6f38095ab7acec8138bee5cf784a45e68e342481ca456e5626dc94a76f` | today: v3.65.0 is merged and has no admission record, so its 18 items are part of this subject |
| v3.65.0 | `sha256:a6aba0080a5c196caafb99106ae66069c0f4e6627bfe82f69220e196b57176a3` | once the owner's admission of v3.65.0 is recorded |

- Items this release adds to v3.65.0 (8):
  - 7 changed canonical sources: `l9.source/binding-catalog@1`, `l9.source/compilation-profiles@1`, `l9.source/ir-catalog@1`, `l9.source/product-topology-schema@1`, `l9.source/technology-capabilities@1`, `l9.source/workflow-calculus@1` and `l9.source/workflow-spec-schema@1`;
  - 1 new schema: `implementation_ir_v4.schema.yaml`.
- `discover_admission_subject.py` reports `pass`: no declared revision, no gap and no unclassified change.

## When the coordinates change

If `semantics/` below this release changes first, `main` is merged in (never rebased) and the values above and `HASHES.sha256` are measured again. When v3.65.0's admission is recorded, the second digest applies and nothing here is measured again.

## Closure

- RC-056 passes, with 25 negative cases. It holds the additions to their reference check, `scripts/compositional_realization.py`: 101 of 101 fixture cases, with each declared code falsified by at least one. It proves that implementation-ir@4 is @3 plus the stated delta and that the admitted receipt schema keeps its results.
- `scripts/topology_provider_inputs.py`: 92 of 92 fixture cases.
- RC-053 undoes the additions to the topology schema and requires the rest to equal the admitted content by digest. RC-046 does the same for the workflow ledgers.
- RC-055 requires exactly one target binding for a service and no Gate in it.

### Observed with l9-semantic-compiler-engine v0.24.0 (`e4609d54`)

- The unmodified compiler refuses this revision (`REVISION_MISMATCH`), as it does every release it does not pin.
- In a scratch copy whose pins, stored git objects and catalog copies name the subject commit:
  - Advertising-Bot's core and its service rehearsal compile. All 32 package files equal those built under v3.64.0, once revisions and digests are left out.
  - The service itself, which declares provider inputs, is refused: the compiler does not implement this topology schema revision.
  - 14 of the compiler's own test modules for Node, Dependency, Website, binding selection, composition, workflow and provider inputs: 763 passed, 30 failed, 4 skipped. 26 failures are the topology schema guard above. The other four are records that must move with a pin: two rosters that count or list every binding, and two recorded digests of content that names the revision. No generated behavior differs. On the unmodified compiler, 10 of them gave 562 passed, 4 skipped.
- `docs/candidates/compositional-realization/evidence.yaml` holds the qualification of the five blockers. ADR-061 reads it.

## Gate results

- `scripts/validate-semantics.py`: exit 0, 90 PASS lines, none failing, observed on this record's tree in session. SC-008 passes for v3.66.0.
- `ops/test-admit-profiles.py`: 27 tests, OK.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Release integrity

`HASHES.sha256` inventories every canonical source, every ADR plus the index, and this release's Markdown, by the command in `.claude/skills/l9-projection-admission/references/registration-surfaces.md`. No earlier release record changes.

## Admission state

Not admitted; pending the repository owner.
