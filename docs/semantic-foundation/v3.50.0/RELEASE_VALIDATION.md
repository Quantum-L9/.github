# Release Validation v3.50.0
Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).
## Closure
- **Subject** (against the v3.49.0 candidate tree, `ad53cb103c906ef8ded011aeb19f0376c220698c`): canonical sources `l9.source/ir-catalog@1` and the binding catalog (declared revisions); schema `implementation_ir_v2.schema.yaml` (new); binding `l9.binding/python-dependency-package@1`.
- **Validator**: every rule passes, including RC-040 (16 negative contract cases rejected; 11 selection witnesses over the byte-exact W2 relay, plus a check that `installable_artifact` does not resolve without the pyproject ecosystem rule); SC-008 proves this release record: **124** canonical sources, **44** ADRs, and a hash inventory of every canonical source, every ADR plus the index, and this release's Markdown.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1 (selection): the binding's `selection` block reads only declared paths and admitted catalogs; no realization evidence is demanded. Witnesses (RC-040), each a mutation of the W2 relay:
  - as relayed: `unknown`, `python_ecosystem_unresolved`, owner `Quantum-L9/l9-cognitive-runtime-next`;
  - plus `technology.language_constraints: [technology_capabilities.yaml#technologies[python]]`: `selected`; the public surface `mission_demand` lowers exactly; `installable_artifact` resolves to `l9.binding/repository-operations-pyproject@1`;
  - plus `build.target_binding_refs: [l9.binding/python-dependency-package@1]`: `selected`;
  - non-Python dependency (a language constraint naming another technology): `incompatible_until_resolved`. Another implementation target binding gives the same result;
  - Gate actions declared: `refused`;
  - the hosted-Memory exception declared: `not_selected`, with `installable_artifact` and `public_programmatic_contract` still unresolved;
  - unresolved public API (a surface missing `contract_ref`, or carrying an undeclared `implementation_ref`): `selected`, but the surface is an unresolved realization and nothing is lowered. No public surface declared: `public_programmatic_contract` unresolved;
  - kind `node`: `refused`.
- Phase 2 (compilation contract): RC-040.
- Phase 3 (independent verification): **NOT RUN.** no realization witness; realization blocked on W2-G (Cog rehearsal). Master ruling: this candidate is remediated and audited at the declaration level only; W2-G is in the operator owner packet. Phase 3 needs a candidate-only compiler run emitting implementation-ir v2 for the Cog witness and verifying exact preservation.
- Phase 4 (acceptance): not claimed. No operational realization is claimed: selection is not realization (binding rule `selection_is_not_realization_and_no_operational_realization_is_claimed_before_independent_conformance`).
## Does implementation-ir@2 fully determine its field set and the mapping from ProductTopology?
- (a) Field set: v2 is v1 (byte-pinned and recomputed by RC-040) plus `interfaces.public_programmatic_surfaces` with items `{id, capability_ref, contract_ref}`. Structure alone did not fully determine it. The repository's structural interpreter treats objects as open, so an extra key such as an invented `implementation_ref` would have passed. The new key-set rule closes this for public surfaces, with the RC-040 witness "undeclared key". The v1 objects are unchanged and are not reopened here.
- (b) Mapping: `ProductTopology.interfaces.public_programmatic_surfaces` → ProductManifest `interfaces` (rule `manifest_interfaces_and_effects_preserve_the_source_topology_declarations_exactly`) → implementation-ir v2 (preserved entry for entry, in order, present exactly when declared). The mapping is the identity, and it is determined for well-formed entries. The remaining gap is that the topology's `interface_entry_list` has no item shape. Per the Foundation CTO ruling it is not tightened in this PR; a malformed entry is an unresolved realization at lowering (witnesses "contract_ref missing" and "undeclared key"). Owner of a topology successor: Quantum-L9/.github.
## Finding (phase 2/4), carried from #307
Admitted `implementation-ir@1` (and therefore @2) requires `provenance.repository_spec_digest` and `workflow_spec_digest`, digests of schemas this repository has not admitted: a declaration accepted as authority. Owner: Quantum-L9/.github (#307).
## Release integrity
`HASHES.sha256` was generated with the v3.21.0 procedure: `sha256sum` with `./` paths, sorted with `LC_ALL=C sort -k2`. Prior release directories are byte-identical.
## Admission state
Not admitted. Depends on v3.49.0.
