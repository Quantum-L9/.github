"""Auditor check (FND-348, operator corrective directive item 1; ADR-045, v3.48.0).

A release record must not contradict itself or its admitting ADR. v3.48.0's
RELEASE_VALIDATION.md said "Status: ADMITTED ADDITIVE SUCCESSOR (ADR-045)" on its status
line while its "## Admission state" section still said "Not admitted. No owner decision
...", the text it carried as a candidate before ADR-045.

For every release whose RELEASE_VALIDATION.md has both a status line and an
"## Admission state" section:
- an ADMITTED status names exactly one ADR; the section opens "Admitted by" that same
  ADR, never "Not admitted", and the ADR file exists and is "Accepted for
  semantic-foundation <that version>";
- a status that is not ADMITTED has a section opening "Not admitted".
Fails closed: a release directory set that yields no checked record is an error, not a
skip.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RELEASES = ROOT / "docs/semantic-foundation"
ADRS = ROOT / "docs/adr"
STATUS = re.compile(r"^Status: \*\*(?P<label>[^*]+)\*\*(?P<rest>.*)$", re.MULTILINE)
ADR_REF = re.compile(r"\bADR-(\d{3})\b")


def _admission_state(text: str) -> str | None:
    match = re.search(
        r"^## Admission state\n(?P<body>.*?)(?=^## |\Z)", text, re.MULTILINE | re.DOTALL
    )
    return " ".join(match.group("body").split()) if match else None


def inconsistencies(version: str, text: str) -> list[str]:
    """Every contradiction between a record's status line, its admission state and its ADR."""
    status = STATUS.search(text)
    state = _admission_state(text)
    if status is None or state is None:
        return []
    label = status.group("label")
    admitted = "ADMITTED" in label and "not admitted" not in status.group(0).lower()
    problems: list[str] = []
    if not admitted:
        if not state.startswith("Not admitted"):
            problems.append(
                f"{version}: status {label!r} but admission state {state[:60]!r}"
            )
        return problems
    adrs = sorted(set(ADR_REF.findall(status.group(0))))
    if len(adrs) != 1:
        return [f"{version}: ADMITTED status must name exactly one ADR, names {adrs}"]
    adr = adrs[0]
    if not state.startswith(f"Admitted by ADR-{adr}"):
        problems.append(
            f"{version}: status admits by ADR-{adr} but admission state reads {state[:60]!r}"
        )
    if re.search(r"\bNot admitted\b|\bNo owner decision\b", state):
        problems.append(f"{version}: admission state still denies admission")
    files = sorted(ADRS.glob(f"ADR-{adr}-*.md"))
    if len(files) != 1:
        problems.append(f"{version}: ADR-{adr} is not exactly one file under docs/adr")
    elif f"Accepted for semantic-foundation {version}." not in files[0].read_text():
        problems.append(f"{version}: ADR-{adr} does not accept {version}")
    return problems


def _records() -> dict[str, str]:
    return {
        p.parent.name: p.read_text()
        for p in sorted(RELEASES.glob("v*/RELEASE_VALIDATION.md"))
    }


class ReleaseAdmissionStateMatchesItsAdr(unittest.TestCase):
    def test_every_release_record_agrees_with_its_status_and_adr(self):
        records = _records()
        checked = [
            v
            for v, text in records.items()
            if STATUS.search(text) and _admission_state(text) is not None
        ]
        for version in ("v3.48.0", "v3.55.0", "v3.56.0"):
            self.assertIn(version, checked, f"the {version} record must be checked")
        problems = [p for v, text in records.items() for p in inconsistencies(v, text)]
        self.assertEqual(problems, [])

    def test_the_pre_fix_v348_contradiction_is_caught(self):
        stale = (
            "# Release Validation v3.48.0\n"
            "Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-045, 2026-12-06).\n"
            "## Admission state\n"
            "Not admitted. No owner decision has been given for this subject.\n"
        )
        self.assertTrue(inconsistencies("v3.48.0", stale))

    def test_a_candidate_claiming_admission_is_caught(self):
        stale = (
            "Status: **ADDITIVE SUCCESSOR CANDIDATE** (not admitted).\n"
            "## Admission state\n"
            "Admitted by ADR-045 on 2026-12-06.\n"
        )
        self.assertTrue(inconsistencies("v3.49.0", stale))

    def test_an_admission_by_the_wrong_adr_is_caught(self):
        wrong = (
            "Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-045, 2026-12-06).\n"
            "## Admission state\n"
            "Admitted by ADR-044 on 2026-12-06.\n"
        )
        self.assertTrue(inconsistencies("v3.48.0", wrong))


if __name__ == "__main__":
    unittest.main()
