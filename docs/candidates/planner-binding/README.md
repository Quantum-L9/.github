# Planner consumer binding — `l9.domain-consumer-binding/strategic-planner@2` (FND-L3 candidate)

**Admission: not granted.** This is a docs-only, exact-subject candidate. It edits no file under
`semantics/` or `scripts/`. The apply into the shared catalog and validator is a later CTO ASSIGN,
sequenced with a release version the CTO chooses. Lane spec:
[`docs/campaigns/foundation-12-10/lanes/FND-L3.md`](../../campaigns/foundation-12-10/lanes/FND-L3.md).

Governing scope: Quantum-L9/Cursor-Governance
`docs/campaigns/12-10-25/planner-agent/04-pr-scope-strategic-planner-agent-canonical-projection-convergence.md`
(A2, C1–C3, G1, O1–O3) and `01-planner-convergence-recover-settled-architecture.md`, at
Cursor-Governance `715f4869cd56fafcfe0018b1f8b5f83e326e8220`.

## Baseline (doc 04 A1/A2)

| Coordinate | Value |
|---|---|
| `.github` base | `origin/main` `f45e1d3407ef0a21f407f4eb82ccff349b70a17a` |
| Highest admitted release | v3.55.0, ADR-046, admission commit `88f6f96c2c1d7b61d7be3ede05df603f2174110b`, approved `semantics/` tree `4ab86c409d815ff912b5c2d5ceb8bea290281dd2` |
| Predecessor | `l9.domain-consumer-binding/strategic-planner@1` (unchanged; `semantics/domain_consumer_bindings.yaml:133-166`) |
| Admitted retained role projections | `l9.projection/strategic-planner-value@2` (ADR-046), `l9.projection/strategic-planner-interaction@1` (ADR-030) |
| Skill source | Cursor-Governance `skills/l9-strategic-plan/SKILL.md` at `715f4869…`; frontmatter declares **no** `metadata.version` |

## The candidate binding

`records/strategic-planner@2.variant-B.yaml` is the primary candidate (CTO ANSWER FND-A15) and
`records/strategic-planner@2.variant-A.yaml` is the documented fallback. Neither record carries a
placeholder version; the structural value `1.0.0` exists only inside the witness run. Both are rendered by
`tools/candidate.py render --skill-md <Cursor-Governance>/skills/l9-strategic-plan/SKILL.md`:

- `successor_of: l9.domain-consumer-binding/strategic-planner@1`; @1 is not edited (C1).
- `consumer.identity: strategic-planner`. This is the predecessor's identity, kept exactly. The successor
  skill is named in `entrypoint.skill_name: l9-strategic-plan`. RC-034 requires a successor to keep
  its predecessor's `consumer.identity` (`scripts/validate-semantics.py` ~:16604-16620). No
  existing law requires `identity` to equal `skill_name`. So the doc 04 C2 rename blocker closes with
  **no validator change and no alias system**: identity continuity is preserved, and the approved
  skill name is bound where the schema carries it. The doc 04 C3 shape (`identity: l9-strategic-plan`) is rejected by
  RC-034 (witness `neg-identity-renamed`).
- `repository_ref: l9.repository-registry/global@1#cursor-governance` (registered).
- `entrypoint`: `{path: skills/l9-strategic-plan/SKILL.md, skill_name: l9-strategic-plan,
  skill_version: <pin>}` once the skill declares a version. Until then it is `unresolved`, with its
  reason, and it blocks `binding_activation`. The tool reads the version from the actual SKILL.md and never
  supplies one (OD-1).
- `predecessor_profiles`, the six `requires` and `identity-attribution@1` are carried from @1 unchanged.
- `conditional` contracts-conformance: **B** selects its admitted successor `@2` (ADR-043 D12; @1 is
  non-producible); **A** carries `@1` unchanged. Variant B needs the minimal successor-aware
  BINDING-001 resolution in RC-034 (below). That is a gate change, so it is OD-4.
- `authority` unchanged: no permission, action authority externally resolved.
- `unresolved`: `predecessor_migration_dispositions` stays unresolved (blocks `consumer_migration`)
  until the owner accepts the dispositions (OD-2, OD-3). `unresolved: []` is a target state, not a declaration (doc 04 C3).

