# ADR-043 — Independent Audit Law and the Auditor Execution Projection

**Status:** Candidate for semantic-foundation v3.46.0. Drafted on 2026-12-01 under operator decisions D1–D5 (answered by the master CTO, operator approved "all A"), relayed to this lane by CTO session `session_017xwbxwwt3vXzKi2TLeyo2b`. Admission of v3.46.0 is the acceptance gate, and it needs the repository owner's explicit decision for the exact subject. This record does not admit itself.

**Date:** 2026-12-01
**Deciders:** Pending. The repository owner of `Quantum-L9/.github` holds `target_class_authority` for canonical global semantics and has not yet decided on this subject.
**Lane spec:** [`docs/candidates/auditor-execution-v1/LANE_SPEC.md`](../candidates/auditor-execution-v1/LANE_SPEC.md).
**Related:** ADR-020 (coding-agent execution projection, the model for this profile), ADR-022 (PR-audit projection, bound alongside and unchanged), ADR-034 (integration accountability, `L9-INTEGRATION-001`), ADR-029 (`l9.contract/validation-and-correctness@1` context).

## Subject

| Item | Value |
|---|---|
| Release | Semantic Foundation **v3.46.0**, `ADDITIVE SUCCESSOR CANDIDATE` to v3.45.0. |
| Approved semantic tree | None yet. Admission names the exact `semantics/` tree the owner approves. |
| Subject digest | Reported by the admission-closure tooling at the cut commit; it is recorded on the pull request, not inside the bytes it hashes. |
| Target class and authority | NOT YET ADMITTED. The target is canonical global semantics, decided by the owner of `Quantum-L9/.github`. |

Proposed definitions:

- `L9-AUDIT-001` (`semantics/invariants.yaml`, scope `global`, owner `Quantum-L9/.github`). An audit of a candidate change is performed by a party that did not produce the change and never audits its own work. It is judged against correctness criteria independent of the candidate, and it is bound to the exact subject: repository, change, and exact revision or head. Every finding is an executable correctness criterion (a test). It is contributed to the subject's verification criteria, never to product implementation, and it fails on the audited revision. The producer resolves a finding only by changing the candidate until the criterion passes. The producer never weakens, skips or deletes the criterion. The auditor never produces product implementation and never merges. A verdict is evidence bound to its exact subject, and it is stale once the subject changes. A missing, stale or unresolved verdict precludes integration. A verdict confers no merge, publication, admission or execution authority.
- `l9.contract/independent-audit@1` (`semantics/contracts.yaml`). `source_invariants`: `L9-AUDIT-001`, `L9-CORRECTNESS-001`, `L9-VALIDATION-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-AUTH-001`. Outcomes are `accepted`, `rejected` and `unresolved`. It obliges a consumer to integrate an audited change through exactly one declared integration path. That path checks a current verdict for the exact head. The contract names no tool, command, skill, file path, host or adapter.
- `l9.projection/auditor-execution@1` (`semantics/projection_profiles.yaml`). Class `runtime`, consumer `Cursor-Governance`, output `l9.projection.auditor-execution/v1`. It selects by exact id 23 global invariants: the 19 of `coding-agent-execution@1`, plus `L9-AUDIT-001`, `L9-INTEGRATION-001`, `L9-HARD-001` and `L9-SCOPE-001`. It selects 14 global contracts: the 10 of `coding-agent-execution@1`, plus `independent-audit@1`, `revision-and-supersession@1`, `hard-constraint@1` and `conformance-resolution@1`. It also selects the four `authority_model` sections `agent_authority`, `human_authority`, `escalation_rules` and `admission_rules`. Its five `forbidden` categories are those of `coding-agent-execution@1`, and each resolves to the criterion ADR-020 already declared. No category stays unresolved.
- `l9.schema/auditor-execution-projection@1` (`semantics/auditor_execution_projection.schema.yaml`, `l9.schema-definition/v1`), in the shape of the coding-agent payload schema, listed in `generic_compiler_manifest.yaml#requires.artifact_schemas`.
- Derived coordinates rebound from final bytes: `contracts.yaml#derivation` (SC-004), `capabilities.yaml` (RC-001), `lifecycle.yaml` (RC-002), `receipt_catalog.yaml` (RC-011).

