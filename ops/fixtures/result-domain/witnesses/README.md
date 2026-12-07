# result_domain consumer witness (RG-09)

Witness only, never an admission source. The admitted values are `semantics/resolution_model.yaml#result_domain`.

`l9-semantic-compiler-engine.implementation.py-L42-50.txt` is lines 42-50 of
`src/l9_semantic_compiler/passes/implementation.py` at
`Quantum-L9/l9-semantic-compiler-engine@289ef2366a7401459b5bb95fea433f3991310664`, relayed verbatim by the
compiler lane. The relay states the whole file's sha256 as
`f978e565742597393acfe1139973198429e0c43a771aa14a7a788dfb5f3f939a` (59128 bytes). This repository holds only the
excerpt, so that file digest is relay-attested and not reverified here. RC-047 pins the excerpt's own bytes.

Readers of `UNRESOLVED_RESULTS` at that revision (relayed): `implementation.py:1175` (`_rule_unresolved_typed`, the
implementation-IR `unresolved[].result` rule), `provider_compatibility.py:31` and `:482`
(`algebra = {RESOLVED, *UNRESOLVED_RESULTS}`, with `RESOLVED = "resolved"` at `:35`).
