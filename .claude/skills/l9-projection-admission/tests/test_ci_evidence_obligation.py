"""D7: targeted local validation and full-suite CI evidence are separate obligations.

check_admission_closure.py runs the native validator, `make validate` and `make check` itself
(targeted local validation). It never runs `make test`, the full suite: that obligation is met
only by GitHub's records of a CI run bound to the exact candidate (commit and tree, or for a
pull-request run a merge of exactly current main and the candidate), the workflow definition
(path at a workflow commit on its repository's main), the full test scope, and one run id and
attempt. Each test moves one fact of that evidence and names the outcome it must produce. All
evidence is injected; nothing here reaches the network.
"""

import base64
import copy
import hashlib
import io
import json
import random
import subprocess
import sys
import unittest
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac
from test_check_admission_closure import (
    CANDIDATE,
    CI_BLOB,
    CI_CORE_SHA,
    CI_PASS_LINE,
    CI_REQUIREMENT,
    FIRST_ADMISSION,
    REAL_CI_EVIDENCE,
    _Fixture,
    ci_evidence,
    ci_log,
)

STEP = cac.CI_DEFAULT_REQUIREMENT["step"]
JOB = cac.CI_DEFAULT_REQUIREMENT["job"]


def _step(evidence, name=STEP):
    return next(s for s in evidence["jobs"]["jobs"][0]["steps"] if s["name"] == name)


def _relog(evidence, **kwargs):
    kwargs.setdefault("revision", evidence["run"]["head_sha"])
    evidence["job_log"]["text"] = ci_log(**kwargs)
    return evidence


class _CI(_Fixture):
    def ci(self, evidence, requirement=CI_REQUIREMENT):
        return cac.ci_verification(self.repo.root, evidence, requirement, self.main())

    def head(self):
        return self.repo.git("rev-parse", "HEAD")

    def main(self):
        return self.repo.git("rev-parse", "origin/main")

    def assert_outcome(self, evidence, status, needle=None):
        result = self.ci(evidence)
        self.assertEqual(result["status"], status, result["reasons"])
        if needle:
            self.assertIn(needle, " ".join(result["reasons"]))
        self.assertEqual(
            result["receipt"]["result"],
            {"satisfied": "PASS", "failed": "FAIL"}.get(status, "UNKNOWN"),
        )
        report = self.verdict(ci_evidence=evidence)
        self.assertEqual(report["ci_verification"]["status"], status)
        if status != "satisfied":
            self.assertEqual(report["verdict"], "REGISTERED")
        return result


class SeparateObligations(_CI):
    """(a) Each obligation is reported on its own; they compose, neither substitutes."""

    def test_both_obligations_are_reported_separately(self):
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "pass")
        self.assertEqual(
            report["local_validation"]["gates"],
            ["validate-semantics.py", "make check"],
        )
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertIn("make test", report["ci_verification"]["obligation"])
        self.assertEqual(report["unresolved_obligations"], [])
        self.assertEqual(report["verdict"], "ADMITTED")

    def test_local_failure_is_not_covered_by_green_ci(self):
        self.repo.write("scripts/make_check", "1")
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "fail")
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertEqual(report["verdict"], "REGISTERED")

    def test_validator_failure_is_not_covered_by_green_ci(self):
        self.repo.write("scripts/exit_code", "1")
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "fail")
        self.assertEqual(report["verdict"], "REGISTERED")

    def test_green_local_validation_does_not_satisfy_the_full_suite(self):
        report = self.verdict(ci_evidence=None)
        self.assertEqual(report["local_validation"]["status"], "pass")
        self.assertEqual(report["ci_verification"]["status"], "unresolved")
        self.assertEqual(report["unresolved_obligations"], ["ci_verification"])
        self.assertEqual(report["verdict"], "REGISTERED")


