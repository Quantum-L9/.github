# ADR-050 — Admission of v3.58.0: implementation-ir@2 consumer_owned composition root

**Status:** Proposed for semantic-foundation v3.58.0 (ADDITIVE SUCCESSOR CANDIDATE). Not accepted. This record states the candidate, its admission subject and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Number

ADR-049 is v3.57.1's decision record (lane FND-L10, Quantum-L9/.github#396), which admits before this release. This packet is stacked on #396, so `docs/adr/` holds ADR-001 through ADR-049 and this record.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), operator architecture decision 1 for lane FND-L7 (`docs/campaigns/foundation-12-10/lanes/FND-L7.md`). The packet prepared for this release is `docs/candidates/founder-decisions/v3.58.0-admission-decision.json`. Its `decision` and `authority_ref` are empty because they are the owner's. No wording in this file changes whether v3.58.0 is admitted.

## Context

`l9.binding/python-dependency-package@1` emits no composition root: the consumer owns the process lifecycle. `implementation-ir@2` still required `composition.root` with a disposition of `generable`, `bound` or `unresolved`, so an IR lowered for that binding could only claim a root it does not have or mark an obligation unresolved that is not (Quantum-L9/.github#305). The master ruling chose option A, one explicit disposition; options B (conditional absence of the root) and C (a fake bound root) were rejected.

The candidate is Quantum-L9/.github#384 (lane FND-L6). It admits third in the order v3.57.0, v3.57.1, v3.58.0 (CTO ruling M-ANS-FND-205). This packet's stack carries #391 (v3.57.0's packet) and #385 (v3.57.1) under #384, so the release record is cut on v3.57.1. The detailed record is `docs/semantic-foundation/v3.58.0/RELEASE_VALIDATION.md`; the founder decision packet is `docs/candidates/founder-decisions/v3.58.0.md`.

## Decision (proposed)

Admit the declared revision of `l9.schema/implementation-ir@2`:

- `composition.root.disposition` gains `consumer_owned`; the root gains the optional `reason` (`string`) and `owner_ref` (`semantic_ref`).
- `consumer_owned` is valid only when the selected target binding's rules declare the consumer-owned process lifecycle (today exactly `l9.binding/python-dependency-package@1`), and only with a non-empty `reason` or an `owner_ref`. `reason` and `owner_ref` appear on no other root. The closed disposition rule admits `consumer_owned` on the composition root and nowhere else.
- Port, adapter and action dispositions, every other field and rule, `implementation-ir@1` (byte-pinned) and the binding catalog are unchanged. No invariant, contract, source class, projection or composition profile, compiler artifact or selector grammar changes.

| Subject | Content | Records | Digest |
|---|---|---|---|
| implementation-ir@2 `consumer_owned` | schema `implementation_ir_v2.schema.yaml`, revision `schemas:implementation_ir_v2.schema.yaml` | 1 | `sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac` |

## Subject

| Item | Value |
|---|---|
| Release | v3.58.0 |
| Candidate subject commit | `830f709f6a163678f5b7f034b18c68be27e2a0fb` (release-cut commit of this stack; #384 head `b03b8565` merged on #391 and #385) |
| Approved `semantics/` tree | `cc9297f35d828fbc6c72fb9b82d0f6666860541f` |
| Predecessor in the admission order | v3.57.1, `semantics/` tree `4c74cd0c2bba45a72c4485e274ca10513bbb6847`, admitted on `main` (Quantum-L9/.github#396, merge `3d8e88c66e2dfd4e4ce2187f7516ae9d238164e1`; subject commit `69a6e02d`) |
| Admitted base today | v3.57.1 (merge `3d8e88c6`), over v3.57.0 and v3.56.0 (ADR-047, admission commit `8dfbd788cd76d92ee2861ddd891815f8237baaea`) |
| Subject digest over v3.57.1 | `sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac` (1 record) |
| Subject digest over v3.56.0 | `sha256:8808007f677faf6bb530e57b74130cc547e965e927bf4e5cedca8fc091f5ecc9` (11 records) |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The packet's `candidate_digest` is the subject over v3.57.1, the digest the runtime derives once v3.57.0 and v3.57.1 are admitted. If the owner decides v3.58.0 while v3.56.0 is still the latest admitted release, the runtime derives the 11-record digest instead, and a packet quoting the 1-record digest does not match it.

The owner line this subject binds, in the form the admission tooling fixes (`admission_runtime.owner_line`):

```
ADMIT-SUBJECT v3.58.0 cc9297f35d828fbc6c72fb9b82d0f6666860541f sha256:a82698a2d6005e81aeecde7d5350a854ef63207ecaab27f9f7a7e915aa2544ac verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision.

## Evidence

| Evidence | Where | Result |
|---|---|---|
| Subject, derived mechanically | admission runtime of Quantum-L9/.github#383 (`014be85e`; carries #373, #381, #382), `derive_subject` on a simulated `main`: `88fa4077` + #383 + #391 (`717585d3`) + #385 (`69a6e02d`), candidate `1e24e70e` | predecessor v3.56.0, no refusal, `sha256:8808007f…` (11 records) |
| Subject over v3.57.1 | the same runtime's steps (`discover`, `subject_document`, `registration`, `digest`) with the simulated `main` (tree `4c74cd0c`) as predecessor | discovery `pass`, registration `pass`, no gaps, `sha256:a82698a2…` (1 record) |
| Structural delta | `scripts/validate-semantics.py` RC-040 (3 positive and 6 negative composition-root fragments) | pass |
| Release record | `scripts/validate-semantics.py` | exit 0 (SC-008 proves `docs/semantic-foundation/v3.58.0/HASHES.sha256`) |
| Admission closure and CI | this pull request | recorded on the pull request at its head |

## Consequences

- If admitted: `consumer_owned` becomes an admitted composition-root disposition of `l9.schema/implementation-ir@2`. Producers that lower for `l9.binding/python-dependency-package@1` may emit it; no existing valid IR becomes invalid.
- Downstream: the compiler (`Quantum-L9/l9-semantic-compiler-engine`) must lower the root as `consumer_owned` under that binding and re-pin the schema; that is downstream work and is not claimed here.
- Not claimed: producer adoption, consumer rebinding or any authority. A schema revision grants none.

## Links

- Candidate: Quantum-L9/.github#384; ruling Quantum-L9/.github#305 (option A).
- Predecessors: Quantum-L9/.github#391 (v3.57.0, ADR-048), Quantum-L9/.github#385 (v3.57.1).
- Founder decision packet: `docs/candidates/founder-decisions/v3.58.0.md`.
- ADR-027 (structural contract for `l9.implementation-ir/v1`), ADR-047 (admitted base).
