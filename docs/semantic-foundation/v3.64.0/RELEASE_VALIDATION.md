# Release Validation v3.64.0

Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).

## Subject

- Candidate subject commit: `c0b8c1715dbda987d05d605ef3912b367f7d9c8b`.
- Approved `semantics/` tree: `208ffe3e8e867dc3285637131ba297b5a76388c7`. The release-record commit changes no `semantics/` file.
- Subject digest: `sha256:f6864179e14e76ed0e2b1e254c4249ead5cd006a68ce769f9e80d7e865af1d32`, derived by `admission_runtime.derive_subject` from v3.62.1 (registered on `main` at `1eeddcc0`, not yet admitted; assumed for this measurement).

## Coordinates that are not final

These values bind `main` at `1eeddcc0` plus this candidate. Two releases below v3.64.0 are undecided: v3.62.1 (on `main`, no decision record) and v3.63.0 (Quantum-L9/.github#437, open).

- At this base the admission runtime verifies v3.62.0 as the admitted predecessor, holds this release on v3.62.1 (`missing_packet`), and derives digest `sha256:e7638f413ca343d788d84663c7ba9138ee49b2f615e9c3d169962739277cbdb5`, which also counts v3.62.1's registry change.
- The digest above is a forecast: the same runtime with v3.62.1 assumed admitted.
- v3.63.0 changes `semantics/`, so the tree above stops being the final one when it lands. `main` is then merged in (never rebased), and the subject commit, tree, digest and `HASHES.sha256` are measured again.

An owner record made before that would name a tree this release will not have.

## Release placement

The release-sequence gate allows one new directory numbered above every release on `main`. v3.64.0 leaves v3.63.0 to #437, which already uses it. If this pull request merged first, #437's v3.63.0 would sit below the highest release and fail that gate, so v3.63.0 lands first.

## Closure

- `semantics/requirement_model_v2.yaml` parses equal to the audited `successor_document` of `docs/candidates/req-sem-v1/requirement_model_v2.candidate.yaml` (sha256 `dcbb7062ea28c0205a4d8d6581baddd0bae9d9913498d1a200ce800b8727bfc9`).
- RC-051 pins @1 and @2 and the relations between them, with 14 negative cases.
- `docs/candidates/req-sem-v1/verify_candidate.py` is a pre-promotion rehearsal. It fails after promotion by design (P4: no ledger names @2).

## Gate results

- `scripts/validate-semantics.py` and `check_admission_closure.py --require released`: the pull request states the observed results at its head.
- The full `make test` suite is **NOT RUN** locally (reserved to CI).

## Admission state

Not admitted; pending the repository owner.
