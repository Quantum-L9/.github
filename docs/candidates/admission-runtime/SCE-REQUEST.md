# SCE work request — generic instance validation entry point (FND-L7 gap M4)

Status: **DRAFT work request**. It is not a semantic candidate, a change to SCE, or an
admission. The CTO routes it from the FND-L7 CTO (session_017xwbxxRetfs6tkPoyirMe6) through the
master CTO to the State/SCE CTO. FND-L7 does no SCE development.

Coordinates: Quantum-L9/l9-semantic-compiler-engine main `0f3e789` (v0.21.0, pinned at admitted
.github v3.55.0); Quantum-L9/.github main `8dfbd788` (v3.56.0).

## Need

The Foundation admission runtime (FND-L7, M5) must mechanically validate one instance document
(an AdmissionDecisionPacket, M1) against one registered `l9.schema-definition/v1` artifact at an
exact authority revision R, and keep an `l9.receipt/validation@1` receipt for it. Foundation must
not re-implement schema-definition interpretation: that would be another mirror of the kind delta
§5 removes. Per D3, the operation must be generic. Nothing in it is specific to admission.

## What SCE has today (evidence)

| Capability | Where | Gap for this need |
|---|---|---|
| Schema-definition interpreter | `src/l9_semantic_compiler/passes/validate.py:205` `schema_violations` | Its docstring (:206) says it returns only the **first** violation. It is a module-level function, not part of the declared public API |
| Boolean wrapper | `passes/validate.py:261` `validate_schema_node` | Same |
| Declared public API | `src/l9_semantic_compiler/__init__.py:10-17` (`__all__`) | Compiler only: `SemanticCompiler`, `CompilationRequest`, result types. No validation operation |
| CLI | `src/l9_semantic_compiler/cli.py:281-600` subcommands: validate-seeds, compile, product-build, …, project, compose, schema-synthesize, schema-candidate-check, projection-coordinates, verify-projection, schema-derive, pattern-port-obligations | No subcommand validates an arbitrary instance against a named registered schema |
| Pinned authority loading | `engine/registry.py:584` `CanonicalAuthority`, `:845` `registered_schema(schema_id)` | Present. It resolves a registered schema by its declared identity at an exact revision |
| Registered schema resolution | `passes/payload_validation.py:275` `resolve_registered_schema` | Present but **profile-bound**: it requires the schema to govern a projection or composition profile (`kind`, `profile_ref`) |
| Receipt emission | `engine/receipts.py:10-63` `emit_receipt` | Emits only `receipt_type: l9.receipt/compilation@1` (:25). Nothing in SCE `src/` emits `l9.receipt/validation@1` (grep for `receipt/validation` finds no match) |

The delta's M4 row ("expose the existing `schema_violations` + `emit_receipt`") is therefore
**incomplete**. Exposing those functions alone would give first-violation-only results and a
compilation receipt, not a validation receipt.

## Requested operation (generic; one entry point, library + CLI)

`validate-instance`, with these inputs, all required and none defaulted
(`blank_or_omitted_values_must_not_be_silently_defaulted`):

- `authority_root`: the path of a checkout of the authority repository.
- `revision`: the exact 40-hex commit of that repository. It is verified the same way
  `CanonicalAuthority` verifies its revision today.
- `schema_id`: the registered schema-definition identity (for example `l9.schema/<name>@<n>`),
  resolved by declared identity from pinned authority only, **not** bound to a projection profile.
- `instance`: the path of a YAML or JSON document. Duplicate keys are refused, as the existing
  loaders do.

Output: one `l9.receipt/validation@1` document conforming to `semantics/receipt_catalog.yaml:126-149`:

- `candidate_ref` and `candidate_digest`: the instance's path and its canonical sha256.
- `validator_or_solver_ref`: `schema-contract-validator/v1` (`semantics/solver_catalog.yaml:21-31`).
- `validator_or_solver_version`: the SCE version and commit.
- `validation_profile_or_ruleset_digest`: the digest of the resolved schema-definition document.
- `applicable_constraint_refs`: the `schema_id` and the authority revision.
- `result`: from `error_taxonomy.result_domains.validation`.
- `evidence`: the **complete** list of violations, deterministic in order.

Exit codes follow the existing CLI convention: 0 pass, 1 fail, 2 or 3 unresolved (unresolved never
reported as pass).

Why this is permitted: `receipt_catalog.yaml:146` (`compiler_validation_may_emit_a_compiler_receipt_conforming_to_this_family`),
`compiler_passes.yaml:91-102` (`l9.pass/validate@1`), and `authority_model.yaml` `compiler_authority.may`
(`mechanically_validate`, `emit_receipts`).

## Explicitly not requested

- No admission-specific command, flag, schema, decision logic or prose reading (D3; authority_model
  `compiler_authority.may_not`).
- No change to `schema_violations` semantics for existing callers. A complete-violations mode may
  sit beside the existing function.
- No WorkflowSpec execution. Running workflows is Foundation's job (M5).
- No selector or `reference_closure` change. Those are already available (`engine/selectors.py:14,233`;
  `passes/projection.py:310-358`).

## Acceptance (for the SCE CTO to refine)

1. Deterministic: two runs give a byte-identical receipt.
2. A schema id that cannot be resolved at R is UNRESOLVED, not FAIL and not PASS.
3. Every violation is reported, not only the first.
4. The receipt validates against the `l9.receipt/validation@1` family requirements.
5. The operation is released in an SCE version that Foundation can pin through an admission
   (delta §7, SCE pin).

## Dependency

The FND-L7 wiring needs this. Phase A did not.

## Disposition (M-DIR-FND-17, M-ANS-FND-20)

This request is no longer routed to the State/SCE CTO for implementation. FND-L7 authors the
seam itself as one SCE pull request that only exposes existing capability; the State/SCE CTO is
notified, and its open SCE pull requests take precedence on file overlap. The seam is
`l9_semantic_compiler.mechanics` plus the generic `validate-instance` CLI subcommand (SCE branch
`agent/fnd-l7/sce-validate-api`). Against the acceptance above:

1. and 2. Met: one generic entry point, library and CLI, with no admission-specific behaviour.
3. Not taken: reporting every violation would change `schema_violations`, which returns the first
   one (`passes/validate.py:205-206`). The seam re-exports it unchanged; a FAIL names the first
   violation.
4. Met: the receipt is a compiler receipt of the admitted family `l9.receipt/validation@1`
   (`receipt_catalog.yaml` rule `compiler_validation_may_emit_a_compiler_receipt_conforming_to_this_family`),
   with every additional required field and the `error_taxonomy.result_domains.validation` result.
5. Follows from SCE's release process; the .github side pins the SCE revision it calls.
