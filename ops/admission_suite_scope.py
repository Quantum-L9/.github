#!/usr/bin/env python3
"""Whether this CI run runs the projection-admission suite.

The suite is .claude/skills/l9-projection-admission/tests. It runs:

- every night, whole: Core's nightly calls `make validate` as a `schedule` event;
- on a pull request that changes the admission code or a release record, in the
  admission-suite job of .github/workflows/projection-admission-tests.yml;
- on any other event, or when the answer cannot be established.

It does not run on a pull request or merge group that changes none of those files,
or on a `push`: the pull request already ran it on the change, and the night repeats it.
The tests that replay this repository's own releases are not in it: they are
ops/test-admission-history.py, in `make test`, every night.

The files are ops/admission-suite-paths.txt, read as the change has it and as its base
has it. A path either names counts, so a change cannot shorten the list it is judged by.

`make validate` runs the suite on neither a pull request nor a merge group, whatever this
prints (Repo.mk repo-validate, 2026-12-29): Core stops that phase at a time ceiling, and
with the suite in it the phase never finished. `run` there means the job runs it, on the
pull request; no job runs it in the merge queue. The job's report is what proves the suite
before an admission merges (check_admission_closure.py `admission_run_verdict`).

Prints `run` or `skip` on stdout and the reason on stderr. Observational.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
from pathlib import Path

PATHS = "ops/admission-suite-paths.txt"
JUDGED = ("pull_request", "merge_group")
_SHA = re.compile(r"[0-9a-f]{40}")


class Undetermined(Exception):
    """The changed files cannot be established, so the suite runs."""


def covered_paths(root: Path) -> list[str]:
    """The list's entries: `dir/**` or one exact file, `!` before one to take it out."""
    return _paths((root / PATHS).read_text(encoding="utf-8"))


def _paths(text: str) -> list[str]:
    lines = (line.strip() for line in text.splitlines())
    paths = [line for line in lines if line and not line.startswith("#")]
    for path in paths:
        if re.search(r"[*?\[\]!\s]", path.removeprefix("!").removesuffix("/**")):
            raise Undetermined(f"{PATHS} entry {path!r} is neither dir/** nor a file")
    if not any(not path.startswith("!") for path in paths):
        raise Undetermined(f"{PATHS} names no path")
    return paths


def covers(patterns: list[str], path: str) -> bool:
    def named(entries: list[str]) -> bool:
        return any(
            path.startswith(p[:-2]) if p.endswith("/**") else path == p for p in entries
        )

    return named([p for p in patterns if not p.startswith("!")]) and not named(
        [p[1:] for p in patterns if p.startswith("!")]
    )


def _git(root: Path, *args: str) -> str:
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, text=True, check=False
    )
    if done.returncode != 0:
        raise Undetermined(f"git {args[0]} failed: {done.stderr.strip()}")
    return done.stdout


def base_paths(root: Path, base: str) -> list[str]:
    """The list as the base revision has it; none when the base has no such file."""
    if not _git(root, "ls-tree", "--name-only", base, "--", PATHS).strip():
        return []
    return _paths(_git(root, "show", f"{base}:{PATHS}"))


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
        return "skip", "the pull request ran the suite on this change"
    if event not in JUDGED:
        return "run", f"a {event or 'nameless'} event runs the whole suite"
    try:
        payload = json.loads(
            Path(environ["GITHUB_EVENT_PATH"]).read_text(encoding="utf-8")
        )
        base = base_revision(root, event, payload)
        # Judged apart: an exclusion one side adds never takes out what the other names.
        lists = (covered_paths(root), base_paths(root, base))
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
    ) as error:
        return "run", f"the changed files are undetermined ({error!r})"
    hits = [p for p in changed if p and any(covers(entries, p) for entries in lists)]
    if hits:
        return (
            "run",
            f"{len(hits)} changed file(s) the suite is run for, first {hits[0]}",
        )
    return (
        "skip",
        "this change touches no file the suite is run for; the nightly runs it",
    )


def main() -> int:
    decision, reason = decide(Path(__file__).resolve().parent.parent, dict(os.environ))
    print(f"projection-admission suite: {decision}: {reason}", file=sys.stderr)
    print(decision)
    return 0


if __name__ == "__main__":
    sys.exit(main())
