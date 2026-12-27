#!/usr/bin/env python3
"""Capture the ``--ci-evidence`` envelope of a candidate head from GitHub's own records.

``check_admission_closure.py --ci-evidence FILE`` reads GitHub's records of one run
attempt (``l9.projection-admission-ci-evidence/v1``, ``load_ci_evidence``). This tool
writes that file for one candidate head, so the envelope is never assembled by hand:

1. it lists the check runs on the head (a complete listing or nothing) and takes the
   latest run of the required check, ``Analyze (central Core)`` from GitHub Actions;
2. it groups the records behind that check run with the reader the runtime already uses
   (``admission_runtime.RestGitHub.core_evidence``): the run attempt, its jobs, the job
   log, Core's workflow definition and its ancestry, the tested merge commit, and Core's
   receipt artifact with its archive;
3. when Core's log says it left ``make validate`` to its nightly, it adds the same records of
   this repository's admission run on the head (``cac.ADMISSION_RUN``) with its report, as
   ``admission_run``: that run is then what proves the admission suite;
4. it writes the envelope, marked ``recorded: true``, to the path the caller names.

It is observational: every request is ``gh api --method GET`` (the token is ``gh``'s own,
from the environment; this tool never reads or prints it). It judges nothing. Whether the
envelope satisfies ``ci_verification`` and the suite obligation is decided only by
``check_admission_closure.py``, against the candidate checkout and current main.

It fails closed. No envelope is written unless every record the checker reads was read
whole and names the candidate head:

- exit 0: the envelope was written;
- exit 1: the records were read and do not qualify: no run of the required check on the
  head, a run that is not completed or did not conclude ``success``, a run or pull
  request for another revision;
- exit 2: a record could not be read or is incomplete: a failed or malformed read, a
  truncated listing, an empty job log, no single ``CORE_SHA`` or ``REVISION`` in the log,
  no receipt artifact of the attempt (or report of the admission run), an expired
  artifact, an archive that does not hash to its digest, or an output path that cannot be written or already exists.

  python3 capture_ci_evidence.py --head-sha <40-hex candidate head> --out ci.json [--pr N]
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import re
import sys
import tempfile
from pathlib import Path
from typing import Any

import admission_runtime as rt
import check_admission_closure as cac

_SHA = re.compile(r"^[0-9a-f]{40}$")


class NotQualified(Exception):
    """The records were read and are not a green required run of the candidate head."""


class Unreadable(Exception):
    """A record the checker reads is missing, incomplete or could not be read."""


def required_check(
    reader: rt.RestGitHub, head: str, name: str = cac.CI_DEFAULT_REQUIREMENT["job"]
) -> dict[str, Any]:
    """The latest run of the check *name* on *head*, completed and successful.

    The same selection as ``RestGitHub.required_checks_passed``: the latest run (highest
    id) of the required job from GitHub Actions supersedes every earlier one.
    """
    runs = reader._paged(f"commits/{head}/check-runs", "check_runs")
    named = [
        run
        for run in runs
        if run.get("name") == name
        and (run.get("app") or {}).get("id") == rt.GITHUB_ACTIONS_APP_ID
    ]
    if not named:
        raise NotQualified(f"no {name!r} check run from GitHub Actions on {head}")
    if not all(
        isinstance(run.get("id"), int) and not isinstance(run.get("id"), bool)
        for run in named
    ):
        raise Unreadable(f"a {name!r} check run on {head} has no id")
    latest = max(named, key=lambda run: run["id"])
    if latest.get("head_sha") != head:
        raise NotQualified(
            f"check run {latest['id']} is for {latest.get('head_sha')}, not {head}"
        )
    if latest.get("status") != "completed":
        raise NotQualified(
            f"check run {latest['id']} is {latest.get('status')}, not completed"
        )
    if latest.get("conclusion") != "success":
        raise NotQualified(
            f"check run {latest['id']} concluded {latest.get('conclusion')}"
        )
    return latest


def _complete(evidence: dict[str, Any], head: str, job_id: int) -> None:
    """Refuse an envelope that lacks a record the checker reads, or names another head."""
    run = evidence.get("run")
    if not isinstance(run, dict):
        raise Unreadable("the run attempt record is not an object")
    if run.get("head_sha") != head:
        raise NotQualified(
            f"run {run.get('id')} is for {run.get('head_sha')}, not {head}"
        )
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        raise NotQualified(
            f"run {run.get('id')} attempt {run.get('run_attempt')} is "
            f"{run.get('status')}/{run.get('conclusion')}, not completed/success"
        )
    jobs = [
        job
        for job in evidence["jobs"]["jobs"]
        if isinstance(job, dict) and job.get("id") == job_id
    ]
    if len(jobs) != 1:
        raise Unreadable(
            f"job {job_id} is listed {len(jobs)} times in run {run.get('id')} "
            f"attempt {run.get('run_attempt')}"
        )
    if jobs[0].get("conclusion") != "success":
        raise NotQualified(f"job {job_id} concluded {jobs[0].get('conclusion')}")
    if not evidence["job_log"]["text"].strip():
        raise Unreadable(f"the log of job {job_id} is empty (expired or unavailable)")
    for key in ("workflow_definition", "workflow_ancestry"):
        if not isinstance(evidence.get(key), dict):
            raise Unreadable(
                f"no {key}: the log of job {job_id} does not name exactly one CORE_SHA"
            )
    if run.get("event") in cac.CI_MERGE_EVENTS and not isinstance(
        evidence.get("tested_revision"), dict
    ):
        raise Unreadable(
            f"no tested_revision: the log of job {job_id} does not name exactly one "
            f"REVISION for a {run.get('event')} run"
        )
    _whole_artifacts(
        evidence,
        f"{cac.CORE_RECEIPT_ARTIFACT}{run.get('id')}-{run.get('run_attempt')}-",
        "Core receipt",
    )


def _whole_artifacts(evidence: dict[str, Any], prefix: str, what: str) -> None:
    """Refuse a run with no artifact named *prefix*, or one that is not whole."""
    receipts = [
        record
        for record in evidence["test_artifacts"]
        if str(record["artifact"].get("name") or "").startswith(prefix)
    ]
    if not receipts:
        raise Unreadable(f"no {what} artifact named {prefix}* on the run")
    for record in receipts:
        meta = record["artifact"]
        if meta.get("expired") is not False:
            raise Unreadable(f"artifact {meta.get('id')} is expired or unknown")
        actual = (
            "sha256:"
            + hashlib.sha256(base64.b64decode(record["archive_base64"])).hexdigest()
        )
        if actual != meta.get("digest"):
            raise Unreadable(
                f"the archive of artifact {meta.get('id')} hashes to {actual}, "
                f"the artifact names {meta.get('digest')}"
            )


def admission_run(reader: rt.RestGitHub, head: str) -> dict[str, Any]:
    """The admission run's records on *head*, in the shape ``ci_verification`` reads."""
    path = cac.ADMISSION_RUN["workflow_path"]
    check = required_check(reader, head, cac.ADMISSION_RUN["job"])
    job = reader._get(f"actions/jobs/{check['id']}")
    run_id, attempt = job.get("run_id"), job.get("run_attempt")
    base = f"actions/runs/{run_id}/attempts/{attempt}"
    run = reader._get(base)
    text = reader._get_raw(f"actions/jobs/{check['id']}/logs").decode(
        "utf-8", "replace"
    )
    if run.get("head_sha") != head:
        raise NotQualified(f"run {run_id} is for {run.get('head_sha')}, not {head}")
    if run.get("status") != "completed" or run.get("conclusion") != "success":
        raise NotQualified(
            f"the admission run {run_id} attempt {attempt} is {run.get('status')}/"
            f"{run.get('conclusion')}, not completed/success"
        )
    revisions = sorted(set(cac._log_entries(cac._log_lines(text), "REVISION")))
    if len(revisions) != 1:
        raise Unreadable(
            f"the log of job {check['id']} names {len(revisions)} REVISION, not exactly one"
        )
    jobs = reader._paged(f"{base}/jobs", "jobs")
    report = f"{cac.ADMISSION_REPORT_ARTIFACT}{run_id}-{attempt}"
    evidence: dict[str, Any] = {
        "run": run,
        "jobs": {"total_count": len(jobs), "jobs": jobs},
        "job_log": {"job_id": check["id"], "text": text},
        "workflow_definition": {
            "repository": reader.repository,
            "ref": head,
            "content": reader._get(f"contents/{path}?ref={head}"),
        },
        "tested_revision": reader._get(f"git/commits/{revisions[0]}"),
        "test_artifacts": [
            {
                "artifact": artifact,
                "archive_base64": base64.b64encode(
                    reader._get_raw(f"actions/artifacts/{artifact.get('id')}/zip")
                ).decode(),
            }
            for artifact in reader._paged(
                f"actions/runs/{run_id}/artifacts", "artifacts"
            )
            if artifact.get("name") == report
        ],
    }
    _whole_artifacts(evidence, report, "admission suite report")
    return evidence


