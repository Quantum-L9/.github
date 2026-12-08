# F5 — ir_catalog successor candidate for `port_obligation_ir`

Campaign `scu-2026-12`, lane F5. Candidate only: `canonical: false`, admission not granted. Nothing under
`semantics/`, `generated/**`, workflows or any admitted release record is edited by this lane. All `file:line`
citations are at `main` `7ed3ac561c24443b4d687511beab8be940ef527f`.

Lane files:

| File | Role |
|---|---|
| [F5-ir-catalog-successor.candidate.yaml](F5-ir-catalog-successor.candidate.yaml) | Append-only `ir_catalog` delta (F5-2) |
| [F5-port-obligation-ir.schema.candidate.yaml](F5-port-obligation-ir.schema.candidate.yaml) | Minimal payload schema candidate (F5-2) |
| this file | Evidence F5-1 to F5-5 |

## F5-1 — The gap

- [`semantics/derivation_profiles.yaml:37-51`](../../../semantics/derivation_profiles.yaml) declares
  `l9.derivation/pattern-to-port-obligations@1` (id at `:37`): source class `architecture_pattern`, allowed operators
  `structural_requirement`, `capability_requirement`, `forbidden_surface` (`:40-43`), requires `admitted_pattern` and
  `selected_pattern_identity`, and **`produces: port_obligation_ir`** at `:47-48`. The compiler-side citations
  (Quantum-L9/l9-semantic-compiler-engine#113 Q1 and the F5 assignment) say `:50`; the `produces` key is at `:47` and
  its value at `:48`. `:49-51` are the profile's rules.
- [`semantics/ir_catalog.yaml:47-50`](../../../semantics/ir_catalog.yaml) registers only `l9.port-ir/v1`
  (`semantic_class: port_ir`) for the ports stage. No `irs[]` record has `semantic_class: port_obligation_ir`
  (`irs[]` is `:18-108`).
- Every other reference, by `grep -rn "port_obligation_ir\|port-obligation-ir\|pattern-to-port-obligations"` over the
  whole repository at `7ed3ac5`:
  - `port_obligation_ir`: only `semantics/derivation_profiles.yaml:48`.
  - `pattern-to-port-obligations`: only `semantics/derivation_profiles.yaml:37`.
  - `port-obligation-ir`: no hit.
  - No schema, projection profile, compilation stage, vocabulary term, solver or release record names it.
- The sibling derivation is wired: `l9.derivation/law-to-fixture@1` produces `fixture_ir`
  (`derivation_profiles.yaml:31-32`), and `ir_catalog.yaml:33-34` registers `l9.fixture-ir/v1` with
  `semantic_class: fixture_ir`. `port_obligation_ir` is the one `produces` value with no `ir_catalog` record.
- Compiler evidence, read-only: #112 (A0, head `62be96e`) finding X3 classifies the missing record as NORMATIVE.
  #113 (A5, head `e6a1f89`) P8 forbids minting the IR id locally, so the id has to come from `.github`.

## F5-2 — Proposed records

### `irs[]` record

The model is `l9.port-ir/v1` at `ir_catalog.yaml:47-50`, field for field: `id`, `semantic_class`, `purpose`. That record
shape has no schema reference and no producer or consumer field. The `abstraction_level` variant in some records is
not used by `port-ir`, so it is not used here.

```yaml
- id: l9.port-obligation-ir/v1
  semantic_class: port_obligation_ir
  purpose: Provider-neutral port obligations derived under l9.derivation/pattern-to-port-obligations@1 from
    explicitly selected admitted architecture patterns, each traced to the pattern record and field it follows from,
    before port synthesis into Port IR. It adds no pattern semantics and selects no provider.
```

`semantic_class` is the exact `produces` string at `derivation_profiles.yaml:48`. The id follows the
`l9.<name>-ir/v1` form of 22 of the 23 existing records; the exception is `l9.harness-surface/v1`
(`ir_catalog.yaml:40`).

### `allowed_transitions[]` entries (open decision F5-D2)

Producer and consumer are expressed only in `allowed_transitions[]` (`ir_catalog.yaml:109-224`). Without an entry, the
catalog does not say who produces or consumes the IR.

- `l9.architecture-ir/v1 → l9.port-obligation-ir/v1`, `operations: [derivation]`,
  `requires_additional_inputs: true`, because the derivation also reads admitted pattern records and the explicit
  selection. Same form as `:142` and `:184`.
- `l9.port-obligation-ir/v1 → l9.port-ir/v1`, `operations: [projection, synthesis]`,
  `requires_additional_inputs: [l9.architecture-ir/v1]`. The existing `architecture → port` edge (`:143-148`) is kept
  unchanged.

### Payload schema

There is none. No `semantics/*.schema.yaml` has `properties.schema.const: l9.port-obligation-ir/v1`. The candidate
[F5-port-obligation-ir.schema.candidate.yaml](F5-port-obligation-ir.schema.candidate.yaml) is designed for
`semantics/port_obligation_ir.schema.yaml`. Its shape follows the RC-035 IR-schema route used by
`harness_surface.schema.yaml` and `implementation_ir.schema.yaml`:

- a profile-less `l9.schema-definition/v1` schema whose `properties.schema.const` is the `ir_catalog` id;
- `governed_by.contracts` set to `semantic-resolution@1` (`contracts.yaml:715`), `derived-artifact@1`,
  `provenance-and-coordinate@1` and `unknown-and-degradation@1`;
- one `generic_compiler_manifest.yaml` `artifact_schemas` entry, after `harness_surface.schema.yaml` (`:104`).

What the schema requires:

| Field | Content |
|---|---|
| `subject` | the product |
| `derivation.profile_ref` | const `l9.derivation/pattern-to-port-obligations@1` |
| `selection.selected_pattern_refs` | the explicit selection |
| `obligations[]` | each with `pattern_ref`, an `operator` from the closed set at `:40-43`, `source_field` and `item` |
| `unresolved[]` | patterns or fields that could not be resolved |
| `provenance` | authority revision and catalog/profile digests |

The schema has eight `semantic_rules`. They restate `derivation_profiles.yaml:49-51` and the refusal and UNRESOLVED
behaviour that #113 cases M5, M6 and M8 expect:

- an empty or absent selection is a refusal, never an empty pass;
- an unadmitted pattern is refused;
- a field the operator needs but the pattern lacks goes to `unresolved[]` and is never dropped.

`enforcement.semantic_rules` is **UNKNOWN**. RC-035 names the solver of the stage that produces or consumes the IR,
and no compilation stage consumes `port_obligation_ir`:

- `compilation_profiles.yaml:195` is the architecture stage, which produces `architecture_ir` and
  `selected_pattern_refs` (`:211-212`);
- the ports stage consumes neither.

## F5-3 — How the admitted `ir_catalog` is superseded

**Successor, not in-place reinterpretation.** The `ir_catalog.yaml` file is a ledger that grows append-only under a new
semantic-foundation release. Existing records are never edited. Precedent:

- v3.40.0 / ADR-037 ("ADDITIVE SUCCESSOR CANDIDATE", `docs/semantic-foundation/v3.40.0/README.md:3`) appended
  `l9.harness-surface/v1` (`ir_catalog.yaml:40-42`) in commit `41df652`;
- the same release added its schemas and manifest entries.

Nothing is removed, narrowed or reordered, and the artifact id `l9.ir-catalog/global@1` and source id
`l9.source/ir-catalog@1` (`canonical_sources.yaml:63-64`) stay as they are.

The machinery that handles it:

1. **Release record.** A new `docs/semantic-foundation/vX/{README.md,MANIFEST.md,HASHES.sha256,RELEASE_VALIDATION.md}`.
   The current `ir_catalog.yaml` digest `271ec423…8654` is pinned only in the v3.40.0–v3.48.0 `HASHES.sha256` files,
   and those historical records stay immutable. Open decision **F5-D3**: is the record v3.49.0, or does it fold into
   v3.48.0?
   - v3.48.0 is still `ADDITIVE SUCCESSOR CANDIDATE` and not admitted (`docs/semantic-foundation/v3.48.0/README.md:2`).
   - The latest admitted release is v3.47.0 (ADR-044).
   - Either way, this lane's F5-5 run shows the release `HASHES.sha256` and `MANIFEST.md` must change (five SC-008
     lines).
