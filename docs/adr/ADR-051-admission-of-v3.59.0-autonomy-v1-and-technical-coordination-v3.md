# ADR-051 — Admission of v3.59.0: autonomy@1 and technical-coordination@3

**Status:** Proposed for semantic-foundation v3.59.0 (ADDITIVE SUCCESSOR CANDIDATE). Not accepted. This record states the candidate, its admission subject and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Number

ADR numbering is fixed by the CTO ruling of lane FND-L6, 04:02Z: 049 is v3.57.1, 050 is v3.58.0, 051 is v3.59.0 and 052 is v3.60.0. This stack carries ADR-049 from Quantum-L9/.github#396, so `docs/adr/` holds ADR-001 through ADR-050 and this record.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), operator architecture decision 1 for lane FND-L7 (`docs/campaigns/foundation-12-10/lanes/FND-L7.md`). The packet prepared for this release is `docs/candidates/founder-decisions/v3.59.0-admission-decision.json`. Its `decision` and `authority_ref` are empty because they are the owner's. No wording in this file changes whether v3.59.0 is admitted.

## Context

The operator ruled (M-ASN-FND-170): "Autonomy doesn't belong in [coordination] it belongs as a separate profile/projection that should be included in LCTO mode like architect and coordinate separately." `l9.projection/technical-coordination@2` (ADR-047) selects the bounded-autonomy law (ADR-035) together with the coordination role. The candidate is Quantum-L9/.github#390 (lane FND-L6). It admits fourth in the order v3.57.0, v3.57.1, v3.58.0, v3.59.0, before gar@2 + strategic-planner@2 (v3.60.0, #393), which is refused in the reverse order (CTO ruling FND-L6 04:02Z, from lane FND-L7's rehearsal). This packet's stack carries #394 (v3.58.0's packet, itself carrying #391, #385 and #384) under #390. The detailed record is `docs/semantic-foundation/v3.59.0/RELEASE_VALIDATION.md`; the founder decision packet is `docs/candidates/founder-decisions/v3.59.0.md`.

## Decision (proposed)

Admit one subject:

- `l9.projection/autonomy@1` with `l9.compose/autonomy@1`: selects `$.terms.bounded_autonomy` and invariants `L9-AUTONOMY-001`, `-002` and `-003`. The reference closure is empty.
- `l9.projection/technical-coordination@3` with `l9.compose/technical-coordination@3`: `@2` minus exactly those four selections, a declared PROJECTION-014 removal (`breaking_changes`, `consumer_migration: explicit`). `@2`, its composition and its schemas are unchanged and stay resolvable.
- Four payload schemas produced by the compiler pipeline ADR-047 used (G1 grammars, G2 catalog, `schema-synthesize`, `registered_schema_documents()`).
- `tc@3` and `autonomy@1` are disjoint, and together they select exactly `tc@2`'s node set.

No invariant, contract, source class or selector grammar changes.

| Subject | Content | Records | Digest |
|---|---|---|---|
| autonomy@1 + technical-coordination@3 | 2 projection profiles, 2 composition profiles, 4 schemas | 21 | `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759` |

## Subject

| Item | Value |
|---|---|
| Release | v3.59.0 |
| Candidate subject commit | `536e894f825f6f0f1b0897ed0cd2bcf22295dc19` (release-cut commit of this stack; #390 head `2f895570` merged on #394 `45b8edb`) |
| Approved `semantics/` tree | `b48f67cf0998e10ce13d52e355c9774d54360db3` |
| Predecessor in the admission order | v3.58.0, `semantics/` tree `cc9297f35d828fbc6c72fb9b82d0f6666860541f`, admitted on `main` (Quantum-L9/.github#394, merge `c40374846c35772be570371b50f52d6f4f61417b`; subject commit `f6de3edd`) |
| Admitted base today | v3.58.0 (merge `c4037484`), over v3.57.1, v3.57.0 and v3.56.0 (ADR-047, admission commit `8dfbd788cd76d92ee2861ddd891815f8237baaea`) |
| Subject digest over v3.58.0 | `sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759` (21 records) |
| Subject digest over v3.56.0 | `sha256:8ceec159c17f9c19f677570ebced0c28b5595e0c82435e15af57e0920b4cca63` (32 records) |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The packet's `candidate_digest` is the subject over v3.58.0, the digest the runtime derives once v3.57.0, v3.57.1 and v3.58.0 are admitted. If the owner decides v3.59.0 while v3.56.0 is still the latest admitted release, the runtime derives the 32-record digest instead, and a packet quoting the 21-record digest does not match it.

The owner line this subject binds, in the form the admission tooling fixes (`admission_runtime.owner_line`):

```
ADMIT-SUBJECT v3.59.0 b48f67cf0998e10ce13d52e355c9774d54360db3 sha256:32cd0bf16e4aab854ca43ad4876d8316c63e8f6fe74130e2d8adad56d7fb6759 verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision.

## Evidence

| Evidence | Where | Result |
|---|---|---|
| Subject, derived mechanically | admission runtime of Quantum-L9/.github#383 (`014be85e`; carries #373, #381, #382), `derive_subject` on a simulated `main`: `88fa4077` + #383 + #391 + #385, then #394 and #390 | predecessor v3.56.0, no refusal, `sha256:8ceec159…` (32 records) |
| Subject over v3.58.0 | the same runtime's steps (`discover`, `subject_document`, `registration`, `digest`) with v3.58.0's stacked tree `cc9297f3` as predecessor | discovery `pass`, registration `pass`, no gaps, `sha256:32cd0bf1…` (21 records), equal to the CTO's rehearsed value |
| Compiler pipeline and negative controls | `docs/semantic-foundation/v3.59.0/RELEASE_VALIDATION.md` | as recorded there |
| Release record | `scripts/validate-semantics.py` | exit 0 (SC-008 proves `docs/semantic-foundation/v3.59.0/HASHES.sha256`) |
| Admission closure and CI | this pull request | recorded on the pull request at its head |

## Consequences

- If admitted: `autonomy@1` and `technical-coordination@3` become admitted projection and composition profiles. `technical-coordination@2` stays admitted and resolvable; consumers move to `@3` plus `autonomy@1` explicitly (PROJECTION-014).
- v3.60.0 (gar@2 + strategic-planner@2) can then be admitted on top; before this admission it is refused.
- Downstream: Cursor-Governance's LCTO mode binding of `autonomy@1` beside `tc@3`, and producer confirmation (stage 8), are downstream work and are not claimed here.
- Not claimed: producer adoption, consumer rebinding or any authority. A projection grants none.

## Links

- Candidate: Quantum-L9/.github#390.
- Predecessors: Quantum-L9/.github#391 (v3.57.0, ADR-048), Quantum-L9/.github#385 (v3.57.1) and its final packet Quantum-L9/.github#396 (ADR-049), Quantum-L9/.github#394 (v3.58.0, ADR-050).
- Successor in the order: Quantum-L9/.github#393 (v3.60.0).
- Founder decision packet: `docs/candidates/founder-decisions/v3.59.0.md`.
- ADR-035 (bounded decision autonomy), ADR-036 (technical coordination role projection), ADR-047 (technical-coordination@2, admitted base).
