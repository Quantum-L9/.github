#!/usr/bin/env python3
"""Suite for ops/admission_suite_scope.py: when `make validate` runs the
projection-admission suite.

Real git repositories and event payloads, no network. Both sides are proven: a change
the suite is not run for skips it, and every covered path, every other event and every
doubt runs it. REQUIRED names the paths here, apart from the list under test, so a
path dropped from that list fails. The last class runs Repo.mk's own recipe.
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
WORKFLOW = ".github/workflows/projection-admission-tests.yml"
# The admission code, what decides or launches its run, and the release records. Named
# here on purpose: the list is the thing under test, so it cannot be its own expectation.
REQUIRED = (
    ".claude/skills/l9-projection-admission/**",
    ".github/workflows/projection-admission-tests.yml",
    "ops/admission-suite-paths.txt",
    "ops/admission_suite_scope.py",
    "Repo.mk",
    "docs/semantic-foundation/**",
    # An admission pull request holds only its record until the owner decides.
    "docs/candidates/**",
)
EXCLUDED = ("!docs/semantic-foundation/admission-evidence/**",)
RECORD = "docs/semantic-foundation/v9.0.0/README.md"


class Repository(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp)
        self.root = self.tmp / "repo"
        self.root.mkdir()
        self.git("init", "-q", "-b", "main")
        self.write(scope.PATHS, (ROOT / scope.PATHS).read_text(encoding="utf-8"))
        for path in ("README.md", RECORD, "docs/adr/ADR-1.md"):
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
    def test_a_change_the_suite_is_not_run_for_skips_it(self) -> None:
        # Evidence alone (#470), a decision record and the semantics are each judged by
        # their own check on the same pull request.
        for path in (
            "README.md",
            "docs/semantic-foundation/admission-evidence/v9.0.0.json",
            "docs/adr/ADR-1.md",
            "semantics/a.yaml",
        ):
            with self.subTest(path=path):
                self.git("checkout", "-q", "--detach", self.base)
                self.write(path, "changed\n")
                head = self.commit(path)
                self.assertEqual(
                    "skip", self.decide(self.pull_request(self.base, head))
                )

    def test_evidence_beside_a_covered_change_runs_it(self) -> None:
        self.write("docs/semantic-foundation/admission-evidence/v9.0.0.json", "{}\n")
        self.write(RECORD, "changed\n")
        head = self.commit("evidence and a record")
        self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_the_list_names_every_required_path(self) -> None:
        self.assertEqual(
            sorted((*REQUIRED, *EXCLUDED)), sorted(scope.covered_paths(ROOT))
        )

    def test_an_admission_record_alone_runs_it(self) -> None:
        # #443 and #445: only docs/candidates/vX.Y.Z-admission, before the owner decides.
        self.write("docs/candidates/v3.62.1-admission/README.md", "record\n")
        self.write("docs/candidates/v3.62.1-admission/evidence/subject.json", "{}\n")
        head = self.commit("the admission record")
        self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def narrowed(self, *dropped: str) -> None:
        """Rewrite the checkout's list without the `dropped` entries."""
        path = self.root / scope.PATHS
        text = path.read_text(encoding="utf-8")
        for entry in dropped:
            line = f"\n{entry}\n"
            self.assertEqual(1, text.count(line), entry)
            text = text.replace(line, "\n")
        path.write_text(text, encoding="utf-8")

    def test_a_change_cannot_narrow_its_own_scope(self) -> None:
        # The base's list counts too: dropping entries, the list's own included, does
        # not hide a change to a path the base still names.
        records = "docs/semantic-foundation/**"
        for dropped, touched in (
            ((records, "docs/candidates/**", scope.PATHS), RECORD),
            ((records,), RECORD),
            ((scope.PATHS,), None),
            (REQUIRED[1:], RECORD),
        ):
            with self.subTest(dropped=dropped, touched=touched):
                self.git("checkout", "-q", "--detach", self.base)
                self.narrowed(*dropped)
                if touched:
                    self.write(touched, "changed\n")
                head = self.commit("narrowed")
                self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_an_added_exclusion_hides_nothing_the_base_names(self) -> None:
        text = (self.root / scope.PATHS).read_text(encoding="utf-8")
        self.write(scope.PATHS, f"{text}!{scope.PATHS}\n!docs/semantic-foundation/**\n")
        for touched in (RECORD, None):
            with self.subTest(touched=touched):
                if touched:
                    self.write(touched, "changed\n")
                head = self.commit("excluded")
                self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_a_path_only_the_change_names_counts(self) -> None:
        # A base whose list is shorter, or that has no list at all.
        records = "docs/semantic-foundation/**"
        self.git("checkout", "-q", "--detach", self.base)
        self.narrowed(records)
        short = self.commit("a base with a shorter list")
        self.git("rm", "-q", scope.PATHS)
        without = self.commit("a base without the list")
        for base in (short, without):
            with self.subTest(base=base):
                self.git("checkout", "-q", "--detach", base)
                self.write(
                    scope.PATHS, (ROOT / scope.PATHS).read_text(encoding="utf-8")
                )
                self.write(RECORD, "changed\n")
                self.write("README.md", "changed\n")
                head = self.commit("the full list")
                self.assertEqual("run", self.decide(self.pull_request(base, head)))
        # With neither side naming the path, the change is not one the suite is run for.
        self.git("checkout", "-q", "--detach", short)
        self.write(RECORD, "changed\n")
        head = self.commit("unlisted on both sides")
        self.assertEqual("skip", self.decide(self.pull_request(short, head)))

    def test_an_unreadable_base_list_runs_it(self) -> None:
        # The change's own list is readable and does not name itself, so only the
        # base's unreadable list can be why this runs.
        self.git("checkout", "-q", "--detach", self.base)
        self.write(scope.PATHS, "docs/*.md\n")
        broken = self.commit("a base with an unreadable list")
        self.write(scope.PATHS, (ROOT / scope.PATHS).read_text(encoding="utf-8"))
        self.narrowed(scope.PATHS)
        self.write("README.md", "changed\n")
        head = self.commit("a readable list")
        self.assertEqual("run", self.decide(self.pull_request(broken, head)))

    def test_every_covered_path_runs_it(self) -> None:
        for pattern in REQUIRED:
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
            ("rm", "-q", RECORD),
            ("mv", RECORD, "moved.md"),
        ):
            with self.subTest(args=args):
                self.git("checkout", "-q", "--detach", self.base)
                self.git(*args)
                head = self.commit("gone")
                self.assertEqual("run", self.decide(self.pull_request(self.base, head)))

    def test_a_neighbouring_name_is_not_covered(self) -> None:
        self.write("docs/semantic-foundation-notes/a.md", "x\n")
        self.write("ops/admission_suite_scope.py.txt", "x\n")
        head = self.commit("near")
        self.assertEqual("skip", self.decide(self.pull_request(self.base, head)))

    def test_what_main_gained_since_is_not_charged_to_the_change(self) -> None:
        # GitHub checks out the merge commit; main moved after the payload's base.
        self.git("checkout", "-q", "-b", "topic")
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        self.git("checkout", "-q", "main")
        self.write(RECORD, "main moved\n")
        self.commit("a record on main")
        self.git("merge", "-q", "--no-ff", "-m", "merge", "topic")
        self.assertEqual("skip", self.decide(self.pull_request(self.base, head)))
        # Another head: not this change's merge, so the wider payload base counts.
        self.assertEqual("run", self.decide(self.pull_request(self.base, self.base)))


