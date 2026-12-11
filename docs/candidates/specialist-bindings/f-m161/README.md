# F-M161 — duplicate `gate-sdk` id: authority analysis and proposed delta (candidate)

Campaign `foundation-12-10`, lane FND-L4, CTO ASSIGN [FND-A13] task 4 and CTO DIRECTIVE
[FND-A23]. Candidate only: `semantics/` is not edited, nothing is admitted, and no release is
cut. The proposed delta (`proposed-delta.md`) changes an admitted id, so it is **OWNER-RESERVED**.
The companion note on Quantum-L9/.github#364 (`docs/candidates/specialist-bindings/GATE_SDK.md`)
gives the zero-change consumer path; this directory adds the authority analysis and the delta.

## Symptom (main `1755685`, compiler `00310d56`)

`l9.compose/architecture-intelligence@1` fails `AMBIGUOUS_SEMANTICS` /
`semantic_identity_collision`, id `gate-sdk`, at `technology_capabilities:$.technologies[4]` and
`repository_registry:$.repositories[38]`. `architecture-intelligence@1` is the only profile that
selects both catalogs (`semantics/projection_profiles.yaml` lines 1884 and 1900).

## Which record is authoritative

| | Technology `gate-sdk` | Repository `gate-sdk` |
|---|---|---|
| Location | `semantics/technology_capabilities.yaml:86` | `semantics/repository_registry.yaml:418` |
| Introduced | `5744287`, 2026-09-30, #147, v3.5.0 | `a545115`, 2026-11-17, #254, ADR-040 |
| Admitted by | ADR-041 (approved tree `c971aac`) | ADR-041 (approved tree `c971aac`) |
| Consumers | `binding_catalog.yaml:160` (`l9.binding/python-gate-node@1` `target.transport_technology`); selected by `stage-architecture@1`, `stage-provider-bindings@1/@2`, `repository-operations-compiler@1`, `architecture-intelligence@1`; ADR-026 (candidate text) | `architecture-intelligence@1`; memory namespace derivation (ADR-040 §5); `scripts/validate-semantics.py:6039` pins `"gate-sdk": "Gate_SDK"` |
| Change rules | none beyond admission | `repository_id_is_immutable: true`, `repository_rename_preserves_stable_registry_id: true` (`repository_registry.yaml:31`, `:49`); the id is the folding of the coordinate `Gate_SDK` (`rc023_factory_repository_id`, `validate-semantics.py:6030-6039`) |

**History (rule 91):** the technology record is the established one: older by seven weeks, and
it has more consumers. Rule 91 on its own would keep the technology id and change the repository
id.

**Canonical law overrides that.** The repository id is not a free name. Canonical global rules
fix it as immutable (`repository_id_is_immutable`), and it is mechanically derived from the
repository coordinate by the registry's folding rule. Org semantics rank above a repository
rule (authority order; L9-MONOTONIC-001: a subordinate rule may narrow, never override). So the
repository record cannot be the one that changes. If an id must change, it is the technology
id, despite its age.

Neither record is wrong on its own. The defect is that a composition places two catalogs'
records under one identity space (see `semantic-identity-collision-v2/LANE_SPEC.md`).

## Options, minimal first

| # | Change | Admitted meaning altered | Status |
|---|---|---|---|
| 0 | Consumer migration: `l9-global-architect` moves to domain projections (gar@2, #362); no domain profile selects either catalog | none | recommended now (#364) |
| 1 | Technology successor id `gate-sdk-transport` (`proposed-delta.md`), and `binding_catalog.yaml:160` follows | technology id, one binding target; recompiles the five profiles that select technology ids | **OWNER-RESERVED** |
| — | Rename the repository id | violates `repository_id_is_immutable` and the folding rule | excluded |
| — | New composition identity-scope primitive (spec option B) | new primitive | excluded by the architecture freeze |

Option 0 removes the collision from every live consumer path without touching admitted bytes;
`architecture-intelligence@1` stays admitted and non-composable at main (L9-REVISION-001).
Option 1 is needed only if the owner requires `architecture-intelligence@1` itself to compose
again at current main.
