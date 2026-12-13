"""Read-only: verify each planner@2 candidate disposition names an admitted profile that selects that node.

usage: planner_retained.py <checkout>
"""

import json
import sys
from pathlib import Path

import yaml

root = Path(sys.argv[1])
ev = json.loads(
    (
        root / "docs/candidates/planner-binding/evidence/migration_dispositions.json"
    ).read_text("utf-8")
)
profiles = {
    p["id"]: p
    for p in yaml.safe_load(
        (root / "semantics/projection_profiles.yaml").read_text("utf-8")
    )["projection_profiles"]
}
ok = 0
for d in ev["dispositions"]:
    prof = profiles.get(d["retained_by"])
    sel = (
        (prof or {}).get("sources", {}).get(d["source_class"], {}).get("selectors", [])
    )
    hit = d["selector"] in sel and prof.get("consumer") == "strategic-planner"
    ok += hit
    print(
        "PASS" if hit else "FAIL", d["source_class"], d["node"], "->", d["retained_by"]
    )
print(
    f"{ok}/{len(ev['dispositions'])} retained by an admitted profile of consumer strategic-planner"
)
sys.exit(0 if ok == len(ev["dispositions"]) else 1)
