# FND-L1c — fixture-ir@2 candidate (#304, adopts Quantum-L9/.github#346)

Campaign `foundation-12-10`, CTO ASSIGN `[FND-A8]`. This is a narrow freeze exception under
operator decision CNV-18 = OPTION A (binding, 2026-12-10): "Proceed from your #346 candidate.
Preserve fixture-ir@1; prepare the MINIMAL fixture-ir@2 successor that expresses the existing
transport-idempotency obligation (context idempotency_key). No scenario deletion, no coverage
reduction." The builder holds no admission or merge authority.

**Restart (CTO DIRECTIVE `[FND-A8b]`):** the operator merged #346 at its old head `6b30f168`
(merge `7b143cdf`). The candidate work therefore lands on a new branch,
`fnd-l1c/fixture-ir-v2-candidate`, from main `f45e1d34`, as one new PR. That PR supersedes and
completes the #346 candidate. Step 1 below became that restart.

## Scope

Adopt #346 (`agent/fnd-304/fixture-context-idempotency`, head `6b30f168`; its publishing agent
is gone) and bring it to an apply-ready candidate on current main:

1. Merge `origin/main` into the branch; never rebase or force-push. The change stays docs-only
   under `docs/candidates/304-fixture-context-idempotency/**`.
2. Produce the exact successor bytes as candidate files: `fixture_ir_v2.schema.yaml`
   (`l9.schema/fixture-ir@2`, payload `l9.fixture-ir/v2` = v1 plus one optional
   invocation-context term `idempotency_key`; `@1` byte-identical) and its registration.
3. In a scratch tree, apply them, run `discover_admission_subject.py`, and record the predicted
   subject (ids and digests), the witnesses (P2, negatives, F-304-1) and `make validate`.
4. Drop the v3.56.0 claim. The release number is computed at release cut; it follows #349, and
   its order relative to the autonomy release is set by the CTO.
5. Resolve Q1–Q6 where evidence or admitted semantics decides them, and list what remains
   owner-reserved.

## Write paths

`docs/candidates/304-fixture-context-idempotency/**` and this file. No `semantics/` edit.

## Acceptance

- `@1` bytes unchanged (sha256 `8d9443ba…`).
- The successor adds exactly one optional property.
- The predicted subject is reproducible from the committed files.
- CI is green at the live head.
