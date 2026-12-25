#!/usr/bin/env python3
"""One-shot host profiler for the projection-admission suite.

Committed with the fnd-verify-latency measurement record as the procedure that
produced its process-count runs. It is not wired into any make target,
workflow or test, and nothing imports it.

Usage, from the Foundation checkout being measured:

    python3 reports/fnd-verify-latency/profile/profile_admission_suite.py \
        <checkout> <out.json> [<tests start dir>]

It counts each child process once, at the ``Popen`` layer.
"""

from __future__ import annotations

import collections
import json
import subprocess
import sys
import time
import unittest
from pathlib import Path

ROOT = Path(sys.argv[1]).resolve()
OUT = Path(sys.argv[2]).resolve()
START = (
    sys.argv[3] if len(sys.argv) > 3 else ".claude/skills/l9-projection-admission/tests"
)

COUNTS: collections.Counter[str] = collections.Counter()
TIMES: collections.Counter[str] = collections.Counter()
EVAL_KEYS: collections.Counter[str] = collections.Counter()
EVAL_TIMES: list[float] = []
FUNC_TIMES: dict[str, list[float]] = collections.defaultdict(list)
TEST_TIMES: list[dict[str, object]] = []


def classify(args: object) -> str:
    if isinstance(args, (list, tuple)) and args:
        cmd = str(args[0])
        joined = " ".join(map(str, args))
        name = Path(cmd).name
        if name == "git" or cmd.endswith("/git"):
            op = str(args[1]) if len(args) > 1 else ""
            if op == "-C" and len(args) > 3:
                op = str(args[3])
            return f"git:{op}"
        if name == "gh" or cmd.endswith("/gh"):
            return "gh"
        if "legacy_reader_driver.py" in joined:
            return "legacy"
        if name.startswith("python"):
            return "python"
        return f"proc:{name}"
    if isinstance(args, str):
        if args.strip().startswith("git "):
            return "git:shell"
        if "gh " in args:
            return "gh"
        return "proc:shell"
    return "proc:other"


_orig_popen = subprocess.Popen


class _WrappedPopen(_orig_popen):
    """Record each child process exactly once.

    ``subprocess.run`` and ``subprocess.check_output`` both create a ``Popen``
    (``check_output`` through ``run``), and one ``run`` can call ``wait`` more
    than once (``communicate`` and the context-manager exit). Counting in the
    ``run``/``check_output`` wrappers and on every ``wait`` therefore counted
    one subprocess several times. Only the ``Popen`` layer counts now, and only
    the first time the process is observed to have exited.
    """

    def __init__(self, args, *a, **k):
        self._kind = classify(args)
        self._t0 = time.perf_counter()
        self._recorded = False
        super().__init__(args, *a, **k)

    def _record(self) -> None:
        if self._recorded or self.returncode is None:
            return
        self._recorded = True
        COUNTS[self._kind] += 1
        TIMES[self._kind] += time.perf_counter() - self._t0

    def wait(self, timeout=None):
        try:
            return super().wait(timeout=timeout)
        finally:
            self._record()

    def poll(self):
        try:
            return super().poll()
        finally:
            self._record()


# subprocess.run and subprocess.check_output resolve Popen from the module
# namespace, so replacing it here is enough to see every child they start.
subprocess.Popen = _WrappedPopen  # type: ignore[misc,assignment]


def _wrap_fn(mod, name: str) -> None:
    orig = getattr(mod, name, None)
    if orig is None:
        return

    def wrapped(*args, **kwargs):
        t0 = time.perf_counter()
        try:
            return orig(*args, **kwargs)
        finally:
            dt = time.perf_counter() - t0
            FUNC_TIMES[name].append(dt)
            COUNTS[f"call:{name}"] += 1
            TIMES[f"call:{name}"] += dt
            if name == "evaluate_release":
                version = args[1] if len(args) > 1 else kwargs.get("version")
                ref = kwargs.get("ref")
                main_ref = kwargs.get("main_ref")
                checkout = args[0] if args else kwargs.get("checkout")
                key = f"{checkout}|{version}|{main_ref}|{ref}"
                EVAL_KEYS[key] += 1
                EVAL_TIMES.append(dt)

    setattr(mod, name, wrapped)


class TimingResult(unittest.TextTestResult):
    def startTest(self, test):
        self._t0 = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        dt = time.perf_counter() - getattr(self, "_t0", time.perf_counter())
        TEST_TIMES.append({"id": test.id(), "seconds": round(dt, 6)})
        super().stopTest(test)


def main() -> int:
    sys.path.insert(0, str(ROOT / ".claude/skills/l9-projection-admission/scripts"))
    sys.path.insert(0, str(ROOT / ".claude/skills/l9-projection-admission/tests"))
    import admission_runtime as rt

    for name in (
        "evaluate_release",
        "admitted_predecessor",
        "derive_subject",
        "legacy_evidence",
    ):
        _wrap_fn(rt, name)
    try:
        import check_admission_closure as cac

        _wrap_fn(cac, "successor_verdict")
        _wrap_fn(cac, "close_membership")
    except Exception:
        pass
    try:
        import verify_admission_evidence as vae

        _wrap_fn(vae, "release_admission")
        _wrap_fn(vae, "_admission_proof")
    except Exception:
        pass

    loader = unittest.TestLoader()
    suite = loader.discover(str(ROOT / START), top_level_dir=str(ROOT / START))
    runner = unittest.TextTestRunner(verbosity=1, resultclass=TimingResult)
    t0 = time.perf_counter()
    result = runner.run(suite)
    wall = time.perf_counter() - t0

    by_class: dict[str, float] = collections.defaultdict(float)
    for row in TEST_TIMES:
        cls = str(row["id"]).rsplit(".", 1)[0]
        by_class[cls] += float(row["seconds"])

    payload = {
        "root": str(ROOT),
        "start": START,
        "wall_seconds": round(wall, 3),
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "was_successful": result.wasSuccessful(),
        "counts": dict(COUNTS),
        "times": {k: round(v, 3) for k, v in TIMES.items()},
        "evaluate_release_calls": len(EVAL_TIMES),
        "evaluate_release_unique_keys": len(EVAL_KEYS),
        "evaluate_release_repeated_keys": sum(1 for n in EVAL_KEYS.values() if n > 1),
        "evaluate_release_repeat_extra_calls": sum(
            n - 1 for n in EVAL_KEYS.values() if n > 1
        ),
        "evaluate_release_top_repeats": EVAL_KEYS.most_common(20),
        "func_totals": {
            name: {
                "calls": len(vals),
                "seconds": round(sum(vals), 3),
            }
            for name, vals in FUNC_TIMES.items()
        },
        "top_tests": sorted(
            TEST_TIMES, key=lambda r: float(r["seconds"]), reverse=True
        )[:20],
        "top_classes": sorted(
            ({"class": k, "seconds": round(v, 3)} for k, v in by_class.items()),
            key=lambda r: r["seconds"],
            reverse=True,
        )[:20],
        "failure_ids": [t.id() for t, _ in result.failures],
        "error_ids": [t.id() for t, _ in result.errors],
    }
    OUT.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                k: payload[k]
                for k in (
                    "wall_seconds",
                    "tests_run",
                    "failures",
                    "errors",
                    "was_successful",
                )
            },
            indent=2,
        )
    )
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