## Context

`l9.projection/coding-agent-execution@1` governs the party that produces a change. Nothing canonical governs the party that audits it. `l9.contract/validation-and-correctness@1` already says that validation is observational. It also says that correctness criteria must be independent of the candidate (`candidate_is_not_mutated_by_validation_or_conformance`). It does not say who may audit, how a finding binds the producer, or when a verdict stops counting. `l9.projection/pr-audit@1` (ADR-022) projects the material a PR audit reads. It does not state the audit's own law, and it is not changed here.

## Decisions

- **D1 — new law plus a new runtime profile.** Add `L9-AUDIT-001` and `l9.contract/independent-audit@1`, and project them through the new runtime profile `l9.projection/auditor-execution@1`. `l9.projection/pr-audit@1` is bound alongside it, unchanged.
- **D2 — no composition at @1.** This is parity with `coding-agent-execution@1`. RC-037 fails closed if any composition profile composes `auditor-execution@1`.
- **D3 — audit criteria are a separate governing contribution.** Criteria the auditor contributes are governing criteria. They are the auditor's own contribution to the subject's verification criteria and never product implementation. The audit therefore does not mutate or repair the candidate. That keeps it consistent with `validation-and-correctness@1` `candidate_is_not_mutated_by_validation_or_conformance`. The contract states this in its purpose and in its guarantees.
- **D4 — one additive successor and one ADR.** v3.46.0 plus this ADR, in a single semantics lane. The admission flip happens only after the owner decides, and the admission step returns to the master CTO as a question first.
- **D5 — one-lane launch exception.** The lane child that drafted this release was launched with `Quantum-L9/.github` as its source, not `Quantum-L9/Cursor-Governance`. That departs from the 2026-11-20 source ruling. It is recorded here as an exception for this one lane only, and it sets no precedent.

### Operator decisions, verbatim (decisions.json, answered by the master CTO 2026-12-01, operator approved "all A")

- D1: A — new law (L9-AUDIT-001 + l9.contract/independent-audit@1) + new runtime profile l9.projection/auditor-execution@1; pr-audit@1 bound alongside, unchanged
- D2: A — none at @1 (parity with coding-agent-execution@1)
- D3: A — audit criteria are governing criteria added as a separate contribution, never product implementation; contract states it
- D4: A — one additive successor v3.46.0 + ADR-043, single semantics lane, admission flip after owner decision (admission step returns to master as CTO-QUESTION before it happens)
- D5: A — launch the lane child with source_url Quantum-L9/.github as a recorded exception to the 2026-11-20 source ruling (one-lane exception, recorded in ADR/lane notes)

## Selection and closure

| Source | Selected by exact id |
|---|---|
| `invariants` (`l9.invariants/global@1`) | `L9-AUTH-001`, `L9-AUTH-002`, `L9-OWNER-001`, `L9-MONOTONIC-001`, `L9-PROMOTION-001`, `L9-DERIVED-001`, `L9-EVIDENCE-001`, `L9-ASSURANCE-001`, `L9-UNKNOWN-001`, `L9-DEGRADE-001`, `L9-PROV-001`, `L9-COORD-001`, `L9-COMPAT-001`, `L9-REVISION-001`, `L9-ADMISSION-001`, `L9-PROJECTION-001`, `L9-VALIDATION-001`, `L9-CORRECTNESS-001`, `L9-GLOBALIZATION-001`, `L9-AUDIT-001`, `L9-INTEGRATION-001`, `L9-HARD-001`, `L9-SCOPE-001` |
| `contracts` (`l9.contracts/global@1`) | `authority-boundary@1`, `monotonic-subordination@1`, `admission-and-promotion@1`, `derived-artifact@1`, `evidence-and-receipt@1`, `assurance-and-verification@1`, `unknown-and-degradation@1`, `provenance-and-coordinate@1`, `projection@1`, `validation-and-correctness@1`, `independent-audit@1`, `revision-and-supersession@1`, `hard-constraint@1`, `conformance-resolution@1` (all `l9.contract/…`) |
| `authority_model` (`l9.authority-model/global@1`) | `$.agent_authority`, `$.human_authority`, `$.escalation_rules`, `$.admission_rules` |

