#!/usr/bin/env python3
"""Refuse a change that brings an invalid admission decision, inside the required check.

GitHub requires one check on this repository, Core's ``Analyze (central Core)``. It runs
``make check`` on every pull request and on every merge group, and ``make check`` runs this. So
a packet that would land and decide nothing (v3.65.0, #481) stops the merge.

It judges only the decision packets and admission evidence the change adds, changes or removes,
with ``verify_released.incoming``. A change without any reads nothing from GitHub. It decides no
admission: ``admission_runtime`` does, after the merge.

A pull request runs its own copy of this gate. When a change touches these scripts, its packets
are judged by the copy it lands on as well (``base_rows``), and both must pass. That does not
hold for a change to what starts the gate: this file and the makefiles. A packet that names its
own pull request is refused beside a change to any of them, or to anything else in
``admission_runtime.GATE_PATHS``.

A change whose packets all pass is then held to the semantic validator
(``scripts/validate-semantics.py``), here because this is the check GitHub requires: the
``admission-suite`` job that also runs it is not. A change without a packet does not wait for it.
The validator is the change's own copy. For a packet that names its pull request that is the
base's copy too: ``GATE_PATHS`` holds the validator and all it imports, so a packet beside a
change to it never gets this far. A release that needs a newer validator lands it first, with
its semantics as a candidate, and the packet alone after it. For a packet that names an owner's
comment the owner decided beside whatever the change does, and a validator that comes with the
semantics it checks is ordinary.

Core gives ``make`` no GitHub token. The owner's record is public, so it is read without one.
Whether its author holds admin permission is not public: it is read from the newest admission
evidence main carries, where GitHub's own answer for that login is recorded. The pull request's
``released-successors`` job asks GitHub again, with a token.

Exit 0: nothing to judge, or every packet is valid and the semantic validator passes. Exit 1:
an invalid packet, or semantics that do not validate. Exit 3: something could not be read; that is never a pass, and the check can be run again.
"""

from __future__ import annotations

import base64
import io
import json
import os
import re
import sys
import tarfile
import tempfile
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any

import admission_runtime as rt
import check_admission_closure as cac
import verify_released as vr

_GROUP = re.compile(r"/gh-readonly-queue/main/pr-(\d+)-[0-9a-f]{40}$")
SCRIPTS = ".claude/skills/l9-projection-admission/scripts"
VALIDATOR = "scripts/validate-semantics.py"
# Runs another revision's copy of ``judge``: its scripts, the checkout, the base, the number.
_JUDGE = """
import json, sys
from pathlib import Path
sys.path.insert(0, sys.argv[1])
import packet_gate
rows = packet_gate.judge(Path(sys.argv[2]), sys.argv[3], int(sys.argv[4]))
print(json.dumps(rows))
"""


class PublicGitHub(rt.RestGitHub):
    """GitHub's public REST records, read without a credential."""

    def __init__(self, checkout: Path, base: str) -> None:
        super().__init__(checkout=checkout)
        self.base = base

    def _fetch(self, path: str) -> bytes:
        request = urllib.request.Request(
            f"https://api.github.com/{path}",
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "l9-admission",
            },
        )
        try:
            with urllib.request.urlopen(request, timeout=rt.GH_TIMEOUT_S) as answer:
                return bytes(answer.read())
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            raise rt.EvidenceUnavailable(
                rt.EVIDENCE_UNAVAILABLE, f"GET {path} without a token: {exc}"
            ) from exc

    def permission(self, login: str) -> str | None:
        """GitHub's recorded answer for *login* in the newest evidence *base* carries."""
        path = f"repos/{rt.REPOSITORY}/collaborators/{login}/permission"
        assert self.checkout is not None
        for version in reversed(rt._versions_at(self.checkout, self.base)):
            raw = rt._envelope_raw(
                self.checkout, f"{rt.EVIDENCE_DIR}/{version}.json", self.base
            )
            if raw is None:
                continue
            record = rt.checked_envelope(raw, version, version)["records"].get(path)
            if record is not None:
                body = json.loads(base64.b64decode(record["body_base64"]))
                return str(body.get("permission"))
        return None


