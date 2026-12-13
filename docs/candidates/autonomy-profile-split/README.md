# Autonomy profile split: autonomy@1 + technical-coordination@3 (candidate evidence)

This pack is non-admitted evidence for the v3.59.0 candidate (CTO assignment M-ASN-FND-170, operator ruling: autonomy is a separate profile, not part of technical coordination). It grants no admission, registration, qualification or canonical status.

| Path | What |
| --- | --- |
| `subject.json` | The subject `discover_admission_subject.py --write-subject` computed against the admitted v3.56.0. It includes the unadmitted v3.57.0 items carried on `main`. |
| `tools/render_pair.py` | R step. It renders a `schema-synthesize` pair with the compiler's `registered_schema_documents()`, serialized as the precedent `../autonomy-activation-successors/tools/render_tc2.py` was, but parameterized by artifact ids and file stem. |
| `tools/negative_controls.py` | Read-only. It projects tc@2, tc@3 and autonomy@1 with the compiler's `project_profile()` and compares the selected node sets. |
| `negative-controls.txt` | Its output at `19c62cb9`. |
| `tools/subject_digests_3590.py` | Read-only. It computes the canonical-JSON registration-record digests of this subject, of the v3.57.0 union and of the cumulative subject. |

The G1 grammars and the G2 catalog live in `../schema-grammar-autonomy/` and `../schema-grammar-technical-coordination-v3/`, written by `l9-semantic-compiler-engine` `tools/build_schema_grammar_candidate.py` at `0f3e789f`.

## Replay

Run in an isolated venv with `l9-semantic-compiler-engine` `0f3e789fc55a27614cf43920f2b20bb0a689e835` installed. Replace `<…>` with your paths:

```bash
T=<sce>/tools/build_schema_grammar_candidate.py
python $T grammars --github-root <gh> --authority-revision 6a127ead4a1c4e15f7df55a8755b5bf72a616e38 --projection l9.projection/autonomy@1 --composition l9.compose/autonomy@1
python $T grammars --github-root <gh> --authority-revision 6a127ead4a1c4e15f7df55a8755b5bf72a616e38 --projection l9.projection/technical-coordination@3 --composition l9.compose/technical-coordination@3
# commit → G1 bbd98a9d
python $T catalog --github-root <gh> --grammar-revision bbd98a9d68d40d72d0cc6103f56c5385a00cf1cd --pack-dir docs/candidates/schema-grammar-autonomy
python $T catalog --github-root <gh> --grammar-revision bbd98a9d68d40d72d0cc6103f56c5385a00cf1cd --pack-dir docs/candidates/schema-grammar-technical-coordination-v3
# commit → G2 94b3c70d
python $T request --github-root <gh> --pack-dir docs/candidates/schema-grammar-autonomy --governance-revision 94b3c70d6b3072bbe2608d9b71e1c865ef6097ac --compiler-revision 0f3e789fc55a27614cf43920f2b20bb0a689e835 --compiler-executable-digest sha256:f376df2c23440597cf669c865e18cac245b9bd96d32cccac1b4f59c302342a9c --output req-autonomy.yaml
l9-semantic-compiler schema-synthesize req-autonomy.yaml > pair-autonomy.json
python tools/render_pair.py pair-autonomy.json <gh>/semantics autonomy l9.schema/autonomy-projection@1 l9.schema/autonomy-composition@1
# the same for technical-coordination-v3 with stem technical_coordination_v3 and ids l9.schema/technical-coordination-{projection,composition}@3
```
