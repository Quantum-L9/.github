# FND-D11-CC2: claude-code@3 and cursor@2 host-binding successors that select contracts-conformance@2 (candidate, not admitted)

Campaign `foundation-12-10`, lane FND-L10. Operator decision FND-D11-CC2, as relayed by the CTO
(verbatim): "use @2 if @2 is the newest". `l9.projection/contracts-conformance@2` is admitted and is
the newest. It was registered in v3.46.0 (ADR-043 D6), at `semantics/projection_profiles.yaml:3463`.

This is a candidate only. It writes nothing under `semantics/`. Bindings are immutable, so each
change is a successor. Admitting each binding is the operator's decision.

## Candidates

| Candidate | Predecessor | Only change | File |
|---|---|---|---|
| `l9.domain-consumer-binding/claude-code@3` | `claude-code@2` (`semantics/domain_consumer_bindings.yaml:288`, selection at `:302`) | `requires`: `contracts-conformance@1` becomes `@2`; `successor_of` is set to `claude-code@2` | `claude_code_v3_binding.candidate.yaml` |
| `l9.domain-consumer-binding/cursor@2` | `cursor@1` (`:167`, selection at `:179`) | `requires`: `contracts-conformance@1` becomes `@2`; `successor_of` is set to `cursor@1` (cursor@1 had none) | `cursor_v2_binding.candidate.yaml` |

`consumer` (kind, identity, actor and surfaces), `predecessor_profiles`, every other selection,
the activation conditions, `authority` and `unresolved` are byte-equal to the predecessor's.
`cursor@1`'s open `predecessor_correspondence` coordinate is carried over unchanged. I checked this
by a `diff` against `8dfbd78`: the only differing lines are `id`, `successor_of` and the one
`contracts-conformance` selection.

### Migration rows

| Binding | Domain | From | To | Citation |
|---|---|---|---|---|
| claude-code@3 | contracts-conformance | `l9.projection/contracts-conformance@1` | `l9.projection/contracts-conformance@2` | ADR-043 D6: @2 has the same sources, selectors and forbidden set as @1, plus `$.invariants[?(@.id=="L9-AUDIT-001")]`. Output `l9.projection.domain.contracts-conformance/v2`. |
| cursor@2 | contracts-conformance | same | same | same |

## Verdict at main `8dfbd78`: NOT admissible as specified

I applied both candidates to a scratch clone of `8dfbd788cd76d92ee2861ddd891815f8237baaea`
(`tools/predict_subject.py --validate`):

- Discovery exit 0. Predicted subject `canonical_sources: [l9.source/domain-consumer-bindings@1]`.
  It also lists the v3.56.0 profiles, because the admitted base is v3.55.0.
- `make validate` exits 2. Besides SC-008, which a release record clears, RC-034 fails six times:

```
FAIL RC-034 bindings[claude-code@3].profiles='l9.projection/contracts-conformance@2': BINDING-001 must resolve to exactly one domain profile
FAIL RC-034 bindings[claude-code@3].requires='l9.projection/governance@1': COMPOSE-002 l9.domain/contracts-conformance@1 is referenced but not bound
FAIL RC-034 bindings[claude-code@3].requires='l9.projection/evidence-provenance@1': COMPOSE-002 l9.domain/contracts-conformance@1 is referenced but not bound
FAIL RC-034 bindings[cursor@2].profiles='l9.projection/contracts-conformance@2': BINDING-001 must resolve to exactly one domain profile
FAIL RC-034 bindings[cursor@2].requires='l9.projection/architecture@1': COMPOSE-002 l9.domain/contracts-conformance@1 is referenced but not bound
FAIL RC-034 bindings[cursor@2].requires='l9.projection/governance@1': COMPOSE-002 l9.domain/contracts-conformance@1 is referenced but not bound
```

Why. Each item is a fact at `8dfbd78`:

1. The domain model registers only `l9.domain/contracts-conformance@1`, whose
   `projection_profile` is `l9.projection/contracts-conformance@1`
   (`semantics/domain_projection_model.yaml:205-208`). No domain record names `@2`. So `@2` is
   an admitted projection profile but **not** a domain profile a binding can select (BINDING-001).
2. Three bound domains name `l9.domain/contracts-conformance@1` in `cross_domain_references`:
   `architecture@1` (`:77`), `governance@1` (`:168`) and `evidence-provenance@1` (`:193`). A
   binding that drops `@1` leaves those references unbound (COMPOSE-002).
3. RC-034's BINDING-001 check also accepts only `@1` domain profiles:
   `ref.removeprefix("l9.projection/").removesuffix("@1")` (`scripts/validate-semantics.py:16634`).

So "use @2" for a domain-consumer binding needs a Foundation change that comes before these
candidates and is outside a binding candidate. The parts are:

- a `l9.domain/contracts-conformance@2` domain record, or the owner's equivalent;
- a disposition for the three `cross_domain_references` to `@1`;
- RC-034 accepting a registered domain successor.

That is new domain registration, so it is not drafted here. These candidates stay correct for
after that change, and that is the reason they are kept.

The same constraint applies to any binding that selects `@2`. That includes `coding-agent@2`
and `pr-audit@1`, if they are moved to `@2`. Both currently select `@1`
(`coding_agent_binding.candidate.yaml:17`, `pr_audit_binding.candidate.yaml:11`).

## Reproduce

```bash
git clone --branch main <.github> "$S"   # at 8dfbd78
cp -r docs/candidates/specialist-bindings/{tools,claude_code_v3_binding.candidate.yaml,cursor_v2_binding.candidate.yaml} \
  "$S/docs/candidates/specialist-bindings/"
cd "$S" && python3 docs/candidates/specialist-bindings/tools/predict_subject.py --scratch "$S2" \
  --candidate docs/candidates/specialist-bindings/claude_code_v3_binding.candidate.yaml \
  --candidate docs/candidates/specialist-bindings/cursor_v2_binding.candidate.yaml \
  --out "$S2.subject.json" --validate
```

## Authority

These are candidates and evidence. They grant no admission, permission or action authority
(BINDING-004, L9-AUTH-002), and the gap they expose stays explicit (L9-UNKNOWN-001).
