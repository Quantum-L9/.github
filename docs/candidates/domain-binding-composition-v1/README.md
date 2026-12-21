# Domain binding composition v1 — candidate pack (not admitted)

Documentation only. Nothing here edits `semantics/`, changes a validator, cuts a release,
admits anything or records a disposition. Every identity below is a proposal. Baseline:
`Quantum-L9/.github` main `8f25fd24455a5e57afab437e982a63791dbe0527`.

## The gap

A domain consumer binding names the domain projections a consumer requires and the two
contracts that govern combining them (`semantics/domain_consumer_bindings.yaml`,
`composition:`). No admitted artifact says what the result of combining them looks like, so no
producer can emit one and no consumer can verify one. ADR-033 records this as not established
("Evaluation of the two composition contracts over a binding's domain set by the compiler",
`docs/adr/ADR-033-domain-projection-architecture-v1.md:91`). The findings, each with its file
and line, are in `evidence/gap.md`.

The producer cannot fill the gap on its own: `semantics/projection_engine_contract.yaml:42-44`
forbids any consumer defining "a second digest, subject, or output form for a projection
artifact or its receipt", and `l9.contract/domain-composition-provenance@1` forbids the same
(`semantics/contracts.yaml:1444`).

Today's effect: a consumer can verify each domain bundle of a binding separately and nothing
more. Cursor-Governance's verifier therefore reports a domain binding as blocked on
`cross_domain_composition` and never as active.

## What is proposed

Five items. Each reuses admitted meaning and adds only the representation the two contracts
already require.

| # | File | Proposes | Admitted meaning it reuses |
|---|---|---|---|
| 1 | `result_schema.candidate.yaml` | `l9.schema/domain-composition-result@1`, the shape of a binding-level result | `l9.contract/domain-composition-compatibility@1` `requires` and `outcomes`; `l9.contract/domain-composition-provenance@1` `requires` |
| 2 | `binding_digest_rule.candidate.yaml` | A binding digest: the semantic digest of the binding record's canonical JSON | DOMAIN-009 (`semantics/domain_projection_model.yaml:299-300`) and the `semantic_digest` convention of `l9.compiler/projection-engine@1` |
| 3 | `receipt_convention.candidate.yaml` | Subject, output ref and digest of the result, and how its outcome maps to the receipt `result` | `binding_conventions` of `semantics/composition_engine_contract.yaml`; `semantics/compiler_receipt.schema.yaml` |
| 4 | `engine_pipeline.candidate.yaml` | A successor engine contract that evaluates a binding's members without merging payloads | `l9.compiler/composition-engine@1`; COMPOSE-001..005 |
| 5 | `claim_classes.candidate.yaml` | Two alternatives for the claim-class requirement | `semantics/contracts.yaml:1392,1405`; L9-UNKNOWN-001 |

Design choices, stated so they can be rejected:

- **No payload is merged.** The result records that the members can be used together. It does
  not contain a combined payload. Each member stays its own artifact with its own digest
  (`each_member_keeps_its_own_source_identity_and_digest`). This keeps conditional domains
  loadable on demand and avoids one large projection.
- **Members are the per-domain composed projections** each domain already has
  (`l9.compose/<domain>@1`), not raw projection artifacts.
- **A conditional domain is a member only when its activation condition is stated in the
  request.** Otherwise it is listed as not activated and is not evaluated.
- **Unknown stays unknown.** A requirement that cannot be evaluated yields `unresolved`, never
  `compatible` (`a_missing_required_rule_coordinate_or_evidence_is_unresolved_never_compatible`).

## What this pack does not decide

- Whether binding-level composition should exist at all.
- The registration surfaces the admitted form would touch (`generic_compiler_manifest.yaml`,
  `canonical_sources.yaml`, the validator). An admission lane computes those with
  `discover_admission_subject.py`.
- Any producer or consumer implementation.
- The open coordinates of any binding.

## Owner decisions

| # | Decision | If yes | If no |
|---|---|---|---|
| D1 | Admit a binding-level result form (item 1) | A producer may emit it and a consumer may verify it | Bindings stay verifiable per domain only; no consumer can activate one as a composed set |
| D2 | Binding digest = semantic digest of the binding record's canonical JSON (item 2) | Provenance can record the binding digest the contract requires; Cursor-Governance's existing pin already computes this value | The provenance requirement `the_domain_consumer_binding_id_and_binding_digest_are_recorded` stays unevaluable |
| D3 | Receipt mapping (item 3): `compatible` to `pass`, `incompatible` to `fail`, `unresolved` to `unknown`, under `operation: composition` | The existing receipt schema carries the result with no new enum value | A new `operation` or `result` value needs a successor of `l9.schema/compiler-receipt@1` |
| D4 | Successor engine contract `l9.compiler/composition-engine@2` (item 4) | `@1` stays registered and unchanged | The pipeline has no admitted home |
| D5 | Claim classes (item 5): alternative A (rule the requirement `unresolved` until a carrier is admitted) or B (admit a carrier now) | A: every result with members is `unresolved` on that one requirement until a carrier exists, so no binding reaches `compatible`. B: needs a claim-class vocabulary, which is new semantics | Undecided: the requirement cannot be evaluated either way |

D5 is the decision that determines whether any binding can reach `compatible` under v1. It is
not pre-decided here.

## Next step if accepted

An admission lane takes the accepted items through
`.claude/skills/l9-projection-admission/` (discover, register, release candidate, owner
decision). Producer work in `l9-semantic-compiler-engine` starts only against an admitted or
pinned-candidate form.
