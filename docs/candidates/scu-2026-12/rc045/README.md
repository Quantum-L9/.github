# RC-045: identity-assurance surface-status lifecycle (validation-only)

v3.53.0 retired (A50-1): validation-only; prior citations of docs/semantic-foundation/v3.53.0/ (e.g. engine CAND-C2.receipt.md:16,34 @9294e4e) refer to the pre-renumber candidate 2755b80.

## Release classification

Validation-only (Foundation CTO A54, superseding A50). RC-045, its audit test and the consumer binding to the admitted
identity-assurance @2 successor change no `semantics/` identity, so this change carries no Semantic Foundation release
number and no admission ceremony. It sits between v3.52.0 (Quantum-L9/.github#320) and v3.53.0 (Quantum-L9/.github#321,
formerly v3.54.0).

Why v3.53.0 was unnumbered (A50-1): `verify_admission_evidence.py --release v3.53.0` with the explicitly empty subject
refused with `{"status": "UNRESOLVED", "reason": "subject names no items"}` (exit 2, raised at
`.claude/skills/l9-projection-admission/scripts/check_admission_closure.py:375`). The verifier's model is that every
release binds a non-empty subject, so a numbered release with no subject cannot be verified, and adding a validation-only
release mode would be a new primitive. Quantum-L9/.github#329 (RC-047) is the precedent.

Empty-subject evidence (`discover_admission_subject.py`):
- published heads, #320 `300e301` → #324 `c2cfd94`: status pass, subject empty, gaps [], unclassified [];
- landing model (L = main `0203266` merged with #335 `0277e10` = `63e4faa`; each head merged onto L), #320 landed
  `c5dcc07` → #324 landed `f4b6a6e`: status pass, subject empty, gaps [], unclassified [];
- first cut, `53b6288` → `3fc77f7`: status pass, gaps [], unclassified [].

## What this change corrects

A pre-existing defect recorded in ADR-045 (the v3.48.0 admission record), campaign scu-2026-12.
- Both identity-assurance @1 payload schemas required every surface's `status` to be the const `current`: `semantics/identity_assurance_projection.schema.yaml:695` (under `surfaces` at :668) and `semantics/identity_assurance_composition.schema.yaml:867` (under `surfaces` at :840), at `aa10386`.
- `semantics/surface_registry.yaml` declares `surface_statuses` `current`, `superseded`, `retired` (:43-46) and records `claude-code-desktop` as retired (:51-52), `claude-code-ide` as retired (:60-61) and `claude-code-mobile` as superseded (:68-69). So `l9.projection/identity-assurance@1` over the admitted registry failed its own schema.
- Failing witness: the candidate-only compiler run CAND-C (receipt sha256 `b07e0c05b192cdcec33331e42b3971b04cf83a98bf5c3bf58a313faeab21c5f3`, compiler `09d1c372`; its independent verification is PENDING) reports `$.surfaces[1].status: expected const 'current'` at `aa103864` and `95015fcb`. Compiler bisect: it passes at `b28d272d` and fails at `08b2d072` (Quantum-L9/.github#275, v3.44.0).
- The two @1 schemas are subject items of the admitted v3.48.0 release (ADR-045, semantic tree `13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3`). An approved predecessor is immutable: an in-place revision (this record's first cut, `fa77b5d`/`c1e0c1a`) made the v3.48.0 admission verifier fail `subject_untouched` on the integrated stack (rehearsal Quantum-L9/.github#331, 4 gaps). Foundation audit F-AUD-02 withdrew it; both schemas carry their approved bytes again.
- Correction: the lifecycle is expressed by the existing admitted successor pair (ADR-032). `l9.projection/identity-assurance@2` is `successor_of` @1, and `l9.compose/identity-assurance@2` composes it. Their registered v2 schemas type `surfaces[].status` as a string and admit every declared status. The `l9-identity-assurance` consumer is bound to the successor: it resolves to exactly one unsuperseded profile, @2. No new successor version is needed. Presence and the value set of a surface status are enforced at the canonical source by RC-014.
- RC-045 enforces it at phase 1 (document-decidable).

## Closure

- **Subject** (against the v3.52.0 candidate tree): no `semantics/` file changes. The declared change is the validator rule RC-045 and its audit test.
- **Validator**: every rule passes, including RC-045. The two identity-assurance @1 schemas hash to their v3.48.0 approved bytes (`103c66ae…0aa8`, `6f884174…f530`). `l9.projection/identity-assurance@2` names @1 as `successor_of` and outputs `l9.projection.identity-assurance/v2`. Consumer `l9-identity-assurance` resolves to exactly one unsuperseded profile, @2, composed only by `l9.compose/identity-assurance@2`. Both registered v2 schemas type `surfaces[].status` as a string, and all 12 registered surfaces pass, retired and superseded included. RC-014 holds every surface status present and declared. Eleven negative cases are rejected: each @1 schema revised in place, an @1 schema missing, `successor_of` dropped, the successor's output changed, a second unsuperseded profile for the consumer, the composition rebound to @1, a v2 status pinned to the const `current`, a v2 status narrowed to an enum, a registry surface with no status, and a registry surface with an undeclared status. The audit test `test_i1_audit_surface_status_required.py` passes. SC-008 proved the retired v3.53.0 release record at the pre-renumber head.
- **Admission verifier**: `verify_admission_evidence.py --release v3.48.0` with the subject `discover_admission_subject.py` derives against the v3.47.0 admission commit `95015fc` (actor-registry@1, surface-registry@1, the two identity-assurance @1 schemas, both as declared revisions) passes on a landing model (main `aa10386` with this head merged as its next first-parent commit). There are no gaps, and the subject digest is `sha256:5cc91e42d6ac396a3457e7305d40f357386edc3504623ec9a87710f1c7c35901`, the digest ADR-045 admits. Both this branch's verifier and the #322 verifier carried by rehearsal #331 agree. Control: the same run on the previous head `2cce853` fails with 4 gaps (both @1 schemas "changed after candidate 62055483679b", file and record). On the integrated rehearsal (#331 tip `c70ee89`, with this head merged in), the landing model passes too. Run directly against the rehearsal branch, it still fails, because its first-parent admission commit `28504ed` (#328 merged into #329) predates the reconciliation. That is downstream invalidation, not a defect of this head.
- `make check` passes. The full `make test` suite is **NOT RUN** in-session (reserved to CI).
## Lifecycle phases
- Phase 1 (document-decidable): RC-045, above.
- Phase 2: the native compiler (`l9-semantic-compiler-engine` `9294e4e`, its `tests/fixtures/scu_2026_12/p2/compile_all.py` path) projects `l9.projection/identity-assurance@2` and composes `l9.compose/identity-assurance@2` with result `pass` at this head. At the same head, `l9.projection/identity-assurance@1` fails with `StructuralValidationFailed`, `$.surfaces[1].status: expected const 'current'`, so `l9.compose/identity-assurance@1` has no component. That is the superseded predecessor's known pinned-snapshot failure (ADR-041, ADR-045), kept on purpose so its approved bytes stay intact. Consumers resolve to @2. This is an observation, not qualification.
- Phases 3 and 4: not claimed.

## Authority

`Quantum-L9/.github` owns these ledgers. This record grants no mutation, publication, merge, admission, deployment,
credential, memory or execution authority.
