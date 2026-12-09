"""Auditor check (Quantum-L9/.github#282, action pin bumps).

A workflow pins each action to a full commit sha and names the version in a comment.
That comment, and any prose comment in the same file naming the action at a version,
is the reviewer's only statement of what the sha is. In particular a zizmor
suppression justified by "vX.Y.Z (the latest ...)" rests on that version. After a
bump, every version named for an action in a workflow file must be a version the file
actually pins for that action; a stale version leaves a security suppression justified
by a premise about a release the file no longer uses.
"""

import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
WORKFLOWS = ROOT / ".github/workflows"
PIN = re.compile(r"uses:\s*([\w.-]+/[\w.-]+)@([0-9a-f]{40})\b(.*)$")
VERSION = re.compile(r"\bv(\d+\.\d+\.\d+)\b")


class ActionPinVersionComments(unittest.TestCase):
    def test_named_versions_match_the_pinned_version(self):
        files = sorted(WORKFLOWS.glob("*.y*ml"))
        self.assertTrue(files, "no workflow files found")
        for path in files:
            lines = path.read_text(encoding="utf-8").splitlines()
            pinned: dict[str, set[str]] = {}
            for line in lines:
                m = PIN.search(line)
                if m and "#" in m.group(3):
                    found = VERSION.findall(m.group(3))
                    if len(found) == 1:
                        pinned.setdefault(m.group(1), set()).add(found[0])
            for action, versions in pinned.items():
                with self.subTest(file=path.name, action=action, check="one version"):
                    self.assertEqual(len(versions), 1, sorted(versions))
                short = action.split("/", 1)[1]
                for number, line in enumerate(lines, 1):
                    comment = line.split("#", 1)[1] if "#" in line else ""
                    if short not in comment and short not in line:
                        continue
                    for version in VERSION.findall(comment):
                        with self.subTest(file=f"{path.name}:{number}", action=action):
                            self.assertIn(version, versions)


if __name__ == "__main__":
    unittest.main()
