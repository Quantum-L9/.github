"""The admission run: what proves the admission suite when Core leaves `make validate` out.

Since 2026-12-26 Core runs no `make validate` on a pull request (l9-ci-core#801), so its
receipt cannot carry this suite. The admission-suite job of
.github/workflows/projection-admission-tests.yml runs it, and its report is accepted only
when it is bound to the exact candidate, written by main's own workflow and runner, and holds
exactly the tests listed from the tested tree, every one passed. Each test here moves one of
those facts. Nothing reaches the network.
"""

import copy
import json
import shutil
import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac
import run_admission_suite as runner
from test_check_admission_closure import ci_evidence, ci_log
from test_ci_evidence_obligation import _CI, SUITE, with_artifact

ROOT = Path(__file__).resolve().parents[4]
WORKFLOW = cac.ADMISSION_RUN["workflow_path"]
PASS_LINE = "repository verification: PASS (required; v2; setup + check)"
#: Core's line since 2026-12-29, verbatim (Quantum-L9/.github#498, Analyze (central Core)).
STOPPED_LINE = (
    "repository verification: PASS (required; v2; setup + validate + check; make validate "
    "stopped at its 60 s ceiling; the nightly full suite runs it (not a failure, and not a "
    "pass))"
)
DEFERRED = {
    "test": "TEST-NIGHTLY: no test phase on {}; the nightly full suite runs it",
    "validate": (
        "make validate does not run on {}: the nightly full suite runs it "
        "(docs/test-phase-nightly.md)"
    ),
}
TESTS = """
    import unittest


    class T(unittest.TestCase):
        def test_a(self):
            self.assertTrue(True)

        def test_b(self):
            self.assertTrue(True)
"""
IDS = ("test_example.T.test_a", "test_example.T.test_b")


def lines(event="pull_request", *phases):
    return [DEFERRED[p].format(event) for p in phases or ("test", "validate")]


class AdmissionRun(_CI):
    """A candidate one commit ahead of a main that already holds the workflow and runner."""

    def setUp(self):
        super().setUp()
        self.repo.write(WORKFLOW, "name: Projection admission tests\n")
        self.repo.write(cac.ADMISSION_RUNNER, Path(runner.__file__).read_text())
        self.repo.write(f"{SUITE}/test_example.py", textwrap.dedent(TESTS))
        self.repo.write("Repo.mk", 'repo-check: ## static\n\t@echo "checked"\n')
        self.commit("the admission workflow, on main")
        self.repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
        self.repo.write("docs/candidates/x.md", "a candidate record\n")
        self.commit("the candidate")

    def commit(self, message):
        self.repo.git("add", "-A")
        self.repo.git("commit", "-q", "-m", message)

    def core(self, pass_line=PASS_LINE, extra=None):
        """Core's own run, as it logs one that left validate and test to the nightly."""
        evidence = ci_evidence(self.repo.root, merge_of=self.main())
        evidence["job_log"]["text"] = ci_log(
            revision=evidence["tested_revision"]["sha"],
            pass_line=pass_line,
            extra=lines() if extra is None else extra,
        )
        return evidence

    def report(self, tested, **changes):
        return {
            "schema": runner.SCHEMA,
            "suite": SUITE,
            "revision": tested["sha"],
            "tree": tested["tree"]["sha"],
            "tests": dict.fromkeys(IDS, "passed"),
            **changes,
        }

    def admission(self, report=None, files=None, **meta):
        """The admission run's records, and its report unless `files` replaces it."""
        run = ci_evidence(self.repo.root, merge_of=self.main(), path=WORKFLOW, id=52000)
        job = run["jobs"]["jobs"][0]
        job["name"] = cac.ADMISSION_RUN["job"]
        job["steps"] = [
            {"name": n, "number": i, "status": "completed", "conclusion": "success"}
            for i, n in enumerate(
                ("Validate the semantic foundation", cac.ADMISSION_RUN["step"]), 1
            )
        ]
        tested = run["tested_revision"]
        run["job_log"]["text"] = f"  REVISION: {tested['sha']}\n" * 2
        run["workflow_definition"] = {
            "repository": cac.REPOSITORY,
            "ref": self.head(),
            "content": {
                "type": "file",
                "path": WORKFLOW,
                "sha": self.repo.git("rev-parse", f"HEAD:{WORKFLOW}"),
            },
        }
        del run["workflow_ancestry"]
        if files is None:
            files = {runner.REPORT_FILE: json.dumps(report or self.report(tested))}
        name = f"{cac.ADMISSION_REPORT_ARTIFACT}{run['run']['id']}-1"
        return with_artifact(run, files, **{"name": name, **meta})

    def evidence(self, admission=None, **core):
        return {**self.core(**core), "admission_run": admission or self.admission()}

    def changed(self, **changes):
        tested = self.core()["tested_revision"]
        return self.admission(self.report(tested, **changes))

    def assert_suite(self, evidence, status, needle=""):
        report = self.verdict(ci_evidence=evidence)
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        suite = report["ci_suite_obligations"]["l9-projection-admission"]
        self.assertEqual(suite["status"], status, suite["reasons"])
        self.assertIn(needle, " ".join(suite["reasons"]))
        self.assertEqual(
            "ci_suite:l9-projection-admission" in report["unresolved_obligations"],
            status == "unresolved",
        )
        return suite


