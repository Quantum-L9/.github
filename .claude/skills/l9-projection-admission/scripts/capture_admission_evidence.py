#!/usr/bin/env python3
"""Capture one released successor's admission evidence (F06, l9.projection-admission-ci-evidence/v2).

Reads, over the live REST path, every GitHub record the admission runtime uses to verify
*version* on *main_ref*, and writes them verbatim to
``docs/semantic-foundation/admission-evidence/<version>.json`` with the capture time, each
body's sha256, and the bound ``authority_comment_id`` and ``merge_commit_sha``.

Nothing is written unless the live verification is ADMITTED: the envelope records evidence of
an effective admission and is never authority. It is replayed offline by
``admission_runtime.evaluate_release`` and judged by the same checks as the live path.

Exit 0 written, 1 refused (not ADMITTED), 3 unresolved.
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import admission_runtime as rt


def capture(checkout: Path, version: str, main_ref: str) -> tuple[int, dict]:
    if not rt.is_successor(version):
        return 1, {"status": "REFUSED", "reason": f"{version} is not a packet release"}
    recorder = rt.RecordingGitHub(version, checkout=checkout)
    verdict = rt.evaluate_release(
        checkout, version, github=recorder, main_ref=main_ref, ref=main_ref
    )
    if verdict.status != rt.ADMITTED:
        code = 3 if verdict.status == rt.UNRESOLVED else 1
        return code, {
            "status": verdict.status,
            "failure": verdict.failure,
            "reasons": verdict.reasons,
        }
    captured = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    return 0, recorder.envelope(verdict, captured)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("version")
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    code, doc = capture(checkout, args.version, args.main_ref)
    if code != 0:
        print(json.dumps(doc, indent=2, sort_keys=True))
        return code
    out = args.out or checkout / rt.EVIDENCE_DIR / f"{args.version}.json"
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    print(
        json.dumps(
            {
                "status": "CAPTURED",
                "version": args.version,
                "path": str(out),
                "records": len(doc["records"]),
                "authority_comment_id": doc["authority_comment_id"],
                "merge_commit_sha": doc["merge_commit_sha"],
            },
            indent=2,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
