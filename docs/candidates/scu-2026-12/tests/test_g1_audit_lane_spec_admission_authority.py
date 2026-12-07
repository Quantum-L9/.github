"""Auditor check (Quantum-L9/.github#323, gate-sdk identity collision lane spec v2).

The spec argues against a rename because gate-sdk is admitted meaning, and cites ADR-026
as "accepted" / "accepted, immutable". ADR-026's own status is "Candidate for
semantic-foundation v3.29.0", and ADR-029 and ADR-030 state that the v3.29.0 delta is not
admitted by them. What admits the binding_catalog.yaml python-gate-node@1 record
(transport_technology: gate-sdk) and the technology record is ADR-041, which admits
binding-catalog@1 and technology-capabilities@1 as they stand in the approved tree. Main is
not uniformly admitted, so a spec written for an owner decision must name the authority
that actually admits what it calls admitted.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
SPEC = ROOT / "docs/candidates/semantic-identity-collision-v2/LANE_SPEC.md"
ADR_026 = next((ROOT / "docs/adr").glob("ADR-026-*.md"))


class AdmissionAuthorityIsAccurate(unittest.TestCase):
    def test_adr_026_is_still_a_candidate_record(self):
        self.assertRegex(
            ADR_026.read_text(), r"\*\*Status:\*\* Candidate for semantic-foundation"
        )

    def test_spec_does_not_call_adr_026_accepted(self):
        text = SPEC.read_text()
        self.assertIsNone(
            re.search(r"ADR-026[^.|]{0,40}\baccepted\b", text, re.IGNORECASE),
            "ADR-026 is a candidate record, not accepted",
        )

    def test_spec_names_adr_041_as_the_admitting_record(self):
        self.assertIn("ADR-041", SPEC.read_text())


if __name__ == "__main__":
    unittest.main()