def change(root: Path, environ: dict[str, str]) -> tuple[str, int] | None:
    """(base revision, pull request) of the change under test; None outside CI's two events."""
    event = environ.get("GITHUB_EVENT_NAME", "")
    if event not in ("pull_request", "merge_group"):
        return None
    payload = json.loads(Path(environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8"))
    if event == "pull_request":
        # The reader of the event CI already uses. Loaded here: consumers load these scripts
        # without the repository around them.
        sys.path.append(str(root / "ops"))
        import admission_suite_scope as scope

        return scope.base_revision(root, event, payload), int(
            payload["pull_request"]["number"]
        )
    # Each queued pull request has its own group, whose head merges it onto the ones before.
    group = _GROUP.search(str(payload["merge_group"]["head_ref"]))
    parent = rt._commit_of(root, "HEAD^1")
    if group is None or parent is None:
        raise LookupError("the merge group names no pull request or no parent")
    return parent, int(group.group(1))


def complete_history(root: Path) -> None:
    """Give *root* the history of the revision under test, when the checkout is shallow.

    Core checks out two commits. The approved subject, the admitted predecessors and the
    commits a packet landed in are older. Core leaves ``origin`` as the public URL, without a
    token. History that cannot be fetched is unresolved, never a missing subject.
    """
    shallow = cac.git_out(root, "rev-parse", "--is-shallow-repository").strip()
    if shallow != "true":
        return
    revision = rt._commit_of(root, "HEAD")
    done = rt._run(
        ["git", "-C", str(root)]
        + ["fetch", "--quiet", "--no-tags", "--unshallow", "origin", str(revision)],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        raise rt.EvidenceUnavailable(
            rt.GIT_OBJECTS_UNREADABLE,
            f"the history of {revision} could not be fetched: {done.stderr.strip()[-300:]}",
        )


def judge(
    root: Path, base: str, number: int, github: rt.GitHub | None = None
) -> list[dict[str, Any]]:
    """The rows of ``verify_released.incoming`` for the change since *base*."""
    if not cac.git_out(
        root, "diff", "--name-only", "--no-renames", base, "HEAD", "--", rt.RELEASES
    ).strip():
        return []
    complete_history(root)
    # What the change lands on is main as this change will find it, queued changes included.
    rt.MAIN_REF = base
    return vr.incoming(root, base, github or PublicGitHub(root, base), number)


def base_rows(root: Path, base: str, number: int) -> list[dict[str, Any]]:
    """What *base*'s own copy of the admission scripts says of the same change.

    Empty when the change leaves the scripts alone: the copy that judged is then *base*'s.
    """
    if not cac.git_out(
        root, "diff", "--name-only", "--no-renames", base, "HEAD", "--", SCRIPTS
    ).strip():
        return []
    packed = rt._run(
        ["git", "-C", str(root), "archive", "--format=tar", base, "--", SCRIPTS],
        capture_output=True,
    )
    if packed.returncode != 0:
        raise rt.EvidenceUnavailable(
            rt.GIT_OBJECTS_UNREADABLE, f"{SCRIPTS} at {base[:12]} is unreadable"
        )
    with tempfile.TemporaryDirectory() as tmp:
        with tarfile.open(fileobj=io.BytesIO(packed.stdout)) as archive:
            archive.extractall(tmp, filter="data")
        done = rt._run(
            [sys.executable, "-B", "-c", _JUDGE, str(Path(tmp) / SCRIPTS)]
            + [str(root), base, str(number)],
            capture_output=True,
            text=True,
            cwd=tmp,
        )
    if done.returncode != 0:
        raise rt.EvidenceUnavailable(
            rt.EVIDENCE_UNAVAILABLE,
            f"the gate of {base[:12]} did not finish: {done.stderr.strip()[-500:]}",
        )
    return [dict(row) for row in json.loads(done.stdout)]


def semantics_valid(root: Path) -> bool:
    """Whether the semantic validator passes on *root*; its report is printed when not."""
    done = rt._run(
        [sys.executable, str(root / VALIDATOR)],
        capture_output=True,
        text=True,
        cwd=root,
    )
    verdict = "PASS" if done.returncode == 0 else "FAIL"
    print(f"admission packets: {VALIDATOR}: {verdict}")
    if done.returncode != 0:
        print((done.stdout + done.stderr)[-20000:])
    return done.returncode == 0


@cac.reuse_invocation
def main() -> int:
    root = Path(__file__).resolve().parents[4]
    try:
        found = change(root, dict(os.environ))
        if found is None:
            print("admission packets: no pull request or merge group to judge")
            return 0
        rows = judge(root, *found) + base_rows(root, *found)
    except (
        rt.RuntimeInputError,
        ImportError,
        LookupError,
        OSError,
        TypeError,
        ValueError,
    ) as exc:
        print(f"admission packets: UNRESOLVED: {exc}", file=sys.stderr)
        return 3
    for row in rows:
        print(f"admission packets: {row['version']}: {row['status']}")
        for reason in row["reasons"]:
            print(f"  {reason}")
    if not rows:
        print("admission packets: this change brings none")
    code = vr.exit_status({"status": "pass", "incoming": rows})
    if rows and code == 0:
        try:
            code = 0 if semantics_valid(root) else 1
        except rt.RuntimeInputError as exc:
            print(f"admission packets: UNRESOLVED: {exc}", file=sys.stderr)
            return 3
    return code


if __name__ == "__main__":
    sys.exit(main())
