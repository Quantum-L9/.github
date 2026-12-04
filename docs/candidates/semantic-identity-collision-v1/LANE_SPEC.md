# Lane spec: semantic identity collision on `gate-sdk` (G-AMB, spec only)

Lane id: `G-AMB-spec`. CTO session: `session_017xwbxwwt3vXzKi2TLeyo2b`.
Status: **specification only. The build below is not approved.** It revises a canonical
identity, so it needs the operator's decision, and that decision comes after v3.46.0 is
admitted.

Verified against `origin/main` at `d0d292721046cc5e6e5083ee798aa652728d9af1` unless
another revision is named.

## Finding

Composing `l9.projection/architecture-intelligence@1` from `.github` `main` fails
`AMBIGUOUS_SEMANTICS`, with kind `semantic_identity_collision` and id `gate-sdk`.

- **Static confirmation (by the .github CTO).** Engine `l9-semantic-compiler-engine` at
  `eeac5d28`, `passes/projection.py:1517-1529`, applies the composition policy at
  [semantics/composition_profiles.yaml:62-76](../../../semantics/composition_profiles.yaml):
  `l9.compose/architecture-intelligence@1`, `semantic_identity_collision: require_equivalence`,
  `conflict_result: invalid`. That engine repository is not in this lane's repository set,
  so this lane has not read the engine lines itself.
- **Runtime confirmation.** The Cursor-Governance re-bind lane (G28).
- **Why the ids collide.** The profile selects both catalogs:
  - [semantics/projection_profiles.yaml:1779](../../../semantics/projection_profiles.yaml)
    `'$.technologies[?(@.class=="transport")]'` (inside the `technology_capabilities`
    block at :1772);
  - [semantics/projection_profiles.yaml:1794](../../../semantics/projection_profiles.yaml)
    `$.repositories` (inside the `repository_registry` block at :1788). The brief cited
    :1792; on `d0d2927` the selector is at :1794.

  Both blocks belong to `l9.projection/architecture-intelligence@1`, which starts at :1514.
  The only id present in both selected sets is `gate-sdk`.

## The two declarations

They share an id and nothing else.