class Binding(_CI):
    """(b) Satisfied evidence names subject, workflow, scope and coordinates."""

    def test_satisfied_binding_carries_every_coordinate(self):
        evidence = ci_evidence(self.repo.root)
        result = self.ci(evidence)
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        tree = self.repo.git("rev-parse", "HEAD^{tree}")
        self.assertEqual(result["subject"]["commit"], self.head())
        self.assertEqual(result["subject"]["tree"], tree)
        binding = result["binding"]
        self.assertEqual(binding["head_sha"], self.head())
        self.assertEqual(binding["tree"], tree)
        self.assertEqual(binding["tested_revision"], self.head())
        self.assertEqual(binding["tested_tree"], tree)
        self.assertEqual(binding["run_id"], evidence["run"]["id"])
        self.assertEqual(binding["run_attempt"], 1)
        self.assertEqual(binding["job_id"], evidence["jobs"]["jobs"][0]["id"])
        self.assertEqual(binding["workflow_repository"], "Quantum-L9/l9-ci-core")
        self.assertEqual(binding["workflow_path"], ".github/workflows/org-ci.yml")
        self.assertEqual(binding["workflow_sha"], CI_CORE_SHA)
        self.assertEqual(binding["workflow_blob"], CI_BLOB)
        self.assertEqual(
            binding["test_scope"],
            {
                "mode": "required",
                "contract": "v2",
                "phases": ["setup", "validate", "check", "test"],
            },
        )
        self.assertTrue(binding["test_scope_digest"].startswith("sha256:"))
        self.assertTrue(binding["log_sha256"].startswith("sha256:"))
        self.assertEqual(
            binding["conclusions"],
            {"run": "success", "job": "success", "step": "success"},
        )

    def test_receipt_is_a_validation_receipt_bound_to_the_candidate(self):
        result = self.ci(ci_evidence(self.repo.root))
        receipt = result["receipt"]
        self.assertEqual(receipt["receipt_type"], "l9.receipt/validation@1")
        self.assertEqual(receipt["result"], "PASS")
        self.assertEqual(receipt["candidate_ref"], self.head())
        self.assertEqual(receipt["exact_subject_ref"]["candidate_commit"], self.head())
        self.assertEqual(receipt["governing_coordinates"]["workflow_sha"], CI_CORE_SHA)
        self.assertEqual(
            receipt["receipt_identity"],
            f"ci:{cac.REPOSITORY}/run/47720747346/attempt/1/job/146307590193",
        )
        self.assertEqual(
            receipt["receipt_digest"],
            cac.digest({k: v for k, v in receipt.items() if k != "receipt_digest"}),
        )

    def test_tree_mismatch_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["run"]["head_commit"]["tree_id"] = "0" * 40
        self.assert_outcome(evidence, "not_satisfied", "not the candidate tree")

    def test_other_repository_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        evidence["run"]["repository"]["full_name"] = "Quantum-L9/other"
        self.assert_outcome(evidence, "not_satisfied")

    def test_jobs_from_another_attempt_are_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["run_attempt"] = 2
        self.assert_outcome(evidence, "unresolved", "not bound to run")

    def test_jobs_from_another_run_are_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["jobs"]["jobs"][0]["run_id"] += 1
        self.assert_outcome(evidence, "unresolved", "not bound to run")

    def test_push_run_that_tested_another_revision_is_not_satisfied(self):
        evidence = _relog(ci_evidence(self.repo.root), revision="3" * 40)
        self.assert_outcome(evidence, "not_satisfied", "not the candidate")

    def test_workflow_in_this_repository_is_checked_against_the_candidate_blob(self):
        self.repo.write(".github/workflows/suite.yml", "name: suite\n")
        self.repo.commit("add suite workflow")
        blob = self.repo.git("rev-parse", "HEAD:.github/workflows/suite.yml")
        requirement = {
            "workflow_repository": cac.REPOSITORY,
            "workflow_path": ".github/workflows/suite.yml",
            "log_scope": "",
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
        del evidence["workflow_ancestry"]
        _relog(evidence, core="", pass_line="ok")
        result = self.ci(evidence, requirement)
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        # A blob the candidate does not carry is another workflow, whatever the evidence says.
        evidence["workflow_definition"]["content"]["sha"] = "1" * 40
        result = self.ci(evidence, requirement)
        self.assertEqual(result["status"], "not_satisfied")
        self.assertIn("candidate blob", result["reasons"][0])


class NegativeWitnesses(_CI):
    """(c) Every insufficient run keeps the full-suite obligation open."""

    # --- revision
    def test_green_run_for_a_superseded_head_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        self.repo.write("notes.txt", "a later commit\n")
        self.repo.commit("supersede the evaluated head")
        self.assert_outcome(
            evidence, "not_satisfied", "superseded or unrelated revision"
        )

    def test_green_run_at_an_unrelated_sha_is_not_satisfied(self):
        evidence = ci_evidence(self.repo.root)
        other = "5" * 40
        evidence["run"]["head_sha"] = other
        evidence["jobs"]["jobs"][0]["head_sha"] = other
        self.assert_outcome(
            evidence, "not_satisfied", "superseded or unrelated revision"
        )

    # --- workflow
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

    def test_workflow_sha_not_on_core_main_is_not_satisfied(self):
        for state in ("diverged", "behind"):
            evidence = ci_evidence(self.repo.root)
            evidence["workflow_ancestry"]["status"] = state
            self.assert_outcome(evidence, "not_satisfied", "is not on")

    def test_missing_ancestry_record_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        del evidence["workflow_ancestry"]
        self.assert_outcome(evidence, "unresolved", "workflow_ancestry")

    def test_ancestry_record_for_another_commit_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["workflow_ancestry"]["base_commit"]["sha"] = "6" * 40
        self.assert_outcome(evidence, "unresolved", "compares")

    def test_log_reporting_another_workflow_commit_is_not_satisfied(self):
        evidence = _relog(ci_evidence(self.repo.root), core="7" * 40)
        self.assert_outcome(evidence, "not_satisfied", "workflow commit")

    def test_log_without_workflow_commit_is_unresolved(self):
        evidence = _relog(ci_evidence(self.repo.root), core="")
        self.assert_outcome(evidence, "unresolved", "workflow commit")

    # --- scope
    def test_narrower_phases_are_not_satisfied(self):
        line = "repository verification: PASS (required; v2; setup + validate + check)"
        evidence = _relog(ci_evidence(self.repo.root), pass_line=line)
        self.assert_outcome(evidence, "not_satisfied", "phases not run: test")

    def test_non_required_mode_is_not_satisfied(self):
        line = CI_PASS_LINE.replace("required", "migration")
        evidence = _relog(ci_evidence(self.repo.root), pass_line=line)
        self.assert_outcome(evidence, "not_satisfied", "not required")

    def test_scoped_test_phase_is_not_satisfied(self):
        extra = ["pr-test-scope: run 3 affected test files"]
        evidence = _relog(ci_evidence(self.repo.root), extra=extra)
        self.assert_outcome(evidence, "not_satisfied", "scoped")

    def test_skipped_test_phase_is_not_satisfied(self):
        extra = ["phase test skipped: scope: no affected tests"]
        evidence = _relog(ci_evidence(self.repo.root), extra=extra)
        self.assert_outcome(evidence, "not_satisfied", "skipped")

    def test_full_test_phase_scope_line_is_accepted(self):
        extra = ["pr-test-scope: full test phase (no scope applies)"]
        evidence = _relog(ci_evidence(self.repo.root), extra=extra)
        self.assert_outcome(evidence, "satisfied")

    def test_a_record_of_the_scope_base_does_not_narrow_the_scope(self):
        # F-448-1: Core's "record only" line says how the base was proven, not what ran.
        for name, line in BASE_RECORDS.items():
            with self.subTest(name):
                evidence = _relog(ci_evidence(self.repo.root), extra=[line])
                self.assert_outcome(evidence, "satisfied")

    def test_a_subset_line_is_refused_beside_or_dressed_as_a_base_record(self):
        for name, extra in SUBSET_LINES.items():
            with self.subTest(name):
                evidence = _relog(ci_evidence(self.repo.root), extra=extra)
                self.assert_outcome(evidence, "not_satisfied", "scoped")

    def test_log_without_a_pass_line_is_unresolved(self):
        evidence = _relog(ci_evidence(self.repo.root), pass_line="something else")
        self.assert_outcome(evidence, "unresolved", "PASS lines")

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

    # --- missing, expired
    def test_missing_run_is_unresolved(self):
        result = self.ci(None)
        self.assertEqual(result["status"], "unresolved")
        self.assertIn("no CI evidence", result["reasons"][0])
        self.assertEqual(result["receipt"]["result"], "UNKNOWN")
        evidence = ci_evidence(self.repo.root)
        del evidence["run"]
        self.assert_outcome(evidence, "unresolved", "incomplete")

    def test_expired_log_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        del evidence["job_log"]
        self.assert_outcome(evidence, "unresolved", "expired or unavailable")

    def test_log_of_another_job_is_unresolved(self):
        evidence = ci_evidence(self.repo.root)
        evidence["job_log"]["job_id"] = 1
        self.assert_outcome(evidence, "unresolved", "not job")

    # --- conclusions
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

    # --- command line
    def run_cli(self, *extra):
        return subprocess.run(
            [sys.executable, cac.__file__, "--checkout", str(self.repo.root),
             "--subject", str(self._subject()), *extra],
            capture_output=True, text=True, check=False,
        )  # fmt: skip

    def test_cli_without_ci_evidence_is_unresolved_exit_two(self):
        out = self.run_cli("--require", "admitted")
        self.assertEqual(out.returncode, 2, out.stderr)
        report = json.loads(out.stdout)
        self.assertEqual(report["verdict"], "REGISTERED")
        self.assertEqual(report["ci_verification"]["status"], "unresolved")
        self.assertEqual(report["unresolved_obligations"], ["ci_verification"])

    def test_cli_with_failed_ci_evidence_is_exit_one(self):
        evidence = ci_evidence(self.repo.root, conclusion="failure")
        out = self.run_cli("--require", "admitted", *self.ci_args(evidence))
        self.assertEqual(out.returncode, 1, out.stderr)
        self.assertEqual(json.loads(out.stdout)["ci_verification"]["status"], "failed")

    def test_cli_registered_does_not_need_ci_evidence(self):
        self.assertEqual(self.run_cli("--require", "registered").returncode, 0)

    def test_unreadable_ci_evidence_file_is_unresolved_exit_two(self):
        bad = self.tmp / "bad.json"
        bad.write_text("{not json")
        self.assertEqual(self.run_cli("--ci-evidence", str(bad)).returncode, 2)
        other = self.tmp / "other.json"
        other.write_text(json.dumps({"schema": "something/else"}))
        self.assertEqual(self.run_cli("--ci-evidence", str(other)).returncode, 2)


class PreMerge(_CI):
    """(d) Pre-merge readiness needs only the candidate's own run, never a post-merge one."""

    def pull_request_head(self):
        self.rebuild(status=CANDIDATE)
        main = self.main()
        self.repo.write("notes.txt", "pull request commit\n")
        self.repo.git("add", "notes.txt")
        self.repo.git("commit", "-q", "-m", "pull request head, not on main")
        self.assertNotEqual(self.head(), main)
        return main

    def test_released_candidate_ahead_of_main_needs_no_main_evidence(self):
        main = self.pull_request_head()
        evidence = ci_evidence(self.repo.root, merge_of=main)
        report = self.verdict(
            cac.load_subject(self._subject(FIRST_ADMISSION)), ci_evidence=evidence
        )
        self.assertEqual(
            report["verdict"], "RELEASED_CANDIDATE", json.dumps(report, indent=1)
        )
        binding = report["ci_verification"]["binding"]
        self.assertEqual(binding["head_sha"], self.head())
        self.assertEqual(binding["event"], "pull_request")
        self.assertEqual(binding["base_revision"], main)
        self.assertEqual(binding["tested_revision"], evidence["tested_revision"]["sha"])
        # Nothing in the evidence is a run on main, or after the merge.
        self.assertNotEqual(evidence["run"]["head_sha"], main)

    def test_merge_on_a_stale_base_is_not_satisfied(self):
        main = self.pull_request_head()
        evidence = ci_evidence(self.repo.root, merge_of=main)
        # main moves on after the run: the tested merge no longer has the current base.
        self.repo.git("update-ref", "refs/remotes/origin/main", self.head())
        result = self.ci(evidence)
        self.assertEqual(result["status"], "not_satisfied", result["reasons"])
        self.assertIn("stale or unrelated base", result["reasons"][0])

    def test_tested_tree_that_is_not_the_merge_is_not_satisfied(self):
        main = self.pull_request_head()
        evidence = ci_evidence(self.repo.root, merge_of=main)
        evidence["tested_revision"]["tree"]["sha"] = "8" * 40
        result = self.ci(evidence)
        self.assertEqual(result["status"], "not_satisfied", result["reasons"])

    def test_missing_merge_record_is_unresolved(self):
        main = self.pull_request_head()
        evidence = ci_evidence(self.repo.root, merge_of=main)
        del evidence["tested_revision"]
        self.assertEqual(self.ci(evidence)["status"], "unresolved")

    def test_log_naming_another_merge_is_unresolved(self):
        main = self.pull_request_head()
        evidence = _relog(ci_evidence(self.repo.root, merge_of=main), revision="9" * 40)
        self.assertEqual(self.ci(evidence)["status"], "unresolved")


class MergeRevisionCoordinate(_CI):
    """A9 F-D7-01: a merge-event run binds to its merge record only through exactly one
    REVISION log line equal to that record. None, two, or another commit is unresolved."""

    def evidence(self, main, revisions):
        evidence = ci_evidence(self.repo.root, merge_of=main)
        extra = [f"  REVISION: {r}" for r in revisions[1:]]
        return _relog(evidence, revision=revisions[0] if revisions else "", extra=extra)

    def test_no_revision_line_is_unresolved(self):
        main = PreMerge.pull_request_head(self)
        result = self.ci(self.evidence(main, []))
        self.assertEqual(result["status"], "unresolved", result["reasons"])
        self.assertIn("in every REVISION line, and at least one", result["reasons"][0])
        self.assertEqual(result["receipt"]["result"], "UNKNOWN")

    def test_two_identical_correct_revision_lines_are_satisfied(self):
        # A12 F-D7-03: Core echoes REVISION once per env block; equal echoes are one claim.
        main = PreMerge.pull_request_head(self)
        tested = ci_evidence(self.repo.root, merge_of=main)["tested_revision"]["sha"]
        result = self.ci(self.evidence(main, [tested, tested]))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(result["receipt"]["result"], "PASS")

    def test_two_revision_lines_one_differing_is_unresolved(self):
        main = PreMerge.pull_request_head(self)
        tested = ci_evidence(self.repo.root, merge_of=main)["tested_revision"]["sha"]
        for lines in ([tested, "7" * 40], ["7" * 40, tested]):
            result = self.ci(self.evidence(main, lines))
            self.assertEqual(result["status"], "unresolved", (lines, result["reasons"]))

    def test_two_different_revision_lines_are_unresolved(self):
        main = PreMerge.pull_request_head(self)
        tested = ci_evidence(self.repo.root, merge_of=main)["tested_revision"]["sha"]
        result = self.ci(self.evidence(main, [tested, "7" * 40]))
        self.assertEqual(result["status"], "unresolved", result["reasons"])

    def test_revision_other_than_the_record_is_unresolved(self):
        main = PreMerge.pull_request_head(self)
        result = self.ci(self.evidence(main, ["9" * 40]))
        self.assertEqual(result["status"], "unresolved", result["reasons"])

    def test_one_correct_revision_is_satisfied(self):
        main = PreMerge.pull_request_head(self)
        tested = ci_evidence(self.repo.root, merge_of=main)["tested_revision"]["sha"]
        result = self.ci(self.evidence(main, [tested]))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(result["receipt"]["result"], "PASS")

    def _advance_main(self, old_main):
        """main moves on after the run; returns the new main and a fresh merge record."""
        self.repo.git("checkout", "-q", "--detach", old_main)
        self.repo.write("advanced.txt", "main moved\n")
        self.repo.git("add", "advanced.txt")
        self.repo.git("commit", "-q", "-m", "main advances")
        new_main = self.repo.git("rev-parse", "HEAD")
        self.repo.git("checkout", "-q", "-")
        self.repo.git("update-ref", "refs/remotes/origin/main", new_main)
        return new_main, ci_evidence(self.repo.root, merge_of=new_main)[
            "tested_revision"
        ]

    def test_advanced_main_with_the_runs_own_record_is_not_satisfied(self):
        old_main = PreMerge.pull_request_head(self)
        evidence = ci_evidence(
            self.repo.root, merge_of=old_main
        )  # REVISION = old merge
        self._advance_main(old_main)
        result = self.ci(evidence)
        self.assertEqual(result["status"], "not_satisfied", result["reasons"])
        self.assertIn("stale or unrelated base", result["reasons"][0])

    def test_advanced_main_with_a_fresh_record_and_no_revision_is_not_satisfied(self):
        # The audit's S3: the log names no REVISION and the record is swapped for a merge
        # of the advanced main that the run never tested. Before A9 this was satisfied.
        old_main = PreMerge.pull_request_head(self)
        evidence = _relog(ci_evidence(self.repo.root, merge_of=old_main), revision="")
        _, fresh = self._advance_main(old_main)
        evidence["tested_revision"] = fresh
        result = self.ci(evidence)
        self.assertNotEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(result["status"], "unresolved", result["reasons"])
        self.assertEqual(result["receipt"]["result"], "UNKNOWN")


RECORDED_CORE_LOG = Path(__file__).with_name("recorded_core_log_47970859733.txt")
RECORDED_MERGE = "95d5f2af1b3ec0dfae5f81c0042d68bbf23d1319"
# F-448-1. The two lines Core's `_summarise_base_proof` prints (l9-ci-core
# run-repository-verification/run.py). "proven" is line 5891 of the log of job
# 156470868888 (run 50707687157), byte for byte; the other two follow Core's format.
BASE_RECORDS = {
    "proven": (
        "pr-test-scope: base 8f25fd24455a proven by merge_group run 50646395897 (full); "
        "record only"
    ),
    "unproven": (
        "pr-test-scope: base 8f25fd24455a unproven (no merge_group run (for this tree)); "
        "record only"
    ),
    "unknown base": "pr-test-scope: base unknown unproven (None); record only",
}
# Lines that say fewer tests ran, alone, beside a base record, or worded like one.
SUBSET_LINES = {
    "a subset": [
        "pr-test-scope: run 3 of 1011 test file(s) (1 changed path); coverage off"
    ],
    "a subset beside a base record": [
        BASE_RECORDS["proven"],
        "pr-test-scope: run 3 of 1011 test file(s) (1 changed path(s) reach 3 test file(s))",
    ],
    "a skip": [
        "pr-test-scope: skip the test phase (scope: no affected tests; docs only)"
    ],
    "a delta": ["pr-test-scope: R2 delta from run 50646395897 (8f25fd24455a)"],
    "a subset that ends like a record": [
        "pr-test-scope: run 3 of 1011 test file(s) (base 8f25fd24455a); record only"
    ],
    "a record with a subset before it": [
        "pr-test-scope: run 3 file(s); base 8f25fd24455a unproven (x); record only"
    ],
    "a record with a subset after it": [
        BASE_RECORDS["proven"] + "; run 3 test file(s)"
    ],
}
RECORDED_CORE = "f750d4bbc740b88637035c01f395c58e9efd3ddd"


class RecordedCoreLogShape(_CI):
    """A12 F-D7-03: the shape of a real Core log (RECORDED excerpt of run 47970859733, with
    REVISION and CORE_SHA each echoed twice) satisfies the obligation once its two
    coordinates are re-addressed to this fixture's merge and Core commit. Re-addressing is
    the only edit; every other line is the recorded text."""

    def recorded(self, main):
        evidence = ci_evidence(self.repo.root, merge_of=main)
        text = RECORDED_CORE_LOG.read_text(encoding="utf-8")
        self.assertEqual(text.count(f"REVISION: {RECORDED_MERGE}"), 2)
        self.assertEqual(text.count(f"CORE_SHA: {RECORDED_CORE}"), 2)
        evidence["job_log"]["text"] = text.replace(
            RECORDED_MERGE, evidence["tested_revision"]["sha"]
        ).replace(RECORDED_CORE, CI_CORE_SHA)
        return evidence

    def test_two_equal_echoes_are_satisfied(self):
        main = PreMerge.pull_request_head(self)
        result = self.ci(self.recorded(main))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(result["receipt"]["result"], "PASS")

    def test_chain_reaches_released_candidate(self):
        main = PreMerge.pull_request_head(self)
        report = self.verdict(
            cac.load_subject(self._subject(FIRST_ADMISSION)),
            ci_evidence=self.recorded(main),
        )
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertEqual(report["unresolved_obligations"], [])
        self.assertEqual(
            report["verdict"], "RELEASED_CANDIDATE", json.dumps(report, indent=1)
        )

    def _narrowed(self, main, old, new):
        evidence = self.recorded(main)
        text = evidence["job_log"]["text"]
        self.assertIn(old, text)
        evidence["job_log"]["text"] = text.replace(old, new)
        return evidence

    def test_a_record_of_the_scope_base_keeps_the_recorded_log_satisfied(self):
        # F-448-1: the line Core printed on this repository's pull-request runs since
        # 2026-12-20, placed where Core prints it, before the test phase.
        main = PreMerge.pull_request_head(self)
        last = "Z repository verification: PASS"
        for name, line in BASE_RECORDS.items():
            with self.subTest(name):
                evidence = self._narrowed(
                    main, last, f"Z {line}\n2026-12-08T02:27:44.0884079{last}"
                )
                result = self.ci(evidence)
                self.assertEqual(result["status"], "satisfied", result["reasons"])
                self.assertEqual(result["binding"]["test_scope"]["mode"], "required")

    def test_a_subset_line_narrows_the_recorded_log(self):
        main = PreMerge.pull_request_head(self)
        last = "Z repository verification: PASS"
        for name, extra in SUBSET_LINES.items():
            with self.subTest(name):
                lines = "".join(f"Z {x}\n2026-12-08T02:27:44.0884079" for x in extra)
                result = self.ci(self._narrowed(main, last, lines + last))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])
                self.assertIn("scoped", " ".join(result["reasons"]))

    # The scope negatives (audit cases 08-11) on a two-echo merge log: each now fails for
    # its own reason, not as an unresolved REVISION count.
    def test_scope_negatives_fail_for_their_own_reason(self):
        main = PreMerge.pull_request_head(self)
        last = "Z repository verification: PASS"
        cases = {
            "phases not run: test": (
                "setup + validate + check + test)",
                "setup + validate + check)",
            ),
            "not required": ("PASS (required;", "PASS (advisory;"),
            "scoped": (
                last,
                "Z pr-test-scope: run 3 affected test files\n2026-12-08T02:27:44.0884079"
                + last,
            ),
            "skipped": (
                last,
                "Z phase test skipped: no affected tests\n2026-12-08T02:27:44.0884079"
                + last,
            ),
        }
        for needle, (old, new) in cases.items():
            with self.subTest(needle):
                result = self.ci(self._narrowed(main, old, new))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])
                self.assertIn(needle, " ".join(result["reasons"]))


