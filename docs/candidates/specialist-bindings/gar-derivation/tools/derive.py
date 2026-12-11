"""Derive gar@1 -> gar@2 dispositions against admitted reference paths (FND-A48).

Read-only. It reads the pack's inputs (#362's files, carried byte-identical from its frozen
head e232eb9c into this tree by FND-L9) and the admitted ledgers from the checkout it runs in,
and prints one JSON document: the 123 -> 143 reconciliation, a per-row derivation of all 143
rows, and the residue grouped by concern. Every citation is `file:line` in the checkout. It
adds, edits and decides nothing.

The output depends only on its inputs: the pack files, the old receipt at `c908eca` (on
main) and the `semantics/` tree, which it records as `inputs.semantics_tree`. It records no
checkout head, so any checkout whose `semantics/` tree matches regenerates it byte-identically
(tests/test_derive_reproducible.py).

Usage (from a Quantum-L9/.github checkout with full history):
    python3 -I docs/candidates/specialist-bindings/gar-derivation/tools/derive.py \
        [--inputs WORKTREE|<commit>] [--old-receipt-ref c908eca]
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from collections import Counter
from pathlib import Path

import yaml

GAR1 = "l9.domain-consumer-binding/gar@1"
PACK = "docs/candidates/specialist-bindings"
OLD_RECEIPT = "docs/candidates/domain-projection-architecture-v1/evidence/migration_equivalence.json"
BOUND_GAR2 = [
    "l9.projection/architecture@1",
    "l9.projection/governance@1",
    "l9.projection/evidence-provenance@1",
    "l9.projection/contracts-conformance@2",
    "l9.projection/capabilities-dependencies@1",
    "l9.projection/strategic-value@1",
    "l9.projection/signals@1",
    "l9.projection/identity-attribution@1",
]
EXACT_ID = re.compile(r'\$\.invariants\[\?\(@\.id=="([^"]+)"\)\]')
# Removed rows whose node is a rule-bearing section of a canonical ledger (law, not catalog
# metadata or realization input). Judged by the node, listed here so the judgement is reviewable.
LAW_BEARING_REMOVED = {
    ("artifact_model", "$.authority_classes"),
    ("product_kinds", "$.kind_exception_model"),
    ("lifecycle", "$.global_rules"),
    ("lifecycle", "$.state_semantics"),
    ("lifecycle", "$.lifecycle_relations"),
    ("architecture_patterns", "$.validation_rules"),
    ("capabilities", "$.catalog_authority_boundaries"),
    ("capabilities", "$.state_dimension_rules"),
    ("capabilities", "$.effect_class_model"),
}


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], check=True, capture_output=True, text=True
    ).stdout


def line_of(path: str, needle: str) -> str:
    """`path:line` of the first line containing needle; fails loudly when absent."""
    for n, text in enumerate(Path(path).read_text().splitlines(), 1):
        if needle in text:
            return f"{path}:{n}"
    raise SystemExit(f"citation not found: {needle!r} in {path}")


def selector_line(profile_id: str, selector: str) -> str:
    """`file:line` of a selector inside the named profile block of projection_profiles.yaml."""
    path = "semantics/projection_profiles.yaml"
    lines = Path(path).read_text().splitlines()
    start = next(i for i, t in enumerate(lines) if t.strip() == f"- id: {profile_id}")
    for i in range(start + 1, len(lines)):
        if lines[i].startswith("- id: "):
            break
        if lines[i].strip() == f"- {selector}":
            return f"{path}:{i + 1}"
    raise SystemExit(f"selector {selector} not in {profile_id}")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument(
        "--inputs",
        default="WORKTREE",
        help="WORKTREE (default: the pack files in this checkout) or a commit to read them from",
    )
    ap.add_argument("--old-receipt-ref", default="c908eca")
    a = ap.parse_args()

    def pack_file(rel: str) -> str:
        if a.inputs == "WORKTREE":
            return Path(f"{PACK}/{rel}").read_text()
        return git("show", f"{a.inputs}:{PACK}/{rel}")

    rows_doc = json.loads(pack_file("evidence/gar_dispositions.json"))
    new = json.loads(pack_file("evidence/migration_equivalence.json"))
    old = json.loads(git("show", f"{a.old_receipt_ref}:{OLD_RECEIPT}"))
    gnew, gold = new["bindings"][GAR1], old["bindings"][GAR1]

    # 1. Reconciliation.
    o = {(m["source_class"], m["node"]) for m in gold["missing"]}
    n = {(m["source_class"], m["node"]) for m in gnew["missing"]}
    added_ids = sorted(
        {EXACT_ID.match(p).group(1) for _, p in n - o if EXACT_ID.match(p)}
    )
    introduced = {}
    for i in added_ids:
        c = git(
            "log",
            "--format=%H",
            "--reverse",
            "-S",
            f"id: {i}",
            "HEAD",
            "--",
            "semantics/invariants.yaml",
        ).split()[0]
        before = (
            subprocess.run(
                ["git", "merge-base", "--is-ancestor", c, a.old_receipt_ref],
                check=False,
            ).returncode
            == 0
        )
        introduced[i] = {
            "commit": c,
            "subject": git("log", "-1", "--format=%s", c).strip(),
            "after_old_receipt": not before,
        }
    reconciliation = {
        "old_receipt": {
            "ref": a.old_receipt_ref,
            "old_nodes": gold["old_nodes"],
            "new_nodes": gold["new_nodes"],
            "added": gold["added_count"],
            "undisposed": gold["missing_count"],
        },
        "regenerated": {
            "ref": a.inputs,
            "old_nodes": gnew["old_nodes"],
            "new_nodes": gnew["new_nodes"],
            "added": gnew["added_count"],
            "undisposed": gnew["missing_count"],
        },
        "plus": {
            "count": len(n - o),
            "by_source_class": dict(Counter(c for c, _ in n - o)),
        },
        "minus": {
            "count": len(o - n),
            "by_source_class": dict(Counter(c for c, _ in o - n)),
        },
        "explanation": (
            f"{len(added_ids)} invariant records added to semantics/invariants.yaml after the old "
            f"receipt; a gar@1 predecessor selects the whole ledger ($.invariants), so each adds "
            f"its record node to old_nodes and its 4 leaf fields (id, owner, scope, statement) to "
            f"the undisposed set: {gnew['old_nodes'] - gold['old_nodes']} old nodes, "
            f"{len(n - o)} undisposed rows"
        ),
        "invariants_added": introduced,
    }

    # 2. Admitted reference paths available to a gar binding.
    pp = yaml.safe_load(Path("semantics/projection_profiles.yaml").read_text())[
        "projection_profiles"
    ]
    by_id = {p["id"]: p for p in pp}
    exact = {}
    for pid in BOUND_GAR2:
        for s in ((by_id[pid].get("sources") or {}).get("invariants") or {}).get(
            "selectors"
        ) or []:
            m = EXACT_ID.fullmatch(s)
            if m:
                exact.setdefault(m.group(1), selector_line(pid, s))
    inv_ids = [
        i["id"]
        for i in yaml.safe_load(Path("semantics/invariants.yaml").read_text())[
            "invariants"
        ]
    ]
    contracts = yaml.safe_load(Path("semantics/contracts.yaml").read_text())[
        "contracts"
    ]
    cited = {i for c in contracts for i in c.get("source_invariants") or []}
    closure_users = [
        p["id"]
        for p in pp
        if any(
            "in $sources." in s
            for src in (p.get("sources") or {}).values()
            for s in (src or {}).get("selectors") or []
        )
    ]
    am_sel = sorted(
        {
            s.removeprefix("$.").split(".")[0].split("[")[0]
            for pid in BOUND_GAR2
            for s in (
                (by_id[pid].get("sources") or {}).get("authority_model") or {}
            ).get("selectors")
            or []
        }
    )
    mechanisms = {
        "exact_id_selector": {
            "declared": line_of("semantics/selector_model_v2.yaml", "equality_filter:"),
            "carries": "a record selected by exact id in a domain profile the binding requires or conditionally activates",
        },
        "reference_closure": {
            "declared": line_of(
                "semantics/selector_model_v2.yaml", "reference_closure:"
            ),
            "scope": line_of(
                "semantics/selector_model_v2.yaml",
                "reference_closure_admits_only_contracts_source_invariants_into_invariants_by_id",
            ),
            "one_hop": line_of(
                "semantics/selector_model_v2.yaml",
                "reference_closure_follows_exactly_one_hop",
            ),
            "used_by": closure_users,
            "used_by_a_gar2_bound_domain": sorted(set(closure_users) & set(BOUND_GAR2)),
        },
        "binding_selects_domain_profiles_only": line_of(
            "semantics/domain_consumer_bindings.yaml",
            "a_binding_selects_domain_projection_profiles_only",
        ),
    }
    coverage = {
        "invariants_in_ledger": len(inv_ids),
        "selected_by_exact_id_in_a_gar2_bound_domain": len(exact),
        "not_selected": [i for i in inv_ids if i not in exact],
        "cited_by_a_contract_and_not_selected": sorted(
            i for i in cited if i not in exact
        ),
        "authority_model_sections_selected_by_a_gar2_bound_domain": am_sel,
    }

    # 3. Per-row derivation.
    out_rows = []
    for r in rows_doc["rows"]:
        cls, node, prop = r["source_class"], r["node"], r["proposed_disposition"]
        m = EXACT_ID.match(node)
        rec = {"source_class": cls, "node": node, "proposed_at_362": prop}
        if prop == "carried":
            rec |= {
                "derived": "carried",
                "basis": f"exact_id_selector {exact.get(m.group(1)) if m else ''}".strip(),
            }
        elif cls == "invariants" and node == "$.invariants":
            rec |= {
                "derived": "unresolved",
                "group": "G1",
                "basis": (
                    f"{len(exact)} of {len(inv_ids)} ledger records are selected by exact id in "
                    f"gar@2's bound domains; the whole-ledger read reduces to the "
                    f"{len(inv_ids) - len(exact)} records listed in coverage.not_selected"
                ),
            }
        elif cls == "invariants" and m and m.group(1) in exact:
            rec |= {
                "derived": "carried",
                "basis": f"exact_id_selector {exact[m.group(1)]}",
            }
        elif cls == "invariants" and m:
            rec |= {
                "derived": "unresolved",
                "group": "G1",
                "basis": (
                    f"{m.group(1)}: no gar@2-bound domain selects it, and no contract cites it, "
                    f"so reference_closure (contracts.source_invariants only) cannot reach it"
                ),
            }
        elif prop == "unresolved" and cls == "contracts" and node == "$.derivation":
            rec |= {
                "derived": "removed",
                "basis": (
                    f"SC-004 derivation bookkeeping (source digest and count, "
                    f"{line_of('semantics/contracts.yaml', 'derivation:')}); not law; no successor needed"
                ),
            }
        elif prop == "unresolved" and cls == "repository_registry":
            rec |= {
                "derived": "unresolved",
                "group": "G3",
                "basis": (
                    "repository inventory and lifecycle; no gar@2-bound domain selects it; the "
                    "registry lifecycle is an open owner decision (Quantum-L9/.github#348)"
                ),
            }
        elif prop == "unresolved":
            rec |= {
                "derived": "unresolved",
                "group": "G1",
                "basis": "canonical rule section; no gar@2-bound domain selects it; reference_closure does not apply to this source class",
            }
        elif (cls, node) in LAW_BEARING_REMOVED:
            rec |= {
                "derived": "unresolved",
                "group": "G1",
                "basis": "rule-bearing section of a canonical ledger that architecture judgement reads; no admitted reference path from a gar@2-bound domain",
            }
        else:
            rec |= {"derived": "removed", "basis": r.get("rationale", "")[:160]}
        out_rows.append(rec)
    tally = Counter(r["derived"] for r in out_rows)

    print(
        json.dumps(
            {
                "schema": "fnd-a48.gar-derivation/v1",
                "admission": "not_granted",
                "inputs": {
                    "pack_ref": a.inputs,
                    "pack_origin": "e232eb9c1119b33a329f83a15db2805d8804c37c",
                    "old_receipt_ref": a.old_receipt_ref,
                    "semantics_tree": git("rev-parse", "HEAD:semantics").strip(),
                },
                "reconciliation": reconciliation,
                "mechanisms": mechanisms,
                "coverage": coverage,
                "tally": dict(sorted(tally.items())),
                "residue_groups": {
                    g: sorted(
                        {
                            f"{r['source_class']} {r['node']}"
                            for r in out_rows
                            if r.get("group") == g
                        }
                    )
                    for g in ("G1", "G3")
                },
                "disposition_semantics": {
                    "admitted_disposition_vocabulary": [],
                    "binding_coordinate": line_of(
                        "semantics/domain_consumer_bindings.yaml",
                        "coordinate: predecessor_migration_dispositions",
                    ),
                    "carried_by_reference_expressible": False,
                    "note": (
                        "No admitted record defines a migration disposition value; carried/removed/unresolved "
                        "are #362's proposal (G2)."
                    ),
                },
                "rows": out_rows,
            },
            indent=2,
            sort_keys=True,
        )
    )


if __name__ == "__main__":
    main()
