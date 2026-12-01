# Release Validation v3.46.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (ADR-043, Candidate). Not admitted.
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
Not admitted. No owner decision has been given for this subject. The canonical subject digest from the admission-closure tooling is recorded on the pull request for the owner's decision.
