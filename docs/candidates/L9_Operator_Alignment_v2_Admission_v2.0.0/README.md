# Operator Alignment v2.0.0 | Operator-scoped admission candidate

**Decision status: CANDIDATE, not yet decidable.** The subject is provisional: it pins an
unmerged Cursor-Governance pull-request head (see *Before the decision*). It becomes decidable
only once those pins name merged Cursor-Governance `main` and the manifest is re-sealed, which
changes the `subject_digest` below. This package **does not self-admit**. It changes no live `strategy/` file, activates no view, mode or grant,
and registers nothing in `semantics/`.

## Subject

| | |
|---|---|
| `subject_digest` | `sha256:182ba8ba31e56056bb57b382744c1e867d511fd57355690048807079ef123666` (`repo-overlay/strategy/OPERATOR_RELEASE_MANIFEST.json`), provisional; not the digest to decide |
| Subject files | `OPERATOR_DOCTRINE.yaml` (unchanged v1 bytes), `operator_strategic_intent.yaml` 2.0.0, `alignment/operator_alignment.profile.yaml` 2.0.0, `alignment/agent_views.yaml` 2.0.0, `alignment/consumer_bindings.yaml` 2.0.0, `operator_source_contract_v2.yaml` (proposed `l9.compiler/operator-source@2`) |
| Retained, outside the subject | `strategy/operator_source_contract.yaml` (`l9.compiler/operator-source@1`, admitted by #263). It keeps its path and bytes; the manifest's `retained_predecessor_contract` binds its sha256, and the validator proves it byte-exact against `support/evidence/v1/strategy/` and, in a checkout, against live `strategy/`. |
| Predecessor | v1.0.0, `subject_digest` `sha256:4db9854e…51bc` (`strategy/OPERATOR_RELEASE_MANIFEST.json` on main) |
| Candidate source | `Quantum-L9/l9-wip` #45 @`56087cdc`, `strategy/candidates/L9_Operator_Alignment_v2_candidate/` (its `SHA256SUMS` lists 16 files; 14 verify against the copy in `support/evidence/pack/`, and the 2 private files are withheld, see `support/validation/LIMITATIONS.md`) |
| Founder direction | 2026-12-15, Cursor-Governance session_013kCcgNrGzvoMvaKPqXJoLQ: make this candidate a formal candidate ready for admission to `Quantum-L9/.github`. Preparation is not approval. |

## What changes on adoption

- **Intent 2.0.0.** The single proposed Intent source. It keeps every v1 section its
  `predecessor_carry_forward` marks `retain_exact_predecessor_meaning` (including `/authority`,
  every `content` entry and `relationship_to_strategy`) equal to v1; the validator re-proves this
  against the byte-exact v1 copies. It also incorporates the 36-node / 48-edge Founder Intent graph.
- **Profile, views and bindings @2.** These are reconciled to the declared Cursor-Governance mode
  contracts. Two revisions were made here, relative to the pack:
  - `agent_views.meta_planner`: `global_profiles` gains
    `l9.projection/strategic-planning-context@2`, and the view gains a `host_mode_basis`.
    It now equals the `/meta-planner` mode selection (Cursor-Governance ADR-0058).
  - `consumer_bindings.meta_planner`: `mode: /meta-planner`,
    `repo_entrypoint: Quantum-L9/Cursor-Governance:commands/meta-planner.md`,
    `status: EXISTING_CONSUMER_NEW_VIEW_NOT_BOUND`.
- **`operator_source_contract_v2.yaml`.** A proposal, `l9.compiler/operator-source@2`, to extend
  the existing operator-source producer to adopted Intent and role-view verification. It is not
  implemented. It is a successor added beside the admitted `@1` contract, never written over it
  (L9-REVISION-001): `strategy/operator_source_contract.yaml` stays `@1`, so the current producer
  (`l9-semantic-compiler-engine` `passes/operator_source.py`, which reads that path and requires
  `@1`) keeps emitting the same v1 receipts after adoption.
- **`ADMISSION.md`.** The v1 text is unchanged. A v2 section is appended with status PENDING.

## Non-effects

- Adoption grants no agent access, Plan mutation, Strategic Authority, execution or financial
  authority, and no global semantic admission.
- No view becomes live on adoption. Activation stays behind:
  - exact source adoption;
  - a qualified producer;
  - a verified consumer;
  - actual grants;
  - explicit opt-in;
  - reviewed behavior.

  A missing input blocks only the affected consumer.
- The private Founder Why is referenced by revision and hash only and selected into no view.
  Proposed Doctrine values stay unadopted.
- `coding_agent` stays `BLOCKED_PRIVACY`.

## Before the decision (finalize)

The Cursor-Governance mode PR, Quantum-L9/Cursor-Governance#2157 (stacked on #2154), merged
into Cursor-Governance `main` on 2026-12-17 as `9b0dffe1c4f26b57680ce821f245e772c3d39464`, which
contains the pinned mode commit `8a11a122`. The candidate has not been re-pinned yet, so it is
still not decidable. To finalize:
1. Set `consumer_bindings.authority_snapshot.host_main_sha` and
   `agent_views.meta_planner.host_mode_basis.revision` to its merge commit, and drop
   `revision_state`.
2. Run `support/tools/render_alignment_v2.py`, then `seal_release_manifest_v2.py`, then
   `validate_v2.py`.
3. Update the `subject_digest` above.

The owner decides the digest that results, not the one above.

## Owner decision

> *Empty until the owner records it: the verbatim decision, the exact `subject_digest` it
> approves, the date and the session.*

## Verify

```bash
python3 support/tools/render_alignment_v2.py --check
python3 support/tools/seal_release_manifest_v2.py --check
python3 support/tools/validate_v2.py   # PASS_LOCAL_ADMISSION_CANDIDATE, exit 0, in a Quantum-L9/.github checkout
```

Scope and open gates: `support/validation/LIMITATIONS.md`. Acceptance scenarios:
`support/tests/acceptance_scenarios_v2.yaml`. These are 18 v2 cases; the 8 producer and 4
consumer negatives are the fixtures for the operator-source v2 producer and the
Cursor-Governance consumer. The 55 v1 cases carry forward. Evidence:
`support/evidence/` (pack copy, byte-exact v1 sources, source-revision map). Review annex,
outside the subject: `support/evidence/pack/review/foundation-ii-placement.yaml`.

This is operator-scoped content, not `semantics/` law. The in-repo `l9-projection-admission`
lane does not apply unless a separate global semantic change is proposed.
