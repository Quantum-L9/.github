# PENDING ADMISSION: candidate-only compiler rehearsal, v3.55.0 cumulative admission subject

**Label.** Everything in this directory is a candidate-only observation produced under
`l9.semantic-compiler.gate/membership-closure-pending-foundation-admission@1`. It is not
admission, not qualification, not a release record. No semantics, release record, compiler or
authority file was modified. Nothing was pushed and no PR was opened. Produced 2026-12-09.

## Pins

| Item | Value |
|---|---|
| Authority repo | `Quantum-L9/.github`, PR #345 head (`agent/fnd-adm/v3.55.0-cumulative-admission-packet`), detached FETCH_HEAD |
| Authority commit | `144860e28cc04156cce79f9aa6961fe5209d5ce4` |
| `semantics/` tree | `4ab86c409d815ff912b5c2d5ceb8bea290281dd2` (matches the required tree) |
| Authority checkout | clean (`git status --porcelain --untracked-files=all` empty, before and after) |
| Subject | `docs/candidates/v3.55.0-cumulative-admission/subject.json` |
| Compiler | `Quantum-L9/l9-semantic-compiler-engine` main `2a8fc06dd928e539beeb8d3c15723c6903d4d1ec`, clean (`compiler_identity`: dirty=false, gaps=[]), unedited |
| `semantics/selector_model_v2.yaml` sha256 | `02df02209b11716bc9f9750fc0233921f107ef88bb51cb50b343c7231419633f` (equals the P3 pinned coordinate) |
| Compiler closure candidate pin in receipts | `MEMBERSHIP_CLOSURE_CANDIDATE` rev `31e848d8b077…` (F1, #312), status `candidate_pending_admission` |
| Python | 3.13.18 |

## Route (sanctioned candidate route)

The compiler's projection surface (`projection-coordinates`, `project`, `compose`,
`verify-projection`) takes `--pending-admission-gate` with the one accepted value
`MEMBERSHIP_CLOSURE_PENDING_ADMISSION_GATE`. `--candidate-authority-root/-revision` belong to
`implementation-build` only (IMPLEMENTATION_IR_V2 gate) and do not apply to projection.
`REPOSITORY_PROJECTION_PENDING_ADMISSION_GATE` belongs to `repo-contracts` and does not apply.

`driver/rehearse.py` mirrors `check_admission_closure.downstream()` exactly: imports the gate's
own `_produce`, `verify_outputs`, `compare_runs` from the authority clone and wraps
`cac._compiler` in memory to append the gate flag to the four gated subcommands. Two producer
runs (`run-1`, `run-2`), `verify_outputs` on each, `compare_runs` byte comparison.

## Exact commands (cwd = `/tmp/claude-0/s/898048039985/scratchpad`, `$S`)

```
git clone https://github.com/Quantum-L9/.github reh-auth
git -C reh-auth fetch origin agent/fnd-adm/v3.55.0-cumulative-admission-packet
git -C reh-auth checkout --detach FETCH_HEAD
git clone https://github.com/Quantum-L9/l9-semantic-compiler-engine reh-eng
python3 reh-out/driver/rehearse.py reh-auth reh-eng reh-out
python3 reh-out/driver/supplement.py reh-auth reh-eng reh-out run-1
python3 reh-out/driver/supplement.py reh-auth reh-eng reh-out run-2
python3 reh-out/driver/closure_controls.py reh-auth reh-eng reh-out
# auxiliary (outside the profile subject; see below)
PYTHONPATH=reh-eng/src python3 -m l9_semantic_compiler implementation-build --source-root reh-eng \
  --output-dir reh-out/impl/run-{1,2} --authority-root reh-auth \
  --pending-admission-gate l9.semantic-compiler.gate/implementation-ir-v2-pending-foundation-admission@1 \
  --candidate-authority-root reh-auth --candidate-authority-revision 144860e28cc04156cce79f9aa6961fe5209d5ce4
(cd reh-eng && PYTHONPATH=src python3 -m l9_semantic_compiler pattern-port-obligations \
  --topology product-topology.yaml \
  --pending-admission-gate l9.semantic-compiler.gate/port-obligation-ir-pending-foundation-admission@1)  # x2
```

