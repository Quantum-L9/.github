#!/usr/bin/env python3
"""Apply the candidate pack's record appendices to a scratch semantics tree (rehearsal only).

usage: apply_records.py <pack-records-dir> <scratch-root>
"""

import sys
from pathlib import Path

records, root = Path(sys.argv[1]), Path(sys.argv[2])

pp = root / "semantics/projection_profiles.yaml"
text = pp.read_text("utf-8")
anchor = "\nprojection_engine_contract_ref:\n"
assert text.count(anchor) == 1, "projection anchor not unique"
block = (records / "projection_profiles.append.yaml").read_text("utf-8")
pp.write_text(text.replace(anchor, "\n" + block + anchor[1:]), "utf-8")

cp = root / "semantics/composition_profiles.yaml"
text = cp.read_text("utf-8")
assert text.rstrip("\n").endswith(
    "protocol: l9.payload-validation/source-class-dispatch@1"
), "composition tail unexpected"
cp.write_text(
    text + (records / "composition_profiles.append.yaml").read_text("utf-8"), "utf-8"
)
print("applied")
