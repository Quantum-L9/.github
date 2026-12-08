"""D7: targeted local validation and full-suite CI evidence are separate obligations.

check_admission_closure.py runs the native validator, `make validate` and `make check` itself
(targeted local validation). It never runs `make test`, the full suite: that obligation is met
only by GitHub's records of a CI run bound to the exact candidate commit and tree, the required
workflow path and blob, the required job and step, and one run id and attempt. Each test moves
one fact of that evidence and names the outcome it must produce.
"""

import copy
import json
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac
from test_check_admission_closure import (
    CANDIDATE,
    CI_BLOB,
    CI_REQUIREMENT,
    FIRST_ADMISSION,
    _Fixture,
    ci_evidence,
)

STEP = cac.CI_DEFAULT_REQUIREMENT["step"]
JOB = cac.CI_DEFAULT_REQUIREMENT["job"]


def _step(evidence, name=STEP):
    return next(s for s in evidence["jobs"]["jobs"][0]["steps"] if s["name"] == name)


class _CI(_Fixture):
    def ci(self, evidence, requirement=CI_REQUIREMENT):
        return cac.ci_verification(self.repo.root, evidence, requirement)

    def head(self):
        return self.repo.git("rev-parse", "HEAD")


class SeparateObligations(_CI):
    """(a) Each obligation is reported on its own; neither stands in for the other."""

    def test_both_obligations_are_reported_separately(self):
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "pass")
        self.assertEqual(
            report["local_validation"]["gates"],
            ["validate-semantics.py", "make validate", "make check"],
        )
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertIn("make test", report["ci_verification"]["obligation"])
        self.assertEqual(report["verdict"], "ADMITTED")

    def test_local_failure_does_not_touch_the_ci_obligation(self):
        self.repo.write("scripts/make_check", "1")
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "fail")
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertEqual(report["verdict"], "REGISTERED")

    def test_green_local_validation_does_not_satisfy_the_full_suite(self):
        report = self.verdict(ci_evidence=None)
        self.assertEqual(report["local_validation"]["status"], "pass")
        self.assertEqual(report["ci_verification"]["status"], "unresolved")
        self.assertEqual(report["verdict"], "REGISTERED")


class Binding(_CI):
    """(b) Satisfied evidence names subject, workflow, scope and coordinates."""

    def test_satisfied_binding_carries_every_coordinate(self):
        evidence = ci_evidence(self.repo.root)
        result = self.ci(evidence)
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        tree = self.repo.git("rev-parse", "HEAD^{tree}")
        self.assertEqual(result["subject"], {"commit": self.head(), "tree": tree})
        binding = result["binding"]
        self.assertEqual(binding["head_sha"], self.head())
        self.assertEqual(binding["tree"], tree)
        self.assertEqual(binding["run_id"], evidence["run"]["id"])
        self.assertEqual(binding["run_attempt"], 1)
        self.assertEqual(binding["workflow_repository"], "Quantum-L9/l9-ci-core")
        self.assertEqual(binding["workflow_path"], ".github/workflows/org-ci.yml")
        self.assertEqual(binding["workflow_blob"], CI_BLOB)
        self.assertEqual(binding["job_id"], evidence["jobs"]["jobs"][0]["id"])
        self.assertEqual(result["requirement"]["job"], JOB)
        self.assertEqual(result["requirement"]["step"], STEP)
        self.assertEqual(
            binding["conclusions"],
            {"run": "success", "job": "success", "step": "success"},
        )

    def test_tree_mismatch_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["run"]["head_commit"]["tree_id"] = "0" * 40
        self.assertEqual(self.ci(evidence)["status"], "not_satisfied")

    def test_other_repository_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["run"]["repository"]["full_name"] = "Quantum-L9/other"
        self.assertEqual(self.ci(evidence)["status"], "not_satisfied")

    def test_jobs_from_another_attempt_are_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["run_attempt"] = 2
        result = self.ci(evidence)
        self.assertEqual(result["status"], "unresolved")
        self.assertIn("not bound to run", result["reasons"][0])

    def test_jobs_from_another_run_are_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["run_id"] += 1
        self.assertEqual(self.ci(evidence)["status"], "unresolved")

    def test_no_declared_workflow_blob_is_unresolved(self):
        result = self.ci(ci_evidence(self.repo.root), requirement={})
        self.assertEqual(result["status"], "unresolved")
        self.assertIn("--ci-workflow-blob", result["reasons"][0])

    def test_workflow_in_this_repository_is_checked_against_the_candidate_blob(self):
        self.repo.write(".github/workflows/suite.yml", "name: suite\n")
        self.repo.commit("add suite workflow")
        blob = self.repo.git("rev-parse", "HEAD:.github/workflows/suite.yml")
        requirement = {
            "workflow_repository": cac.REPOSITORY,
            "workflow_path": ".github/workflows/suite.yml",
            "workflow_blob": blob,
        }
        evidence = ci_evidence(self.repo.root, path=".github/workflows/suite.yml")
        evidence["workflow_definition"] = {
            "repository": cac.REPOSITORY,
            "ref": self.head(),
            "content": {
                "type": "file",
                "path": ".github/workflows/suite.yml",
                "sha": blob,
            },
        }
        self.assertEqual(self.ci(evidence, requirement)["status"], "satisfied")
        # A required blob the candidate does not carry is another workflow, whatever the
        # evidence says.
        stale = "1" * 40
        evidence["workflow_definition"]["content"]["sha"] = stale
        result = self.ci(evidence, dict(requirement, workflow_blob=stale))
        self.assertEqual(result["status"], "not_satisfied")
        self.assertIn("candidate blob", result["reasons"][0])