Every compiler invocation the driver made (argv, exit, stdout log) is in `rehearsal.json#calls`
and `logs/<phase>/NNN-<cmd>.stdout.yaml`. The 10 producer calls (5 per run), all exit 0:

```
python -m l9_semantic_compiler projection-coordinates --authority-root $S/reh-auth --revision 144860e2… --repository Quantum-L9/.github --profile <ref> --pending-admission-gate <GATE>
python -m l9_semantic_compiler project $S/reh-out/run-N/requests/<ref>.project.yaml --pending-admission-gate <GATE>
python -m l9_semantic_compiler compose $S/reh-out/run-N/requests/l9.compose_strategic-planner-value_2.compose.yaml --pending-admission-gate <GATE>
```

## Per-profile result (run-1; run-2 identical)

| Profile | coordinates | project/compose | artifacts | covers pinned sources | compiler receipts |
|---|---|---|---|---|---|
| `l9.projection/auditor-execution@2` (digest `sha256:aae9b046…0ded`) | exit 0, 3 sources | exit 0, `result: pass` | 3, all `pass`, `unresolved_criteria: []` | yes | all criteria pass; `membership_closure` pass: 23 members (2 explicit + 21 `required_by:`), 14 contract roots |
| `l9.projection/strategic-planner-value@2` (digest `sha256:6e8d62f1…301b`) | exit 0, 5 sources | exit 0, `result: pass` | 5, all `pass`, `[]` | yes | all criteria pass; `membership_closure` pass: 13 members, all `required_by:`, incl. `L9-DERIVED-001` (`required_by:l9.contract/projection@1`), 4 roots |
| `l9.compose/strategic-planner-value@2` | n/a | exit 0, `result: pass` | 1, `pass`, `[]` | 5 components | all pass, incl. `declared_constraint:required_provenance:{composition_profile_digest,composition_profile_ref,source_projection_digests,source_projection_refs}` |

Every `project`/`compose` stdout carries `pending_admission: {gate, operation: reference_closure, status: "...candidate operation of l9.selector-model/global@2 (Quantum-L9/.github#312, not admitted)..."}`; closure receipts carry `candidate.status: candidate_pending_admission`.

Compiler gated `verify-projection` on each of the 8 run-1 projection artifacts: `result: pass`, exit 0.
On the composed artifact: exit 2, `STRUCTURAL_VALIDATION_FAILED` (`$.source_ref: required field missing`) — the command verifies projection envelopes only; there is no compiler composition verifier on the CLI. The composition is verified by the gate verifier below.

## Payload validation

- Gate verifier (`verify_admission_evidence.verify_outputs`, run-1 and run-2): **status `fail`**, 8 projections + 1 composition verified, exactly 4 gaps, all on the two closure artifacts:
  - `auditor-execution@2#l9.source/invariants@1`: `the declared selection does not resolve: selector is outside the l9.selector/v1 grammar`
  - `auditor-execution@2#l9.source/invariants@1 receipt`: `receipt inputs are not exactly [invariants@1 only]`
  - same two for `strategic-planner-value@2#l9.source/invariants@1`.
  - Cause: the gate's independent verifier (`check_admission_closure.parse_selector`) implements only `l9.selector/v1` and expects one input per projection; it has no `reference_closure` evaluator, while the compiler (correctly, per P2) adds the root source `l9.source/contracts@1` to the receipt inputs. `check_projection` returns on the selector error **before** its payload-schema check, so the gate verifier did not schema-check those two payloads.
  - The other 6 projections and the composition: no gaps — envelope, digests, exact selection, source/profile digests, receipt binding, strict-const and native payload-schema checks all clean against `auditor_execution_projection_v2.schema.yaml` (sha256 `6179b57d…`), `strategic_planner_value_projection_v2.schema.yaml` (`81a22901…`), `strategic_planner_value_composition_v2.schema.yaml` (`714dba21…`).
