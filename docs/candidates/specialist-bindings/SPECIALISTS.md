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

## Registration of `pr-audit@1` with `contracts-conformance@2` (auditor-chain subject)

`records/pr-audit-registration.diff` (sha256
`c8e58674ba0a0b995c36ff6adbd2840ea31fa318e774e895adc7241f9148a310`) is the exact apply. This PR
does not write `semantics/`; the diff is applied at relay, the way the CNV-17 registration was.
It changes two files:

- `semantics/domain_consumer_bindings.yaml`: appends `pr_audit_binding.candidate.yaml` as
  `l9.domain-consumer-binding/pr-audit@1` (the `predict_subject.py` apply).
- `scripts/validate-semantics.py`, RC-034:
  - `DOMAIN_BINDING_IDS` gains `pr-audit@1`.
  - BINDING-001 resolves the declared domain successors (`DOMAIN_SUCCESSORS`) as well as the
    eight `@1` profiles.
  - COMPOSE-002 maps a successor profile to its domain record, so `contracts-conformance@2`
    checks the cross-domain references of `l9.domain/contracts-conformance@1`.
  - Two negative cases: D47 (a binding selects an undeclared successor version, fails
    BINDING-001) and D48 (a binding selects `@2` without `evidence-provenance@1`, fails
    COMPOSE-002).

No domain record is added. ADR-043 (`docs/adr/ADR-043-…md:177`) records that RC-034 maps `@2`
to the `l9.domain/contracts-conformance@1` record and that D6 keeps that record. The validator
change applies exactly that to bindings: before it, BINDING-001 accepted only `@1` ids and
COMPOSE-002 stripped only `@1`, so no binding could select the admitted successor.

Applied in a scratch clone of this PR's head `52d795aa` on main `88fa4077`
(`evidence/pr_audit_registration.json`):

- `validate-semantics.py`: RC-034 pass (9 bindings, every cross-domain reference bound);
  RC-034-NEG pass, 49 cases. The only failure is SC-008: the open release `v3.57.0` records the
  pre-apply bytes of `semantics/domain_consumer_bindings.yaml`. It clears when the release that
  carries this subject records the applied bytes.
- `discover_admission_subject.py --base 88fa4077`: status `pass`, no gaps;
  subject `canonical_sources: [l9.source/domain-consumer-bindings@1]`
  (`evidence/pr_audit_registration_subject.json`).
- `check_admission_closure.py --require registered`: `REGISTERED`, registration `pass`, no
  gaps. Subject digest
  `sha256:3d05172436f5c9ba586d42bfade89a27621f31aea9ece67fee07b8ef28c3dff3`. Unresolved:
  `ci_verification` and `ci_suite:l9-projection-admission` (CI obligations).
- Applied `semantics/` tree: `dfc59fd07e63e625c6a32e8224277eaf7eb9778b`.

The binding keeps `predecessor_migration_dispositions` unresolved (`blocks:
consumer_migration`): the 33 dispositions above are still the owner's.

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
