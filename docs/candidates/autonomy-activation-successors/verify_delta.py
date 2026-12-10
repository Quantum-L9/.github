#!/usr/bin/env python3
"""Read-only structural check of the autonomy-activation successor candidate.

Checks a checkout that carries the candidate applied to semantics/ against a base ref
(doc 04 section 7, structural criteria only). It never edits anything and grants nothing.

usage: verify_delta.py --checkout <applied tree> --base <git ref without the candidate>

Exit 0 when every check holds, 1 otherwise. Each check prints PASS or FAIL.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

TC1, TC2 = (
    "l9.projection/technical-coordination@1",
    "l9.projection/technical-coordination@2",
)
OP2, OP3 = (
    "l9.projection/cursor-governance-operating-plane@2",
    "l9.projection/cursor-governance-operating-plane@3",
)
CTC1, CTC2 = (
    "l9.compose/technical-coordination@1",
    "l9.compose/technical-coordination@2",
)
TC_DELTA = {
    "vocabulary": ["$.terms.bounded_replanning"],
    "invariants": ['$.invariants[?(@.id=="L9-AUTONOMY-003")]'],
}
OP_DELTA = {
    "vocabulary": [
        "$.terms.decision_resolution_class",
        "$.terms.material_decision_escalation",
        "$.terms.bounded_replanning",
    ]
}
AUTONOMY_INVARIANTS = ("L9-AUTONOMY-001", "L9-AUTONOMY-002", "L9-AUTONOMY-003")
AUTONOMY_TERMS = (
    "decision_resolution_class",
    "material_decision_escalation",
    "bounded_replanning",
    "bounded_autonomy",
)
SCHEMAS = {
    "technical_coordination_v2_projection.schema.yaml": (
        "schema_id",
        "l9.projection.technical-coordination/v2",
    ),
    "technical_coordination_v2_composition.schema.yaml": (
        "schema_id",
        "l9.composed-projection.technical-coordination/v2",
    ),
    "cursor_governance_operating_plane_v3_projection.schema.yaml": (
        "properties.schema.const",
        "l9.projection.cursor-governance-operating-plane/v3",
    ),
}

failures: list[str] = []


def check(ok: bool, message: str) -> None:
    print(("PASS " if ok else "FAIL ") + message)
    if not ok:
        failures.append(message)


def at_base(root: Path, base: str, path: str) -> dict:
    raw = subprocess.run(
        ["git", "-C", str(root), "show", f"{base}:{path}"],
        capture_output=True,
        check=True,
    ).stdout
    return yaml.safe_load(raw)


def by_id(entries: list[dict], ident: str) -> dict:
    found = [e for e in entries if e.get("id") == ident]
    if len(found) != 1:
        raise SystemExit(f"FAIL {ident}: {len(found)} entries")
    return found[0]


def successor(pred: dict, succ: dict, delta: dict[str, list[str]], label: str) -> None:
    check(succ.get("successor_of") == pred["id"], f"{label} successor_of {pred['id']}")
    ps, ss = pred["sources"], succ["sources"]
    check(list(ps) == list(ss), f"{label} source classes equal predecessor's")
    for cls in ps:
        before, after = ps[cls]["selectors"], ss[cls]["selectors"]
        added = delta.get(cls, [])
        check(
            after == before + added,
            f"{label} {cls}: every predecessor selector kept in order, plus exactly {added}",
        )
    for key in ("class", "consumer", "forbidden", "payload_validation", "purpose"):
        check(succ.get(key) == pred.get(key), f"{label} {key} equals predecessor's")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout", required=True, type=Path)
    ap.add_argument("--base", required=True)
    args = ap.parse_args()
    root = args.checkout
    sem = root / "semantics"

    profiles = yaml.safe_load((sem / "projection_profiles.yaml").read_text("utf-8"))[
        "projection_profiles"
    ]
    base_profiles = at_base(root, args.base, "semantics/projection_profiles.yaml")[
        "projection_profiles"
    ]
    for ident in (TC1, OP2):
        check(
            by_id(profiles, ident) == by_id(base_profiles, ident), f"{ident} unchanged"
        )
    successor(by_id(profiles, TC1), by_id(profiles, TC2), TC_DELTA, TC2)
    successor(by_id(profiles, OP2), by_id(profiles, OP3), OP_DELTA, OP3)
    check(
        by_id(profiles, TC2)["output"]
        == {"schema": "l9.projection.technical-coordination/v2"},
        f"{TC2} output schema",
    )
    check(
        by_id(profiles, OP3)["output"]
        == {"schema": "l9.projection.cursor-governance-operating-plane/v3"},
        f"{OP3} output schema",
    )
    check(
        [p["id"] for p in profiles if p["id"] not in (TC2, OP3)]
        == [p["id"] for p in base_profiles],
        "no other projection profile added, removed or reordered",
    )

    comps = yaml.safe_load((sem / "composition_profiles.yaml").read_text("utf-8"))[
        "profiles"
    ]
    base_comps = at_base(root, args.base, "semantics/composition_profiles.yaml")[
        "profiles"
    ]
    c1, c2 = by_id(comps, CTC1), by_id(comps, CTC2)
    check(c1 == by_id(base_comps, CTC1), f"{CTC1} unchanged")
    same = {
        k: v for k, v in c1.items() if k not in ("id", "purpose", "composes", "output")
    }
    check(
        same
        == {
            k: v
            for k, v in c2.items()
            if k not in ("id", "purpose", "composes", "output")
        },
        f"{CTC2} accepts, merge_strategy, conflict_result, payload_validation equal {CTC1}",
    )
    check(c2["composes"] == {"projection_profile": TC2}, f"{CTC2} composes {TC2}")
    check(
        c2["output"] == {"schema": "l9.composed-projection.technical-coordination/v2"},
        f"{CTC2} output schema",
    )
    check(
        c2["purpose"] == c1["purpose"].replace(TC1, TC2),
        f"{CTC2} purpose is {CTC1}'s with the profile reference renumbered",
    )

    invariants = yaml.safe_load((sem / "invariants.yaml").read_text("utf-8"))[
        "invariants"
    ]
    base_inv = at_base(root, args.base, "semantics/invariants.yaml")["invariants"]
    for ident in AUTONOMY_INVARIANTS:
        check(by_id(invariants, ident) == by_id(base_inv, ident), f"{ident} unchanged")
    terms = yaml.safe_load((sem / "vocabulary.yaml").read_text("utf-8"))["terms"]
    base_terms = at_base(root, args.base, "semantics/vocabulary.yaml")["terms"]
    for term in AUTONOMY_TERMS:
        check(terms[term] == base_terms[term], f"term {term} unchanged")

    manifest = (sem / "generic_compiler_manifest.yaml").read_text("utf-8")
    for name, (field, expected) in SCHEMAS.items():
        doc = yaml.safe_load((sem / name).read_text("utf-8"))
        value = doc
        for part in field.split("."):
            value = value[part]
        check(value == expected, f"{name} {field} == {expected}")
        check(f"  - {name}\n" in manifest, f"{name} registered in artifact_schemas")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
