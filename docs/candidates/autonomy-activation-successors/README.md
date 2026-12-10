# Autonomy activation successors — candidate pack (not admitted)

**Status:** candidate. Nothing in this directory is registered, released or admitted.
Admission needs the repository owner's explicit decision for the exact subject
(`semantics/authority_model.yaml#admission_rules`). This pack is a rehearsal, never
admission evidence for any revision.

**Governing scope:** Quantum-L9/Cursor-Governance
`docs/campaigns/12-10-26/autonomy/03-activation-initiative-not-autonomy-development.md` and
`04-pr-scope-activate-existing-l9-bounded-autonomy.md` at
`2b7e557b18f729cf93e906a24d08011f56a5ff9e`. Lane spec:
`docs/campaigns/foundation-12-10/lanes/FND-L1.md` (task 3a).

## What it activates

ADR-035 (v3.38.0) admitted L9-AUTONOMY-001/002/003 and the terms `decision_resolution_class`,
`material_decision_escalation` and `bounded_replanning`. This pack selects them through two
existing projection families. It adds five selectors and nothing else: no invariant, term,
contract, source class, selector grammar, compiler feature or validator rule.

| Successor | Predecessor | Added selectors |
|---|---|---|
| `l9.projection/technical-coordination@2` | `@1` | `$.terms.bounded_replanning`, `$.invariants[?(@.id=="L9-AUTONOMY-003")]` |
| `l9.compose/technical-coordination@2` | `@1` (behavior) | none; composes `@2`, output `l9.composed-projection.technical-coordination/v2` |
| `l9.projection/cursor-governance-operating-plane@3` | `@2` | `$.terms.decision_resolution_class`, `$.terms.material_decision_escalation`, `$.terms.bounded_replanning` |

TC@1 already selects AUTONOMY-001/002, `decision_resolution_class`,
`material_decision_escalation` and `bounded_autonomy`. Operating-plane@2 already selects every
global invariant (AUTONOMY-001/002/003 included) and `bounded_autonomy`. With these successors,
both families carry all three autonomy invariants and all four autonomy terms.

Every predecessor selector is kept, in order, with the delta appended. Purpose, class,
consumer, forbidden categories and payload validation equal the predecessor's. The composition
keeps `accepts`, `merge_strategy`, `conflict_result` and `payload_validation` of `@1`. Its
purpose is `@1`'s with the profile reference renumbered, following the
`l9.compose/strategic-planner-value@2` precedent, which also carries no `successor_of`.
Operating-plane@3 drops `@2`'s `breaking_changes` block. That block describes the @1 → @2
removal, and @2 → @3 removes nothing.

The `cursor-governance-operating-plane@3` id belongs to this successor (CTO ruling, FND-L1).
The unadmitted, unregistered SV/Signal pack at the repository root
(`L9_SV_Signal_Versioned_Successor_Profiles_v4_2026-11-10/`) is not touched. It renumbers when
it proceeds.

## Contents

| Path | What |
|---|---|
| `records/projection_profiles.append.yaml` | The two projection profile blocks, appended before `projection_engine_contract_ref:` in `semantics/projection_profiles.yaml` |
| `records/composition_profiles.append.yaml` | The composition profile block, appended at the end of `semantics/composition_profiles.yaml` |
| `records/registration.diff` | Bookkeeping: three `artifact_schemas` entries in `semantics/generic_compiler_manifest.yaml`, and three ids in `DOMAIN_010_LATER_PROFILES` / `_COMPOSITIONS` in `scripts/validate-semantics.py` |
| `schemas/technical_coordination_v2_{projection,composition}.schema.yaml` | Rendered by the compiler's `payload_validation.registered_schema_documents()`, not hand-written |
| `schemas/cursor_governance_operating_plane_v3_projection.schema.yaml` | The `@2` schema in its legacy `properties.schema.const` form, with ids, scope, artifact name, profile reference and const renumbered to v3 |
| `evidence/schema-grammar-technical-coordination-v2/` | The synthesis inputs (G1 grammars, G2 operation, dialect and bindings) the compiler's tool drafted for the TC@2 pair |
| `evidence/subject.json` | The predicted admission subject (`discover_admission_subject.py --write-subject`) |
| `tools/apply_records.py`, `tools/render_tc2.py` | The rehearsal's two helpers |
| `verify_delta.py` | Read-only structural check of an applied tree against a base (doc 04 §7) |

