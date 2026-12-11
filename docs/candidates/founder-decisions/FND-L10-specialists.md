# FND-L10 founder packet: gate-sdk collision, specialist bindings, G8, #305

Campaign `foundation-12-10`, lane FND-L10 (`docs/campaigns/foundation-12-10/lanes/FND-L10.md`).
Evidence and owner questions only. This packet edits nothing under `semantics/`, admits nothing,
records no disposition, and grants no merge or execution authority. Baseline: `Quantum-L9/.github`
main `8dfbd788cd76d92ee2861ddd891815f8237baaea`. The coding-agent mode was ACTIVE on
`l9.projection/coding-agent-execution@1`, bundle `acbd296b0714`. Views read: invariants,
contracts, authority model.

## 1. #364: `gate-sdk` identity collision (F-M161). Cursor-Governance #1960 waits on this

| | |
|---|---|
| PR | Quantum-L9/.github#364, head `f87460069d686ed7bd3ae9dd9b8547473bc20998` |
| Checks | all success at this head. `body / body` run 48685584509 had been cancelled by the `pr-body-…` concurrency group (`cancel-in-progress`, `.github/workflows/governance-pr.yml:85-87`) when a duplicate `pull_request` event arrived. Its re-run (attempt 2) completed with success. Required check `Analyze (central Core)` passed. |
| Threads | 0. The Codex review did not run because of its usage limit, so it produced no findings. |
| Re-verified at `8dfbd78` | `gate-sdk` is still at `semantics/technology_capabilities.yaml:86` and `semantics/repository_registry.yaml:418`. `l9.projection/architecture-intelligence@1` is still the only profile that selects both catalogs (`semantics/projection_profiles.yaml:1884`, `:1900`). v3.56.0 added no profile that selects both. I did NOT RUN a re-compose of the composition at `8dfbd78`. The PR's compose evidence is at `1755685`, compiler `00310d56`. |