- Supplementary check for the two closure artifacts (`driver/supplement.py`, `supplement-run-{1,2}.json`):
  - independent one-hop closure from raw ledger YAML (explicit l9.selector/v1 selectors ∪ `source_invariants` of the selected contract roots, ledger order; no compiler code): auditor 23 = emitted 23, strategic-planner 13 = emitted 13, payload byte-equal to the independent closure; no cited id absent from the ledger.
  - gate `_schema_gaps` (strict const + compiler native interpreter) on both payloads: `[]`.
  - receipt inputs = declared source + closure root source exactly: true.

## Negative controls

| Control | Outcome |
|---|---|
| Gate verifier controls (`verify_outputs.negative_controls`, 42 per run) | all rejected (True). **Caveat:** the 10 controls on the two `invariants@1` artifacts are vacuous — the checker refuses those artifacts unconditionally (selector grammar) |
| No gate: `projection-coordinates` ×2 profiles | exit 2, `UNKNOWN_SEMANTIC_OPERATOR` (the expected pre-admission refusal) |
| No gate: `project` ×2 (run-1 requests) | exit 2, `UNKNOWN_SEMANTIC_OPERATOR` |
| No gate: `verify-projection` on a closure artifact | exit 2, `UNKNOWN_SEMANTIC_OPERATOR` |
| Wrong gate value `l9.semantic-compiler.gate/not-a-gate@1` ×2 | exit 2, `INVALID_REQUEST` |
| Tampered payload scalar, not resealed (gated verify) | exit 2, `REVISION_MISMATCH` (criterion `projection_digest`) |
| Closure: drop `L9-DERIVED-001` from spv@2, resealed | exit 2, `SEMANTIC_DIVERGENCE` (`selection_equivalence`) |
| Closure: drop `L9-AUDIT-001` from auditor@2, resealed | exit 2, `SEMANTIC_DIVERGENCE` (`selection_equivalence`) |
| Closure: add unselected `L9-SEM-001` to auditor@2, resealed | exit 2, `SEMANTIC_DIVERGENCE` (`selection_equivalence`) |
| Closure: reorder spv@2 members, resealed | exit 2, `SEMANTIC_DIVERGENCE` (`selection_equivalence`) |

## Deterministic replay

`compare_runs(run-1, run-2)`: `pass`, 18 files, differing [], only_in_first [], only_in_second [] (sha256 per file; `requests/` excluded as the gate excludes it). `run_2_status: pass`. Auxiliary `implementation-build` and `pattern-port-obligations` stdouts are byte-identical across their two runs (`cmp`).

## Typed Unknowns and refusals emitted