2. **Validator.** `scripts/validate-semantics.py` SC-008 (release inventory and hashes), SC-010 (closure) and RC-035
   (`:17415-17545`). RC-035 enumerates its IR schemas by name, so a successor RC-035 clause (or a new RC) must add
   `l9.schema/port-obligation-ir@1` and its falsifying fixtures. Otherwise the schema is registered but never checked
   (see F5-5).
3. **Admission.** The `l9-projection-admission` skill (`.claude/skills/l9-projection-admission/scripts/`):
   `discover_admission_subject.py` → `check_admission_closure.py` → `verify_admission_evidence.py`, then an owner
   admission ADR, as ADR-044 did for v3.47.0.

Profiles and schema pins that need matching successors (using the F0-1 census, lane F0, Quantum-L9/.github#310):

| Item | Selection of `ir_catalog` | Effect | Successor? |
|---|---|---|---|
| `semantic-compiler-core@1` (`projection_profiles.yaml:234`, consumer `l9-semantic-compiler`) | `$.irs`, `$.allowed_transitions`, `$.abstraction_rules` whole | Payload grows by one record and two transitions; its selection is unchanged | No new profile. Re-run selection-equivalence. No pinned projection schema exists for it, so no schema pin moves |
| `stage-laws@1` `:802`, `stage-fixtures@1` `:832`, `stage-conformance@1` `:867`, `stage-architecture@1` `:904`, `stage-ports@1` `:960`, `stage-provider-bindings@1` `:999`, `@2` `:1033`, `stage-implementation@1` `:1074`, `repository-operations-compiler@1` `:1444` | Exact ids | Unaffected: none selects the new id | No |
| `cursor-governance-operating-plane@1` `:443` | Forbids `unrelated_ir_catalog_entries` (`:510`) | Unaffected | No |
| F0-1 SELECTION-MEMBERSHIP pins (48 pins, 24 schemas) | None involves `ir_catalog` | Unaffected | No |

If `stage-ports` is later meant to consume the obligations, that needs both of these, which are outside F5:

- a successor stage profile selecting `l9.port-obligation-ir/v1`;
- `compilation_profiles.yaml` / vocabulary stage wiring (RC-013 parity).

## F5-4 — Declared consumer bindings

| Binding | References `ir_catalog`? | Verdict |
|---|---|---|
| Every entry in `semantics/domain_consumer_bindings.yaml` | No. None names `ir_catalog` or a profile that selects it | Unaffected |
| `semantic-compiler-core@1` → `l9-semantic-compiler` (profile `consumer`, no domain consumer binding in `.github`) | Yes, whole `$.irs` | **UNKNOWN**: the consumer lives in another repository. The change is additive, and the compiler's own A0/A5 census asks for this record (#112 X3, #113 P8) |
| `generic_compiler_manifest.yaml:21` (`ir_catalog.yaml`), `:61` (`derivation_profiles.yaml`, compiler catalogs) | Lists the files, not records | Unaffected by bytes; the release hash moves (F5-3 item 1) |

## F5-5 — Validation

Every run applied the candidate to a **scratch copy**, never to `semantics/` in this checkout. The copy was a
`git archive` of `7ed3ac5` with these changes:

- the `irs[]` record inserted before `l9.provider-binding-ir/v1`;
- the two transitions appended to `allowed_transitions[]`;
- the schema candidate written as `semantics/port_obligation_ir.schema.yaml` with its candidate-only keys removed;
- one `artifact_schemas` line added.

| # | Command | Tree | Result |
|---|---|---|---|
| 1 | `python3 scripts/validate-semantics.py` | `main` `7ed3ac5` (baseline) | exit 0 |
| 2 | `python3 scripts/validate-semantics.py` | this branch (candidate files under `docs/candidates/` only) | exit 0, 68 PASS, 0 FAIL. The candidate files do not trip the validator |
| 3 | `python3 scripts/validate-semantics.py` | scratch tree with candidate applied | exit 1, 65 PASS, 6 FAIL (details below) |
| 4 | `discover_admission_subject.py --checkout <scratch> --base <base> --candidate <applied>` | scratch git repo (base = `7ed3ac5` tree) | `status: pass`; subject = changed `l9.source/ir-catalog@1` + new `port_obligation_ir.schema.yaml`; 0 gaps, 0 unclassified changes, 0 required dependencies; no contract, profile, invariant or vocabulary identity changed |
| 5 | `check_admission_closure.py --checkout <scratch> --subject <4> --require registered` | same | exit 0, verdict **REGISTERED** (details below) |

Run 3 failures:

- all 6 are release coupling: five SC-008 lines against `v3.48.0` (two `MANIFEST.md` lines, for the new schema's
  listing and the install-surface count; three `HASHES.sha256` lines, the inventory line for the new schema and the
  byte lines for `generic_compiler_manifest.yaml` and `ir_catalog.yaml`), plus the SC-010 closure summary;
- RC-013 and RC-035 PASS.

Run 5 detail:

| Check | Result |
|---|---|
| `registration` | `pass`, no gaps |
| `release` | `fail`, the same v3.48.0 hash and manifest gaps |
| `admission` | `fail`: no admitted release covers the subject |
| `make check` | exit 0 |
| `make test` | exit 0 (32 tests OK) |
| `make validate` | exit 2 (the same SC-008 lines) |

What this proves and does not prove:

- The candidate parses, registers, and breaks no existing rule other than the release-record pins. Those pins are
  expected to move under F5-3 item 1.
- RC-035 PASS in run 3 is **not** evidence about the new schema. RC-035 enumerates `fixture-ir@1`, `conformance-ir@1`
  and `harness-surface@1` by name and never evaluated `port-obligation-ir@1`. Its semantic rules have no positive
  witness or falsifying fixture yet. **NOT RUN**: no validator in the repository can check them until RC-035 or a
  successor names the schema.
- `verify_admission_evidence.py`: **NOT RUN**. There is no release record or admission ADR to verify, so it has
  nothing to verify.
- Scratch-only adaptations: the scratch repo's `origin/main` is a local branch at the base commit, because the
  closure check refuses without one. No remote was touched.

## Open decisions (operator)

- **F5-D1**: is `port_obligation_ir` its own IR (this candidate), or does `pattern-to-port-obligations@1` emit into
  `l9.port-ir/v1`? The candidate follows the `law-to-fixture` → `fixture_ir` precedent.
- **F5-D2**: are the two transitions in scope, or is the `irs[]` record admitted first?
- **F5-D3**: is the release record v3.49.0, or does it fold into the v3.48.0 candidate?
- **F5-D4**: which RC (successor RC-035 clause or new) and which stage solver enforce the schema's semantic rules?
  Today that is UNKNOWN, because no stage consumes the IR.
