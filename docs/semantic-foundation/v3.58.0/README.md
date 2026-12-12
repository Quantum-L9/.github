# Semantic Foundation v3.58.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. Its decision record is ADR-050, Proposed and not accepted; the executable decision is the AdmissionDecisionPacket `docs/candidates/founder-decisions/v3.58.0-admission-decision.json`, which the owner completes.
## What this release adds
One declared revision, following the unadmitted v3.57.1 candidate (itself on the unadmitted v3.57.0), whose content it carries unchanged.
### implementation-ir@2: composition-root `consumer_owned` (Quantum-L9/.github#305, option A)
A resolved `dependency` manifest lowered for `l9.binding/python-dependency-package@1` has no composition root of its own: that binding emits none, because the consumer owns the process lifecycle. `implementation-ir@2` still required `composition.root` with a disposition of `generable`, `bound` or `unresolved`, so such an IR could only claim a root it does not have or mark an obligation unresolved that is not. Master ruling option A adds one explicit disposition. Options B (conditional absence of the root) and C (a fake bound root) were rejected.
- `composition.root.disposition` gains `consumer_owned`; the root gains the optional `reason` and `owner_ref`.
- `consumer_owned` is valid only when the selected target binding declares the consumer-owned process lifecycle, and only with a non-empty `reason` or an `owner_ref`. `reason` and `owner_ref` appear on no other root. No other disposition changes.
- Validator: RC-040 pins the revision and checks three positive and six negative composition-root fragments.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No compiler producer run (downstream confirmation) at this head: **NOT RUN**. That is stage 8 (CONFIRM), after admission.
- The compiler's implementation-contract validator (`solver_catalog.yaml`, stage implementation) enforces these rules downstream; its adoption, and the compiler's re-pin of `implementation_ir_v2.schema.yaml`, are downstream work at `Quantum-L9/l9-semantic-compiler-engine`.
- v3.57.0's and v3.57.1's own unknowns are unchanged.
- This release does not claim runtime realization.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
