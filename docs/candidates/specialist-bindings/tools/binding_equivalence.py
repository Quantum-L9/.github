#!/usr/bin/env python3
"""FND-L4 task 3: predecessor/domain equivalence for the Auditor and Coding Agent candidates.

Reuses the WP-09 machinery (`docs/candidates/domain-projection-architecture-v1/tools/
migration_equivalence.py`: `_validator()._rc034_nodes`, `_load`, `_label`) and adds nothing to
it. For each candidate binding it writes, per predecessor node no bound domain carries, the
proposed disposition and every registered domain that would carry it; and per node the bound
domains add, the domain(s) that select it, so the added-selection review can be read off.

A node is "authority-describing" when it is selected from a source class that states
authority or identity (`AUTHORITY_CLASSES`); it is still a selection of admitted meaning and
grants nothing (`a_binding_grants_no_permission_or_action_authority`, L9-PROJECTION-001). The
review row records which bound domains carry it and those domains' `forbidden` categories.
Every proposed disposition and the review verdict are OWNER DECISIONS.

  --write  regenerate evidence/<name>_equivalence.json for every candidate
  --check  exit 1 when any committed file differs from a fresh computation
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
CANDIDATES = {
    "pr_audit": HERE / "pr_audit_binding.candidate.yaml",
    "coding_agent": HERE / "coding_agent_binding.candidate.yaml",
}
AUTHORITY_CLASSES = {
    "authority_model",
    "actor_registry",
    "surface_registry",
    "identity_model",
}
# Proposed bulk disposition per source class for an uncarried predecessor node (OWNER DECISION).
# Vocabulary as in README.md: carried / removed / unresolved.
CLASS_RECOMMENDATIONS: dict[str, dict[str, str]] = {
    "error_taxonomy": {
        "proposed": "unresolved",
        "rationale": "The audit cites failure classes from the error taxonomy; no domain selects it, and "
        "removing it changes what an audit can classify. Owner decides removal or a domain successor.",
    },
    "vocabulary": {
        "proposed": "unresolved",
        "rationale": "pr-audit@1 selects these terms because an audit cites them as defined global "
        "vocabulary (its purpose names provenance, invalidation, supersession, hard constraints and "
        "Unknown). No domain selects them; removal would leave the audit citing undefined terms. Owner "
        "decides between a domain successor that selects them and an explicit removal.",
    },
}
DEFAULT_RECOMMENDATION = {
    "proposed": "unresolved",
    "rationale": "An audit cites this predecessor selection as global law and no bound domain carries it; "
    "removal changes what the audit can cite, so it stays an owner decision.",
}


def _module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compute() -> dict[str, str]:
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

    domains = sorted(p for p, r in profiles.items() if r.get("class") == "domain")
    by_domain = {d: nodes([d]) for d in domains}
    out: dict[str, str] = {}
    for name, path in CANDIDATES.items():
        binding = yaml.safe_load(path.read_text("utf-8"))
        bound = list(binding["requires"]) + [
            c["profile"] for c in binding.get("conditional") or []
        ]
        s_old, s_new = nodes(binding["predecessor_profiles"]), nodes(bound)
        missing, added = [], []
        for cls, p in sorted(s_old):
            if covered((cls, p), s_new):
                continue
            rec = CLASS_RECOMMENDATIONS.get(cls, DEFAULT_RECOMMENDATION)
            missing.append(
                {
                    "source_class": cls,
                    "node": wp09._label(docs[cls], p),
                    "proposed_disposition": rec["proposed"],
                    "decision": "OWNER DECISION",
                    "would_be_carried_by": [
                        d for d in domains if covered((cls, p), by_domain[d])
                    ],
                    "rationale": rec["rationale"],
                }
            )
        for cls, p in sorted(s_new):
            if covered((cls, p), s_old):
                continue
            added.append(
                {
                    "source_class": cls,
                    "node": wp09._label(docs[cls], p),
                    "selected_by": [
                        d for d in bound if covered((cls, p), by_domain[d])
                    ],
                    "authority_describing": cls in AUTHORITY_CLASSES,
                }
            )
        report = {
            "schema": "l9.candidate-evidence/specialist-binding-equivalence-v1",
            "admission": "not_granted",
            "decision": "OWNER DECISION: proposed dispositions and the added-selection review are proposals",
            "candidate_binding": binding["id"],
            "predecessor_profiles": binding["predecessor_profiles"],
            "bound_domains": bound,
            "old_nodes": len(s_old),
            "new_nodes": len(s_new),
            "missing_count": len(missing),
            "added_count": len(added),
            "authority_describing_added": sum(
                1 for a in added if a["authority_describing"]
            ),
            "bound_domain_forbidden": {
                d: profiles[d].get("forbidden") or [] for d in bound
            },
            "missing": missing,
            "added": added,
        }
        out[f"evidence/{name}_equivalence.json"] = (
            json.dumps(report, indent="\t", sort_keys=True) + "\n"
        )
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--write", action="store_true")
    mode.add_argument("--check", action="store_true")
    args = parser.parse_args(argv)
    outputs = {HERE / rel: text for rel, text in compute().items()}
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