Closure: every selected contract's `source_invariants` is selected. `hard-constraint@1` needs `L9-HARD-001` and `L9-UNKNOWN-001`. `revision-and-supersession@1` needs `L9-REVISION-001`, `L9-ADMISSION-001` and `L9-COORD-001`. `conformance-resolution@1` needs `L9-PROV-001` and the correctness, validation, evidence, assurance and Unknown law. `independent-audit@1` needs `L9-AUDIT-001` and `L9-AUTH-001`. `L9-INTEGRATION-001` and `L9-SCOPE-001` are selected as direct law and are not required by closure.

Forbidden categories, each resolving to the criterion ADR-020 declared: `obligation_not_admitted_in_a_selected_source` (`source_authority`), `skill_command_or_routing_semantics`, `adapter_host_or_surface_specific_semantics`, `repository_local_policy_as_global_law` and `execution_publication_or_merge_authority_grant` (each `payload_excludes`).

## Deliberately excluded

- No actor or surface identity, and no domain consumer binding.
- No tool, command, skill, file path, host, adapter or verdict format in canonical text. How a verdict is encoded, where criteria live and which integration path a consumer declares are consumer decisions bounded by the contract.
- No composition profile (D2), and no change to `pr-audit@1` or any other admitted profile.

## Consumer coordinates (Cursor-Governance)

| Coordinate | Value |
|---|---|
| Projection profile | `l9.projection/auditor-execution@1` (class `runtime`, consumer `Cursor-Governance`) |
| Output schema id | `l9.projection.auditor-execution/v1` |
| Payload schema | `l9.schema/auditor-execution-projection@1` (`semantics/auditor_execution_projection.schema.yaml`) |
| Source refs | `l9.source/invariants@1`, `l9.source/contracts@1`, `l9.source/authority-model@1` as registered in `semantics/canonical_sources.yaml` |
| Governing law | `L9-AUDIT-001`, `l9.contract/independent-audit@1` |
| Bound alongside | `l9.projection/pr-audit@1` (unchanged) |
| Usable from | Only after admission and downstream confirmation. Until then this is a candidate coordinate. |

## Validation

`scripts/validate-semantics.py` gains **RC-037**, which is modelled on RC-028. It checks:

- exact-id selection pinned to the sets above;
- `source_invariants` closure;
- registered, projectable, canonical ledgers;
- no skill reference;
- a canonical-JSON digest pin of the profile entry;
- every forbidden category resolving to a declared criterion;
- exactly one governing payload schema, listed once;
- no composition;
- `independent-audit@1` citing `L9-AUDIT-001`.

**RC-037-NEG** carries 25 mutations, and each one fails closed at its intended field. `DOMAIN_010_LATER_PROFILES` names `auditor-execution@1`, so the DOMAIN-010 predecessor digest stays exact. This is validation tooling, not admitted meaning (ADR-041's classification).

## Consequences

- `l9.projection/contracts-conformance@1` (a domain profile) selects the whole contract catalog (`$.contracts`) but an enumerated invariant list. RC-034 DOMAIN-006 requires that list to close over every selected contract's `source_invariants`. `independent-audit@1` cites `L9-AUDIT-001`, so the admitted @1 list no longer closes. This is the first contract added since the domain profiles were admitted. How to resolve it is an open owner question (see Outstanding). The candidate does not edit that admitted profile.
- Consumers re-project. Nothing here mutates another repository.

## Outstanding

- **contracts-conformance@1 closure.** Unresolved; raised to the CTO as a question.
- **v3.45.0 admission is not machine-recognised.** The v3.45.0 README status line is lowercase (`Release status: **admitted additive successor**`), so the admission tooling resolves the admitted base to v3.44.0 (`08b2d07`). As a result, discovery also lists `l9.source/domain-consumer-bindings@1`, which ADR-042 already admitted. That historical record is immutable and is not edited here.

## What this record does not establish

It establishes no admission, merge, publication, deployment or execution authority. It creates no new actor or surface identity, and no consumer binding. It makes no change to any admitted profile, `pr-audit@1` included. It does not migrate Cursor-Governance.
