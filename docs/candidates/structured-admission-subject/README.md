# Structured admission subject

**Status:** CANDIDATE. This is a proposed forward rule. It is not admitted. It has no ADR number. It adds no enforcement code and changes nothing under `semantics/`.

**Origin:** operator decision Q3 (13:50Z, 2026-12-08), relayed by the Foundation CTO (A44). Q3 said: "Future decisions should bind structured, explicit subject identities rather than relying on prose interpretation."

## Problem

An admitting ADR names its subject in prose. The verifier (`.claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py`, `decision_scope`) reads that prose. It supports three naming forms:

- An exact identifier in the "Admitted definitions" block or in a `**G<n> — …**` decision bullet.
- A count: "12 vocabulary terms" (ADR-030 G2), or ADR-029's "Eleven vocabulary terms in `semantics/vocabulary.yaml`".
- A description: "the native YAML payload schemas" (ADR-030 G3).

Counts and descriptions are recognised only when the approved `semantics/` tree is verified and the text matches exactly one set of identities in that tree's delta. Anything else is unresolved (operator Q3). That works, but prose has failed before:

- Five v3.33.0 and v3.34.0 identities were named by exact id in G<n> bullets, yet the verifier that read only "Admitted definitions" missed them. Those were verifier defects. `docs/semantic-foundation/verifier-ledger/F-HIST-01.md` records them.
- Ten identities (F-HIST-01) were carried into admitted trees without any decision naming them.

## Proposed rule

From a cut-off still to be decided, an admitting decision record carries a machine-readable subject list. It is bound to the approved `semantics/` tree in the same record.

```yaml
schema: l9.admission-subject/v1
release: vX.Y.Z
approved_semantics_tree: <git tree id>
subject:
  invariants: [...]
  vocabulary_terms: [...]
  contracts: [...]
  canonical_sources: [...]
  source_classes: [...]
  projection_profiles: [...]
  composition_profiles: [...]
  schemas: [...]
```

The kinds are those of `l9.projection-admission-subject/v1` (`check_admission_closure.py`, `ITEM_KINDS`). Under the rule:

1. The list is the decision's subject. Prose still explains the decision but no longer identifies its subject.
2. The release's introduced delta, measured against the predecessor's approved subject, must equal the listed identities, closed over dependencies. An identity in the delta but not in the list is unadmitted. A listed identity that is not in the delta is an error.
3. A count or description in prose is not read for decisions after the cut-off.
4. Decisions before the cut-off keep the prose reading the verifier applies today. Nothing is retroactively re-decided.

## Open questions

- Where the list lives: a fenced block in the ADR, or a sibling file whose sha256 is recorded in the release's `HASHES.sha256`.
- The cut-off: the first admission after the rule is admitted, or a named release.
- Whether `discover_admission_subject.py` output can be the list verbatim, once the owner reviews it.

## Not in this candidate

- Any change to `verify_admission_evidence.py` or `check_admission_closure.py`.
- Any file under `semantics/`.
- Any ADR, release record or admission status.