class Accepted(AdmissionRun):
    def test_a_whole_passing_run_proves_the_suite(self):
        suite = self.assert_suite(self.evidence(), "satisfied", "every one of the 2")
        self.assertEqual(suite["admission_run"]["binding"]["run_id"], 52000)

    def test_the_report_the_runner_writes_is_the_report_the_gate_accepts(self):
        tested = self.core()["tested_revision"]["sha"]
        checkout = self.tmp / "merged"
        for args in (
            ("clone", "-q", "--no-checkout", str(self.repo.root), str(checkout)),
            ("-C", str(checkout), "fetch", "-q", "origin", tested),
            ("-C", str(checkout), "checkout", "-q", tested),
        ):
            subprocess.run(["git", *args], check=True, capture_output=True)
        out = self.tmp / runner.REPORT_FILE
        done = subprocess.run(
            [
                sys.executable,
                str(checkout / cac.ADMISSION_RUNNER),
                "--report",
                str(out),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stdout + done.stderr)
        files = {runner.REPORT_FILE: out.read_text()}
        self.assert_suite(self.evidence(self.admission(files=files)), "satisfied")

    def test_the_core_obligation_claims_only_what_core_ran(self):
        result = self.ci(self.core())
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(
            result["obligation"],
            "make setup check in CI (left to Core's nightly: make test and make validate)",
        )
        binding = result["binding"]
        self.assertEqual(binding["test_scope"]["validate_phase"], "nightly")
        self.assertEqual(
            binding["executed_scope"]["source"], "Repo.mk repo-check (make check)"
        )
        self.assertEqual(
            result["receipt"]["applicable_constraint_refs"], ["make check"]
        )


class CoreMustSayWhatItLeftOut(AdmissionRun):
    def test_an_absent_validate_core_did_not_state_is_narrower(self):
        for name, extra in {
            "no statement": lines("pull_request", "test"),
            "for another event": [
                *lines("pull_request", "test"),
                *lines("push", "validate"),
            ],
            "two events": [*lines(), *lines("push", "validate")],
            "a mention": [
                *lines("pull_request", "test"),
                "see " + lines("pull_request", "validate")[0],
            ],
        }.items():
            with self.subTest(name):
                result = self.ci(self.core(extra=extra))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])
                self.assertIn("phases not run: validate", " ".join(result["reasons"]))

    def test_setup_and_check_are_never_left_out(self):
        for gone in ("setup + ", " + check"):
            with self.subTest(gone):
                result = self.ci(self.core(pass_line=PASS_LINE.replace(gone, "")))
                self.assertEqual(result["status"], "not_satisfied", result["reasons"])

    def test_the_admission_run_proves_nothing_when_core_ran_validate(self):
        ran = "repository verification: PASS (required; v2; setup + validate + check)"
        evidence = self.evidence(pass_line=ran, extra=lines("pull_request", "test"))
        self.assert_suite(evidence, "unresolved", cac.CI_NOT_EXECUTED)


