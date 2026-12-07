# F6 — precondition review of the architecture_patterns successor candidate

Campaign `scu-2026-12`, lane F6. Docs-only review. Candidate only: `canonical: false`, admission not granted.
Every `file:line` is at `main` `62055483679ba84c9dc94a375a351f70e01a5939` (6205548). `semantics/` and `scripts/`
are byte-identical to the first draft's base `7ed3ac5` (`git diff --stat 7ed3ac5 6205548 -- semantics scripts` is
empty), so the draft's ledger line numbers still hold. Unqualified `:N` means `semantics/architecture_patterns.yaml:N`.

Outcome:

- **6 successors needed, 10 dropped.** The revised candidate is
  [F6-architecture-patterns-successor.candidate.yaml](F6-architecture-patterns-successor.candidate.yaml).
- **Revision selection: NOT PROVEN** for whole-ledger consumers; proven only for exact-id consumers. D1's condition
  fails with existing machinery (section 2).
- **Whole-ledger compatibility: NOT PROVEN.** The `.github` validator passes apart from the expected hash pin. The 10
  wildcard profiles get two revisions of 6 names with no current marker, and their compiler consumers are UNKNOWN
  (section 3).
- **Lifecycle-boundary findings in existing checks: none** (section 4).

The 8 already-complete patterns remain usable now. F6 completion is never a prerequisite for them.

## Lifecycle phases used

| Phase | Name | What belongs here |
|---|---|---|
| 1 | Selection | Only what is already true or declared before the pattern is chosen |
| 2 | Lawful compilation and realization | What the compiler produces from admitted meaning; Unknowns explicit |
| 3 | Independent verification | Receipts, conformance, builds, by a non-producer |
| 4 | Acceptance and admission | Requires phase-3 proof |

Two failure modes are named below:

- **proof gate too early:** phase-3 evidence demanded at phase 1 or 2.
- **declaration as proof:** a phase-1 declaration accepted at phase 4.

A precondition is class **(a)**, required before selection (phase 1), or class **(b)**, a consequence the compiler
realizes (phase 2) or a verifier proves (phase 3).

## 1. Per-successor table

Each row is one draft entry. Line evidence for each kept entry is also in the candidate's `dispositions`.