class NegativeWitnesses(_CI):
    """(c) Every insufficient run keeps the full-suite obligation open."""

    def assert_outcome(self, evidence, status, needle=None):
        result = self.ci(evidence)
        self.assertEqual(result["status"], status, result["reasons"])
        if needle:
            self.assertIn(needle, " ".join(result["reasons"]))
        report = self.verdict(ci_evidence=evidence)
        self.assertEqual(report["ci_verification"]["status"], status)
        self.assertEqual(report["verdict"], "REGISTERED")
        return result

    def test_green_run_for_a_superseded_head_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        self.repo.write("notes.txt", "a later commit\n")
        self.repo.commit("supersede the evaluated head")
        self.assert_outcome(
            evidence, "not_satisfied", "superseded or unrelated revision"
        )

    def test_green_run_from_a_different_workflow_path_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root, path=".github/workflows/other.yml")
        self.assert_outcome(evidence, "not_satisfied", "different workflow")

    def test_green_run_from_a_different_workflow_blob_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["workflow_definition"]["content"]["sha"] = "2" * 40
        self.assert_outcome(evidence, "not_satisfied", "definition blob")

    def test_green_run_from_a_different_workflow_repository_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["workflow_definition"]["repository"] = "someone/else"
        self.assert_outcome(evidence, "not_satisfied", "definition repository")

    def test_skipped_suite_step_is_a_partial_scope_and_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        _step(evidence)["conclusion"] = "skipped"
        self.assert_outcome(evidence, "unresolved", "partial scope")

    def test_missing_suite_step_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        job = evidence["jobs"]["jobs"][0]
        job["steps"] = [s for s in job["steps"] if s["name"] != STEP]
        self.assert_outcome(evidence, "unresolved", "not covered exactly once")

    def test_missing_required_job_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["name"] = "gitleaks"
        self.assert_outcome(evidence, "unresolved", "not covered exactly once")

    def test_truncated_jobs_record_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["total_count"] = 3
        self.assert_outcome(evidence, "unresolved", "incomplete")

    def test_missing_run_is_unresolved(self):
        result = self.ci(None)
        self.assertEqual(result["status"], "unresolved")
        self.assertIn("no CI evidence", result["reasons"][0])
        evidence = ci_evidence(self.repo.root)
        del evidence["run"]
        self.assert_outcome(evidence, "unresolved", "incomplete")

    def test_failed_run_is_failed(self):
        evidence = ci_evidence(self.repo.root, conclusion="failure")
        evidence["jobs"]["jobs"][0]["conclusion"] = "failure"
        _step(evidence)["conclusion"] = "failure"
        self.assert_outcome(evidence, "failed", "concluded failure")

    def test_failed_suite_step_is_failed(self):
        evidence = ci_evidence(self.repo.root)
        _step(evidence)["conclusion"] = "failure"
        self.assert_outcome(evidence, "failed", "step concluded failure")

    def test_timed_out_job_is_failed(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["conclusion"] = "timed_out"
        self.assert_outcome(evidence, "failed", "timed_out")

    def test_cancelled_run_is_unresolved_not_failed(self):
        evidence = ci_evidence(self.repo.root, conclusion="cancelled")
        self.assert_outcome(evidence, "unresolved", "cancelled")

    def test_run_in_progress_is_unresolved(self):
        evidence = ci_evidence(self.repo.root, status="in_progress", conclusion=None)
        job = evidence["jobs"]["jobs"][0]
        job["status"], job["conclusion"] = "in_progress", None
        _step(evidence)["status"], _step(evidence)["conclusion"] = "in_progress", None
        self.assert_outcome(evidence, "unresolved", "in_progress")

    def test_job_in_progress_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        job = evidence["jobs"]["jobs"][0]
        job["status"], job["conclusion"] = "in_progress", None
        self.assert_outcome(evidence, "unresolved", "in_progress")

    def test_cli_without_ci_evidence_reports_unresolved_obligation(self):
        out = subprocess.run(
            [sys.executable, cac.__file__, "--checkout", str(self.repo.root),
             "--subject", str(self._subject()), "--require", "admitted"],
            capture_output=True, text=True, check=False,
        )  # fmt: skip
        self.assertEqual(out.returncode, 1, out.stderr)
        report = json.loads(out.stdout)
        self.assertEqual(report["verdict"], "REGISTERED")
        self.assertEqual(report["ci_verification"]["status"], "unresolved")

    def test_unreadable_ci_evidence_file_is_unresolved_exit_two(self):
        bad = self.tmp / "bad.json"
        bad.write_text("{not json")
        code = cac.main(
            ["--checkout", str(self.repo.root), "--subject", str(self._subject()),
             "--ci-evidence", str(bad), "--ci-workflow-blob", CI_BLOB]
        )  # fmt: skip
        self.assertEqual(code, 2)
        other = self.tmp / "other.json"
        other.write_text(json.dumps({"schema": "something/else"}))
        code = cac.main(
            ["--checkout", str(self.repo.root), "--subject", str(self._subject()),
             "--ci-evidence", str(other), "--ci-workflow-blob", CI_BLOB]
        )  # fmt: skip
        self.assertEqual(code, 2)


class PreMerge(_CI):
    """(d) Pre-merge readiness needs only the candidate's own run, never a post-merge one."""

    def test_released_candidate_ahead_of_main_needs_no_main_evidence(self):
        self.rebuild(status=CANDIDATE)
        main = self.head()
        self.repo.write("notes.txt", "pull request commit\n")
        self.repo.git("add", "notes.txt")
        self.repo.git("commit", "-q", "-m", "pull request head, not on main")
        head = self.head()
        self.assertNotEqual(head, main)
        evidence = ci_evidence(self.repo.root, event="pull_request")
        report = self.verdict(
            cac.load_subject(self._subject(FIRST_ADMISSION)), ci_evidence=evidence
        )
        self.assertEqual(
            report["verdict"], "RELEASED_CANDIDATE", json.dumps(report, indent=1)
        )
        self.assertEqual(report["main_revision"], main)
        self.assertEqual(report["ci_verification"]["binding"]["head_sha"], head)
        self.assertEqual(report["ci_verification"]["binding"]["event"], "pull_request")


class NeverRunsTheFullSuite(_CI):
    """(e) The script runs no `make test` and no test runner, by any route."""

    def setUp(self):
        super().setUp()
        self.calls = []
        real = cac.subprocess.run

        def record(args, *a, **kw):
            self.calls.append([str(x) for x in args])
            return real(args, *a, **kw)

        cac.subprocess.run = record
        self.addCleanup(setattr, cac.subprocess, "run", real)

    def assert_no_suite(self):
        self.assertTrue(self.calls)
        for argv in self.calls:
            joined = " ".join(argv)
            self.assertFalse(
                argv[0] == "make" and cac.CI_SUITE_TARGET in argv[1:], joined
            )
            self.assertNotIn("pytest", joined)
            self.assertNotIn("validate-starters", joined)
        makes = [a[-1] for a in self.calls if a[0] == "make"]
        self.assertEqual(makes, list(cac.MAKE_GATES))

    def test_evaluate_runs_no_full_suite(self):
        # A failing `make test` in the checkout is never observed: only CI evidence counts.
        self.repo.write("scripts/make_test", "1")
        report = self.verdict()
        self.assertEqual(report["verdict"], "ADMITTED")
        self.assertNotIn("test", report["make"])
        self.assert_no_suite()

    def test_cli_runs_no_full_suite(self):
        self.repo.write("scripts/make_test", "1")
        code = cac.main(
            ["--checkout", str(self.repo.root), "--subject", str(self._subject()),
             *self.ci_args(), "--require", "admitted"]
        )  # fmt: skip
        self.assertEqual(code, 0)
        self.assert_no_suite()

    def test_full_suite_is_not_a_local_gate(self):
        self.assertNotIn(cac.CI_SUITE_TARGET, cac.MAKE_GATES)


class ExistingCallers(_CI):
    """(f) Existing positional calls, report keys and importers keep working."""

    def test_positional_evaluate_signature_is_unchanged(self):
        report = cac.evaluate(
            self.repo.root,
            cac.load_subject(self._subject()),
            "origin/main",
            None,
            None,
            None,
            None,
        )
        # Without CI evidence the full-suite obligation is open, not passed.
        self.assertEqual(report["verdict"], "REGISTERED")
        self.assertEqual(report["ci_verification"]["status"], "unresolved")
        for key in ("validator", "make", "release", "admission", "registration"):
            self.assertIn(key, report)
        self.assertEqual(report["make"]["status"], "pass")
        self.assertEqual(sorted(k for k in report["make"] if k != "status"),
                         sorted(cac.MAKE_GATES))  # fmt: skip

    def test_importers_share_the_module(self):
        import discover_admission_subject as discover
        import verify_admission_evidence as vae

        self.assertIs(vae.cac, cac)
        self.assertTrue(callable(discover.discover))

    def test_ci_evidence_is_not_mutated(self):
        evidence = ci_evidence(self.repo.root)
        before = copy.deepcopy(evidence)
        self.ci(evidence)
        self.assertEqual(evidence, before)


if __name__ == "__main__":
    import unittest

    unittest.main()