class CoreStoppedValidate(AdmissionRun):
    """Core started `make validate` and stopped it at its ceiling: never a pass."""

    def stopped(self, line=STOPPED_LINE):
        return {"pass_line": line, "extra": lines("pull_request", "test")}

    def test_it_reads_as_left_to_the_nightly(self):
        result = self.ci(self.core(**self.stopped()))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertEqual(
            result["obligation"],
            "make setup check in CI (left to Core's nightly: make test and make validate)",
        )
        scope = result["binding"]["test_scope"]
        self.assertEqual(scope["phases"], ["setup", "check"])
        self.assertEqual(scope["validate_phase"], "nightly")

    def test_only_the_admission_run_proves_the_suite(self):
        self.assert_suite(
            self.core(**self.stopped()), "unresolved", "holds no admission_run"
        )
        self.assert_suite(self.evidence(**self.stopped()), "satisfied")
        failed = self.changed(tests=dict.fromkeys(IDS, "failed"))
        self.assert_suite(self.evidence(failed, **self.stopped()), "not_satisfied")

    def test_a_note_that_is_not_that_sentence_is_unresolved(self):
        for name, line in {
            "another phase": STOPPED_LINE.replace("make validate", "make check"),
            "another reason": STOPPED_LINE.replace("its 60 s ceiling", "an error"),
            "claimed as a pass": STOPPED_LINE.replace(", and not a pass", ""),
            "one more note": STOPPED_LINE[:-1] + "; tests stopped at 120 s)",
        }.items():
            with self.subTest(name):
                result = self.ci(self.core(**self.stopped(line)))
                self.assertEqual(result["status"], "unresolved", result["reasons"])
                self.assertIn("not understood", " ".join(result["reasons"]))

    def test_a_validate_that_finished_is_still_a_pass(self):
        ran = "repository verification: PASS (required; v2; setup + validate + check)"
        result = self.ci(self.core(**self.stopped(ran)))
        self.assertEqual(result["status"], "satisfied", result["reasons"])
        self.assertNotIn("validate_phase", result["binding"]["test_scope"])


