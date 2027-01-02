# ADR-064 — An agent with discretion must look for, weigh and use the capabilities that exist

**Status:** Proposed for semantic-foundation v3.70.0 (ADDITIVE SUCCESSOR CANDIDATE). Not accepted and not admitted. Admission needs an AdmissionDecisionPacket for the exact subject (`semantics/authority_model.yaml#admission_rules`, `policies/admission-delegation.yaml`). This record carries none.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket.

The repository owner approved the text below for admission in the Strategic Capability Utilization architectural decision lock (Cursor-Governance `docs/roadmap/Strategic-Capability-Utilization/05-scu-architectural-decision-lock.md`) and confirmed it in the converged architecture of 2027-01-01. Approved for admission is not admitted.

## Context

L9 capabilities are spread over many repositories. An agent that is free to choose how to reach an objective can skip looking for them, build a second realization, and break no admitted law. The semantics around that choice exist. The duty to make it well does not.

## Decision (proposed)

Add one global invariant, `L9-SCU-001`, with the approved text unchanged:

> An agent exercising discretion in pursuit of an authorized objective must proactively discover and evaluate available capabilities, and select and compose its course of action to maximize Strategic Value within applicable constraints and justified evaluation bounds. Materially superior feasible capability utilization must not be omitted without justification.

No vocabulary term, contract, profile, schema or other invariant is added or changed. "Strategic Value", "feasible" and the constraint law keep their admitted meaning.

## Equivalence check

Read at `.github` main `1fece87f`. None of these states a duty to discover, evaluate and select capabilities:

| Admitted law | What it states | Why it is not equivalent |
|---|---|---|
| `L9-AUTONOMY-001` | An agent resolves decisions that evidence or policy determines, and **may** choose a reversible realization among compliant alternatives | It permits a choice among alternatives. It does not require finding them, or preferring the better one |
| `L9-AUTONOMY-002` | What a request for a governing decision must identify | It governs escalation |
| `L9-CAPABILITY-001` | Declared, admitted, available, authorized and invocable are distinct states | It governs what a claim about a capability means, not whether anyone looks for one |
| `L9-SVQ-001` | What a qualitative Strategic Value appraisal must state **when a consumer asserts one** | Conditional on an assertion. An agent that never appraises complies |
| `L9-SVQ-002` | What a claim of realized compounding must show | Governs a claim about the past |
| `L9-SV-001`, `L9-SV-002` | How a **quantified** Strategic Value assessment is declared and partitioned | Conditional on such an assessment |
| `L9-AUTH-002` | Capability confers no authority | Limits the use of a capability; requires none |
| `L9-HARD-001` | Hard constraints are non-compensable | Bounds the choice; requires none |
| `l9.contract/strategic-value-assessment@1` | The form of a quantified assessment | Conditional, as its source invariants are |

`strategic_value_model.yaml` says a value comparison considers the feasible alternatives when relevant. It applies inside a comparison and does not require one.

## What bounds it

- **Authority.** The objective is already authorized and the choice already within the agent's discretion. The invariant grants no permission (`L9-AUTH-001`, `L9-AUTH-002`) and does not reopen a step that an accepted plan fixed.
- **Constraints.** Hard constraints are not traded for value (`L9-HARD-001`).
- **Effort.** "Justified evaluation bounds" makes evaluation proportionate. Routine work needs no scan, score or extra record.
- **Ignorance.** A capability that was not found is Unknown, not absent (`L9-UNKNOWN-001`).
- **Claims.** Choosing well does not by itself allow a claim of computed or realized Strategic Value (`L9-SVQ-001`, `L9-SVQ-002`).

## Alternatives

| Alternative | Why not |
|---|---|
| State the duty only in Cursor-Governance rules | Local substitute law for a duty that binds every agent, with a second owner (`L9-OWNER-001`) |
| Widen `L9-AUTONOMY-001` | Redefines admitted meaning and mixes a permission with a duty |
| Add separate invariants for reuse, composition or upstream repair | The approved text covers them; reuse is not a goal in itself |
| Add a contract or a projection now | Nothing consumes one. Profiles that select global invariants carry this one without change |

## Not covered

- A dedicated SCU node. It is deferred and this record does not prepare one.
- How any agent host delivers, binds or measures this law. Cursor-Governance owns that.
- Which tool or transport discovers a capability.

## Consequences

- Every profile that selects `$.invariants[?(@.scope=="global")]` carries the invariant once admitted. Consumers' committed bundles of those profiles go stale and need a rebuild. The profiles themselves do not change.
- Until admission, no consumer may cite `L9-SCU-001` as law.
- Consumer binding, consumption in a session and any change in agent behavior are separate claims, and this release proves none of them.