| Successor | Draft precondition | Class | Phase | Evidence | Disposition |
|---|---|---|---|---|---|
| authority-candidate-admission@2 | `candidate_revision_has_a_stable_digest` | b | 2 (realize), 4 (accept) | No candidate exists before the pattern is realized. Digest binding is already `CandidateDigestMatches` (:375-377) and guarantee `approval_is_bound_to_exact_candidate_revision` (:381) | move to realization obligation (existing owner :375-382) |
| | `admitting_authority_is_identifiable` | a | 1 | `AuthorityValid` (:375-377) | keep |
| | `admission_checks_are_declared` | a | 1 | `AdmissionChecksPass` (:375-377). The checks are admitted meaning the compiler cannot invent. Passing them is phase 3/4, not part of this entry | keep |
| immutable-revisioned-state@2 | `state_has_an_explicit_current_revision` | b | 2 | A fresh subject has no current revision before its first commit (`current_revision` node :393), so this blocks valid initialization. Proof gate too early | move to realization obligation. Initial-revision owner UNKNOWN (section 6) |
| | `operation_receipts_and_journal_are_persisted` | b | 2 | `structure.nodes` :394-395; `structural_requirement` operator, `semantics/derivation_profiles.yaml:40-43` | move to realization obligation (existing owner :391-396) |
| | (new) `authoritative_state_owner_is_explicit` | a | 1 | purpose :388; archetype property `authoritative_state` `semantics/node_archetypes.yaml:99` | keep (replaces the two above at selection) |
| | (new) `state_transitions_are_declared` | a | 1 | rule `expected_revision_required_for_transition` :398; `consequential_operations` `semantics/node_archetypes.yaml:102` | keep |
| atomic-state-receipt-journal-outbox@2 | `persistence_commits_the_atomic_unit_in_one_transaction` | b | 2 (realize), 3 (conformance) | It prescribes a provider mechanism. The atomic semantic outcome is the invariant :415-418. Provider choice belongs to the `provider_bindings` stage, `semantics/compilation_profiles.yaml:240-258` | move to realization obligation; keep the atomic outcome in the invariant |
| | (new) `state_mutations_are_revisioned` | a | 1 | `atomic_unit` `state_revision` :411; `compatible_with` immutable-revisioned-state@1 :424 | keep |
| | (new) `state_changes_have_external_consumers` | a | 1 | `journal_event`, `outbox_intent` :413-414; purpose :407; guarantee :422 | keep |
| provider-neutral-persistence@2 | `semantic_owner_is_explicit` | a | 1 | `structure.nodes` :433; token verbatim :79 | keep |
| | `canonical_storage_port_exists` | b | 2 | Demands an existing implementation of the port the compiler must realize: ports stage, `semantics/compilation_profiles.yaml:216-239`. `semantics/port_catalog.yaml:36-38` admits 0 concrete ports, so the entry is unsatisfiable at selection | move to realization obligation (`storage_port` :434, structural requirement) |
| | (new) `semantic_contract_exists` | a | 1 | purpose :428 (persistence law must be admitted meaning); token verbatim :80 | keep |
| read-model-non-authority@2 | `authoritative_owner_is_explicit` | a | 1 | `structure.nodes` :451 | entry valid; successor dropped (section 5) |
| facts-plus-lineage-compiled-views@2 | `canonical_facts_are_stored_with_lineage` | b | 2 | It is what the pattern realizes: `Store(Facts + Lineage)` :532 | move to realization obligation (existing owner :532) |
| | (new) `canonical_source_is_explicit` | a | 1 | composition `when.properties` :735; token verbatim :304 | keep |
| session-projection-cache@2 | `governing_inputs_are_digest_addressable` | a | 1 | `validity` :572-575; `canonical_inputs`, `digest` :567, :569. Addressability is a property of the declared inputs. Computing a digest is phase 2 | keep |
| control-plane-execution-plane-separation@2 | `every_canonical_role_has_an_explicit_owner` | — | — | It restates the pattern's own fixed owners (:348-354) and says nothing about the subject. It was invented to fill the field | drop; successor dropped |
| capability-owner-admission-projection@2 | `capability_owner_declaration_exists` | a | 1 | `layers` :545 | entry valid; successor dropped |
| stage-scoped-semantic-compilation@2 | `stage_projection_is_defined_for_each_stage` | a | 1 | `formula.context` :590-591 | entry valid; successor dropped |
| | `each_stage_has_a_declared_solver` | a | 1 | `formula.validation` :594-595 | entry valid; successor dropped |
| proof-carrying-stage-state@2 | `compilation_profile_has_a_digest` | a | 1 | `required_components` :620 | entry valid; successor dropped |
| | `stage_emits_a_validation_receipt` | b | 3 | The receipt exists only after the stage runs. Proof gate too early. It is required before acceptance, not before the producing stage | move to verification (phase 3) / acceptance (phase 4); successor dropped |
| incremental-semantic-recompilation@2 | `semantic_dependency_graph_is_declared` | a | 1 | `formula.affected` :631-632 | entry valid; successor dropped |
| | `affected_artifacts_are_revisioned` | a | 1 | workflow :637; guarantee :642 | entry valid; successor dropped |
| | `provenance_is_resolvable` | b | 2 | `resolve_provenance` is a workflow step (:636) | move to realization; successor dropped |
| stage-specific-mechanical-validation@2 | `canonical_compilation_profile_declares_the_stage_solver` | a | 1 | `solver_selection` :650-651 | entry valid; successor dropped |
| global-fixture-domain-binding@2 | `global_fixture_template_exists` | a | 1 | `structure.nodes` :675 | entry valid; successor dropped |
| harvest-promote-recompile@2 | `authoritative_global_promotion_path_exists` | a | 1 | workflow :695-696 | entry valid; successor dropped |

**Forbidden entries.** The draft's `forbidden` entries for the 6 kept successors are kept, with one exception:

- session-projection-cache: `projection_served_after_governing_input_digest_change` would also forbid qualified
  selective reuse and historical retrieval of a projection under its own input digests. It is replaced by
  `stale_projection_served_as_current`, derived from `validity` :572-575 and guarantee :578.

Among the dropped successors, the draft's forbidden entries held one more error:

- harvest-promote-recompile: `global_artifact_compiled_before_admission` would forbid candidate compilation and
  rehearsal. The defensible form is `global_artifact_consumed_as_authoritative_before_admission`, recorded only in
  the candidate's `dropped_successors` reason because the successor is dropped.

