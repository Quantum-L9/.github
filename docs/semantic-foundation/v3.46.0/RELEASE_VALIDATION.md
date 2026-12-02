# Release Validation v3.46.0
Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-043, 2026-12-02). Admission takes effect at the `main` commit that merges Quantum-L9/.github#299.
## Closure
- **RC-037** checks `l9.projection/auditor-execution@1`. The profile exists once, is a runtime profile for `Cursor-Governance`, and selects by exact id 23 global invariants, 14 global contracts (closed over their `source_invariants`) and 4 `authority_model` sections. Every selected ledger is registered as canonical and projectable. All five forbidden categories resolve to criteria declared in `forbidden_constraints.definitions`, so none is unresolved. Exactly one registered payload schema governs `l9.projection.auditor-execution/v1`. No composition profile composes the profile. `l9.contract/independent-audit@1` cites `L9-AUDIT-001`. The profile entry is pinned by canonical-JSON digest. **RC-037-NEG**: all 30 mutations fail closed at their intended field.
- **RC-028** is unchanged: `coding-agent-execution@1` keeps its v3.45.0 digest.
- **SC-004, RC-001, RC-002, RC-011**: digest cascade rebound from final bytes (45 invariants, 32 contracts).
- **RC-034 DOMAIN-010**: the predecessor digest stays exact, and `auditor-execution@1` is named in `DOMAIN_010_LATER_PROFILES`.
- **RC-034**: declared domain successors. `contracts-conformance@1` is checked against its contract catalog as of v3.45.0 (31 contracts), and `contracts-conformance@2` against the live catalog (32). **RC-034-NEG** has 47 cases, including D33–D46 for the successor path. A successor keeps its predecessor's source classes and selectors and only adds exact-id invariant selectors (ADR-043 D6). DOMAIN-010 pins the admitted `contracts-conformance@1` pair by canonical-JSON digest, so it cannot change in place. DOMAIN-008 passes with the compiler-rendered `/v2` payload schemas.
- **RC-037-REC** reads back the negative-case counts this record, ADR-043 and the lane spec state, and the RC-034 successor-path range, and fails when any differs from the suites that ran. It applies while v3.46.0 is the release under validation.
- **SC-008** proves this release record: **120** canonical sources, **43** ADRs (ADR-001 to ADR-043), and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
## Rehearsal (decision D7)
`docs/candidates/auditor-execution-v1/rehearse.py` runs the precedent domain rehearsal for the @2 pair at compiler `eeac5d28f9f1a44e72287190b9087d06aeb4d574` (0.10.0).
- G1 drafted grammars with 0 inexpressible, and G2 wrote the catalog.
- S synthesis produced the pair, and R rendered both schemas with `payload_validation.registered_schema_documents()`.
- P ran the producer twice. Five projections and one composition each returned `result: pass` with complete coverage, empty `unresolved_criteria`, and payload schema pass. The two runs were byte-identical (12 files).
- Stage A ran the producer for `l9.projection/auditor-execution@1` from the same commit. Three projections returned `pass` with complete coverage and empty `unresolved_criteria`, and every criterion passed, including the payload schema and all five forbidden categories. `verify-projection` accepted each artifact, and the two runs were byte-identical (6 files). Eight re-digested tampering controls were all refused (`SEMANTIC_DIVERGENCE` or `REVISION_MISMATCH`).
- `--check` reproduced all 16 emitted files.

Evidence is in `docs/candidates/auditor-execution-v1/evidence/`.
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical.
## Admission state
Admitted by ADR-043 on 2026-12-02: the repository owner wrote "Approved. Admit" in session `session_013kCcgKZEFHPYF58bB9JC5X` for Quantum-L9/.github#299 at `13262400b8061a8e6ab94c1393f052d25ab6efd9`, after the independent audit passed there and the master CTO (`session_013kCcgLQDJ5e32dDYgTPMLB`) reviewed it. Approved `semantics/` tree `aeb9ed2a9070e91f1fe4b1eae6546a91ca4af143`; subject digest `sha256:5a1d69099644423ea4ed2fdc39bb57bf3ecd1ab35bad7672c5a3cc1243ee2e44`. Admission takes effect at the `main` commit that merges Quantum-L9/.github#299. Downstream confirmation on `main` is a separate, later step.
