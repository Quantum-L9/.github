# Semantic Foundation v3.61.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. The AdmissionDecisionPacket `admission-decision.json` is committed in this directory only after the owner's ADMIT-SUBJECT comment.
## What this release adds
One subject: `l9.schema/law-ir@1`, the structural and semantic contract of the declared IR `l9.law-ir/v1`, and the validation-only binding `l9.binding/validation/local-sat-law-ir@1` under `LocalSATBinding` for `logic-sat/v1`, the Stage 7 (laws) solver. Candidate Quantum-L9/.github#418; lane LAW-IR-ADMIT (campaign cg-drain-12-16).
- Founder answers applied: MC-A-MI-D1 = 1 (local pinned provider, #418 `B3-D1-VARIANTS.md` variant (a)); MC-A-MI-D2 = 1 (minimal LawIR completing the declared id; no successor).
- Founder answers Q1–Q4 applied (CTO ANSWER 2026-12-18), each in its own commit. Q1: `law_provenance` is the `law` and `provenance` members of the law-IR document. Q2 = D: the schema is a manifest `artifact_schemas` entry, not a `canonical_sources.yaml` registration, and the rule's enforced scope is stated. Q3: `l9.schema/fixture-ir@3` is reserved as the law-index follow-up and is not built. Q4 = D: `query_kinds` and `result_mapping` stay in `l9.schema/law-ir@1`, and a binding may only narrow a result to UNKNOWN.
- Placement of two answers differs from the literal text, and both are open with the CTO. The Q2 sentence sits in `ir_catalog.yaml` `global_rules.ir_schema_registration_scope`, because admission refuses a change to the `canonical_sources.yaml` `rules` block. The Q3 reservation sits in `law_ir.schema.yaml` `downstream_follow_up`, because the admitted `fixture_ir.schema.yaml` is byte-pinned by RC-048.
- Both specimens (STATE-FENCE-001, L9-REVISION-001) stay `authoring: candidate_formalization`.
- Validator: RC-049; the reference suite runs in `make validate` and in `.github/workflows/law-ir-suite.yml`.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- The binding's four required capabilities are `unknown`, so Stage 7 validation is UNKNOWN until each is cited and qualified and the provider is pinned in the compiler's lock.
- The placement of Q2 and Q3 is open with the CTO. A different placement changes the records and the subject digest.
- The version number collides with Quantum-L9/.github#425 (`v3.61.0`).
- Downstream producer confirmation needs admission and is **NOT RUN**.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