class MergeGroupTests(Repository):
    def group(self, base: str) -> dict[str, str]:
        return self.environ("merge_group", {"merge_group": {"base_sha": base}})

    def test_every_queued_change_counts(self) -> None:
        self.write(RECORD, "first in the queue\n")
        first = self.commit("a record")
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

    def test_a_push_never_repeats_it(self) -> None:
        self.assertEqual("skip", self.decide({"GITHUB_EVENT_NAME": "push"}))

    def test_the_workflow_runs_it_on_every_covered_pull_request(self) -> None:
        document = yaml.safe_load((ROOT / WORKFLOW).read_text(encoding="utf-8"))
        triggers = document[True]
        self.assertEqual(["main"], triggers["push"]["branches"])
        self.assertEqual(triggers["pull_request"]["paths"], triggers["push"]["paths"])
        # `make validate` leaves the suite to this job on a pull request: its only run there.
        self.assertLessEqual(set(REQUIRED), set(triggers["pull_request"]["paths"]))
        # So every path the list names must start the job, and nothing may take one out.
        named = {p for p in scope.covered_paths(ROOT) if not p.startswith("!")}
        self.assertLessEqual(named, set(triggers["pull_request"]["paths"]))
        self.assertFalse(
            [p for p in triggers["pull_request"]["paths"] if p.startswith("!")]
        )
        job = document["jobs"]["admission-suite"]
        self.assertEqual("github.event_name == 'pull_request'", job["if"])
        runs = [step.get("run", "") for step in job["steps"]]
        self.assertEqual(1, runs.count("python3 scripts/validate-semantics.py"))
        (run,) = [r for r in runs if "ops/admission_suite_scope.py || echo run" in r]
        self.assertIn("scripts/run_admission_suite.py", run)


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
            "# nothing\n",
            "!docs/semantic-foundation/**\n",
            "docs/*.md\n",
            "!docs/*/x\n",
            "two words\n",
        ):
            with self.subTest(text=text):
                (self.root / scope.PATHS).write_text(text, encoding="utf-8")
                self.assertEqual("run", self.decide(environ))


