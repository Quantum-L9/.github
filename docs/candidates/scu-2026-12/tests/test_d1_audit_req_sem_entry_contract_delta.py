"""Auditor check (Quantum-L9/.github#330, REQ-SEM step 6, requirement_model@2 candidate).

SUCCESSOR.md states what @2 preserves from @1 and what it adds. A successor may change
the requirement entry contract, but the change must be stated: a key of @1's
requirement_entry_contract that @2 drops, or that moves between required and optional,
is a material change to what a requirement must carry. Each such key must be named, in
backticks, on a line of SUCCESSOR.md that also names `requirement_entry_contract`.
"""

import re
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LANE = ROOT / "docs/candidates/req-sem-v1"


def roles(contract: dict) -> dict[str, str]:
    out = {key: "required" for key in contract.get("required", [])}
    out.update({key: "optional" for key in contract.get("optional", [])})
    return out


class EntryContractDeltaTest(unittest.TestCase):
    def test_every_entry_contract_change_is_stated(self):
        v1 = yaml.safe_load((ROOT / "semantics/requirement_model.yaml").read_text())
        cand = yaml.safe_load(
            (LANE / "requirement_model_v2.candidate.yaml").read_text()
        )
        before = roles(v1["requirement_entry_contract"])
        after = roles(cand["successor_document"]["requirement_entry_contract"])
        changed = sorted(k for k, role in before.items() if after.get(k) != role)
        lines = [
            line
            for line in (LANE / "SUCCESSOR.md").read_text().splitlines()
            if "`requirement_entry_contract`" in line
        ]
        for key in changed:
            with self.subTest(key=key, v1=before[key], v2=after.get(key, "dropped")):
                self.assertTrue(
                    any(re.search(rf"`{re.escape(key)}`", line) for line in lines),
                    f"SUCCESSOR.md does not state the change to `{key}`",
                )


if __name__ == "__main__":
    unittest.main()
