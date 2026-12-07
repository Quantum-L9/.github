"""Auditor check (Quantum-L9/.github#326, SPV@2 authority_classes typing, CAND-A4 fix).

The fix types authority_classes.global_governance and canonical.meaning from the
authority_model source shape of semantics/domain_governance_projection.schema.yaml and
calls that document "domain-governance@2 (admitted at v3.47.0)". The document is
l9.schema/domain-governance-projection@1. It is admitted by ADR-033 (v3.36.0), which lists
it among the definitions it admits; ADR-044 (v3.47.0) admits only stage-provider-bindings@2
and its schema. Main is not uniformly admitted, so a type taken "only from admitted
grammar" must name the record that admits that grammar.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
GRAMMAR = "domain_governance_projection.schema.yaml"
RECORDS = (
    ROOT / "scripts/validate-semantics.py",
    ROOT / "docs/semantic-foundation/v3.55.0/README.md",
)


def _adr(number):
    return next((ROOT / "docs/adr").glob(f"ADR-{number}-*.md")).read_text()


class SameRecordGrammarAdmissionIsAccurate(unittest.TestCase):
    def test_adr_033_admits_the_grammar_document(self):
        text = _adr("033")
        self.assertRegex(
            text, r"\*\*Status:\*\* Accepted for semantic-foundation v3\.36\.0"
        )
        self.assertIn(GRAMMAR, text)

    def test_adr_044_does_not_admit_the_grammar_document(self):
        self.assertNotIn(GRAMMAR, _adr("044"))

    def test_records_do_not_misname_the_admitting_release(self):
        for path in RECORDS:
            text = path.read_text()
            with self.subTest(record=path.name):
                self.assertIsNone(
                    re.search(r"domain-governance@2", text),
                    "the grammar document is domain-governance-projection@1",
                )
                self.assertIsNone(
                    re.search(
                        r"domain[_-]governance[^\n]{0,120}admitted at v3\.47\.0", text
                    ),
                    "the grammar is admitted by ADR-033 (v3.36.0), not v3.47.0",
                )


if __name__ == "__main__":
    unittest.main()