class RecipeTests(Repository):
    """`make validate` itself, with a one-test suite that leaves a marker when it runs."""

    def setUp(self) -> None:
        super().setUp()
        for name in ("Makefile", "Repo.mk"):
            shutil.copy(ROOT / name, self.root / name)
        self.write("ops/audit-sha-pins.sh", "exit 0\n")
        self.write("scripts/verify-pack.sh", "exit 0\n")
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

    LEFT = (
        "projection-admission suite not run on {}: the admission-suite job of "
        + WORKFLOW
    )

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
        self.output = done.stdout
        return marker.exists()

    def assert_left_to_the_job(self, event: str, environ: dict[str, str]) -> None:
        # The decision is `run`, so only the recipe's own rule can leave the suite out.
        self.assertEqual("run", self.decide(environ))
        self.assertFalse(self.ran(GITHUB_ACTIONS="true", **environ))
        self.assertEqual(1, self.output.count(self.LEFT.format(event)), self.output)

    def test_the_recipe_follows_the_decision(self) -> None:
        self.write("README.md", "changed\n")
        head = self.commit("docs")
        environ = self.pull_request(self.base, head)
        self.assertFalse(self.ran(GITHUB_ACTIONS="true", **environ))
        self.assertTrue(self.ran(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="schedule"))
        self.assertFalse(self.ran(GITHUB_EVENT_NAME="schedule"), "ran outside CI")

    def test_a_pull_request_leaves_the_suite_to_the_job(self) -> None:
        self.write(RECORD, "changed\n")
        head = self.commit("a record")
        self.assert_left_to_the_job("pull_request", self.pull_request(self.base, head))

    def test_a_merge_group_leaves_the_suite_too(self) -> None:
        self.write(RECORD, "changed\n")
        self.commit("a record")
        payload = {"merge_group": {"base_sha": self.base}}
        self.assert_left_to_the_job("merge_group", self.environ("merge_group", payload))

    def test_the_nightly_and_a_manual_run_keep_the_suite(self) -> None:
        for event in ("schedule", "workflow_dispatch"):
            with self.subTest(event=event):
                self.assertTrue(
                    self.ran(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME=event)
                )
                self.assertNotIn("suite not run on", self.output)

    def test_a_local_run_has_no_suite_and_says_nothing_of_it(self) -> None:
        self.assertFalse(self.ran())
        self.assertNotIn("suite not run on", self.output)

    def test_a_broken_decision_runs_the_suite(self) -> None:
        self.write(f"ops/{SCOPE.name}", "raise SystemExit(1)\n")
        self.assertTrue(self.ran(GITHUB_ACTIONS="true", GITHUB_EVENT_NAME="push"))


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False, verbosity=1).result.wasSuccessful() else 1)
