# REQ-SEM: minimum successor `l9.requirement-model/global@2` (workstreams B and D)

This is a candidate only. It has `canonical: false` and admission has not been granted. This lane edits nothing under `semantics/`, `scripts/`, `generated/**`, workflows or any release record. Every `path:line` is at main `aa10386465ed4945be11b1ce4c37678c8219fd39` unless it names another commit.

| File | Role |
|---|---|
| [`requirement_model_v2.candidate.yaml`](requirement_model_v2.candidate.yaml) | The successor document, its proposed path and its two registration lines |
| [`verify_candidate.py`](verify_candidate.py) | Executable checks P1 to P6, including a promotion rehearsal through `scripts/validate-semantics.py` |
| [`WITNESS_MATRIX.md`](WITNESS_MATRIX.md) | Workstream C: the 38 operator witnesses, each with an expected result from admitted law |
| [`CENSUS.md`](CENSUS.md) | Workstream A (accepted by the Foundation CTO for steps 1 to 5) |

## B. The successor

**Subject (exact).** The subject is one new file, `semantics/requirement_model_v2.yaml` (`l9.requirement-model/global@2`, `successor_of: l9.requirement-model/global@1`), plus two registration lines:
- `canonical_sources.yaml`: `l9.source/requirement-model@2`, inserted after `l9.source/requirement-model@1` (`:135-140`).
- `generic_compiler_manifest.yaml`: `requires.semantic_catalogs` gains `requirement_model_v2.yaml` after `requirement_model.yaml` (`:33`).

This follows the selector-model precedent (F1-D1, `semantics/selector_model_v2.yaml`).

**Preserved and changed.** The @2 `requirement_entry_contract` is **not** carried verbatim from @1; the table below states every change, including the UG-2 addition of optional `applicability_conditions`. Everything else listed here is carried verbatim. **Preserved.** `requirement_model.yaml` keeps its bytes (sha `7865723e…`, P1). @2 carries these from @1 verbatim (P2):
- the `requirement_classes`;
- the seven @1 `global_rules`;
- the hardness domain;
- closure rules `:72`, `:74` and `:75`.

@1 closure rule `:73` (`duplicate_semantic_requirements_may_be_canonicalized_without_losing_provenance`) is replaced in @2 only. @1 still states it, and @1 consumers keep its meaning.

**Not added (operator constraint, census-checked).** No IR v2, solver, receipt family, global invariant, contract, profile, source class, predicate language or composition operator is added. The successor uses only machinery that already exists (P3):
- `governed_by` lists the nine operator-named contracts.
- Satisfaction outcomes use `assurance-and-verification@1#outcomes` (`supported` / `unsupported` / `unverified`, `contracts.yaml:288-291`).
- Obligation outcomes use `evidence-and-receipt@1#outcomes`.
- A same-identity conflict uses `requirement-resolution@1#outcomes.ambiguous` (`:714`) and `resolution_record.conflict_refs` (`resolution_model.yaml:43`).
- Evidence obligations name receipt families already registered in `receipt_catalog.yaml`.

**What @2 changes in `requirement_entry_contract`** (a material change to what every requirement must carry; frame `semantics/requirement_model.yaml@aa10386`):

| @1 | @2 | Why |
|---|---|---|
| `requirement_entry_contract` required `satisfaction_semantics` (`:60`) | `requirement_entry_contract` drops `satisfaction_semantics`; required `satisfaction_criterion_binding` replaces it | R5-1: the untyped key cannot name a criterion, revision or owner |
| `requirement_entry_contract` optional `evidence_requirement` (`:66`) | `requirement_entry_contract` drops `evidence_requirement`; evidence obligations move to the bound criterion's `evidence_obligations` | R5-4 / UG-3: obligations are the criterion owner's, typed per `evidence_obligation` |
| `requirement_entry_contract` optional `owner` (`:62`) | `requirement_entry_contract` makes `owner` required | R5-2 / R6-4: the criterion-owner check and same-identity conflict need the requirement owner |
| — | `requirement_entry_contract` adds optional `applicability_conditions` | R5-7 / UG-2 |

