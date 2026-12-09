# result_domain consumer witness (RG-09)

Witness only, never an admission source. The admitted values are `semantics/resolution_model.yaml#result_domain`.

`l9-semantic-compiler-engine.implementation.py-L42-50.txt` is lines 42-50 (`sed -n 42,50p`, nine LF-terminated
lines, sha256 `d3209e5b9365aeb94d255b6fbd3dab42199cbd918998cf2ca6471410a45b61fc`) of
`src/l9_semantic_compiler/passes/implementation.py` at
`Quantum-L9/l9-semantic-compiler-engine@081c9739d9155c81f179b321967a392fdbe1eb51`. That file has sha256
`f978e565742597393acfe1139973198429e0c43a771aa14a7a788dfb5f3f939a` (59128 bytes), as the compiler lane verified from its
own git objects. It is identical at `289ef2366a7401459b5bb95fea433f3991310664`, with no commits to it in between.
RC-047 pins the excerpt bytes. This repository does not hold the whole file.

Readers of `UNRESOLVED_RESULTS` at `081c9739`:
- `implementation.py:1175`, in `_rule_unresolved_typed`, the implementation-IR `unresolved[].result` rule.
- `provider_compatibility.py:31` imports it, and `:482` reads `algebra = {RESOLVED, *UNRESOLVED_RESULTS}`, with
  `RESOLVED = "resolved"` at `:35`. That file has sha256 `1e35b89bb376c5cead92d28994ca7315fada9f30eac145a11e74f771fd6ad7ed`.

## Release classification

Validation-only (Foundation CTO A38 Q2). RC-047 and this witness change no `semantics/` bytes, so
`discover_admission_subject` reports an empty subject against the v3.55.0 candidate. They carry no Semantic Foundation
release number and no admission ceremony, and nothing after them renumbers. The earlier v3.58.0 record of this change, and
the v3.57.0 record of U-01 (superseded by v3.52.0, Quantum-L9/.github#320), are retired.
The v3.53.0 number was retired too (validation-only RC-045, Quantum-L9/.github#324, Foundation CTO A54, A50-1), and
v3.54.0-v3.56.0 were renumbered to v3.53.0-v3.55.0.
