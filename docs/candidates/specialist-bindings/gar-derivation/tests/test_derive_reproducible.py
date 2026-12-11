"""gar_derivation.json regenerates byte-identically from its inputs (FND-L9 item 5).

Runs tools/derive.py in a clean interpreter from the repository root and compares its
stdout with the committed gar_derivation.json byte for byte. The derivation is valid only
against the `semantics/` tree it records (L9-COORD-001): when the checkout's tree differs,
the test fails and names both trees, so the derivation is regenerated rather than silently
treated as current. Missing history (the old receipt at c908eca) is an error, not a skip.

Run from the repository root:
    python3 -m unittest discover -s docs/candidates/specialist-bindings/gar-derivation/tests
"""

from __future__ import annotations

import json
import subprocess
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
PACK = HERE.parent
ROOT = Path(
    subprocess.run(
        ["git", "-C", str(HERE), "rev-parse", "--show-toplevel"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()
)
COMMITTED = PACK / "gar_derivation.json"
TOOL = PACK / "tools" / "derive.py"


class DeriveReproducible(unittest.TestCase):
    def test_regenerates_byte_identically(self) -> None:
        committed = COMMITTED.read_bytes()
        recorded = json.loads(committed)["inputs"]["semantics_tree"]
        current = subprocess.run(
            ["git", "rev-parse", "HEAD:semantics"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        ).stdout.strip()
        self.assertEqual(
            current,
            recorded,
            f"semantics/ tree {current} differs from the derivation's {recorded}: "
            "regenerate gar_derivation.json with tools/derive.py",
        )
        run = subprocess.run(
            [sys.executable, "-I", str(TOOL)],
            cwd=ROOT,
            check=False,
            capture_output=True,
        )
        self.assertEqual(run.returncode, 0, run.stderr.decode("utf-8", "replace"))
        self.assertEqual(run.stdout, committed)

    def test_records_no_checkout_head(self) -> None:
        inputs = json.loads(COMMITTED.read_bytes())["inputs"]
        self.assertNotIn("checkout_head", inputs)
        self.assertEqual(inputs["pack_ref"], "WORKTREE")


if __name__ == "__main__":
    unittest.main()
