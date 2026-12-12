# Semantic Foundation v3.57.1
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject. Its decision record is ADR-049, Proposed and not accepted, which classifies the rename against L9-REVISION-001; the executable decision is the AdmissionDecisionPacket `docs/candidates/founder-decisions/v3.57.1-admission-decision.json`, which the owner completes after deciding v3.57.0.
## What this release adds
One patch subject, stacked on the open v3.57.0 candidate (merged at `31b8f3f2`) and decided on its own (CTO decision M-BLK-FND-144: F-M161 is not folded into v3.57.0).
### F-M161: gate-sdk id collision, option C
`gate-sdk` named two different things: the technology record in `semantics/technology_capabilities.yaml` and the repository record in `semantics/repository_registry.yaml` (`Quantum-L9/Gate_SDK`). The `l9.projection/architecture-intelligence@1` replay therefore resolved `gate-sdk` ambiguously and failed with `AMBIGUOUS_SEMANTICS` (finding F-M161; Foundation lane FND-L4 task 4, Quantum-L9/.github#364).
- The technology id becomes `gate-sdk-transport`. Its class (`transport`), `provides`, `target_roles`, constraints and ownership are unchanged.
- The single reference to it, `semantics/binding_catalog.yaml` `transport_technology`, follows the rename.
- The repository id `gate-sdk` is unchanged.

The two-line diff has sha256 `836d41eda48ba9213f4854f7afb22dfcb300a888b7ea55998285f9223f29df9b` (`git diff 31b8f3f2` of the two ledger files), the option C diff recorded on Quantum-L9/.github#364.
### Common
No invariant, contract, schema, source class, projection or composition profile, or compiler artifact is added or changed. No term changes meaning: the renamed record keeps every field.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- Consumers that spell the technology id `gate-sdk` outside this repository must follow the rename. None is known in the canonical ledgers; downstream repositories are not audited here.
- This release does not claim runtime realization.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