`id`, `class`, `source_ref` and `hardness` stay required, and `scope`, `depends_on`, `conflicts_with` and `priority` stay optional. `verify_candidate.py` P2 checks this exact delta.

**What @2 adds, and the census residual that requires each addition:**

| Addition | Residual |
|---|---|
| `satisfaction_criterion_record` grammar (id, revision, owner, subject class, typed parameters, non-empty required obligations, optional applicability) | R5-1, R5-2 |
| `satisfaction_criterion_binding` (one criterion at one exact revision, owner check, every parameter bound once) | R5-1, R5-3 |
| `evidence_obligation` (claim class, receipt family, exact subject binding, producer independence, currentness) | R5-4 |
| `satisfaction_evaluation_record`, a record shape and not a receipt family. Its phase is independent verification and it is consumed at acceptance. | R5-5, R5-6 |
| `applicability`, with outcome domain applicable / not_applicable / unresolved | R5-7 |
| Global prohibitions: no generic expression language; `semantic_law_ir.common_operators` is not a criterion language; absence of evidence is never evidence of absence; no code or model reasoning | R5-8 (CTO constraint 4) |
| `requirement_identity`: identity is the exact requirement id. Origin is not identity. Different material content under one id is a conflict, reported and never resolved by order. | R6-4 (CTO constraint 6) |
| `equivalence_declaration`: owner-declared, at least two members, a representation contract at an exact revision, a verification basis. The eight-dimension basis comes from operator U-06. | R6-1, R6-2 |
| `canonical_requirement`: derived; `origin_refs` is the union of members' origins; dependencies and conflicts are unioned with lineage; idempotent and order-independent | R6-3 |
| `acceptance_aggregation`, in phase 4. The outcome domain is `hard-constraint@1` (admissible / inadmissible / unresolved). **Exact split:** the admissible, inadmissible and unresolved cases, the soft rule and the ref-preservation rule are **derived**, each restating the line that decides it (`contracts.yaml:291,347-360`, RM1:19-20, I:84-99). Every hard case conditions on the same-identity conflict, so the cases partition every closure; P3 proves this by enumeration. Rules 2a (a failure plus anything unverified, unresolved or conflicting), 2b (same-identity conflict, `ambiguous`, R:29), 2c (unknown applicability) and 4 (empty applicable set) are **UNKNOWN**. Rule 7 (order independence) is **PROPOSED** from the operator witness, and it `follows_from` the cases quantifying over the unordered closure. Each is owned by the requirement semantic authority at admission, with a conservative reason and the admitted line it is consistent with. See witness AG1. | **R5-10** (UG-1, compiler-relayed) |
| Requirement applicability: a requirement applies **through its bound criterion**. Its applicability is that of `satisfaction_criterion_binding` → the criterion's `applicability_conditions`, joined with the optional requirement-level `requirement_entry_contract.optional.applicability_conditions`. It is applicable only when both resolve `applicable`. This covers the conditional applicability the Cog WorkflowSpec needs (`workflow-spec.yaml:76-78`, compiler-relayed, not re-read here). | R5-7 (UG-2, compiler-relayed) |
| `evidence_obligation.verifier`: the admitted definition is any independent party that can verify from the basis. `declared_verifier_set: UNKNOWN`. | R5-4 (UG-3, compiler-relayed) |
| Closure rules: no max-hardness merge; subsumption is not equivalence; shared evidence is not equivalence; closure never consumes satisfaction records | R6-5, R6-6, phase separation (CTO constraint 2) |

**Composition (operator U-05).** A criterion is atomic. Its evidence obligations are all required. That restates `assurance-and-verification@1` `current_independently_verifiable_evidence_for_every_required_condition` (`contracts.yaml:276`), so it adds no operator. No counterexample in the census shows an irreducible need for `any_of`, negation or quantification, so none is proposed. An empty obligation list is invalid, so an empty expression cannot establish satisfaction.

