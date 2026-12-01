# Lane spec — vendor the pinned CodeRabbit schema (coderabbit-schema-vendor-v1)

| Field | Value |
| --- | --- |
| Lane | `L4-vendor-coderabbit-schema` (pool agent `auditor-profile-01`) |
| CTO session | `session_017xwbxwwt3vXzKi2TLeyo2b` |
| Master | the master CTO that issued D16 (CTO ANSWER 2026-12-01 05:03Z) |
| Repository | `Quantum-L9/.github` (write, lane repository); `Quantum-L9/Cursor-Governance` read-only |
| Base | `origin/main` @ `d0d292721046cc5e6e5083ee798aa652728d9af1` |
| Branch | `agent/l4/coderabbit-schema-vendor` |

## Problem (evidence)

Lane L3 ran the starter suite (`bash ops/validate-starters.sh`) after `make setup`
with the network removed (`unshare -n`): **26 of 27 suites passed; the only
failure was `ops/test-render-coderabbit.js`.**

Cause, at `d0d2927`: `ops/test-render-coderabbit.js` declares
`SCHEMA_URL = "https://coderabbit.ai/integrations/schema.v2.json"` and, in
section 4 ("schema validity"), runs `curl -sSL --fail --retry 3` against it and
asserts `curl.status === 0` before validating the render with python3
`jsonschema`. The required, judged test phase (`make test` → `repo-test` →
`ops/validate-starters.sh`) therefore depends on the network, and on whatever
bytes CodeRabbit serves that minute. Offline it fails; online it is not
reproducible. Central Core's budget scan only flags `git`, so this is not a Core
blocker — it is a pre-existing defect and in scope.

## Objective

1. Vendor the CodeRabbit schema into the repository at a pinned digest, with a
   provenance record (source URL, resolved URL, retrieval date and means,
   sha256, size).
2. `ops/test-render-coderabbit.js` reads the vendored copy, verifies its sha256
   against the provenance record, fails closed on mismatch, and makes no
   network call. The same validation runs as today: `Draft202012Validator.check_schema`,
   the render validated against the schema, and the negative control (a
   document the schema forbids is rejected).
3. Upstream drift detection moves out of the required test path into a manual,
   non-required script that fetches the live schema and reports a diff against
   the vendored copy.
4. Prove the required test phase is network-free: after `make setup`, the
   starter suite under `unshare -n` passes in full.

## Scope

Exclusive write paths (this lane only):

- `ops/test-render-coderabbit.js`
- `ops/fixtures/coderabbit/schema.v2.json` (vendored schema)
- `ops/fixtures/coderabbit/schema.v2.provenance.json` (provenance)
- `ops/coderabbit-schema-drift.js` (manual drift check)
- `docs/candidates/coderabbit-schema-vendor-v1/**`

Path choice: `ops/fixtures/` already holds pinned snapshots of external data
consumed by the `ops/test-*.js` suites (`ops/fixtures/org-listing-2026-11-17.json`
for `ops/test-registry-completeness.js`, `ops/fixtures/dependabot/` for
`ops/test-render-dependabot.js`). The schema is test input of the same kind.
There is no top-level `schemas/` directory, and `policies/vendor/` holds Core
policy inputs, not test fixtures.

Drift check placement: a script, not a workflow, so this lane edits nothing
under `.github/workflows/`. A scheduled workflow can call it later; that is a
separate decision (CTO-QUESTION if wanted).

## Non-goals

- No change to the render logic under test (`ops/render-coderabbit.js`,
  `policies/coderabbit/**`, `.coderabbit.yaml`).
- No skipped, removed or weakened assertion.
- No network call anywhere in the required test phase.
- No `semantics/` file is touched.
- Not touched (owned by other lanes): `Repo.mk`, `ops/validate-starters.sh`,
  `ops/fetch-composer.sh`, `ops/composer-pin.sh` (lane L3, PR #285);
  `scripts/validate-semantics.py`, `docs/adr/**`, `docs/semantic-foundation/**`
  (lane L1, PR #286). The `ops/validate-starters.sh` header comment and the
  `curl` probe in `Repo.mk repo-setup` still describe the fetch; that text is
  L3's to update.
- No merge.

## Acceptance criteria

- A1 `ops/test-render-coderabbit.js` contains no `curl`, no URL fetch and no
  spawn of a network tool; the schema is read from
  `ops/fixtures/coderabbit/schema.v2.json`.
- A2 The vendored bytes' sha256 equals `sha256` in the provenance record; a
  mismatch (tampered or re-fetched file) fails the suite with both digests named.
- A3 Section 4 still runs `check_schema`, validates the render, and proves the
  validator live with the negative control, via python3 `jsonschema`.
- A4 `node ops/coderabbit-schema-drift.js` fetches the live schema, compares it
  with the vendored copy and exits 0 (same), 1 (drift, diff printed) or 2
  (fetch or input failure). It is referenced from no required phase.
- A5 The drift comparison logic is exercised offline by the test suite (a local
  file stands in for the upstream response).
- A6 `make validate` and `make check` exit 0.
- A7 After `make setup`, `bash ops/validate-starters.sh` under `unshare -n`
  passes every suite (before: 26 of 27, lane L3).
- A8 CI green on every check the lane can affect. `Analyze` (central Core) is
  expected red until Core and lane X1 land: reported as blocked-by-Core.

## Audit and merge

- Audit: a separate pool agent audits the PR at its final head with
  `l9-pr-audit` before this lane writes `ready-to-merge`. Audit findings arrive
  as failing tests; the product code is fixed until they pass, never the tests
  weakened.
- Merge method: the master merges via `stack_safe_merge.py`. This lane never
  merges.

## Decisions (verbatim, binding)

- **D5:** A — launch the lane child with source_url Quantum-L9/.github as a
  recorded exception to the 2026-11-20 source ruling (extended to this lane by
  the master with D16).
- **D16:** A — own .github lane: vendor pinned schema with source URL+sha256;
  drift check outside the test path; no assertion weakened. Note: master CTO
  ANSWER 2026-12-01 05:03Z; spec first; audited; touches no semantics/.

## Lane-local decisions

- L-1 Vendored path `ops/fixtures/coderabbit/` (reason above).
- L-2 Provenance is a sibling JSON file, not a header: the vendored file stays
  byte-identical to what CodeRabbit served, so its sha256 is the upstream
  digest and a drift check can compare bytes directly.
- L-3 Drift check is a manual Node script (`ops/coderabbit-schema-drift.js`)
  with its comparison exported for the offline test; no workflow added.