**Recommended, no change to admitted meaning:** keep both admitted `gate-sdk` records.
`architecture-intelligence@1` stays admitted and stays non-composable at current main
(L9-REVISION-001). Its only consumer, `l9-global-architect`, leaves the colliding composition by
migrating to gar@2 (Quantum-L9/.github#362). Cursor-Governance's
`generated/governance/architecture_intelligence/` bundle stays valid only at its locked authority
revision. Replaying it at a revision that holds both records fails with `AMBIGUOUS_SEMANTICS`
(FR-054).

**D1. Does `l9.compose/architecture-intelligence@1` have to compile at current main again?**
(This decides whether Cursor-Governance #1960 can replay `architecture_intelligence` at a current
revision, or has to pin to a locked revision, or retire the bundle.)

- **D1 = no.** No `.github` change. #1960 keeps the bundle at its locked revision, or retires it
  once gar@2 is admitted and bound. That retirement is a Cursor-Governance change.
- **D1 = yes, option C.** The technology id becomes `gate-sdk-transport`
  (`technology_capabilities.yaml:86`, `binding_catalog.yaml:160`). The repository id cannot
  change: `repository_id_is_immutable` is set and the id is derived from the coordinate.
  Mechanical consequences:
  - It needs a new release declaring a revision of `l9.source/technology-capabilities@1`.
  - The owner then picks one of two sub-options:
    - **D1a:** a declared revision of the admitted `l9.binding/python-gate-node@1`;
    - **D1b:** a `python-gate-node@2` successor.
  - The artifacts of `stage-architecture@1`, `stage-provider-bindings@1/@2`,
    `repository-operations-compiler@1` and `architecture-intelligence@1` are recomputed.
  - ADR-026's candidate text is amended.
  - Evidence: on a scratch clone at `1755685`, `check_admission_closure downstream` passes.
- **D1 = yes, option A.** An admitted contract revision of the `source_class_namespace` identity
  rule (`composition_engine_contract.yaml`). It changes the meaning of the admitted contract for
  every composition. No delta is drafted for it.

Option B, a new placement strategy plus `architecture-intelligence@2`, is a new composition
primitive. The campaign freeze excludes it.

## 2. #363: Auditor and Coding-Agent consumer bindings (FND-L4 task 3)

| | |
|---|---|
| PR | Quantum-L9/.github#363. Inherited head `db7c0c5865425f96b8d0c1b071e2c26d9c6bea9c`. This lane adds two documentation-only commits on top of it (the FND-L10 lane file and this packet). |
| Checks at `db7c0c5` | all success. `body / gates` was skipped by design. |
| Threads | 0. The Codex review did not run because of its usage limit. |
| Re-verified at `8dfbd78` | `tools/binding_equivalence.py --check` on a scratch clone at `8dfbd78` printed `current`, exit 0. Main has not changed `domain_consumer_bindings.yaml` since the PR's base. |

Settled, so not asked here: the 2026-12-11 comment on #363 records that the `coding-agent@2`
content is "not needed under CNV-20". The existing coding-agent MODE binding,
`l9.projection/coding-agent-execution@1`, stays in use. The candidate is kept for a founder
revisit, and `pr-audit@1` continues to the v3.58.0 apply. This packet does not re-open that.

**D2. Who closes `pr-audit@1`'s `entrypoint` coordinate, and with which version?**
`skills/l9-pr-audit/SKILL.md` in Cursor-Governance declares no `skill_version`. BINDING-003
requires an exact path, name and version. Until it is closed, the binding stays
`unresolved … blocks: binding_activation`, and the v3.58.0 apply can admit the binding but not
activate it.
Mechanical consequence of either answer: Cursor-Governance declares the version. That is a
Cursor-Governance change, done under [FND-A132] or by the CG CTO. The candidate's `entrypoint`
then becomes `{path, skill_name: l9-pr-audit, skill_version: <declared>}` before the apply.

**D3. Dispositions for the 33 `pr-audit@1` nodes that no domain carries**
(`evidence/pr_audit_equivalence.json`): 27 `vocabulary`, 2 `lifecycle`, and one each in
`artifact_model`, `authority_model`, `capabilities` and `error_taxonomy`.

- **D3a = `unresolved` (proposed).** `consumer_migration` stays blocked. The predecessor
  `pr-audit@1` stays the audit's knowledge source for those nodes.
- **D3b = `removed`.** The audit no longer receives those terms, including `authority`,
  `provenance` and `receipt`. It would then cite undefined terms.
- **D3c = carried by a domain successor that selects them.** This is new domain selection, not
  new semantics. Each affected domain profile needs a successor and a release.

## 3. G8: the four authoritative-state fixture profiles (FND-L5 task 2, supersedes #344)

**Not admitted at `8dfbd78`.** `semantics/projection_profiles.yaml:110` admits only
`l9.fixture-profile/core@1`. v3.55.1 exists only as a scratch rehearsal, and no
`docs/semantic-foundation/v3.55.1` exists on main.

**The two G8 inputs, reconciled.** The CTO's directive carried two conflicting statements. I ran
`ops/admit-profiles.py check` myself, read-only, with these inputs:

- the tool from `.github` main `8dfbd78`;
- birth requirements from `l9-semantic-compiler-engine@c45df60`
  `docs/evidence/realization-fidelity-w4/STATE/rehearsal-354a177/closure/birth-requirements.json`,
  sha256 `dd31de57…408c`, the same input K3 used;
- each catalog checked out by `git archive` of the named revision.

| l9-conformance revision | What it is | `check` | Report sha256 | Profile digests |
|---|---|---|---|---|
| `6478f850a6c1b69381d4274306f66485f8011f83` | main | exit 0, `admissible`, 0 gaps | `cf48d417…403c` | core `f7bb8d7c…`, capability `e5cff395…`, runtime `cdd05004…`, adapter `43dbf28c…` |
| `7827c16b388b6b92399a8d95fe9e781ae43f964b` | PR #25 head (fixture-ir@2 accept path) | exit 0, `admissible`, 0 gaps | `cf48d417…403c` (same report as main) | same as main |
| `37e8ec3d1857db58e81636662d2f06aacc6acaba` | PR #26 head (K3 G8 reissue for option A) | exit 0, `admissible`, 0 gaps | `3e7c3ee2…2065` (equal to the value K3 recorded) | core `327bccd0…`, capability `4ece51cd…`, runtime `ec3b9bfd…`, adapter `75ad18ce…` |

STN-L1's report is correct. The older refusal (e273995: `class_assignment` and
`product_fixture_sets` gaps; 42dcd69: catalog unreadable) is superseded:

- The catalog-root fix located the catalog at `l9_conformance/catalog/INDEX.yaml`.
- The reissued bodies record no `unresolved` entry. `class_assignment` stays Route 1a, which
  l9-conformance ruled out of scope in conformance#18.

At every revision, each profile digest equals the line for that profile in that revision's
`SHA256SUMS`.

**Option A means PR #26.** CNV-18 = A moves State's fixture set to `l9.fixture-ir/v2`
(`STATE_FIXTURE_CASES.yaml` sha256 `e84efed3…`). Only #26 binds it. Main and #25 bind the v1 set
(`90e55346…`), which option A makes stale. Three holds still apply to #26:

- l9-conformance itself marks #26 HELD until fixture-ir@2 is admitted (.github#369, v3.57.0) and
  l9-state#37 lands.
- #26 pins l9-state `996852a`. #37's head has since moved to `ef6abaab`, and the PR is unmerged.
  State main still carries the v1 bytes.
- #26 will re-pin to #37's merge commit. That changes the four digests, so `check` and `apply`
  are run again at that revision.

**The apply is prepared at `37e8ec3d` and not published.** It waits for [FND-A4b]. The run was:
`apply` on a scratch clone of `8dfbd78`, exit 0, with the semantic validator passing inside
`apply`.

- The diff adds 20 lines to `semantics/projection_profiles.yaml` (the four entries,
  `distribution_path l9_conformance/catalog/…`) and the record `docs/semantic-foundation/v3.56.1/`,
  which `apply` computed as patch+1.
- `apply` output diff sha256: `377c212f…da94` (`evidence/fnd-l10/g8-apply-37e8ec3d18.diff`).
- `discover_admission_subject.py --base 8dfbd78 --declared` with
  `{"source_classes":["conformance_profiles"],"revisions":["source_classes:conformance_profiles"]}`
  returned `status: pass`.
- The same run at main `6478f85` also passes (diff sha256 `dec71a65…6554`), but it binds the v1
  set.

**D4. Release placement for the G8 subject.**

- **D4a = its own release.** `apply` cuts patch+1 of the highest release directory present when
  it runs:
  - `v3.56.1` on today's main;
  - `v3.57.1` if it runs after #369 merges.
  The serial order is #369 → re-pin #26 → `apply`.
