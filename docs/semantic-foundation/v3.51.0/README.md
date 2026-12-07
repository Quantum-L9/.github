# Semantic Foundation v3.51.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
Conformance-harness data files (Quantum-L9/.github#306, decision OWN-1 (b)).
- `l9.schema/harness-surface@2` (`semantics/harness_surface_v2.schema.yaml`, `successor_of` @1) for the new id `l9.harness-surface/v2`: @1 plus the optional `data_files`, the product-relative paths of files the harness reads. The harness reads them, so the harness surface owns them.
- Three rules, each at its own lifecycle phase: the path rule (unique, repository-relative POSIX, names a file, never escapes; document-decidable, falsified by RC-035 fixtures h08-h19; a path names a file only if its final segment is not `.` or `..` and survives normalisation unchanged; uniqueness is over canonical path identity, so `docs/x`, `docs/./x` and `docs/y/../x` are one file); emission of only declared files, never inferred (phase 2, compiler); existence, regular file, no symlink, outside the harness root and the raw-bytes sha256 (phase 3, the runner that binds them). No digest is declared, so a declaration never stands in for phase-3 proof.
- `harness_surface.schema.yaml` (@1) is byte-identical. RC-041 proves v2 is v1 plus only this delta.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- The compiler does not yet consume `data_files`; its interim typed unknown `harness_data_files_undeclared` stays until a candidate-only compiler run qualifies the consumer (phase 2/3).
- No ProductTopology change: the surface is still bound by `conformance.harness_surface_ref {ref, digest}`, and the document's own `schema` const selects v1 or v2.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
