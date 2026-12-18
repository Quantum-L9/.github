# LAW-IR-ADMIT: admit l9.law-ir/v1 into Quantum-L9/.github semantics

Brief-Kind: builder
Campaign: cg-drain-12-16. Lane: LAW-IR-ADMIT. Repository: Quantum-L9/.github.

## OBJECTIVE
Admit the law schema `l9.law-ir/v1` into `.github` `semantics/`, so Compilation Stage 7 (laws, `logic-sat/v1`) can lawfully validate owner-written laws.

The Semantic Compiler Engine already ships the Stage 7 checker: SCE #215, `src/l9_semantic_compiler/engine/local_sat.py`, `LocalSATBinding`, z3 as an optional extra. It returns UNKNOWN until this schema and its validation binding are admitted.

## INPUTS
- **Candidate:** PR #418, branch `agent/mi-lane-b/mi-activation-lawir`, with #421 merged in. Everything is under `docs/candidates/mi-activation-lawir/`:
  - `semantics/law_ir.schema.yaml`
  - `scripts/law_ir.py`
  - `fixtures/**`
  - `LANE-B.md`
  - `B3-D1-VARIANTS.md` (variant (a) was selected)
  - `B4-HANDOVER.md`
  - `F8-CANONICAL-SOURCES.md`
- **Founder answers already recorded:**
  - MC-A-MI-D1 = 1: local pinned provider, B3 variant (a).
  - MC-A-MI-D2 = 1: minimal LawIR, completing the declared id; no successor.
- **The gap:**
  - `semantics/compilation_profiles.yaml:164-177`: Stage 7 requires logic-sat/v1.
  - `semantics/ir_catalog.yaml:29-32`: `l9.law-ir/v1` is declared with no schema.
  - `semantics/fixture_ir.schema.yaml`: `interim_law_input`.
  - `semantics/binding_catalog.yaml:480-485`: no validation binding under LocalSATBinding.
- **Procedure:** follow skill `l9-projection-admission`, and `l9-release-publication` for the release step. Read each SKILL.md first.

## OWNER DECISIONS (pending with the Founder)
Build on these defaults. Put each one in its own commit so it can be swapped. Stop before publishing until the CTO relays the Founder's answers into this conversation.
- **Q1 `law_provenance`:** it is the `law` and `provenance` members of the same law-IR document, produced by Stage 7 and consumed by Stage 8 (`compilation_profiles.yaml:182`, `vocabulary.yaml:1810`).
- **Q2 registration:** keep the existing convention. The IR schema is carried as a manifest `artifact_schemas` entry, not as a `canonical_sources.yaml` registration. The 89-file registration question stays a separate follow-up.
- **Q3 successor id:** the fixture-IR law-index follow-up becomes `l9.schema/fixture-ir@3`, because `@2` is taken by idempotency_key (RC-048).
- **Q4 verdict semantics (F-418-7):** `query_kinds` and `result_mapping` stay in `l9.schema/law-ir@1`. Each query kind fixes what its UNSAT means, with the UNKNOWN ceilings as specified.

## SCOPE
1. Promote the candidate schema into `semantics/`, and give `l9.law-ir/v1` its schema in `ir_catalog.yaml`.
2. Register the validation-only binding under LocalSATBinding in `binding_catalog.yaml`. Its capabilities stay `unknown` / `incompatible_until_resolved` until cited and qualified.
3. Apply Q1–Q4.
4. Move the reference validator and the fixtures into the repository's admitted locations.
5. Add a CI job that runs the law-IR suite. This closes F-ra418-8.
6. Cut the next semantics release candidate per the release procedure.
7. Keep the STATE-FENCE-001 and L9-REVISION-001 specimens as `candidate_formalization`.

## BOUNDARIES
- Never merge, queue or auto-merge anything in `.github`; the Founder merges `.github`. Never push to main.
- No admission record may claim PASS without the evidence the procedure requires.
- Never weaken a validator, test or schema. Never touch a held PR.
- No secrets.
- A workflow never checks out a caller-chosen or PR-head ref without first proving it is reachable from the default branch. No `pull_request_target` or `workflow_run` checkout of the PR head. CodeQL actions must be clean on the PR.

## SPEC
Spec file: docs/campaigns/cg-drain-12-16/lanes/LAW-IR-ADMIT.md (write it from this brief, and carry it in the PR)
- `semantics/ir_catalog.yaml` gives `l9.law-ir/v1` a schema that resolves to the admitted law-IR schema file.
- `semantics/binding_catalog.yaml` registers a validation-only LocalSATBinding entry for logic-sat/v1.
- `make validate` exits 0, and the projection-admission tests pass.
- A CI job runs the law-IR suite on the PR, and it passes.
- Every previously admitted release stays ADMITTED.
- The PR body lists Q1–Q4 as applied.

## PUBLISH
Once the CTO relays the Founder's Q1–Q4 answers:
1. Scoped commit.
2. `python3 ops/autonomy/l4_local.py authorize-release` (if this repository uses L4).
3. `PR_STACK=auto PR_REMEDIATE=1 make pr`, stacked on #418's branch if #418 is still open.

