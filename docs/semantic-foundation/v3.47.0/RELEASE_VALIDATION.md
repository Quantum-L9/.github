# Release Validation v3.47.0
Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-044, 2026-12-03).
## Closure
- **Subject** (from `discover_admission_subject.py` against the v3.46.0 admission commit `acbd296b0714d83000e4262c737e4aa34ace32d3`): projection profile `l9.projection/stage-provider-bindings@2` and schema `stage_provider_bindings_projection_v2.schema.yaml`. No revisions, no unclassified changes, no changed derived coordinates. Every dependency is admitted at the base or is in the subject.
- **Registration**: @2 is defined once, declares `successor_of` @1 with the same class and consumer (PROJECTION-014), uses only `sources`, `selectors` and `output.schema`, resolves every selector in its source, and exactly one registered schema governed by @2 declares `l9.projection.stage.provider-bindings/v2`. No unresolvable declarations.
- **RC-034 DOMAIN-010**: the predecessor digest stays exact, so `stage-provider-bindings@1` is unchanged, and `stage-provider-bindings@2` is named in `DOMAIN_010_LATER_PROFILES`.
- **SC-008** proves this release record: **121** canonical sources, **44** ADRs (ADR-001 to ADR-044), and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
## Rehearsal
The admission gate's downstream run (`check_admission_closure.downstream`) ran at the subject commit `ebd175608124f4f78e493e7d9d29624ab9851a83` (`semantics/` tree `c2780e75b6707d4a3e71322bfde05ae79812c786`) with compiler `Quantum-L9/l9-semantic-compiler-engine@8d2b81b19f974994d1920a69b344a6503a381427` (0.18.0, clean checkout). This is a rehearsal PASS, not admitted.
- Six projections, one per registered source, each returned `result: pass` with empty `unresolved_criteria`. Pinned profile digest: `sha256:82cb3a94666cb3484821e9c1bc71c13760d6d51a7477a4dfd40f19d1dbdee97c`.
- Independent verification passed for all six: bytes, envelope, provenance, coverage, record-preserving selection and payload schema. All 31 negative controls were rejected.
- Two runs were byte-identical (12 files).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical.
## Admission state
Admitted by ADR-044 on 2026-12-03: the repository owner wrote "Approved. Admit v3.47.0: stage-provider-bindings@2 + stage_provider_bindings_projection_v2.schema.yaml, subject sha256:1b5194cdce9f917e1ef1fdfb9d6bac1835ab1d235701af05ca48bd1ebd788184, tree c2780e75, merged head a6f07fd" in session_01FYrDGZqNxLcMEnYvoD6VhW. Approved `semantics/` tree `c2780e75b6707d4a3e71322bfde05ae79812c786`; subject digest `sha256:1b5194cdce9f917e1ef1fdfb9d6bac1835ab1d235701af05ca48bd1ebd788184`. Downstream confirmation on `main` is a separate, later step.