- **D4b = fold into v3.57.0 (#369).** `apply` does not take a version, and it would create a
  second directory next to `v3.57.0`. Folding means #369's owner merges a hand-assembled release.
  That conflicts with "diff = `apply` output byte for byte". If D4b is chosen, the tool needs a
  version argument, which is a Foundation tool change outside this lane.

**D5. The `core@1` `distribution_path` correction.** `projection_profiles.yaml:113` reads
`catalog/fixture-profile-core-1.yaml`. At l9-conformance `6478f85` the bytes are at
`l9_conformance/catalog/fixture-profile-core-1.yaml`, with the same digest `3d2cb01a…`. `apply`
does not produce that correction, so the brief's two requirements conflict: "core@1 path
corrected" versus "diff = apply output byte for byte, no hand-written profile entries".

- **D5a (recommended).** The G8 apply is pure `apply` output. The `core@1` path correction is its
  own subject: a declared revision of `source_classes:conformance_profiles` in a separate change.
- **D5b.** Extend `ops/admit-profiles.py` to emit the path migration for already-admitted ids
  whose bytes moved. That is a tool change with its own tests.
- **D5c.** Hand-edit line 113 in the G8 PR. This breaks both the byte-for-byte rule and the "no
  hand-written entries" rule. It is not recommended.

Not an owner decision, recorded for the record: no Foundation semantics assigns archetype
requirements to conformance classes (`semantics/node_archetypes.yaml`). The conformance-side
ruling, Route 1a, removed this from the profiles. It is not a gap at any of the three revisions.
Route 1b would be new meaning and is not proposed.

## 4. #305: the admitted `dependency` ProductKind has no realizable target (STN-Q3)

Disposition: **partly delivered, still open.**

- Delivered and admitted in v3.55.0 (ADR-046, content from v3.50.0):
  - `l9.binding/python-dependency-package@1` (`semantics/binding_catalog.yaml:188`,
    `applies_to.product_kind: dependency`);
  - `l9.schema/implementation-ir@2`.
- Still open: a schema conflict that is Foundation's, surfaced by SCE#167. That PR is open at
  `424ee3c`. It types the Unknown and invents no disposition.
  - The binding forbids a composition root:
    `emits_no_composition_root_process_entrypoint_or_lifecycle_control_because_the_consumer_owns_the_process_lifecycle`
    (`binding_catalog.yaml:262`).
  - Both admitted Implementation IR schemas require one: `composition.root` with
    `binding_map: const composition_root` and `disposition ∈ {generable, bound, unresolved}`
    (`implementation_ir.schema.yaml:192-202`, `implementation_ir_v2.schema.yaml:220-230`).
  - So every `dependency` IR stays `unresolved` on its root, and final conformance `core` cannot
    pass.

**D6. How does a consumer-lifecycle binding satisfy the required `composition.root`?** The owner
picks the shape. This packet invents no binding or disposition.

- **D6a.** An `implementation-ir@3` successor in which `composition.root` is optional or
  kind-conditional for `dependency`. This follows the same successor precedent as
  `implementation-ir@2` and `harness-surface@2`. It needs an IR schema, an `ir_catalog`
  transition, an RC and a release. Afterwards the compiler emits v3 for `dependency`.
- **D6b.** A new admitted `disposition` value for a root that the consumer owns, added in a
  successor schema. This is new meaning, with its own subject.
- **D6c.** Keep the conflict. `dependency` realization stays impossible, and #305 stays open by
  decision.

Until D6 is decided, SCE#167's typed Unknown is the correct compiler state.

## Reproduce

```bash
# G8 check (RUNNER_TEMP holds closure/birth-requirements.json and catalog/ = git archive <rev>)
RUNNER_TEMP="$T" python3 ops/admit-profiles.py check --catalog-revision <rev>
RUNNER_TEMP="$T" python3 ops/admit-profiles.py apply --catalog-revision <rev>   # scratch clone only
python3 .claude/skills/l9-projection-admission/scripts/discover_admission_subject.py \
  --checkout . --base 8dfbd788cd76d92ee2861ddd891815f8237baaea \
  --declared docs/candidates/founder-decisions/evidence/fnd-l10/g8-declared-scope.json
python3 docs/candidates/specialist-bindings/tools/binding_equivalence.py --check
```

Evidence: `docs/candidates/founder-decisions/evidence/fnd-l10/`. It holds the three `check`
reports, the two `apply` results and their subject closures, the declared scope, and the `apply`
diff at `37e8ec3d`.

## Authority

This packet is evidence and a set of owner questions. It grants no admission, publication, merge
or execution authority (L9-AUTH-002, L9-EVIDENCE-001). Every unresolved item stays explicit
(L9-UNKNOWN-001).
