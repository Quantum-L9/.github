"""check_admission_closure.py, run as a script, reports every InputError as UNRESOLVED.

Run as __main__, the script's own InputError is __main__.InputError, while
discover_admission_subject raises check_admission_closure.InputError (a second copy of the
module). `except InputError` in main() then misses it: the CLI dies with a traceback and
exit 1 (the "verdict below --require" code) instead of exit 2 and verdict UNRESOLVED.
Lane spec admission-status-parser-v1, objective 2: "All three CLIs report that as UNRESOLVED."
"""

import json
import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
from test_check_admission_closure import _Fixture

SCRIPT = Path(cac.__file__)


class ClosureCliUnresolved(_Fixture):
    def run_cli(self, *extra: str) -> subprocess.CompletedProcess:
        subject = self.repo.root.parent / "subject.json"
        subject.write_text(
            json.dumps({"schema": cac.SUBJECT_SCHEMA, "invariants": ["L9-Y-001"]})
        )
        return subprocess.run(
            [
                sys.executable,
                str(SCRIPT),
                "--checkout",
                str(self.repo.root),
                "--subject",
                str(subject),
                "--main-ref",
                "origin/main",
                *extra,
            ],
            capture_output=True,
            text=True,
            check=False,
        )

    def assert_unresolved(self, done: subprocess.CompletedProcess, needle: str) -> None:
        self.assertNotIn("Traceback", done.stderr, done.stderr)
        self.assertEqual(done.returncode, 2, done.stderr)
        report = json.loads(done.stdout)
        self.assertEqual(report["verdict"], "UNRESOLVED", report)
        self.assertIn(needle, report["reason"])

    def test_unrecognised_status_on_the_default_base_is_unresolved(self) -> None:
        self.repo.release("v1.1.0", "**RELEASED** (ADR-002, 2026-11-21).")
        self.repo.commit("v1.1.0 with an unrecognised status")
        self.assert_unresolved(self.run_cli(), "UNRESOLVED release status")

    def test_named_base_that_is_not_admitted_is_unresolved(self) -> None:
        self.repo.release("v1.1.0", "**ADDITIVE SUCCESSOR CANDIDATE**")
        self.repo.commit("candidate v1.1.0")
        self.assert_unresolved(
            self.run_cli("--admitted-base", "v1.1.0"), "is not ADMITTED"
        )


if __name__ == "__main__":
    unittest.main()


from _invocation import load_tests  # noqa: F401  one invocation per test
