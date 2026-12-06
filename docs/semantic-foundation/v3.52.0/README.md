# Semantic Foundation v3.52.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
RepositorySpec authority (Quantum-L9/.github#307, decision OWN-1 #307 (a)).
- `l9.schema/repository-spec@1` (`semantics/repository_spec.schema.yaml`, canonical source `l9.source/repository-spec-schema@1`), the structural contract of the seed the compiler already validates as `l9.repository-semantics/v1`. The payload id is unchanged.
- Every field is justified by a witness: the engine's own `repository-spec.yaml` and the Cog W2 `repository-spec.yaml` at `Quantum-L9/l9-semantic-compiler-engine@fea45a69`, vendored byte-identical under `ops/fixtures/repository-spec/witnesses/`, plus `validate_seed` (`validate.py:340-385`). The top level requires exactly `schema` and the six keys `validate_seed` checks. A nested field is required only when both witnesses carry it under a present parent; a field one witness carries is optional; no field neither carries is declared.
- Three semantic rules both witnesses state (exact topology binding fails closed; no restated product semantics; derived surfaces are never authority). No admitted solver checks them: they stay UNKNOWN, owner the compiler that consumes the seed.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- WorkflowSpec (`l9.workflow-spec/v1`) authority is not part of this release.
- The compiler does not yet bind its seed check to this schema; that needs a candidate-only compiler run (phase 2).
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
