"""Auditor witness (Quantum-L9/.github#322, V348-VERIFY-1): ADR-044 / v3.47.0 still verifies.

Criterion (Foundation CTO): the verifier change that binds admission evidence to the approved
subject tree must leave the last clean admission passing. This runs the real CLI against the
repository's own history, with the v3.47.0 subject ADR-044 names
(stage-provider-bindings@2 + its v2 projection schema), and requires status `pass` with the
exact subject digest the owner confirmed. Fails closed: missing history or an unreadable result
is an error, never a skip.
"""

import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
CLI = (
    ROOT / ".claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py"
)
ADMISSION_MERGE = "95015fcb"  # merge of #302, which admitted v3.47.0 (ADR-044)
SUBJECT = {
    "schema": "l9.projection-admission-subject/v1",
    "projection_profiles": ["l9.projection/stage-provider-bindings@2"],
    "schemas": ["stage_provider_bindings_projection_v2.schema.yaml"],
}
CONFIRMED_DIGEST = (
    "sha256:1b5194cdce9f917e1ef1fdfb9d6bac1835ab1d235701af05ca48bd1ebd788184"
)


class V347StillVerifies(unittest.TestCase):
    def test_adr044_v347_passes_with_the_confirmed_digest(self):
        subprocess.run(
            ["git", "-C", str(ROOT), "cat-file", "-e", f"{ADMISSION_MERGE}^{{commit}}"],
            check=True,
        )
        with tempfile.TemporaryDirectory() as tmp:
            subject = Path(tmp) / "subject.json"
            subject.write_text(json.dumps(SUBJECT))
            done = subprocess.run(
                [
                    sys.executable,
                    str(CLI),
                    "--checkout",
                    str(ROOT),
                    "--subject",
                    str(subject),
                    "--release",
                    "v3.47.0",
                    "--main-ref",
                    "HEAD",
                ],
                capture_output=True,
                text=True,
                timeout=600,
                check=False,
            )
        result = json.loads(done.stdout)
        self.assertEqual(result.get("status"), "pass", result.get("gaps"))
        self.assertEqual(result.get("subject_digest"), CONFIRMED_DIGEST)
        self.assertEqual(done.returncode, 0, done.stderr[-500:])


if __name__ == "__main__":
    unittest.main()
