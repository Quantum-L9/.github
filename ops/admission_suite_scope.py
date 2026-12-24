#!/usr/bin/env python3
"""Whether `make validate` runs the projection-admission suite in this CI run.

The suite (.claude/skills/l9-projection-admission/tests) takes about 17 minutes.
It runs:

- every night, whole: Core's nightly calls `make validate` as a `schedule` event;
- on a pull request or merge group that changes a file the suite reads;
- on any other event, or when the answer cannot be established.

It does not run on a pull request or merge group that changes none of those files,
or on a `push`. A push to main that changes them runs the suite in
.github/workflows/projection-admission-tests.yml; Core's promotion canary also
calls `make validate` as a `push`, and it tests Core, not this suite.

The files are the `pull_request` paths of that workflow: one list, read here, as
the change has it and as its base has it. A path either names counts, so a change
cannot shorten the list it is judged by.

The suite stays in the validate phase, not in `make test`: an admission is proven
only by Core's receipt for its own pull request (check_admission_closure.py
`core_receipt_verdict`), and Core runs no test phase on a pull request.

Prints `run` or `skip` on stdout and the reason on stderr. Observational.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

import yaml

WORKFLOW = ".github/workflows/projection-admission-tests.yml"
JUDGED = ("pull_request", "merge_group")
_SHA = re.compile(r"[0-9a-f]{40}")


class Undetermined(Exception):
    """The changed files cannot be established, so the suite runs."""


def covered_paths(root: Path) -> list[str]:
    """The workflow's `pull_request` paths: `dir/**` or one exact file each."""
    return _paths((root / WORKFLOW).read_text(encoding="utf-8"))


def _paths(text: str) -> list[str]:
    document = yaml.safe_load(text)
    # YAML 1.1 reads the bare key `on` as true.
    triggers = document.get("on", document.get(True))
    paths = triggers["pull_request"]["paths"]
    for path in paths:
        if re.search(r"[*?\[\]!]", path.removesuffix("/**")):
            raise Undetermined(f"{WORKFLOW} path {path!r} is neither dir/** nor a file")
    if not paths:
        raise Undetermined(f"{WORKFLOW} names no path")
    return paths


def covers(patterns: list[str], path: str) -> bool:
    return any(
        path.startswith(p[:-2]) if p.endswith("/**") else path == p for p in patterns
    )


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise Undetermined(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def base_paths(root: Path, base: str) -> list[str]:
    """The list as the base revision has it; none when the base has no such workflow."""
    if not _git(root, "ls-tree", "--name-only", base, "--", WORKFLOW).strip():
        return []
    return _paths(_git(root, "show", f"{base}:{WORKFLOW}"))


def base_revision(root: Path, event: str, payload: dict) -> str:
    """What the change is measured from.

    A merge group: `base_sha`, so every queued change counts. A pull request: the first
    parent of GitHub's merge commit when that is what is checked out, else its base.
    """
    if event == "merge_group":
        base = payload["merge_group"]["base_sha"]
    else:
        base = payload["pull_request"]["base"]["sha"]
        parents = _git(root, "rev-list", "--parents", "-n", "1", "HEAD").split()[1:]
        if len(parents) == 2 and parents[1] == payload["pull_request"]["head"]["sha"]:
            base = parents[0]
    if not isinstance(base, str) or not _SHA.fullmatch(base):
        raise Undetermined(f"the {event} payload carries no base revision")
    return base


def decide(root: Path, environ: dict[str, str]) -> tuple[str, str]:
    event = environ.get("GITHUB_EVENT_NAME", "")
    if event == "push":
        return "skip", f"a push runs the suite in {WORKFLOW} when its files change"
    if event not in JUDGED:
        return "run", f"a {event or 'nameless'} event runs the whole suite"
    try:
        payload = json.loads(
            Path(environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
        )
        base = base_revision(root, event, payload)
        patterns = sorted({*covered_paths(root), *base_paths(root, base)})
        # Both sides of a rename, so a covered file moved away still counts.
        changed = _git(
            root, "diff", "--name-only", "--no-renames", "-z", base, "HEAD"
        ).split("\0")
    except (
        Undetermined,
        OSError,
        ValueError,
        LookupError,
        TypeError,
        AttributeError,
        yaml.YAMLError,
    ) as error:
        return "run", f"the changed files are undetermined ({error!r})"
    hits = [path for path in changed if path and covers(patterns, path)]
    if hits:
        return "run", f"{len(hits)} changed file(s) the suite reads, first {hits[0]}"
    return "skip", "this change touches no file the suite reads; the nightly runs it"


def main() -> int:
    decision, reason = decide(Path(__file__).resolve().parent.parent, dict(os.environ))
    print(f"projection-admission suite: {decision}: {reason}", file=sys.stderr)
    print(decision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
