# Semantic Foundation v3.60.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. Its decision record is ADR-052, Proposed, pending the operator and not accepted. The AdmissionDecisionPacket `admission-decision.json` is committed in this directory only after the owner's ADMIT-SUBJECT comment; its prepared fields are in `docs/candidates/founder-decisions/v3.60.0.md`. R1 and R2 are answered before that comment.
## What this release adds
One subject: the successor consumer bindings `l9.domain-consumer-binding/strategic-planner@2` and `l9.domain-consumer-binding/gar@2` (FND-L9 packet; FND-L6 admission packet `docs/candidates/founder-decisions/FND-L6-gar-planner-admission.md`).
- Both bindings name `l9.projection/contracts-conformance@2`, as ADR-043 D12 re-binds consumers.
- strategic-planner@2 is variant B, with `skill_version` `1.0.0` (Cursor-Governance#1974).
- gar@2 keeps entrypoint `l9-global-architect` `0.8.4`.
- Both declare `predecessor_migration_dispositions` unresolved. That coordinate blocks only `consumer_migration`, not `binding_activation`, until the owner answers R1/R2 of the packet.
- Validator: the two binding ids join `DOMAIN_BINDING_IDS`. RC-034's successor resolution comes from Quantum-L9/.github#389, on which this candidate is stacked and which merges first.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- Owner decisions R1 (gar@2, 34 rows) and R2 (strategic-planner@2, 14 rows retained by admitted role projections) are open.
- Downstream producer confirmation needs admission and is **NOT RUN**.
- The Cursor-Governance apply (planner mode and the GAR consumer re-bind) is downstream work and is not claimed here.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
