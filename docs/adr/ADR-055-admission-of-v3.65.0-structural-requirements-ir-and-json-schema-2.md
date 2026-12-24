# ADR-055 — Admission of v3.65.0: structural-requirements-ir@1 and json-schema-2020-12@2

**Status:** Proposed for semantic-foundation v3.65.0 (ADDITIVE SUCCESSOR CANDIDATE), pending the repository owner. Not accepted. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative, not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`), read by the admission runtime from `docs/semantic-foundation/v3.65.0/admission-decision.json`. That file is committed only after the owner's ADMIT-SUBJECT record.

## Context

`semantics/ir_catalog.yaml` declares `l9.structural-requirements-ir/v1` and the transitions into and out of it, and names no schema. `l9.binding/json-schema-2020-12@1` maps nine semantic types and states five rules. It says nothing about openness, bounds, patterns, conditions, composition or references, and nothing about what may count as realization. A compiler can therefore emit a schema of the form `{"type": "object", "x-l9-source": …}`, which accepts every object, read `x-l9-source` back and report equivalence. Quantum-L9/l9-semantic-compiler-engine holds exactly that renderer and observer (`passes/render.py`, `passes/observe.py`).

## Decision (proposed)

Admit one additive subject.

1. `semantics/structural_requirements_ir.schema.yaml` (`l9.schema/structural-requirements-ir@1`), named by the existing catalog entry. It fixes a closed, target-neutral constraint grammar and the meaning of every construct.
2. `l9.binding/json-schema-2020-12@2`, `successor_of` @1. It maps every construct of that grammar to an enforcing 2020-12 keyword.

`l9.binding/json-schema-2020-12@1` keeps its bytes and its meaning. No profile, stage, solver or consumer binding selects @2, so no consumer migrates.

## Choices that need the owner's eye

- **Authorship.** The product contract's owner authors the document. An entry of `contracts.yaml` carries no field, type or bound, so nothing can be derived from one mechanically, and no derivation profile is added.
- **Openness and optionality are always stated.** An object states `properties`, `required` and `additional_properties`. Where the contract is silent, the shape stays open and an `unresolved` entry records the question.
- **`format` is never emitted.** 2020-12 defines it as an annotation unless a meta-schema activates the format-assertion vocabulary. The one format, `rfc3339_date_time_no_leap_second`, is an exact pattern. RFC 3339 `date-time` itself is refused, because whether second 60 is valid depends on announced leap seconds. A contract that means "no leap second" says so by choosing this format.
- **Patterns.** Only expressions that ECMA-262 (flag `u`) and Python `re.search` decide alike are in the grammar. `$` is rendered as `(?![\s\S])`, because Python accepts a final line feed before `$`.
- **One document, one schema.** @2 renders the normal form of a document, so a nested `all_of` or `any_of` is a flat list in the schema (lead ruling A8). The same pass fixed every other place where the text allowed two schemas: where the root's keywords stand, the exact form of a reference that becomes `$id`, an escaped `$` in a pattern, the order the normal form sorts by, when two members are the same shape, and that a bound written 5.0 equals 5. `ops/fixtures/structural-requirements-ir/rendering/` holds the one schema of a specimen that nests both kinds.
- **One text, one document.** A key stated twice, a plain scalar that YAML 1.1 and 1.2 read apart (`yes`, `010`, `<<`) and an explicit tag make the file invalid (lead ruling A9, with the text rules a behavior contract states). Otherwise a parser would drop a constraint or change a literal without a trace. `scripts/document_text.py` decides this on the text.
- **Integers.** `integer` accepts 1.0, as JSON Schema does. A contract that must tell 1 from 1.0 is `unresolved` (`lexical_form`).
- **References are local.** A structure another contract owns is restated as a definition and its source is cited. Recursion is allowed only when every cycle descends into the value.
- **Unresolved is a ceiling, and @2 renders nothing under it.** While a document has unresolved entries, no target yields a result better than `unresolved` for the contract. Binding @2 refuses such a document: a schema weaker than its contract is never emitted, not even with a label.

## Change-control answers

1. **Obligation.** A schema compiled from an owner's contract must reject what the contract rejects.
2. **Mechanisms evaluated.** Binding @1; `l9.schema-definition/v1` documents (`type`, `required`, `properties`, `items`, `const`, `enum`, `min_items`); the candidate-v2 descriptor dialect used by source-class payload schemas; LawIR; carrying a JSON Schema fragment inside the IR.
3. **Precise insufficiency.** @1 has no construct for openness, bounds, patterns, conditions, composition or references, and no rule against metadata-only realization. `l9.schema-definition/v1` is open by default and has none of those constructs either. Candidate-v2 states openness but has no numeric or length bound, pattern, conditional, composition or reference, and refuses an open object that names no field. LawIR states relations between values over time, not the shape of one value, and has no strings. A JSON Schema fragment would make the target's vocabulary the source of meaning, so nothing could check the target against it.
4. **Lost without it.** Generated schemas accept any object, a weakened schema still passes equivalence, and every product writes its schemas by hand with no check against its contract.
5. **Why reusable.** The grammar names no product and no target. A read-only census of the `*.schema.json` files in 20 checked-out organization repositories (2026-12-23) finds every keyword the grammar maps to except `exclusiveMaximum`, which is kept as the counterpart of `exclusiveMinimum`: `pattern` 1,480 times in all 20, `additionalProperties: false` 1,376 times, `if`/`then` in 15 repositories, `propertyNames` in 13, and `format: date-time` in each of the 18 that use `format`. It finds no fractional bound and none outside the interoperable range, which is why literals are integers.
6. **Smallest change.** One schema for an IR id that already exists, one successor binding and one catalog field. No new IR id, binding family, source class, projection profile, derivation profile, stage or solver. Existing names (`type`, `required`, `properties`, `items`, `const`, `enum`, `min_items`, `additional_properties`) keep their meaning.
7. **Witnesses.** Positive: four invented specimens that together use every construct, each citing the digest of its contract record, and the one schema of the specimen that nests compositions. Falsifying: 83 cases, 76 mutated specimens and 7 texts, each refused under exactly the rule it names, and 43 changes of the registration, grammar, schema and bindings, each refused (`scripts/validate-semantics.py` RC-052).

## Not in the grammar

Tuple positions, multiples, properties selected by a name pattern, counts of matching items, depth limits, and object, array or fractional literals. A document that needs one records it as `outside_grammar`. A later construct is a successor of this schema, not an edit.

## Subject

| Item | Value |
|---|---|
| Release | v3.65.0 |
| Candidate subject commit | `cd1b8dad550690d05fc614ae408f5c17fe203813` |
| Approved `semantics/` tree | `2690627d39d8e02d3e5adee83a63b738e0fa1034` |
| Assumed predecessor | v3.64.0 (Quantum-L9/.github#444 at `55fdaa4ae9b02dab3fa11eeaa28b86e95c23c092`, open and not admitted; assumed for this measurement) |
| Subject digest | `sha256:c78314040d007becb5d4b68ff7ad905091bcf216c5b9d4ae99d61ee6222acb6e` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The tree and digest are measured on #444 at `55fdaa4a`, which contains #437's head `c392db71`. This release is held behind v3.62.1, v3.62.2, v3.63.0 and v3.64.0. If one of them changes `semantics/` before it is admitted, the values are measured again, and the owner's record names the values measured then.

## Evidence

See `docs/semantic-foundation/v3.65.0/RELEASE_VALIDATION.md`.

## Consequences

- If admitted: a product may state a contract's structure in this IR and have it compiled to a schema that enforces it.
- Not claimed: that any compiler realizes @2, or that any product has authored such a document. Both are NOT RUN here.
- `l9.json-schema-ir/v1` still names no schema. Nothing consumes that document on its own, so none is added.
- No compilation stage consumes `structural_requirements_ir`. A stage that does so needs its own decision and must name the solver of these semantic rules, which is UNKNOWN until then.
