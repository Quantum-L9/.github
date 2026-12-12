# ADR-049 — Admission of v3.57.1: the gate-sdk-transport identifier correction (F-M161)

**Status:** Proposed for semantic-foundation v3.57.1 (patch successor candidate). Not accepted. This record states the candidate, its complete admission subject, how its change is classified against L9-REVISION-001, and its evidence. Admission needs the repository owner's explicit decision for the exact subject below (`semantics/authority_model.yaml#admission_rules`). No agent writes that decision.

## Decision form

This record is narrative. It is not acceptance grammar. The executable decision is the AdmissionDecisionPacket (`semantics/packet_catalog.yaml#packets.admission_decision`: `candidate_ref`, `candidate_digest`, `decision`, `authority_ref`), the form ADR-048 uses for v3.57.0. The packet prepared for this release is `docs/candidates/founder-decisions/v3.57.1-admission-decision.json`. Its `decision` and `authority_ref` are empty because they are the owner's. No wording in this file changes whether v3.57.1 is admitted.

## Context

`gate-sdk` names two records of different identity kinds. One is the technology record in `semantics/technology_capabilities.yaml` (class `transport`). The other is the repository record in `semantics/repository_registry.yaml:418-424` (`Quantum-L9/Gate_SDK`, lifecycle `current`). L9-IDENTITY-002 (`semantics/invariants.yaml:187-191`) holds that distinct identity kinds have distinct semantics and that equal strings do not make them equivalent.

The composition engine cannot keep them apart. `semantics/composition_engine_contract.yaml:52-72` treats every sequence member carrying a string `id` as an identity-bearing record (`an_identity_bearing_record_is_a_sequence_member_carrying_a_string_id`), and requires two sources asserting one identity-bearing record to be canonically equivalent (`semantic_identity_collision: require_equivalence`). The compiler realizes that rule in `src/l9_semantic_compiler/passes/projection.py:2018-2033` of Quantum-L9/l9-semantic-compiler-engine at `0f3e789fc55a27614cf43920f2b20bb0a689e835`: two source classes asserting the same `id` with different content raise `AMBIGUOUS_SEMANTICS` (`criterion: semantic_conflict`, `kind: semantic_identity_collision`).

