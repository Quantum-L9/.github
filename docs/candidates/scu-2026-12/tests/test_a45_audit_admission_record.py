"""Auditor check (Quantum-L9/.github#318, ADR-045, v3.48.0 admission record).

Binding criteria (directive SF-PR-AUDIT-2026-12-06, relayed by the Foundation CTO):
- the ADR records three distinct coordinates: subject tree, decision revision, HEAD;
- it states that the meaning of v3.49.0 and later is not admitted, since `main` (and
  therefore the commit that merges this record) carries a semantics tree other than
  the subject tree;
- it records a compatibility check of #303's consumers under the tighter census
  cardinalities (7 actors, 12 surfaces).
Fails closed: a missing ADR is an error, not a skip.
"""

import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
ADR = (
    ROOT
    / "docs/adr/ADR-045-admission-of-v3.48.0-chatgpt-actor-and-chatgpt-web-surface.md"
)
SUBJECT_TREE = "13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3"


def _text() -> str:
    return " ".join(ADR.read_text().split())


def _head_semantics_tree() -> str:
    out = subprocess.run(
        ["git", "-C", str(ROOT), "rev-parse", "HEAD:semantics"],
        capture_output=True,
        text=True,
        check=True,
    )
    return out.stdout.strip()


class AdmissionRecordCoordinates(unittest.TestCase):
    def test_three_distinct_coordinates(self):
        text = _text()
        self.assertIn(SUBJECT_TREE, text, "subject tree not recorded")
        self.assertRegex(
            text,
            re.compile(r"decision revision", re.IGNORECASE),
            "no decision-revision coordinate",
        )
        self.assertRegex(
            text,
            re.compile(r"\bHEAD\b"),
            "no HEAD coordinate distinct from the subject tree",
        )

    def test_later_semantics_declared_not_admitted(self):
        if _head_semantics_tree() == SUBJECT_TREE:
            return  # HEAD carries exactly the subject; nothing later to exclude
        self.assertRegex(
            _text(),
            re.compile(
                r"v3\.49(\.0)?\b[^.]*\b(not admitted|stays a candidate)", re.IGNORECASE
            ),
            "HEAD's semantics tree differs from the subject tree, but the ADR does not state "
            "that v3.49.0+ meaning is not admitted",
        )

    def test_consumer_cardinality_compatibility_recorded(self):
        self.assertRegex(
            _text(),
            re.compile(
                r"#303\b[^.]*consumer[^.]*(compatib|cardinalit)|"
                r"(compatib|cardinalit)[^.]*#303\b[^.]*consumer",
                re.IGNORECASE,
            ),
            "no compatibility check of #303 consumers under 7 actors / 12 surfaces",
        )


if __name__ == "__main__":
    unittest.main()
