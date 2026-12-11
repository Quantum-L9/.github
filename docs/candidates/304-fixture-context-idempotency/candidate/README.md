# #304 fixture-ir@2 — apply-ready candidate files (not admitted)

**Status:** candidate. Nothing here is registered, released or admitted. Admission needs the
repository owner's explicit decision for the exact subject. Operator decision CNV-18
(2026-12-10) chose Option A: preserve `l9.schema/fixture-ir@1`, and prepare the minimal
`l9.schema/fixture-ir@2` successor that expresses the existing transport-idempotency obligation
through the optional invocation-context term `idempotency_key`. Lane: FND-L1c
(`docs/campaigns/foundation-12-10/lanes/FND-L1c.md`).

## Files

| Path | What | sha256 |
|---|---|---|
| `semantics/fixture_ir_v2.schema.yaml` | The exact successor bytes, applied as `semantics/fixture_ir_v2.schema.yaml`. Byte-equal to the text in `../README.md` section 3.2; `diff -u` against `@1` reproduces that section's unified diff exactly. | `e513d69947877ac90c1d533f080ec80ecf87ec6ddf901ffd7e4d733ef5e3550f` |
| `registration.diff` | `RC035_SCHEMAS` entry in `scripts/validate-semantics.py`, the `artifact_schemas` line in `semantics/generic_compiler_manifest.yaml`, and the `l9.fixture-ir/v2` record plus two transitions in `semantics/ir_catalog.yaml` (section 3.3; Q3). Regenerated at main `55eb7aad`, and it applies cleanly at `f45e1d34`; its changed lines equal section 3.3's. | `b8e252480306c089f5e40a5f7e9a0fff16fb0c68446fbbbe462b59c606eb1864` |
| `subject.json` | The predicted admission subject, written by `discover_admission_subject.py --write-subject` from the admitted base the tool resolves (v3.55.0, ADR-046, `88f6f96c`) | `332cc7bbec4d202efe8951bff2bcad39836642a718b32e1e4ff73663829751a3` |
| `verify_successor.py` | Read-only: `@1` bytes pinned, and `@2` equals `@1` plus exactly one optional property in the four context descriptors | |
| `witness.py`, `evidence/witness.jsonl` | Read-only witness runner (README section 4) and its recorded output | |

`@1` (`semantics/fixture_ir.schema.yaml`) is untouched: sha256
`8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14`.

## Reproduce (scratch clone of main `f45e1d3407ef0a21f407f4eb82ccff349b70a17a`)

```bash
cp docs/candidates/304-fixture-context-idempotency/candidate/semantics/fixture_ir_v2.schema.yaml semantics/
git apply docs/candidates/304-fixture-context-idempotency/candidate/registration.diff
git add semantics scripts/validate-semantics.py && git commit -m rehearsal
S=.claude/skills/l9-projection-admission/scripts
python3 $S/discover_admission_subject.py --checkout . --candidate HEAD --main-ref f45e1d34… --write-subject subject.json
python3 $S/discover_admission_subject.py --checkout . --base f45e1d34… --candidate HEAD --main-ref f45e1d34… --declared subject.json
python3 docs/candidates/304-fixture-context-idempotency/candidate/verify_successor.py --v1 semantics/fixture_ir.schema.yaml --v2 semantics/fixture_ir_v2.schema.yaml
python3 docs/candidates/304-fixture-context-idempotency/candidate/witness.py --github-root .
make validate
```

The engine column of `witness.py` needs `l9_semantic_compiler` importable. The recorded run
used `Quantum-L9/l9-semantic-compiler-engine` main `c45df60d65e647424a8e17a04a0c981df3264cdf`,
installed into an isolated venv. Without it the column reads `NOT RUN`.

## Results (2026-12-10)

Measured twice: on main `55eb7aad` (scratch commit `c052d78d`) and again on main `f45e1d34`, after #349, #350, #353 and #354 merged (scratch commit `a4e00abd`). Main changed nothing under `semantics/` between them, so both runs give `semantics/` tree `b0016a9a` and identical results.

**Predicted subject.** Measured from the admitted base the tool resolves (v3.55.0, ADR-046, admission commit `88f6f96c`), and also with `--base` set to main, the subject is the same two items. The status is `pass`, exit 0, and `--declared` exits 0.

| Kind | Identity | Digest after apply |
|---|---|---|
| `schemas` (new) | `fixture_ir_v2.schema.yaml` (`l9.schema/fixture-ir@2`, payload `l9.fixture-ir/v2`) | sha256 `e513d699…550f` |
| `canonical_sources` (changed) | `l9.source/ir-catalog@1` (`semantics/ir_catalog.yaml`) | sha256 `177bb27f…61d7` (main: `3cf3aa7f…3fc9`) |

All other kinds report no changes. `required_dependencies`, `revisions`, `superseded`,
`changed_derived_coordinates`, `unclassified_changes` and `gaps` are empty. The manifest line is
not a separate subject. After apply, `generic_compiler_manifest.yaml` hashes to `87bf5282…`.
This matches the prediction of `../README.md` section 3.4, which was made at `d5e38fd`.

**Successor shape.** `verify_successor.py` passes 24/24 with exit 0. It confirms the same four
context descriptors, each adding exactly `idempotency_key: {type: string}` with `required`
unchanged. Everything else equals `@1` once the declared identity and free-text delta is set
aside, and `semantic_rules` and `enforcement` are unchanged.

**Witnesses** (`evidence/witness.jsonl`, 9/9 as expected, exit 0):

| Witness | Schema | `.github` reference | engine `c45df60` |
|---|---|---|---|
| P2a: v2 + key | `@2` | accept | accept |
| P2b: v2, no key | `@2` | accept | accept |
| N1: key `{"$from": …}` | `@2` | structural | shape |
| N2: key on a `harness_control` step | `@2` | context rule | context rule |
| N3a/N3b: key `7` / `""` | `@2` | structural | shape |
| N4: v1 document | `@2` | structural (`const`) | shape |
| F-304-1: v1 + key | `@1` | accept (no-law rule is external there) | `fixture_ir_adds_no_law_and_is_never_semantic_authority` |
| P0: v1, no key | `@1` | accept | accept |

P1 (the State case itself) and the runtime negative control belong to `l9-state` after
admission (`../README.md` sections 4 and 5.4).

**`make validate`** in the scratch tree exits 2. There are exactly 5 failures, all SC-008 (the
open release `v3.55.0` MANIFEST and HASHES do not list `fixture_ir_v2.schema.yaml` or the two
changed digests), plus the SC-010 closure line that follows from them. RC-035 iterates
`RC035_SCHEMAS` (`scripts/validate-semantics.py:17521`), including the new entry, and passes,
as does RC-035-NEG. There are 77 PASS lines. The release record that clears SC-008 is cut at
release time, under a number the tooling computes (`../README.md` section 8).

## Still to write at apply time

The new RC that proves v2 is v1 plus exactly this delta, the reference-suite load of v2 with the
P2/N1–N4 fixtures, and the release record (`../README.md` section 3.3, "Still to write at
admission time"). These are validator code, fixtures and release records, not semantics. They
are not drafted here.
