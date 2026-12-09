"""Auditor check (Quantum-L9/.github#330, REQ-SEM census, docs/candidates/req-sem-v1/CENSUS.md).

The census marks its citations [V], "verified by reading the cited lines", on origin/main
aa10386. A [V] line citation must name the line that carries the cited key. For each key
below, every census occurrence of the key is followed by its line citation; that number
must equal the line on which the key is declared in the cited file. A range citation for a
contract must start at the contract's `- id:` line.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CENSUS = ROOT / "docs/candidates/req-sem-v1/CENSUS.md"
CITATION = re.compile(r"`(?:[\w./-]*):(\d+)(?:-\d+)?`")

KEYS = (
    (
        "semantics/conformance_model.yaml",
        "system_under_test_must_not_define_expected_result",
    ),
    (
        "semantics/conformance_model.yaml",
        "unresolved_semantics_do_not_compile_to_false_conformance",
    ),
    (
        "semantics/conformance_model.yaml",
        "conformance_evidence_does_not_grant_authority",
    ),
    ("semantics/contracts.yaml", "- id: l9.contract/independent-audit@1"),
)


def declared_line(path: str, key: str) -> int:
    for number, line in enumerate((ROOT / path).read_text().splitlines(), 1):
        if line.strip().startswith(key):
            return number
    raise AssertionError(f"{key} is not declared in {path}")


class CensusCitationTest(unittest.TestCase):
    def test_cited_line_is_the_declaring_line(self):
        text = CENSUS.read_text()
        for path, key in KEYS:
            want = declared_line(path, key)
            needle = key.removeprefix("- id: ")
            hits = [m.end() for m in re.finditer(re.escape(needle), text)]
            self.assertTrue(hits, f"census does not cite {needle}")
            for end in hits:
                cited = CITATION.search(text, end, end + 80)
                if cited is None:
                    continue
                with self.subTest(key=needle, at=text.count("\n", 0, end) + 1):
                    self.assertEqual(int(cited.group(1)), want)


if __name__ == "__main__":
    unittest.main()
