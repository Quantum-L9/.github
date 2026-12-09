<!-- L9_META
schema: 1
parent: l9-projection-admission
layer: reference
role: subject-closure-contract
version: 1.0.0
status: active
-->

# Subject discovery and closure

A release admits its whole approved `semantics/` tree, so its subject must name everything that changed. `scripts/discover_admission_subject.py` computes that change instead of trusting a hand-written list. It is deterministic and read-only.

## The admitted base

`--base admitted` is the default. It selects the highest release on main whose admission evidence verifies (`references/admission-lifecycle.md`). A status line alone does not select the base.

The base is that release's **verified approved semantic subject**, not its admission commit. A release admits the `semantics/` tree its ADR approves. When a later candidate merged to main before the admission record did, the admission commit's `semantics/` also carries that candidate's unadmitted meaning; measured from there, its identities would look admitted and drop out of the next subject. v3.48.0 is the first case: ADR-045 approves tree `13fc1cf…`, the `semantics/` of `6205548…`, while the admission commit `575ed15…` already carries the v3.49.0 candidate. The base tree reads `semantics/` from the approved subject commit and everything else from the admission commit, resolved by the verifier's own resolver (`verify_admission_evidence._predecessor_subject`), so discovery, the closure gate and the verifier measure from the same state. The report names `admitted_base.subject_commit` and `admitted_base.admitted_semantics_tree`, and `base_semantics` is the commit whose `semantics/` the base census read. If the approved subject does not resolve (no approved tree bound, no commit carrying it, a later `semantics/` change no successor accounts for, or an inventory that fails there), the result is `UNRESOLVED`; the admission commit is never measured from in its place.

If no release verifies, the base is empty and every identity is new. Any exact ref may be given with `--base <ref>`. The candidate is the working tree, or `--candidate <ref>`. The report names both resolved commits.

`--admitted-base <version>` (in this script and in `check_admission_closure.py`) measures from a release that main admitted but whose decision record the current verifier rejects, for instance one recorded before the verifier required a field. Without it the default skips that release, measures from an older one, and pulls that release's own admitted identities into the new subject. The option is bounded and waives nothing:

- the release must be `ADMITTED` on main, by a commit that flips it;
- it must not be older than the base the default verifies;
- every gap the verifier finds stays in the report as `admitted_base.verification_gaps`.
- its approved semantic subject must resolve, exactly as for the default; otherwise `UNRESOLVED`.

v3.34.0 is the first case: ADR-031 has no target-class row.

## Identity census (per tree)

| Kind | Identity | Record compared |
| --- | --- | --- |
| `invariants` | `invariants.yaml#invariants[].id` | the entry |
| `vocabulary_terms` | `vocabulary.yaml#terms.<key>` | the entry |
| `contracts` | `contracts.yaml#contracts[].id` | the entry |
| `canonical_sources` | `canonical_sources.yaml#sources[].id` | the registry entry, plus the file's *residual* content |
| `source_classes` | `projection_profiles.yaml#source_classes.<name>` | the declaration |
| `projection_profiles` | `projection_profiles.yaml#projection_profiles[].id` | the profile |
| `composition_profiles` | `composition_profiles.yaml#profiles[].id` | the profile |
| `schemas` | each file in `generic_compiler_manifest.yaml#requires.artifact_schemas` | its bytes |
| `compiler_artifacts` | the `artifact_id` declared by `generic_compiler_manifest.yaml` itself and by each file in its `requires.compiler_catalogs` and `requires.contracts` (a file the source registry holds stays a canonical source) | the document without the collections it hosts: `composition_profiles.yaml#profiles`, and the manifest's four registration lists (`semantic_catalogs`, `artifact_schemas`, `compiler_catalogs`, `contracts`) |

Registering an identity in the manifest's lists therefore never redefines the manifest; a change to anything else in it (`capabilities`, `does_not_own`, `requires.canonical_sources`, ...) does.

A source's **residual content** is its YAML with two parts removed: every derivation *coordinate* (a key ending in `sha256`, `digest` or `_count` under a `derivation` block), and the collections it hosts as identities of their own kind. Those collections are `invariants`, `terms`, `contracts`, and `source_classes` plus `projection_profiles`.

