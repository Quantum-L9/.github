#!/usr/bin/env python3
"""FND-L4 task 2: gar@1 -> gar@2 migration-disposition decision table (candidate evidence).

Reuses the admitted-candidate machinery, never a new one:

- the WP-09 receipt (`docs/candidates/domain-projection-architecture-v1/tools/
  migration_equivalence.py`, `compute()`), regenerated from this checkout into
  `evidence/migration_equivalence.json` byte-for-byte as that tool writes it;
- the RC-034 selector evaluator (`scripts/validate-semantics.py` `_rc034_nodes`) for every node.

For the gar@2 candidate binding in `gar2_binding.candidate.yaml` it computes which gar@1
predecessor nodes the candidate's bound domains still do not carry, and, for each, every
registered domain profile that would carry it. Each uncarried node gets the proposed
disposition of its source class from `CLASS_RECOMMENDATIONS` (an OWNER DECISION, not a
recorded disposition). Nothing here admits, disposes, or edits `semantics/`.

  --write  regenerate evidence/migration_equivalence.json, evidence/gar_dispositions.json
  --check  exit 1 when either committed file differs from a fresh computation
"""

from __future__ import annotations

import argparse
import importlib.util
import json
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parents[1]
WP09 = (
    ROOT
    / "docs/candidates/domain-projection-architecture-v1/tools/migration_equivalence.py"
)
GAR1 = "l9.domain-consumer-binding/gar@1"
CANDIDATE = HERE / "gar2_binding.candidate.yaml"
RECEIPT = HERE / "evidence/migration_equivalence.json"
TABLE = HERE / "evidence/gar_dispositions.json"

# Disposition vocabulary. Every value is an existing admitted meaning, not a new one:
#   carried    L9-PROJECTION-001: a profile the successor binding requires or conditionally
#              activates selects the node (or an ancestor) from the same canonical source.
#   removed    PROJECTION-014: an exact, declared removal with explicit consumer migration,
#              in the form of `breaking_changes.removed_selections` (operating-plane@2).
#   unresolved L9-UNKNOWN-001: no disposition; `predecessor_migration_dispositions` stays
#              unresolved and keeps blocking `consumer_migration` (gar@1 as admitted).
DISPOSITIONS = ("carried", "removed", "unresolved")

# Proposed bulk disposition per source class for nodes no bound domain carries. OWNER DECISION.
CLASS_RECOMMENDATIONS: dict[str, dict[str, str]] = {
    "vocabulary": {
        "proposed": "removed",
        "rationale": "Glossary terms and relationship flows the architecture observer once read whole; the bound "
        "domains select the terms their own records use, and an architect resolves any other term from the "
        "admitted ledger on demand. Removal changes no source meaning.",
    },
    "invariants": {
        "proposed": "unresolved",
        "rationale": "gar@1's predecessors select the whole ledger ($.invariants) and individual records "
        "(L9-AUTONOMY-001..003, L9-AUDIT-001, L9-INTEGRATION-001, INV-VALIDATION-MONOTONICITY). A whole-ledger "
        "read cannot be removed without the owner deciding which global law an architect must hold; a named "
        "record is carriable only by a domain that selects it. Owner decides: remove the whole-ledger read, "
        "and keep each named record unresolved until a domain successor selects it, or remove it.",
    },
    "authority_model": {
        "proposed": "unresolved",
        "rationale": "Admission, promotion, publication and product-authority rules; the observer read them to "
        "report authority drift. Removing them changes what an architect can report about authority, so this "
        "stays an owner decision (L9-AUTH-002).",
    },
    "contracts": {
        "proposed": "unresolved",
        "rationale": "$.outcome_semantics fixes how satisfied/violated/unresolved contract outcomes are read and "
        "$.derivation how contracts derive from invariants; an architect reports conformance through them. "
        "No domain selects either; the owner decides between removal and a contracts-conformance successor "
        "that selects them.",
    },
    "repository_registry": {
        "proposed": "unresolved",
        "rationale": "The repository inventory and lifecycle are architecture-intelligence inputs; the registry "
        "lifecycle is in motion (Quantum-L9/.github#348). Owner decides after #348.",
    },
    "product_manifest": {
        "proposed": "removed",
        "rationale": "The ProductManifest schema body (type/properties/required/rules): product compilation "
        "input, not architecture observation; the architecture domain carries the product topology and "
        "kinds an architect reasons over.",
    },
    "technology_capabilities": {
        "proposed": "removed",
        "rationale": "Technology registry entries and binding rules for named technologies; binding is "
        "realization, not architecture judgement, and the capabilities-dependencies domain carries the "
        "capability model.",
    },
    "technology_profiles": {
        "proposed": "removed",
        "rationale": "Technology profile shapes and resolution; realization-time binding input, as above.",
    },
}
DEFAULT_RECOMMENDATION = {
    "proposed": "removed",
    "rationale": "Catalog metadata (governed_by, purpose, catalog_status, validation_rules, derivation) or a "
    "realization-model section of a source whose architecture-bearing records a bound domain already "
    "carries; it describes the catalog, not the architecture an architect judges.",
}


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def _receipt_text() -> str:
    """The WP-09 receipt exactly as `migration_equivalence.py --write` writes it."""
    receipt = _module("migration_equivalence", WP09).compute()
    receipt.pop("source_revision_note")
    return json.dumps(receipt, indent="\t", sort_keys=True) + "\n"


