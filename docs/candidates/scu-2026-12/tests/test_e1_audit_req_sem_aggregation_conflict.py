"""Auditor check (Quantum-L9/.github#330, REQ-SEM step 6, constraint 9 / R5-10).

acceptance_aggregation.cases partitions the hard result over three facts about the
resolved closure: an applicable hard requirement is unsupported, one is unverified or
has unresolved applicability, and a same-identity conflict is present (R6-4). The
candidate treats a same-identity conflict as its own condition (the unresolved case
names it). Unless every hard case states whether a conflict is present, a closure with
a conflict falls into a case that ignores it: all supported plus a conflict matches
both the admissible and the unresolved case, and unsupported plus a conflict is
decided inadmissible, which is the unstated inadmissible-over-unresolved order that
the UNKNOWN case exists to avoid. Each hard case must therefore name
same_identity_conflict.
"""

import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
CANDIDATE = ROOT / "docs/candidates/req-sem-v1/requirement_model_v2.candidate.yaml"
SOFT_RESULT = "does_not_change_the_hard_result"


class AggregationConflictPartition(unittest.TestCase):
    def test_every_hard_case_states_the_same_identity_conflict_condition(self):
        doc = yaml.safe_load(CANDIDATE.read_text(encoding="utf-8"))
        cases = doc["successor_document"]["acceptance_aggregation"]["cases"]
        hard = [c for c in cases if c["result"] != SOFT_RESULT]
        self.assertTrue(hard, "no hard aggregation cases")
        self.assertTrue(
            any("same_identity_conflict" in c["case"] for c in hard),
            "no case names the same-identity conflict condition",
        )
        for case in hard:
            with self.subTest(case=case["case"]):
                self.assertIn("same_identity_conflict", case["case"])


if __name__ == "__main__":
    unittest.main()
