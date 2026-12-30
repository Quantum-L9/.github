#!/usr/bin/env python3
"""Suite for the worker processes scripts/validate-semantics.py runs its checks in.

Parallel execution may change how long the validator takes and nothing else: stdout,
stderr and exit code equal the serial run's, no check depends on another having run
first, and a check whose worker raised, died or sent nothing back is a named failure,
never a pass and never a silent gap. No network; it writes nothing.

The mechanism is proven over stubbed checks. One class runs the real checks on this
tree four times at once: the default, one worker, and two other serial orders.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import os
import random
import signal
import subprocess
import sys
import time
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parent.parent
TOOL_PATH = ROOT / "scripts" / "validate-semantics.py"
SHUFFLE_SEED = 20261230

spec = importlib.util.spec_from_file_location("validate_semantics", TOOL_PATH)
assert spec is not None and spec.loader is not None
vs = importlib.util.module_from_spec(spec)
sys.modules["validate_semantics"] = vs
spec.loader.exec_module(vs)

REAL_CHECKS = [name for name in dir(vs) if name.startswith("check_")]
UNFINISHED = "the check did not finish, so what it verifies is unproven"
CORPUS_CHANGED = (
    "FAIL SC-009 semantics/ corpus='changed': "
    "a check changed the parsed corpus that every later check reads"
)


def run_reordered(order: str) -> int:
    """main() on this tree with the checks run one after another in another order."""

    def run_checks(checks, docs, corpus, workers):
        indexes = list(range(len(checks)))
        if order == "reversed":
            indexes.reverse()
        else:
            random.Random(SHUFFLE_SEED).shuffle(indexes)
        results = {index: vs._run_check(checks[index]) for index in indexes}
        return [results[index] for index in range(len(checks))]

    vs._run_checks = run_checks
    return vs.main(["--root", str(ROOT)])


def stub(name: str):
    """A check that reports lines only it could have written, the earliest slowest."""

    def check(*args):
        label = f"{name} {args[0]}" if isinstance(args[0], str) else name
        time.sleep(0.03 if name.startswith("check_sc") else 0)
        args[-1].ok(label, "first")
        if name.endswith("5"):
            args[-1].fail(label, "a.yaml", "field", 1, "broken")
        args[-1].ok(label, "second")

    check.__name__ = name
    return check


def run_stubbed(workers: int, **overrides) -> tuple[int, str, str]:
    """main() with every check stubbed but SC-009, and ``overrides`` put in place."""
    checks = {name: stub(name) for name in REAL_CHECKS if name != "check_sc009"}
    checks["check_sc001"] = lambda root, report: {"a.yaml": {"artifact_id": "a"}}
    for name, function in overrides.items():
        function.__name__ = name
        checks[name] = function
    environment = {vs.WORKERS_VARIABLE: str(workers), "GITHUB_ACTIONS": ""}
    out, err = io.StringIO(), io.StringIO()
    with (
        mock.patch.multiple(vs, **checks),
        mock.patch.dict(os.environ, environment),
        contextlib.redirect_stdout(out),
        contextlib.redirect_stderr(err),
    ):
        code = vs.main(["--root", str(ROOT)])
    return code, out.getvalue(), err.getvalue()


class MergedOutput(unittest.TestCase):
    def test_four_workers_print_what_one_prints(self) -> None:
        serial = run_stubbed(1)
        self.assertEqual(run_stubbed(4), serial)
        code, out, err = serial
        self.assertEqual((code, err), (1, ""))
        for name in REAL_CHECKS:
            if name not in ("check_sc001", "check_sc009"):
                self.assertIn(f"PASS {name} ", out)
        self.assertEqual(out.count("\nFAIL check_"), out.count(": broken"))
        self.assertGreater(out.count(": broken"), 1)

    def test_checks_run_in_workers_and_one_worker_means_this_process(self) -> None:
        def report_process(docs, report):
            report.ok("RC-003", f"own process {os.getpid() != parent}")

        parent = os.getpid()
        for workers in (1, 4):
            _, out, _ = run_stubbed(workers, check_rc003=report_process)
            self.assertIn(f"PASS RC-003 own process {workers > 1}\n", out)

    def test_the_record_check_receives_both_case_counts(self) -> None:
        def record(root, release, rc037_cases, rc034_cases, report):
            report.ok("RC-037-REC", f"{rc037_cases} and {rc034_cases}")

        for workers in (1, 4):
            _, out, _ = run_stubbed(
                workers,
                check_rc037=lambda docs, report: 37,
                check_rc034=lambda docs, report: 34,
                check_rc037_release_record=record,
            )
            self.assertIn("PASS RC-037-REC 37 and 34\n", out)

    def test_worker_count(self) -> None:
        for cpus, expected in ((1, 1), (2, 2), (4, 4), (64, 4), (None, 1)):
            with (
                mock.patch.dict(os.environ, {vs.WORKERS_VARIABLE: ""}),
                mock.patch.object(os, "cpu_count", return_value=cpus),
            ):
                self.assertEqual(vs._worker_count(), expected)
        with (
            mock.patch.dict(os.environ, {vs.WORKERS_VARIABLE: "4"}),
            mock.patch.object(
                vs.multiprocessing, "get_all_start_methods", return_value=["spawn"]
            ),
        ):
            self.assertEqual(vs._worker_count(), 1)

    def test_an_unreadable_worker_count_stops_the_run(self) -> None:
        out = io.StringIO()
        with (
            mock.patch.dict(os.environ, {vs.WORKERS_VARIABLE: "many"}),
            contextlib.redirect_stdout(out),
        ):
            self.assertEqual(vs.main(["--root", str(ROOT)]), 2)
        self.assertIn("FAIL SC-000 validator: L9_VALIDATE_WORKERS", out.getvalue())


class LostChecks(unittest.TestCase):
    def assert_lost(self, result: tuple[int, str, str], reason: str) -> None:
        code, out, _ = result
        self.assertEqual(code, 1)
        self.assertIn(
            f"\nFAIL RC-003 scripts/validate-semantics.py check_rc003={reason!r}: "
            f"{UNFINISHED}\n",
            out,
        )
        self.assertNotIn("PASS RC-003", out)
        self.assertNotIn("PASS semantic-foundation closure", out)
        # Every other check still reports.
        self.assertIn("PASS check_rc050 second", out)
        self.assertIn("PASS check_rc056 second", out)

    def test_a_check_that_raises(self) -> None:
        def raises(docs, report):
            report.ok("RC-003", "reported before the crash")
            raise KeyError("missing")

        serial = run_stubbed(1, check_rc003=raises)
        self.assert_lost(serial, "raised KeyError")
        self.assertIn("Traceback (most recent call last)", serial[2])
        self.assertIn("KeyError: 'missing'", serial[2])
        self.assertEqual(run_stubbed(4, check_rc003=raises), serial)

    def test_a_check_that_exits_zero(self) -> None:
        def exits(docs, report):
            sys.exit(0)

        for workers in (1, 4):
            self.assert_lost(
                run_stubbed(workers, check_rc003=exits), "raised SystemExit"
            )

    def test_a_worker_that_ends_without_a_result(self) -> None:
        def killed(docs, report):
            report.ok("RC-003", "reported before the kill")
            os.kill(os.getpid(), signal.SIGKILL)

        def undeliverable(docs, report):
            report.ok("RC-003", "a result no pipe can carry")
            return lambda: None

        cases = {
            "worker killed by signal 9": killed,
            "worker exited 0": lambda docs, report: os._exit(0),
            "worker exited 3": lambda docs, report: os._exit(3),
            "worker exited 1": undeliverable,
        }
        for reason, check in cases.items():
            with self.subTest(reason=reason):
                self.assert_lost(run_stubbed(4, check_rc003=check), reason)

    def test_a_worker_that_fails_after_its_result(self) -> None:
        def worker(connection, check, docs, corpus):
            connection.send((*vs._run_check(check)[:4], False))
            if check[0] == "RC-003":
                os._exit(5)

        with mock.patch.object(vs, "_check_worker", worker):
            self.assert_lost(
                run_stubbed(4, check_rc003=lambda docs, report: None),
                "worker exited 5",
            )

    def test_every_worker_killed(self) -> None:
        def killed(*args):
            os.kill(os.getpid(), signal.SIGKILL)

        with mock.patch.object(vs, "_check_worker", killed):
            code, out, _ = run_stubbed(4)
        self.assertEqual(code, 1)
        lost = [line for line in out.splitlines() if line.endswith(UNFINISHED)]
        self.assertEqual(len(lost), len(vs._corpus_checks(ROOT, {}, None)))
        # Only the checks this process runs itself can still pass.
        passed = {line.split()[1] for line in out.splitlines() if "PASS" in line}
        self.assertEqual(passed, {"check_rc037_release_record", "SC-009"})


class CorpusGuard(unittest.TestCase):
    def test_a_check_that_changes_the_corpus_fails_the_run(self) -> None:
        def rogue(docs, report):
            docs["a.yaml"]["artifact_id"] = "changed by a check"

        def rogue_then_raises(docs, report):
            rogue(docs, report)
            raise ValueError("after the change")

        for check in (rogue, rogue_then_raises):
            with self.subTest(check=check.__name__):
                serial = run_stubbed(1, check_rc003=check)
                self.assertEqual(serial[0], 1)
                self.assertEqual(serial[1].count(CORPUS_CHANGED), 1)
                self.assertEqual(run_stubbed(4, check_rc003=check), serial)

    def test_an_unchanged_corpus_raises_no_such_failure(self) -> None:
        self.assertNotIn("changed the parsed corpus", run_stubbed(4)[1])


class RealTree(unittest.TestCase):
    def test_workers_and_order_do_not_change_the_output(self) -> None:
        """The real checks, run in workers, serially, reversed and shuffled."""
        environment = {**os.environ, "GITHUB_ACTIONS": ""}
        environment.pop(vs.WORKERS_VARIABLE, None)
        tool = [sys.executable, str(TOOL_PATH), "--root", str(ROOT)]
        this = [sys.executable, str(Path(__file__).resolve()), "--run-order"]
        runs = {
            "default": (tool, {}),
            "one worker": (tool, {vs.WORKERS_VARIABLE: "1"}),
            "reversed": ([*this, "reversed"], {}),
            "shuffled": ([*this, "shuffled"], {}),
        }
        processes = {
            name: subprocess.Popen(
                command,
                env={**environment, **extra},
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            for name, (command, extra) in runs.items()
        }
        results = {}
        for name, process in processes.items():
            out, err = process.communicate()
            results[name] = (process.returncode, out, err)
        expected = results.pop("one worker")
        self.assertGreater(expected[1].count("PASS RC-"), 50)
        self.assertNotIn(UNFINISHED, expected[1])
        for name, result in results.items():
            with self.subTest(run=name):
                self.assertEqual(result, expected)


if __name__ == "__main__":
    if sys.argv[1:2] == ["--run-order"]:
        sys.exit(run_reordered(sys.argv[2]))
    unittest.main()
