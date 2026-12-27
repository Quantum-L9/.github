"""Release status parsing: case-insensitive admitted forms, fail-closed on anything else.

Regression for v3.45.0, whose README declares `Release status: **admitted additive
successor**`. The old parser accepted only `Status: **ADMITTED ...**` in upper case, so it
read v3.45.0 as not admitted and selected v3.44.0 as the admitted base without saying so.
"""

import subprocess
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
import discover_admission_subject as das
from test_check_admission_closure import _Fixture

REPO = Path(__file__).resolve().parents[4]
README = "docs/semantic-foundation/v1.0.0/README.md"

# Every status form used on main (lane spec docs/candidates/admission-status-parser-v1).
ADMITTED_FORMS = (
    "Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-025, 2026-11-08).",
    (
        "Release status: **admitted additive successor** (ADR-042, 2026-11-21). Admission "
        "takes effect at the `main` commit that merges the pull request carrying ADR-042."
    ),
    "Status: **admitted additive successor** (ADR-001, 2026-11-08).",
    "Release status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-001, 2026-11-08).",
    "RELEASE STATUS: **Admitted**",
)
CANDIDATE_FORMS = (
    "Status: **ADDITIVE SUCCESSOR CANDIDATE**",
    "Status: **ADDITIVE SUCCESSOR CANDIDATE**.",
    "Status: **CORRECTIVE SUCCESSOR CANDIDATE**",
    "Status: **REGISTRY-ONLY SUCCESSOR CANDIDATE**",
    "Status: **REPLACEMENT CANDIDATE / RELEASE-READY**",
    "Status: **SUCCESSOR CANDIDATE WITH ONE DECLARED MAJOR BREAK**",
    "Release status: **additive successor candidate**",
)
NOT_ADMITTED_FORMS = (
    "Status: **NOT ADMITTED**",
    "Release status: **not admitted**",
    "Status: **PENDING** owner decision",
    "Release status: pending admission",
    "Status: not yet ADMITTED",
    "Status: WITHDRAWN (was ADMITTED in error)",
)
UNRECOGNISED_FORMS = (
    "Status: **RELEASED**",
    "Release status: **final**",
    "Status: **ADMITTED? NO**",
    "Status: admitted",  # no bold label: not a recognised admitted form
    "Status: **ADMITTED-ISH**",
)
# An admitted label contradicted on the same line is ambiguous, never admitted.
CONTRADICTED_FORMS = (
    "Status: **ADMITTED ADDITIVE SUCCESSOR** candidate only",
    "Release status: **admitted additive successor**, pending owner review",
    "Status: **admitted** (not admitted until merge)",
    # Contradicted inside the bold label itself, by words outside the not-admitted list.
    "Status: **admitted but revoked**",
    "Release status: **ADMITTED THEN RESCINDED**",
    "Status: **admitted additive successor revoked**",
    # An admitted label contradicted by a not-admitted word inside the label itself.
    "Status: **admitted but withdrawn**",
    "Status: **ADMITTED, superseded**",
    "Release status: **admitted pending review**",
)


class ClassifyStatusLine(unittest.TestCase):
    def test_admitted_forms_in_any_case_and_either_label(self) -> None:
        for line in ADMITTED_FORMS:
            self.assertEqual(cac.classify_status_line(line), "ADMITTED", line)

    def test_candidate_forms_are_never_admitted(self) -> None:
        for line in CANDIDATE_FORMS:
            self.assertEqual(cac.classify_status_line(line), "CANDIDATE", line)

    def test_not_admitted_and_pending_forms_are_never_admitted(self) -> None:
        for line in NOT_ADMITTED_FORMS:
            self.assertEqual(cac.classify_status_line(line), "NOT_ADMITTED", line)

    def test_unrecognised_status_fails_closed(self) -> None:
        for line in UNRECOGNISED_FORMS:
            with self.assertRaisesRegex(cac.InputError, "UNRESOLVED", msg=line):
                cac.classify_status_line(line)

    def test_contradicted_admitted_label_fails_closed(self) -> None:
        for line in CONTRADICTED_FORMS:
            with self.assertRaisesRegex(cac.InputError, "UNRESOLVED", msg=line):
                cac.classify_status_line(line)

    def test_quoted_words_do_not_contradict_an_admitted_label(self) -> None:
        line = 'Status: **ADMITTED ADDITIVE SUCCESSOR** (owner: "admit the candidate").'
        self.assertEqual(cac.classify_status_line(line), "ADMITTED")