class ExecutedScope(_CI):
    """A9 F-D7-02: a satisfied run attests only the scope it executed, named in the output
    and the receipt. A suite outside that scope stays unresolved: not executed in any CI."""

    SUITE = cac.CI_SUITES["l9-projection-admission"]

    def wire(self, starters_body="#!/bin/bash\necho starters\n"):
        self.repo.write(
            "Repo.mk",
            "repo-test: ## the starter suite\n\t@bash ops/validate-starters.sh\n",
        )
        self.repo.write("ops/validate-starters.sh", starters_body)
        self.repo.write(f"{self.SUITE}/test_example.py", "def test_x():\n    pass\n")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "starter CI scope and the admission suites")

    def test_scope_is_named_in_output_and_receipt(self):
        self.wire()
        result = self.ci(ci_evidence(self.repo.root))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        scope = result["binding"]["executed_scope"]
        self.assertEqual(scope["commands"], ["@bash ops/validate-starters.sh"])
        self.assertEqual(scope["scripts"], ["ops/validate-starters.sh"])
        self.assertIn("Repo.mk repo-test", scope["source"])
        receipt = result["receipt"]
        self.assertEqual(receipt["governing_coordinates"]["executed_scope"], scope)
        self.assertIn("ops/validate-starters.sh", receipt["claim"])

    def test_starters_only_ci_leaves_the_admission_suite_unresolved(self):
        self.wire()
        report = self.verdict()
        self.assertEqual(report["local_validation"]["status"], "pass")
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved")
        self.assertEqual(suite["reasons"], ["not executed in any CI"])
        self.assertEqual(
            suite["executed_scope"]["commands"], ["@bash ops/validate-starters.sh"]
        )
        self.assertIn(
            "ci_suite:l9-projection-admission", report["unresolved_obligations"]
        )
        self.assertEqual(report["verdict"], "REGISTERED")

    def test_cli_exits_unresolved_when_the_suite_was_not_executed(self):
        self.wire()
        code = cac.main(
            [
                "--checkout",
                str(self.repo.root),
                "--subject",
                str(self._subject()),
                "--require",
                "admitted",
                *self.ci_args(),
            ]
        )
        self.assertEqual(code, 2)

    def test_a_runner_in_the_recipe_alone_is_not_execution(self):
        # A17/A20: static shell text never satisfies a suite; only a result artifact of
        # the bound run can.
        self.wire(f"#!/bin/bash\npython3 -m pytest {self.SUITE}\n")
        report = self.verdict()
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"], ["not executed in any CI"])
        # A35: a complete passing artifact now gets as far as the collection check, and
        # stops there: no trusted test-id universe, so unresolved (pending Core#447).
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        report = self.verdict(ci_evidence=evidence)
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"][0], cac.CI_COLLECTION_UNVERIFIED)
        self.assertEqual(
            report["unresolved_obligations"], ["ci_suite:l9-projection-admission"]
        )

    def test_a_mention_is_not_execution(self):
        # A12 F-D7-04: a comment or a printed line naming the suite does not run it.
        self.wire(
            "#!/bin/bash\n"
            f"# NOTE: {self.SUITE} are NOT run here\n"
            f"bash ops/check.sh  # {self.SUITE}\n"
            f'echo "see {self.SUITE}"\n'
            f"printf '%s\\n' {self.SUITE}\n"
        )
        self.repo.write(
            "Repo.mk",
            "repo-test: ## the starter suite\n"
            f"\t# {self.SUITE} is wired elsewhere\n"
            "\t@bash ops/validate-starters.sh\n",
        )
        self.repo.git("add", "Repo.mk")
        self.repo.git("commit", "-q", "-m", "mentions only")
        report = self.verdict()
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        scope = report["ci_verification"]["binding"]["executed_scope"]
        self.assertEqual(scope["commands"], ["@bash ops/validate-starters.sh"])
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved")
        self.assertEqual(suite["reasons"], ["not executed in any CI"])

    def test_a_suite_test_path_argument_alone_is_not_execution(self):
        # A17: a runner argument is still shell text; without runner output it is
        # unresolved.
        self.wire(f"#!/bin/bash\npython3 -m pytest -q ./{self.SUITE}/test_example.py\n")
        suite = self.verdict()["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])

    def test_unreadable_scope_never_satisfies_the_suite(self):
        self.wire()
        self.repo.git("rm", "-q", "Repo.mk")
        self.repo.git("commit", "-q", "-m", "no recipe")
        report = self.verdict()
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved")
        self.assertIsNone(
            report["ci_verification"]["binding"]["executed_scope"]["commands"]
        )

    def test_failed_ci_does_not_satisfy_the_suite(self):
        self.wire()
        report = self.verdict(ci_evidence=None)
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved")
        self.assertIn("unresolved", suite["reasons"][0])

    def test_candidate_without_the_suite_has_no_suite_obligation(self):
        report = self.verdict()
        self.assertEqual(report["ci_suite_obligations"], {})


SUITE = cac.CI_SUITES["l9-projection-admission"]
# The audit's ten non-executing forms that the A12 printer denylist counted as execution.
BYPASS_FORMS = {
    "ls": f"ls {SUITE}",
    "subshell cd": f"(cd {SUITE} && true)",
    "test -d": f"test -d {SUITE}",
    "bracket test": f"[ -d {SUITE} ] || exit 1",
    "command echo": f"command echo {SUITE}",
    "here-doc body": f"cat <<'EOF'\nsee {SUITE}\nEOF",
    "wc": f"wc -l {SUITE}/test_example.py",
    "grep or true": f"grep -rq zzz {SUITE} || true",
    "after exit 0": f"exit 0\npython3 -m pytest {SUITE}",
    "uncalled function": f"never() {{ python3 -m pytest {SUITE}; }}",
}
# pytest result lines an `echo` can print as well as pytest can: log text is forgeable.
FORGED_LINES = [
    f"{SUITE}/test_example.py::Test::test_one PASSED [ 50%]",
    f"{SUITE}/test_example.py::Test::test_two PASSED [100%]",
    "============================== 2 passed in 0.42s ===============================",
]
ATTEMPT_START, ATTEMPT_END = "2026-12-08T02:57:33Z", "2026-12-08T02:58:43Z"


def junit(cases, declared=None, path=SUITE):
    """A JUnit-XML report as pytest writes it. `cases`: (test file name, outcome)."""
    body = []
    counts = {"failures": 0, "errors": 0, "skipped": 0}
    for i, (name, outcome) in enumerate(cases):
        tag = {"failed": "failure", "error": "error", "skipped": "skipped"}.get(outcome)
        if tag:
            counts[{"failure": "failures", "error": "errors"}.get(tag, tag)] += 1
        inner = f'<{tag} message="x"/>' if tag else ""
        body.append(
            f'<testcase classname="t" name="test_{i}" file="{path}/{name}">{inner}</testcase>'
        )
    totals = {"tests": len(cases), **counts, **(declared or {})}
    attrs = " ".join(f'{k}="{v}"' for k, v in totals.items())
    return (
        '<?xml version="1.0" encoding="utf-8"?><testsuites>'
        f'<testsuite name="pytest" {attrs}>{"".join(body)}</testsuite></testsuites>'
    )


# The one test the wired fixture's suite module defines (ExecutedScope.wire).
EXAMPLE = f"{SUITE}/test_example.py"
TEST_X = f"{EXAMPLE}::test_x"


def pytest_json(
    outcomes=None, collected=None, deselected=(), modules=None, exitcode=0, **summary
):
    """A pytest-json-report document: summary, collectors (the collection record, with
    deselected items marked) and tests. Defaults: the fixture's one test, collected,
    run and passed, exit code 0."""
    outcomes = {TEST_X: "passed"} if outcomes is None else outcomes
    collected = [*outcomes, *deselected] if collected is None else collected
    if modules is None:
        modules = sorted({n.split("::", 1)[0] for n in collected})
    collectors = [
        {
            "nodeid": "",
            "outcome": "passed",
            "result": [{"nodeid": m, "type": "Module"} for m in modules],
        }
    ]
    for module in modules:
        items = []
        for node in collected:
            if node.startswith(f"{module}::"):
                item = {"nodeid": node, "type": "Function", "lineno": 1}
                if node in deselected:
                    item["deselected"] = True
                items.append(item)
        collectors.append({"nodeid": module, "outcome": "passed", "result": items})
    counts = {}
    for outcome in outcomes.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    totals = {"collected": len(collected), "total": len(outcomes), **counts}
    if deselected:
        totals["deselected"] = len(deselected)
    totals.update(summary)
    tests = [{"nodeid": n, "outcome": o} for n, o in outcomes.items()]
    return json.dumps(
        {
            "exitcode": exitcode,
            "root": "/home/runner/work/.github/.github",
            "summary": totals,
            "collectors": collectors,
            "tests": tests,
        }
    )


def zipped(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def patched_zip(patch):
    """The passing report's archive, rewritten by `patch(local, central)`: offsets of its
    one member's local file header and central directory header."""
    data = bytearray(zipped(passing_files()))
    patch(data, data.index(b"PK\x03\x04"), data.index(b"PK\x01\x02"))
    return bytes(data)


def corrupt_deflate(data, local, central):
    # Deflate the member, then make its first block an invalid block type (BTYPE=11).
    del central
    start = local + 30 + int.from_bytes(data[local + 26 : local + 28], "little")
    start += int.from_bytes(data[local + 28 : local + 30], "little")
    data[start] = 0xFF


def encrypted_flag(data, local, central):
    data[local + 6] |= 0x01
    data[central + 8] |= 0x01


def unsupported_method(data, local, central):
    data[local + 8 : local + 10] = (99).to_bytes(2, "little")
    data[central + 10 : central + 12] = (99).to_bytes(2, "little")


def deflated(files):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w", zipfile.ZIP_DEFLATED) as archive:
        for name, text in files.items():
            archive.writestr(name, text)
    return buffer.getvalue()


def negative_seek(data, local, central):
    # The end record names the central directory 100 bytes later than it is. zipfile
    # still finds it from the record's own position, but shifts every member's header
    # offset by -100, so opening the member seeks to a negative offset (ValueError).
    del local, central
    end = data.index(b"PK\x05\x06")
    offset = int.from_bytes(data[end + 16 : end + 20], "little")
    data[end + 16 : end + 20] = (offset + 100).to_bytes(4, "little")


def fuzzed(seed, base):
    """One seeded corruption of `base`: flipped bytes, a truncation, an insertion or an
    overwritten header field."""
    rng = random.Random(seed)
    data = bytearray(base)
    kind = rng.choice(("flip", "truncate", "insert", "field"))
    if kind == "flip":
        for _ in range(rng.randint(1, 4)):
            data[rng.randrange(len(data))] ^= rng.randint(1, 255)
    elif kind == "truncate":
        del data[rng.randrange(1, len(data)) :]
    elif kind == "insert":
        at = rng.randrange(len(data))
        data[at:at] = bytes(rng.randrange(256) for _ in range(rng.randint(1, 16)))
    else:
        at = rng.randrange(len(data) - 4)
        data[at : at + 4] = rng.randrange(2**32).to_bytes(4, "little")
    return bytes(data), kind


def same_report(data, files):
    """True when `data` still unpacks to exactly `files`: the corruption touched no
    evidence (a timestamp, a comment), so the report is the original one."""
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as archive:
            names = sorted(m.filename for m in archive.infolist() if not m.is_dir())
            if names != sorted(files):
                return False
            return all(archive.read(n).decode() == files[n] for n in names)
    except Exception:  # noqa: BLE001 - any read failure means the evidence changed
        return False


REPOSITORY_ID = 1037352066


def with_artifact(evidence, files, **meta):
    """Add one Actions artifact of the bound run: REST record plus its archive bytes.

    `files` maps member names to text, or is the archive's raw bytes."""
    run = evidence["run"]
    run.setdefault("run_started_at", ATTEMPT_START)
    run.setdefault("updated_at", ATTEMPT_END)
    run.setdefault("repository", {}).setdefault("id", REPOSITORY_ID)
    data = files if isinstance(files, bytes) else zipped(files)
    record = {
        "id": 15754014322,
        "name": "admission-suite-report",
        "digest": "sha256:" + hashlib.sha256(data).hexdigest(),
        "expired": False,
        "created_at": "2026-12-08T02:58:10Z",
        "workflow_run": {
            "id": run["id"],
            "head_sha": run["head_sha"],
            "repository_id": run["repository"]["id"],
        },
    }
    record.update(meta)
    evidence.setdefault("test_artifacts", []).append(
        {"artifact": record, "archive_base64": base64.b64encode(data).decode()}
    )
    return evidence


def passing_files():
    """The complete passing report: every collected test of the suite ran and passed."""
    return {"report.json": pytest_json()}


class SuiteArtifactEvidence(_CI):
    """A20/A28: a suite ran and completed in CI only when a structured result artifact of
    the bound run (same run id, attempt and repository, archive matching its digest)
    carries a pytest-json report whose collection record covers the suite's complete
    collected set, none deselected, and every collected test ran and passed, with every
    other account (another report, the bound log) agreeing. Shell text and log text never
    satisfy it."""

    SUITE = SUITE
    wire = ExecutedScope.wire

    def suite(self, evidence=None, **kwargs):
        report = self.verdict(
            ci_evidence=evidence or ci_evidence(self.repo.root), **kwargs
        )
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        return report, report["ci_suite_obligations"]["l9-projection-admission"]

    def assert_unresolved(self, evidence=None, needle=None):
        _, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"][0], "not executed in any CI")
        if needle:
            self.assertIn(needle, " ".join(suite["reasons"]))
        return suite

    def assert_status(self, files, status, needle, evidence=None):
        """A witness: the suite's status and a reason naming why. Never satisfied.

        Without `evidence` the fixture is wired here; a test passing `evidence` has wired
        it already."""
        if evidence is None:
            self.wire()
            evidence = ci_evidence(self.repo.root)
        report, suite = self.suite(with_artifact(evidence, files))
        self.assertEqual(suite["status"], status, suite["reasons"])
        self.assertIn(needle, " ".join(suite["reasons"]))
        if status == "unresolved":
            self.assertIn(
                "ci_suite:l9-projection-admission", report["unresolved_obligations"]
            )
        self.assertNotEqual(report["verdict"], "RELEASED_CANDIDATE")
        return suite

    def test_bypass_forms_without_an_artifact_are_unresolved(self):
        for name, form in BYPASS_FORMS.items():
            with self.subTest(name):
                self.wire(f"#!/bin/bash\n{form}\n")
                self.assertEqual(
                    self.assert_unresolved()["reasons"], ["not executed in any CI"]
                )

    def test_echo_forged_passed_lines_without_an_artifact_are_unresolved(self):
        self.wire("#!/bin/bash\n" + "".join(f"echo '{x}'\n" for x in FORGED_LINES))
        evidence = _relog(ci_evidence(self.repo.root), extra=FORGED_LINES)
        suite = self.assert_unresolved(evidence)
        self.assertEqual(suite["log_evidence"]["results"], {"PASSED": 2})

    def test_complete_passing_report_is_unresolved_pending_core_447(self):
        # A35: every check passes, and the claim still is not satisfied: the collected
        # set is the report's own (CI_COLLECTION_UNVERIFIED, pending Core#447).
        self.wire()
        report, suite = self.suite(
            with_artifact(ci_evidence(self.repo.root), passing_files())
        )
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"][0], cac.CI_COLLECTION_UNVERIFIED)
        self.assertIn(
            "ran and passed all 1 tests its own collection", suite["reasons"][1]
        )
        found = suite["artifact_evidence"]["reports"]
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["cases"], {TEST_X: "passed"})
        self.assertEqual(found[0]["collected"], {TEST_X: False})
        self.assertEqual(found[0]["collector_modules"], [EXAMPLE])
        self.assertEqual((found[0]["exitcode"], found[0]["deselected"]), (0, 0))
        art = suite["artifact_evidence"]["artifacts"][0]
        self.assertEqual((art["id"], art["files"]), (15754014322, ["report.json"]))
        self.assertTrue(art["digest"].startswith("sha256:"))
        self.assertIsNone(art["rejected"])
        self.assertEqual(
            report["unresolved_obligations"], ["ci_suite:l9-projection-admission"]
        )
        self.assertEqual(report["verdict"], "REGISTERED")

    def test_a35_passing_functions_only_collection_is_never_satisfied(self):
        # The operator's counterexample: 8 modules, each with one passing and one failing
        # test; the run collected only the passing functions. 8/8 modules, 8/8 passed,
        # 0 deselected, exit 0 - and 8 regressions omitted before collection.
        self.wire()
        self.repo.git("rm", "-q", f"{SUITE}/test_example.py")
        modules = [f"{SUITE}/test_mod{i}.py" for i in range(8)]
        for module in modules:
            self.repo.write(
                module,
                "def test_pass():\n    pass\n\n\ndef test_fail():\n    assert False\n",
            )
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "eight modules, one failing test each")
        passing = {f"{m}::test_pass": "passed" for m in modules}
        report = json.loads(pytest_json(passing))
        self.assertEqual(report["summary"]["collected"], 8)
        self.assertEqual(report["exitcode"], 0)
        self.assertNotIn("deselected", report["summary"])
        files = {"report.json": json.dumps(report)}
        evidence = with_artifact(ci_evidence(self.repo.root), files)
        report, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"][0], cac.CI_COLLECTION_UNVERIFIED)
        self.assertIn(
            "ci_suite:l9-projection-admission", report["unresolved_obligations"]
        )
        self.assertNotEqual(report["verdict"], "RELEASED_CANDIDATE")

    def test_one_failure_is_not_satisfied(self):
        files = {"report.json": pytest_json({TEST_X: "failed"}, exitcode=1)}
        self.assert_status(files, "not_satisfied", "failed")

    def test_error_is_not_satisfied(self):
        files = {"report.json": pytest_json({TEST_X: "error"}, exitcode=1)}
        self.assert_status(files, "not_satisfied", "errored")

    def test_junit_failure_is_not_satisfied(self):
        files = {
            "report.xml": junit([("test_a.py", "passed"), ("test_b.py", "failed")])
        }
        self.assert_status(files, "not_satisfied", "failed")

    def test_nonzero_exit_code_is_unresolved(self):
        self.assert_status(
            {"report.json": pytest_json(exitcode=2)}, "unresolved", "exit code is 2"
        )

    def test_log_failure_narrows_a_passing_artifact(self):
        self.wire()
        extra = [
            f"FAILED {SUITE}/test_b.py::test_1 - AssertionError",
            "1 failed in 0.1s",
        ]
        evidence = with_artifact(
            _relog(ci_evidence(self.repo.root), extra=extra), passing_files()
        )
        _, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "not_satisfied", suite["reasons"])

    def test_artifact_in_an_unsatisfied_run_never_counts(self):
        self.wire()
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        evidence["run"]["head_sha"] = "0" * 40
        report = self.verdict(ci_evidence=evidence)
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])

    def test_recorded_starters_only_core_log_is_unresolved(self):
        # The RECORDED excerpt of a real Core run uploads no result artifact (run
        # 47974974115 has none either): unresolved, not executed in any CI.
        main = PreMerge.pull_request_head(self)  # rebuilds the repository
        self.wire()
        suite = self.assert_unresolved(RecordedCoreLogShape.recorded(self, main))
        self.assertEqual(suite["artifact_evidence"]["artifacts"], [])

    # ---- N1 partial execution: satisfied binds to the complete collected set.

    def test_n1_tests_cover_a_subset_of_the_collected_set(self):
        other = f"{EXAMPLE}::test_y"
        files = {"report.json": pytest_json(collected=[TEST_X, other])}
        self.assert_status(files, "unresolved", "ran 1 of 2 collected tests")

    def test_n1_a_candidate_test_module_was_not_collected(self):
        self.repo.write(f"{SUITE}/test_other.py", "def test_z():\n    pass\n")
        self.assert_status(
            passing_files(), "unresolved", "did not collect candidate test modules"
        )

    def test_n1_tests_the_collection_record_does_not_list(self):
        extra = {TEST_X: "passed", f"{EXAMPLE}::test_y": "passed"}
        files = {"report.json": pytest_json(extra, collected=[TEST_X])}
        self.assert_status(files, "unresolved", "did not collect")

    # ---- N2 deselected or filtered tests; skips and missing collection records.

    def test_n2_summary_deselected_count(self):
        # `-k`/`-m`/`--deselect`: pytest counts what it filtered out in the summary.
        doc = json.loads(pytest_json())
        doc["summary"]["deselected"] = 1
        files = {"report.json": json.dumps(doc)}
        self.assert_status(files, "unresolved", "summary.deselected 1 disagrees")

    def test_n2_deselected_collected_item(self):
        hidden = f"{EXAMPLE}::test_y"
        files = {"report.json": pytest_json(deselected=(hidden,))}
        self.assert_status(files, "unresolved", "deselected tests")

    def test_n2_skipped_test(self):
        files = {"report.json": pytest_json({TEST_X: "skipped"})}
        self.assert_status(files, "unresolved", "did not pass (skipped or other)")

    def test_n2_one_skip_beside_a_pass(self):
        files = {
            "report.json": pytest_json(
                {TEST_X: "passed", f"{EXAMPLE}::test_y": "skipped"}
            )
        }
        self.assert_status(files, "unresolved", "1 test(s) under")

    def test_n2_junit_has_no_collection_record(self):
        files = {"report.xml": junit([("test_example.py", "passed")])}
        self.assert_status(files, "unresolved", "no collection record")

    def test_n2_junit_skipped_hides_required_tests(self):
        files = {
            "report.xml": junit(
                [("test_example.py", "passed"), ("test_example.py", "skipped")]
            )
        }
        self.assert_status(files, "unresolved", "no collection record")

    def test_n2_pytest_json_without_collectors(self):
        doc = json.loads(pytest_json())
        del doc["collectors"]
        self.assert_status({"r.json": json.dumps(doc)}, "unresolved", "no collection")

    # ---- N3 unrelated evidence: another suite, repository, run, head or attempt.

    def test_n3_testcases_outside_the_suite(self):
        files = {"report.json": pytest_json({"ops/tests/test_a.py::test_x": "passed"})}
        suite = self.assert_status(files, "unresolved", "not executed in any CI")
        self.assertEqual(suite["reasons"][0], "not executed in any CI")

    def test_n3_junit_outside_the_suite(self):
        files = {"report.xml": junit([("test_a.py", "passed")], path="ops/tests")}
        self.assert_status(files, "unresolved", "not executed in any CI")

    def test_n3_artifact_of_another_repository(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        other = {"id": run["id"], "head_sha": run["head_sha"], "repository_id": 7}
        self.assert_unresolved(
            with_artifact(evidence, passing_files(), workflow_run=other),
            "names repository 7",
        )

    def test_n3_artifact_without_a_repository_id(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        other = {"id": run["id"], "head_sha": run["head_sha"]}
        self.assert_unresolved(
            with_artifact(evidence, passing_files(), workflow_run=other),
            "names repository None",
        )

    def test_n3_artifact_of_another_run(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        other = {
            "id": run["id"] + 1,
            "head_sha": run["head_sha"],
            "repository_id": REPOSITORY_ID,
        }
        self.assert_unresolved(
            with_artifact(evidence, passing_files(), workflow_run=other),
            "not the bound run",
        )

    def test_n3_artifact_of_another_head(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        other = {
            "id": evidence["run"]["id"],
            "head_sha": "1" * 40,
            "repository_id": REPOSITORY_ID,
        }
        self.assert_unresolved(
            with_artifact(evidence, passing_files(), workflow_run=other),
            "not the bound run",
        )

    def test_n3_artifact_of_another_attempt(self):
        self.wire()
        evidence = with_artifact(
            ci_evidence(self.repo.root),
            passing_files(),
            created_at="2026-12-08T03:20:00Z",
        )
        self.assert_unresolved(evidence, "outside attempt")

    # ---- N4 contradictory accounts.

    def test_n4_two_artifacts_disagree_on_totals(self):
        self.wire()
        two = {TEST_X: "passed", f"{EXAMPLE}::test_y": "passed"}
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        evidence = with_artifact(
            evidence, {"report.json": pytest_json(two)}, id=15754014323
        )
        _, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertIn("reports disagree", suite["reasons"][0])

    def test_n4_two_reports_disagree_on_outcome(self):
        files = {
            "report.json": pytest_json(),
            "report.xml": junit([("test_example.py", "skipped")]).replace(
                'name="test_0"', 'name="test_x"'
            ),
        }
        self.assert_status(files, "unresolved", "reports disagree")

    def test_n4_log_disagrees_with_the_artifact_on_an_outcome(self):
        self.wire()
        evidence = _relog(
            ci_evidence(self.repo.root), extra=[f"{TEST_X} SKIPPED [100%]"]
        )
        self.assert_status(passing_files(), "unresolved", "disagree", evidence)

    def test_n4_log_names_a_test_the_artifact_does_not(self):
        self.wire()
        evidence = _relog(
            ci_evidence(self.repo.root),
            extra=[f"{TEST_X} PASSED [ 50%]", f"{EXAMPLE}::test_y PASSED [100%]"],
        )
        self.assert_status(passing_files(), "unresolved", "disagree", evidence)

    def test_n4_summary_outcomes_disagree_with_its_tests(self):
        files = {"report.json": pytest_json(passed=2, skipped=0)}
        suite = self.assert_status(files, "unresolved", "disagree with its tests")
        self.assertEqual(suite["reasons"][0], "not executed in any CI")

    def test_n4_summary_total_disagrees_with_its_tests(self):
        files = {"report.json": pytest_json(total=3)}
        self.assert_status(files, "unresolved", "does not equal its 1 tests")

    def test_n4_junit_declared_totals_disagree_with_its_testcases(self):
        files = {
            "report.xml": junit([("test_example.py", "passed")], declared={"tests": 5})
        }
        self.assert_status(files, "unresolved", "incomplete or contradictory")

    # ---- N4 / F-D7-05: every declared count equals the count its testcases show.

    def test_d1_junit_declared_failures_without_a_failure_element(self):
        files = {
            "report.xml": junit(
                [("test_example.py", "passed")], declared={"failures": 2}
            )
        }
        self.assert_status(files, "not_satisfied", "declares 2 failure(s)")

    def test_d2_junit_declared_errors_without_an_error_element(self):
        files = {
            "report.xml": junit([("test_example.py", "passed")], declared={"errors": 1})
        }
        self.assert_status(files, "not_satisfied", "declares 1 failure(s) or error(s)")

    def test_d3_pytest_json_summary_failed_while_every_test_passed(self):
        files = {"report.json": pytest_json(failed=1)}
        self.assert_status(files, "not_satisfied", "declares 1 failure(s) or error(s)")

    def test_d3_pytest_json_summary_error_while_every_test_passed(self):
        files = {"report.json": pytest_json(error=1)}
        self.assert_status(files, "not_satisfied", "declares 1 failure(s) or error(s)")

    def test_junit_declared_skips_without_a_skipped_element(self):
        files = {
            "report.xml": junit(
                [("test_example.py", "passed")], declared={"skipped": 1}
            )
        }
        self.assert_status(files, "unresolved", "contradictory")

    # ---- O-333-1: an unreadable archive member is an unresolved obligation.

    def test_c3_corrupt_deflate_member(self):
        data = bytearray(deflated(passing_files()))
        corrupt_deflate(data, data.index(b"PK\x03\x04"), data.index(b"PK\x01\x02"))
        self.assert_status(bytes(data), "unresolved", "is corrupt")

    def test_c4_encrypted_member(self):
        self.assert_status(patched_zip(encrypted_flag), "unresolved", "unreadable")

    def test_c5_unsupported_compression_method(self):
        self.assert_status(patched_zip(unsupported_method), "unresolved", "unsupported")

    def test_unreadable_archives_exit_unresolved_from_the_cli(self):
        self.wire()
        data = bytearray(deflated(passing_files()))
        corrupt_deflate(data, data.index(b"PK\x03\x04"), data.index(b"PK\x01\x02"))
        archives = {
            "C3": bytes(data),
            "C4": patched_zip(encrypted_flag),
            "C5": patched_zip(unsupported_method),
        }
        for name, archive in archives.items():
            with self.subTest(name):
                evidence = with_artifact(ci_evidence(self.repo.root), archive)
                argv = ["--checkout", str(self.repo.root)]
                argv += ["--subject", str(self._subject()), "--require", "admitted"]
                self.assertEqual(cac.main([*argv, *self.ci_args(evidence)]), 2)

    # ---- A28b F-333-A28a-1: reading the archive is one boundary; nothing escapes.

    def test_c6_negative_seek_value(self):
        self.assert_status(patched_zip(negative_seek), "unresolved", "negative seek")

    def test_c6_exits_unresolved_from_the_cli(self):
        self.wire()
        evidence = with_artifact(
            ci_evidence(self.repo.root), patched_zip(negative_seek)
        )
        argv = ["--checkout", str(self.repo.root)]
        argv += ["--subject", str(self._subject()), "--require", "admitted"]
        self.assertEqual(cac.main([*argv, *self.ci_args(evidence)]), 2)

    def test_seeded_fuzz_of_600_corrupted_archives(self):
        # Over the real passing artifact, stored and deflated: no corruption raises and
        # none is satisfied (A35: nothing is, pending Core#447). A corruption reaches the
        # collection check (CI_COLLECTION_UNVERIFIED) only when it left the report itself
        # untouched (byte-identical members, e.g. a flipped timestamp). Seeds 0..599 are
        # fixed: deterministic.
        self.wire()
        files = passing_files()
        bases = (zipped(files), deflated(files))
        candidate = [EXAMPLE]
        tally = {"satisfied": 0, "untouched": 0, "rejected": 0}
        unverified = cac.CI_COLLECTION_UNVERIFIED
        for seed in range(600):
            data, kind = fuzzed(seed, bases[seed % 2])
            evidence = with_artifact(ci_evidence(self.repo.root), data)
            with self.subTest(seed=seed, kind=kind):
                found = cac.suite_artifact_evidence(evidence, SUITE)
                status, reasons = cac._suite_verdict(SUITE, found, None, candidate)
                self.assertNotEqual(status, "satisfied", (seed, kind))
                if reasons[0] == unverified:
                    self.assertTrue(same_report(data, files), (seed, kind, reasons))
                    tally["untouched"] += 1
                else:
                    tally["rejected"] += 1
        self.assertEqual(tally["satisfied"], 0)
        self.assertGreater(tally["rejected"], 400, tally)

    # ---- A28b F-333-A28-1: a defective report is evidence, never dropped.

    def test_n4f_complete_json_beside_an_incomplete_junit(self):
        cases = [("test_example.py", "passed")] * 16
        files = {
            "report.json": pytest_json(),
            "report.xml": junit(cases, declared={"tests": 17}),
        }
        self.assert_status(files, "unresolved", "defective evidence")

    def test_n4g_complete_json_beside_a_truncated_json(self):
        text = pytest_json()
        files = {"report.json": text, "partial.json": text[: len(text) // 2]}
        self.assert_status(files, "unresolved", "defective evidence")

    def test_defective_artifact_beside_a_complete_one(self):
        self.wire()
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        evidence = with_artifact(evidence, patched_zip(negative_seek), id=15754014324)
        _, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertIn("defective evidence", suite["reasons"][0])

    def test_expired_artifact_beside_a_complete_one(self):
        self.wire()
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        evidence = with_artifact(
            evidence, passing_files(), id=15754014325, expired=True
        )
        _, suite = self.suite(evidence)
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])

    def test_unreadable_report_beside_a_failure_is_not_satisfied(self):
        text = pytest_json()
        files = {
            "report.json": pytest_json({TEST_X: "failed"}, exitcode=1),
            "partial.json": text[: len(text) // 2],
        }
        self.assert_status(files, "not_satisfied", "failed")

    def test_artifact_of_another_run_beside_a_complete_one_is_not_evidence(self):
        # Not of the bound run, so not its evidence: it neither satisfies nor taints.
        self.wire()
        evidence = with_artifact(ci_evidence(self.repo.root), passing_files())
        run = evidence["run"]
        other = {
            "id": run["id"] + 1,
            "head_sha": run["head_sha"],
            "repository_id": REPOSITORY_ID,
        }
        evidence = with_artifact(
            evidence, {"report.json": "{"}, id=15754014326, workflow_run=other
        )
        _, suite = self.suite(evidence)
        # Untainted: it reaches the collection check, which A35 leaves unresolved.
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertEqual(suite["reasons"][0], cac.CI_COLLECTION_UNVERIFIED)

    # ---- N5 zero-test, empty, truncated or unverifiable reports (A20, confirmed).

    def test_n5_zero_tests(self):
        files = {"report.json": pytest_json({}, collected=[])}
        self.assert_status(files, "unresolved", "not executed in any CI")

    def test_n5_junit_zero_tests(self):
        self.assert_status(
            {"report.xml": junit([])}, "unresolved", "not executed in any CI"
        )

    def test_n5_empty_archive(self):
        self.assert_status({}, "unresolved", "not executed in any CI")

    def test_n5_truncated_json(self):
        text = pytest_json()
        files = {"report.json": text[: len(text) // 2]}
        self.assert_status(files, "unresolved", "truncated")

    def test_n5_truncated_xml(self):
        text = junit([("test_example.py", "passed")])
        self.assert_status(
            {"report.xml": text[: len(text) // 2]}, "unresolved", "truncated"
        )

    def test_n5_digest_mismatch(self):
        self.wire()
        evidence = with_artifact(
            ci_evidence(self.repo.root), passing_files(), digest="sha256:" + "0" * 64
        )
        self.assert_unresolved(evidence, "hashes to")

    def test_n5_expired_artifact(self):
        self.wire()
        evidence = with_artifact(
            ci_evidence(self.repo.root), passing_files(), expired=True
        )
        self.assert_unresolved(evidence, "expired")


class NeverRunsTheFullSuite(_CI):
    """(e) The script spawns no `make test`, test runner or full suite, by any route."""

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
                Path(argv[0]).name == "make" and cac.CI_SUITE_TARGET in argv[1:], joined
            )
            for forbidden in ("pytest", "validate-starters", "pr-full", "unittest"):
                self.assertNotIn(forbidden, joined)
        makes = [a[-1] for a in self.calls if Path(a[0]).name == "make"]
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

    def test_validator_runs_once_and_make_validate_never(self):
        # M-DIR-FND-315 F02/F03: `make validate` re-runs the validator and this suite.
        self.verdict()
        validators = [
            argv
            for argv in self.calls
            if any(a.endswith("validate-semantics.py") for a in argv)
        ]
        self.assertEqual(len(validators), 1, self.calls)
        makes = [a[-1] for a in self.calls if Path(a[0]).name == "make"]
        self.assertNotIn("validate", makes)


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
        self.assertEqual(
            sorted(k for k in report["make"] if k != "status"), sorted(cac.MAKE_GATES)
        )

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


class RecordedFixture(_CI):
    """The 9488d8f evidence is recorded data, labeled so, and never passes anything else."""

    def test_recorded_fixture_is_labeled(self):
        self.assertTrue(REAL_CI_EVIDENCE.name.startswith("recorded_"))
        doc = cac.load_ci_evidence(REAL_CI_EVIDENCE)
        self.assertIs(doc["recorded"], True)
        self.assertIn("RECORDED DATA", doc["_label"])
        self.assertEqual(
            doc["run"]["head_sha"], "9488d8f31a5ddbde8f1d3c3aaf57d17f21f62b88"
        )

    def test_recorded_fixture_does_not_satisfy_another_candidate(self):
        doc = cac.load_ci_evidence(REAL_CI_EVIDENCE)
        result = self.ci(doc, {})
        self.assertEqual(result["status"], "not_satisfied")
        self.assertTrue(result["recorded"])


# --------------------------------------------------------------------------------------
# FND-EVIDENCE: the suite obligation is met by Core's Analyze receipt
# (`l9.core-analyze-receipt/v4`, and v3 for runs before l9-ci-core#521;
# l9-ci-core docs/analyze-receipt.md), never by a
# Foundation-built format. Core's receipt carries the test-id universe
# CI_COLLECTION_UNVERIFIED waits for: the expected tests Core derives from the tested
# revision under the repository's declared `test_roots`. A receipt satisfies the suite only
# when it is an artifact of the bound run, names exactly the bound run's coordinates, passes
# all five of Core's obligations, proves collection complete with nothing skipped, partial
# or deselected, and its expected set covers every candidate test module of the suite.

MATRIX = "org-semgrep"


def receipt_files(
    tested,
    run_id,
    attempt=1,
    event="push",
    base=None,
    suite_tests=("test_example.py::test_x",),
    other_tests=("ops/tests/test_other.py::test_y",),
    **overrides,
):
    """A passing Core artifact: the receipt and the raw reports it names, hashed."""
    tests = sorted([f"{SUITE}/{t}" for t in suite_tests] + list(other_tests))
    files_list = sorted({t.split("::", 1)[0] for t in tests})
    expected = {
        "schema": cac.CORE_EXPECTED_SCHEMA,
        "revision": tested,
        "root": "",
        "scope": {"action": "full", "paths": None},
        "rules": {},
        "files": files_list,
        "tests": tests,
        "missing": [],
        "uncovered_roots": [],
        "empty_roots": [],
    }
    members = {
        "expected-tests.json": json.dumps(expected, indent=2, sort_keys=True) + "\n",
        "phases.json": json.dumps({"phases": []}) + "\n",
        "test-scope.json": json.dumps({"action": "full"}) + "\n",
        "pytest-sessions-test.jsonl": json.dumps({"role": "session", "items": tests})
        + "\n",
    }

    def attach(name):
        data = members[name].encode()
        return {
            "file": name,
            "sha256": hashlib.sha256(data).hexdigest(),
            "bytes": len(data),
        }

    counts = {
        "status": "known",
        "reason": None,
        "sessions": 1,
        "partial": False,
        "collected": len(tests),
        "executed": len(tests),
        "passed": len(tests),
        "failed": 0,
        "errored": 0,
        "skipped": 0,
        "deselected": 0,
    }
    receipt = {
        "schema": cac.CORE_RECEIPT_SCHEMA,
        "repository": cac.REPOSITORY,
        "run_id": run_id,
        "run_attempt": attempt,
        "job": "analyze",
        "matrix_id": MATRIX,
        "event": event,
        "tested_revision": tested,
        "requested_revision": tested,
        "base": {
            "sha": base,
            "source": "pull_request.base.sha" if base else None,
            "reason": None,
        },
        "core_sha": CI_CORE_SHA,
        "workflow_path": "Quantum-L9/l9-ci-core/.github/workflows/org-ci.yml",
        "workflow_blob": CI_BLOB,
        "class": "code",
        "mode": "required",
        "selected_suite": {
            "action": "full",
            "phase": "test",
            "scope_mode": "full",
            "selection": None,
            "selected_files": None,
            "total_files": len(files_list),
            "reason": None,
        },
        "phases": [
            {
                "phase": "test",
                "status": "pass",
                "report": "pytest-sessions-test.jsonl",
                "counts": counts,
                "raw_report": attach("pytest-sessions-test.jsonl"),
            }
        ],
        "phases_reason": None,
        "completeness": {
            # v4: a whole full run is `unscoped` with complete true (Core analyze_receipt._state).
            "status": "unscoped",
            "reason": None,
            "phase": "test",
            "scope": "full",
            "expected": len(tests),
            "collected": len(tests),
            "missing": 0,
            "missing_sample": [],
            "complete": True,
            "partial": False,
            "declared_roots": [f"{SUITE}/**", "ops/tests/**"],
            "uncovered_roots": [],
            "empty_roots": [],
        },
        "obligations": [
            {"id": i, "status": "satisfied", "detail": "ok"}
            for i in cac.CORE_OBLIGATIONS
        ],
        "verdict": {
            "result": "pass",
            "job_status": "success",
            "repository_verification": "pass",
            "verification_outcome": "success",
            "contract_mode": "required",
            "failure_kind": None,
            "omission_gate": None,
        },
        "raw_report": {
            "phases": attach("phases.json"),
            "test_scope": attach("test-scope.json"),
            "expected_tests": attach("expected-tests.json"),
        },
        "errors": [],
    }
    for path, value in overrides.items():
        target = receipt
        keys = path.split("__")
        for key in keys[:-1]:
            target = target[key] if not isinstance(target, list) else target[int(key)]
        if isinstance(target, list):
            target[int(keys[-1])] = value
        else:
            target[keys[-1]] = value
    members[cac.CORE_RECEIPT_FILE] = (
        json.dumps(receipt, indent=2, sort_keys=True) + "\n"
    )
    return members


class CoreReceiptConsumption(_CI):
    """FND-EVIDENCE: the bound run's Core receipt is the one way the suite is satisfied."""

    # The suite fixture and helpers only; the parent classes' tests run in their own module.
    SUITE = SUITE
    wire = ExecutedScope.wire
    suite = SuiteArtifactEvidence.suite

    def receipt_evidence(self, files=None, name=None, **kwargs):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        files = files or receipt_files(run["head_sha"], run["id"], **kwargs)
        return with_artifact(
            evidence,
            files,
            name=name or f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}",
        )

    def outcome(self, evidence):
        report, suite = self.suite(evidence)
        return report, suite

    def assert_suite(self, evidence, status, needle=None):
        report, suite = self.outcome(evidence)
        self.assertEqual(suite["status"], status, suite["reasons"])
        if needle:
            self.assertIn(needle, " ".join(suite["reasons"]))
        if status != "satisfied":
            self.assertNotEqual(report["verdict"], "RELEASED_CANDIDATE")
        return report, suite

    # The positive control: a real, complete, passing receipt satisfies the suite.
    def test_complete_receipt_satisfies_the_suite(self):
        report, suite = self.assert_suite(
            self.receipt_evidence(),
            "satisfied",
            "collected every one of 2 expected tests",
        )
        self.assertNotIn(
            "ci_suite:l9-projection-admission", report["unresolved_obligations"]
        )
        verdicts = suite["artifact_evidence"]["core_receipt_verdicts"]
        self.assertEqual([v["status"] for v in verdicts], ["satisfied"])

    def test_pull_request_receipt_binds_the_merge_and_base(self):
        self.wire()
        main = self.main()
        evidence = ci_evidence(self.repo.root, merge_of=main)
        run = evidence["run"]
        tested = evidence["tested_revision"]["sha"]
        files = receipt_files(tested, run["id"], event="pull_request", base=main)
        name = f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        _, suite = self.suite(with_artifact(evidence, files, name=name))
        self.assertEqual(suite["status"], "satisfied", suite["reasons"])
        stale = receipt_files(tested, run["id"], event="pull_request", base="0" * 40)
        evidence = ci_evidence(self.repo.root, merge_of=main)
        _, suite = self.suite(with_artifact(evidence, stale, name=name))
        self.assertEqual(suite["status"], "not_satisfied", suite["reasons"])
        self.assertIn("base.sha", " ".join(suite["reasons"]))

    # Stale or mismatched subject and coordinates: not_satisfied.
    def test_receipt_for_another_revision(self):
        self.assert_suite(
            self.receipt_evidence(tested_revision="1" * 40),
            "not_satisfied",
            "tested_revision",
        )

    def test_receipt_for_another_run_attempt(self):
        self.assert_suite(
            self.receipt_evidence(run_attempt=2), "not_satisfied", "run_attempt"
        )

    def test_receipt_for_another_repository(self):
        self.assert_suite(
            self.receipt_evidence(repository="Quantum-L9/other"),
            "not_satisfied",
            "repository",
        )

    def test_receipt_for_another_core_commit(self):
        self.assert_suite(
            self.receipt_evidence(core_sha="2" * 40), "not_satisfied", "core_sha"
        )

    def test_receipt_for_another_workflow_blob(self):
        self.assert_suite(
            self.receipt_evidence(workflow_blob="3" * 40),
            "not_satisfied",
            "workflow_blob",
        )

    def test_artifact_named_for_another_run(self):
        self.assert_suite(
            self.receipt_evidence(name=f"{cac.CORE_RECEIPT_ARTIFACT}1-1-{MATRIX}"),
            "not_satisfied",
            "is not of run",
        )

    # Incomplete or unknown evidence: unresolved, never satisfied.
    def test_unknown_completeness(self):
        self.assert_suite(
            self.receipt_evidence(
                completeness__complete="unknown", completeness__status="unknown"
            ),
            "unresolved",
            "does not prove collection complete",
        )

    def test_missing_expected_tests(self):
        self.assert_suite(
            self.receipt_evidence(completeness__missing=1),
            "unresolved",
            "collection complete",
        )

    def test_no_declared_roots(self):
        self.assert_suite(
            self.receipt_evidence(completeness__declared_roots=None),
            "unresolved",
            "collection complete",
        )

    def test_scoped_run(self):
        self.assert_suite(
            self.receipt_evidence(completeness__scope="scoped"),
            "unresolved",
            "collection",
        )

    def test_verdict_incomplete(self):
        self.assert_suite(
            self.receipt_evidence(verdict__result="incomplete"),
            "unresolved",
            "incomplete",
        )

    def test_obligation_unknown(self):
        self.assert_suite(
            self.receipt_evidence(
                obligations__3={
                    "id": "collection_complete",
                    "status": "unknown",
                    "detail": "x",
                }
            ),
            "unresolved",
            "collection_complete unknown",
        )

    def test_skipped_tests_do_not_satisfy(self):
        self.assert_suite(
            self.receipt_evidence(phases__0__counts__skipped=3),
            "unresolved",
            "skipped 3",
        )

    def test_suite_outside_the_declared_roots(self):
        self.assert_suite(
            self.receipt_evidence(suite_tests=()), "unresolved", "holds no test under"
        )

    def test_candidate_module_outside_the_expected_set(self):
        self.wire()
        self.repo.write(f"{SUITE}/test_more.py", "def test_m():\n    pass\n")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "a second suite module")
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        files = receipt_files(run["head_sha"], run["id"])
        name = f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        _, suite = self.suite(with_artifact(evidence, files, name=name))
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertIn("test_more.py", " ".join(suite["reasons"]))

    def test_older_schema_is_not_consumed(self):
        self.assert_suite(
            self.receipt_evidence(schema="l9.core-analyze-receipt/v2"),
            "unresolved",
            "/v4",
        )

    def test_unhashable_schema_is_unresolved_not_an_exception(self):
        # Codex review on #357: a list or object schema must not raise in the lookup.
        self.assert_suite(
            self.receipt_evidence(schema=[]), "unresolved", "receipt (schema"
        )

    # FND-L2c: each receipt version is judged by its own full-run completeness status.
    def test_v3_receipt_keeps_its_own_complete_status(self):
        self.assert_suite(
            self.receipt_evidence(
                schema="l9.core-analyze-receipt/v3", completeness__status="complete"
            ),
            "satisfied",
            "collected every one",
        )

    def test_v3_status_under_v4_is_not_complete(self):
        # v4 never emits `complete`; a v4 receipt carrying it is not Core's full-run record.
        self.assert_suite(
            self.receipt_evidence(completeness__status="complete"),
            "unresolved",
            "does not prove collection complete",
        )

    def test_v4_status_under_v3_is_not_complete(self):
        self.assert_suite(
            self.receipt_evidence(schema="l9.core-analyze-receipt/v3"),
            "unresolved",
            "does not prove collection complete",
        )

    # complete_scoped is complete only against its own selection (Core analyze_receipt._state).
    def test_v4_complete_scoped_selection_never_attests_the_full_suite(self):
        self.assert_suite(
            self.receipt_evidence(
                completeness__status="complete_scoped", completeness__scope="scoped"
            ),
            "unresolved",
            "'complete_scoped'",
        )

    def test_v4_complete_scoped_empty_selection_never_attests_the_full_suite(self):
        self.assert_suite(
            self.receipt_evidence(
                completeness__status="complete_scoped", completeness__scope="none"
            ),
            "unresolved",
            "'complete_scoped'",
        )

    def test_v4_complete_scoped_with_full_scope_is_still_not_full(self):
        self.assert_suite(
            self.receipt_evidence(completeness__status="complete_scoped"),
            "unresolved",
            "'complete_scoped'",
        )

    def test_v4_omitted(self):
        self.assert_suite(
            self.receipt_evidence(
                completeness__status="omitted",
                completeness__complete=False,
                completeness__missing=1,
                completeness__scope="scoped",
            ),
            "unresolved",
            "'omitted'",
        )

    def test_v4_unscoped_but_not_whole(self):
        self.assert_suite(
            self.receipt_evidence(
                completeness__complete=False,
                completeness__uncovered_roots=["ops/tests/**"],
            ),
            "unresolved",
            "'unscoped'",
        )

    def test_v4_unscoped_with_uncovered_root_even_if_marked_complete(self):
        self.assert_suite(
            self.receipt_evidence(completeness__uncovered_roots=["ops/tests/**"]),
            "unresolved",
            "does not prove collection complete",
        )

    def test_v4_unscoped_partial(self):
        self.assert_suite(
            self.receipt_evidence(completeness__partial=True),
            "unresolved",
            "does not prove collection complete",
        )

    # Failure: not_satisfied.
    def test_failed_run(self):
        self.assert_suite(
            self.receipt_evidence(
                verdict__result="fail",
                obligations__4={
                    "id": "tests_passed",
                    "status": "unsatisfied",
                    "detail": "1 failed",
                },
            ),
            "not_satisfied",
            "failed",
        )

    # Manipulated evidence: unresolved.
    def test_tampered_attachment(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        files = receipt_files(run["head_sha"], run["id"])
        files["expected-tests.json"] = files["expected-tests.json"].replace(
            '"missing": []', '"missing": [] '
        )
        name = f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        _, suite = self.suite(with_artifact(evidence, files, name=name))
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])
        self.assertIn("does not hash", " ".join(suite["reasons"]))

    def test_receipt_missing_from_its_artifact(self):
        self.wire()
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        files = receipt_files(run["head_sha"], run["id"])
        del files[cac.CORE_RECEIPT_FILE]
        name = f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        _, suite = self.suite(with_artifact(evidence, files, name=name))
        self.assertEqual(suite["status"], "unresolved", suite["reasons"])

    def test_two_receipts_for_one_attempt(self):
        evidence = self.receipt_evidence()
        record = copy.deepcopy(evidence["test_artifacts"][0])
        record["artifact"]["id"] += 1
        evidence["test_artifacts"].append(record)
        self.assert_suite(evidence, "unresolved", "2 Core receipts")

    def test_receipt_artifact_with_a_wrong_digest_is_a_defect(self):
        evidence = self.receipt_evidence()
        evidence["test_artifacts"][0]["artifact"]["digest"] = "sha256:" + "0" * 64
        self.assert_suite(evidence, "unresolved")

    # Adversarial receipts: missing, mistyped and self-contradicting fields (audit 2026-12-09).
    def mutated_evidence(self, mutate):
        """A complete, passing artifact whose receipt JSON ``mutate`` then edits in place.
        The test wires the repository once (``wire``) before calling this."""
        evidence = ci_evidence(self.repo.root)
        run = evidence["run"]
        files = receipt_files(run["head_sha"], run["id"])
        receipt = json.loads(files[cac.CORE_RECEIPT_FILE])
        mutate(receipt)
        files[cac.CORE_RECEIPT_FILE] = (
            json.dumps(receipt, indent=2, sort_keys=True) + "\n"
        )
        return with_artifact(
            evidence, files, name=f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        )

    def assert_mutations(self, cases, needle):
        self.wire()
        for label, mutate in cases:
            with self.subTest(label):
                self.assert_suite(self.mutated_evidence(mutate), "unresolved", needle)

    def test_missing_fields_are_unresolved(self):
        def drop(*path):
            def mutate(receipt):
                target = receipt
                for key in path[:-1]:
                    target = target[key]
                del target[path[-1]]

            return mutate

        self.assert_mutations(
            [
                ("no completeness", drop("completeness")),
                ("no raw_report", drop("raw_report")),
                ("no obligations", drop("obligations")),
                ("no failed count", drop("phases", 0, "counts", "failed")),
                ("no skipped count", drop("phases", 0, "counts", "skipped")),
                ("no completeness.missing", drop("completeness", "missing")),
            ],
            "receipt structure",
        )

    def test_mistyped_fields_are_unresolved_not_crashes(self):
        def put(value, *path):
            def mutate(receipt):
                target = receipt
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value

            return mutate

        self.assert_mutations(
            [
                # Each of these once reached an unchecked .values() / .get() or a
                # truthiness test that read a missing count as zero.
                ("raw_report a list", put([], "raw_report")),
                ("raw_report a string", put("x", "raw_report")),
                ("phases an object", put({}, "phases")),
                ("a phase not an object", put("test", "phases", 0)),
                ("failed null", put(None, "phases", 0, "counts", "failed")),
                ("errored false", put(False, "phases", 0, "counts", "errored")),
                ("skipped a string", put("0", "phases", 0, "counts", "skipped")),
                ("partial null", put(None, "phases", 0, "counts", "partial")),
                ("deselected negative", put(-1, "phases", 0, "counts", "deselected")),
                ("obligations a string", put("ok", "obligations")),
                ("verdict null", put(None, "verdict")),
                ("completeness a list", put([], "completeness")),
                ("completeness.missing null", put(None, "completeness", "missing")),
                (
                    "declared_roots a string",
                    put("**", "completeness", "declared_roots"),
                ),
                ("run_id a string", put("1", "run_id")),
                (
                    "attachment sha256 not hex",
                    put("z" * 64, "raw_report", "phases", "sha256"),
                ),
                (
                    "attachment bytes a string",
                    put("1", "raw_report", "phases", "bytes"),
                ),
            ],
            "receipt structure",
        )

    def test_self_contradicting_receipts_are_unresolved(self):
        def edit(**changes):
            def mutate(receipt):
                for path, value in changes.items():
                    target = receipt
                    keys = path.split("__")
                    for key in keys[:-1]:
                        target = (
                            target[int(key)]
                            if isinstance(target, list)
                            else target[key]
                        )
                    target[keys[-1]] = value

            return mutate

        self.assert_mutations(
            [
                (
                    "collected is not expected minus missing",
                    edit(completeness__collected=1),
                ),
                ("executed is not passed", edit(phases__0__counts__executed=99)),
                (
                    "passed fewer than collected",
                    edit(phases__0__counts__passed=1, phases__0__counts__executed=1),
                ),
            ],
            "contradicts itself",
        )
        # The receipt's expected count must be the attached expected set's size.
        inflated = edit(
            completeness__expected=3, completeness__collected=3,
            phases__0__counts__collected=3, phases__0__counts__executed=3,
            phases__0__counts__passed=3,
        )  # fmt: skip
        self.assert_suite(
            self.mutated_evidence(inflated), "unresolved", "receipt says 3"
        )

    def test_an_attachment_of_another_size_is_unresolved(self):
        self.wire()

        def mutate(receipt):
            receipt["raw_report"]["expected_tests"]["bytes"] += 1

        self.assert_suite(
            self.mutated_evidence(mutate), "unresolved", "sha256 and size"
        )

    # Supplemental audit 2026-12-09 (F333-01, F333-02, Q333-03): phase status, the
    # job's status, the phase's own collected count, duplicate phases, the selected
    # suite, the measuring report, the errors list and raw_report's required members.
    def test_a_failed_phase_or_job_is_not_satisfied(self):
        self.wire()
        cases = [
            ("phase failed", lambda r: r["phases"][0].__setitem__("status", "fail"),
             "phase 'test' failed"),
            ("job failed", lambda r: r["verdict"].__setitem__("job_status", "failure"),
             "job failed"),
        ]  # fmt: skip
        for label, mutate, needle in cases:
            with self.subTest(label):
                self.assert_suite(
                    self.mutated_evidence(mutate), "not_satisfied", needle
                )

    def test_a_phase_that_did_not_pass_is_unresolved(self):
        def status(value):
            return lambda r: r["phases"][0].__setitem__("status", value)

        self.assert_mutations(
            [("not run", status("not_run")), ("unknown", status("unknown"))],
            "not 'pass'",
        )

    def test_a_phase_status_outside_core_schema_is_unresolved(self):
        self.assert_mutations(
            [("bogus", lambda r: r["phases"][0].__setitem__("status", "bogus"))],
            "receipt structure",
        )

    def test_a_job_status_other_than_success_is_unresolved(self):
        self.assert_mutations(
            [
                (
                    "cancelled",
                    lambda r: r["verdict"].__setitem__("job_status", "cancelled"),
                ),
                ("null", lambda r: r["verdict"].__setitem__("job_status", None)),
            ],
            "not 'success'",
        )

    def test_a_duplicated_measuring_phase_is_unresolved(self):
        def duplicate(receipt):
            receipt["phases"].append(dict(receipt["phases"][0], status="fail"))

        self.assert_mutations([("duplicate", duplicate)], "2 time(s), not once")

    def test_a_phase_collecting_other_than_completeness_is_unresolved(self):
        self.assert_mutations(
            [("zero", lambda r: r["phases"][0]["counts"].__setitem__("collected", 0))],
            "contradicts itself",
        )

    def test_a_scoped_selected_suite_is_unresolved(self):
        def scoped(receipt):
            receipt["selected_suite"].update(action="scoped", scope_mode="scoped")

        self.assert_mutations([("scoped", scoped)], "not the full suite")

    def test_a_phase_without_its_measuring_report_is_unresolved(self):
        def detach(receipt):
            receipt["phases"][0].update(report=None, raw_report=None)

        self.assert_mutations([("no report", detach)], "no measuring report")

    def test_schema_required_members_are_enforced(self):
        self.assert_mutations(
            [
                ("errors an integer", lambda r: r.__setitem__("errors", 7)),
                ("errors not strings", lambda r: r.__setitem__("errors", [1])),
                ("raw_report lacks phases", lambda r: r["raw_report"].pop("phases")),
                ("raw_report extra member",
                 lambda r: r["raw_report"].__setitem__("other", None)),
                ("selected_suite null", lambda r: r.__setitem__("selected_suite", None)),
                ("job_status an integer",
                 lambda r: r["verdict"].__setitem__("job_status", 0)),
            ],
            "receipt structure",
        )  # fmt: skip

    # Re-audit 2026-12-09 (F333-04..06): Core's phase contract. The measured phase may
    # be an earlier one (validate); the final phase must pass too, the selected scope
    # binds only the final phase, and a phase's collected items may exceed the expected
    # identities it covers.
    @staticmethod
    def measured_earlier(final_status="pass", action="full"):
        def mutate(receipt):
            measured = dict(receipt["phases"][0], phase="validate")
            final = dict(receipt["phases"][0], phase="test", status=final_status)
            receipt["phases"] = [measured, final]
            receipt["completeness"]["phase"] = "validate"
            receipt["selected_suite"].update(action=action, scope_mode=action)

        return mutate

    def test_a_failed_final_phase_is_not_satisfied(self):
        self.wire()
        evidence = self.mutated_evidence(self.measured_earlier(final_status="fail"))
        self.assert_suite(evidence, "not_satisfied", "final phase 'test' failed")

    def test_a_final_phase_that_did_not_pass_is_unresolved(self):
        self.assert_mutations(
            [
                (s, self.measured_earlier(final_status=s))
                for s in ("not_run", "unknown")
            ],
            "final phase 'test'",
        )

    def test_an_earlier_full_measurement_with_a_scoped_final_phase_is_satisfied(self):
        self.wire()
        evidence = self.mutated_evidence(self.measured_earlier(action="scoped"))
        self.assert_suite(evidence, "satisfied", "validate phase collected every one")

    def test_more_collected_items_than_expected_identities_is_satisfied(self):
        self.wire()

        def extra(receipt):
            counts = receipt["phases"][0]["counts"]
            counts.update(
                collected=counts["collected"] + 1,
                executed=counts["executed"] + 1,
                passed=counts["passed"] + 1,
            )

        self.assert_suite(self.mutated_evidence(extra), "satisfied")

    def test_fewer_collected_items_than_expected_identities_is_unresolved(self):
        def fewer(receipt):
            receipt["phases"][0]["counts"]["collected"] -= 1

        self.assert_mutations([("fewer", fewer)], "contradicts itself")


class TestPhaseLeftToTheNightly(_CI):
    """Core runs no test phase on a pull request (TEST-NIGHTLY, 2026-12-21).

    Its log says so and its receipt measures the suite in the validate phase. The CI
    obligation then attests setup, validate and check, and the suite is still proven only
    by the receipt."""

    SUITE = SUITE
    PASS_LINE = "repository verification: PASS (required; v2; setup + validate + check)"
    DEFERRED = "TEST-NIGHTLY: no test phase on {}; the nightly full suite runs it"
    suite = SuiteArtifactEvidence.suite

    @staticmethod
    def obligations(**status):
        """Core's five obligations as a deferred run reports them; `status` changes some."""
        status = {"tests_passed": "unknown", **status}
        return [
            {"id": i, "status": status.get(i, "satisfied"), "detail": "as Core says"}
            for i in cac.CORE_OBLIGATIONS
        ]

    def setUp(self):
        super().setUp()
        self.repo.write(
            "Repo.mk",
            "repo-validate: repo-setup ## pins and closure\n"
            "\t@set -e; bash ops/audit-sha-pins.sh; \\\n"
            f"\tpython3 -m unittest discover -s {SUITE}\n"
            "\nrepo-test: ## the starter suite\n\t@bash ops/validate-starters.sh\n",
        )
        self.repo.write(f"{SUITE}/test_example.py", "def test_x():\n    pass\n")
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", "the suite in the validate phase")

    def evidence(self, event="pull_request", pass_line=PASS_LINE, extra=None):
        """A pull-request run as Core logs it now; `event` is the one its line names."""
        evidence = ci_evidence(self.repo.root, merge_of=self.main())
        extra = [self.DEFERRED.format(event)] if extra is None else extra
        return _relog(
            evidence,
            revision=evidence["tested_revision"]["sha"],
            pass_line=pass_line,
            extra=extra,
        )

    def with_receipt(self, evidence, **overrides):
        run = evidence["run"]
        tested = evidence["tested_revision"]["sha"]
        files = receipt_files(tested, run["id"], event=run["event"], base=self.main())
        validate = json.loads(files[cac.CORE_RECEIPT_FILE])["phases"][0]
        unmeasured = {
            **{k: None for k in validate["counts"]},
            "status": "unknown",
            "partial": None,
        }
        other = {"status": "pass", "report": None, "raw_report": None}
        overrides = {
            "phases": [
                {"phase": "setup", **other, "counts": unmeasured},
                {**validate, "phase": "validate"},
                {"phase": "check", **other, "counts": unmeasured},
            ],
            "completeness__phase": "validate",
            "selected_suite__action": "nightly",
            "obligations": self.obligations(),
            "verdict__result": "incomplete",
            **overrides,
        }
        files = receipt_files(
            tested, run["id"], event=run["event"], base=self.main(), **overrides
        )
        name = f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        return with_artifact(evidence, files, name=name)

    def assert_suite(self, evidence, status, needle):
        report, suite = self.suite(evidence)
        self.assertEqual(suite["status"], status, suite["reasons"])
        self.assertIn(needle, " ".join(suite["reasons"]))
        self.assertEqual(
            "ci_suite:l9-projection-admission" in report["unresolved_obligations"],
            status == "unresolved",
        )

    def test_the_deferral_and_the_receipt_satisfy_both_obligations(self):
        evidence = self.with_receipt(self.evidence())
        result = self.ci(evidence)
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(result["binding"]["test_scope"]["test_phase"], "nightly")
        self.assert_suite(evidence, "satisfied", "the validate phase collected every")

    def test_the_claim_names_what_ran_and_not_the_starter_suite(self):
        result = self.ci(self.evidence())
        self.assertIn("left to Core's nightly", result["obligation"])
        scope = result["binding"]["executed_scope"]
        self.assertEqual(scope["source"], "Repo.mk repo-validate (make validate)")
        self.assertEqual(scope["scripts"], ["ops/audit-sha-pins.sh"])
        self.assertNotIn("validate-starters", json.dumps(result["receipt"]))
        self.assertEqual(
            result["receipt"]["applicable_constraint_refs"], ["make validate"]
        )

    def test_the_claim_does_not_say_each_named_command_ran(self):
        # F-447-5: the recipe names the suite command; the claim is that the run passed.
        receipt = self.ci(self.evidence())["receipt"]
        self.assertIn(f"discover -s {SUITE}", receipt["claim"])
        self.assertIn("may not have run", receipt["claim"])
        self.assertNotIn("executed scope passed", receipt["claim"])

    def test_a_record_of_the_scope_base_does_not_narrow_a_deferred_run(self):
        # F-448-1, with the nightly statement.
        for name, line in BASE_RECORDS.items():
            with self.subTest(name):
                extra = [self.DEFERRED.format("pull_request"), line]
                evidence = self.with_receipt(self.evidence(extra=extra))
                result = self.ci(evidence)
                self.assertEqual(result["status"], "satisfied", result["reasons"])
                self.assertEqual(
                    result["binding"]["test_scope"]["test_phase"], "nightly"
                )
                self.assert_suite(evidence, "satisfied", "collected every")

    def test_a_subset_line_narrows_a_deferred_run(self):
        for name, lines in SUBSET_LINES.items():
            with self.subTest(name):
                extra = [self.DEFERRED.format("pull_request"), *lines]
                result = self.ci(self.evidence(extra=extra))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])
                self.assertIn("scoped", " ".join(result["reasons"]))

    def test_the_deferral_alone_does_not_prove_the_suite(self):
        self.assert_suite(self.evidence(), "unresolved", cac.CI_NOT_EXECUTED)

    def test_an_absent_test_phase_core_did_not_defer_is_narrower(self):
        for name, extra in {
            "no statement": [],
            "for another event": [self.DEFERRED.format("push")],
            "two events": [self.DEFERRED.format(e) for e in ("pull_request", "push")],
            "a mention": ["see " + self.DEFERRED.format("pull_request")],
        }.items():
            with self.subTest(name):
                result = self.ci(self.evidence(extra=extra))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])
                self.assertIn("phases not run: test", " ".join(result["reasons"]))

    def test_the_deferral_covers_the_test_phase_only(self):
        for gone in ("setup + ", "validate + ", " + check"):
            with self.subTest(gone):
                line = self.PASS_LINE.replace(gone, "")
                result = self.ci(self.evidence(pass_line=line))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])

    def test_the_suite_is_judged_as_strictly_as_before(self):
        for needle, status, overrides in (
            ("skipped 1", "unresolved", {"phases__1__counts__skipped": 1}),
            ("failed 1", "not_satisfied", {"phases__1__counts__failed": 1}),
            ("measured phase", "not_satisfied", {"phases__1__status": "fail"}),
            ("final phase", "not_satisfied", {"phases__2__status": "fail"}),
            ("collection complete", "unresolved", {"completeness__missing": 1}),
            ("final phase", "unresolved", {"completeness__phase": "check"}),
            ("0 time(s)", "unresolved", {"completeness__phase": "test"}),
        ):
            with self.subTest(needle=needle, overrides=overrides):
                evidence = self.with_receipt(self.evidence(), **overrides)
                self.assert_suite(evidence, status, needle)

    def test_only_the_deferred_test_phase_may_be_open(self):
        satisfied = self.obligations(tests_passed="satisfied")
        for needle, status, overrides in (
            ("'pass'", "unresolved", {"verdict__result": "pass"}),
            (
                "'pass'",
                "unresolved",
                {"verdict__result": "pass", "obligations": satisfied},
            ),
            ("'incomplete'", "unresolved", {"obligations": satisfied}),
            ("'unknown'", "unresolved", {"verdict__result": "unknown"}),
            ("failed", "not_satisfied", {"verdict__result": "fail"}),
            (
                "failed",
                "not_satisfied",
                {"obligations": self.obligations(tests_passed="unsatisfied")},
            ),
            *(
                (
                    f"{i} unknown",
                    "unresolved",
                    {"obligations": self.obligations(**{i: "unknown"})},
                )
                for i in cac.CORE_OBLIGATIONS
                if i != "tests_passed"
            ),
        ):
            with self.subTest(needle=needle, overrides=overrides):
                evidence = self.with_receipt(self.evidence(), **overrides)
                self.assert_suite(evidence, status, needle)

    def test_an_open_test_obligation_is_refused_when_nothing_was_deferred(self):
        evidence = self.with_receipt(self.evidence(), selected_suite__action="full")
        self.assert_suite(evidence, "unresolved", "tests_passed unknown")

    def test_the_log_and_the_receipt_must_agree(self):
        ran_whole = {
            "selected_suite__action": "full",
            "obligations": self.obligations(tests_passed="satisfied"),
            "verdict__result": "pass",
        }
        evidence = self.with_receipt(self.evidence(), **ran_whole)
        self.assert_suite(evidence, "unresolved", "the bound log says nightly")
        ran = self.evidence(pass_line=CI_PASS_LINE, extra=[])
        self.assert_suite(self.with_receipt(ran), "unresolved", "log says it ran")