**R6-4 rule and its source (CTO constraint 6).** The operator's COG-SEMANTIC-REBIRTH-01 U-06 text, verbatim: *"If the same exact requirement identity carries conflicting material meaning, report the conflict; do not choose the first or last declaration."* Identity is the exact `id`, because the text says "same exact requirement identity" and L9-IDENTITY-001 (`invariants.yaml:121-127`) keeps identity independent of representation. `owner` is part of material content, so two owners under one id is a conflict under L9-OWNER-001 (`:25-32`).

**R6-2 (CTO constraint 5).** The candidate states this without deciding it. `verification_basis_class: UNKNOWN`, and the requirement semantic owner owns that decision. Until it is decided, no declaration establishes equivalence and members stay distinct. That is the operator's conservative default: *"If equivalence is not established, retain the distinct requirements."* Consequence: witness E1 (`proven_equivalent_duplicate_preserves_all_origins`) cannot be exercised positively before that decision. No CTO-QUESTION is raised, because the candidate is complete without the decision.

**Phases (operator; CTO constraint 2).**

| Phase | What this candidate places there |
|---|---|
| 1. Selection / declaration | requirement declarations, criterion records, bindings, applicability conditions, equivalence declarations |
| 2. Closure / realization | identity merge and conflict, governed canonicalization (`closure_inputs_are_declarations_criterion_bindings_and_applicability_conditions`, `closure_never_waits_on_satisfaction_evidence`) |
| 3. Independent verification | `satisfaction_evaluation_record`, obligation results and receipts |
| 4. Acceptance | consumes phase 3 records; `hard-constraint@1` acceptance rules (`contracts.yaml:346-356`) |

Neither "proof gate too early" nor "declaration as proof" appears. No phase-2 rule reads a phase-3 artifact, and `supported` requires attested independent receipts, never a declaration.

## D. Blast radius

Executable: `python3 docs/candidates/req-sem-v1/verify_candidate.py`. At this head it reports `RESULT PASS`: 224 checks, 0 failing. Ordered data is compared in order: classes, rules and closure rules as sequences. Outcome maps and the aggregation result set are compared as sets, deliberately: the outcomes are mapping keys, and YAML mapping order carries no meaning.
- **P5 promotion rehearsal.** In a temporary copy of the repository, the run adds the successor and its two lines, plus a rehearsal release record listing every canonical file with full hashes. `scripts/validate-semantics.py` then reports 0 FAIL, and RC-006 (registry equals `semantic_catalogs`) passes with @2 registered.
- **P6.** The rehearsal changes exactly `canonical_sources.yaml` and `generic_compiler_manifest.yaml` and adds `requirement_model_v2.yaml`. Every other @1 consumer is compared after the rehearsal against its committed blob at `HEAD` (`git show HEAD:…`), not against the rehearsal's own copy, and is byte-identical. The inherited sources `requirement_model.yaml` and `resolution_model.yaml` must also be unchanged since the authority revision (`git show aa10386:…`), so historical provenance stays bound there. Consumers that the integration base changed after aa10386 are listed as INFO, not attributed to this branch (on main `2dc0210`: `vocabulary.yaml`, with no requirement or resolution term among the changed lines). P6 checks, with `git diff <merge-base of --base and HEAD> HEAD` (default `--base origin/main`), that this branch changes nothing under `semantics/`, `scripts/`, `generated/` or workflows. Without a resolvable base it fails closed. Re-measured on the merge with main `2dc0210`: `RESULT PASS (0 failing)`. Negative controls on a throwaway branch: a committed edit to `vocabulary.yaml` fails the branch-diff check; an edit to `requirement_model.yaml` fails P1, the inherited-source check and the branch-diff check; an unresolvable base fails closed. Byte-identical files, including the 20 current consumer files of @1 coordinates:

