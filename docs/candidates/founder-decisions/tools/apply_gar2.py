"""Layer l9.domain-consumer-binding/gar@2 onto a scratch checkout (FND-L9 combined apply).

Run after docs/candidates/planner-binding/tools/candidate.py apply --variant B has applied
strategic-planner@2 and the successor-aware RC-034 resolution to the same scratch checkout.
Appends the gar@2 candidate (docs/candidates/specialist-bindings/gar2_binding.candidate.yaml)
before `validation_rules:` and adds its id to DOMAIN_BINDING_IDS. Writes only under --checkout.

    python3 docs/candidates/founder-decisions/tools/apply_gar2.py --checkout SCRATCH
"""

from __future__ import annotations

import argparse
from pathlib import Path

REPO = Path(__file__).resolve().parents[4]
CANDIDATE = REPO / "docs/candidates/specialist-bindings/gar2_binding.candidate.yaml"
GAR2 = "l9.domain-consumer-binding/gar@2"
PLANNER2 = "l9.domain-consumer-binding/strategic-planner@2"
MSG_OLD = (
    '"must declare exactly the seven v1 bindings and the claude-code@2 and '
    'strategic-planner@2 successors once each"'
)
MSG_NEW = (
    '"must declare exactly the seven v1 bindings and the claude-code@2, '
    'strategic-planner@2 and gar@2 successors once each"'
)


def replace_once(text: str, old: str, new: str, label: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(
            f"FAIL: {label}: expected exactly one anchor, found {text.count(old)}"
        )
    return text.replace(old, new, 1)


def block() -> str:
    lines = CANDIDATE.read_text("utf-8").splitlines()
    out = []
    for i, line in enumerate(lines):
        out.append(("- " if i == 0 else "  ") + line if line else line)
    return "\n".join(out) + "\n"


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--checkout", type=Path, required=True)
    a = ap.parse_args()
    bindings = a.checkout / "semantics/domain_consumer_bindings.yaml"
    validator = a.checkout / "scripts/validate-semantics.py"
    catalog = bindings.read_text("utf-8")
    if GAR2 in catalog:
        raise SystemExit(f"FAIL: {GAR2} already present")
    catalog = replace_once(
        catalog,
        "\nvalidation_rules:\n",
        "\n" + block() + "validation_rules:\n",
        "catalog anchor",
    )
    code = validator.read_text("utf-8")
    code = replace_once(
        code,
        f'    "{PLANNER2}",\n)\n',
        f'    "{PLANNER2}",\n    "{GAR2}",\n)\n',
        "DOMAIN_BINDING_IDS",
    )
    code = replace_once(code, MSG_OLD, MSG_NEW, "inventory message")
    bindings.write_text(catalog, "utf-8")
    validator.write_text(code, "utf-8")


if __name__ == "__main__":
    main()