def capture(
    reader: rt.RestGitHub, head: str, pull_request: int | None = None
) -> dict[str, Any]:
    """The envelope for *head*, or NotQualified / Unreadable. Reads only."""
    if not _SHA.match(head):
        raise Unreadable(f"{head!r} is not a 40-hex commit id")
    if pull_request is not None:
        pull = reader._get(f"pulls/{pull_request}")
        pull_head = ((pull if isinstance(pull, dict) else {}).get("head") or {}).get(
            "sha"
        )
        if pull_head != head:
            raise NotQualified(
                f"pull request #{pull_request} is at {pull_head}, not {head}"
            )
    check = required_check(reader, head)
    evidence = reader.core_evidence(check)
    _complete(evidence, head, check["id"])
    lines = cac._log_lines(evidence["job_log"]["text"])
    scope, _ = cac._core_scope(lines, evidence["run"].get("event"))
    if cac._validate_deferred({"test_scope": scope}):
        evidence["admission_run"] = admission_run(reader, head)
    evidence["recorded"] = True
    return evidence


def write(path: Path, evidence: dict[str, Any]) -> None:
    """Write the envelope whole or not at all; an existing file is never replaced."""
    if path.exists():
        raise Unreadable(f"{path} exists; name a new path")
    try:
        handle, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
        try:
            with os.fdopen(handle, "w", encoding="utf-8") as out:
                json.dump(evidence, out, sort_keys=True)
                out.write("\n")
            os.link(name, path)
        finally:
            os.unlink(name)
    except OSError as exc:
        raise Unreadable(f"{path} cannot be written: {exc}") from exc


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").split("\n\n")[0])
    parser.add_argument("--head-sha", required=True, help="the candidate head commit")
    parser.add_argument("--out", required=True, type=Path, help="the envelope to write")
    parser.add_argument("--pr", type=int, help="also require this pull request's head")
    parser.add_argument("--repository", default=rt.REPOSITORY)
    args = parser.parse_args(argv)
    try:
        evidence = capture(
            rt.RestGitHub(repository=args.repository), args.head_sha, args.pr
        )
        write(args.out, evidence)
    except NotQualified as exc:
        print(f"capture_ci_evidence: NOT CAPTURED: {exc}", file=sys.stderr)
        return 1
    except (
        Unreadable,
        rt.RuntimeInputError,
        AttributeError,
        KeyError,
        TypeError,
        ValueError,
    ) as exc:
        print(
            f"capture_ci_evidence: UNRESOLVED: {type(exc).__name__}: {exc}",
            file=sys.stderr,
        )
        return 2
    run = evidence["run"]
    print(
        json.dumps(
            {
                "written": str(args.out),
                "head_sha": args.head_sha,
                "run_id": run["id"],
                "run_attempt": run["run_attempt"],
                "event": run["event"],
                "job_id": evidence["job_log"]["job_id"],
                "receipts": [
                    record["artifact"].get("name")
                    for record in evidence["test_artifacts"]
                ],
            },
            sort_keys=True,
        )
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
