"""capture_ci_evidence.py: the ``--ci-evidence`` envelope, captured and fail closed.

No test here reaches GitHub. The tool's one transport is ``RestGitHub._fetch`` (``gh api
--method GET``); every test replaces it with a table of recorded bodies, and the process
gateway behind it (``admission_runtime._run``) is replaced with a refusal, so a read the
table does not hold is a failed read and a test that forgets the table cannot call out.

The positive case feeds the captured envelope to the unchanged consumer
(``check_admission_closure.ci_verification`` and ``ci_suite_obligations``): the capture is
what the checker reads. Every other case removes or changes one record and must end with
a non-zero exit and no file.
"""

from __future__ import annotations

import base64
import contextlib
import copy
import importlib
import io
import json
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

_SCRIPTS = str(Path(__file__).resolve().parent.parent / "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import admission_runtime as rt
import check_admission_closure as cac
from test_check_admission_closure import build, ci_evidence, ci_log
from test_ci_evidence_obligation import MATRIX, receipt_files, with_artifact

capture_ci_evidence = importlib.import_module("capture_ci_evidence")

REPO = f"repos/{rt.REPOSITORY}"
JOB = cac.CI_DEFAULT_REQUIREMENT["job"]
TOKEN = "fixture-token-that-must-never-be-printed"


def _refuse_process(argv: list[str], **_: Any) -> Any:
    raise AssertionError(f"unstubbed process call in a capture test: {argv[:3]}")


class _Capture(unittest.TestCase):
    """One green pull-request run of a synthetic candidate, as REST bodies by path."""

    @classmethod
    def setUpClass(cls) -> None:
        cls._holder = Path(tempfile.mkdtemp())
        repo = build(cls._holder / "repo")
        suite = cac.CI_SUITES["l9-projection-admission"]
        repo.write(
            "Repo.mk",
            "repo-test: ## the starter suite\n\t@bash ops/validate-starters.sh\n",
        )
        repo.write("ops/validate-starters.sh", "#!/bin/bash\necho starters\n")
        repo.write(f"{suite}/test_example.py", "def test_x():\n    pass\n")
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "starter CI scope and the admission suites")
        cls.repo = repo
        cls.main = repo.git("rev-parse", "origin/main")
        cls.head = repo.git("rev-parse", "HEAD")
        evidence = ci_evidence(repo.root, merge_of=cls.main)
        run = evidence["run"]
        files = receipt_files(
            evidence["tested_revision"]["sha"],
            run["id"],
            event="pull_request",
            base=cls.main,
        )
        with_artifact(
            evidence, files, name=f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        )
        cls.source = evidence

    @classmethod
    def tearDownClass(cls) -> None:
        shutil.rmtree(cls._holder)

    def setUp(self) -> None:
        self.evidence = copy.deepcopy(self.source)
        self.out = Path(tempfile.mkdtemp()) / "ci.json"
        self.addCleanup(shutil.rmtree, self.out.parent)
        self.read: list[str] = []
        self.table = self._table()
        for patch in (
            mock.patch.object(rt, "_run", _refuse_process),
            mock.patch.object(
                rt.RestGitHub, "_fetch", lambda reader, path: self._lookup(path)
            ),
            mock.patch.dict(os.environ, {"GH_TOKEN": TOKEN, "GITHUB_TOKEN": TOKEN}),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def _lookup(self, path: str) -> bytes:
        """The recorded body of one GET; a path the table lacks is a failed read."""
        self.read.append(path)
        if path not in self.table:
            raise rt.EvidenceUnavailable(
                rt.EVIDENCE_UNAVAILABLE, f"GitHub read failed: {path}: HTTP 404"
            )
        return self.table[path]

    def _table(self) -> dict[str, bytes]:
        evidence = self.evidence
        run, job = evidence["run"], evidence["jobs"]["jobs"][0]
        attempt = f"{REPO}/actions/runs/{run['id']}/attempts/{run['run_attempt']}"
        definition = evidence["workflow_definition"]
        core = f"repos/{definition['repository']}"
        path = cac.CI_DEFAULT_REQUIREMENT["workflow_path"]
        artifacts = evidence["test_artifacts"]
        tested = evidence["tested_revision"]
        check = {
            "id": job["id"],
            "name": JOB,
            "head_sha": self.head,
            "app": {"id": rt.GITHUB_ACTIONS_APP_ID},
            "status": "completed",
            "conclusion": "success",
        }
        bodies: dict[str, Any] = {
            f"{REPO}/pulls/416": {"number": 416, "head": {"sha": self.head}},
            f"{REPO}/commits/{self.head}/check-runs?per_page=100&page=1": {
                "total_count": 1,
                "check_runs": [check],
            },
            f"{REPO}/actions/jobs/{job['id']}": {
                "id": job["id"],
                "run_id": run["id"],
                "run_attempt": run["run_attempt"],
            },
            attempt: run,
            f"{attempt}/jobs?per_page=100&page=1": evidence["jobs"],
            f"{core}/contents/{path}?ref={definition['ref']}": definition["content"],
            f"{core}/compare/{definition['ref']}...main": evidence["workflow_ancestry"],
            f"{REPO}/git/commits/{tested['sha']}": tested,
            f"{REPO}/actions/runs/{run['id']}/artifacts?per_page=100&page=1": {
                "total_count": len(artifacts),
                "artifacts": [a["artifact"] for a in artifacts],
            },
        }
        table = {key: json.dumps(body).encode() for key, body in bodies.items()}
        table[f"{REPO}/actions/jobs/{job['id']}/logs"] = evidence["job_log"][
            "text"
        ].encode()
        for record in artifacts:
            table[f"{REPO}/actions/artifacts/{record['artifact']['id']}/zip"] = (
                base64.b64decode(record["archive_base64"])
            )
        return table

    def put(self, suffix: str, body: Any) -> None:
        """Replace the one recorded body whose path ends with *suffix*."""
        (key,) = [k for k in self.table if k.endswith(suffix)]
        self.table[key] = body if isinstance(body, bytes) else json.dumps(body).encode()

    def body(self, suffix: str) -> Any:
        (key,) = [k for k in self.table if k.endswith(suffix)]
        return json.loads(self.table[key])

    def drop(self, suffix: str) -> None:
        (key,) = [k for k in self.table if k.endswith(suffix)]
        del self.table[key]

    def run_tool(self, *extra: str) -> tuple[int, str, str]:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = capture_ci_evidence.main(
                ["--head-sha", self.head, "--out", str(self.out), *extra]
            )
        return code, out.getvalue(), err.getvalue()

    def refused(self, code: int, reason: str, *extra: str) -> None:
        got, out, err = self.run_tool(*extra)
        self.assertEqual(got, code, err)
        self.assertRegex(err, reason)
        self.assertEqual(out, "")
        self.assertFalse(self.out.exists(), "a refused capture wrote an envelope")
        self.assertEqual(list(self.out.parent.iterdir()), [])


class CapturedEnvelope(_Capture):
    def test_capture_is_what_the_checker_consumes(self) -> None:
        code, out, err = self.run_tool("--pr", "416")
        self.assertEqual(code, 0, err)
        evidence = cac.load_ci_evidence(self.out)
        self.assertIs(evidence["recorded"], True)
        ci = cac.ci_verification(self.repo.root, evidence, main_revision=self.main)
        self.assertEqual(ci["status"], "satisfied", ci["reasons"])
        suites = cac.ci_suite_obligations(self.repo.root, ci, evidence)
        self.assertEqual(
            {name: s["status"] for name, s in suites.items()},
            {"l9-projection-admission": "satisfied"},
            suites,
        )
        summary = json.loads(out)
        self.assertEqual(summary["written"], str(self.out))
        self.assertEqual(summary["head_sha"], self.head)
        self.assertEqual(summary["run_id"], self.evidence["run"]["id"])

    def test_envelope_holds_the_bodies_as_github_served_them(self) -> None:
        self.assertEqual(self.run_tool()[0], 0)
        evidence = json.loads(self.out.read_text(encoding="utf-8"))
        expected = dict(self.source, recorded=True)
        self.assertEqual(evidence, json.loads(json.dumps(expected)))

    def test_only_listed_records_are_read_and_no_token_is_written(self) -> None:
        code, out, err = self.run_tool()
        self.assertEqual(code, 0, err)
        self.assertEqual(sorted(set(self.read)), sorted(set(self.table) - {PULL}))
        for text in (out, err, self.out.read_text(encoding="utf-8")):
            self.assertNotIn(TOKEN, text)

    def test_an_existing_file_is_never_replaced(self) -> None:
        self.out.write_text("earlier evidence\n", encoding="utf-8")
        code, out, err = self.run_tool()
        self.assertEqual((code, out), (2, ""), err)
        self.assertRegex(err, "exists")
        self.assertEqual(self.out.read_text(encoding="utf-8"), "earlier evidence\n")


PULL = f"{REPO}/pulls/416"


class AdmissionRunCapture(_Capture):
    """Core's log says it left `make validate` to its nightly: the admission run is read."""

    RUN = 52000
    JOB_ID = 52001

    def _table(self) -> dict[str, bytes]:
        core = self.evidence
        tested = core["tested_revision"]
        core["job_log"]["text"] = ci_log(
            revision=tested["sha"],
            pass_line="repository verification: PASS (required; v2; setup + check)",
            extra=[
                "TEST-NIGHTLY: no test phase on pull_request; the nightly full suite runs it",
                (
                    "make validate does not run on pull_request: the nightly full suite "
                    "runs it (docs/test-phase-nightly.md)"
                ),
            ],
        )
        table = super()._table()
        path = cac.ADMISSION_RUN["workflow_path"]
        admission = ci_evidence(
            self.repo.root, merge_of=self.main, id=self.RUN, path=path
        )
        job = admission["jobs"]["jobs"][0]
        job.update(id=self.JOB_ID, name=cac.ADMISSION_RUN["job"])
        with_artifact(
            admission,
            {"admission-suite-report.json": "{}"},
            id=777,
            name=f"{cac.ADMISSION_REPORT_ARTIFACT}{self.RUN}-1",
        )
        report = admission["test_artifacts"][0]
        attempt = f"{REPO}/actions/runs/{self.RUN}/attempts/1"
        checks = f"{REPO}/commits/{self.head}/check-runs?per_page=100&page=1"
        runs = json.loads(table[checks])["check_runs"]
        runs.append(dict(runs[0], id=self.JOB_ID, name=cac.ADMISSION_RUN["job"]))
        other = {"id": 778, "name": "admission-evidence"}
        bodies: dict[str, Any] = {
            checks: {"total_count": 2, "check_runs": runs},
            f"{REPO}/actions/jobs/{self.JOB_ID}": {
                "id": self.JOB_ID,
                "run_id": self.RUN,
                "run_attempt": 1,
            },
            attempt: admission["run"],
            f"{attempt}/jobs?per_page=100&page=1": admission["jobs"],
            f"{REPO}/contents/{path}?ref={self.head}": {"path": path, "sha": "1" * 40},
            f"{REPO}/actions/runs/{self.RUN}/artifacts?per_page=100&page=1": {
                "total_count": 2,
                "artifacts": [other, report["artifact"]],
            },
        }
        table |= {key: json.dumps(body).encode() for key, body in bodies.items()}
        table[f"{REPO}/actions/jobs/{self.JOB_ID}/logs"] = (
            f"  REVISION: {tested['sha']}\n".encode()
        )
        table[f"{REPO}/actions/artifacts/777/zip"] = base64.b64decode(
            report["archive_base64"]
        )
        return table

    def test_the_admission_run_is_captured_with_its_report_only(self) -> None:
        code, _, err = self.run_tool()
        self.assertEqual(code, 0, err)
        run = cac.load_ci_evidence(self.out)["admission_run"]
        self.assertEqual(run["run"]["id"], self.RUN)
        self.assertEqual([a["artifact"]["id"] for a in run["test_artifacts"]], [777])
        self.assertEqual(run["workflow_definition"]["ref"], self.head)
        ci = cac.ci_verification(self.repo.root, {"recorded": True, **run})
        self.assertIsNotNone(ci["binding"], ci["reasons"])

    def test_no_admission_run_on_the_head(self) -> None:
        body = self.body("check-runs?per_page=100&page=1")
        body["check_runs"].pop()
        self.put("check-runs?per_page=100&page=1", dict(body, total_count=1))
        self.refused(1, "no 'admission-suite' check run")

    def test_an_admission_run_that_did_not_succeed(self) -> None:
        run = self.body(f"runs/{self.RUN}/attempts/1")
        self.put(f"runs/{self.RUN}/attempts/1", dict(run, conclusion="failure"))
        self.refused(1, "the admission run 52000 attempt 1 is completed/failure")

    def test_an_admission_run_for_another_revision(self) -> None:
        run = self.body(f"runs/{self.RUN}/attempts/1")
        self.put(f"runs/{self.RUN}/attempts/1", dict(run, head_sha="9" * 40))
        self.refused(1, f"is for {'9' * 40}, not {self.head}")

    def test_an_admission_run_with_no_report(self) -> None:
        listing = f"runs/{self.RUN}/artifacts?per_page=100&page=1"
        self.put(listing, {"total_count": 0, "artifacts": []})
        self.refused(2, "no admission suite report artifact")

    def test_an_admission_log_without_one_revision(self) -> None:
        self.put(f"jobs/{self.JOB_ID}/logs", b"ran\n")
        self.refused(2, "names 0 REVISION")


class FailClosed(_Capture):
    """Each case changes one record: non-zero exit, a named reason and no envelope."""

    def checks(self, *rows: dict[str, Any], total: int | None = None) -> None:
        base = self.body("check-runs?per_page=100&page=1")["check_runs"][0]
        runs = [dict(base, **row) for row in rows]
        self.put(
            "check-runs?per_page=100&page=1",
            {"total_count": len(runs) if total is None else total, "check_runs": runs},
        )

    def test_no_run_of_the_required_check(self) -> None:
        self.checks({"name": "CodeQL"})
        self.refused(1, "no 'Analyze \\(central Core\\)' check run")

    def test_required_check_from_another_app_does_not_count(self) -> None:
        self.checks({"app": {"id": 4376221}})
        self.refused(1, "no 'Analyze \\(central Core\\)' check run")

    def test_check_run_for_another_revision(self) -> None:
        self.checks({"head_sha": "9" * 40})
        self.refused(1, f"is for {'9' * 40}, not {self.head}")

    def test_check_run_that_failed(self) -> None:
        self.checks({"conclusion": "failure"})
        self.refused(1, "concluded failure")

    def test_check_run_still_running(self) -> None:
        self.checks({"status": "in_progress", "conclusion": None})
        self.refused(1, "is in_progress, not completed")

    def test_a_later_failed_run_supersedes_an_earlier_success(self) -> None:
        first = self.body("check-runs?per_page=100&page=1")["check_runs"][0]["id"]
        self.checks({}, {"id": first + 1, "conclusion": "failure"})
        self.refused(1, f"check run {first + 1} concluded failure")

    def test_truncated_check_run_listing(self) -> None:
        self.checks({}, total=2)
        self.table[f"{REPO}/commits/{self.head}/check-runs?per_page=100&page=2"] = (
            json.dumps({"total_count": 2, "check_runs": []}).encode()
        )
        self.refused(2, "the listing is incomplete \\(1 of 2 check_runs\\)")

    def test_check_run_listing_that_cannot_be_read(self) -> None:
        self.drop("check-runs?per_page=100&page=1")
        self.refused(2, "GitHub read failed")

    def test_body_that_is_not_json(self) -> None:
        self.put("check-runs?per_page=100&page=1", b"<html>rate limited</html>")
        self.refused(2, "not JSON")

    def test_run_attempt_for_another_revision(self) -> None:
        run = dict(self.evidence["run"], head_sha="9" * 40)
        self.put(f"/attempts/{run['run_attempt']}", run)
        self.refused(1, f"is for {'9' * 40}, not {self.head}")

    def test_run_attempt_that_did_not_succeed(self) -> None:
        run = dict(self.evidence["run"], conclusion="cancelled")
        self.put(f"/attempts/{run['run_attempt']}", run)
        self.refused(1, "completed/cancelled, not completed/success")

    def test_job_that_did_not_succeed(self) -> None:
        jobs = copy.deepcopy(self.evidence["jobs"])
        jobs["jobs"][0]["conclusion"] = "failure"
        self.put("/jobs?per_page=100&page=1", jobs)
        self.refused(1, "concluded failure")

    def test_truncated_jobs_listing(self) -> None:
        jobs = dict(self.evidence["jobs"], total_count=2)
        self.put("/jobs?per_page=100&page=1", jobs)
        self.refused(2, "GitHub read failed|the listing is incomplete")

    def test_job_log_that_cannot_be_read(self) -> None:
        self.drop("/logs")
        self.refused(2, "GitHub read failed")

    def test_empty_job_log(self) -> None:
        self.put("/logs", b"\n")
        self.refused(2, "is empty")

    def test_log_without_a_workflow_commit(self) -> None:
        text = self.evidence["job_log"]["text"]
        kept = [ln for ln in text.splitlines(True) if "CORE_SHA" not in ln]
        self.put("/logs", "".join(kept).encode())
        self.refused(2, "does not name exactly one CORE_SHA")

    def test_log_without_a_tested_revision(self) -> None:
        text = self.evidence["job_log"]["text"]
        kept = [ln for ln in text.splitlines(True) if "REVISION" not in ln]
        self.put("/logs", "".join(kept).encode())
        self.refused(2, "does not name exactly one REVISION")

    def test_workflow_definition_that_cannot_be_read(self) -> None:
        self.drop(f"?ref={self.evidence['workflow_definition']['ref']}")
        self.refused(2, "GitHub read failed")

    def test_no_receipt_artifact(self) -> None:
        self.put("/artifacts?per_page=100&page=1", {"total_count": 0, "artifacts": []})
        self.refused(2, "no Core receipt artifact")

    def test_receipt_of_another_attempt_only(self) -> None:
        listing = self.body("/artifacts?per_page=100&page=1")
        run = self.evidence["run"]
        listing["artifacts"][0]["name"] = (
            f"{cac.CORE_RECEIPT_ARTIFACT}{run['id']}-2-{MATRIX}"
        )
        self.put("/artifacts?per_page=100&page=1", listing)
        self.refused(2, "no Core receipt artifact")

    def test_truncated_artifact_listing(self) -> None:
        listing = self.body("/artifacts?per_page=100&page=1")
        listing["total_count"] = 2
        self.put("/artifacts?per_page=100&page=1", listing)
        self.refused(2, "GitHub read failed|the listing is incomplete")

    def test_expired_receipt_artifact(self) -> None:
        listing = self.body("/artifacts?per_page=100&page=1")
        listing["artifacts"][0]["expired"] = True
        self.put("/artifacts?per_page=100&page=1", listing)
        self.refused(2, "expired")

    def test_receipt_archive_that_cannot_be_read(self) -> None:
        self.drop("/zip")
        self.refused(2, "GitHub read failed")

    def test_receipt_archive_that_does_not_hash_to_its_digest(self) -> None:
        self.put("/zip", b"PK truncated")
        self.refused(2, "hashes to sha256:")

    def test_pull_request_at_another_head(self) -> None:
        self.put("/pulls/416", {"number": 416, "head": {"sha": "9" * 40}})
        self.refused(1, f"#416 is at {'9' * 40}", "--pr", "416")

    def test_pull_request_that_cannot_be_read(self) -> None:
        self.drop("/pulls/416")
        self.refused(2, "GitHub read failed", "--pr", "416")

    def test_head_that_is_not_a_commit_id(self) -> None:
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = capture_ci_evidence.main(
                ["--head-sha", "80b3dd0c", "--out", str(self.out)]
            )
        self.assertEqual(code, 2, err.getvalue())
        self.assertFalse(self.out.exists())
        self.assertEqual(self.read, [])


class RefusesUnstubbedTransport(unittest.TestCase):
    """Without a transport table the process gateway refuses: nothing reaches GitHub."""

    def test_a_capture_without_a_table_cannot_call_out(self) -> None:
        out = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, out)
        with (
            mock.patch.object(rt, "_run", _refuse_process),
            self.assertRaisesRegex(AssertionError, "unstubbed process call"),
        ):
            capture_ci_evidence.main(["--head-sha", "8" * 40, "--out", str(out / "ci")])
        self.assertEqual(list(out.iterdir()), [])

    def test_the_only_process_the_transport_runs_is_a_get(self) -> None:
        seen: list[list[str]] = []

        def record(argv: list[str], **_: Any) -> Any:
            seen.append(argv)
            raise AssertionError("unstubbed process call")

        with mock.patch.object(rt, "_run", record), self.assertRaises(AssertionError):
            rt.RestGitHub()._fetch("repos/x/y/commits/z/check-runs")
        self.assertEqual(seen[0][:4], ["gh", "api", "--method", "GET"])


from _invocation import load_tests  # noqa: F401  one invocation per test
