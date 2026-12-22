#!/usr/bin/env python3
"""Suite for ops/admission_suite_scope.py: when `make validate` runs the
projection-admission suite.

Real git repositories and event payloads, no network. Both sides are proven: a change
the suite does not read skips it, and every covered path, every other event and every
doubt runs it. The last class runs Repo.mk's own recipe.
"""

from __future__ import annotations

import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parent.parent
SCOPE = ROOT / "ops" / "admission_suite_scope.py"
spec = importlib.util.spec_from_file_location("admission_suite_scope", SCOPE)
assert spec is not None and spec.loader is not None
scope = importlib.util.module_from_spec(spec)
spec.loader.exec_module(scope)

SUITE = ".claude/skills/l9-projection-admission/tests"


class Repository(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write(scope.WORKFLOW, (ROOT / scope.WORKFLOW).read_text(encoding="utf-8"))
        for path in ("README.md", "semantics/a.yaml", "docs/adr/ADR-1.md"):
            self.write(path, f"{path}\n" * 20)
        self.base = self.commit("base")

    def git(self, *args: str) -> str:
        env = {k: v for k, v in os.environ.items() if not k.startswith("GIT_")}
        identity = (
            "-c",
            "user.name=t",
            "-c",
            "user.email=t@example.invalid",
            "-c",
            "commit.gpgsign=false",
        )
        return subprocess.run(
            ["git", "-C", str(self.root), *identity, *args],
            capture_output=True,
            text=True,
            check=True,
            env=env,
        ).stdout.strip()

    def write(self, path: str, text: str) -> None:
        (self.root / path).parent.mkdir(parents=True, exist_ok=True)
        (self.root / path).write_text(text, encoding="utf-8")

    def commit(self, message: str) -> str:
        self.git("add", "-A")
        self.git("commit", "-q", "--allow-empty", "-m", message)
        return self.git("rev-parse", "HEAD")

    def environ(self, event: str, payload: object) -> dict[str, str]:
        path = self.tmp / "event.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        return {"GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(path)}

    def pull_request(self, base: str, head: str) -> dict[str, str]:
        return self.environ(
            "pull_request",
            {"pull_request": {"base": {"sha": base}, "head": {"sha": head}}},
        )

    def decide(self, environ: dict[str, str]) -> str:
        return scope.decide(self.root, environ)[0]


