# F-M161 — `gate-sdk` identity collision: minimal disambiguation (FND-L4 task 4, candidate)

Campaign `foundation-12-10`, lane FND-L4 (`docs/campaigns/foundation-12-10/lanes/FND-L4.md`),
CTO ASSIGN [FND-A13] task 4. Candidate only: no `semantics/` edit, no admission, no release.

## Finding, reproduced at main `1755685`, compiler `00310d56`

Composing `l9.compose/architecture-intelligence@1` fails:

```
typed_failure: l9.semantic-compiler.error/AMBIGUOUS_SEMANTICS
kind: semantic_identity_collision   id: gate-sdk
locations: technology_capabilities:$.technologies[4]  repository_registry:$.repositories[38]
```

`semantics/technology_capabilities.yaml:86` (`class: transport`) and
`semantics/repository_registry.yaml:418` (coordinate `github/Quantum-L9/Gate_SDK`) both use the
bare id `gate-sdk`. Both are admitted bytes (ADR-041, approved tree `c971aac`).

## Existing candidate

`docs/candidates/semantic-identity-collision-v2/LANE_SPEC.md` (spec only, on main) gives three
options. Under this campaign's frozen architecture (no new primitive, no new pattern):

| Option | What it changes | Fit |
|---|---|---|
| A | Amends the admitted `source_class_namespace` identity rule in `composition_engine_contract.yaml` | Changes admitted contract meaning: owner-reserved |
| B | Adds a new placement strategy and `l9.compose/architecture-intelligence@2` | A new composition primitive: excluded by the freeze |
| C | Successor technology record (`gate-sdk-transport`), retiring the admitted id from selection | Alters an admitted id and moves `stage-architecture@1`, `stage-provider-bindings@1/@2`, `binding_catalog`: owner-reserved |

## Minimal disambiguation without changing admitted meaning (recommended)

The collision exists only where one composition selects both catalogs. At main exactly one
profile does: `l9.projection/architecture-intelligence@1` (`semantics/projection_profiles.yaml`
lines 1884 and 1900). `technology_capabilities` is otherwise selected only by
`stage-architecture@1`, `stage-provider-bindings@1`, `stage-provider-bindings@2` and
`repository-operations-compiler@1`, none of which also selects `repository_registry`. No domain
profile selects either catalog.

`architecture-intelligence@1` has one consumer, `l9-global-architect`, and it is a
`predecessor_profiles` entry of `l9.domain-consumer-binding/gar@1`. The consumer's migration onto
domain projections (gar@2, FND-L4 task 2, Quantum-L9/.github#362) removes the colliding
composition from that consumer's path without editing either admitted record. In that binding, the
`technology_capabilities` and `repository_registry` selections are proposed `removed` and
`unresolved` respectively (OWNER DECISION, `evidence/gar_dispositions.json` on #362).

So:

1. **No admitted id changes.** Both `gate-sdk` records stay as admitted. The collision is
   resolved for the consumer by migration, not by renaming.
2. **`architecture-intelligence@1` stays as admitted, and stays non-composable at main.** An
   admitted revision is immutable (L9-REVISION-001). Its composed bundle in Cursor-Governance
   (`generated/governance/architecture_intelligence/`) remains valid only at its locked authority
   revision. Replaying it at a revision that holds both records fails (FR-054). Retiring that
   bundle once gar@2 is admitted and bound is a Cursor-Governance change.
3. **Owner-reserved, only if the owner requires `l9.compose/architecture-intelligence@1` to
   compile at current main again:** option C, or option A as an admitted contract revision. Each
   alters admitted meaning. Of the two, C is the only id change canonical law allows (below), and
   its delta is drafted under "Proposed delta (option C)", OWNER-RESERVED.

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
records under one identity space.

## Proposed delta (option C) — OWNER-RESERVED, not applied

Applies only on an explicit owner decision to change the admitted technology id. Against main
`1755685`.

```diff
--- a/semantics/technology_capabilities.yaml
+++ b/semantics/technology_capabilities.yaml
-  - id: gate-sdk
+  - id: gate-sdk-transport
     class: transport
--- a/semantics/binding_catalog.yaml
+++ b/semantics/binding_catalog.yaml
     technology: python
-    transport_technology: gate-sdk
+    transport_technology: gate-sdk-transport
     semantic_profile: gate_node_shell
```

- The technology catalog has no successor or alias field, so the id changes in place in a new
  release, declared as a revision of `l9.source/technology-capabilities@1`.
  `l9.binding/python-gate-node@1` is admitted: the owner chooses between a declared revision and a
  `python-gate-node@2` successor.
- `scripts/validate-semantics.py` needs no change. The repository pins (`6039`, `7168`, `7353`)
  stay. The negative case at line 20727 still rejects its mutation.
- What moves: the artifacts of `stage-architecture@1`, `stage-provider-bindings@1/@2`,
  `repository-operations-compiler@1` and `architecture-intelligence@1` are recomputed. ADR-026's
  candidate text is amended before any admission of its content. `repository_registry.yaml` is
  unchanged.

Evidence: a scratch clone of main `1755685` with exactly these two edits (commit `d2a548b`).
- `check_admission_closure.downstream()` on `architecture-intelligence@1` and its composition,
  compiler `00310d56`: **pass**. 24 projections and 1 composition are verified independently,
  every negative control is rejected, and two runs are byte-identical. At main the same
  composition fails `AMBIGUOUS_SEMANTICS`.
- `scripts/validate-semantics.py`: everything passes except SC-008 for the two edited files (the
  v3.55.0 HASHES rows), which only a release record clears.

## Reproduce

```bash
# the gate's own producer path, subject = architecture-intelligence@1 and its composition
python3 .claude/skills/l9-projection-admission/scripts/check_admission_closure.py --checkout . \
  --subject <subject naming the two profiles> --require downstream \
  --compiler-src ../l9-semantic-compiler-engine --output-root "$SCRATCH/out"
grep -n "technology_capabilities:\|repository_registry:" semantics/projection_profiles.yaml
```
