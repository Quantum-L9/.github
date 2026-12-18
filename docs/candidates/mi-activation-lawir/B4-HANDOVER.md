# B4 — handover packet (MI-ACTIVATION Lane B)

**SUPERSEDED by #429 (LAW-IR-ADMIT), the sole declaration of `l9.schema/law-ir@1`; this pack is a non-normative
record and no gate runs it (audit F-418-1, F-418-2, F-418-4).**

**CANDIDATE — DO NOT MERGE. Not admitted.** Publication is held until the Founder's Foundation-candidate grant (D3-B)
is relayed; until then this branch exists only locally.

## Candidate subject

| Coordinate | Value |
| --- | --- |
| Repository | `Quantum-L9/.github` |
| Branch | `agent/mi-lane-b/mi-activation-lawir` |
| Base | `origin/main` @ `56e0bb2570e32f45c9df3828348212e1e48f4dcd` (v3.60.0 admitted, `semantics/` unchanged since) |
| Subject trees (git tree ids, stable across later doc-only commits) | `docs/candidates/mi-activation-lawir/semantics` `4b6b8d9a18e1469e70f28cbde1c8cdf02780031b`; `…/scripts` `a343edf0587d4923bd1a702edc03682e0ba15bd5`; `…/fixtures` `72e3ed56f2628c8d1bd816766095d4894fe3be06` (at commit `5a0bbed`, after the F-ra418 repair, and the head's trees until a commit changes one of these directories; check with `git rev-parse HEAD:docs/candidates/mi-activation-lawir/<dir>`). Earlier: at `5e72086` `38e15d6d…`, `22208c45…`, `8ede1b74…`; at `625f498` `2f3d6b95…`, `eb8892b5…`, `e76039c5…`; at `24db38a` `2f3d6b95…`, `2cd48359…`, `e2f56c81…`; before the first audit repair `288dc3b7…`, `f56bdaac…`, `37fc2eb9…` |
| Formatting | The publish gate reformatted `scripts/law_ir.py` (commit `c39c6b9`). The result is byte-identical to `ruff format` of the authored file at `d57fdeb`, whose `scripts` tree was `9ba2f30d`; there is no logic change and the suite still passed 73/73 at that point. |
| Review fixes | Commit `53e490d` answers the three Codex findings on #418: refinement queries now get the `assume` checks; the bounded-reachability encoding is a disjunction over every prefix length 0..k (it previously required exactly k steps, so a violation followed by a dead end could map to PASS); list entries carry item descriptors and normalization never assumes a mapping. Seven falsifying cases added; suite `80 passed, 0 failed`; specimen digests unchanged. |
| Audit repair | Commit `24db38a` answers audit findings F-418-1..5 on head `8988cfc7`: bounds escape is a semantic rule (an int state update that is not syntactically bounds-safe needs an `unbounded_domain` entry) and that entry caps every UNSAT at UNKNOWN; bounded-reachability UNSAT is always UNKNOWN; `result_mapping` gains `law_result` aggregation and lists every validation-receipt field; every mapping, query (per kind) and expression node is closed; `authority_class` is `candidate`; obligation ids are unique and unresolved entries may name only declared obligations; documents deeper than 256 levels are INVALID. 20 falsifying and 8 ceiling cases added; suite `109 passed, 0 failed`; specimen digests unchanged. F-418-7 (placement of the verdict semantics) is left to the owner, below. |
| Ceiling fix | Commit `9e7d54a` (formatted in `625f498`): a `bounded_reachability` query caps the law ceiling at UNKNOWN. 1 ceiling case added (9 in all); suite `110 passed, 0 failed`. |
| F-pr418 repair | Commit `5e72086` answers the L9 Foundation full PR audit (deep profile, frozen at main `56e0bb25`, 2026-12-17) on head `625f498`, lane FND-F418. F-pr418-5: a `var`, `op`, `sym` or `sort` that is a list or a mapping is INVALID under its node rule, never a TypeError. F-pr418-9: a new rule `the_document_holds_at_most_max_nodes_nodes` (50000 nodes, an alias counted at each use) bounds an alias fan-out. F-pr418-7: `ceiling` exits 1 for INVALID and `digest` reports a non-mapping document. 5 falsifying cases added (99 in all); suite `115 passed, 0 failed`; specimen digests unchanged. |
| F-ra418 repair | Commit `5a0bbed` answers the L9 Foundation PR re-audit (lane pr-418, verifier vc) on head `70bff34d`. F-ra418-4/-6: a `var` that is not a name in an int state update (or an `ite` arm) is not bounds-safe and is INVALID under `every_var_node_names_a_declared_variable`; the bounds-escape check no longer raises TypeError. F-ra418-7: new query kind `initial_consistency` (Bounds AND Initial; SAT PASS, UNSAT FAIL); `law_result` PASS needs a non-vacuity witness for every proving query (an `initial_consistency` query beside any `initial_invariant`; for each `inductive_preservation`, a `consistency` query on its transition with assume set = its assume plus its state targets; for each `refinement`, a `consistency` query on its concrete transition with its assume set), and `ceiling` reports UNKNOWN without one. 4 falsifying cases (103 in all) and 3 ceiling cases (12 in all) added; suite `122 passed, 0 failed`; specimen digests unchanged. F-ra418-8 (no CI job runs the suite) is closed by supersession: #429 gates the promoted copy, and this copy is marked non-operational (F-418-4). |
| Head commit | the latest commit on PR #418; reported with its sha in the lane's CTO-STATUS (a file cannot carry its own commit id) |
| Specimen digests | `state_fence_001` `sha256:b3f8c94e313cb6038a5fb0a66c52fb8b90bea3009320f40b4208bea97b72335c`; `l9_revision_001` `sha256:a6435d703f487703d649b721063baa90439746cec3a6d3d6a97b512be3eeac30` |
| Owner sources bound | l9-state `54d9eead304c1ed0d69ae85538a73cb2625e5589`: `invariants.yaml` STATE-FENCE-001 `sha256:656b0f90…43f5`; `contracts/STATE_OPERATION_SEMANTICS.yaml` `claims` `sha256:9a559d66…fcabb`, `guards` `sha256:e9bead05…ee72`. `.github` `56e0bb25`: `semantics/invariants.yaml` L9-REVISION-001 `sha256:fffd0d71…f303` |

## Files (all new, all under `docs/candidates/mi-activation-lawir/`; zero files changed elsewhere)

| File | Lines | Deliverable |
| --- | --- | --- |
| `semantics/law_ir.schema.yaml` | 586 | B1 schema `l9.schema/law-ir@1` |
| `scripts/law_ir.py` | 1242 | B1 candidate validator |
| `fixtures/positive/state_fence_001.law_ir.yaml` | 339 | B1 specimen (i) |
| `fixtures/positive/l9_revision_001.law_ir.yaml` | 135 | B1 specimen (ii) |
| `fixtures/negative/state_fence_001.negatives.yaml` | 372 | 87 falsifying cases |
| `fixtures/negative/l9_revision_001.negatives.yaml` | 83 | 16 falsifying cases |
| `fixtures/ceiling/law_result.ceilings.yaml` | 131 | 12 law-level ceiling cases |
| `LANE-B.md` | — | spec, design decisions, obligation map, findings |
| `B3-D1-VARIANTS.md` | — | B3, both D1 answers |
| `F8-CANONICAL-SOURCES.md` | — | F8 census |
| `B4-HANDOVER.md` | — | this packet |

Observed: `git diff --name-only 56e0bb25..HEAD` lists no path outside this directory.

## Source registration and schema closure

- **This candidate registers nothing.** No `semantics/` file, `canonical_sources.yaml` entry or manifest line changes.
- **On admission (owner's choice, inferred from precedent):** move the schema to `semantics/law_ir.schema.yaml`, set
  `canonical: true` and drop its `candidate` block — the compiler refuses a non-canonical artifact
  (`l9-semantic-compiler-engine` `engine/registry.py:794-800`) — and list it under
  `generic_compiler_manifest.yaml` `requires.artifact_schemas`, as every admitted IR schema is (F8). That move is a
  material change to the subject (L9-ADMISSION-001); the decision binds the moved bytes.
- **Closure (observed):** every `governed_by` contract resolves (`contracts.yaml:182, 214, 292, 361, 495`);
  `const: l9.law-ir/v1` is the declared id (`ir_catalog.yaml:29`); `compilation_profile_ref`
  `l9.compilation/product-build@1` exists (`compilation_profiles.yaml:27`); the solver it names, `logic-sat/v1`,
  exists (`solver_catalog.yaml:37`).
- **Enforcement gap (inferred):** `scripts/validate-semantics.py` has no RC for the law IR; the candidate suite runs
  only by hand. Admission would need an RC (as RC-035 does for the fixture IR) to run `law_ir.py suite`.

## Projection impact

- **B1 as a candidate: none (observed).** No projection profile selects `docs/candidates/`; `make validate` reports
  every pinned projection unchanged (RC-028, RC-030, RC-032, RC-034, RC-037, RC-038 PASS).
- **B1 on admission:** none on any projection's selected *content* (inferred: no profile selects
  `artifact_schemas`); the compiler loads the new schema eagerly once listed (`registry.py:628-631`).
- **B3 (a) on admission:** `l9.projection/semantic-compiler-core@1` selects `vocabulary $.stage_rules`
  (`projection_profiles.yaml:249`), so editing `reasoning_plane_rule` changes that projection's digest; adding a
  binding changes every projection selecting `binding_catalog` `bindings`. Pins must be recomputed. The boolean
  `semantic_compiler_remains_independent_of_reasoning_plane: true` carried by the strategic and
  technical-coordination projections keeps its value under (a) (inferred).
- **B3 (b):** no `semantics/` change, no projection impact.

## Version policy and compatibility

- **Proposed:** the next free minor Foundation release after v3.60.0. Not v3.60.1, which is the held CA11 candidate
  in #416; the number is the master's and Founder's to assign.
- **Compatibility (inferred):** additive. `l9.law-ir/v1` gains its first structural schema; no admitted instance,
  shape or consumer exists, so nothing admitted becomes invalid. `fixture-ir@1/@2`, `conformance-ir@1`, Stage 8's
  `law_index` interim substitution and every binding stay byte-identical. B3 (a) adds a binding that is
  `incompatible_until_resolved` and so selects nothing until its capabilities are cited and qualified.

## Historical replay

- Observed: with this branch checked out, the projection-admission tests re-derive and admit every recorded release
  through v3.60.0 (the v3.60.0 step evaluated at branch commit `13a30b48` and reported ADMITTED). Result line:
  `Ran 760 tests in 1316.353s` / `OK (skipped=1)`, plus the skipped class run alone with its prerequisite
  supplied: `Ran 3 tests in 74.576s` / `OK` (details in the validators table below).
- Inferred: because no byte under `semantics/` or `docs/semantic-foundation/` changes, every admitted release
  replays identically; the candidate cannot alter a prior decision (L9-REVISION-001).

## Repository validators run on the branch (observed)

| Command | Result |
| --- | --- |
| `make validate` (SHA-pin audit + `scripts/validate-semantics.py`) | exit 0; 82 PASS lines, 0 FAIL; "Checked 71 uses … All references pinned"; `SC-009 validation was observational: 1267 candidate files under semantics/ and docs/ are byte-identical before and after`; `PASS semantic-foundation closure` |
| `python -m unittest discover -s .claude/skills/l9-projection-admission/tests` (CI-only in `Repo.mk:89-94`; run after a bounded deepen of the clone to full history, 1276 commits) | exit 0, `Ran 760 tests in 1316.353s`, `OK (skipped=1)`. The skip is `test_check_admission_closure.RealRepository`, whose `_real_prerequisites` (line 1396) needs an l9-semantic-compiler-engine checkout. Rerun alone with `L9_SEMANTIC_COMPILER_SRC` set to engine `1e332de5`: `Ran 3 tests in 74.576s`, `OK`. No test skipped across the two runs. A first attempt under a 900 s wrapper timeout produced no summary and is not counted. |
| `python3 docs/candidates/mi-activation-lawir/scripts/law_ir.py suite …` | `80 passed, 0 failed` at `8988cfc7`; `109 passed, 0 failed` after the audit repair (`make validate` re-run after the repair: exit 0, 0 FAIL; the admission tests were not re-run, the repair changes no byte outside this directory); `110 passed, 0 failed` at `625f498`; `115 passed, 0 failed` at `5e72086` (`make repo-validate` re-run: exit 0, 82 PASS, 0 FAIL, `SC-009 validation was observational: 1273 candidate files`, `PASS semantic-foundation closure`; the admission tests were not re-run, the repair changes no byte outside this directory); `122 passed, 0 failed` at `5a0bbed` (`make validate` re-run: exit 0, 82 PASS, 0 FAIL, `PASS semantic-foundation closure`; the admission tests were not re-run, the repair changes no byte outside this directory). No CI job runs this suite (F-pr418-8, F-ra418-8): no workflow or `Repo.mk` target names `law_ir.py`, so these results are author-run, and green CI is not evidence about the suite. This copy is superseded by #429, whose RC-049 and `law-ir-suite.yml` gate the promoted copy; this one stays ungated by design as a record (F-418-4). |

Not run: `make test` (the starter suite, `ops/validate-starters.sh`) — unrelated to `semantics/` and refused in a chat
turn by the governance execution gate for full suites; CI runs it.

## Founder decisions answered (2026-12-15, relayed as MC-A352; none taken by this lane)

| Decision | Answer |
| --- | --- |
| D1: local pinned provider vs Gate-only | MC-A-MI-D1 = 1: local pinned provider — `B3-D1-VARIANTS.md` variant (a) |
| D2: LawIR shape; completing `l9.law-ir/v1` vs a successor id | MC-A-MI-D2 = 1: minimal LawIR (QF Bool + LIA) completing the declared id |
| D3-B: Foundation-candidate publication grant | MC-A-MI-D3B.2 = 1: DO-NOT-MERGE draft PR only (#418) |

## Open decisions handed back (none taken here)

| Decision | Owner | Where prepared |
| --- | --- | --- |
| Admission of the candidate | Founder, after auditor PASS | this packet |
| `law_provenance` meaning | Foundation owner | `LANE-B.md` naming table |
| Registering IR schemas in `canonical_sources.yaml` | Foundation owner | `F8-CANONICAL-SOURCES.md` |
| Fixture-IR law-IR follow-up successor id (`@2` is taken) | Foundation owner | `LANE-B.md` finding 1 |
| Owner review of both formalizations (State owner for STATE-FENCE-001) | l9-state owner; Foundation owner | specimens are `candidate_formalization` |
| Placement of the query and verdict semantics (`query_kinds`, `result_mapping`): stay in `l9.schema/law-ir@1` or move to a `logic-sat/v1` solver/validation contract (audit F-418-7) | Founder / Foundation owner, at admission | `LANE-B.md` finding 5; pending, nothing moved |
