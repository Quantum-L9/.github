#!/usr/bin/env python3
"""Evaluate every released successor on main with the packet runtime (route (b)).

Each release above the cutover recorded at *main_ref* is evaluated by
``admission_runtime.evaluate_release`` at that revision, with the live REST reader, so CI
proves what the runtime decides for the releases already merged (v3.57.0 ADMITTED), not
only fixtures. One reader serves the whole run, so every recursive predecessor evaluation
is reused (F04).

Exit status:
- 0 every successor that carries a packet is ADMITTED (a release without a packet yet is
  a pending candidate: reported, never a failure);
- 1 a successor carrying a packet is not ADMITTED, or one is REFUSED;
- 3 a successor is UNRESOLVED: evidence could not be read; never treated as admitted.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from pathlib import Path
from typing import Any

import admission_runtime as rt


def evaluate(checkout: Path, main_ref: str, github: rt.GitHub | None) -> dict[str, Any]:
    versions = [v for v in rt._versions_at(checkout, main_ref) if rt.is_successor(v)]
    rows: list[dict[str, Any]] = []
    started = time.monotonic()
    for version in versions:
        verdict = rt.evaluate_release(
            checkout, version, github=github, main_ref=main_ref, ref=main_ref
        )
        rows.append(
            {
                "version": version,
                "status": verdict.status,
                "failure": verdict.failure,
                "packet": verdict.packet,
                "subject_digest": verdict.subject_digest,
                "merge_commit": verdict.merge_commit,
                "reasons": verdict.reasons,
            }
        )
    failed = [
        r["version"]
        for r in rows
        if r["status"] == rt.REFUSED
        or (r["status"] == rt.NOT_ADMITTED and r["failure"] != rt.MISSING_PACKET)
    ]
    unresolved = [r["version"] for r in rows if r["status"] == rt.UNRESOLVED]
    status = "fail" if failed else ("unresolved" if unresolved else "pass")
    return {
        "schema": "l9.projection-admission-released/v1",
        "main_ref": main_ref,
        "main_commit": rt._commit_of(checkout, main_ref),
        "status": status,
        "failed": failed,
        "unresolved": unresolved,
        "releases": rows,
        "elapsed_s": round(time.monotonic() - started, 1),
        "stats": dict(rt.STATS),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    report = evaluate(checkout, args.main_ref, rt.default_github(checkout=checkout))
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"pass": 0, "fail": 1, "unresolved": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
