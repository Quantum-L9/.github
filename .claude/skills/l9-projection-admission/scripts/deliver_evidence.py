#!/usr/bin/env python3
"""Deliver captured admission evidence to main through one pull request per release.

``verify_released.py --capture-missing DIR`` records the evidence of an ADMITTED released
successor after its admission merge; proof of a merge cannot exist before the merge. Until
that evidence is on main, every verifier without a GitHub reader reports the release
UNRESOLVED (``evidence_pending``). This tool closes that gap without a person: for each
``DIR/<version>.json`` it opens, or finds, the one pull request that adds exactly
``docs/semantic-foundation/admission-evidence/<version>.json`` and puts it in the merge queue.

It is evidence delivery, never authority. The envelope is checked before anything is
written, the pull request is admitted to the queue only while it adds that one file and
nothing else, and the pull request's own checks corroborate the envelope against GitHub
(``verify_released.py --corroborate``) before it can merge. Nothing here decides admission.

Re-running is safe at every step (an interrupted run is resumed, never duplicated):

- evidence already on main with the same bytes is DELIVERED and nothing is written;
- the branch ``admission-evidence/<version>`` and its open pull request are reused;
- bytes that differ from what main or the branch already holds are REFUSED, never
  overwritten.

Statuses (stdout JSON, one per release): DELIVERED, QUEUED, PLANNED (``--dry-run``),
REFUSED, INCOMPLETE. Exit 0 when every release is DELIVERED, QUEUED or PLANNED; 1 when one
is REFUSED; 3 when one is INCOMPLETE (a GitHub write or read that did not complete).

``--guard HEAD_BRANCH`` is the read-only check a pull request runs on itself: a head branch
named ``admission-evidence/<version>`` must add that release's envelope and change nothing
else against ``--main-ref``. Exit 0 when it holds or the branch is not an evidence branch.
"""

from __future__ import annotations

import argparse
import base64
import hashlib
import json
import re
import subprocess
import sys
from pathlib import Path
from typing import Any, Protocol

import admission_runtime as rt

BRANCH_PREFIX = "admission-evidence/"
_FILE = re.compile(r"^(v\d+\.\d+\.\d+)\.json$")
DONE = frozenset({"DELIVERED", "QUEUED", "PLANNED"})


class DeliveryError(Exception):
    """A GitHub read or write that did not complete: the delivery is INCOMPLETE."""


class Transport(Protocol):
    def get(self, path: str) -> Any: ...

    def send(self, method: str, path: str, body: dict[str, Any]) -> Any: ...

    def enqueue(self, number: int, head_sha: str) -> None: ...


