# MATH-BIND — candidate Foundation binding for `joint_portfolio_valuation`

Brief-Kind: builder. Campaign `cg-drain-12-16`, mandate MATH-BUILD. CTO: MATH-CTO.
This file is the lane spec, as the CTO gave it. The PR that carries it references it.

## Lane

MATH-BIND drafts a candidate Foundation binding for `joint_portfolio_valuation` in
Quantum-L9/.github.

### Authority

The Founder authorized SciPy development, typed in the master CTO's session at 2026-12-17
1:15 PM EST: "Revisit scipy development here authorized. I wanna build it out and use numpy and
scipy". Admitting Foundation semantics remains the Founder's own act.

This lane drafts a CANDIDATE only:

- It never writes admitted state, admission decisions, release records, or generated or projected files.
- It never merges. Merges into .github are the Founder's, through the merge queue only, and only on a
  Founder instruction that names the PR.

### Gaps to close, in candidate form

The census at `.github@56e0bb2570e32f45c9df3828348212e1e48f4dcd` found these gaps. Re-read them at
live main.

- `semantics/strategic_value_model.yaml:210-213` defines `joint_portfolio_valuation`.
- The numerical owner is Numerical Reasoning (`:38`, `:144`, `:182`).
- The model disowns `numerical_solver_implementation` (`:264-265`).
- `independent_method_assurance` is an obligation with no custodian (`:218-226`).
- A verifier is required (`:194`, `:224`), but none is bound.
- `domain_consumer_bindings.yaml` (lines 76-344) has no CEG entry.
- `repository_registry.yaml` lists CEG only as a plain repository (`397-403`).
- The example `l9-numerical-reasoning_to_numpy` at `architecture_patterns.yaml:97` binds nothing.

### Work

1. Read the repository's own process for candidate or proposed semantics changes.
2. Follow that process exactly.
3. Draft a candidate binding that names four parties:
   - the implementation provider: CEG's optional SciPy MILP provider (lane MATH-BUILD-CEG);
   - the evidence custodian;
   - a verifier independent of the provider;
   - the consumer: the CEG match decision owner.

   Any party the evidence does not determine is marked as an explicit open decision for the
   Founder, with options. None is invented.
4. Keep the strategic value model's explicit non-ownership of solver implementation.

## Spec (acceptance)

- One candidate PR in Quantum-L9/.github that follows the documented candidate process. Its diff
  shows no edits to admitted state, admission decisions, release records or generated files.
- The candidate names the provider, evidence custodian, verifier and consumer. Each party the
  evidence does not determine is an open Founder decision, with options and a recommendation.
- Each claim cites `.github@<live sha>:path:lines`.
- The repository's own validators pass on the PR head.

## Publish

Commit, run `l4_local.py authorize-release`, then `PR_REMEDIATE=1 make pr`. The lane owns the PR
until it is green. It never merges.