| | Technology | Repository |
| --- | --- | --- |
| Location | [semantics/technology_capabilities.yaml:86-98](../../../semantics/technology_capabilities.yaml) | [semantics/repository_registry.yaml:418-424](../../../semantics/repository_registry.yaml) |
| Meaning | `class: transport`, provides `gate_routed_transport`, `TransportPacket`, `gate_client_surface`; target role `constellation_transport_binding`; constraints `gate_is_routing_authority`, `application_does_not_require_peer_urls` | coordinate `github/Quantum-L9/Gate_SDK`, lifecycle `current`, class `l9.repository-class/l9@1` |
| Introduced by | `5744287` (#147, v3.5.0) | `a545115` (#254, ADR-040) |
| Referenced by | [semantics/binding_catalog.yaml:160](../../../semantics/binding_catalog.yaml) `transport_technology: gate-sdk` | memory namespace derivation (ADR-040 §5) |

The collision is present at `d0d2927` (technology :86, repository :418), and also at #286's
head `6c12bf73aa1b1707924aa32280e5034ce5ff25e6`, read over REST at the same lines. It
predates #286, and #286's file list touches neither catalog.

## Authority

- **No precedence between the catalogs.**
  [semantics/canonical_sources.yaml:57-62](../../../semantics/canonical_sources.yaml)
  (`l9.source/technology-capabilities@1`) and
  [:219-224](../../../semantics/canonical_sources.yaml) (`l9.source/repository-registry@1`)
  both declare `canonical: true`. No law scopes ids across catalogs, so whether ids are
  global or per catalog is **UNKNOWN**.
- **The registry id cannot move.**
  [semantics/repository_registry.yaml:31](../../../semantics/repository_registry.yaml)
  declares `repository_id_is_immutable: true`.
  [ADR-040 §5](../../adr/ADR-040-organization-complete-repository-registry.md) (line 29)
  makes every registry id the folding of its repository name (`Gate_SDK` → `gate-sdk`).
  RC-023 enforces this, and memory derives namespace addresses from the id.
- **Conclusion.** The only lawful resolution is to rename the technology id.

## Proposed build (NOT APPROVED)

1. In `semantics/technology_capabilities.yaml`, rename `gate-sdk` to `gate-sdk-transport`
   and leave its content unchanged.
2. Update the reference at `semantics/binding_catalog.yaml:160`.
3. In `scripts/validate-semantics.py`, add a cross-source check for each composition
   profile that mirrors
   [semantics/composition_engine_contract.yaml:64-66](../../../semantics/composition_engine_contract.yaml)
   and enforces it statically, before composition:
   - reject a component asserted twice, even when byte-identical;
   - allow an identity-bearing record that two sources assert with the same id only when
     the two are canonically equivalent;
   - reject records that share an id but are not equivalent.

   Add negative cases for both rejections. Keep the existing identity-registry check, which
   ends at :1543 with `"duplicate identity id"` and only checks within one catalog.
   RC-023 and `ops/register-org-repository.py` should also refuse a repository id that
   collides with an id in any composed catalog.
4. Cut an additive successor release, v3.47.0, with an ADR that amends ADR-040 and
   supersedes the #147 id, plus a declared `revisions` entry for the renamed technology.
5. Re-pin digests for every affected projection profile and composition.
6. Sequence as in D13: the consumer re-production PR is ready and proven before the
   semantics PR merges.

## Consumers touched by the rename

### Profiles that select either catalog

From [semantics/projection_profiles.yaml](../../../semantics/projection_profiles.yaml) on
`d0d2927`:

| Profile | Technology selector | Repository selector | Collides today |
| --- | --- | --- | --- |
| `l9.projection/architecture-intelligence@1` | :1772-1779, classes language, framework, datastore, **transport** | :1788-1794 `$.repositories` | **yes**: transport `gate-sdk` and repository `gate-sdk` |
| `l9.projection/stage-architecture@1` | :944-948, `$.technologies[*].id` etc. | none | no: technology catalog only |
| `l9.projection/stage-provider-bindings@1` | :1014-1016, `$.technologies` | none | no: technology catalog only |
| `l9.projection/repository-operations-compiler@1` | :1424-1428, python, toml, makefile only | none | no: does not select `gate-sdk` |

Source-class declarations: `technology_capabilities` at :97-98 and `repository_registry` at
:139-140.

`l9.projection/architecture-intelligence@1` is the only profile that selects both catalogs.
Each row above was checked by walking the YAML nesting up from the selector to the
profile's `sources:` key. Lines :3470-3471 (`$.technologies[?(@.class=="target")]`) and
:3508-3509 (`$.repositories[*]`) are not profile sources: they sit under the catalog-wide
`forbidden_constraints.definitions` block, starting at :3455, as `excluded_selections` of
`target_rendering_details` and `repository_local_policy_as_global_law`. They exclude content
from payloads; they select nothing, so they cannot collide.

The one composition over that profile, from
[semantics/composition_profiles.yaml](../../../semantics/composition_profiles.yaml), applies
`semantic_identity_collision: require_equivalence`:

- `l9.compose/architecture-intelligence@1` (:62-76): fails today.

`stage-architecture@1` and `stage-provider-bindings@1` select `gate-sdk` (the technology), so
their projection digests change with the rename even though they do not collide.

### `git grep -n 'gate-sdk'` in `Quantum-L9/.github` (`d0d2927`)

| Hit | Refers to | Changes under the rename |
| --- | --- | --- |
| `semantics/technology_capabilities.yaml:86` | technology | **yes**, the rename itself |
| `semantics/binding_catalog.yaml:160` | technology | **yes** |
| `semantics/repository_registry.yaml:418` | repository | no, immutable |
| `scripts/validate-semantics.py:6037` (`"gate-sdk": "Gate_SDK"`) | repository (id-fold table) | no |
| `scripts/validate-semantics.py:7166` | repository (negative case: renames the registry entry) | no |
| `scripts/validate-semantics.py:7351`, `:7358` | repository (`repositories[gate-sdk].organization_admission`) | no |
| `ops/test-register-org-repository.py:250` | repository | no |
| `docs/adr/ADR-026-manifest-interface-surface-and-python-gate-node-binding.md:12`, `:44` | technology | no: accepted ADR, immutable. The successor ADR names the supersession |
| `docs/semantic-foundation/v3.29.0/MANIFEST.md:112`, `README.md:36`, `RELEASE_VALIDATION.md:14` | technology | no: immutable release record |
| `docs/semantic-foundation/v3.43.0/MANIFEST.md:147` | repository | no: immutable release record |
| `docs/candidates/domain-projection-architecture-v1/evidence/migration_equivalence.json:591` (`$.technologies[?(@.id=="gate-sdk")]`) | technology | evidence of an earlier candidate. Whether it should be regenerated is **UNKNOWN**; it is not law |

### `git grep -n 'gate-sdk'` in Cursor-Governance (`$HOME/.cursor-governance`, read-only, `d2188b5`)

| Hit | Refers to | Changes under the rename |
| --- | --- | --- |
| `generated/governance/architecture_intelligence/composed.json:6881` | technology (class `transport`) | **yes**, on re-production |
| `generated/governance/architecture_intelligence/projections/technology_capabilities.projection.json:236` | technology | **yes**, on re-production |
| `ops/graphiti/group_registry.yaml:56` | repository / memory namespace (`github: Quantum-L9/Gate_SDK`) | no |
| `tests/ops/memory/test_namespace_context.py:284` (`"Quantum-L9/Gate_SDK": "gate-sdk"`) | repository / memory namespace | no |
| `docs/plans/archive/invariant_citation_map_e4fbc4f1.plan.md:70` | a CI job name (`gate-sdk-tests`) | no |
| `environment/program-execution/Run 1 Agent Feedback.md:29`, `:60`, `:62` | campaign and worktree names | no |
| `reports/end-session/governance-handoff/2026-11-07-pr839-db9c804b328b.md:15`, `:16`, `:26`, `:27` | friction ids | no |

Observed but not acted on: at `d2188b5`, Cursor-Governance's committed
`architecture_intelligence` bundle contains `gate-sdk` once, as the technology. Its
`repository_registry.projection.json` has no `gate-sdk` hit, so that bundle predates
`a545115`. Re-producing it against current `main` is what surfaces the collision, which is
consistent with G28.

### Outside these two repositories

**UNKNOWN.** This lane has not read other consumers: product repositories, the compiler
engine, Gate_SDK itself, or any other bundle consumer.

### Governance CTO's list

_Reserved for the Governance CTO's own enumeration of consumers touched by the rename._

## Scope of this lane

- Exclusive write path: `docs/candidates/semantic-identity-collision-v1/LANE_SPEC.md`.
- Non-goals: no `semantics/` edit, no `scripts/` edit, no release or ADR, and no path owned
  by #284, #285, #286 or #287.
- Done: this file is published as its own PR and its CI is green on everything a docs-only
  change can affect.

## Decisions

- D5, with the D16 pattern: this lane runs from a `Quantum-L9/.github` source checkout as a
  recorded exception to the 2026-11-20 source ruling.
- D17: spec only; the build is not approved. The master allows this lane while #284 waits on
  Core.
