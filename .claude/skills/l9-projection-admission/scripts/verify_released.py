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

``--capture-missing DIR`` (F06, l9.projection-admission-ci-evidence/v2) also records, for
each released successor that is ADMITTED and has no admission evidence in the checkout, every
GitHub record the runtime read to verify it, verbatim, to ``DIR/<version>.json``. A capture
is written only for an ADMITTED release, is evidence and never authority, and is replayed
offline by ``admission_runtime.evaluate_release`` once committed under
``docs/semantic-foundation/admission-evidence/``. It never changes the exit status.
"""

from __future__ import annotations

import argparse
import json
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import admission_runtime as rt
import check_admission_closure as cac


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


def capture(checkout: Path, version: str, main_ref: str) -> tuple[int, dict[str, Any]]:
    """One released successor's v2 admission evidence, read live; (0, envelope) if ADMITTED."""
    if not rt.is_successor(version):
        return 1, {"status": "REFUSED", "reason": f"{version} is not a packet release"}
    recorder = rt.RecordingGitHub(version, checkout=checkout)
    verdict = rt.evaluate_release(
        checkout, version, github=recorder, main_ref=main_ref, ref=main_ref
    )
    if verdict.status != rt.ADMITTED:
        return (3 if verdict.status == rt.UNRESOLVED else 1), {
            "status": verdict.status,
            "failure": verdict.failure,
            "reasons": verdict.reasons,
        }
    captured = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return 0, recorder.envelope(verdict, captured)


def capture_missing(
    checkout: Path, main_ref: str, report: dict[str, Any], out: Path
) -> list[dict[str, Any]]:
    """Capture every ADMITTED released successor without evidence in *checkout* to *out*."""
    results = []
    for row in report["releases"]:
        version = row["version"]
        if row["status"] != rt.ADMITTED:
            continue
        if (checkout / rt.EVIDENCE_DIR / f"{version}.json").exists():
            continue
        code, doc = capture(checkout, version, main_ref)
        if code == 0:
            out.mkdir(parents=True, exist_ok=True)
            target = out / f"{version}.json"
            target.write_text(
                json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8"
            )
            results.append(
                {
                    "version": version,
                    "status": "CAPTURED",
                    "path": str(target),
                    "records": len(doc["records"]),
                    "authority_comment_id": doc["authority_comment_id"],
                    "merge_commit_sha": doc["merge_commit_sha"],
                }
            )
        else:
            results.append({"version": version, **doc})
    return results


@cac.reuse_invocation
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    parser.add_argument("--capture-missing", type=Path, default=None, metavar="DIR")
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    report = evaluate(checkout, args.main_ref, rt.default_github(checkout=checkout))
    if args.capture_missing is not None:
        report["captures"] = capture_missing(
            checkout, args.main_ref, report, args.capture_missing
        )
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"pass": 0, "fail": 1, "unresolved": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