def _table_text() -> str:
    wp09 = _module("migration_equivalence", WP09)
    rc034 = wp09._validator()._rc034_nodes
    catalog = wp09._load("projection_profiles.yaml")
    profiles = {p["id"]: p for p in catalog["projection_profiles"]}
    docs = {}
    for name, entry in catalog["source_classes"].items():
        artifact = entry.get("canonical_artifact") if isinstance(entry, dict) else None
        if artifact and (ROOT / "semantics" / artifact).is_file():
            docs[name] = wp09._load(artifact)

    def nodes(ids: list[str]) -> set[tuple]:
        found: set[tuple] = set()
        for pid in ids:
            for cls, spec in (profiles[pid].get("sources") or {}).items():
                for selector in spec.get("selectors") or []:
                    for path, _ in rc034(docs.get(cls), selector) or []:
                        found.add((cls, path))
        return found

    def covered(node: tuple, by: set[tuple]) -> bool:
        cls, path = node
        return any(c == cls and path[: len(p)] == p for c, p in by)

    def bound(binding: dict) -> list[str]:
        return list(binding["requires"]) + [
            c["profile"] for c in binding.get("conditional") or []
        ]

    gar1 = next(
        b
        for b in wp09._load("domain_consumer_bindings.yaml")["bindings"]
        if b["id"] == GAR1
    )
    gar2 = yaml.safe_load(CANDIDATE.read_text("utf-8"))
    domains = sorted(p for p, r in profiles.items() if r.get("class") == "domain")
    by_domain = {d: nodes([d]) for d in domains}
    s_old = nodes(gar1["predecessor_profiles"])
    s1, s2 = nodes(bound(gar1)), nodes(bound(gar2))
    rows, carried_now = [], 0
    for cls, path in sorted(s_old):
        node = (cls, path)
        if covered(node, s1):
            continue
        if covered(node, s2):
            disposition, rationale = "carried", "carried by a gar@2 bound domain"
            carried_now += 1
        else:
            rec = CLASS_RECOMMENDATIONS.get(cls, DEFAULT_RECOMMENDATION)
            disposition, rationale = rec["proposed"], rec["rationale"]
        rows.append(
            {
                "source_class": cls,
                "node": wp09._label(docs[cls], path),
                "proposed_disposition": disposition,
                "decision": "OWNER DECISION",
                "would_be_carried_by": [
                    d for d in domains if covered(node, by_domain[d])
                ],
                "rationale": rationale,
            }
        )
    per_class: dict[str, dict[str, int]] = {}
    for row in rows:
        counts = per_class.setdefault(row["source_class"], {})
        counts[row["proposed_disposition"]] = (
            counts.get(row["proposed_disposition"], 0) + 1
        )
    table = {
        "schema": "l9.candidate-evidence/gar-migration-dispositions-v1",
        "admission": "not_granted",
        "decision": "OWNER DECISION: every proposed_disposition is a proposal; none is recorded",
        "dispositions": list(DISPOSITIONS),
        "predecessor_binding": GAR1,
        "candidate_binding": gar2["id"],
        "gar1_bound_domains": bound(gar1),
        "gar2_bound_domains": bound(gar2),
        "undisposed_at_gar1": len(rows),
        "carried_by_gar2": carried_now,
        "proposed_by_source_class": dict(sorted(per_class.items())),
        "class_recommendations": CLASS_RECOMMENDATIONS,
        "default_recommendation": DEFAULT_RECOMMENDATION,
        "rows": rows,
    }
    return json.dumps(table, indent="\t", sort_keys=True) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    outputs = {RECEIPT: _receipt_text(), TABLE: _table_text()}
    if args.write:
        for path, text in outputs.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, "utf-8")
        return 0
    stale = [
        p.name
        for p, t in outputs.items()
        if not p.is_file() or p.read_text("utf-8") != t
    ]
    print("STALE: " + ", ".join(stale) if stale else "current")
    return 1 if stale else 0


if __name__ == "__main__":
    sys.exit(main())
