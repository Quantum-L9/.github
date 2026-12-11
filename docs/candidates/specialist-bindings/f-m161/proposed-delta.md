# F-M161 option 1 — proposed semantics delta (OWNER-RESERVED, not applied)

Applies only on an explicit owner decision to change the admitted technology id. Not applied in
this PR. Against main `1755685`.

## `semantics/technology_capabilities.yaml`

```diff
-  - id: gate-sdk
+  - id: gate-sdk-transport
     class: transport
     provides:
       - gate_routed_transport
```

The technology catalog has no successor or alias field (`global_rules` lines 11-18), so the id
changes in place in a new release, and the change is declared as a revision of
`l9.source/technology-capabilities@1` in that release's admission subject.

## `semantics/binding_catalog.yaml` (consumer that follows)

```diff
   target:
     technology: python
-    transport_technology: gate-sdk
+    transport_technology: gate-sdk-transport
     semantic_profile: gate_node_shell
```

`l9.binding/python-gate-node@1` is admitted: an in-place edit redefines it. The owner decides
between a declared revision and a `python-gate-node@2` successor.

## `scripts/validate-semantics.py`

No change is required. The repository pins (`6039`, `7168`, `7353`) name the repository
`gate-sdk` and stay. The negative case at line 20727 ("binding gains gate transport") mutates a
binding to `transport_technology="gate-sdk"` and is still rejected after the rename.

## What moves

- Digests: `stage-architecture@1`, `stage-provider-bindings@1`, `stage-provider-bindings@2`,
  `repository-operations-compiler@1`, `architecture-intelligence@1` select technology ids. Their
  artifacts are recomputed and their consumers rebound.
- ADR-026 (candidate text, not admitted) names `gate-sdk` as a technology. It is amended before
  any admission of v3.29.0's content.
- `repository_registry.yaml` is unchanged.

## Evidence (scratch clone of main `1755685` with exactly the two edits above, commit `d2a548b`)

- `check_admission_closure.downstream()` on `architecture-intelligence@1` and its composition,
  compiler `00310d56`: **pass**, 24 projections and 1 composition verified independently, every
  negative control rejected, two runs byte-identical. At main the same composition fails
  `AMBIGUOUS_SEMANTICS`.
- `scripts/validate-semantics.py`: every rule passes except SC-008 for
  `technology_capabilities.yaml` and `binding_catalog.yaml` (the v3.55.0 HASHES rows), which
  only a new release record clears.
