"""Independent audit checks for lane F1 (campaign scu-2026-12): bounded
reference-closure selector successor.

Contributed by the auditor of Quantum-L9/.github#312 (L9-AUDIT-001). These are
verification criteria for docs/candidates/scu-2026-12/F1-*.md|yaml, never
product implementation. The producer resolves a failure only by correcting the
candidate evidence until the check passes; the checks must not be weakened,
skipped or deleted.

Ground truth comes from the admitted files at the candidate's declared
authority revision (``git show``), never from the candidate's own claims.

    python3 -m unittest discover -s docs/candidates/scu-2026-12/tests -v
"""

import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LANE = ROOT / "docs/candidates/scu-2026-12"
DOC = LANE / "F1-reference-closure-successor.md"
SELECTOR = LANE / "F1-selector-model-successor.candidate.yaml"
SCHEMA = "semantics/strategic_planner_value_projection.schema.yaml"


def authority_sha():
    sha = yaml.safe_load(SELECTOR.read_text(encoding="utf-8"))["authority_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", str(sha)):
        raise AssertionError("F1 selector candidate declares no 40-hex authority_revision")
    return sha


def show(path):
    return subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{authority_sha()}:{path}"],
        check=True, capture_output=True, text=True,
    ).stdout


def f1_8_section():
    text = DOC.read_text(encoding="utf-8")
    m = re.search(r"^## F1-8\b.*?(?=^## )", text, re.S | re.M)
    if not m:
        raise AssertionError("F1 evidence has no F1-8 section")
    return m.group(0)


def enclosing_top_level_property(lines, lineno):
    """Name of the schema's top-level `properties` member containing *lineno* (1-based)."""
    for i in range(lineno - 1, -1, -1):
        m = re.fullmatch(r"  ([A-Za-z_][A-Za-z0-9_]*):", lines[i])
        if m:
            return m.group(1)
    return None


class F1ScopeBoundCitations(unittest.TestCase):
    def test_f1_8_invariant_record_pin_citations_are_inside_invariants(self):
        """F1-8 says the @1 schemas pin scope/owner 'on every invariant record' and
        cites spans of strategic_planner_value_projection.schema.yaml as examples.
        Each cited span must lie inside the schema's `invariants` member and pin
        `scope: const: global` and `owner: const: Quantum-L9/.github`."""
        section = f1_8_section()
        m = re.search(
            r"on\s+every\s+invariant\s+record\s+\(for\s+example\s+`strategic_planner_value_projection\.schema\.yaml:(\d+)-(\d+)`(.*?)\)",
            section, re.S,
        )
        self.assertIsNotNone(m, "F1-8 invariant-record pin claim not found")
        spans = [(int(m.group(1)), int(m.group(2)))]
        spans += [(int(a), int(b)) for a, b in re.findall(r":(\d+)-(\d+)", m.group(3))]
        lines = show(SCHEMA).splitlines()
        for a, b in spans:
            with self.subTest(span=f"{a}-{b}"):
                owner = enclosing_top_level_property(lines, a)
                self.assertEqual(
                    owner, "invariants",
                    f"{SCHEMA}:{a}-{b} is inside `{owner}`, not an invariant record",
                )
                body = "\n".join(lines[a - 1:b])
                self.assertRegex(body, r"scope:\s*\n\s*const: global")
                self.assertRegex(body, r"owner:\s*\n\s*const: Quantum-L9/\.github")


if __name__ == "__main__":
    unittest.main()
