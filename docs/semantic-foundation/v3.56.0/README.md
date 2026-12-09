# Semantic Foundation v3.56.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). Admission needs the repository owner's explicit decision for the exact subject.
## What this release adds
G8: the four authoritative-state fixture profile coordinates become reachable from global semantics, so a node product of archetype `l9.node-archetype/authoritative-state@1` can close `conformance.profile_refs` for its four required classes (`core`, `capability`, `runtime`, `adapter`). Same mechanism and shape as v3.16.0 (`l9.fixture-profile/core@1`).
- `semantics/projection_profiles.yaml` `source_classes.conformance_profiles.admitted_profiles` records:
  - `l9.fixture-profile/authoritative-state-core@1` (`core`), sha256 `123cb658…`;
  - `l9.fixture-profile/authoritative-state-capability@1` (`capability`), sha256 `7f43d1db…`;
  - `l9.fixture-profile/authoritative-state-runtime@1` (`runtime`), sha256 `657cf994…`;
  - `l9.fixture-profile/authoritative-state-adapter@1` (`adapter`), sha256 `98d37fe9…`.
- Each is the raw-bytes sha256 of the profile at `l9_conformance/catalog/fixture-profile-authoritative-state-<class>-1.yaml` in Quantum-L9/l9-conformance `42dcd69`, equal to that repository's `l9_conformance/catalog/INDEX.yaml` digest for the id, and each document's `id` and `conformance_class` equal the entry.
- `canonical_owner` stays `l9-conformance`. The profile bodies, membership and classification are l9-conformance's; this ledger records reachable coordinates and admits no fixture or release law.
- Decision basis: the repository owner authorized admitting these four profiles (2026-12-09, campaign "Semantic Realization and Conformance Closure"). This candidate records the coordinates; the admission record binds the exact subject separately.
## Outstanding unknowns
- l9-conformance `42dcd69` still marks all four `status: candidate`, `lifecycle_stage: candidate`, `publication.admitted: false`. Each carries `unresolved` entries (archetype requirements not assigned to a class; no product-declared fixture set known to the owner). `l9.fixture-profile/core@1` was `published` when v3.16.0 recorded it. Flipping the owner's publication state is l9-conformance's change, owner `Quantum-L9/l9-conformance`.
- Each profile's `obligation_source` names `Quantum-L9/l9-wip`; this release reads only the profile bytes.
- `l9.fixture-profile/core@1`'s recorded `distribution_path` (`catalog/fixture-profile-core-1.yaml`) no longer exists at l9-conformance `af00129` and later; its bytes moved, unchanged, to `l9_conformance/catalog/`. The admitted entry is not edited here.
## Evidence
See `RELEASE_VALIDATION.md`.
## Authority
`Quantum-L9/.github` owns these ledgers. This candidate grants no mutation, publication, merge, admission, deployment, credential, memory or execution authority.