class Refused(AdmissionRun):
    def test_no_admission_run(self):
        self.assert_suite(self.core(), "unresolved", "holds no admission_run")

    def test_a_defective_artifact_of_cores_run_still_counts(self):
        evidence = with_artifact(self.evidence(), {"r.json": "{"}, name="results")
        self.assert_suite(evidence, "unresolved", "not JSON")

    def test_reports_that_do_not_hold_the_suite(self):
        (a, b) = IDS
        for name, tests, status, needle in (
            ("a test left out", {a: "passed"}, "unresolved", "not in the report"),
            ("none", {}, "unresolved", "2 test(s) of the suite are not in the report"),
            (
                "a test the suite does not have",
                {a: "passed", b: "passed", "x.T.y": "passed"},
                "unresolved",
                "not in the suite",
            ),
            ("skipped", {a: "passed", b: "skipped"}, "unresolved", "did not pass"),
            ("failed", {a: "passed", b: "failed"}, "not_satisfied", b),
            ("error", {a: "passed", b: "error"}, "not_satisfied", b),
            ("unheard of", {a: "passed", b: "fine"}, "not_satisfied", b),
            ("not outcomes", {a: 1}, "unresolved", "is not a"),
        ):
            with self.subTest(name):
                evidence = self.evidence(self.changed(tests=tests))
                self.assert_suite(evidence, status, needle)

    def test_reports_for_another_subject(self):
        for key, value, status in (
            ("revision", "1" * 40, "not_satisfied"),
            ("tree", "1" * 40, "not_satisfied"),
            ("suite", "tests", "not_satisfied"),
            ("schema", "l9.other/v1", "unresolved"),
        ):
            with self.subTest(key):
                self.assert_suite(self.evidence(self.changed(**{key: value})), status)

    def test_artifacts_that_are_not_the_report(self):
        for name, admission, needle in (
            ("missing", self.admission(name="other"), "has 0 artifacts"),
            ("no file", self.admission(files={"x.json": "{}"}), "no readable"),
            (
                "not JSON",
                self.admission(files={runner.REPORT_FILE: "{"}),
                "no readable",
            ),
            (
                "not an object",
                self.admission(files={runner.REPORT_FILE: "[]"}),
                "is not a",
            ),
            ("expired", self.admission(expired=True), "expired"),
            ("altered", self.admission(digest="sha256:" + "0" * 64), "hashes to"),
        ):
            with self.subTest(name):
                self.assert_suite(self.evidence(admission), "unresolved", needle)
        twice = self.admission()
        twice["test_artifacts"] *= 2
        self.assert_suite(self.evidence(twice), "unresolved", "has 2 artifacts")

    def test_runs_that_are_not_a_green_run_of_the_candidate(self):
        good = self.admission()

        def change(path, value):
            run = copy.deepcopy(good)
            at = run
            for key in path[:-1]:
                at = at[key]
            at[path[-1]] = value
            return run

        job = ("jobs", "jobs", 0)
        for name, admission, status in (
            ("run failed", change(("run", "conclusion"), "failure"), "not_satisfied"),
            ("job failed", change((*job, "conclusion"), "failure"), "not_satisfied"),
            (
                "step skipped",
                change((*job, "steps", 1, "conclusion"), "skipped"),
                "unresolved",
            ),
            ("another head", change(("run", "head_sha"), "1" * 40), "unresolved"),
            ("another workflow", change(("run", "path"), "x.yml"), "not_satisfied"),
            ("no merge named", change(("job_log", "text"), "ran\n"), "unresolved"),
            ("not a record", "run", "unresolved"),
        ):
            with self.subTest(name):
                self.assert_suite(self.evidence(admission), status)

    def test_a_candidate_that_changes_what_writes_the_evidence(self):
        for path in cac.ADMISSION_PRODUCERS:
            with self.subTest(path):
                before = self.head()
                self.repo.write(
                    path, (self.repo.root / path).read_text() + "# edited\n"
                )
                self.commit("change the producer")
                self.assert_suite(self.evidence(), "unresolved", f"changes {path}")
                self.repo.git("reset", "-q", "--hard", before)

    def test_a_suite_that_cannot_be_listed(self):
        self.repo.write(f"{SUITE}/test_example.py", "import nothing_by_this_name\n")
        self.commit("a suite that does not load")
        self.assert_suite(self.evidence(), "unresolved", "cannot be listed")