So `l9.projection/architecture-intelligence@1`, which composes both source classes, failed with `AMBIGUOUS_SEMANTICS` on `gate-sdk` (finding F-M161, Foundation lane FND-L4 task 4, Quantum-L9/.github#364). The fix is option C of `docs/candidates/specialist-bindings/GATE_SDK.md` (#364): rename the technology record. The operator's FND-D9 = A (`docs/candidates/founder-decisions/FND-L10-specialists.md`) lifted the hold, so it is qualified as its own admission line after v3.57.0, not folded into it (CTO decision M-BLK-FND-144). Quantum-L9/.github#385 cuts it as v3.57.1. The CTO's review F05 concluded that the rename is correct.

## The change

At `semantics/technology_capabilities.yaml:86-98` (#385 head `69a6e02d06f52af998d3085255d1452977c91d76`) the technology record's `id` becomes `gate-sdk-transport`. Its `class` (`transport`), `provides` (`gate_routed_transport`, `TransportPacket`, `gate_client_surface`), `target_roles` (`constellation_transport_binding`), `constraints` (`gate_is_routing_authority`, `application_does_not_require_peer_urls`) and `semantic_ownership` (`implied: false`) are byte-identical. The one reference to it, `semantics/binding_catalog.yaml` `transport_technology`, follows. The repository record `gate-sdk` does not change. No other ledger changes.

## Classification against L9-REVISION-001

L9-REVISION-001 (`semantics/invariants.yaml:135-141`): "The semantic content of an admitted revision is immutable; correction or change creates a successor or supersession rather than rewriting prior meaning."

The change is classified as follows.

1. **It changes an admitted record in place in the ledger file, with no record-level `successor_of`.** The technology record `gate-sdk` is admitted: it is in the admitted v3.56.0 tree `8c8de16a2547f3cb7df86d148dd919ae66d487c7` and in the v3.57.0 candidate tree `436f9c6a9930bed519c2e9633514e2b4166cc8ed`. `semantics/technology_capabilities.yaml` declares no successor, supersession or lifecycle coordinate for technology records, so there is no `successor_of` to write.
2. **It does not rewrite an admitted revision.** The admitted revisions are the release records and their approved `semantics/` trees. `docs/semantic-foundation/v3.56.0/` and every earlier release directory stay byte-identical under this candidate (`docs/semantic-foundation/v3.57.1/RELEASE_VALIDATION.md`, "Release integrity"), and no admitted tree changes. The correction therefore creates a successor at release granularity, as L9-REVISION-001 requires: v3.57.1 succeeds v3.57.0, and the prior meaning of `gate-sdk` stays readable in every admitted release record.
3. **It corrects an identifier; it does not change meaning.** Every semantic field of the record is preserved. Before the change the ledgers asserted two different things under one string. L9-IDENTITY-002 already held them distinct, but no composition that reads both source classes could honour that (`composition_engine_contract.yaml:52-72`, `projection.py:2018-2033`). The rename makes the identifier say what L9-IDENTITY-002 already admitted, so prior meaning is not rewritten.
4. **It is not additive for consumers of the identifier.** The admitted id `gate-sdk` stops naming a technology, so this is the supersession of an identifier. A consumer that spells the technology `gate-sdk` must rebind to `gate-sdk-transport`. In this repository the only such consumer is `semantics/binding_catalog.yaml`, which this subject updates. The release label `ADDITIVE SUCCESSOR CANDIDATE` does not express this, so it is stated here.
5. **L9-ADMISSION-001 applies.** The change is material to the record's identity, so it needs its own decision bound to its exact subject. That decision is the packet named above.

If the owner holds instead that an admitted identifier is never renamed without a record-level successor coordinate, the alternative is a new technology-successor field in that source class. That is a schema change and a different subject; it is not part of this candidate.

## Decision (proposed)

Admit v3.57.1, the F-M161 identifier correction, as one patch subject measured from v3.57.0 as the admitted predecessor.

## Subject

| Item | Value |
|---|---|
| Release | v3.57.1 |
| Candidate subject commit | `69a6e02d06f52af998d3085255d1452977c91d76` (Quantum-L9/.github#385 head; release-cut commit `58649b55`) |
| Approved `semantics/` tree | `4c74cd0c2bba45a72c4485e274ca10513bbb6847` |
| Predecessor | v3.57.0 (ADR-048), subject commit `34616cf413b55f26e01ff5820be02e227b2bc0a5`, `semantics/` tree `436f9c6a9930bed519c2e9633514e2b4166cc8ed`; not yet admitted |
| Subject | canonical sources `l9.source/binding-catalog@1` and `l9.source/technology-capabilities@1`; no vocabulary term, schema, source class, profile or compiler artifact |
| Complete subject digest | `sha256:8acd5418c16972fdfd606c0df83aacbcc0b61a6475baaf200c645e1618df228b` |
| Target class and authority | Canonical global semantics. `Quantum-L9/.github` owns them, and its repository owner holds `target_class_authority`. |

The digest is the one the corrected admission runtime derives (below), the value it compares at admission. `check_admission_closure.py` on `main` reports `sha256:161df5c8607431563f191e8b6a03db6047b8da6559e29e144e360dc8bb9eecb3` for the same subject: the corrected runtime's registration records also cover the subject's source files (`source_file:` records), so its digest differs.

The owner line this subject binds, in the form the admission tooling fixes:

```
ADMIT-SUBJECT v3.57.1 4c74cd0c2bba45a72c4485e274ca10513bbb6847 sha256:8acd5418c16972fdfd606c0df83aacbcc0b61a6475baaf200c645e1618df228b verify=PASS
```

It is quoted here so the owner can copy it. It is not a decision, and it applies only once v3.57.0 is admitted.

## Evidence

| Evidence | Where | Result |
|---|---|---|
| Complete subject, derived mechanically against v3.57.0 as the admitted predecessor | corrected admission runtime `evaluate_release` and `derive_subject` (Quantum-L9/.github#383 head `014be85e2c5538c1a55a921882e6b2a2beed3878`, which carries #373, #381 and #382), in a scratch checkout merging `main` `88fa4077`, #383, #391 and #385. v3.57.0's owner record is supplied by the runtime's own `RecordedGitHub` test double, so this is a **simulation**. | v3.57.0 evaluates `ADMITTED` (predecessor v3.56.0, digest `sha256:6ffc2344…`, equal to ADR-048). v3.57.1: predecessor v3.57.0, no refusal, digest `sha256:8acd5418…`. |
| Packet shape | the same runtime's `packet_problems` on `v3.57.1-admission-decision.json` | exactly `decision must be one of ['admit', 'reject']` and `authority_ref must name an issue_comment id on Quantum-L9/.github`, the owner's two fields |
| Admission closure | `check_admission_closure.py --require downstream` at #385 head `69a6e02` | `REGISTERED`; registration, release, validator, local validation and make `pass`; downstream `not_applicable` (the subject names no profile) |
| architecture-intelligence@1 replay | `--require downstream` proof subject at `58649b55`, compiler `0f3e789` | `pass`; composed content `sha256:16159de3470134218b212287d7f4ea92c85e3bcc238a8b2f8fc9775dd0633da6` |
| CI at #385 head `69a6e02` | runs `48913139199` `48913139386` `48913143948` `48913143976` `48913144004` `48913144071` `48913144077` `48913144517` `48913145579` `48913145995` | success |

## Consequences

- If admitted: `gate-sdk-transport` is the admitted id of the Gate transport technology, and `gate-sdk` names only the `Quantum-L9/Gate_SDK` repository. `l9.projection/architecture-intelligence@1` composes without `AMBIGUOUS_SEMANTICS`.
- Required downstream: any consumer outside this repository that spells the technology `gate-sdk` rebinds to `gate-sdk-transport`. None is known in the canonical ledgers; downstream repositories are not audited by this record.
- Not claimed: runtime realization, producer adoption or any authority. An identifier grants none.

## Links

- Candidate: Quantum-L9/.github#385. Finding and options: #364. Predecessor decision: ADR-048 (Quantum-L9/.github#391).
- Founder decision packet: `docs/candidates/founder-decisions/v3.57.1.md`.
- L9-REVISION-001, L9-IDENTITY-002 and L9-ADMISSION-001 (`semantics/invariants.yaml`).
