# FND-L5 — fixture-ir@2 apply, then G8 apply (Quantum-L9/.github)

Campaign `foundation-12-10`, Foundation CTO session `session_01X2K62JEPCnCdPGWqxz7JPJ`.
The builder holds no CTO, coordination, integration, admission or merge authority. Every
Foundation merge needs an explicit PR-specific operator instruction; owner AUTHORIZE of an
admission subject is the operator's.

## Recorded decisions this lane executes

- v3.55.0 is admitted (Quantum-L9/.github#349, merge `88f6f96c2c1d7b61d7be3ede05df603f2174110b`).
  It is not reopened.
- CNV-18 = option A: preserve `l9.schema/fixture-ir@1`; prepare the minimal
  `l9.schema/fixture-ir@2` successor that expresses the transport-idempotency obligation
  (invocation context `idempotency_key`). No scenario deletion, no coverage reduction.
- G8: not admitted on the current profile bodies. The G8 apply pins the l9-conformance revision
  that reissues the four authoritative-state profiles for State's option-A fixture set, once
  `ops/admit-profiles.py check` exits 0 there. Class assignments stay Route 1a. It supersedes
  Quantum-L9/.github#344.

## Scope (each task is its own PR from current `origin/main`)

1. **fixture-ir@2 apply** (CTO ASSIGN `[FND-A12]`). Input: the completed fixture-ir@2 candidate
   (successor of `docs/candidates/304-fixture-context-idempotency/`). Apply it through the
   l9-projection-admission PREPARE / QUALIFY / RELEASE CANDIDATE stages and stop at
   `--require released`.
2. **G8 apply** (HOLD until CTO ASSIGN `[FND-A4b]`). `ops/admit-profiles.py check
   --catalog-revision <sha>` exits 0, then `apply` on current main declaring
   `{"source_classes":["conformance_profiles"],"revisions":["source_classes:conformance_profiles"]}`,
   with the `core@1` distribution path corrected to `l9_conformance/catalog/...`.

Non-goals: no hand-written profile entries; no edit of l9-conformance or l9-state; no
`Accepted` admission record.

## Write paths

| Task | Paths |
|---|---|
| 1 | `semantics/fixture_ir_v2.schema.yaml`, `semantics/generic_compiler_manifest.yaml`, `semantics/ir_catalog.yaml`, `scripts/validate-semantics.py` (registration bookkeeping and the new RC), `scripts/fixture_conformance_ir.py`, `ops/fixtures/fixture-conformance-ir/**`, `docs/semantic-foundation/<computed version>/**`, `docs/adr/ADR-0NN-*.md`, `docs/adr/README.md` |

Task 1 input: CTO ASSIGN `[FND-A12]`, candidate Quantum-L9/.github#356 head
`1555bfbd83d6ebaf5f51fd5432294bc661c90c47`. The `ir_catalog.yaml`, new-RC, reference-suite and
fixture paths were added by the CTO's write-path ruling in that ASSIGN (registration surfaces an
IR-schema successor requires; precedent `harness-surface@2` / RC-041). Publication waits for
Quantum-L9/.github#358 to merge; the release number and ADR number are recomputed then.
| 2 | `semantics/projection_profiles.yaml` (apply output only), `docs/semantic-foundation/<computed version>/**` |
| all | this file |

## Acceptance

- **Task 1:** `semantics/fixture_ir.schema.yaml` sha256 unchanged
  (`8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14`); the successor adds exactly
  one optional property; the diff equals the candidate's predicted subject; `make validate check`
  exits 0; `discover_admission_subject.py --declared` exits 0;
  `check_admission_closure.py --require released` reaches `RELEASED_CANDIDATE`, or every
  unresolved obligation is named exactly; CI green.
- **Task 2:** `admit-profiles.py check` exits 0 at the pinned revision; the diff equals `apply`
  output byte for byte; all four digests equal that revision's `SHA256SUMS`; no semantics outside
  `conformance_profiles`; `make validate check` exits 0; CI green.
