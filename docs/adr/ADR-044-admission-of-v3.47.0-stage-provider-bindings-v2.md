# ADR-044 — Admission of v3.47.0: the stage-provider-bindings@2 Successor

**Status:** Accepted for semantic-foundation v3.47.0. The repository owner admitted v3.47.0 on 2026-12-03, writing "Approved. Admit v3.47.0: stage-provider-bindings@2 + stage_provider_bindings_projection_v2.schema.yaml, subject sha256:1b5194cdce9f917e1ef1fdfb9d6bac1835ab1d235701af05ca48bd1ebd788184, tree c2780e75, merged head a6f07fd" in the governed Claude Code session `session_01FYrDGZqNxLcMEnYvoD6VhW` (the master CTO session for `l9-semantic-compiler-engine`), which relayed it verbatim to the session that drafted this record. That decision names the exact subject below. This record is the explicit decision record that `semantics/authority_model.yaml#admission_rules` requires. It takes effect when the pull request that adds it merges into `main`.

## Subject

| Item | Value |
|---|---|
| Release | Semantic Foundation **v3.47.0**, additive successor to v3.46.0. |
| Pull request | Quantum-L9/.github#301 cut the candidate. It was merged into `main` at `4bb69ca1136e638ce2447e0222c5d9abbbc8a81e` from head `a6f07fd86663b4e5ee42c571fe3bf5c458af5be8` while still a candidate. |
| Approved semantic tree | `semantics/` tree `c2780e75b6707d4a3e71322bfde05ae79812c786`. It is identical at the qualified candidate commit `ebd175608124f4f78e493e7d9d29624ab9851a83`, at #301 head `a6f07fd86663b4e5ee42c571fe3bf5c458af5be8` and at the merge `4bb69ca1136e638ce2447e0222c5d9abbbc8a81e`. The admission commit changes no `semantics/` file: it adds this decision, the index entry and the v3.47.0 status lines. |
| Subject digest | `sha256:1b5194cdce9f917e1ef1fdfb9d6bac1835ab1d235701af05ca48bd1ebd788184`, the canonical-JSON digest of the subject records at that tree (`check_admission_closure.py` `digest(registration(...).records)`, admitted base v3.46.0 at `acbd296b0714d83000e4262c737e4aa34ace32d3`). |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. The decision was given in session `session_01FYrDGZqNxLcMEnYvoD6VhW`. |
| Effective revision | The `main` commit that merges this record. It is recorded on the merged pull request; it cannot be recorded inside the hashed bytes it admits. |

Admitted definitions:

- The projection profile `l9.projection/stage-provider-bindings@2` in `semantics/projection_profiles.yaml`, `successor_of: l9.projection/stage-provider-bindings@1`, class `stage`, consumer `semantic_build_stage.provider_bindings`, output `l9.projection.stage.provider-bindings/v2`.
- Its payload schema `l9.schema/stage-provider-bindings-v2-projection@1` (`semantics/stage_provider_bindings_projection_v2.schema.yaml`, file `stage_provider_bindings_projection_v2.schema.yaml`), registered under `semantics/generic_compiler_manifest.yaml#requires.artifact_schemas`.

## Context

ADR-038 admitted the datastore capability semantics (`technology_capabilities.yaml#capability_definitions`, `binding_rules.provider_compatibility_tiers`) through ADR-041 and v3.44.0. It named `stage-provider-bindings@2` as a required follow-up, because `stage-provider-bindings@1` selects only `technology_capabilities.yaml#technologies`, and a compiler cannot evaluate the tiers from that projection alone. PROJECTION-013 forbids editing @1 in place.

## Decision

Admit v3.47.0 as recorded in `docs/semantic-foundation/v3.47.0/`.

- @2 keeps every @1 selector. From `technology_capabilities.yaml` it adds `$.global_rules`, `$.binding_rules.provider_compatibility`, `$.binding_rules.unknown_capability`, `$.binding_rules.missing_technology`, `$.binding_rules.unregistered_technology`, `$.binding_rules.provider_compatibility_tiers` and `$.capability_definitions`. Every selected record was already admitted, so no new meaning is introduced.
- @2 uses only `sources`, `selectors` and `output.schema`.
- Under PROJECTION-015, @2 becomes the unsuperseded stage profile for `semantic_build_stage.provider_bindings`. A consumer that pins @1 by ref and digest keeps @1.
- `scripts/validate-semantics.py` names @2 in `DOMAIN_010_LATER_PROFILES`. That is validation tooling, not canonical meaning.

## Evidence relied on

Recorded in `docs/semantic-foundation/v3.47.0/RELEASE_VALIDATION.md`:

- `discover_admission_subject.py` against v3.46.0 (`acbd296`): the subject is @2 and its schema, with no revisions, no unclassified changes and every dependency admitted. `--declared` exits 0.
- `check_admission_closure.py --require released` at #301 head: verdict `RELEASED_CANDIDATE`, exit 0. `make validate check test` passes.
- Rehearsal producer run at `ebd1756` with `Quantum-L9/l9-semantic-compiler-engine@8d2b81b19f974994d1920a69b344a6503a381427` (0.18.0): 6/6 projections pass with empty `unresolved_criteria`, independent verification passes, 31/31 negative controls are rejected, and two runs are byte-identical (12 files).
- `stage-provider-bindings@1` is unchanged: its canonical-JSON digest is `sha256:bc2df5f6ab77834bf896c2e972e6722c9b37d22632dbb0d937a4e12c82d19959` before and after, and RC-034 DOMAIN-010 passes.

The semantic tree is unchanged since that run, so the evidence applies without requalification.

## Accepted limitations

- `stage-provider-bindings@1` and the other stage profiles admitted before v3.47.0 declare output schemas that no registered payload schema declares. That gap is not changed here, and @2 does not inherit it.
- No composition profile exists for this stage, so there is no single composed artifact. Each source projection is verified on its own.

## What admission does not establish

- Downstream confirmation on `main`. It is a separate, later step: `check_admission_closure.py --require downstream` at the merged `main` with the compiler pinned by the consuming session.
- Runtime qualification of any provider (`runtime_qualification_is_not_an_admission_precondition`).
- Any merge, publication, deployment, consumer-binding or execution authority.

## Consequences

- @2 and its schema are canonical at the effective revision. A producer pinned to it may project @2.
- The open release sequence moves past v3.47.0, so the next semantics change (for example the gate-sdk identity work specified in Quantum-L9/.github#288) cuts v3.48.0.
