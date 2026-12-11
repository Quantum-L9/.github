# FND-L4 — Specialist projection convergence (Quantum-L9/.github)

Campaign `foundation-12-10`, Foundation CTO session `session_01X2K62JEPCnCdPGWqxz7JPJ`.
The builder holds no CTO, coordination, integration, admission or merge authority. Every
Foundation merge needs an explicit PR-specific operator instruction, and the CTO executes it.
v3.55.0 is ADMITTED (.github#349, merge `88f6f96c`); this lane never reopens it.

Architecture is frozen: converge what exists. No new primitive, domain, pattern, projection
machinery, telemetry or qualification framework. Shared registrations (`semantics/*profiles*`,
`domain_consumer_bindings.yaml`, `generic_compiler_manifest.yaml`, `scripts/validate-semantics.py`
DOMAIN blocks, release directories, HASHES, ADR numbering) are the CTO's; tasks 2-3 are
docs-only candidates, and their apply is a later CTO ASSIGN.

## Scope (in order; each task is its own PR from current `origin/main`)

1. **Admission-verifier `reference_closure` (prerequisite).** ADR-046 "Prerequisites for
   activation": the downstream verifier must learn `reference_closure` and the closure
   root-source input. `verify_admission_evidence.py` reuses the registration model in
   `check_admission_closure.py` (`uses_reference_closure`, `REFERENCE_CLOSURE_SELECTOR`,
   `Registration._reference_closure`, `select_payload`) and does not reimplement it.
2. **GAR: gar@1 → gar@2 disposition table and binding candidate.** Regenerate the
   migration-equivalence receipt from main into the candidate directory; propose a minimal
   disposition vocabulary from admitted meaning; per-source-class decision table with a bulk
   recommendation per class, marked OWNER DECISION; draft `l9.domain-consumer-binding/gar@2`
   (successor only; bindings are immutable).
3. **Auditor and Coding Agent consumer bindings.** `.github`-side bindings reusing admitted
   `auditor-execution@2` unchanged and `coding-agent-execution@1`; close actual migration and
   compatibility blockers only; authority-neutral selections only.

## Write paths

| Task | Paths |
|---|---|
| 1 | `.claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py`, `.claude/skills/l9-projection-admission/tests/**`, `.claude/skills/l9-projection-admission/SKILL.md` (downstream-rung text only), this file |
| 2-3 | `docs/candidates/specialist-bindings/**`, this file |

## Acceptance

- **Task 1:** a test fails on main and passes with the fix
  (`tests/test_downstream_reference_closure.py`); `verify_admission_evidence` checks a
  `reference_closure` target against the producer's executed selectors and binds the roots
  source as a second receipt input; `check_admission_closure.py --require downstream` for the
  v3.55.0 subject verifies the closure artifacts at main; `make validate` → 0; CI green.
- **Task 2:** the regenerated receipt is reproducible from main; every undisposed node appears
  in the decision table with a proposed disposition and rationale; the gar@2 candidate keeps
  every gar@1 requirement except the owner-decided migrations; the predicted subject is
  reproducible.
- **Task 3:** every predecessor selection is preserved or dispositioned by an admitted record
  or an explicit owner-reserved item; `auditor-execution@2` is reused unchanged; the predicted
  subject is reproducible; `make validate` in a scratch tree with the delta applied → 0.
