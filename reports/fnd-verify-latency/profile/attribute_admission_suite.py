#!/usr/bin/env python3
"""One-shot attribution counters for the projection-admission suite.

Committed with the fnd-verify-latency measurement record as the procedure that
produced ``attribute-main.json``. It is not wired into any make target,
workflow or test, and nothing imports it.

Usage, from the Foundation checkout being measured:

    python3 reports/fnd-verify-latency/profile/attribute_admission_suite.py \
        <checkout> <out.json>

It wraps ``subprocess.run`` only, so each ``run`` call is counted once.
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
START = ".claude/skills/l9-projection-admission/tests"

COUNTS: collections.Counter[str] = collections.Counter()
TIMES: collections.Counter[str] = collections.Counter()
EVAL_KEYS: collections.Counter[str] = collections.Counter()
TEST_TIMES: list[dict[str, object]] = []
CURRENT = {"id": ""}
TEST_COUNTS: dict[str, collections.Counter[str]] = collections.defaultdict(
    collections.Counter
)


def classify(args: object) -> str:
    if isinstance(args, (list, tuple)) and args:
        cmd = str(args[0])
        name = Path(cmd).name
        if name == "git" or cmd.endswith("/git"):
            op = str(args[1]) if len(args) > 1 else ""
            if op == "-C" and len(args) > 3:
                op = str(args[3])
            return f"git:{op}"
        if name == "gh" or cmd.endswith("/gh"):
            return "gh"
        if "legacy_reader_driver.py" in " ".join(map(str, args)):
            return "legacy"
        if name.startswith("python"):
            return "python"
        return f"proc:{name}"
    return "proc:other"


_orig_run = subprocess.run


def _wrap_run(*args, **kwargs):
    cmd = args[0] if args else kwargs.get("args")
    kind = classify(cmd)
    t0 = time.perf_counter()
    try:
        return _orig_run(*args, **kwargs)
    finally:
        dt = time.perf_counter() - t0
        COUNTS[kind] += 1
        TIMES[kind] += dt
        if CURRENT["id"]:
            TEST_COUNTS[CURRENT["id"]][kind] += 1


subprocess.run = _wrap_run  # type: ignore[assignment]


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
            COUNTS[f"call:{name}"] += 1
            TIMES[f"call:{name}"] += dt
            if CURRENT["id"]:
                TEST_COUNTS[CURRENT["id"]][f"call:{name}"] += 1
            if name == "evaluate_release":
                checkout = args[0] if args else kwargs.get("checkout")
                version = args[1] if len(args) > 1 else kwargs.get("version")
                ref = kwargs.get("ref")
                main_ref = kwargs.get("main_ref")
                github = kwargs.get("github")
                key = f"{id(github)}|{checkout}|{version}|{main_ref}|{ref}"
                EVAL_KEYS[key] += 1
                COUNTS["eval:ref_none" if ref is None else "eval:ref_set"] += 1

    setattr(mod, name, wrapped)


class TimingResult(unittest.TextTestResult):
    def startTest(self, test):
        CURRENT["id"] = test.id()
        self._t0 = time.perf_counter()
        super().startTest(test)

    def stopTest(self, test):
        dt = time.perf_counter() - getattr(self, "_t0", time.perf_counter())
        TEST_TIMES.append({"id": test.id(), "seconds": round(dt, 6)})
        CURRENT["id"] = ""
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
    except Exception:
        pass
    try:
        import verify_admission_evidence as vae

        _wrap_fn(vae, "release_admission")
        _wrap_fn(vae, "_admission_proof")
        _wrap_fn(vae, "_predecessor_subject")
        _wrap_fn(vae, "_unadmitted_in_predecessor")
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

    top_tests = sorted(TEST_TIMES, key=lambda r: float(r["seconds"]), reverse=True)[:20]
    payload = {
        "root": str(ROOT),
        "wall_seconds": round(wall, 3),
        "tests_run": result.testsRun,
        "failures": len(result.failures),
        "errors": len(result.errors),
        "skipped": len(result.skipped),
        "was_successful": result.wasSuccessful(),
        "counts": dict(COUNTS),
        "times": {k: round(v, 3) for k, v in TIMES.items()},
        "evaluate_release_unique_keys": len(EVAL_KEYS),
        "evaluate_release_repeated_keys": sum(1 for n in EVAL_KEYS.values() if n > 1),
        "evaluate_release_repeat_extra_calls": sum(
            n - 1 for n in EVAL_KEYS.values() if n > 1
        ),
        "evaluate_release_top_repeats": EVAL_KEYS.most_common(25),
        "top_tests": top_tests,
        "top_classes": sorted(
            ({"class": k, "seconds": round(v, 3)} for k, v in by_class.items()),
            key=lambda r: r["seconds"],
            reverse=True,
        )[:20],
        "top_test_counts": {
            row["id"]: dict(TEST_COUNTS[str(row["id"])]) for row in top_tests
        },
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
