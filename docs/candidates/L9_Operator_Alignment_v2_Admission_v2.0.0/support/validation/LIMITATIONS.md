# Validation scope and still-open gates

**Passed locally** (`support/tools/validate_v2.py`, output in `local_admission_validation.json`):

- Six subject files sealed by `OPERATOR_RELEASE_MANIFEST.json`, with the `subject_digest` method v1 uses.
- Doctrine byte-identical to the admitted v1 Doctrine.
- Every v1 Intent `content` entry and `relationship_to_strategy` preserved.
- No v1 selector or coding-agent obligation dropped.
- All privileged selectors allowlisted and resolvable.
- Why selected into no view.
- `coding_agent` restricted to delegated obligations, with source quotations and digests verified.
- Every activation-contract guard true.
- The source contract is proposed, operator-scoped and never globally registered.
- `ADMISSION.md` v1 text preserved byte-for-byte.
- Previews re-render byte-identical.
- Eight negative controls fail closed.

Mutation probes confirm that the validator fails on each of the following:
- a Why selector;
- a changed Doctrine byte;
- an unresolved `meta_planner` binding.

**Not established:**

- The owner's exact-subject decision. The README decision block is empty until the owner fills it.
- Adoption into `strategy/`.
- Global semantic admission. None is requested.
- A Semantic Compiler-produced role view. `l9.compiler/operator-source@2` is a proposal; the current producer proves source bytes only.
- Host ACL and credential isolation.
- Any executed behavioral scenario: 18 v2 cases and the 55 v1 cases, all specified, none executed.
- The CW-01 CTO qualification.

**Host revision:**
- `consumer_bindings.authority_snapshot.host_main_sha` still names the Cursor-Governance main observed by the pack, `6067eef5`.
- The `meta_planner.host_mode_basis.revision` pins the unmerged mode commit `8a11a122`.
- Both are resolved to the merge commit of the Cursor-Governance mode pull request before the owner's decision. That re-seals the manifest and changes the `subject_digest`.

**Known reconciliation gap, carried unchanged from the pack:**
- The `coding_agent` view still lists `l9.projection/contracts-conformance@1`; Cursor-Governance binds `@2`.
- The pack declined to migrate that view in its CTO-first scope, and this candidate does not either. The `coding_agent` binding stays `BLOCKED_PRIVACY`.

**Private material:**
- The pack's `sources/conversation.jsonl` and `capture.yaml` are not copied here.
- They stay in private `Quantum-L9/l9-wip` #45, referenced by sha256 in `support/evidence/source-revision-map.json`.
- Repository visibility is not role-scoped access.