`architecture_break_test_{composition,projection}.schema.yaml`, `architecture_intelligence_{composition,projection}.schema.yaml`, `capabilities.yaml`, `compilation_profiles.yaml`, `contracts.yaml`, `domain_contracts_conformance_{composition,composition_v2,projection,projection_v2}.schema.yaml`, `hard_constraint_context_{composition,projection}.schema.yaml`, `projection_profiles.yaml`, `requirement_model.yaml`, `resolution_model.yaml`, `semantic_dependency_model.yaml`, `vocabulary.yaml`. The two registries are also consumers; they gain one line each.
- **P4.** No profile, source class, composition, schema or binding names @2, so no consumer migrates and there is no implicit latest.
- **Validator.** `scripts/validate-semantics.py:15383` (frozen `DOMAIN_V1_CONTRACT_CATALOG`) is unaffected, because no contract is added. A promotion would add a new RC check pinning the @2 rules above. That is the catalog writer's work at promotion time and is not part of this candidate.

**Impact, per consumer class** (census §6):

| Consumer | Impact |
|---|---|
| Compilation stage `requirement_resolution` (`compilation_profiles.yaml:96-114`), `requirement_ir`, `requirement-closure-validator/v1` | None. They consume class `requirement_model`, which still maps to @1 (`projection_profiles.yaml:117-118`). Binding the stage to @2 is a later, selective consumer adoption. |
| Seven projection profiles, five compositions, 12 payload schemas, 8 domain consumer bindings | None. Bytes are unchanged and nothing selects @2. |
| Whole-catalog contract selections (11 profiles) | None. No contract is added. |
| Compiler receipts pinning registry digests | **Known invalidation.** Compiler receipts pin `canonical_sources.yaml` and `generic_compiler_manifest.yaml` (for example `docs/candidates/domain-projection-architecture-v1/evidence/downstream/run-1/receipts/*.json`). Adding one registry line changes those digests, so receipts produced before promotion become non-current under `provenance-and-coordinate@1`. Every registration since v3.5.0 had the same effect, F1's `selector_model_v2.yaml` included. Whether the compiler can scope the invalidation to the projections that actually read @2 is **UNKNOWN**. Owner: compiler CTO. |
| Cog (W2 roots) | None until Cog binds its requirements to @2 criteria (witness X2). Cog W01-W14 are untouched. |

## Open items (owner named)

0. The compiler-relayed CAND-B gaps are dispositioned in [`WITNESS_MATRIX.md`](WITNESS_MATRIX.md) §UG:
   - UG-1 is the new R5-10.
   - UG-2 folds into R5-7.
   - UG-3 folds into R5-4. `declared_verifier_set` is typed UNKNOWN: **owner unassigned (ownership table names none; compiler excluded)**. Not blocking. It becomes an escalation only if a consumer actually needs a restricted verifier set.
   - UG-4 is excluded. It is evidence for U-07 and stays OPEN.

1. R6-2 verification-basis class (declarative or executable). Owner: requirement semantic owner. It blocks positive E1 only.
2. The executable behavioral witnesses in the matrix (satisfaction S1-S12, equivalence E2-E12, cross-consumer X6). Owners: independent conformance and the compiler CTO. Status: NOT RUN.
3. The real Cog mission-demand witness (X2). Owner: Cog via the compiler CTO. The body of `mission-demand@1` is UNKNOWN.
4. The non-Cog product witness (X3). Recorded gap, not synthesized.
5. Registry-digest invalidation scope (D). Owner: compiler CTO.
6. Independent semantic review (A3). Owner: Auditor.
7. Release version at promotion. The highest directory on main is v3.49.0, and v3.50.0 to v3.58.0 are claimed by open stacked candidates (#316 to #329). The promotion PR takes the next free version above the base it lands on. This is decided at promotion, not in the candidate.
8. CENSUS.md citation for `revision-and-supersession@1`: corrected in CENSUS.md on this PR (`contracts.yaml:428-457`, `in_place_rewrite_of_admitted_semantic_content` at `:451`).

**Proposed, not derived (listed for the owner at admission):** aggregation rule 7 and `canonical_requirement` `canonicalization_is_idempotent_and_independent_of_input_order` (witnesses E10/E11). Their source is the operator's REQ-SEM witness list, not admitted law.
