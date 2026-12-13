# ADR-048 — Admission of v3.57.0: fixture-ir@2 and CNV-17 product_authored_source

**Status:** Proposed for semantic-foundation v3.57.0 (ADDITIVE SUCCESSOR CANDIDATE). Not accepted. This record states the candidate, its complete admission subject and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), operator architecture decision 1 for lane FND-L7 (`docs/campaigns/foundation-12-10/lanes/FND-L7.md`). The packet for this release is `docs/semantic-foundation/v3.57.0/admission-decision.json`. Its `decision` and `authority_ref` are the owner's: the owner's ADMIT-SUBJECT comment 7651909924 on Quantum-L9/.github#391 (cryptoxdog, 2026-12-12T12:52:09Z). No wording in this file changes whether v3.57.0 is admitted.

## Context

v3.57.0 carries two disjoint additive subjects, cut together by Quantum-L9/.github#369 and merged into `main` at `34616cf413b55f26e01ff5820be02e227b2bc0a5`. CNV-17 (#359) was folded into #369 and closed as superseded. Quantum-L9/.github#371, the governed correction of the v3.56.0 record, merged before #369. The admission subject is therefore measured from v3.56.0 as #371 left it (`4eeb77b495275a23811c87ae4516b49f2cb5f237`). The release record on `main` was refreshed by #380. The detailed record is `docs/semantic-foundation/v3.57.0/RELEASE_VALIDATION.md`; the founder decision packet is `docs/candidates/founder-decisions/v3.57.0.md`.

## Decision (proposed)

Admit the union of the two subjects as one release subject. The union is the subject that discovery derives against the admitted base; neither item's own digest alone covers the release.

| Subject | Content | Records | Digest |
|---|---|---|---|
| fixture-ir@2 | schema `fixture_ir_v2.schema.yaml` (`l9.schema/fixture-ir@2`, the optional `idempotency_key` in the four context descriptors); canonical source `l9.source/ir-catalog@1` | 3 | `sha256:16ca9937353cc5518a2cf6098146ff3f3036137264777e92a9d346020c1941c5` |
| CNV-17 | vocabulary term `product_authored_source`; canonical source `l9.source/artifact-model@1` (`artifacts.product_authored_source`) | 3 | `sha256:28c9e9dfcf64a35c7d529489aef11fc0db7b8b2818f649325c0661b8d917584a` |
| **Union (release subject)** | both of the above | 6 | **`sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90`** |

No invariant, contract, source class, projection or composition profile, compiler artifact or selector grammar changes.

## Subject

| Item | Value |
|---|---|
| Release | v3.57.0 |
| Candidate subject commit | `34616cf413b55f26e01ff5820be02e227b2bc0a5` (#369 merged; release commit `d8ad1454894df20046941ca3c7f4dc93a0ca067a`) |
| Approved `semantics/` tree | `436f9c6a9930bed519c2e9633514e2b4166cc8ed` |
| Predecessor (admitted base) | v3.56.0, ADR-047, admission commit `8dfbd788cd76d92ee2861ddd891815f8237baaea`, `semantics/` tree `8c8de16a2547f3cb7df86d148dd919ae66d487c7` |
| Complete subject digest | `sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The owner line this subject binds, in the form the admission tooling fixes:

```
ADMIT-SUBJECT v3.57.0 436f9c6a9930bed519c2e9633514e2b4166cc8ed sha256:6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90 verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision.

## Evidence

| Evidence | Where | Result |
|---|---|---|
| Complete subject, derived mechanically | admission runtime `derive_subject` (Quantum-L9/.github#381 at `319726b88dfa0840c97eb83b8ccf2eb0bd570025`, commit `62a6cde`), predecessor resolved by the runtime from `main` `88fa40776dc926e569d3832ec33c527a7ee3c988` | predecessor v3.56.0, no refusal, digest `sha256:6ffc2344…` (equal to the union above) |
| Admission closure | `check_admission_closure.py --require released --ci-evidence` at #380 head `e8f2dcfa70c4c37965031198f77839f4a657e656` (`docs/campaigns/foundation-12-10/lanes/FND-L6.md`) | exit 0, verdict `RELEASED_CANDIDATE`, no unresolved obligation |
| Admission suite in CI | Organization CI (Core) run `48880438299` attempt 1 at `e8f2dcfa`, `CORE_SHA` `e0b464aa`, receipt `l9-core-analyze-receipt-48880438299-1-org-semgrep` | success; 203/203 suite tests |
| Predecessor admitted | `verify_admission_evidence.py --release v3.56.0` at `34616cf4` | `pass` |
| Downstream producer, fixture-ir@2 | Quantum-L9/l9-semantic-compiler-engine#171 (HELD), head `94c56503921856101d0213d34edafa87de07043c`, `Analyze (central Core)` run `48700082025` | success |
| Downstream producer, CNV-17 | Quantum-L9/l9-semantic-compiler-engine#175 (HELD), head `8eb7905e6994b77c29e85d21a106644afef3d7b1`, `Analyze (central Core)` run `48700314425` | success |
| Release record | `scripts/validate-semantics.py` | exit 0 (SC-008 proves `docs/semantic-foundation/v3.57.0/HASHES.sha256`) |

The producer PRs are held on this decision. Their adoption is downstream work and is not claimed here.

## Consequences

- If admitted: `l9.schema/fixture-ir@2` and `product_authored_source` become admitted global semantics. `@1` stays valid, and consumers opt in.
- Neutral: the per-item digests remain narrower subjects; a decision on either alone would cover only that item's 3 records and leave the release unadmitted.
- Not claimed: producer adoption, consumer rebinding or any authority. A schema or a vocabulary term grants none.

## Links

- Candidate: Quantum-L9/.github#369 (and #359, superseded). Record refresh: #380.
- Founder decision packet: `docs/candidates/founder-decisions/v3.57.0.md`.
- ADR-037 (fixture-ir and conformance-ir structural contracts), ADR-047 (admitted base).