class ReleaseStatusInTree(_Fixture):
    def status(self, text: str) -> str:
        self.repo.write(README, text)
        return cac.release_status(cac.Tree(self.repo.root), "v1.0.0")

    def test_lowercase_release_status_label_is_admitted(self) -> None:
        self.assertEqual(
            self.status(
                "# v\nRelease status: **admitted additive successor** (ADR-001).\n"
            ),
            "ADMITTED",
        )

    def test_first_status_line_decides(self) -> None:
        self.assertEqual(
            self.status(
                "# v\nStatus: **ADDITIVE SUCCESSOR CANDIDATE**\n\n"
                "Release status: **admitted additive successor**\n"
            ),
            "CANDIDATE",
        )

    def test_missing_status_line_fails_closed(self) -> None:
        with self.assertRaisesRegex(cac.InputError, "no status line"):
            self.status("# v1.0.0\n\nNo status here.\n")

    def test_unrecognised_status_fails_closed(self) -> None:
        with self.assertRaisesRegex(cac.InputError, "UNRESOLVED"):
            self.status("# v\nStatus: **RELEASED**\n")

    def test_missing_readme_is_missing(self) -> None:
        self.assertEqual(
            cac.release_status(cac.Tree(self.repo.root), "v9.9.9"), "MISSING"
        )


class AdmittedBaseSelection(_Fixture):
    def add_invariant(self, ident: str) -> None:
        self.repo.write(
            "semantics/invariants.yaml",
            self.repo.read("semantics/invariants.yaml")
            + f"- id: {ident}\n  statement: {ident} holds\n  scope: global\n  owner: o\n",
        )

    def main_tree(self) -> cac.Tree:
        return cac.Tree(self.repo.root, "origin/main")

    def test_lowercase_release_status_label_is_the_admitted_base(self) -> None:
        # The v3.45.0 shape: an admitted successor whose README uses the other label.
        self.add_invariant("L9-Y-001")
        self.repo.adr(2, "v1.1.0", ["L9-Y-001"])
        self.repo.release(
            "v1.1.0",
            "**admitted additive successor** (ADR-002, 2026-11-21).",
            label="Release status",
        )
        commit = self.repo.commit("admit v1.1.0")
        base = das.admitted_base(self.repo.root, self.main_tree())
        self.assertEqual(
            (base["release"], base["admission_commit"]), ("v1.1.0", commit), base
        )

    def test_unrecognised_status_stops_selection_instead_of_falling_back(self) -> None:
        self.add_invariant("L9-Y-001")
        self.repo.adr(2, "v1.1.0", ["L9-Y-001"])
        self.repo.release("v1.1.0", "**RELEASED** (ADR-002, 2026-11-21).")
        self.repo.commit("v1.1.0 with an unrecognised status")
        # v1.0.0 is still a verifiable admitted release; it must not be chosen silently.
        with self.assertRaisesRegex(cac.InputError, "UNRESOLVED.*v1.1.0"):
            das.admitted_base(self.repo.root, self.main_tree())

    def test_contradicted_admitted_label_stops_selection_instead_of_falling_back(
        self,
    ) -> None:
        self.add_invariant("L9-Y-001")
        self.repo.adr(2, "v1.1.0", ["L9-Y-001"])
        self.repo.release("v1.1.0", "**admitted but withdrawn** (ADR-002, 2026-11-21).")
        self.repo.commit("v1.1.0 with a contradicted admitted label")
        # Not NOT_ADMITTED: v1.0.0 must not be chosen silently.
        with self.assertRaisesRegex(cac.InputError, "UNRESOLVED.*v1.1.0"):
            das.admitted_base(self.repo.root, self.main_tree())

    def test_candidate_successor_leaves_the_prior_admitted_base(self) -> None:
        self.add_invariant("L9-Y-001")
        self.repo.release("v1.1.0", "**ADDITIVE SUCCESSOR CANDIDATE**")
        self.repo.commit("candidate v1.1.0")
        base = das.admitted_base(self.repo.root, self.main_tree())
        self.assertEqual(base["release"], "v1.0.0")

    def test_cli_reports_unresolved_status(self) -> None:
        self.repo.release("v1.1.0", "**RELEASED**")
        self.repo.commit("v1.1.0 with an unrecognised status")
        done = subprocess.run(
            [
                sys.executable,
                str(Path(das.__file__)),
                "--checkout",
                str(self.repo.root),
                "--main-ref",
                "origin/main",
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertNotEqual(done.returncode, 0)
        self.assertIn('"status": "UNRESOLVED"', done.stdout)
        self.assertIn("UNRESOLVED release status", done.stdout)


from _invocation import load_tests  # noqa: F401  one invocation per test

if __name__ == "__main__":
    unittest.main()
