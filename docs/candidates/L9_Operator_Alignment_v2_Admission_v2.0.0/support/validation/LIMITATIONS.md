# Validation scope and still-open gates

**Passed locally** (`support/tools/validate_v2.py`, output in `local_admission_validation.json`):

- Six subject files sealed by `OPERATOR_RELEASE_MANIFEST.json`, with the `subject_digest` method v1 uses.
- The admitted `l9.compiler/operator-source@1` contract preserved byte-exact (v1 evidence copy, manifest `retained_predecessor_contract`, and live `strategy/` when checked out in this repository); `@2` sits at `strategy/operator_source_contract_v2.yaml` and never at the `@1` path.
- Doctrine byte-identical to the admitted v1 Doctrine.
- Every v1 Intent section marked `retain_exact_predecessor_meaning` preserved, including `/authority`, every `content` entry and `relationship_to_strategy`.
- No v1 selector or coding-agent obligation dropped.
- All privileged selectors allowlisted and resolvable, and every allowlist entry itself a plain, resolvable pointer (no empty, `.` or `..` segment; never Why or unadopted values).
- Every declared non-grant flag present and literally true. The validator pins the full boolean inventory of `view_rules` (15), profile `semantic_authority` (4), `runtime_boundary` (9), `visibility` (3) and `selection_policy` (10), proves it covers every v1 flag, and refuses an undeclared boolean in those blocks. A drop and a flip of each pinned flag is run as a mutant and must be refused (`flag_mutation_controls` in the report: 130 mutants, none accepted).
- Every `git_blob` in the pack's `review/source-coordinates.json` is a full 40-hex id or carries an erratum in `support/evidence/source-revision-map.json` (`pack_coordinate_errata`). Every Quantum-L9/.github coordinate resolves with `git rev-parse` in the live checkout to the recorded blob; an unresolvable one fails. Without a Quantum-L9/.github checkout the live check is reported `NOT_EXECUTED` and the validator exits 1. One pack coordinate is wrong: `/sources/22` (Cursor-Governance `6067eef5`, `governance/operator-alignment/operator-doctrine.receipt.json`) records a 38-character value. Its erratum names the resolved blob `53f7895fee637c2d46675c5388f7ad33f251c49d`, and the byte-exact pack copy is left unchanged. Coordinates in other repositories are checked for form and erratum only.
- Why selected into no view.
- `coding_agent` restricted to delegated obligations, with source quotations and digests verified.
- Every activation-contract guard (15, pinned, covering v1's 9) present and true; no undeclared entry.
- The source contract is proposed, operator-scoped, non-canonical, not law and never globally registered, with its class set pinned and each class `canonical: false` and `effective_owner_adoption_required: true`.
- The pack copy verifies against its own `SHA256SUMS`: 14 entries match, the 2 absent are exactly the withheld files with the digests in `source-revision-map.json`, and the one copied file the pack does not list (`cto-campaign-operator-alignment-v2-realization.md`) is recorded there with its digest.
- `ADMISSION.md` v1 text preserved byte-for-byte.
- Previews re-render byte-identical.
- Twenty negative controls fail closed (nineteen without a live checkout), including a flipped or dropped `no_view_grants_permissions`, a flipped `read_or_projection_is_not_authorization`, a flipped `selection_policy` approval flag, relative (`/../../why_rationale_reference`, `/content/../…`) or unresolvable allowlist entries, and a truncated coordinate with no erratum, a stale erratum, an erratum with a malformed resolved id, or a Quantum-L9/.github coordinate that does not resolve in the live checkout.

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
- The `meta_planner.host_mode_basis.revision` pins the mode commit `8a11a122`. Its pull request, Cursor-Governance #2157, merged on 2026-12-17 as `9b0dffe1`; the pin has not been moved yet.
- Both are resolved to the merge commit of the Cursor-Governance mode pull request before the owner's decision. That re-seals the manifest and changes the `subject_digest`.

**Known reconciliation gap, carried unchanged from the pack:**
- The `coding_agent` view still lists `l9.projection/contracts-conformance@1`; Cursor-Governance binds `@2`.
- The pack declined to migrate that view in its CTO-first scope, and this candidate does not either. The `coding_agent` binding stays `BLOCKED_PRIVACY`.

**Private material:**
- The pack's `sources/conversation.jsonl` and `capture.yaml` are not copied here, so `support/evidence/pack/SHA256SUMS` verifies 14 of its 16 entries from this copy; the other 2 are these withheld files.
- They stay in private `Quantum-L9/l9-wip` #45, referenced by sha256 in `support/evidence/source-revision-map.json`.
- Repository visibility is not role-scoped access.
