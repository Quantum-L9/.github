#!/usr/bin/env python3
"""FND-L4: apply candidate domain-consumer bindings to a scratch clone and predict the subject.

The apply into shared files is the Foundation CTO's (a later ASSIGN). This tool only shows,
reproducibly, what that apply would be and what admission subject it would raise:

1. clone this checkout into `--scratch` and pin `origin/main` there to this checkout's;
2. append each candidate binding (`*_binding.candidate.yaml`) to
   `semantics/domain_consumer_bindings.yaml` before `validation_rules:`, and its id to the
   `DOMAIN_BINDING_IDS` successor tuple in `scripts/validate-semantics.py` (the only two
   shared-file edits a binding needs);
3. run `discover_admission_subject.py` (the skill's own discovery, against the admitted base)
   on that working tree and write the predicted subject; with `--validate`, also `make
   validate` there.

Nothing is written to this checkout except `--out`.
"""

from __future__ import annotations

import argparse
import subprocess
import sys
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
HERE = Path(__file__).resolve().parents[1]
BINDINGS = "semantics/domain_consumer_bindings.yaml"
VALIDATOR = "scripts/validate-semantics.py"
ANCHOR = '    "l9.domain-consumer-binding/claude-code@2",\n'
DISCOVER = (
    ".claude/skills/l9-projection-admission/scripts/discover_admission_subject.py"
)


def _run(args: list[str], cwd: Path) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=cwd, capture_output=True, text=True, check=False)


def _entry(path: Path) -> tuple[str, str]:
    """The binding as a list item of the catalog, and its id."""
    text = path.read_text("utf-8")
    ident = yaml.safe_load(text)["id"]
    lines = text.rstrip("\n").split("\n")
    return "\n".join(
        ["- " + lines[0], *("  " + ln if ln else ln for ln in lines[1:])]
    ) + "\n", ident


def apply(scratch: Path, candidates: list[Path]) -> list[str]:
    bindings = scratch / BINDINGS
    text = bindings.read_text("utf-8")
    ids = []
    for path in candidates:
        entry, ident = _entry(path)
        if "\nvalidation_rules:\n" not in text:
            raise SystemExit(f"{BINDINGS}: no validation_rules anchor")
        text = text.replace(
            "\nvalidation_rules:\n", "\n" + entry + "validation_rules:\n", 1
        )
        ids.append(ident)
    bindings.write_text(text, "utf-8")
    validator = scratch / VALIDATOR
    source = validator.read_text("utf-8")
    if source.count(ANCHOR) != 1:
        raise SystemExit(
            f"{VALIDATOR}: DOMAIN_BINDING_IDS anchor not found exactly once"
        )
    added = "".join(f'    "{i}",\n' for i in ids)
    validator.write_text(source.replace(ANCHOR, ANCHOR + added, 1), "utf-8")
    return ids


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--scratch", type=Path, required=True, help="a new directory")
    parser.add_argument("--candidate", type=Path, action="append", required=True)
    parser.add_argument(
        "--out", type=Path, required=True, help="predicted subject JSON"
    )
    parser.add_argument("--validate", action="store_true")
    args = parser.parse_args(argv)
    if args.scratch.exists():
        raise SystemExit(f"{args.scratch} exists; give a new directory")
    main_sha = _run(["git", "rev-parse", "origin/main"], ROOT).stdout.strip()
    head = _run(["git", "rev-parse", "HEAD"], ROOT).stdout.strip()
    steps = [
        (["git", "clone", "-q", "--no-hardlinks", str(ROOT), str(args.scratch)], ROOT),
        (["git", "checkout", "-q", "--detach", head], args.scratch),
        (
            ["git", "fetch", "-q", str(ROOT), f"{main_sha}:refs/remotes/origin/main"],
            args.scratch,
        ),
    ]
    for cmd, cwd in steps:
        done = _run(cmd, cwd)
        if done.returncode:
            sys.stderr.write(done.stderr)
            return 2
    ids = apply(args.scratch, [p.resolve() for p in args.candidate])
    found = _run(
        [
            sys.executable,
            DISCOVER,
            "--checkout",
            ".",
            "--write-subject",
            str(args.out.resolve()),
        ],
        args.scratch,
    )
    print(f"applied {ids} at HEAD {head[:12]} (origin/main {main_sha[:12]})")
    print(f"discovery exit {found.returncode}")
    sys.stderr.write(found.stderr[-4000:])
    if args.validate:
        made = _run(["make", "--no-print-directory", "validate"], args.scratch)
        print(f"make validate exit {made.returncode}")
        sys.stderr.write((made.stdout + made.stderr)[-4000:])
        if made.returncode:
            return 1
    return 0 if found.returncode in (0, 1) else 2


if __name__ == "__main__":
    sys.exit(main())
