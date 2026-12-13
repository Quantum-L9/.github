# Auditor and Coding Agent consumer bindings — FND-L4 task 3 (candidate, not admitted)

Campaign `foundation-12-10`, lane FND-L4 (`docs/campaigns/foundation-12-10/lanes/FND-L4.md`).
Docs-only. Nothing here edits `semantics/`, admits, or records a disposition; the apply into
`semantics/domain_consumer_bindings.yaml` and `scripts/validate-semantics.py` is the Foundation
CTO's, by a later ASSIGN. Disposition vocabulary as proposed in task 2 (`carried`, `removed`,
`unresolved`; PROJECTION-001, PROJECTION-014, L9-UNKNOWN-001).

Governing scope: the `.github`-owned parts of Cursor-Governance
`docs/campaigns/12-10-26/auditor-skill/01-bound-auditor-realization-and-legacy-cto-audit-retirement.md`
(715f4869) §4 A1–A2, and Quantum-L9/.github#352 Workstream A.

## Auditor

### Execution profile: `l9.projection/auditor-execution@2`, reused unchanged

Admitted in v3.55.0 (ADR-046). Not touched here: it is a `runtime` profile consumed by the
Cursor-Governance Auditor mode (A1, that repository's change), not a domain projection, so a
domain-consumer binding cannot select it (`a_binding_selects_domain_projection_profiles_only`).
Its one `.github`-side blocker was the downstream verifier's `reference_closure` gap, which
FND-L4 task 1 closes.

### PR Audit: `l9.domain-consumer-binding/pr-audit@1` (`pr_audit_binding.candidate.yaml`)

A2 asks for an admitted PR Audit domain-consumer binding to replace the legacy
`l9.projection/pr-audit@1` (`consumer` class) knowledge binding. None exists. The candidate:

- consumer `l9-pr-audit`, skill in `cursor-governance`;
- requires architecture, contracts-conformance, governance, evidence-provenance,
  capabilities-dependencies, identity-attribution; signals and strategic-value conditional on
  `explicit_task_requirement` (A2's domain set);
- predecessor `l9.projection/pr-audit@1`; authority `binding_grants_permissions: false`,
  `action_authority: externally_resolved`.

The `entrypoint` coordinate is closed; one real blocker stays explicit (L9-UNKNOWN-001):

| Coordinate | Blocks | Why |
|---|---|---|
| `entrypoint` | closed | Bound to `skills/l9-pr-audit/SKILL.md`, `l9-pr-audit` `1.0.0`, the version Cursor-Governance declared in #2034 (main `541a04f4c9b0e8588c3da39c041bd344f2f02631`, M-ASN-CG-140). |
| `predecessor_migration_dispositions` | `consumer_migration` | 33 of the 96 `pr-audit@1` nodes are carried by no domain (`evidence/pr_audit_equivalence.json`). |

Uncarried `pr-audit@1` nodes, proposed `unresolved` (OWNER DECISION):

| Source class | Nodes | Rationale |
|---|---:|---|
| `vocabulary` | 27 | Defined terms the audit cites (`authority`, `law`, `provenance`, `invalidation`, `receipt`, `validation_receipt`, `hard_constraint`, …). Removing them leaves the audit citing undefined terms. |
| `lifecycle` | 2 | `global_rules`, `state_semantics`: when an approval or receipt stops being current. |
| `artifact_model`, `authority_model`, `capabilities`, `error_taxonomy` | 1 each | `authority_classes`, `global_admission_rules`, `state_dimension_rules` (file presence never proves reachability), `result_domains`. |

No registered domain carries any of them (`would_be_carried_by` is empty on all 33). Carrying
them needs a domain successor that selects them, which is new domain selection, not new
semantics; that is the owner's call, so the table does not propose it.

## Coding Agent: `l9.domain-consumer-binding/coding-agent@2` (`coding_agent_binding.candidate.yaml`)

`coding-agent@1` is migration-complete (0 of 33 predecessor nodes missing) but declares
`added_selection_review` unresolved, blocking `consumer_migration`: its domains add 133
selections nobody reviewed for authority neutrality. The candidate is the successor that
records that review as done: identical to @1 (same consumer, entrypoint `1.3.0`, predecessor,
authority) except `unresolved: []` and, under FND-D11-CC2, `contracts-conformance@2` in place of
`@1`. With `@2` its domains add 134 selections: the 133 above plus
`$.invariants[?(@.id=="L9-AUDIT-001")]`, which `@2` carries. It becomes admissible only if the owner accepts
the review below.

Review (`evidence/coding_agent_equivalence.json`, every added node with its selecting domain):

- **Selections grant nothing.** Each of the eight bound domains lists
  `execution_publication_or_merge_authority_grant` and `obligation_not_admitted_in_a_selected_source`
  under `forbidden`; the binding's authority is `binding_grants_permissions: false`,
  `action_authority: externally_resolved` (BINDING-004).
- **119 of 134** added nodes come from source classes that state no authority or identity.
- **15 are authority-describing**: `authority_model` `$.authority_classes`, `$.promotion_rules`
  (governance@1); `actor_registry` `$.actors`, `$.aliases`, `$.alias_rules`; `surface_registry`
  `$.surfaces`, `$.aliases`, `$.alias_rules`; `identity_model` seven sections
  (identity-attribution@1). They describe who holds authority and how identity resolves; none
  confers any (`a_binding_grants_no_permission_or_action_authority`).

Proposed verdict: the 134 added selections are authority-neutral. **OWNER DECISION**: accept,
and admit `coding-agent@2` with `added_selection_review` closed, or keep @1's coordinate
open.

## Proposed registration of `pr-audit@1`, `coding-agent@2`, `claude-code@3` and `cursor@2` with `contracts-conformance@2` (auditor-chain subject)

**Status: proposed, not registered.** This PR does not change
`semantics/domain_consumer_bindings.yaml`. None of the four bindings is registered by this PR or
by its merge: they are registered only when the owner admits the release that applies
`records/pr-audit-registration.diff`. Every result below that names a registration verdict was
produced in a scratch clone with that diff applied, not in this PR's tree.

Two parts, landing separately:

1. **RC-034 version derivation**, committed in `scripts/validate-semantics.py` on this branch
   (no semantics change, no new schema field). BINDING-001 and COMPOSE-002 now parse each
   declared profile reference with the existing `DOMAIN_PROFILE_ID` helper and resolve it
   against the profiles `_rc034_profiles` registered (the eight `@1` profiles plus
   `DOMAIN_SUCCESSORS`). No version literal was swapped: an `@1` binding resolves to its `@1`
   profile and an `@2` binding to the registered `@2` profile, each on its own terms.
   - COMPOSE-002 checks cross-domain references by domain name, because a successor shares its
     predecessor's versionless record. ADR-043 (`docs/adr/ADR-043-…md:177`) maps `@2` to
     `l9.domain/contracts-conformance@1`, and D6 keeps that record.
   - Every admitted `@1` binding passes unchanged: RC-034 passes with 8 bindings.
   - A successor-selection witness re-points every binding that requires
     `contracts-conformance@1` at `@2`, and RC-034 must accept it. With BINDING-001 put back
     to `@1`-only, the witness fails on `manus@1`.
   - D47: a binding declaring the unregistered `contracts-conformance@3` fails BINDING-001.
   - D48: a binding selecting `@2` without `evidence-provenance@1` fails COMPOSE-002.
   - D49: a binding requiring `contracts-conformance@1` and conditionally selecting `@2` fails
     BINDING-002, which counts domains, not profile ids (Codex finding on #389).
   - RC-034-NEG has 50 cases.
   - D30 and D31 take the current `claude-code` host binding as the highest registered
     `l9.domain-consumer-binding/claude-code@N` in `DOMAIN_BINDING_IDS`, so they keep testing
     the live host binding after `claude-code@3` is appended (`41c4dff`).
2. **The proposed registration**: `records/pr-audit-registration.diff` (sha256
   `05c696cf0b4087674836ce97a9ac01142e0d41c7cb901239d5feb9e970f0fc20`), the exact apply on top
   of part 1. Per CTO ruling 2 it covers all four candidate bindings; once applied in an
   admitted release, it appends
   `l9.domain-consumer-binding/pr-audit@1`, `coding-agent@2`, `claude-code@3` and `cursor@2`
   (each successor with `successor_of` its predecessor) to
   `semantics/domain_consumer_bindings.yaml`, and adds the four ids to `DOMAIN_BINDING_IDS`.
   This PR does not write `semantics/`. The diff is applied at relay, the way the CNV-17
   registration was, and registration happens only through admission of that release.

No domain record is added. Before part 1, BINDING-001 accepted only `@1` ids and COMPOSE-002
stripped only `@1`, so no binding could select the admitted successor.

Evidence produced in a **scratch clone**, not in this PR's tree: a clone of `41c4dff` (part 1)
on main `88fa4077` with the diff applied and committed as scratch commit `52cdf4fa`
(`evidence/pr_audit_registration.json`). The `REGISTERED` verdict below is the closure tool's
verdict for that scratch tree. It shows that the subject would close if the diff were applied;
it does not register anything. To reproduce it:

```bash
git clone https://github.com/Quantum-L9/.github scratch && cd scratch
git checkout --detach 41c4dff463075717f29cc4156548cc2f91580c75
git apply docs/candidates/specialist-bindings/records/pr-audit-registration.diff
git commit -qam 'scratch: apply pr-audit registration diff'
python3 scripts/validate-semantics.py
S=$(mktemp -d)
python3 .claude/skills/l9-projection-admission/scripts/discover_admission_subject.py --checkout . --base 88fa40776dc926e569d3832ec33c527a7ee3c988 --write-subject "$S/subject.json"
python3 .claude/skills/l9-projection-admission/scripts/check_admission_closure.py --checkout . --subject "$S/subject.json" --require registered --main-ref 88fa40776dc926e569d3832ec33c527a7ee3c988
git rev-parse HEAD:semantics   # a1e4c6a801d4ecb5e63f7db3457365963eb69682
```

Results in that scratch clone:

- `validate-semantics.py`: RC-034 pass (12 bindings, every cross-domain reference bound);
  RC-034-NEG pass, 50 cases. The only failure is SC-008: the open release `v3.57.0` records the
  pre-apply bytes of `semantics/domain_consumer_bindings.yaml`. It clears when the release that
  carries this subject records the applied bytes.
- `discover_admission_subject.py --base 88fa4077`: status `pass`, no gaps;
  subject `canonical_sources: [l9.source/domain-consumer-bindings@1]`
  (`evidence/pr_audit_registration_subject.json`).
- `check_admission_closure.py --require registered`: `REGISTERED`, registration `pass`, no
  gaps. Subject digest
  `sha256:3d05172436f5c9ba586d42bfade89a27621f31aea9ece67fee07b8ef28c3dff3`. Unresolved:
  `ci_verification` and `ci_suite:l9-projection-admission` (CI obligations).
- Applied `semantics/` tree: `a1e4c6a801d4ecb5e63f7db3457365963eb69682`.
- The subject digest equals the one-binding draft's: the subject declares the same canonical
  source, and the applied tree carries the content difference.

The binding keeps `predecessor_migration_dispositions` unresolved (`blocks:
consumer_migration`): the 33 dispositions below are owner dispositions.

### Dispositions of the 33 `pr-audit@1` selections no bound domain carries

The source is `.github`'s own mechanically generated evidence: `binding_equivalence.py` output
`evidence/pr_audit_equivalence.json`, last changed at `0ad190c7` and on main since #363
(`88fa4077`). Cursor-Governance has no equivalence record for this binding.

For each node the evidence decides one fact: no domain the candidate binds carries it
(`would_be_carried_by: []`). It cannot decide the disposition, because the choice between
removing the selection and having a domain successor select it changes what an audit can cite.
So every row is an owner disposition for the CTO, and none is guessed. The table is generated
from the evidence with `jq`, in the evidence's order.

| # | Source class | Node | Carried by a bound domain | Disposition |
|---|---|---|---|---|
| 1 | `artifact_model` | `$.authority_classes` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 2 | `authority_model` | `$.global_admission_rules` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 3 | `capabilities` | `$.state_dimension_rules` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 4 | `error_taxonomy` | `$.result_domains` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 5 | `lifecycle` | `$.global_rules` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 6 | `lifecycle` | `$.state_semantics` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 7 | `vocabulary` | `$.terms.admission_decision` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 8 | `vocabulary` | `$.terms.authority` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 9 | `vocabulary` | `$.terms.bounded_autonomy` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 10 | `vocabulary` | `$.terms.canonical_source` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 11 | `vocabulary` | `$.terms.conformance` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 12 | `vocabulary` | `$.terms.constraint` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 13 | `vocabulary` | `$.terms.dependency_scoped_invalidation` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 14 | `vocabulary` | `$.terms.derived_artifact` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 15 | `vocabulary` | `$.terms.hard_constraint` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 16 | `vocabulary` | `$.terms.impact_analysis` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 17 | `vocabulary` | `$.terms.invalidation` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 18 | `vocabulary` | `$.terms.law` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 19 | `vocabulary` | `$.terms.mechanical_validation` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 20 | `vocabulary` | `$.terms.projection` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 21 | `vocabulary` | `$.terms.provenance` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 22 | `vocabulary` | `$.terms.published` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 23 | `vocabulary` | `$.terms.receipt` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 24 | `vocabulary` | `$.terms.semantic_digest` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 25 | `vocabulary` | `$.terms.semantic_equivalence` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 26 | `vocabulary` | `$.terms.semantic_owner` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 27 | `vocabulary` | `$.terms.semantic_ownership` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 28 | `vocabulary` | `$.terms.semantic_preservation` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 29 | `vocabulary` | `$.terms.state_change` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 30 | `vocabulary` | `$.terms.surgical_revision` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 31 | `vocabulary` | `$.terms.unsat_core` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 32 | `vocabulary` | `$.terms.validation` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |
| 33 | `vocabulary` | `$.terms.validation_receipt` | none (`would_be_carried_by: []`) | owner (CTO): remove, or a domain successor that selects it |


## Reproduce

```bash
python3 docs/candidates/specialist-bindings/tools/binding_equivalence.py --check
python3 docs/candidates/specialist-bindings/tools/predict_subject.py --scratch "$SCRATCH/t3" \
  --candidate docs/candidates/specialist-bindings/pr_audit_binding.candidate.yaml \
  --candidate docs/candidates/specialist-bindings/coding_agent_binding.candidate.yaml \
  --out "$SCRATCH/subject.json"
```

At main `1755685`, with both candidates applied in a scratch clone:

- predicted subject (`evidence/specialist_predicted_subject.json`, base `88f6f96c` v3.55.0):
  `canonical_sources: [l9.source/domain-consumer-bindings@1]`;
- `scripts/validate-semantics.py`: every rule passes except SC-008, the v3.55.0 release
  `HASHES.sha256` entry for `semantics/domain_consumer_bindings.yaml`. That clears only when a
  release records the new bytes, which is release sequencing (the CTO's), so `make validate`
  is not 0 until then. No RC-034 BINDING or COMPOSE failure.
