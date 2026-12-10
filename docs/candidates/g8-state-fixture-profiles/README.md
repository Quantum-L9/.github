# G8 candidate: admission of the four authoritative-state fixture profiles

Status: **candidate, not registered, not admitted.** Baseline `Quantum-L9/.github@d5e38fd` (main; v3.55.0 is the
open ADDITIVE SUCCESSOR CANDIDATE). Nothing under `semantics/` or `docs/semantic-foundation/` is changed by this
pack. It prepares the Foundation side of obligation G8 for an owner decision and stops there.

## 1. The obligation

Realization-fidelity W4 gap **G8** (`Quantum-L9/l9-semantic-compiler-engine@2a8fc06`,
`docs/evidence/realization-fidelity-w4/STATE/STATE-354a177-realization.md:104`): l9-state declares no fixture
profile (`unk.fixture-profile`, kind `fixture_profile_absent`), closure `profile_refs` is empty, and the four
admission candidates in `closure/birth-requirements.json` are unclaimed (`bound_in_profile_refs: false`). That caps
the State evidence grade at `candidate_authority_rehearsal`. Routed to l9-state as Quantum-L9/l9-state#6 (open, no
comments).

l9-state cannot close it alone. Its topology refuses to pre-bind
(`product-topology.yaml` `unknowns.non_material[STATE_CONFORMANCE_PROFILE].binding`: "conformance.profile_refs
stays empty until CONFORMANCE admits these profiles"). A born node's conformance runs only against profiles listed
in `semantics/projection_profiles.yaml#source_classes.conformance_profiles.admitted_profiles`
(`ops/admit-profiles.py:3-5`, `.github/workflows/profile-admission.yml:5-7`). That ledger entry is the Foundation
decision this pack prepares.

## 2. The four profiles

All four exist, byte-identical, in two places:

- `Quantum-L9/l9-conformance@e273995628b5b93f0756806087860e42693deca9` (PR #5, merged as `a0881ef`) at `catalog/`;
- `Quantum-L9/l9-conformance@42dcd69a109ad1d5ad44605fb225cff70a13f74c` (main today) at `l9_conformance/catalog/`
  (moved by the L1 packaging commit `af00129`, PR #8).

They are also vendored as an evidence specimen in the compiler (`tests/specimens/l9-conformance-e273995/`).

| Class | Profile id | Catalog file (e273995 path) | sha256 | Member fixture (digest) | Laws |
| --- | --- | --- | --- | --- | --- |
| core | `l9.fixture-profile/authoritative-state-core@1` | `catalog/fixture-profile-authoritative-state-core-1.yaml` | `123cb658a964dab8a102d7354fd8d45ed433b1b1889db17440249da90cdc99cc` | `l9.fixture/authoritative-state-requires-core@1` (`74c55c9b…`) | 10: REV-001, IDEMP-001, OUTCOME-001, OUTCOME-003, LIFECYCLE-001, DOMAIN-001, AMBIGUITY-001, BIRTH-001, SCHEMA-001, TENANT-001 |
| capability | `l9.fixture-profile/authoritative-state-capability@1` | `catalog/fixture-profile-authoritative-state-capability-1.yaml` | `7f43d1dbedd981dfaa078b058e6d5a750c02b35033c62d8520380ebe2febbed9` | `l9.fixture/authoritative-state-requires-capability@1` (`03e4395430…`) | 10: OUTCOME-002, PROBLEM-001, RETRY-001, RETRY-002, CLAIM-001, FENCE-001, RESTORE-001, CURSOR-001, EVENT-001, ERASE-001 |
| runtime | `l9.fixture-profile/authoritative-state-runtime@1` | `catalog/fixture-profile-authoritative-state-runtime-1.yaml` | `657cf994749970ea8a2b76e36429576ee5b94c01373c7f37a923da589fd70ce9` | `l9.fixture/authoritative-state-requires-runtime@1` (`3c555ff0…`) | 8: READ-001, BUDGET-002, RETENTION-001, EVENT-OPT-001, ATOMIC-001, JOURNAL-001, RECOVERY-001, RETENTION-002 |
| adapter | `l9.fixture-profile/authoritative-state-adapter@1` | `catalog/fixture-profile-authoritative-state-adapter-1.yaml` | `98d37fe95079b6c7001da3ac51ef5b137fd213d07878d5c24af1eb7aff761785` | `l9.fixture/authoritative-state-requires-adapter@1` (`42b9c7ff…`) | 3: GATE-001, BUDGET-001, PROVIDER-001 |

Catalog `INDEX.yaml` sha256 `24b6bc8c86cbe34891155b7cbed426f44666ceccdfe0ea3cc7f0cda8f90e0d44` at both revisions.
Every profile is `status: candidate`, `lifecycle_stage: candidate`, `publication.admitted: false`, scope
`{product_kind: node, archetype_ref: l9.node-archetype/authoritative-state@1}`.

**Identities.** Decided by the operator on 2026-11-12 ("one fixture profile per node class; CONFORMANCE owns their
content"), recorded in l9-state `product-topology.yaml:506-512` and derived by the compiler into
`admission_candidates[].profile_ref` (`src/l9_semantic_compiler/passes/birth_requirements.py:105-133`).

**Content source.** Obligations are State laws from the product's own fixture IR `law_index`
(`l9-state/fixtures/conformance/STATE_FIXTURE_CASES.yaml`, sha256 `90e55346…`, equal to l9-state's declared
`conformance.fixture_case_refs[0]` digest at `354a177`). The class of each law is set by the l9-conformance
classification rule (`catalog/INDEX.yaml#authoritative_state_classification`) and the CTO ruling of 2026-11-15
(campaign L9-NODE-PIPELINE-01 lane O) for ten laws. Checked here: the four profiles cover the 31 laws of that
`law_index` exactly once each, with no extra and no missing law.

**This pack proposes no profile definition.** The bodies are owned by l9-conformance
(`semantics/conformance_model.yaml:16-22`, `semantics/lifecycle.yaml:152-153`). The Foundation subject is the
ledger coordinate only.

## 3. Registration surface

There is one: `semantics/projection_profiles.yaml#source_classes.conformance_profiles.admitted_profiles`. The
precedent is v3.16.0, which admitted `l9.fixture-profile/core@1` there
(`docs/semantic-foundation/v3.16.0/MANIFEST.md:71`). Each entry has exactly these keys
(`ops/admit-profiles.py` `_entry_yaml`): `id`, `conformance_class`, `distribution_repository`,
`distribution_path`, `digest`.

The sanctioned producer is `ops/admit-profiles.py` (`check` then `apply`), dispatched by
`.github/workflows/profile-admission.yml` at birth or run by hand. `apply` refuses unless `check` passes, appends the
entries, cuts the successor release record (README, MANIFEST, RELEASE_VALIDATION, HASHES.sha256) and runs
`scripts/validate-semantics.py`. It decides nothing. Admission is the owner's decision on that exact subject, and the
merge carries it.

Proposed entries, **conditional on §5 blockers 1 and 2 being resolved**. `distribution_path` depends on the catalog
revision chosen (open question Q3):

```yaml
      - id: l9.fixture-profile/authoritative-state-core@1
        conformance_class: core
        distribution_repository: Quantum-L9/l9-conformance
        distribution_path: catalog/fixture-profile-authoritative-state-core-1.yaml
        digest: sha256:123cb658a964dab8a102d7354fd8d45ed433b1b1889db17440249da90cdc99cc
      - id: l9.fixture-profile/authoritative-state-capability@1
        conformance_class: capability
        distribution_repository: Quantum-L9/l9-conformance
        distribution_path: catalog/fixture-profile-authoritative-state-capability-1.yaml
        digest: sha256:7f43d1dbedd981dfaa078b058e6d5a750c02b35033c62d8520380ebe2febbed9
      - id: l9.fixture-profile/authoritative-state-runtime@1
        conformance_class: runtime
        distribution_repository: Quantum-L9/l9-conformance
        distribution_path: catalog/fixture-profile-authoritative-state-runtime-1.yaml
        digest: sha256:657cf994749970ea8a2b76e36429576ee5b94c01373c7f37a923da589fd70ce9
      - id: l9.fixture-profile/authoritative-state-adapter@1
        conformance_class: adapter
        distribution_repository: Quantum-L9/l9-conformance
        distribution_path: catalog/fixture-profile-authoritative-state-adapter-1.yaml
        digest: sha256:98d37fe95079b6c7001da3ac51ef5b137fd213d07878d5c24af1eb7aff761785
```

The digests will change if l9-conformance reissues the bodies to clear the `unresolved` entries (§5). In that case,
use the reissued digests and do not use these.

## 4. Files a later release would change

| Path | Change |
| --- | --- |
| `semantics/projection_profiles.yaml` | Append the four `admitted_profiles` entries. This is the only semantic file G8 requires. |
| `docs/semantic-foundation/<next>/README.md`, `MANIFEST.md`, `RELEASE_VALIDATION.md`, `HASHES.sha256` | New successor record, as generated by `ops/admit-profiles.py apply`. |

No new invariant, vocabulary term, contract, schema, source class or ADR is needed. `<next>` must follow the
admission of v3.55.0. `apply` computes patch+1 of the highest directory (`v3.55.1` today). Whether to accept that or
cut `v3.56.0` is open question Q5.

A semantic change outside that table happens only if the owner resolves blocker 1 in .github (option 1b below), by
assigning archetype requirements to conformance classes in `semantics/node_archetypes.yaml` or
`semantics/conformance_model.yaml`. That would be new meaning with its own subject. It is not proposed here.

## 5. Closure and dependencies: current verdict REFUSED

`ops/admit-profiles.py check` was run at baseline `d5e38fd` against the compiler's recorded
`closure/birth-requirements.json` (State `354a177`, compiler 0.18.0) and the catalog at `e273995`. Result: exit 1,
`status: refused`, `admissible: []`, 8 gaps, all `underspecified`
(`evidence/admit-profiles-check-e273995.json`). Every other check (identity, catalog, digest, shape, membership,
immutable) passes for all four profiles. Each profile carries two `unresolved` entries:

**Blocker 1: `U-AS-<CLASS>-2`, kind `class_assignment`.** The archetype requirements of
`l9.node-archetype/authoritative-state@1`, including those inherited from `semantic-capability@1`, are not assigned to
any conformance class "by governing semantics". These are 4 patterns, 3 semantic surfaces, 4 runtime surfaces, 3
guarantees and 5 forbidden. The text is accurate: `semantics/node_archetypes.yaml` lists `conformance_classes` per
archetype but maps no requirement to a class, and `conformance_model.yaml` has no such mapping either. The entry
carries no `resolution_requires`. Two disjoint routes:

- 1a (l9-conformance): reissue the bodies so that these requirements are recorded as outside the profile's scope
  rather than as an `unresolved` Unknown. Whether that is faithful is l9-conformance's call.
- 1b (.github): give the Foundation a class assignment for archetype requirements. That is new semantics and goes
  beyond G8; it is named only so the owner can rule it out or in.

**Blocker 2: `U-AS-<CLASS>-3`, kind `product_fixture_sets`.** The entry says "No product-declared fixture set ... is
known to l9-conformance (State topology profile_refs is empty per coordinator; not independently read)". It requires
"product-declared fixture set references with digests". The record has gone stale. l9-state at `354a177` declares
`conformance.fixture_case_refs: [{ref: urn:l9:state:fixtures:OperationConformance:1.0, digest: sha256:90e55346…}]`,
which resolves through `repository-spec.yaml:96-98` to `fixtures/conformance/STATE_FIXTURE_CASES.yaml`, and the digest
was verified here. It is the same digest the profiles cite as their `law_index` source. Whether
`fixture_case_refs` satisfies "product-declared fixture set" is for l9-conformance to decide.
`product_topology.schema.yaml:524` says fixture case refs "are not fixture profiles", which does not settle it either
way.

**Dependency 3: catalog layout drift.** `ops/admit-profiles.py` (`CATALOG_INDEX = "catalog/INDEX.yaml"`) and the
compiler (`product/compiler.py:1722`, `_CONFORMANCE_PROFILE_CATALOG = "catalog/INDEX.yaml"`) both read the catalog at
the repository root. At l9-conformance main `42dcd69` the catalog lives at `l9_conformance/catalog/`. The same check
at that revision exits 2 (UNRESOLVED: `catalog/INDEX.yaml unreadable`;
`evidence/admit-profiles-check-42dcd69.stderr.txt`). INDEX `path:` values still read `catalog/...`. The existing
admitted entry for `core@1` has `distribution_path: catalog/fixture-profile-core-1.yaml`, and no file sits at that
path on l9-conformance main now (the bytes are unchanged at the moved path). The factory pin
(`l9-repo-template/scripts/birth-runner/activation.pin.json` `l9_conformance`) is UNKNOWN: that repository was not
readable from this session.

**Dependency 4 (does not block admission, does cap the grade).** G3: `state.create.transport_idempotency_key_must_match_operation`
is unresolved (`urn:l9:state:unknown:FixtureContextTransportIdempotencyKey`). That leaves the witnesses of
STATE-IDEMP-001 (core), STATE-PROBLEM-001 (capability) and STATE-GATE-001 (adapter) unresolved. The profile
obligations exist either way. G3 is a separate `.github` fixture-IR item.

## 6. Witnesses and negative controls

Positive (all required before an owner decision):

1. `ops/admit-profiles.py check` exits 0 with all four in `admissible`, against the chosen catalog revision and a
   fresh `birth-closure` of l9-state. This is the subject closure.
2. `ops/admit-profiles.py apply` produces exactly the §4 paths, and `scripts/validate-semantics.py` passes on that
   tree (SC-008 on the new release).
3. Each ledger digest equals the sha256 of the raw catalog bytes, and each INDEX `membership[].digest` equals the
   member fixture file. Verified here for `e273995` and `42dcd69`.
4. The law partition holds: the union of `obligations[].law_ref` across the four profiles equals the State
   `law_index` (31), with each law in exactly one profile. Verified here.

Negative controls already in the tree (`ops/test-admit-profiles.py`), which must stay green:
`test_every_unresolved_entry_is_reported_as_underspecified`, `test_undeclared_unknown_and_tampered_profiles_are_gaps`,
`test_empty_membership_is_a_gap`, `test_an_admitted_profile_at_another_digest_is_never_rewritten` (PROJECTION-013),
`test_apply_refuses_an_underspecified_profile_and_writes_nothing`, `test_catalog_index_path_cannot_escape_the_catalog`.
These tests already use the authoritative-state archetype as their scope. In `ops/fixtures/fixture-conformance-ir/negative/`:
`c13_absent_profile_without_typed_unknown`, `c14_absent_profile_claimed_by_profile_hint`,
`c15_declared_profile_without_refs`.

Live negative: the current catalog. Its refusal (8 `underspecified` gaps) is the control that shows the gate does not
pass an underspecified profile. Re-run it after any reissue.

## 7. Downstream consumer obligations (after admission, in this order)

| Owner | Obligation |
| --- | --- |
| l9-conformance | Resolve blockers 1 and 2 by reissuing the bodies or by recording a ruling. Move each profile to `admitted`/`published` in INDEX and body (`lifecycle.yaml` `fixture_profile` stages). Fix or document the `catalog/` vs `l9_conformance/catalog/` coordinate (dependency 3). |
| Quantum-L9/.github | Run `check`/`apply`, then the owner decision and merge of the successor release. |
| l9-state | Set `conformance.profile_refs` to the four ids and close the `STATE_CONFORMANCE_PROFILE` unknown. Move `semantics.lock.yaml` to the admitting release. Close l9-state#6 with that evidence. |
| l9-semantic-compiler-engine | Recompile State. Expected: four `bound_in_profile_refs: true`; `conformance-ir.json` `fixture_profile.status: declared` with four refs and no `unk.fixture-profile`. The profile binding at `product/compiler.py:1718-1724` accepts only `authority_status: candidate_not_admitted` and reads `catalog/INDEX.yaml`, so recording an admitted profile and reading the moved catalog both need a compiler change. Bump the authority lock's `projection_profiles.yaml` to the admitting revision, then re-grade G8. |
| l9-repo-template | Pin `activation.pin.json` `l9_conformance` to the catalog revision the ledger cites (UNKNOWN today). |

## 8. Open owner questions

| # | Question | Who decides |
| --- | --- | --- |
| Q1 | The source splits ownership: `conformance_model.yaml:16-22` gives l9-conformance `fixture_admission` and `profile_resolution`, and the ledger comment says it "does not admit fixtures". The `admitted_profiles` ledger, and therefore activation, is .github's (`admit-profiles.py`: "Admission is the owner's decision"). Is G8's Foundation decision exactly the ledger entry, with body admission at l9-conformance? | .github owner |
| Q2 | Blocker 1: route 1a (l9-conformance scopes the archetype requirements out) or route 1b (.github assigns archetype requirements to classes, which is new semantics)? | .github owner with l9-conformance |
| Q3 | Which catalog revision is admitted: `e273995` (root `catalog/`, which the tool reads) or a later one at `l9_conformance/catalog/`? The ledger entry carries no revision, only a path and digest, so the path must resolve at the pinned revision. | l9-conformance (catalog layout); .github (ledger coordinate form) |
| Q4 | Blocker 2: does l9-state's digest-bound `fixture_case_refs` satisfy "product-declared fixture set references with digests"? | l9-conformance |
| Q5 | Next release number after v3.55.0 is admitted: the tool's `v3.55.1`, or `v3.56.0`? | .github owner |
| Q6 | Is the stale `distribution_path` of the admitted `l9.fixture-profile/core@1` (dependency 3) in G8 scope or a separate item? Changing an admitted coordinate needs its own subject. | .github owner |

## Authority

This pack is evidence for an owner decision. It grants no admission, publication, merge or execution authority, and it
changes no canonical source.
