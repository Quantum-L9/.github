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


# The first main commit on which v3.45.0 is the newest release (it carries the v3.45.0
# record and the PR #280 change after it). Pinned so this regression stays valid after a
# newer release is admitted: on a later main, admitted_base would select that release.
PINNED_MAIN = "d0d292721046cc5e6e5083ee798aa652728d9af1"


def _pinned_tree() -> cac.Tree:
    present = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "-e", f"{PINNED_MAIN}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    if present.returncode != 0:
        raise AssertionError(
            f"{PINNED_MAIN} must be fetched with full history for this regression"
        )
    return cac.Tree(REPO, PINNED_MAIN)


class RealTree(unittest.TestCase):
    """The v3.45.0 case on this repository's own release records, at a pinned main."""

    def test_v3_45_0_readme_is_admitted(self) -> None:
        tree = _pinned_tree()
        self.assertEqual(cac.release_versions(tree)[-1], "v3.45.0")
        self.assertEqual(cac.release_status(tree, "v3.45.0"), "ADMITTED")
        self.assertEqual(cac.release_status(tree, "v3.44.0"), "ADMITTED")
        self.assertEqual(cac.release_status(tree, "v3.43.0"), "CANDIDATE")

    def test_every_release_record_resolves(self) -> None:
        # The working tree, not the pin: a release record added later must also resolve.
        tree = cac.Tree(REPO)
        # One more state is a resolution, not an error: a release whose decision packet main
        # carries while its admission evidence is pending delivery (no envelope in the tree,
        # no live reader). It is reported typed, UNRESOLVED (evidence_pending), and only for
        # that release. Any other unresolved release still fails here.
        for version in cac.release_versions(tree):
            try:
                status = cac.release_status(tree, version)
            except cac.InputError as exc:
                self.assertIn(f"UNRESOLVED {version} (evidence_pending)", str(exc))
                continue
            self.assertIn(status, ("ADMITTED", "CANDIDATE", "NOT_ADMITTED"), version)

    def test_named_admitted_base_resolves_to_v3_45_0(self) -> None:
        base = das.named_admitted_base(REPO, _pinned_tree(), "v3.45.0")
        self.assertEqual(base["release"], "v3.45.0")
        self.assertIsNotNone(base["admission_commit"])

    def test_v3_45_0_is_considered_before_any_older_base(self) -> None:
        # At the pin v3.45.0 is the newest release, so admitted_base must try it first;
        # any fallback to an older base is recorded in `tried`, never silent.
        base = das.admitted_base(REPO, _pinned_tree())
        if base["release"] != "v3.45.0":
            self.assertEqual(base["tried"][0]["release"], "v3.45.0", base["tried"])
            self.assertEqual(base["release"], "v3.44.0", base)


# A main commit after the v3.48.0 admission record (#335) merged. The v3.49.0 candidate
# (#315) merged before it, so the v3.48.0 admission commit 575ed15 carries v3.49.0's
# unadmitted semantics/; ADR-045 approves the tree of 62055483 only.
PINNED_V3_48_MAIN = "fd9b3b90e6df972c5e860bfb6f86b633179cf3b0"
V3_48_ADMISSION = "575ed15e534530ae9f94af3b50fbdd37a12535dc"
V3_48_SUBJECT = "62055483679ba84c9dc94a375a351f70e01a5939"
V3_48_TREE = "13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3"


class RealApprovedSubjectBase(unittest.TestCase):
    """ADR-045 on this repository: the base is v3.48.0's approved subject, not 575ed15."""

    def setUp(self) -> None:
        present = subprocess.run(
            [
                "git",
                "-C",
                str(REPO),
                "cat-file",
                "-e",
                f"{PINNED_V3_48_MAIN}^{{commit}}",
            ],
            capture_output=True,
            check=False,
        )
        if present.returncode != 0:
            raise AssertionError(
                f"{PINNED_V3_48_MAIN} must be fetched with full history for this check"
            )
        self.main = cac.Tree(REPO, PINNED_V3_48_MAIN)

    def test_named_and_automatic_bases_measure_from_the_approved_subject(self) -> None:
        candidate = cac.Tree(REPO, PINNED_V3_48_MAIN)
        for base in (
            das.named_admitted_base(REPO, self.main, "v3.48.0"),
            das.admitted_base(REPO, self.main),
        ):
            self.assertEqual(
                (base["release"], base["admission_commit"], base["subject_commit"]),
                ("v3.48.0", V3_48_ADMISSION, V3_48_SUBJECT),
            )
            self.assertEqual(base["admitted_semantics_tree"], V3_48_TREE)
            found = das.discover(REPO, base["tree"], candidate)
            self.assertEqual(
                found["identities"]["projection_profiles"]["new"],
                [
                    "l9.projection/auditor-execution@2",
                    "l9.projection/strategic-planner-value@2",
                ],
            )
            self.assertEqual(
                found["identities"]["composition_profiles"]["new"],
                ["l9.compose/strategic-planner-value@2"],
            )
            self.assertIn(
                "port_obligation_ir.schema.yaml", found["identities"]["schemas"]["new"]
            )


from _invocation import load_tests  # noqa: F401  one invocation per test

if __name__ == "__main__":
    unittest.main()