Own the PR to green and merge-ready. Never merge it.

## Builder record (lane-local decisions)
| Decision | Choice | Why |
| --- | --- | --- |
| Admitted locations | `semantics/law_ir.schema.yaml`, `scripts/law_ir.py`, `ops/fixtures/law-ir/{positive,negative,ceiling}/` | Same layout as the fixture-IR schemas, `scripts/fixture_conformance_ir.py` and `ops/fixtures/fixture-conformance-ir/` (RC-035). |
| `ir_catalog.yaml` schema link | New `schema: l9.schema/law-ir@1` key on the `l9.law-ir/v1` entry; purpose text unchanged | The spec asks for a schema that resolves; the purpose stays word-for-word equal to `vocabulary.yaml` `semantic_law_ir`. RC-049 checks the key. |
| D1 variant (a) | Both texts applied verbatim: the binding entry (a.1) and `reasoning_plane_rule.local_validation_provider` (a.2) | The Founder selected variant (a), and (a) consists of both texts. |
| Q1 placement | `law_ir.schema.yaml` `naming.law_provenance`; no stage list edited | Editing Stage 7 `produces` would change the admitted profile `l9.compilation/product-build@1` in place (PROJECTION-013). |
| Q3 placement | `law_ir.schema.yaml` `downstream_follow_up`; `fixture_ir.schema.yaml` unedited | `fixture-ir@1` is admitted (L9-REVISION-001). |
| Suite enforcement | RC-049 in `scripts/validate-semantics.py` (runs in `make validate`, inside Analyze) plus `.github/workflows/law-ir-suite.yml` | B4 named an RC as the enforcement gap. The workflow runs the suite alone and never calls `validate-semantics.py`, which `ops/test-phase-partition.js` keeps single-run. |
| Release number | `v3.62.0`, stacked on #425 (v3.61.0) by merge, no rebase | `v3.61.0` collided with #425 at the overlap gate; CTO routing (a), 2026-12-18: merge #425, renumber, publish stacked, admit #425 first. |
| `l9-release-publication` | Not run | It publishes `main`'s tip and needs the operator's order; before merge only stage 5 of `l9-projection-admission` applies. |
| Candidate pack on #418 | Left in place | Its directory belongs to #418, and deleting it here would overlap that PR. |
| Q2 scope sentence | `ir_catalog.yaml` `global_rules.ir_schema_registration_scope` | Discovery refuses a change to the `canonical_sources.yaml` `rules` block as "outside the admission kinds". The answer's own placement was tried, refused and restored. |
| Q3 reservation | `law_ir.schema.yaml` `downstream_follow_up`; `fixture_ir.schema.yaml` unedited | RC-048 byte-pins admitted `fixture-ir@1` (`FIXTURE_V1_DIGEST`), and L9-REVISION-001 applies. CTO option (b), 2026-12-18. |
| Q4 guard | `result_mapping.binding_guard`, a binding rule, and RC-049 (6 falsifying cases plus 1 positive control) | The answer asked for a normative guard and a falsifying case; the guard governs bindings, so `binding_catalog.yaml` is where it is checked. |

## CTO ANSWER (2026-12-18, Founder's final answers, as relayed)
- Q1 (accepted as in the brief): `law_provenance` is the `law` and `provenance` members of the same law-IR document. Stage 7 produces it and Stage 8 consumes it.
- Q2 (option D): list the law-IR schema as a manifest `artifact_schemas` entry, the same as the other 79 IR schemas, and do not register it in `canonical_sources.yaml`. In the same release, amend `canonical_sources.yaml` `rules.canonical_sources_must_be_registered` with one sentence stating its enforced scope: source artifacts register in `canonical_sources.yaml`, and IR and artifact schemas are admitted through the manifest's `artifact_schemas`. Do not register the other 89 files.
- Q3 (accepted, narrowed): reserve `l9.schema/fixture-ir@3` as the fixture-IR law-index follow-up id. Record the reservation where `fixture_ir.schema.yaml` `interim_law_input.follow_up` names `@2` today, and correct that text. Do not build `@3` in this lane.
- Q4 (option D): `query_kinds` and `result_mapping` stay in `l9.schema/law-ir@1`. Add a normative guard: a solver or validation binding (LocalSATBinding or any future one) may only narrow a law-IR result to UNKNOWN, and never reinterpret SAT, UNSAT or a verdict. Add a falsifying case that a binding which upgrades UNKNOWN, or flips a verdict, is refused. This closes F-418-7.

## CTO ANSWER (2026-12-18, routing and placement, as relayed)
1. Routing: option (a). Merge #425's head into the branch (no rebase), renumber to v3.62.0, re-measure, and publish stacked on #425's branch. Admission order: #425 first, then this PR. The Founder merges both.
2. Q3 placement: option (b). Keep the `fixture-ir@3` reservation in `law_ir.schema.yaml` `downstream_follow_up`, and don't edit admitted `fixture_ir.schema.yaml` @1.
3. Q2: placing the scope sentence in `ir_catalog.yaml` `global_rules` is accepted.