## Rehearsal (scratch clone of `origin/main` @ `55eb7aadb9b0e1ea39e67e8ad6a7cfc04fce20ed`)

Compiler `Quantum-L9/l9-semantic-compiler-engine` @ `c45df60d65e647424a8e17a04a0c981df3264cdf`
(`main`), installed into an isolated venv. The executable digest (sha256 of
`git archive <rev> src`) is
`sha256:c0739bd9eebc6ca4bbdad08050b790753bf67ff083688cf90f4b41bde36b8b57`. Commits use the
`l9-candidate-rehearsal` identity at a fixed date.

1. **A**: `tools/apply_records.py records <scratch>` applies the records → `b1d753b8`.
2. **G1**: `tools/build_schema_grammar_candidate.py grammars --projection l9.projection/technical-coordination@2 --composition l9.compose/technical-coordination@2` drafts 5 grammars, with 0 inexpressible → `8343f9ee`.
3. **G2**: `… catalog` writes 5 bindings → `4350a82b`.
4. **S**: `… request`, then `l9-semantic-compiler schema-synthesize` exits 0. Candidate digests: projection `sha256:34e64b96…7260`, composition `sha256:4fe84954…27af`.
5. **R**: `tools/render_tc2.py` renders with `registered_schema_documents()` (artifact ids `l9.schema/technical-coordination-{projection,composition}@2`). The output is serialized exactly as the TC@1 precedent was. Against `@1`, the rendered schemas differ only in ids and refs, the `bounded_replanning` term descriptor, the `accepted` field that L9-AUTONOMY-003 carries, and `derivation.candidate_digest`. The operating-plane schema, the manifest entries and the DOMAIN_010 entries are then added, and the result is committed as `26d39635` (tree `f6476e75`, `semantics/` tree `50fd12b0`).

Results at R:

- `verify_delta.py --checkout <scratch> --base 55eb7aad`: 50/50 PASS, exit 0.
- `scripts/validate-semantics.py` reports exactly 10 failures, all SC-008 (the open release
  `v3.55.0` MANIFEST and HASHES do not list the three new files or the three changed digests).
  No other rule fails, and RC/SC/PROJECTION checks report no profile or schema finding. Cutting
  a successor release record is stage 5 (3b), not this pack.
- `discover_admission_subject.py --base 55eb7aad --write-subject`: the subject is exactly
  `l9.projection/cursor-governance-operating-plane@3`, `l9.projection/technical-coordination@2`,
  `l9.compose/technical-coordination@2` and the three schemas. Invariants, vocabulary,
  contracts, source classes, canonical sources and compiler artifacts are all unchanged.
  `gaps: []`. Each of the 19 required dependencies is either `admitted` (15) or in the subject
  (4). `--declared evidence/subject.json` exits 0.
- Measured from the admitted base the tool resolves today (v3.48.0, because v3.49.0–v3.55.0
  admission is still open in #349), the same six items appear beside the open cumulative
  v3.49.0–v3.55.0 subject. `--declared` on that subject also exits 0.

## Application (3b; HOLD until CTO ASSIGN `[FND-A5]`)

On a fresh branch from `origin/main` after #349 and G8 merge: apply `records/`, the three
`schemas/`, and `records/registration.diff`. Re-render the TC@2 pair at that base, because
`candidate_digest` binds the authority revision. Rerun discovery, `verify_delta.py`,
`make validate check` and CI. Then cut exactly one `docs/semantic-foundation/<next version>/`
as `ADDITIVE SUCCESSOR CANDIDATE`, with the version the tooling computes after G8's v3.55.1, and
a proposed ADR. Stop at `check_admission_closure.py --require released`. AUTHORIZE and ADMIT
belong to the owner.

## Not claimed

No admission, registration on `main`, release, downstream compilation or runtime activation
by any agent. Consumer rebinding is the Cursor-Governance downstream campaign's work (doc 04 §8).