class GhTransport:
    """``gh`` over REST. A 404 on a read is None; any other failure is a DeliveryError."""

    def __init__(self, repository: str) -> None:
        self.repository = repository

    def _api(self, argv: list[str], payload: bytes | None) -> Any:
        try:
            done = subprocess.run(
                ["gh", "api", *argv],
                input=payload,
                capture_output=True,
                check=False,
                timeout=rt.GH_TIMEOUT_S,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DeliveryError(f"gh api {argv[-1]}: {exc}") from exc
        if done.returncode != 0:
            error = done.stderr.decode(errors="replace").strip()
            if payload is None and "HTTP 404" in error:
                return None
            raise DeliveryError(f"gh api {argv[-1]}: {error}")
        return json.loads(done.stdout) if done.stdout.strip() else {}

    def get(self, path: str) -> Any:
        return self._api(["--method", "GET", path], None)

    def send(self, method: str, path: str, body: dict[str, Any]) -> Any:
        return self._api(
            ["--method", method, "--input", "-", path], json.dumps(body).encode()
        )

    def enqueue(self, number: int, head_sha: str) -> None:
        # A base that requires a merge queue takes no merge method: gh enables auto-merge
        # until the required checks pass, then adds the pull request to the queue.
        try:
            done = subprocess.run(
                [
                    "gh",
                    "pr",
                    "merge",
                    str(number),
                    "--repo",
                    self.repository,
                    "--auto",
                    "--match-head-commit",
                    head_sha,
                ],
                capture_output=True,
                check=False,
                timeout=rt.GH_TIMEOUT_S,
            )
        except (OSError, subprocess.TimeoutExpired) as exc:
            raise DeliveryError(f"gh pr merge {number}: {exc}") from exc
        if done.returncode != 0:
            raise DeliveryError(
                f"gh pr merge {number}: {done.stderr.decode(errors='replace').strip()}"
            )


def evidence_path(version: str) -> str:
    return f"{rt.EVIDENCE_DIR}/{version}.json"


def pull_body(version: str, path: str, raw: bytes, envelope: dict[str, Any]) -> str:
    """The pull request's text, with the sections pr-gates.yml requires."""
    return "\n".join(
        [
            (
                f"Adds `{path}`. Evidence, never authority. Opened and queued by "
                "`deliver_evidence.py`."
            ),
            "",
            "## Problem",
            "",
            (
                f"{version} is admitted, but until its GitHub records are on the default "
                "branch a reader without a token reports it UNRESOLVED (evidence_pending)."
            ),
            "",
            "## Risk",
            "",
            "- [x] Low — adds one evidence file and changes nothing else",
            "- [ ] Medium",
            "- [ ] High",
            "",
            "## Evidence",
            "",
            (
                "Captured after the admission merge by `verify_released.py --capture-missing`. "
                "This pull request's checks replay it offline and corroborate it against "
                "GitHub (`verify_released.py --corroborate`)."
            ),
            "",
            "```text",
            f"sha256           {hashlib.sha256(raw).hexdigest()}",
            f"admission merge  {envelope['merge_commit_sha']}",
            (
                f"pull request     #{envelope['authority_pull_request']}"
                if "authority_pull_request" in envelope
                else f"owner record     {envelope['authority_comment_id']}"
            ),
            "```",
        ]
    )


def deliver_one(
    checkout: Path,
    version: str,
    raw: bytes,
    *,
    main_ref: str,
    transport: Transport,
    repository: str,
    base: str,
    dry_run: bool,
) -> dict[str, Any]:
    path = evidence_path(version)
    branch = f"{BRANCH_PREFIX}{version}"
    result: dict[str, Any] = {"version": version, "path": path, "branch": branch}

    def done(status: str, **fields: Any) -> dict[str, Any]:
        return {**result, "status": status, **fields}

    try:
        envelope = rt.checked_envelope(raw, version, path)
        on_main = rt._envelope_raw(checkout, path, main_ref)
    except rt.RuntimeInputError as exc:
        return done("REFUSED", reasons=[str(exc)])
    if on_main is not None:
        if on_main == raw:
            return done("DELIVERED")
        return done(
            "REFUSED",
            reasons=[
                (
                    f"{main_ref} already carries different evidence at {path}: "
                    "recorded evidence is never overwritten"
                )
            ],
        )
    if dry_run:
        return done("PLANNED", merge_commit_sha=envelope["merge_commit_sha"])
    repo = f"repos/{repository}"
    title = f"docs(admission): record {version}'s captured admission evidence"
    owner = repository.split("/", 1)[0]
    try:
        if transport.get(f"{repo}/git/ref/heads/{branch}") is None:
            tip = transport.get(f"{repo}/git/ref/heads/{base}")
            if tip is None:
                return done("INCOMPLETE", reasons=[f"{base} cannot be read"])
            transport.send(
                "POST",
                f"{repo}/git/refs",
                {"ref": f"refs/heads/{branch}", "sha": tip["object"]["sha"]},
            )
        held = transport.get(f"{repo}/contents/{path}?ref={branch}")
        if held is None:
            transport.send(
                "PUT",
                f"{repo}/contents/{path}",
                {
                    "message": title,
                    "content": base64.b64encode(raw).decode(),
                    "branch": branch,
                },
            )
        elif base64.b64decode(held.get("content") or "") != raw:
            return done(
                "REFUSED",
                reasons=[
                    (
                        f"{branch} already holds different evidence at {path}: "
                        "recorded evidence is never overwritten"
                    )
                ],
            )
        pulls = transport.get(
            f"{repo}/pulls?state=open&base={base}&head={owner}:{branch}&per_page=100"
        )
        if pulls:
            pull = pulls[0]
        else:
            pull = transport.send(
                "POST",
                f"{repo}/pulls",
                {
                    "title": title,
                    "head": branch,
                    "base": base,
                    "body": pull_body(version, path, raw, envelope),
                },
            )
        number, head = pull["number"], pull["head"]["sha"]
        files = transport.get(f"{repo}/pulls/{number}/files?per_page=100") or []
        shape = [(f.get("filename"), f.get("status")) for f in files]
        if shape != [(path, "added")]:
            return done(
                "REFUSED",
                pull=number,
                reasons=[
                    (
                        f"pull request #{number} does not add exactly {path}: "
                        f"it changes {shape}"
                    )
                ],
            )
        transport.enqueue(number, head)
    except DeliveryError as exc:
        return done("INCOMPLETE", reasons=[str(exc)])
    except (KeyError, TypeError, ValueError) as exc:
        return done("INCOMPLETE", reasons=[f"unexpected GitHub record: {exc!r}"])
    return done("QUEUED", pull=number, head=head)


def deliver(
    checkout: Path,
    captured: Path,
    *,
    main_ref: str,
    transport: Transport,
    repository: str = rt.REPOSITORY,
    base: str = "main",
    dry_run: bool = False,
) -> dict[str, Any]:
    results = []
    for target in sorted(captured.glob("*.json")) if captured.is_dir() else []:
        match = _FILE.match(target.name)
        if match is None or not rt.is_successor(match.group(1)):
            results.append(
                {
                    "version": target.name,
                    "status": "REFUSED",
                    "reasons": ["not the evidence of a packet release"],
                }
            )
            continue
        results.append(
            deliver_one(
                checkout,
                match.group(1),
                target.read_bytes(),
                main_ref=main_ref,
                transport=transport,
                repository=repository,
                base=base,
                dry_run=dry_run,
            )
        )
    statuses = {r["status"] for r in results}
    status = (
        "refused"
        if "REFUSED" in statuses
        else ("incomplete" if statuses - DONE else "complete")
    )
    return {
        "schema": "l9.projection-admission-evidence-delivery/v1",
        "status": status,
        "deliveries": results,
    }


def guard(checkout: Path, main_ref: str, head_branch: str) -> dict[str, Any]:
    """Whether an evidence branch adds its release's envelope and changes nothing else."""
    if not head_branch.startswith(BRANCH_PREFIX):
        return {"status": "not_applicable", "head_branch": head_branch}
    version = head_branch[len(BRANCH_PREFIX) :]
    listed = subprocess.run(
        [
            "git",
            "-C",
            str(checkout),
            "diff",
            "--name-status",
            "--no-renames",
            f"{main_ref}...HEAD",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode != 0:
        return {
            "status": "unresolved",
            "head_branch": head_branch,
            "reasons": [listed.stderr.strip()],
        }
    changes = [tuple(line.split("\t", 1)) for line in listed.stdout.splitlines()]
    wanted = [("A", evidence_path(version))]
    ok = (
        _FILE.match(f"{version}.json") is not None
        and rt.is_successor(version)
        and changes == wanted
    )
    return {
        "status": "pass" if ok else "fail",
        "head_branch": head_branch,
        "changes": changes,
        "expected": wanted,
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    parser.add_argument("--captured", type=Path, metavar="DIR")
    parser.add_argument("--repository", default=rt.REPOSITORY)
    parser.add_argument("--base", default="main")
    parser.add_argument("--dry-run", action="store_true")
    parser.add_argument("--guard", metavar="HEAD_BRANCH")
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    if args.guard is not None:
        report = guard(checkout, args.main_ref, args.guard)
        print(json.dumps(report, indent=2, sort_keys=True))
        return {"pass": 0, "not_applicable": 0, "fail": 1, "unresolved": 3}[
            report["status"]
        ]
    if args.captured is None:
        parser.error("--captured DIR or --guard HEAD_BRANCH is required")
    report = deliver(
        checkout,
        args.captured,
        main_ref=args.main_ref,
        transport=GhTransport(args.repository),
        repository=args.repository,
        base=args.base,
        dry_run=args.dry_run,
    )
    print(json.dumps(report, indent=2, sort_keys=True))
    return {"complete": 0, "refused": 1, "incomplete": 3}[report["status"]]


if __name__ == "__main__":
    sys.exit(main())
