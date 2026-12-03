# Semantic Foundation v3.48.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
ChatGPT as its own canonical agent actor, so services can attribute ChatGPT writes to a distinct actor instead of `claude-code`: actor `l9.actor-registry/global@1#chatgpt` and surface `l9.surface-registry/global@1#chatgpt-connector` (the ChatGPT account or workspace MCP connector). The identity-assurance payload schemas admit both coordinates.
## Bounded delta
Two changed canonical sources (`actor-registry@1`, `surface-registry@1`; their registry entries are unchanged) and two declared payload-schema revisions (`identity_assurance_projection.schema.yaml`, `identity_assurance_composition.schema.yaml`). No derived-coordinate rebind. No identity is removed, no existing actor, surface or alias changes, and no profile changes.
## Evidence
See `RELEASE_VALIDATION.md`.
## Outstanding unknowns
- No domain consumer binding names `chatgpt`. Which domain projections a ChatGPT session requires is undecided and is not implied by this record.
- The Auth0 client, the Memory server's actor binding and namespace grants are owned elsewhere and are not changed here.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