class PullRequestTests(Repository):
    def test_a_change_the_suite_does_not_read_skips_it(self) -> None:
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        self.assertEqual("skip", self.decide(self.pull_request(self.base, head)))

    def test_every_covered_path_runs_it(self) -> None:
        for pattern in scope.covered_paths(ROOT):
            path = pattern.replace("/**", "/deep/new.txt")
            with self.subTest(path=path):
                self.git("checkout", "-q", "--detach", self.base)
                old = self.root / path
                before = old.read_text(encoding="utf-8") if old.is_file() else ""
                self.write(path, f"{before}\n# changed\n")
                head = self.commit(path)
                self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_a_covered_file_deleted_or_moved_away_runs_it(self) -> None:
        for args in (
            ("rm", "-q", "semantics/a.yaml"),
            ("mv", "semantics/a.yaml", "moved.yaml"),
        ):
            with self.subTest(args=args):
                self.git("checkout", "-q", "--detach", self.base)
                self.git(*args)
                head = self.commit("gone")
                self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_a_neighbouring_name_is_not_covered(self) -> None:
        self.write("semantics-notes/a.yaml", "x\n")
        self.write("scripts/validate-semantics.py.txt", "x\n")
        head = self.commit("near")
        self.assertEqual("skip", self.decide(self.pull_request(self.base, head)))

    def test_what_main_gained_since_is_not_charged_to_the_change(self) -> None:
        # GitHub checks out the merge commit; main moved after the payload's base.
        self.git("checkout", "-q", "-b", "topic")
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        self.git("checkout", "-q", "main")
        self.write("semantics/a.yaml", "main moved\n")
        self.commit("semantics on main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "topic")
        self.assertEqual("skip", self.decide(self.pull_request(self.base, head)))
        # Another head: not this change's merge, so the wider payload base counts.
        self.assertEqual("run", self.decide(self.pull_request(self.base, self.base)))


class MergeGroupTests(Repository):
    def group(self, base: str) -> dict[str, str]:
        return self.environ("merge_group", {"merge_group": {"base_sha": base}})

    def test_every_queued_change_counts(self) -> None:
        self.write("semantics/a.yaml", "first in the queue\n")
        first = self.commit("semantics")
        self.write("README.md", "second in the queue\n")
        self.commit("docs")
        self.assertEqual("run", self.decide(self.group(self.base)))
        self.assertEqual("skip", self.decide(self.group(first)))


class OtherEventTests(Repository):
    def test_the_nightly_and_a_dispatch_run_it(self) -> None:
        for event in ("schedule", "workflow_dispatch", "pull_request_target", ""):
            with self.subTest(event=event):
                self.assertEqual("run", self.decide({"GITHUB_EVENT_NAME": event}))
        self.assertEqual("run", self.decide({}))

    def test_a_push_skips_it_and_the_workflow_covers_the_same_paths(self) -> None:
        self.assertEqual("skip", self.decide({"GITHUB_EVENT_NAME": "push"}))
        document = yaml.safe_load((ROOT / scope.WORKFLOW).read_text(encoding="utf-8"))
        triggers = document[True]
        self.assertEqual(["main"], triggers["push"]["branches"])
        self.assertEqual(triggers["pull_request"]["paths"], triggers["push"]["paths"])
        job = document["jobs"]["admission-suite"]
        self.assertIn("github.event_name == 'push'", job["if"])
        self.assertIn(f"discover -s {SUITE}", job["steps"][-1]["run"])


class DoubtTests(Repository):
    def test_an_undetermined_change_runs_it(self) -> None:
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        good = self.pull_request(self.base, head)
        self.assertEqual("skip", self.decide(good))
        self.assertEqual("run", self.decide({"GITHUB_EVENT_NAME": "pull_request"}))
        for base in ("0" * 40, "main", ""):
            with self.subTest(base=base):
                self.assertEqual("run", self.decide(self.pull_request(base, head)))
        for payload in ([], {}, {"pull_request": None}, {"pull_request": {"base": 1}}):
            with self.subTest(payload=payload):
                self.assertEqual(
                    "run", self.decide(self.environ("pull_request", payload))
                )

    def test_an_unreadable_or_wider_path_list_runs_it(self) -> None:
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        environ = self.pull_request(self.base, head)
        for text in (
            "",
            "on: {}\n",
            "on: [\n",
            "on: {pull_request: {paths: []}}\n",
            "on: {pull_request: {paths: ['semantics/*.yaml']}}\n",
        ):
            with self.subTest(text=text):
                (self.root / scope.WORKFLOW).write_text(text, encoding="utf-8")
                self.assertEqual("run", self.decide(environ))


class RecipeTests(Repository):
    """`make validate` itself, with a one-test suite that leaves a marker when it runs."""

    def setUp(self) -> None:
        super().setUp()
        for name in ("Makefile", "Repo.mk"):
            shutil.copy(ROOT / name, self.root / name)
        self.write("ops/audit-sha-pins.sh", "exit 0\n")
        self.write("scripts/validate-semantics.py", "")
        self.write(
            f"{SUITE}/test_x.py",
            "import pathlib, unittest\n"
            "class T(unittest.TestCase):\n"
            "    def test_x(self):\n"
            f"        pathlib.Path({str(self.tmp / 'ran')!r}).touch()\n",
        )
        shutil.copy(SCOPE, self.root / "ops" / SCOPE.name)
        self.base = self.commit("recipe")

    def ran(self, **environ: str) -> bool:
        marker = self.tmp / "ran"
        marker.unlink(missing_ok=True)
        clean = {
            k: v for k, v in os.environ.items() if not k.startswith(("GITHUB_", "MAKE"))
        }
        done = subprocess.run(
            ["make", "-o", "repo-setup", "validate"],
            cwd=self.root,
            env=clean | environ,
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(0, done.returncode, done.stdout + done.stderr)
        return marker.exists()

    def test_the_recipe_follows_the_decision(self) -> None:
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        environ = self.pull_request(self.base, head)
        self.assertFalse(self.ran(GITHUB_ACTIONS="true", **environ))
        self.assertTrue(self.ran(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="schedule"))
        self.assertFalse(self.ran(GITHUB_EVENT_NAME="schedule"), "ran outside CI")

    def test_a_broken_decision_runs_the_suite(self) -> None:
        self.write(f"ops/{SCOPE.name}", "raise SystemExit(1)\n")
        self.assertTrue(self.ran(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="push"))


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False, verbosity=1).result.wasSuccessful() else 1)
