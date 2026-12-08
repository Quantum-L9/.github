"""Independent audit checks for lane F6 (campaign scu-2026-12):
architecture_patterns successor candidate (preconditions and forbidden).

Contributed by the auditor of Quantum-L9/.github#313 (L9-AUDIT-001). These are
verification criteria for docs/candidates/scu-2026-12/F6-*.md|yaml, never
product implementation. The producer resolves a failure only by correcting the
candidate evidence until the check passes; the checks must not be weakened,
skipped or deleted.

Ground truth comes from semantics/architecture_patterns.yaml at the
candidate's declared authority revision (``git show``), never from the
candidate's own claims.

    python3 -m unittest discover -s docs/candidates/scu-2026-12/tests -v
"""

import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LANE = ROOT / "docs/candidates/scu-2026-12"
DOC = LANE / "F6-architecture-patterns-successor.md"
CANDIDATE = LANE / "F6-architecture-patterns-successor.candidate.yaml"
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7,
         "eight": 8, "nine": 9, "ten": 10, "eleven": 11, "twelve": 12}


def authority_sha():
    sha = yaml.safe_load(CANDIDATE.read_text(encoding="utf-8"))["authority_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", str(sha)):
        raise AssertionError("F6 candidate declares no 40-hex authority_revision")
    return sha


def admitted_patterns():
    text = subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{authority_sha()}:semantics/architecture_patterns.yaml"],
        check=True, capture_output=True, text=True,
    ).stdout
    patterns = yaml.safe_load(text)["patterns"]
    return patterns["items"] if isinstance(patterns, dict) else patterns


def number(token):
    return int(token) if token.isdigit() else WORDS[token.lower()]


class F6CompleteRecordCount(unittest.TestCase):
    def test_complete_record_count_claims_are_true(self):
        """A record is complete when it declares both `preconditions` and
        `forbidden` (ARCH-PATTERN-004 and -006). Every count of complete
        records stated in the F6 evidence and candidate must equal the true
        count at the authority revision."""
        truth = sum(1 for p in admitted_patterns() if "preconditions" in p and "forbidden" in p)
        pattern = re.compile(
            r"\b(?:Only\s+)?(\d+|[A-Za-z]+)\s+(?:records\s+are\s+complete|complete\s+(?:`@1`\s+)?records)\b"
        )
        claims = []
        for path in (DOC, CANDIDATE):
            text = re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))
            for m in pattern.finditer(text):
                token = m.group(1)
                if token.isdigit() or token.lower() in WORDS:
                    claims.append((path.name, m.group(0), number(token)))
        self.assertTrue(claims, "no complete-record count found in the F6 evidence")
        for name, phrase, value in claims:
            with self.subTest(file=name, phrase=phrase):
                self.assertEqual(value, truth, f"{name}: '{phrase}' but {truth} records are complete")


if __name__ == "__main__":
    unittest.main()