- `UNKNOWN_SEMANTIC_OPERATOR` (pending admission of `reference_closure`) — 5×, only without the gate. Correct pre-admission behaviour.
- `INVALID_REQUEST` — 2×, unknown gate value.
- `REVISION_MISMATCH` — 1×, tampered unsealed artifact.
- `SEMANTIC_DIVERGENCE` / `selection_equivalence` — 4×, closure controls.
- `STRUCTURAL_VALIDATION_FAILED` — 1×, `verify-projection` given the composed artifact (wrong input kind).
- Gate verifier: `selector is outside the l9.selector/v1 grammar` + receipt-inputs mismatch — 2 artifacts × 2 runs. This is a gate-side capability gap: as written, the downstream rung returns `fail` for this subject under the candidate route, and will continue to after admission unless its verifier gains a `reference_closure` evaluator and accepts the root-source input.
- Auxiliary `implementation-build` (compiler self product, kind `dependency`): refused `UNRESOLVED_REFERENCE` on `--target-binding` (pinned binding catalog rev `575ed15e…` declares no binding for kind `dependency`; pending at `Quantum-L9/.github#305`). No implementation IR v2 was produced, so `implementation_ir_v2` / `harness_surface_v2` were not exercised; the compiler repo holds no gate-node example product to drive them.
- Auxiliary `pattern-port-obligations` (gated): produced `port_obligation_ir` labelled `pending_admission`, 6 `UNRESOLVED` fields (`dependency-package@1` lifecycle, runtime_identity: `non_uniform_field_not_consumed`; `incremental-semantic-recompilation@1` forbidden, preconditions: `required_field_absent`; formula, workflow: `non_uniform_field_not_consumed`). **Not subject evidence**: it reads the compiler's own `semantics.lock.yaml` pins, not the candidate authority at `144860e2`.
- Not emitted by this route: an Unknown on `required_provenance` (the composition's four `required_provenance` criteria passed), `python_ecosystem_unresolved`, `harness_data_files_undeclared`.

## Files

`run-{1,2}/` producer outputs (artifacts, receipts, gate requests) · `logs/` every stdout/stderr ·
`rehearsal.json` full machine record · `supplement-run-{1,2}.json` · `closure-controls.json` ·
`impl/` auxiliary · `driver/` the three scripts. `SHA256SUMS` lists every file except itself and this receipt; the table below is the same list.

```
fa57151e9544b86c034b0f04061ee91bad7ba4ee5bd5a8183edcf3c7df314602  ./closure-controls.json
94e342b374a9caaf778675a70f6e57812ecb24ce4b22284a4cb8c0b9f41d8a4d  ./driver/closure_controls.py
f8befb41122408f8e8147776afc690796a723ce800dd0458be3e08df3584c04a  ./driver/rehearse.py
1f0b52341fa21f5abc273422fd6edb15df73d707ea1a406a428a93333e0a4a2b  ./driver/supplement.py
c4069e6a8ba161638a44179ca52d8ede30c3db206b8c334bf6243891acba9377  ./impl/ppo-run-2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./impl/ppo.stderr.txt
c4069e6a8ba161638a44179ca52d8ede30c3db206b8c334bf6243891acba9377  ./impl/ppo.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./impl/run-1.stderr.txt
004f6cdc3823ea7b0296cf41056916e64d3ce9d21f45061438ef64b5f0321628  ./impl/run-1.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./impl/run-2.stderr.txt
004f6cdc3823ea7b0296cf41056916e64d3ce9d21f45061438ef64b5f0321628  ./impl/run-2.stdout.yaml
aab644d25fecb2cadcc43d1e89a57b600663ee7bf1cbb0747d53cb8438669167  ./logs/closure-controls/auditor2-add-unselected-L9-SEM-001.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/closure-controls/auditor2-add-unselected-L9-SEM-001.stderr.txt
9277f507d5ef6fb331f7bd7b87489c7455707636395c34f8adc8e0e2a0e9be31  ./logs/closure-controls/auditor2-add-unselected-L9-SEM-001.stdout.yaml
095dc380ce4346584212d24a2241d019691cebf5929fa5d9cea1c63b2dcf1be3  ./logs/closure-controls/auditor2-drop-L9-AUDIT-001.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/closure-controls/auditor2-drop-L9-AUDIT-001.stderr.txt
a315859d9169d584bc9a14537c797bb0c037b78cbd8e1c4c08582ba3a0945355  ./logs/closure-controls/auditor2-drop-L9-AUDIT-001.stdout.yaml
164cd8ca9f337ae382cb48603fcad03b0b610705bf9a7b19c0d2935579386ab6  ./logs/closure-controls/spv2-drop-L9-DERIVED-001.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/closure-controls/spv2-drop-L9-DERIVED-001.stderr.txt
7771ae61e66e2f6022bdb0ef8735065172b9e6c88458b4d25743b7fc42a5d077  ./logs/closure-controls/spv2-drop-L9-DERIVED-001.stdout.yaml
66c2f2514578fc4f43fa03597dc6886aeb1c5c30589370eee1719b3a48b4e449  ./logs/closure-controls/spv2-reorder-members.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/closure-controls/spv2-reorder-members.stderr.txt
29c0b2a80c0a7afa83f45e227e050343f68cd5aa42aff8f647433549273b6593  ./logs/closure-controls/spv2-reorder-members.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/010-verify-projection.stderr.txt
4fa537e9e017c379ba1e08460be308d8687abf4e637e9919f169a04eee02437c  ./logs/compiler-verify/010-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/011-verify-projection.stderr.txt
8c49eed35efc0486ad9a0657d7d63a7edf06455a4f2becc98bcfea02391b8146  ./logs/compiler-verify/011-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/012-verify-projection.stderr.txt
d6068dca8a2007773bfa513eea68e82a0df28601c7c232dc675361a3c964c4d0  ./logs/compiler-verify/012-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/013-verify-projection.stderr.txt
37f16713388916ffda27eb2fd68ca730cf6995e08ad82acf2b69f351e5f69679  ./logs/compiler-verify/013-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/014-verify-projection.stderr.txt
6cf90013612b438dda10196193285441542b53e855393ce8bb73a0d19a87bc1c  ./logs/compiler-verify/014-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/015-verify-projection.stderr.txt
762927e236e427ae7c69020377f4889e6c698d271f4170c52177896da896e8cc  ./logs/compiler-verify/015-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/016-verify-projection.stderr.txt
c9a48a4384a0a62d325f24a1651c722f2d1e611af4686f80394270c159245b15  ./logs/compiler-verify/016-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/017-verify-projection.stderr.txt
ff328a2f77825f024329873778fca5c07a274f1d42c21d572cc5aa5e559b41b2  ./logs/compiler-verify/017-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/compiler-verify/018-verify-projection.stderr.txt
92383f7e64b84340b5bb2a84e27000165906e1206686b5e2f3e595d56a58ebab  ./logs/compiler-verify/018-verify-projection.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/no-gate-coordinates-auditor-execution_v2.stderr.txt
4d771dd1dab4d7c2328235bb2a2fa3d3f1f0efbee5cb2f1bf0c248bf180294c8  ./logs/negative-controls/no-gate-coordinates-auditor-execution_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/no-gate-coordinates-strategic-planner-value_v2.stderr.txt
ef2055891b6cf39b29e110fa85c32fbe48fa4252b277372b18adee517064e047  ./logs/negative-controls/no-gate-coordinates-strategic-planner-value_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/no-gate-project-auditor-execution_v2.stderr.txt
f8c762c4d844c926719f26c2d9b89f820fad2a8c17f30b5e6d85eb2762ff1fa9  ./logs/negative-controls/no-gate-project-auditor-execution_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/no-gate-project-strategic-planner-value_v2.stderr.txt
37b6f8c8d34ccd4dadba95bab5579e6ba02bab1f7e4583bec14cd8a3652b564b  ./logs/negative-controls/no-gate-project-strategic-planner-value_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/no-gate-verify-projection-first-artifact.stderr.txt
7d8f711b55aa790a7ae272a3b7105ae7121977574ee7f97cbf6df7bf3927be46  ./logs/negative-controls/no-gate-verify-projection-first-artifact.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/tampered-artifact-verify-projection-gated.stderr.txt
8bd248277bf515616744d0c84213228868fd501433a04bf8ddb277f7b0aa88d3  ./logs/negative-controls/tampered-artifact-verify-projection-gated.stdout.yaml
e055336798eff109f6849418a525aac03df8a7d197c1d803b5db4c0b2ab241cd  ./logs/negative-controls/tampered-artifact.json
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/wrong-gate-value-auditor-execution_v2.stderr.txt
bf4f1592653d908420d51d9af0048b0612eac409f51aa845474335524398c401  ./logs/negative-controls/wrong-gate-value-auditor-execution_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/negative-controls/wrong-gate-value-strategic-planner-value_v2.stderr.txt
bf4f1592653d908420d51d9af0048b0612eac409f51aa845474335524398c401  ./logs/negative-controls/wrong-gate-value-strategic-planner-value_v2.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-1/000-projection-coordinates.stderr.txt
158ce073e5b5517bf18ce4516440915fe90892498958378564c7a021c44e825d  ./logs/run-1/000-projection-coordinates.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-1/001-project.stderr.txt
e0ecf2519afd3aed76bcf4a83b99b7e5bcf5c0493d9a77122cb0810106b7195f  ./logs/run-1/001-project.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-1/002-projection-coordinates.stderr.txt
7a0f8e5f1a43422aa2fefd14a9fade9ce5ae6fcd76355f5f15825f363e0d5e34  ./logs/run-1/002-projection-coordinates.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-1/003-project.stderr.txt
c8d5925d7ea2897d9dae14047cec8c65740366107129f60c562e70f88e672536  ./logs/run-1/003-project.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-1/004-compose.stderr.txt
b46234a2b9e211f07c97235db4bfa68c733f7ef4700000f6721fa6c327b3c251  ./logs/run-1/004-compose.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-2/005-projection-coordinates.stderr.txt
158ce073e5b5517bf18ce4516440915fe90892498958378564c7a021c44e825d  ./logs/run-2/005-projection-coordinates.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-2/006-project.stderr.txt
f30cc8536d5913b550a836d69d3be63ded6076023e554818fec7799cce9effde  ./logs/run-2/006-project.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-2/007-projection-coordinates.stderr.txt
7a0f8e5f1a43422aa2fefd14a9fade9ce5ae6fcd76355f5f15825f363e0d5e34  ./logs/run-2/007-projection-coordinates.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-2/008-project.stderr.txt
84de210285a711b55ea7dfdf217e5d155aad8c5c8633260318e040f5550caf91  ./logs/run-2/008-project.stdout.yaml
e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855  ./logs/run-2/009-compose.stderr.txt
5df0dd2992e62c49c909a1fa7fd4e1a087813c346fc5bed898d1ab105f563246  ./logs/run-2/009-compose.stdout.yaml
2932600306b3bfeae9cd92752e710d40cff4f99c219891d1496c5b2d9dddf207  ./rehearsal.json
9f1de24b3cbd1f82e95d4bd1bc061034af00e9cc8ef96ec7c0bbd326fedfabbf  ./run-1/composed/l9.compose_strategic-planner-value_2_l9.projection_strategic-planner-value_2.composed.json
8f80fbef7a20de3147970cc2c4eb47e088a234e5e3c20658d7fc55ff5699aee6  ./run-1/l9.projection_auditor-execution_2/l9.source_authority-model_1.projection.json
dfcac4aab47da0db935ee2e5b7faf79c1ec8ab15658fc0b3a768720b1348f2ca  ./run-1/l9.projection_auditor-execution_2/l9.source_contracts_1.projection.json
cf5cc5a9f0a550dfe53e9cbc652ab145809bbb5bbe6c9d66e4d3111869a0c7a8  ./run-1/l9.projection_auditor-execution_2/l9.source_invariants_1.projection.json
4c02bb0ce947fe332433e0308a2aac199ebb2c9d285ff8cbde5a1ac37ba6b347  ./run-1/l9.projection_strategic-planner-value_2/l9.source_authority-model_1.projection.json
c1c092242a7f6aee6b39f65daa9a485f4fdfd0470a90e6633879a2ccbc394192  ./run-1/l9.projection_strategic-planner-value_2/l9.source_contracts_1.projection.json
0d01610a5258b0aa93feee24abd5a023b608f6c516ffc1e1d5ffa36053765347  ./run-1/l9.projection_strategic-planner-value_2/l9.source_invariants_1.projection.json
482b30449db4b9bb1e89bb9833d3461e5bd4767f3b5f4726bbf9bae140c733f7  ./run-1/l9.projection_strategic-planner-value_2/l9.source_strategic-value-model_1.projection.json
d93ef3c386c8d77af03b8ca8c9e8b35ddad95f9ef2939a594c267ab088257de3  ./run-1/l9.projection_strategic-planner-value_2/l9.source_vocabulary_1.projection.json
c31b265550a196ecb2585a853807f0a3ed07523b78593dea992a4bcd2f685794  ./run-1/receipts/041ca45dde833244a869941aa7f45792ddf56ded366b539b29e86c466fd70cda.json
a920f9e627681801b4ce17727bb98276c51761e469e58fd9d050313710ce362e  ./run-1/receipts/1de3be526705adb5fff90099d10381de4cb97162aadfb3f06d57a3ee81509ab6.json
2ba38d7c6fd6ec95925dde1f57a046484ab55f4dcc3033485386a49062ca42f2  ./run-1/receipts/2320197eb64f6eb84e51918fa9df7f7f39571b25d6e29c7a39ffea436ccffc34.json
6300a63c4f117d689646c7269dae0edf52429944c380790b1169f7eeb5257e32  ./run-1/receipts/29b49659eab0d273c1569db9b026dbe4169c0a36a590d456a29c5e9902696127.json
db6f39f59fbbd5b03bb172fb5da9dc11f6e846ff13db05311f5091294439211d  ./run-1/receipts/6b29d8dfe33a0aceac76bc703744cdff3bfb2d30be79dbf1a3df9b37ed3e9655.json
c55a4675b5d53554e7adcdec50606781fd69a7b8bcabf7be8a257de53e00cb56  ./run-1/receipts/c8d4594dbebe0770c115ebc720c79096bfda985456fa5b04a7abbe9ba708d33b.json
127736f344808190f0b7ac403b28673eb3f4e3b191cba451b9d2926c23abf32e  ./run-1/receipts/efdb7155da95f4a1086d586d93f7eac40fbe108604aef6cf14c22ebf2f5447fe.json
28e009e78ba62195c58ddbf731c0bae51f5effcfadb0c29c2a2a6e7062289ee0  ./run-1/receipts/ffb152a9efed5901bb61869b043b4f48e3f4ebfab7514da532429006008aad72.json
fb3fc4fe4cdccb3b72aa222964694d7a1cb319d75adac0c4964aa72b3a3792db  ./run-1/receipts/ffe31cbca77986d94b1bd354f010f7c63cee744741f3f098689dbb2e4f26d87c.json
fadafffcd16a5d8813c2b6b72b2bab77649c87c7d1f4727524dbcda1905aee89  ./run-1/requests/l9.compose_strategic-planner-value_2.compose.yaml
893ec28d729d46bb8753c7462268ded5fc282688ee11b08e2878de6decac5601  ./run-1/requests/l9.projection_auditor-execution_2.project.yaml
f5da7e16126e819c185fee68d8ea2e1d2dc624d8a0d27abc8657a75e3db9272e  ./run-1/requests/l9.projection_strategic-planner-value_2.project.yaml
9f1de24b3cbd1f82e95d4bd1bc061034af00e9cc8ef96ec7c0bbd326fedfabbf  ./run-2/composed/l9.compose_strategic-planner-value_2_l9.projection_strategic-planner-value_2.composed.json
8f80fbef7a20de3147970cc2c4eb47e088a234e5e3c20658d7fc55ff5699aee6  ./run-2/l9.projection_auditor-execution_2/l9.source_authority-model_1.projection.json
dfcac4aab47da0db935ee2e5b7faf79c1ec8ab15658fc0b3a768720b1348f2ca  ./run-2/l9.projection_auditor-execution_2/l9.source_contracts_1.projection.json
cf5cc5a9f0a550dfe53e9cbc652ab145809bbb5bbe6c9d66e4d3111869a0c7a8  ./run-2/l9.projection_auditor-execution_2/l9.source_invariants_1.projection.json
4c02bb0ce947fe332433e0308a2aac199ebb2c9d285ff8cbde5a1ac37ba6b347  ./run-2/l9.projection_strategic-planner-value_2/l9.source_authority-model_1.projection.json
c1c092242a7f6aee6b39f65daa9a485f4fdfd0470a90e6633879a2ccbc394192  ./run-2/l9.projection_strategic-planner-value_2/l9.source_contracts_1.projection.json
0d01610a5258b0aa93feee24abd5a023b608f6c516ffc1e1d5ffa36053765347  ./run-2/l9.projection_strategic-planner-value_2/l9.source_invariants_1.projection.json
482b30449db4b9bb1e89bb9833d3461e5bd4767f3b5f4726bbf9bae140c733f7  ./run-2/l9.projection_strategic-planner-value_2/l9.source_strategic-value-model_1.projection.json
d93ef3c386c8d77af03b8ca8c9e8b35ddad95f9ef2939a594c267ab088257de3  ./run-2/l9.projection_strategic-planner-value_2/l9.source_vocabulary_1.projection.json
c31b265550a196ecb2585a853807f0a3ed07523b78593dea992a4bcd2f685794  ./run-2/receipts/041ca45dde833244a869941aa7f45792ddf56ded366b539b29e86c466fd70cda.json
a920f9e627681801b4ce17727bb98276c51761e469e58fd9d050313710ce362e  ./run-2/receipts/1de3be526705adb5fff90099d10381de4cb97162aadfb3f06d57a3ee81509ab6.json
2ba38d7c6fd6ec95925dde1f57a046484ab55f4dcc3033485386a49062ca42f2  ./run-2/receipts/2320197eb64f6eb84e51918fa9df7f7f39571b25d6e29c7a39ffea436ccffc34.json
6300a63c4f117d689646c7269dae0edf52429944c380790b1169f7eeb5257e32  ./run-2/receipts/29b49659eab0d273c1569db9b026dbe4169c0a36a590d456a29c5e9902696127.json
db6f39f59fbbd5b03bb172fb5da9dc11f6e846ff13db05311f5091294439211d  ./run-2/receipts/6b29d8dfe33a0aceac76bc703744cdff3bfb2d30be79dbf1a3df9b37ed3e9655.json
c55a4675b5d53554e7adcdec50606781fd69a7b8bcabf7be8a257de53e00cb56  ./run-2/receipts/c8d4594dbebe0770c115ebc720c79096bfda985456fa5b04a7abbe9ba708d33b.json
127736f344808190f0b7ac403b28673eb3f4e3b191cba451b9d2926c23abf32e  ./run-2/receipts/efdb7155da95f4a1086d586d93f7eac40fbe108604aef6cf14c22ebf2f5447fe.json
28e009e78ba62195c58ddbf731c0bae51f5effcfadb0c29c2a2a6e7062289ee0  ./run-2/receipts/ffb152a9efed5901bb61869b043b4f48e3f4ebfab7514da532429006008aad72.json
fb3fc4fe4cdccb3b72aa222964694d7a1cb319d75adac0c4964aa72b3a3792db  ./run-2/receipts/ffe31cbca77986d94b1bd354f010f7c63cee744741f3f098689dbb2e4f26d87c.json
73298bfa56b96d1b609fd66df2f21c62e830fa49bb98a96b9cbeb0f61d2f9621  ./run-2/requests/l9.compose_strategic-planner-value_2.compose.yaml
57f9c5348e05db7d2dc534fb0af9dbe636094f92c54401bc4350f70ab925cde3  ./run-2/requests/l9.projection_auditor-execution_2.project.yaml
b41fa0231327028f8df7a25dd5d1b6dbc85346f5abf6885ee767392fc608ed6b  ./run-2/requests/l9.projection_strategic-planner-value_2.project.yaml
fb4981db721d97ac35e2a2b680e3bcba1c91d9233ef0beee1b41b6123ecfc2f1  ./supplement-run-1.json
fb4981db721d97ac35e2a2b680e3bcba1c91d9233ef0beee1b41b6123ecfc2f1  ./supplement-run-2.json
```