class ContradictionsOutweighAReceipt(unittest.TestCase):
    """F333-03: contradicting accounts of the suite stay unresolved beside a receipt;
    absent or incomplete legacy reports do not weigh against it."""

    RECEIPT = ("satisfied", ["one accepted Core receipt"])
    MODULE = f"{SUITE}/test_example.py"

    def report(self, source, cases, collected=None):
        return {
            "source": source,
            "cases": cases,
            "failed_collectors": [],
            "collected": collected,
            "deselected": 0,
            "collector_modules": [self.MODULE],
            "exitcode": 0,
        }

    def combined(self, reports, log=None, receipts=None):
        found = {"reports": reports, "artifacts": [], "defects": []}
        verdict = cac._suite_verdict(SUITE, found, log, [self.MODULE])
        return cac._combine_suite_verdicts(
            verdict, [self.RECEIPT] if receipts is None else receipts, []
        )

    def test_contradictory_reports_stay_unresolved(self):
        a, b = f"{self.MODULE}::test_a", f"{self.MODULE}::test_b"
        status, reasons = self.combined(
            [self.report("one", {a: "passed"}), self.report("two", {b: "passed"})]
        )
        self.assertEqual(status, "unresolved", reasons)
        self.assertIn(cac.CI_CONTRADICTORY, " ".join(reasons))

    def test_a_report_contradicting_the_bound_log_stays_unresolved(self):
        a, b = f"{self.MODULE}::test_a", f"{self.MODULE}::test_b"
        status, reasons = self.combined(
            [self.report("one", {a: "passed"})], log={"nodes": {b: "passed"}}
        )
        self.assertEqual(status, "unresolved", reasons)
        self.assertIn(cac.CI_CONTRADICTORY, " ".join(reasons))

    def test_absent_or_incomplete_legacy_reports_do_not_block_a_receipt(self):
        a = f"{self.MODULE}::test_a"
        self.assertEqual(self.combined([])[0], "satisfied")
        self.assertEqual(
            self.combined([self.report("junit", {a: "passed"})])[0], "satisfied"
        )

    def test_a_failure_still_wins(self):
        a = f"{self.MODULE}::test_a"
        status, _ = self.combined([self.report("one", {a: "failed"})])
        self.assertEqual(status, "not_satisfied")


