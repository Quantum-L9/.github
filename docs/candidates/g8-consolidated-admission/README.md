# G8 consolidated admission path: four authoritative-state fixture profiles

Status: **plan and evidence, not registered, not admitted.** Baseline `Quantum-L9/.github@55eb7aa` (main, after the
v3.55.0 cumulative admission packet #345). This pack changes nothing under `semantics/` or
`docs/semantic-foundation/`. It consolidates G8 into one qualified path and does the one Foundation-owned repair
that path needs now: catalog discovery in `ops/admit-profiles.py` (same pull request).

Subjects: `l9.fixture-profile/authoritative-state-{core,capability,runtime,adapter}@1`, owned by l9-conformance,
scope `{product_kind: node, archetype_ref: l9.node-archetype/authoritative-state@1}`. Prior evidence pack:
`docs/candidates/g8-state-fixture-profiles/` (#347), whose blockers this pack carries forward.

## 1. Verdict today

`ops/admit-profiles.py check` (this branch) against the State birth requirements the compiler recorded
(`Quantum-L9/l9-semantic-compiler-engine@c45df60`
`docs/evidence/realization-fidelity-w4/STATE/rehearsal-354a177/closure/birth-requirements.json`, State `354a177`,
still State main) and the l9-conformance catalog:

| l9-conformance revision | Layout | Before this fix | After this fix |
| --- | --- | --- | --- |
| `e273995` (#5 head) | `catalog/INDEX.yaml` | exit 1, 8 `underspecified` | exit 1, 8 `underspecified` |
| `b9d8153` (factory pin) | `catalog/INDEX.yaml` | exit 1, 8 `underspecified` | exit 1, 8 `underspecified` |
| `42dcd69` | `l9_conformance/catalog/INDEX.yaml` | **exit 2, UNRESOLVED: `catalog/INDEX.yaml` unreadable** | exit 1, 8 `underspecified` |
| `33d16d3` (main) | `l9_conformance/catalog/INDEX.yaml` | **exit 2, UNRESOLVED: `catalog/INDEX.yaml` unreadable** | exit 1, 8 `underspecified` |

After the fix the refusal at every revision is exactly the eight Unknowns of §3: four `class_assignment`
(blocker 1) and four `product_fixture_sets` (blocker 2). No discovery error remains. Identity, catalog, digest,
shape, scope, membership and immutability pass for all four profiles at all four revisions. Evidence:
`evidence/check-{before,after}-fix-<rev>.*`.

Note on the revisions named in the request: `e273995` is the **old** layout (it predates the packaging commit
`af00129`, #8). The new layout is `42dcd69` and later. The catalog bytes are identical at all four revisions
(same blob set; the move was a pure rename), so every digest below holds at each of them.

## 2. Foundation fix (this pull request)

`ops/admit-profiles.py` now locates the catalog under exactly one of the owner's catalog roots,
`CATALOG_ROOTS = ("", "l9_conformance/")`, the same rule the compiler adopted in
`l9-semantic-compiler-engine#165` (`_CONFORMANCE_CATALOG_ROOTS`, merged as `c45df60`):

- one root holds `catalog/INDEX.yaml`: it is used, and INDEX `path:` values resolve under that root (confined to
  it, so a packaged INDEX cannot reach repository-root files);
- neither root: UNRESOLVED, exit 2, naming both expected paths;
- both roots: UNRESOLVED, exit 2 ("ambiguous"), never a choice;
- an INDEX that is not a mapping: UNRESOLVED, exit 2 (previously an empty INDEX read as "nothing listed").

The report gains `catalog_index` (which INDEX was read). Each admissible coordinate's `distribution_path` is now
the **repository-relative** path at the pinned revision (`root + INDEX path`): unchanged for the legacy layout
(`catalog/...`), `l9_conformance/catalog/...` for the packaged one. That is the path #344 already records, and
the only form that names a file that exists at the revision. The factory compares admitted coordinates by digest
only (`l9-repo-template` `scripts/birth-runner/birth_conformance.py:129`), so the form change does not affect
activation.

Tests (`ops/test-admit-profiles.py`, run in CI by `registration-e2e.yml`): 12 existing plus 8 new, 20 pass. The
fixture catalog builder takes a `root`, so every check runs in both layouts. New: packaged located with
repository-relative paths; legacy coordinates unchanged; both layouts report identical Unknowns; packaged profiles
resolve under the package, not a repository-root decoy; missing catalog names both roots; catalog at both roots
is ambiguous; malformed INDEX; packaged INDEX path cannot escape the package. `test_cli_exit_codes` now also
covers a packaged catalog (exit 1) and an empty catalog checkout (exit 2). Negative control: against `main`'s tool
seven of the new check tests fail (3 FAIL, 4 ERROR).

## 3. The eight Unknowns, per profile

Lines are at `Quantum-L9/l9-conformance@33d16d3` (main; identical bytes at `42dcd69`). At `e273995`/`b9d8153`
the same files sit under `catalog/` with the same line numbers. Owner of every row: **l9-conformance**. A
Foundation change is needed only if l9-conformance rules that route 1b (below) is required.

| Profile | Unknown | File:line | Change | Evidence that resolves it |
| --- | --- | --- | --- | --- |
| core | `U-AS-CORE-2` `class_assignment` | `l9_conformance/catalog/fixture-profile-authoritative-state-core-1.yaml:84-112` | remove from `unresolved:` (`:83`); record the archetype requirements as outside the profile's scope (route 1a), or carry the obligations a Foundation assignment gives (route 1b) | a written l9-conformance ruling citing `semantics/node_archetypes.yaml:92-120` (authoritative-state) and its `semantic-capability@1` parent: those lists name `conformance_classes` but assign no requirement to a class, so no class profile is obliged to carry them |
| core | `U-AS-CORE-3` `product_fixture_sets` | same file `:113-117` | remove, or replace with the product fixture set reference | l9-state `354a177` `product-topology.yaml:477-478` `conformance.fixture_case_refs` (`urn:l9:state:fixtures:OperationConformance:1.0`, `sha256:90e55346…`), resolving via `repository-spec.yaml:98` to `fixtures/conformance/STATE_FIXTURE_CASES.yaml`; plus l9-conformance's ruling that `fixture_case_refs` is the "product-declared fixture set" (open: `repository-spec.yaml:100` marks it `candidate_pending_fixture_ir_admission`) |
| capability | `U-AS-CAPABILITY-2` `class_assignment` | `l9_conformance/catalog/fixture-profile-authoritative-state-capability-1.yaml:85-113` | as core-2 (`unresolved:` at `:84`) | as core-2 |
| capability | `U-AS-CAPABILITY-3` `product_fixture_sets` | same file `:114-118` | as core-3 | as core-3 |
| runtime | `U-AS-RUNTIME-2` `class_assignment` | `l9_conformance/catalog/fixture-profile-authoritative-state-runtime-1.yaml:75-103` | as core-2 (`unresolved:` at `:74`) | as core-2 |
| runtime | `U-AS-RUNTIME-3` `product_fixture_sets` | same file `:104-108` | as core-3 | as core-3 |
| adapter | `U-AS-ADAPTER-2` `class_assignment` | `l9_conformance/catalog/fixture-profile-authoritative-state-adapter-1.yaml:47-75` | as core-2 (`unresolved:` at `:46`) | as core-2 |
| adapter | `U-AS-ADAPTER-3` `product_fixture_sets` | same file `:76-80` | as core-3 | as core-3 |

A reissue changes each body's bytes, so in the same l9-conformance change:

- `l9_conformance/catalog/INDEX.yaml:19,29,39,49`: the four profile `digest:` values;
- `SHA256SUMS:3,5,7,9`: the matching lines (checked by `scripts/check_catalog.py`);
- the profiles are not admitted anywhere yet (`publication.admitted: false` at core `:121`, capability `:122`,
  runtime `:112`, adapter `:84`), so reissuing `@1` does not touch PROJECTION-013. Whether l9-conformance's own
  `immutable_prior_versions: true` requires `@2` is l9-conformance's call; a new id would also change l9-state's
  decided identities (`product-topology.yaml:499-514`).

Stage fields (`status`/`lifecycle_stage: candidate` at lines 3-4 of each body and INDEX `:15-16,25-26,35-36,45-46`)
are not checked by `admit-profiles.py`; moving them to admitted/published belongs after the Foundation decision
(#347 §7).

**No hidden blocker behind the eight.** A synthetic probe (scratch only, not a proposal) removed the `unresolved`
blocks from a copy of the `42dcd69` catalog and recomputed INDEX digests: `check` exits 0 with all four
admissible at `l9_conformance/catalog/...`, and `apply` in a scratch clone cut `v3.55.1` and passed the semantic
validator (`evidence/synthetic-probe-check-unknowns-stripped-42dcd69.json`). The probe digests are not the
reissued digests and must not be used.

## 4. Factory pin alignment (owner: l9-repo-template; read at main `2e4fed7`, read-only)

The factory decides which catalog `profile-admission.yml` reads
(`.github/workflows/profile-admission.yml:94`, `activation.pin.json` `l9_conformance`) and which catalog
activation enforces. With this fix the Foundation tool reads either layout, so the pin no longer blocks
`check`. It must still point at the revision whose bytes are admitted:

| File:line | Today | Needed |
| --- | --- | --- |
| `scripts/birth-runner/activation.pin.json:18` | `l9_conformance.revision` `b9d8153` (legacy layout) | the l9-conformance revision carrying the reissued bodies (packaged layout), and `:19` `release_status` |
| `scripts/birth-runner/birth_conformance.py:53` (used at `:109`, `:158`, `:163`) | `CATALOG_INDEX = "catalog/INDEX.yaml"` at the checkout root only | the two-root rule (`""`, `"l9_conformance/"`), exactly one, paths under the located root; otherwise ACTIVATE fails "catalog unreadable" at any packaged pin |
| `scripts/birth-runner/semantic-compiler.pin.json:5,7` | engine `6fa635d` (0.18.0), whose `product/compiler.py:1563,1707` reads `catalog/INDEX.yaml` only | an engine at or after `c45df60` (0.20.0, carries `_CONFORMANCE_CATALOG_ROOTS`) |
| `scripts/birth-runner/semantic-compiler.pin.json:11,13` | `authority_revision` `95015fc` (v3.47.0) | the engine's own `_CANONICAL_AUTHORITY_REVISION` (`575ed15`, v3.48.0, at `c45df60`); `make pins-check` proves they agree |
| `tests/unit/test_factory_pins.py:223-224`, `tests/integration/test_authority_lock_replay.py:48` | v3.47.0 / `6fa635d` constants | the new pair |

The engine still binds only `authority_status: candidate_not_admitted` profiles (`compiler.py:1565` at
`6fa635d`). Recording admitted profiles in the State closure needs an engine change after admission (#347 §7);
it does not block the Foundation registration.

## 5. What #344's registration subject must become

#344 (held, not modified) appends the four entries with `distribution_path: l9_conformance/catalog/...` and the
current digests, plus a `v3.56.0` record. Applied in a scratch clone on main `55eb7aa` and run through
`.claude/skills/l9-projection-admission/scripts/discover_admission_subject.py`:

- `--base origin/main` (the v3.55.0 candidate tree): `status: pass`; admission subjects
  `source_classes: [conformance_profiles]`; **revisions `[source_classes:conformance_profiles]`**; no required
  dependency, no derived-coordinate change, no unclassified change (`evidence/subject-344-entries-vs-main-55eb7aa.json`).
- A declaration that lists the subject without the revision **fails closure**: "source_classes:conformance_profiles
  redefines an admitted identity without a declared revision" (`evidence/subject-344-declared-without-revision.closure.json`).
  #344's `RELEASE_VALIDATION.md` says no source class is redefined; the discovery disagrees.
- The declared scope that passes is `evidence/subject-344-declared-scope.json`
  (`{"source_classes":["conformance_profiles"],"revisions":["source_classes:conformance_profiles"]}`).
- `--base admitted` resolves to v3.48.0 (`575ed15`, ADR-045), so the cumulative subject also carries every
  v3.49.0–v3.55.0 subject; that is why the release must follow v3.55.0's admission.

So the registration subject, once `check` passes, is:

1. produced by `ops/admit-profiles.py apply --catalog-revision <reissued l9-conformance sha>`, not hand-written:
   four entries whose digests are the **reissued** bytes (the current `123cb658…`, `7f43d1db…`, `657cf994…`,
   `98d37fe9…` in #344 are the refused bodies and cannot be admitted), `distribution_path`
   `l9_conformance/catalog/fixture-profile-authoritative-state-<class>-1.yaml`;
2. declared as source class `conformance_profiles` **with** the revision `source_classes:conformance_profiles`;
3. recorded in the release directory `apply` cuts. `apply` computes patch+1 of the highest directory (`v3.55.1` on
   today's main); #344 says `v3.56.0`. Pick one (#347 Q5); `apply` does not take a version.

#344 in its current form therefore cannot be merged: wrong digests once bodies are reissued, an undeclared
revision, and no passing `check`. Its owner either regenerates it from `apply` or closes it in favour of the
`apply` output.

## 6. Order

1. **Foundation (this PR):** catalog discovery fixed; `check` now reports only the eight Unknowns at any layout.
2. **l9-conformance:** rule on blocker 1 (route 1a, or request 1b) and blocker 2 (is `fixture_case_refs` the
   product fixture set); reissue the four bodies; update INDEX digests and `SHA256SUMS`; `check_catalog.py` green.
3. **l9-repo-template:** move `activation.pin.json:18` to that revision, adopt the two-root catalog rule in
   `birth_conformance.py:53`, move the engine pin to ≥ `c45df60` with its authority revision.
4. **`check` passes:** `ops/admit-profiles.py check --catalog-revision <reissued sha>` exits 0 with four
   admissible coordinates (dispatch `profile-admission.yml` with `dry_run: true` for l9-state, or run locally).
5. **Foundation registration:** `apply` produces the ledger entries and successor record; declare the subject of §5;
   owner AUTHORIZE/ADMIT on that exact subject. #344 is regenerated or superseded here.
6. **Release cut**, serialized: only after v3.55.0 (#345, #349) is admitted, as the next release in order.
7. **Downstream** (#347 §7): l9-state sets `conformance.profile_refs`; compiler recompiles State and re-grades G8.

Route 1b (a Foundation class assignment for archetype requirements, in `semantics/node_archetypes.yaml` or
`semantics/conformance_model.yaml`) is new meaning with its own subject and ADR. It is not proposed here; it
enters step 2 only if l9-conformance rules 1a unfaithful.

## 7. Unknowns

- Whether `fixture_case_refs` satisfies "product-declared fixture set references with digests" (l9-conformance; the
  set is itself `candidate_pending_fixture_ir_admission` in l9-state).
- Whether route 1a is faithful (l9-conformance).
- Whether a reissue keeps `@1` or needs `@2` under l9-conformance's own immutability rule.
- Release number (`v3.55.1` vs `v3.56.0`) and whether the stale `distribution_path` of the admitted
  `l9.fixture-profile/core@1` (`semantics/projection_profiles.yaml:113`, `catalog/...`, which does not exist at
  packaged revisions) is corrected in the same subject (#347 Q5, Q6).

## Authority

Evidence and a plan for owner decisions. It grants no admission, publication, merge or execution authority and
changes no canonical source.
