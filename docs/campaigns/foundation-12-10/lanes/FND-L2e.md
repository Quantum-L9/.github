# FND-L2e: gar@1 → gar@2 disposition derivation

Campaign `foundation-12-10`, lane FND-L2e (CTO ASSIGN FND-A48, founder-directed). This is a
docs-only derivation under `docs/candidates/specialist-bindings/gar-derivation/`. It edits nothing
under `semantics/` and none of Quantum-L9/.github#362's files, records no disposition and admits
nothing.

## Inputs

- #362 at its frozen head `e232eb9c`: `docs/candidates/specialist-bindings/README.md` §Task 2,
  `evidence/gar_dispositions.json` (143 rows), `evidence/migration_equivalence.json`.
- The WP-09 receipt at `c908eca`.
- Admitted ledgers at main `8dfbd78` (identical result at `e2e0bab`).

## Deliverables

1. **Reconciliation 123 → 143:** +20/−0, all `invariants`, from five records added by `360c5d3`,
   `7418bd5` and `f3bd184` after `c908eca`.
2. **Derivation of all 143 rows** against admitted reference paths. No row is carried by
   reference. The tally is 4 carried, 93 removed and 46 unresolved.
3. **Residue in three groups:** G1 canonical law without a bound path, G2 disposition semantics,
   G3 repository inventory and lifecycle (#348). Each has a recommendation and its consequences.

## Decisions resolved without escalation

- **`contracts $.derivation` → removed.** It is SC-004 digest bookkeeping, not law.
- **Nine #362 `removed` rows → unresolved (G1).** They are rule-bearing sections. The judgement is
  listed in `tools/derive.py` `LAW_BEARING_REMOVED` so it can be reviewed.
- **`carried_by_reference` is not added.** It is not expressible in admitted semantics, so it is
  reported as residue G2 instead.

## Reproduce

```
python3 -I docs/candidates/specialist-bindings/gar-derivation/tools/derive.py
```

Run it from a full-history checkout (it needs `c908eca`, on main). Since FND-L9 the pack inputs
are read from this tree (carried byte-identical from `e232eb9c`), and the output equals
`gar_derivation.json` on any checkout whose `semantics/` tree is `436f9c6` (main `34616cf`, v3.57.0 candidate merged)
(`gar-derivation/tests/test_derive_reproducible.py`).