The dropped proof-carrying-stage-state draft entry `stage_emits_a_validation_receipt` was a draft precondition, not a
forbidden entry; it is assessed as a proof gate too early in the precondition table and section 4.

**Forbidden is not a port restriction.** A forbidden-use declaration is a pattern-level statement. It does not
automatically become a port restriction. `l9.derivation/pattern-to-port-obligations@1` admits an obligation only
where it "follow[s] from pattern structure or guarantees" (`semantics/derivation_profiles.yaml:49-50`). The F5 IR
records a source field that the operator needs but the pattern does not declare as `unresolved`
(`docs/candidates/scu-2026-12/F5-port-obligation-ir.schema.candidate.yaml:131`). So a `forbidden_surface`
obligation exists only when the selected binding exposes the named surface. An example is a transition operation
with no expected revision, for `transition_without_expected_revision`.

The four concerns stay separate, and the candidate adds no `architecture_obligations` field:

| Concern | Where it lives |
|---|---|
| Architectural obligations | The pattern (`architecture_obligations`, RC-012 `scripts/validate-semantics.py:1139-1225`) |
| Port IR | `l9.port-ir/v1` (`semantics/ir_catalog.yaml:47-49`) |
| Behaviour | Contracts |
| Conformance | conformance stage (`semantics/compilation_profiles.yaml:259`) |

## 2. Revision-selection proof

**Ledger structure.** A pattern id carries its revision: `l9.pattern/<name>@<N>` (:57-686). The revised scratch
ledger has 30 unique full ids, 0 duplicates, and 6 names with two revisions (run S2 below).

| Selection route | Mechanism at 6205548 | Exactly one revision? |
|---|---|---|
| Exact id `…@1` / `…@2` (composition rules :704-741, archetypes `semantics/node_archetypes.yaml:37-40,104-106`, product kinds `semantics/product_kinds.yaml:52-53`, schema consts `semantics/strategic_plan_revision_candidate.schema.yaml:14`, RC-029 witnesses `scripts/validate-semantics.py:12198-12202`) | The string equality match `_rc029_by_id` (`scripts/validate-semantics.py:11569-11573`) returns the first match. RC-032 alone requires exactly one match for its 6 pins (`:14355-14363`); RC-025 does so for one pattern (`:7889-7903`) | **Yes, by construction**: full ids are unique in the candidate. Uniqueness is **not enforced** in general, because ARCH-PATTERN-001 (:838-839) has no implementing check. A future duplicate id would resolve by position |
| Explicit `@N` | Same as above; `@N` is part of the id | Yes |
| Chain-head ("current revision of `<name>`") via `successor_of` | `lifecycle.yaml:302-303` defines `successor_of` as "replacing future current use", and `current_for` (:306-307) keeps an exact pin applicable. The rule "current = not named by any `successor_of`" is implemented only for projection profiles (`scripts/validate-semantics.py:12351-12368`) and domain bindings (`:16566-16615`) | **No.** No check applies it to `architecture_patterns`, and no check validates that a pattern `successor_of` names exactly one existing `<name>@N-1` |
| Wildcard (`$.patterns`, `$.patterns[*].<field>`) | No selection; the whole collection is returned | **No.** The consumer receives both revisions |

**Verdict: NOT PROVEN.** Exact-id consumers get exactly one revision, but only because the candidate happens to
keep ids unique. Wildcard and chain-head consumers have no mechanism at all. D1's condition fails with existing
machinery. Three things are missing, each a reuse of existing machinery (D5):

1. An RC that implements ARCH-PATTERN-001 over full ids.
2. A pattern-lineage check: `successor_of` names exactly one existing `<name>@N-1` and keeps the same `class`. This
   is the domain-binding precedent at `scripts/validate-semantics.py:16578-16615`.
3. A rule for how whole-ledger pattern consumers obtain a revision.

Owner of all three: Quantum-L9/.github code owners. Items 1 and 2 are phase-2 checks that enforce rules already
declared; they are implemented as RC-039 on the v3.49.0 candidate (Quantum-L9/.github#315), which admits no
successor.

### Operator decision on item 3 (F6-Q1 = (b), 2026-12-06)

Relayed by the master CTO, quoted: "Resolve patterns by exact versioned semantic identity. Preserve immutable
predecessors and append-only successors. Do not introduce a global latest-version selection mechanism or force
migration of the 11 whole-list profiles. Catalog membership, successor lineage, semantic admission and architecture
adoption are distinct concerns. Receiving multiple revisions must not implicitly select, adopt, combine or substitute
them." (The whole-list profile count at the authority revision is 10, section 3; the decision's substance is
unaffected.)