No new strategic primitive, repository, Meta-Planner, profile, domain or pattern.

## Shared-file delta the apply will need (CTO-owned; `tools/candidate.py apply`)

1. `semantics/domain_consumer_bindings.yaml`: append the binding after `claude-code@2`.
2. `scripts/validate-semantics.py`: add the id to `DOMAIN_BINDING_IDS` and update the inventory
   message (RC-034 enumerates its bindings).
3. Variant B only: in `_rc034_bindings`, resolve `DOMAIN_SUCCESSORS` ids to their domain record for
   BINDING-001 and the COMPOSE-002 bound set. That is three anchored replacements, and every existing
   binding check stays as strict as before.
4. A release directory and `HASHES.sha256`. Every positive case fails only
   `SC-008 docs/semantic-foundation/v3.55.0/HASHES.sha256 ./semantics/domain_consumer_bindings.yaml`
   until a release is cut. The release version is the CTO's.

## Predecessor migration (doc 04 G1)

`evidence/migration_dispositions.json` gives all 14 recorded omissions (2 `authority_model` and
12 `vocabulary`) a candidate disposition `retained_role_projection` from an admitted record of the
same consumer:

| Nodes | Retained by | Admitted | Applies when |
|---|---|---|---|
| `authority_model#$.strategic_authority`, `#$.strategic_cognition_authority` | `strategic-planner-value@2` | ADR-046 | quantified Strategic Value claim |
| 12 GT terms (`actor_response_model` … `strategy_profile`) | `strategic-planner-interaction@1` | ADR-030 | strategic interaction analysis |

Not established: this is selector-level coverage, not producer output (G2/O3); the 116 added
selections are unreviewed (G3).

## OWNER DECISIONS

| Id | Decision | Candidate default |
|---|---|---|
| OD-1 | **OWNER/CONSUMER item, owned by the Cursor-Governance / strategic-plan owner, not Foundation:** `l9-strategic-plan` must declare a skill version. Sources searched (CTO ANSWER FND-A15): Cursor-Governance `skills/l9-strategic-plan/SKILL.md` frontmatter and `agents/*.yaml` at `715f4869` declare none; `Quantum-L9/l9-strategic-plan` was not found or not accessible to this session (`add_repo` and `list_repos` returned nothing), so no version could be read there. No version is invented here (doc 05:244) | Entrypoint `unresolved` until a version is declared, then re-render with `--skill-md` |
| OD-2 | Accept `retained_role_projection` by SPV@2 for the two authority nodes, including whether a default (non-numerical) planning episode needs them unconditionally | Conditional retention as admitted |
| OD-3 | Accept `retained_role_projection` by SPI@1 for the 12 GT terms | Conditional retention as admitted |
| OD-4 | contracts-conformance `@2` (variant B, plus the BINDING-001 delta) or `@1` (variant A, non-producible) | **B, settled by CTO ANSWER FND-A15**: B is the primary candidate and A the documented fallback; the BINDING-001 delta is folded into the CTO's binding apply PR in the shared-file slot, never into this PR |

## Predicted subject and witnesses

Reproduce: `bash docs/candidates/planner-binding/tools/witness.sh <scratch> origin/main`.
Results: `evidence/witnesses.txt`, `evidence/subject.json`.

- Subject (discovered against admitted base `88f6f96c…`, closure `pass`, no revisions, no
  unclassified changes): `canonical_sources: [l9.source/domain-consumer-bindings@1]`. The binding is
  captured by its source ledger, so no discovery extension is needed (doc 04 O2). The validator delta
  is not a semantic subject.
- RC-034 passes in all four positive cases (current and structural, for A and B). Seven negative
  controls fail closed in RC-034: identity renamed, `skill_version` missing, a `@2` selection without
  successor resolution, wrong predecessor, unregistered repository, permission grant, and a skill
  carrying `actor_ref`.
- The structural cases use `--structural-skill-version 1.0.0` only to prove the resolved entrypoint
  shape. That value is not a pin.
