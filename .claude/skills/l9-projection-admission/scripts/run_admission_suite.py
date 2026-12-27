#!/usr/bin/env python3
"""Run the projection-admission suite and report the outcome of every test it holds.

The admission workflow (.github/workflows/projection-admission-tests.yml, job
admission-suite) runs this on a pull request that changes the admission code or a release
record. ``check_admission_closure.admission_run_verdict`` reads the report as evidence that
the suite passed, and calls ``--list`` on the exact tested tree to learn which tests must be
in it: the report never says how many tests there are.

  run_admission_suite.py --report FILE [--jobs N]   run every test, write the report
  run_admission_suite.py --list                     print the test ids as JSON, run none

Test classes run in parallel processes, each class whole in one process. Every process is
forked after the suite is loaded, so all of them run the tests that were listed.

Exit 0: every listed test ran, and none failed. Exit 1: a test failed, or a listed test has
no outcome. Exit 2: the suite could not be listed. It writes nothing but the report.
"""

from __future__ import annotations

import argparse
import json
import multiprocessing
import os
import subprocess
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

SCHEMA = "l9.projection-admission-suite-report/v1"
SUITE = ".claude/skills/l9-projection-admission/tests"
REPORT_FILE = "admission-suite-report.json"
#: The only outcomes that leave the exit code 0, as unittest judges a run.
GOOD = ("passed", "skipped", "expected_failure")

_GROUPS: list[list[unittest.TestCase]] = []


class SuiteUnreadable(Exception):
    """The suite's tests cannot be listed."""


class _Outcomes(unittest.TestResult):
    """The outcome of each test by id. A failure is never replaced by a later pass."""

    def __init__(self) -> None:
        super().__init__()
        self.outcomes: dict[str, str] = {}
        self.details: list[str] = []

    def _bad(self, test: Any, outcome: str, err: Any) -> None:
        self.outcomes[test.id()] = outcome
        detail = self._exc_info_to_string(err, test) if err else ""
        self.details.append(f"{outcome.upper()}: {test.id()}\n{detail}")

    def _good(self, test: Any, outcome: str) -> None:
        self.outcomes.setdefault(test.id(), outcome)

    def addSuccess(self, test: Any) -> None:
        self._good(test, "passed")

    def addFailure(self, test: Any, err: Any) -> None:
        self._bad(test, "failed", err)

    def addError(self, test: Any, err: Any) -> None:
        self._bad(test, "error", err)

    def addSkip(self, test: Any, reason: str) -> None:
        self._good(test, "skipped")

    def addExpectedFailure(self, test: Any, err: Any) -> None:
        self._good(test, "expected_failure")

    def addUnexpectedSuccess(self, test: Any) -> None:
        self._bad(test, "unexpected_success", None)

    def addSubTest(self, test: Any, subtest: Any, err: Any) -> None:
        if err is not None:
            failed = issubclass(err[0], test.failureException)
            self._bad(test, "failed" if failed else "error", err)


def _cases(suite: unittest.TestSuite) -> list[unittest.TestCase]:
    out: list[unittest.TestCase] = []
    for test in suite:
        out += _cases(test) if isinstance(test, unittest.TestSuite) else [test]
    return out


def load(root: Path) -> list[unittest.TestCase]:
    """Every test of the suite under *root*, in discovery order; none is run."""
    loader = unittest.TestLoader()
    tests = _cases(loader.discover(str(root / SUITE)))
    if loader.errors:
        raise SuiteUnreadable("; ".join(e.strip() for e in loader.errors[:3]))
    ids = [test.id() for test in tests]
    if not ids:
        raise SuiteUnreadable(f"no test under {root / SUITE}")
    if len(set(ids)) != len(ids):
        raise SuiteUnreadable("two tests share one id")
    return tests


def _run_group(index: int) -> tuple[dict[str, str], list[str]]:
    result = _Outcomes()
    unittest.TestSuite(_GROUPS[index]).run(result)
    return result.outcomes, result.details


def run(root: Path, jobs: int) -> tuple[dict[str, str], list[str]]:
    """Run every test, one process per class at a time, *jobs* processes at once."""
    groups: dict[str, list[unittest.TestCase]] = {}
    for test in load(root):
        groups.setdefault(test.id().rsplit(".", 1)[0], []).append(test)
    _GROUPS[:] = groups.values()
    # The largest classes first, so no process is left alone with a long one at the end.
    order = sorted(range(len(_GROUPS)), key=lambda i: -len(_GROUPS[i]))
    outcomes: dict[str, str] = {}
    details: list[str] = []
    listed = {test.id() for group in _GROUPS for test in group}
    with ProcessPoolExecutor(
        max(1, jobs), mp_context=multiprocessing.get_context("fork")
    ) as pool:
        for found, why in pool.map(_run_group, order):
            outcomes.update(found)
            details += why
    details += [f"NOT RUN: {test_id}" for test_id in sorted(listed - set(outcomes))]
    return outcomes, details


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=True
    )
    return done.stdout.strip()


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    what = parser.add_mutually_exclusive_group(required=True)
    what.add_argument("--list", action="store_true", help="print the test ids as JSON")
    what.add_argument("--report", type=Path, help="run the suite and write this file")
    parser.add_argument("--jobs", type=int, default=os.cpu_count() or 1)
    args = parser.parse_args(argv)
    # Here, not at import: consumers load these scripts from a copy outside a checkout.
    root = Path(__file__).resolve().parents[4]
    try:
        if args.list:
            print(json.dumps(sorted(test.id() for test in load(root))))
            return 0
        revision, tree = (_git(root, "rev-parse", r) for r in ("HEAD", "HEAD^{tree}"))
        outcomes, details = run(root, args.jobs)
    except SuiteUnreadable as exc:
        print(f"run_admission_suite: UNRESOLVED: {exc}", file=sys.stderr)
        return 2
    report = {
        "schema": SCHEMA,
        "suite": SUITE,
        "revision": revision,
        "tree": tree,
        "tests": outcomes,
    }
    args.report.write_text(json.dumps(report, sort_keys=True) + "\n", encoding="utf-8")
    counts: dict[str, int] = {}
    for outcome in outcomes.values():
        counts[outcome] = counts.get(outcome, 0) + 1
    for detail in details:
        print(detail)
    print(f"projection-admission suite at {revision}: {counts}")
    return 1 if details or set(counts) - set(GOOD) else 0


if __name__ == "__main__":
    sys.exit(main())