# --------------------------------------------------------------------------------------
# FND-L2c / A42: real Core receipts, recorded. Each archive is the artifact's zip exactly as
# GET /repos/Quantum-L9/.github/actions/artifacts/{id}/zip returned it (its sha256 is the
# artifact digest). records.json keeps, beside each, the REST records that bind it, each from
# a source other than the receipt (records.json `sources`): the run attempt, the tested
# merge commit and its parents, Core's org-ci.yml at the receipt's core_sha, and the test
# modules of the tested tree. Recorded with `recorded: true`; never regenerated by a test.

RECORDED_RECEIPTS = Path(__file__).with_name("recorded_core_receipts")


def _recorded_receipts():
    records = json.loads((RECORDED_RECEIPTS / "records.json").read_text())
    return {str(r["artifact"]["id"]): r for r in records}


class RecordedCoreReceipts(unittest.TestCase):
    """The consumer against receipts Core actually wrote on this repository."""

    SUITE = cac.CI_SUITES["l9-projection-admission"]

    def judge(self, artifact_id):
        record = _recorded_receipts()[artifact_id]
        archive = (RECORDED_RECEIPTS / record["archive"]).read_bytes()
        info, files, rejected = cac._artifact_reports(
            {
                "artifact": record["artifact"],
                "archive_base64": base64.b64encode(archive).decode(),
            },
            record["run"],
        )
        self.assertIsNone(rejected, rejected)
        self.assertFalse(info["unrelated"])
        entry = {"artifact": info, "files": dict(files)}
        return record, cac.core_receipt_verdict(
            entry, {"binding": record["binding"]}, self.SUITE, record["suite_files"]
        )

    def test_recorded_binding_is_independent_of_the_receipt(self):
        # The merge the pull-request run tested has exactly [base, head] as parents.
        for record in _recorded_receipts().values():
            with self.subTest(artifact=record["artifact"]["id"]):
                binding = record["binding"]
                self.assertEqual(
                    binding["run_id"], record["artifact"]["workflow_run"]["id"]
                )
                if binding["event"] == "pull_request":
                    self.assertEqual(
                        record["merge_parents"],
                        [binding["base_revision"], record["run"]["head_sha"]],
                    )

    def test_real_v4_full_run_receipt_satisfies_the_suite(self):
        # Run 48645474775 (#354 head 09a0daa3, tested merge e86cafbd): complete true,
        # status unscoped, scope full, 129 expected = collected, all five obligations met.
        record, (status, reasons) = self.judge("16457310641")
        self.assertEqual(record["observed"]["schema"], "l9.core-analyze-receipt/v4")
        self.assertEqual(record["observed"]["completeness_status"], "unscoped")
        self.assertEqual(status, "satisfied", reasons)
        self.assertIn("collected every one of 129 expected tests", reasons[0])

    def test_real_v3_full_run_receipt_still_satisfies_the_suite(self):
        # Run 48441125672 (#349 head b38362bb), written by Core before #521.
        record, (status, reasons) = self.judge("16353111627")
        self.assertEqual(record["observed"]["schema"], "l9.core-analyze-receipt/v3")
        self.assertEqual(status, "satisfied", reasons)

    def test_real_receipts_that_are_not_whole_never_satisfy(self):
        # v4 unknown (cancelled run), v3 incomplete (complete false), v3 unknown.
        for artifact_id in ("16461833902", "16329754908", "16323101009"):
            with self.subTest(artifact=artifact_id):
                record, (status, reasons) = self.judge(artifact_id)
                self.assertNotEqual(record["observed"]["complete"], True)
                self.assertEqual(status, "unresolved", reasons)

    def test_real_v4_receipt_does_not_satisfy_another_tested_revision(self):
        record = _recorded_receipts()["16457310641"]
        record["binding"]["tested_revision"] = record["run"]["head_sha"]
        archive = (RECORDED_RECEIPTS / record["archive"]).read_bytes()
        info, files, _ = cac._artifact_reports(
            {
                "artifact": record["artifact"],
                "archive_base64": base64.b64encode(archive).decode(),
            },
            record["run"],
        )
        status, reasons = cac.core_receipt_verdict(
            {"artifact": info, "files": dict(files)},
            {"binding": record["binding"]},
            self.SUITE,
            record["suite_files"],
        )
        self.assertEqual(status, "not_satisfied", reasons)
        self.assertIn("tested_revision", " ".join(reasons))


from _invocation import load_tests  # noqa: F401  one invocation per test

if __name__ == "__main__":
    unittest.main()