Consequence: no current-marker or latest-version selector is added (the alternative (a), a declared current-use rule,
is not taken). A consumer obtains a pattern revision only by exact id; a whole-list consumer receives catalog
membership, not selected obligations. The six successors remain candidate; independent verification stays a
precondition of their admission.

Evidence still required, and where it comes from:

| # | Evidence item | Source |
|---|---|---|
| E1 | Exact revision resolution by full id | `.github`: RC-039 uniqueness (#315) plus RC-029/RC-032 exact matching; **compiler candidate-only run** for the engine's resolver |
| E2 | No first-match, last-match or highest-version substitution | `.github`: RC-039 makes duplicates impossible; **compiler candidate-only run** for engine behaviour |
| E3 | Determinism regardless of catalog order | **Compiler candidate-only run** (permuted ledger, byte-identical outputs) |
| E4 | Missing or ambiguous required coordinates fail closed | `.github`: RC-039 negatives; **compiler candidate-only run** for an unknown/duplicated pattern ref |
| E5 | `@1` consumers keep their selected meaning | `.github`: composition rules and archetypes pin `@1` (section 3); **compiler candidate-only run** comparing @1 outputs with and without the `@2` records |
| E6 | `@2` adoption only through explicit, authorized bindings | `.github`: no rule or archetype names `@2` (D3); reviewable statically |
| E7 | Whole-list consumers distinguish catalog records from selected obligations | **Compiler candidate-only run** over the 10 wildcard profiles with the 30-record ledger |

Items needing the compiler candidate-only run: E1 (engine part), E2, E3, E4 (engine part), E5, E7.

## 3. Whole-ledger compatibility

Consumers of the whole `architecture_patterns` ledger, and what each does with two revisions of one name:

| Consumer | Reads | Effect of 6 names × 2 revisions |
|---|---|---|
| SC-005 `scripts/validate-semantics.py:369-487` | `patterns[*].capability_refs` (:459-480) | None (no `capability_refs` in either revision); PASS |
| RC-012 `:1139-1225` | Every record's `architecture_obligations` shape; profile selectors | None (the `@2` records add no obligation field); PASS |
| RC-025 `:7888-7955` | Federated pattern, exactly once | Unaffected; PASS |
| RC-029 `:11583-11605`, `:11642-11644`, `:12127` | Exact ids; first match | Unaffected (`@1` ids unchanged); PASS |
| RC-032 `:14216-14227`, `:14320-14370` | 6 exact pins, exactly one each | Unaffected; PASS |
| SC-008 `:595` | Raw bytes against `docs/semantic-foundation/v3.48.0/HASHES.sha256` | FAIL. This is expected for any ledger change; release-record work |
| Composition rules :703-741 | Exact `@1` | They keep selecting `@1` (no silent rebinding, `semantics/contracts.yaml:449`). Adoption of `@2` is D3 |
| `architecture_synthesis.process` :761-772 (`project_applicable_patterns`, `reject_patterns_with_unsatisfied_preconditions`) | Whole collection | **UNKNOWN.** No current marker, so a synthesizer could project `@1` and `@2` together. It could then double obligations or reject `@1` for lacking preconditions. Owner: compiler engine |
| Projection profiles with wildcard selectors: `gar-architecture-observer@1` (`semantics/projection_profiles.yaml:207-216`), `semantic-compiler-core@1` (:270-279), `stage-architecture@1` (:922-932), `stage-ports@1` (:975-981), `stage-provider-bindings@1/@2` (:1023-1027, :1064-1068), `stage-semantic-resolution@1/@2` (:1314-1316, :1360-1362), `architecture-intelligence@1` (:1814-1830), `architecture@1` (:3021-3025) | All records | The payload grows from 24 to 30 records with no current marker. **UNKNOWN** in the cross-repository consumers. Owner: Quantum-L9/l9-semantic-compiler-engine |
| `pr-audit@1` (:2092-2099) | 6 exact pins | Unaffected |
| `l9.derivation/pattern-to-port-obligations@1` (`semantics/derivation_profiles.yaml:37-51`) | `selected_pattern_identity` | Exact selection, so unaffected until adoption |
| `semantics/generic_compiler_manifest.yaml:18` | The file as a catalog | The bytes change; behaviour belongs to the compiler (UNKNOWN) |
| Admission tool (`.claude/skills/l9-projection-admission/scripts/check_admission_closure.py:76-85`, `discover_admission_subject.py:48-55`) | Patterns are not an item kind; the ledger is one canonical source | It sees one changed source (`l9.source/architecture-patterns@1`, `semantics/canonical_sources.yaml:45-46`) and cannot detect duplicate or forked pattern ids |

Runs. Scratch = `git archive` of 6205548 into the session scratchpad (`…/scratchpad/f6/tree1`), with the 6
revised records appended before `composition_rules:`. This worktree's `semantics/` was never modified.

| # | Command | Tree | Result |
|---|---|---|---|
| S1 | `python3 scripts/validate-semantics.py` | scratch, revised candidate applied (30 patterns) | exit 1. 65 `PASS` lines. FAIL lines exactly: `FAIL SC-008 docs/semantic-foundation/v3.48.0/HASHES.sha256 ./semantics/architecture_patterns.yaml='c4adbeff6e953404aaafe275a13a387e9fdd0d9bd8dbe3adfa46af88cfe2a323': delivered bytes hash to a6c30b1adcf5b8030575ab18fc44a9095efdcff2e326912cc01b1a578915c034` and `FAIL semantic-foundation closure: 1 unresolved (SC-010 fail-closed)` |
| S2 | Scratch selection check (not a repository validator): full-id uniqueness, revision grouping, `successor_of` lineage, composition-ref resolution, ARCH-PATTERN-004/006 | admitted ledger | 24 records, 0 duplicates. Composition rules select 13 patterns, all resolved; 6 of them miss 004 and 5 miss 006 |
| S2b | same | scratch, revised | 30 records, 0 duplicates, 6 names with 2 revisions, 0 bad `successor_of`. Every `@2` passes 004/006. Composition rules still select the 6 incomplete `@1` records, because adoption is D3 |
| S3 | `python3 scripts/validate-semantics.py` | this branch (docs-only change) | exit 0, 68 `PASS`, 0 `FAIL` |
| S4 | `python3 -m pytest docs/candidates/scu-2026-12/tests/test_f6_audit_architecture_patterns.py -q` | this branch | `1 passed, 3 subtests passed`; before the revision, `1 passed, 4 subtests passed` |

S4 has one subtest fewer because the revised candidate no longer states a complete-record count; the remaining
claims are in the first-draft document. The test file is unchanged.

**Verdict: NOT PROVEN.** Every `.github` check other than the hash pin passes. Behaviour of the wildcard consumers
with two revisions is UNKNOWN, and is cross-repository.

NOT RUN:

- `discover_admission_subject.py`, `check_admission_closure.py` and `verify_admission_evidence.py` on the revised
  candidate: there is no release record. The first draft ran the first two on its 16-record form.
- `make check`, `make test`, `make validate`.
- Any compiler-engine run.

## 4. Lifecycle-boundary findings in existing checks

**None.** No existing RC or SC enforces phase-3 evidence at phase 1 or 2, and none accepts a phase-1 declaration as
phase-4 proof.

Checks examined:

- RC-029 hosted admission. It asks only for a declared `service_admitted` requirement: `RC029_HOSTED_ADMISSION`
  `scripts/validate-semantics.py:11259-11282`, distinction text :11275-11281.
- RC-021 (:5080-5135), RC-022 (:5600-5625), RC-025 (:7886-8150), RC-012 (:1139-1225) and SC-005 (:369-487).
- RC-032 (:14320-14450), RC-034 (:15455-15485), RC-035 (:17615-17670) and RC-036 (:17895-17920, :18028-18054).
- RC-037-REC (:11072-11197) and SC-008 (:595-750).

Borderline, not a finding: RC-023 accepts `birth_provenance.receipt_digest` by format only (around
`scripts/validate-semantics.py:6141-6145`). Its own comment (:6071-6078) puts admission on the reviewed merge, not
on the check. It would become "declaration as proof" only if a merge treated a passing RC-023 as receipt
verification.

RC-013 to RC-020, RC-024, RC-027, RC-030 and RC-033 were only grep-screened: NOT RUN in depth.

The misplacements this review did find were in the **draft candidate**, not in existing checks:

- Two were proof gates too early: `stage_emits_a_validation_receipt` and `state_has_an_explicit_current_revision`.
- One required a pre-existing realization: `canonical_storage_port_exists`.
- One prescribed a provider: `…_in_one_transaction`.
- Two forbidden entries would have barred lawful phase-2 work: `global_artifact_compiled_before_admission`, and
  `projection_served_after_governing_input_digest_change` against historical retrieval.

## 5. Successors actually needed

A successor is needed only when a mutable selector picks its pattern for a product. The failing witness for each is
the same: ARCH-PATTERN-008 (:852-853) has no preconditions to evaluate for a selected pattern, and ARCH-PATTERN-004
or -006 (:844-849) is violated by that pattern (run S2).

| Successor | Benefiting consumer | Failing witness |
|---|---|---|
| authority-candidate-admission@2 | Every Node product: `l9.compose/product-kind-node@1` require (:704-710); `l9.node-archetype/semantic-capability@1` (`semantics/node_archetypes.yaml:37-40`); RC-029 ordinary-node witness (`scripts/validate-semantics.py:12198-12202`) | 004 missing on a required pattern (:363-385) |
| immutable-revisioned-state@2 | Authoritative-state nodes: `l9.compose/node-archetype-authoritative-state@1` require (:723-728); archetype (`semantics/node_archetypes.yaml:104-106`) | 004 and 006 missing (:386-404) |
| atomic-state-receipt-journal-outbox@2 | Same rule, recommend (:730); archetype optional (`semantics/node_archetypes.yaml:113`) | 004 and 006 missing (:405-425) |
| provider-neutral-persistence@2 | Same rule, recommend (:731); optional in semantic-capability@1 and authoritative-state@1 (`semantics/node_archetypes.yaml:58,114`) | 004 and 006 missing (:426-443) |
| facts-plus-lineage-compiled-views@2 | `l9.compose/compiled-projection-owner@1` recommend (:739) | 004 and 006 missing (:526-538) |
| session-projection-cache@2 | Same rule, recommend (:740) | 004 and 006 missing (:560-583) |

**Dropped (10).** No composition rule, archetype, product kind or mutable profile selects these patterns:

- global-plus-domain-layering
- control-plane-execution-plane-separation
- read-model-non-authority
- capability-owner-admission-projection
- stage-scoped-semantic-compilation
- proof-carrying-stage-state
- incremental-semantic-recompilation
- stage-specific-mechanical-validation
- global-fixture-domain-binding
- harvest-promote-recompile

Their only exact selector is `pr-audit@1` (`semantics/projection_profiles.yaml:2095-2099`), which is immutable and
pinned to `@1`. Their `@1` records keep failing ARCH-PATTERN-004/006 as admitted history.

A benefit lands only on adoption (D3): a successor composition rule or archetype that names `@2`. Until then
behaviour is unchanged.

## 6. Unresolved obligations

| Obligation | Status | Owner |
|---|---|---|
| Initial revision of a fresh authoritative state: what the first transition's expected revision is | UNKNOWN. The pattern (:386-404) and `l9.contract/revision-and-supersession@1` (`semantics/contracts.yaml:428-457`) say nothing about genesis | Quantum-L9/.github pattern owner (a later pattern successor or contract) |
| Pattern id uniqueness (ARCH-PATTERN-001) and `successor_of` lineage | RC-039 on the v3.49.0 candidate (#315), phase 2 | Quantum-L9/.github code owners (validator) |
| Revision selection for whole-list consumers | Decided: exact id only, no current marker (F6-Q1 = (b)); evidence E1-E7 pending | Quantum-L9/l9-semantic-compiler-engine (engine evidence) |
| Wildcard consumers receiving two revisions | UNKNOWN | Quantum-L9/l9-semantic-compiler-engine |
| Who enforces ARCH-PATTERN-001…012 at all | None today (first draft, F6-D5) | Quantum-L9/.github code owners |
| Adopting `@2` in composition rules and archetypes | Not started (D3) | Quantum-L9/.github code owners |
| Release record covering the new ledger bytes (SC-008) | NOT RUN | Release owner |
| Semantic check that each added entry follows from its `derived_from` | No validator; reviewable by reading only | Quantum-L9/.github code owners |
