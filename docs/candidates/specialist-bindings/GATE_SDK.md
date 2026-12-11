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
   alters admitted meaning; neither is proposed here.

## Reproduce

```bash
# the gate's own producer path, subject = architecture-intelligence@1 and its composition
python3 .claude/skills/l9-projection-admission/scripts/check_admission_closure.py --checkout . \
  --subject <subject naming the two profiles> --require downstream \
  --compiler-src ../l9-semantic-compiler-engine --output-root "$SCRATCH/out"
grep -n "technology_capabilities:\|repository_registry:" semantics/projection_profiles.yaml
```
