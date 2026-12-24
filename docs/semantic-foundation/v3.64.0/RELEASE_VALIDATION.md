# Release Validation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted). **HELD behind v3.63.0 (Quantum-L9/.github#437): this release must not merge, and no ADMIT-SUBJECT may be posted for it, before v3.62.1 (#443), v3.62.2 (#445) and v3.63.0 (#437) are admitted.**

## Subject

- Candidate subject commit: the commit that carries this record. A commit cannot name itself, so the pull request states it. No later commit of this pull request may change a `semantics/` file without a new measurement.
- Approved `semantics/` tree: `197a804c0302bc89c83b4bb6874d63c3fd25e219`.
- Subject digest, with v3.63.0 as the admitted predecessor: `sha256:70405c44baf82e507b0556403f199b9aaa7d278250d65b959bd069cc8afc8506` (2 registration records, registration `pass`, no gaps; subject `l9.source/requirement-model@2`). It is the canonical-JSON digest of the subject's registration records (`check_admission_closure.registration` and `digest`, the calls `admission_runtime.derive_subject` makes), measured from #437's head `c392db716454fba55adada3f80c4628fdecd84f5`.
- Subject digest today, from the admitted v3.62.0: `sha256:7de3b70f8337055eaa8cea2d9093cab7c227fd49a1da803785d7ae77908b1ada` (6 records). It also counts the changes of v3.62.1, v3.62.2 and v3.63.0, so it is not a digest to admit.

## How this base was built

`main` `a30754a60427402fd13bb99114f862acbf783a09` holds v3.62.1 and v3.62.2, both undecided. v3.63.0 is Quantum-L9/.github#437, open. Its head `c392db71` (which contains that `main`) is merged into this branch as `376f8f2f`, so v3.64.0 is measured on the tree it will follow. The base of this pull request stays `main`. Until #437 is on `main`, this pull request's diff therefore includes the whole v3.63.0 candidate.

The digest and tree above are a forecast: they hold if v3.62.1, v3.62.2 and v3.63.0 are admitted with the `semantics/` they have at `c392db71`. If any of them changes `semantics/` first, that head is merged in (never rebased) and the subject commit, tree, digest and `HASHES.sha256` are measured again. An owner record made before that would name a tree this release will not have.

Superseded measurements: tree `933d1b9f3f37110ed17f30504705cea6af1f2390` and digest `sha256:f6864179e14e76ed0e2b1e254c4249ead5cd006a68ce769f9e80d7e865af1d32` (on `main` `5d5f78c9`, without v3.63.0).

## Release placement

The release-sequence gate allows one new directory numbered above every release on `main`. Measured against `main`, this branch holds two (v3.63.0 and v3.64.0), which the gate reports as a gap until #437 is on `main`; measured against #437's head it holds one, v3.64.0 after v3.63.0. If this pull request merged first, v3.63.0 would land without its own decision, so v3.63.0 lands first.

## Closure

- `semantics/requirement_model_v2.yaml` is the audited `successor_document` of `docs/candidates/req-sem-v1/requirement_model_v2.candidate.yaml` (sha256 `dcbb7062ea28c0205a4d8d6581baddd0bae9d9913498d1a200ce800b8727bfc9`) with three differences, listed in ADR-054: `applicability_conditions` in `requirement_identity.material_content`, and `acceptance_aggregation.fact_definitions`, `condition_semantics` and `reference_frame` as data. It no longer parses equal to the candidate.
- RC-051 pins @1 and @2 and the relations between them, with 22 negative cases. It checks that every entry field except `id` and `source_ref` is material content, that the five facts are defined, that every cited `path:line` resolves through `reference_frame`, and every UNKNOWN: 5 name their owner, and `evidence_obligation.verifier.declared_verifier_set` is the one recorded as having none.
- `docs/candidates/req-sem-v1/verify_candidate.py` is a pre-promotion rehearsal. It fails after promotion by design (P4: no ledger names @2).

## Gate results

Observed on this record's tree, in session:

- `python3 scripts/validate-semantics.py`: exit 0, 85 rules PASS, none failing. SC-008 passes for v3.64.0 (141 canonical sources, 199 hashed files).
- `check_admission_closure.py --require released`: the pull request states the verdict observed at its head.
- Not run in session: the starter suite (`make test`, `ops/validate-starters.sh`) and the `l9-projection-admission` suite. Both are CI's. The pull request states the CI result observed for its head; this file cannot, because it is part of that head.

## Admission state

Not admitted; pending the repository owner, and held behind #443, #445 and #437.
