"""Each test method is one admission invocation (PR 412).

Committed reads, legacy evidence and pinned reader bytes are reused only inside one
invocation scope (``check_admission_closure.reuse_scope``). A test is an independent unit,
so each test method runs as exactly one invocation: the library calls a test makes share
their committed reads, and nothing a test read is visible to any other test.

A test module opts in with ``from _invocation import load_tests``. A class whose tests are
about the invocation boundary itself sets ``PER_TEST_INVOCATION = False`` and opens its
own scopes.

No test here replays one of this repository's own releases: ``evaluate_release`` on this
checkout fails the test. A settled release cannot change under a pull request, and each
replay walked every release before it, so one pull request evaluated v3.57.0 eleven times
(#470). Those tests are in ``ops/test-admission-history.py``, which runs every night.

The contract holds under unittest (``unittest discover`` or running a module directly);
pytest ignores the ``load_tests`` protocol, so under pytest tests run unscoped.
"""

from __future__ import annotations

import sys
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

REPO = Path(__file__).resolve().parents[4]
_SCRIPTS = str(Path(__file__).resolve().parent.parent / "scripts")
if _SCRIPTS not in sys.path:
    sys.path.insert(0, _SCRIPTS)

import admission_runtime
import check_admission_closure as cac

_EVALUATE = admission_runtime._evaluate_release


def _no_replay(checkout: Path, version: str, **kwargs: Any) -> Any:
    if Path(checkout).resolve() == REPO:
        raise AssertionError(
            f"this test replays {version} on this repository; a test that reads the "
            "repository's own releases belongs in ops/test-admission-history.py"
        )
    return _EVALUATE(checkout, version, **kwargs)


def _one_invocation(test: unittest.TestCase) -> None:
    inner = test.run

    def run(result: Any = None) -> Any:
        guard = mock.patch.object(admission_runtime, "_evaluate_release", _no_replay)
        with cac.reuse_scope(), guard:
            return inner(result)

    test.run = run  # type: ignore[method-assign]


def _scope(suite: unittest.TestSuite) -> unittest.TestSuite:
    for test in suite:
        if isinstance(test, unittest.TestSuite):
            _scope(test)
        elif getattr(test, "PER_TEST_INVOCATION", True):
            _one_invocation(test)
    return suite


def load_tests(
    loader: unittest.TestLoader, tests: unittest.TestSuite, pattern: str | None
) -> unittest.TestSuite:
    """The unittest load_tests protocol: the module's tests, one invocation each."""
    return _scope(tests)