class Runner(unittest.TestCase):
    """run_admission_suite.py on a suite of its own: every outcome, and nothing lost."""

    def run_suite(self, body, *extra):
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root)
        script = root / cac.ADMISSION_RUNNER
        script.parent.mkdir(parents=True)
        shutil.copy(runner.__file__, script)
        (root / SUITE).mkdir(parents=True)
        (root / SUITE / "test_m.py").write_text(textwrap.dedent(body))
        for args in (
            ("init", "-q"),
            ("add", "-A"),
            ("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "t"),
        ):
            subprocess.run(["git", "-C", str(root), *args], check=True)
        out = root / "report.json"
        done = subprocess.run(
            [sys.executable, str(script), "--report", str(out), *extra],
            capture_output=True,
            text=True,
            check=False,
        )
        tests = json.loads(out.read_text())["tests"] if out.exists() else None
        return done, tests

    def test_every_outcome_is_reported(self):
        done, tests = self.run_suite(
            """
            import unittest

            class A(unittest.TestCase):
                def test_pass(self): pass
                def test_fail(self): self.fail("no")
                def test_error(self): raise OSError("no")
                @unittest.skip("later")
                def test_skip(self): pass
                @unittest.expectedFailure
                def test_expected(self): self.fail("known")
                @unittest.expectedFailure
                def test_unexpected(self): pass
                def test_subtest(self):
                    with self.subTest(1): self.fail("no")
                    with self.subTest(2): pass
            """
        )
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertEqual(
            {k.rsplit("_", 1)[1]: v for k, v in tests.items()},
            {
                "pass": "passed",
                "fail": "failed",
                "error": "error",
                "skip": "skipped",
                "expected": "expected_failure",
                "unexpected": "unexpected_success",
                "subtest": "failed",
            },
        )
        self.assertIn("FAILED: test_m.A.test_fail", done.stdout)

    def test_a_class_that_cannot_start_loses_no_test_silently(self):
        done, _ = self.run_suite(
            """
            import unittest

            class A(unittest.TestCase):
                @classmethod
                def setUpClass(cls): raise OSError("no")
                def test_x(self): pass

            class B(unittest.TestCase):
                def test_y(self): pass
            """,
            "--jobs",
            "2",
        )
        self.assertEqual(done.returncode, 1, done.stdout)
        self.assertIn("NOT RUN: test_m.A.test_x", done.stdout)

    def test_a_suite_that_does_not_load_writes_no_report(self):
        for body in ("import nothing_by_this_name\n", "x = 1\n"):
            with self.subTest(body):
                done, tests = self.run_suite(body)
                self.assertEqual((done.returncode, tests), (2, None), done.stdout)
                self.assertIn("UNRESOLVED", done.stderr)


class LoadedOutsideACheckout(unittest.TestCase):
    """Consumers read the admitted head with these scripts, copied alone into a private
    directory (Cursor-Governance verify_canonical_binding.py). An import that needs the
    repository around them blocks every consumer mode, as #473 did."""

    SCRIPTS = Path(runner.__file__).parent

    def python(self, code):
        done = subprocess.run(
            [sys.executable, "-c", code],
            cwd=self.SCRIPTS,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)

    def test_no_script_needs_a_directory_above_it_to_import(self):
        names = sorted(p.name for p in self.SCRIPTS.glob("*.py"))
        self.assertIn("check_admission_closure.py", names)
        for name in names:
            with self.subTest(name):
                self.python(
                    "import sys, types; m = types.ModuleType('loaded')\n"
                    f"sys.modules['loaded'] = m; m.__file__ = '/{name}'\n"
                    f"exec(compile(open({name!r}).read(), {name!r}, 'exec'), m.__dict__)"
                )

    def test_a_release_verdict_does_not_load_the_test_runner(self):
        self.python(
            "import sys, check_admission_closure\n"
            "assert 'run_admission_suite' not in sys.modules"
        )


class TheWorkflowIsTheOneTheGateNames(unittest.TestCase):
    def test_job_step_artifact_and_revision(self):
        job = yaml.safe_load((ROOT / WORKFLOW).read_text())["jobs"][
            cac.ADMISSION_RUN["job"]
        ]
        self.assertNotIn("name", job)
        self.assertEqual(job["env"], {"REVISION": "${{ github.sha }}"})
        steps = {s.get("name"): s for s in job["steps"]}
        suite = steps[cac.ADMISSION_RUN["step"]]["run"]
        self.assertIn(cac.ADMISSION_RUNNER, suite)
        self.assertIn(runner.REPORT_FILE, suite)
        upload = steps["Upload the suite's report"]["with"]
        self.assertEqual(
            upload["name"],
            f"{cac.ADMISSION_REPORT_ARTIFACT}"
            "${{ github.run_id }}-${{ github.run_attempt }}",
        )
        self.assertTrue(upload["path"].endswith(f"/{runner.REPORT_FILE}"))
        self.assertTrue((ROOT / cac.ADMISSION_RUNNER).is_file())
        self.assertEqual(runner.SUITE, cac.CI_SUITES["l9-projection-admission"])


if __name__ == "__main__":
    unittest.main()