As a result, adding an invariant makes the invariant a subject, not `invariants.yaml` as well. A digest-cascade update is a derived coordinate, not a change of meaning. Governing text inside a `derivation` block, such as `rule`, stays part of the source's meaning, so rewriting it makes the source a subject. Every ledger is parsed with duplicate mapping keys refused; a repeated key is UNRESOLVED, never silently collapsed.

## Discovery report (`l9.projection-admission-subject-closure/v1`)

| Field | Meaning |
| --- | --- |
| `base`, `candidate` | Exact commits, or `null` / `WORKTREE` |
| `identities.<kind>` | `new`, `changed` and `removed` lists, and an `unchanged` count |
| `admission_subjects.<kind>` | `new` + `changed`: what the owner decision must cover |
| `revisions` | Changed identities whose meaning is redefined, as `<kind>:<id>` (see below) |
| `superseded` | New profiles, and new compiler artifacts, declaring `successor_of` |
| `required_dependencies[]` | `{subject, dependency, state}`. `state` is `admitted` (present at the base and not a subject), `subject` or `missing`. |
| `changed_derived_coordinates[]` | `{file, path}` of each derivation coordinate leaf whose value changed |
| `unclassified_changes[]` | Changed `semantics/` files that no kind accounts for, such as a compiler file the manifest does not register or the non-identity part of a registry host. This skill cannot admit them. |
| `status`, `gaps` | `fail` on a census ambiguity, a removed identity, an admitted profile edited in place, a missing dependency or an unclassified change |

### Dependency graph

| Subject kind | Depends on |
| --- | --- |
| contract | every `source_invariants` entry |
| vocabulary term | `subtype_of` term; the source registered at `detailed_model` |
| source class | the source registered at `canonical_artifact` |
| projection profile | each selected source class; the schema declaring its `output.schema`; its `successor_of` profile |
| composition profile | the projection profile it composes; its output schema |
| payload schema | the profile(s) in its `governed_by` |
| projection profile using the `l9.selector/v2` reference_closure selector | the compiler artifact `selector_model_v2.yaml` declares |
| compiler artifact | its `successor_of` artifact; every `*.yaml` its `inputs` names, as a compiler artifact or canonical source (`canonical_sources.yaml`, the registry, is not an identity) |

### Revisions

A changed identity of these kinds redefines admitted meaning: invariant, vocabulary term, contract, source class, payload schema, compiler artifact, and canonical source when its *registry entry* changes. The subject must declare each one in `revisions`, or the change is a silent reinterpretation.

A change to a model ledger's residual content is a subject but needs no revision entry. Its items are reviewed as subjects, and the approved tree binds its bytes. Profiles are never revisions: an admitted profile version is immutable (PROJECTION-013), so a change needs `@N+1`.

## Subject schema (`l9.projection-admission-subject/v1`)

```json
{
  "schema": "l9.projection-admission-subject/v1",
  "description": "optional",
  "invariants": [], "vocabulary_terms": [], "contracts": [], "canonical_sources": [],
  "source_classes": [], "projection_profiles": [], "composition_profiles": [],
  "schemas": ["<bare filename under semantics/>"],
  "compiler_artifacts": ["<artifact_id the file declares>"],
  "revisions": ["<kind>:<id>, also listed under that kind"]
}
```

Unknown keys, repeated items and an empty subject are UNRESOLVED. `--write-subject` emits exactly the discovered subjects and revisions.

## Scope rules (`--declared`, and the checker's `scope` stage)

A declared subject passes closure only when all of these hold:

1. Every discovered admission subject is declared. Otherwise the result is `scope closure: <kind>:<id> … omitted`.
2. Every discovered revision is declared, and every declared revision is a real change. Otherwise the result is `semantic ownership: …`.
3. Every dependency of a declared item is admitted at the base and unchanged, or is itself declared. Otherwise the result is `semantic closure: … neither admitted at the base nor in the subject`.
4. The discovery itself passes.

Declaring an already-admitted dependency is allowed. It is reported under `declared_already_admitted`. `check_admission_closure.py` applies these rules only while the subject is not yet admitted. Once a subject is ADMITTED, later unrelated changes on main do not demote it.
