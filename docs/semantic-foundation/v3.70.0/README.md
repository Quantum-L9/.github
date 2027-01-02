# Semantic Foundation v3.70.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs an AdmissionDecisionPacket for the exact subject. None is committed here.

## What this release adds

Decision record: ADR-064 (Proposed).

- `L9-SCU-001`, one global invariant: an agent exercising discretion must discover, evaluate, select and compose available capabilities to maximize Strategic Value, within constraints and justified evaluation bounds.

No term, contract, source, schema, profile, composition or consumer binding is added or changed.

## The subject also carries v3.69.0

`docs/semantic-foundation/v3.69.0/` is on main without a decision packet, so the newest admitted release is v3.68.2. Measured from there, the complete subject of this release is:

- `L9-SCU-001`, new here;
- `l9.source/repository-registry@1` and `l9.source/repository-classes@1`, changed by v3.69.0 and not touched here.

If v3.69.0 is admitted first, this subject is `L9-SCU-001` alone. If not, a packet for this release admits the v3.69.0 content with it. Recompute the subject with `discover_admission_subject.py` before any packet is written.

## Consumers after admission

These profiles select every global invariant, so a committed bundle of any of them goes stale: `gar-architecture-observer@1`, `conformance-system@1`, `cursor-governance-operating-plane@1`, `@2` and `@3`, `stage-global-baseline@1`, `stage-project-contracts@1`, `stage-laws@1`, `stage-requirement-resolution@1`, `architecture-intelligence@1`, `auditor-execution@2` and `strategic-planner-value@2`.

## Outstanding unknowns

- Downstream confirmation, consumer rebuild and any effect on agent behavior are **NOT RUN**.

## Authority

`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
