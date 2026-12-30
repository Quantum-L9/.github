#!/usr/bin/env python3
"""Suite for ops/registry-admission.py. A temporary copy of this tree; no network."""

from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
import shutil
import sys
import tempfile
import types
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location(
    "registry_admission", ROOT / "ops/registry-admission.py"
)
assert spec is not None and spec.loader is not None
ra = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ra)
birth = ra._load("l9_register_birth", ROOT / "ops/register-birth.py")
org = ra._load("l9_register_org", ROOT / "ops/register-org-repository.py")
CLASS = "l9.repository-class/l9@1"
BIRTH = {
    "id": "l9-fixture-node",
    "coordinate": {
        "provider": "github",
        "organization": "Quantum-L9",
        "repository": "l9-fixture-node",
    },
    "lifecycle": "current",
    "class_ref": CLASS,
    "birth_provenance": {
        "factory": "Quantum-L9/l9-repo-template",
        "receipt_schema": "l9.birth-receipt/v1",
        "receipt_digest": "sha256:" + "a" * 64,
        "root_commit": "b" * 40,
        "template_sha": "c" * 40,
        "template_version": "2.3.0",
        "org_policy_sha": "d" * 40,
        "birth_profile": "non_constellation_python",
        "born_at": "2026-12-22T00:00:00Z",
    },
}
ORG = {k: v for k, v in BIRTH.items() if k != "birth_provenance"} | {
    "organization_admission": {
        "basis": "organization_completeness",
        "decision_record": "ADR-040",
        "github_repository_id": 7,
        "observed_at": "2026-12-22T00:00:00Z",
    }
}


CHECK = {
    "type": "required_status_checks",
    "parameters": {"required_status_checks": [{"context": "Analyze (central Core)"}]},
}
NO_CHECK = {
    "type": "required_status_checks",
    "parameters": {"required_status_checks": []},
}
QUEUE = {"type": "merge_queue"}
HOSTED = {"id": 7, "full_name": "Quantum-L9/l9-fixture-node", "archived": False}
WORKFLOW = {"type": "workflows"}


def append(path: Path, text: str) -> None:
    path.write_text(path.read_text("utf-8") + text, "utf-8")


class Tree(unittest.TestCase):
    base_dir: tempfile.TemporaryDirectory[str]

    @classmethod
    def setUpClass(cls) -> None:
        cls.base_dir = tempfile.TemporaryDirectory()
        base = Path(cls.base_dir.name) / "base"
        for part in ("semantics", "docs/adr", "docs/semantic-foundation"):
            shutil.copytree(ROOT / part, base / part)
        (base / "scripts").mkdir()
        (base / "scripts/tool.py").write_text("pass\n")
        for args in (
            ["init", "-q", "-b", "main"],
            ["config", "user.name", "t"],
            ["config", "user.email", "t@example.invalid"],
            ["config", "commit.gpgsign", "false"],
        ):
            ra.git(base, *args)
        cls.commit(base)
        ra.git(base, "update-ref", "refs/remotes/origin/main", "HEAD")

    @classmethod
    def tearDownClass(cls) -> None:
        cls.base_dir.cleanup()

    @staticmethod
    def commit(root: Path) -> str:
        ra.git(root, "add", "--", ".")
        ra.git(root, "commit", "-q", "-m", "x")
        return ra.git(root, "rev-parse", "HEAD").decode().strip()

    def setUp(self) -> None:
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name) / "repo"
        shutil.copytree(Path(self.base_dir.name) / "base", self.root)

    def register(self, entry: dict[str, Any] = BIRTH) -> Path:
        """What the registration tool writes for *entry*; returns the release directory."""
        path = self.root / ra.REGISTRY
        if "birth_provenance" in entry:
            text, _ = birth.add_entry(path.read_text("utf-8"), entry)
            path.write_text(text, "utf-8")
            version, _ = birth.cut_release(self.root, entry)
        else:
            text, _ = org.add_entry(birth, path.read_text("utf-8"), entry)
            path.write_text(text, "utf-8")
            version, _ = org.cut_release(birth, self.root, entry)
        return self.root / ra.RELEASES / version

    def edit(self, rel: str, old: str, new: str) -> None:
        path = self.root / rel
        text = path.read_text("utf-8")
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1), "utf-8")


class Proof(Tree):
    def prove(self) -> dict[str, Any]:
        return ra.prove_registry_only(self.root, self.commit(self.root))

    def refused(self, why: str) -> None:
        with self.assertRaisesRegex(ra.Refused, why):
            self.prove()

    def test_a_generated_registration_is_proved(self) -> None:
        for entry in (BIRTH, ORG):
            with self.subTest(sorted(entry)[1]):
                self.setUp()
                release = self.register(entry)
                proof = self.prove()
                self.assertEqual(
                    (proof["entry"], proof["version"]), (entry, release.name)
                )
                self.assertFalse(proof["decided"])

    def test_anything_beyond_the_registration_is_refused(self) -> None:
        classes = "semantics/repository_classes.yaml"
        cases: dict[str, tuple[Callable[[Path], object], str]] = {
            "script": (
                lambda _: (self.root / "scripts/tool.py").write_text("evil\n"),
                "more or less",
            ),
            "new file": (
                lambda _: (self.root / "x.txt").write_text("x"),
                "more or less",
            ),
            "other ledger": (
                lambda _: append(self.root / classes, "# x\n"),
                "more or less",
            ),
            "older release": (
                lambda _: append(self.root / ra.RELEASES / "v3.62.0/README.md", "x"),
                "more or less",
            ),
            "extra release file": (
                lambda r: (r / "NOTES.md").write_text("x"),
                "more or less",
            ),
            "record dropped": (lambda r: (r / "README.md").unlink(), "more or less"),
            "record reworded": (
                lambda r: append(r / "README.md", "x"),
                "not what the registration",
            ),
            "hash changed": (
                lambda r: append(r / "HASHES.sha256", "x\n"),
                "not what the registration",
            ),
            "registry comment": (
                lambda _: append(self.root / ra.REGISTRY, "# x\n"),
                "not what the registration",
            ),
            "registry rule": (
                lambda _: self.edit(
                    ra.REGISTRY,
                    "every_entry_is_an_explicit_admission_decision: true",
                    "every_entry_is_an_explicit_admission_decision: false",
                ),
                "not what the registration",
            ),
            "existing entry": (
                lambda _: self.edit(
                    ra.REGISTRY, "lifecycle: current", "lifecycle: retired"
                ),
                "exactly one entry",
            ),
            "executable": (lambda r: (r / "README.md").chmod(0o755), "file mode"),
            "symlink": (
                lambda r: (
                    (r / "README.md").unlink(),
                    (r / "README.md").symlink_to("MANIFEST.md"),
                ),
                "file mode",
            ),
        }
        for label, (mutate, why) in cases.items():
            with self.subTest(label):
                self.setUp()
                mutate(self.register())
                self.refused(why)

    def test_an_entry_that_is_not_a_plain_registration_is_refused(self) -> None:
        for change in (
            {"lifecycle": "retired"},
            {"class_ref": "l9.repository-class/other@1"},
            {"id": "something-else"},
        ):
            with self.subTest(change):
                self.setUp()
                self.register({**BIRTH, **change})
                self.refused("not a registration")

    def test_two_entries_and_no_entry_are_refused(self) -> None:
        self.register()
        second = {
            **BIRTH,
            "id": "l9-two",
            "coordinate": {**BIRTH["coordinate"], "repository": "l9-two"},
        }
        self.register(second)
        self.refused("exactly one entry")
        self.setUp()
        (self.root / "scripts/tool.py").write_text("x\n")
        self.refused("exactly one entry")

    def test_evidence_landing_on_main_does_not_make_the_branch_stale(self) -> None:
        self.register()
        head = self.commit(self.root)
        ra.git(self.root, "checkout", "-q", "--detach", "origin/main")
        evidence = self.root / ra.RELEASES / "admission-evidence/v3.62.0.json"
        append(evidence, "\n")
        ra.git(
            self.root, "update-ref", "refs/remotes/origin/main", self.commit(self.root)
        )
        self.assertEqual(ra.prove_registry_only(self.root, head)["entry"], BIRTH)

    def test_a_stale_base_is_refused(self) -> None:
        self.register()
        head = self.commit(self.root)
        ra.git(self.root, "checkout", "-q", "--detach", "origin/main")
        append(self.root / "docs/adr/README.md", "x\n")
        ra.git(
            self.root, "update-ref", "refs/remotes/origin/main", self.commit(self.root)
        )
        with self.assertRaisesRegex(ra.Refused, "register again"):
            ra.prove_registry_only(self.root, head)


class Decide(Tree):
    """The runtime and the materializer are stubs; the suite's rehearsal used the real ones."""

    @staticmethod
    def packet(version: str, commit: str, pull: int = 5) -> str:
        """The packet the stub materializer writes for *pull* on *commit*."""
        return json.dumps(
            {
                "candidate_ref": {"version": version, "commit": commit},
                "candidate_digest": "sha256:" + "1" * 64,
                "authority_ref": {"kind": "pull_request", "id": pull},
            }
        )

    def prepare(self, **case: Any) -> tuple[Any, Any]:
        """The branch, the stubs in place of the skill, and the two GitHub readers."""
        release = self.register(case.get("entry", BIRTH))
        if case.get("packet_with_registration"):
            (release / ra.PACKET).write_text(self.packet(release.name, "0" * 40))
        head = self.commit(self.root)
        self.version, self.head = release.name, head
        if "packet" in case:
            text = case["packet"](self.packet(release.name, head))
            (release / ra.PACKET).write_text(text)
            head = self.commit(self.root)
        self.tip = head
        self.calls: list[Any] = []
        pull = {
            "number": 5,
            "state": "open",
            "base": {"ref": "main"},
            "head": {
                "sha": head,
                "ref": "birth-registry/x",
                "repo": {"full_name": ra.REPOSITORY},
            },
        }
        for key in ("state", "base"):
            pull[key] = case.get(key, pull[key])
        pull["head"] |= case.get("head", {})
        rt = types.SimpleNamespace(
            admitted_predecessor=lambda *a, **k: ("v3.62.0", "e" * 40, "f" * 40),
            pending_between=lambda *a, **k: case.get("held", []),
        )

        def materialize(
            checkout: Path, version: str, commit: str, *, pull: int, **_: Any
        ) -> dict[str, Any]:
            if case.get("not_admissible"):
                return {"status": "REFUSED", "reasons": ["not admissible"]}
            path = checkout / ra.RELEASES / version / ra.PACKET
            path.write_text(self.packet(version, commit, pull))
            return {"status": "MATERIALIZED"}

        def api(method: str, path: str, body: Any = None) -> Any:
            self.calls.append((method, path))
            if path.startswith("rules/branches/main"):
                return case.get("rules", [CHECK, QUEUE, WORKFLOW])
            if path.startswith("/repos/"):
                self.assertEqual(path, "/repos/Quantum-L9/l9-fixture-node")
                if case.get("hosted", "") is None:
                    raise ra.Refused("GitHub GET: Not Found (HTTP 404)")
                return HOSTED | case.get("hosted", {})
            if path.startswith("pulls?"):
                self.assertIn("head=Quantum-L9%3Abirth-registry%2Fx", path)
                return case.get("open", [pull])
            return pull

        modules = {
            "admission_runtime": rt,
            "materialize_packet": types.SimpleNamespace(materialize=materialize),
        }
        original, ra._skill = ra._skill, modules.__getitem__
        self.addCleanup(setattr, ra, "_skill", original)
        # Nothing is read of a comment or its author: the reader has neither.
        return types.SimpleNamespace(), api

    def run_decide(self, **case: Any) -> dict[str, Any]:
        github, api = self.prepare(**case)
        return ra.decide(self.root, 5, github, api)

    def test_a_registration_plans_its_own_packet_and_writes_nothing(self) -> None:
        plan = self.run_decide()
        self.assertEqual((plan["status"], plan["head"]), ("planned", self.head))
        self.assertEqual(plan["path"], f"{ra.RELEASES}/{self.version}/{ra.PACKET}")
        self.assertEqual(plan["content"], self.packet(self.version, self.head))
        self.assertEqual(
            plan["message"],
            f"feat(admission): {self.version} decision packet for pull request #5",
        )
        self.assertEqual({method for method, _ in self.calls}, {"GET"})
        self.assertEqual(ra.git(self.root, "status", "--porcelain"), b"")

    def test_refusals(self) -> None:
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "earlier release undecided": (
                {"held": [("v3.62.1", "missing_packet")]},
                "waits for undecided",
            ),
            "the materializer refuses": ({"not_admissible": True}, "not admissible"),
            "fork": (
                {"head": {"repo": {"full_name": "someone/.github"}}},
                "another repository",
            ),
            "deleted fork": ({"head": {"repo": None}}, "another repository"),
            "odd branch": (
                {"head": {"ref": "birth-registry/../main"}},
                "not a registration branch",
            ),
            "closed": ({"state": "closed"}, "not an open pull request"),
            "other base": ({"base": {"ref": "dev"}}, "not an open pull request"),
            "repository missing or private": (
                {"hosted": None},
                "repository_unreadable: Quantum-L9/l9-fixture-node .* private to this",
            ),
            "another id": (
                {"entry": ORG, "hosted": {"id": 8}},
                "repository_mismatch: .*id 7.*id 8",
            ),
            "renamed": (
                {"hosted": {"full_name": "Quantum-L9/l9-Fixture-Node"}},
                "repository_mismatch",
            ),
            "archived": ({"hosted": {"archived": True}}, "repository_archived"),
            "archived not said": (
                {"hosted": {"archived": None}},
                "repository_archived",
            ),
            "no required check, queue on": (
                {"rules": [NO_CHECK, QUEUE]},
                "no status check is required; the merge queue is on",
            ),
            "queue without the workflow": (
                {"rules": [CHECK, QUEUE]},
                "no `workflows` rule",
            ),
            "no queue": ({"rules": [CHECK, WORKFLOW]}, "there is no merge queue"),
        }
        for label, (case, why) in cases.items():
            with self.subTest(label):
                self.setUp()
                with self.assertRaisesRegex(ra.Refused, why):
                    self.run_decide(**case)

    def test_a_recorded_id_is_compared_and_a_birth_records_none(self) -> None:
        for case in ({"entry": ORG}, {"hosted": {"id": 8}}):
            with self.subTest(case):
                self.setUp()
                self.assertEqual(self.run_decide(**case)["status"], "planned")

    def test_a_packet_already_there_does_not_read_the_repository_again(self) -> None:
        # The check on the pull request holds no token that reads a private repository.
        plan = self.run_decide(packet=str, hosted=None)
        self.assertEqual(plan["status"], "present")

    def test_the_exact_packet_already_there_is_a_no_op(self) -> None:
        plan = self.run_decide(packet=str)
        self.assertEqual(plan, {"status": "present", "version": self.version})

    def test_a_packet_already_there_is_judged_like_a_new_one(self) -> None:
        differs = "is not the one for #5"
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "another pull request": (
                {"packet": lambda text: text.replace('"id": 5', '"id": 99')},
                differs,
            ),
            "an owner comment": (
                {"packet": lambda t: t.replace("pull_request", "issue_comment")},
                differs,
            ),
            "another digest": (
                {"packet": lambda text: text.replace("1" * 64, "2" * 64)},
                differs,
            ),
            "one more byte": ({"packet": lambda text: text + "\n"}, differs),
            "the materializer refuses": (
                {"packet": str, "not_admissible": True},
                "not admissible",
            ),
            "in the registration's commit": (
                {"packet_with_registration": True},
                "exactly one entry",
            ),
            "changed in a second commit": (
                {
                    "packet_with_registration": True,
                    "packet": str,
                },
                "one commit of its own",
            ),
        }
        for label, (case, why) in cases.items():
            with self.subTest(label):
                self.setUp()
                with self.assertRaisesRegex(ra.Refused, why):
                    self.run_decide(**case)

    def test_only_a_queue_that_runs_the_required_checks_proves_a_merge(self) -> None:
        ra.require_merge_evidence(lambda *_: [NO_CHECK, CHECK, QUEUE, WORKFLOW])
        for rules in ([NO_CHECK, QUEUE], [CHECK, QUEUE], [CHECK, WORKFLOW], [CHECK]):
            with (
                self.subTest([rule["type"] for rule in rules]),
                self.assertRaisesRegex(ra.Refused, "cannot prove a merge"),
            ):
                ra.require_merge_evidence(lambda *_, rules=rules: rules)

    def test_the_branch_names_its_one_open_pull_request(self) -> None:
        def pull(found: list[Any], branch: str = "org-registry/x") -> int | None:
            return ra.pull_of(branch, lambda *_: found)

        self.assertEqual(pull([{"number": 5}]), 5)
        self.assertIsNone(pull([]))
        with self.assertRaisesRegex(ra.Refused, "more than one"):
            pull([{"number": 5}, {"number": 6}])
        for branch in (
            "main",
            "birth-registry/",
            "birth-registry/a b",
            "x/org-registry/a",
        ):
            with self.subTest(branch), self.assertRaisesRegex(ra.Refused, "not a reg"):
                pull([{"number": 5}], branch)

    def run_main(self, *argv: str, **case: Any) -> tuple[int, str]:
        """The command itself, and what it wrote to the step's outputs."""
        github, api = self.prepare(**case)
        ra._skill("admission_runtime").default_github = lambda _: github
        output = self.root.parent / "output"
        output.write_text("")
        quiet = io.StringIO()
        load = ra._load

        def tool(name: str, path: Path) -> Any:
            return load(name, ROOT / path.relative_to(self.root))

        with (
            mock.patch.object(ra, "ROOT", self.root),
            mock.patch.object(ra, "_load", tool),
            mock.patch.object(ra, "gh_api", api),
            mock.patch.dict(os.environ, {"GITHUB_OUTPUT": str(output)}),
            contextlib.redirect_stdout(quiet),
            contextlib.redirect_stderr(quiet),
        ):
            return ra.main([a.replace("HEAD", self.tip) for a in argv]), (
                output.read_text()
            )

    def test_only_a_new_decision_writes_a_plan(self) -> None:
        elsewhere = {"head": {"ref": "agent/x"}}
        cases: dict[str, tuple[dict[str, Any], int, bool]] = {
            "decision": ({}, 0, True),
            "another pull request": (elsewhere, 0, False),
            "another pull request, closed": (
                {**elsewhere, "state": "closed"},
                0,
                False,
            ),
            "already recorded": ({"packet": str}, 0, False),
            "refused": ({"not_admissible": True}, 1, False),
        }
        for label, (case, code, planned) in cases.items():
            with self.subTest(label):
                self.setUp()
                plan = self.root.parent / "plan.json"
                argv = (
                    "decide",
                    "--pull",
                    "5",
                    "--branch",
                    "birth-registry/x",
                    "--out",
                )
                got = self.run_main(*argv, str(plan), **case)
                self.assertEqual(got, (code, "planned=true\n" if planned else ""))
                self.assertEqual(plan.exists(), planned)

    def test_without_a_number_the_branch_is_looked_up(self) -> None:
        for label, case, expected in (
            ("open", {}, (0, "planned=true\n")),
            ("closed since", {"open": []}, (0, "")),
        ):
            with self.subTest(label):
                self.setUp()
                plan = str(self.root.parent / "plan.json")
                argv = ("decide", "--branch", "birth-registry/x", "--out", plan)
                self.assertEqual(self.run_main(*argv, **case), expected)

    def test_check_passes_only_with_the_decision(self) -> None:
        argv = ("check", "--pull", "5", "--head", "HEAD")
        cases: dict[str, tuple[dict[str, Any], int]] = {
            "undecided": ({}, 1),
            "decided": ({"packet": str}, 0),
            "forged": ({"packet": lambda text: text + " "}, 1),
            "moved on": ({"packet": str, "head": {"sha": "7" * 40}}, 1),
        }
        for label, (case, code) in cases.items():
            with self.subTest(label):
                self.setUp()
                self.assertEqual(self.run_main(*argv, **case)[0], code)

    def test_an_undecided_pull_request_names_the_missing_decision(self) -> None:
        github, api = self.prepare()
        with self.assertRaisesRegex(ra.Refused, "has no decision packet yet"):
            ra.check(self.root, 5, self.head, github, api)


class Record(unittest.TestCase):
    PLAN: ClassVar[dict[str, str]] = {
        "status": "planned",
        "version": "v3.62.3",
        "branch": "birth-registry/x",
        "head": "a" * 40,
        "base_tree": "b" * 40,
        "path": f"{ra.RELEASES}/v3.62.3/{ra.PACKET}",
        "content": "{}",
        "message": "m",
    }

    def run_record(self, **change: Any) -> list[Any]:
        calls: list[Any] = []

        def api(method: str, path: str, body: Any) -> Any:
            calls.append((method, path, body))
            return {"sha": "9" * 40}

        ra.record({**self.PLAN, **change}, api)
        return calls

    def test_one_file_on_the_judged_head_without_force(self) -> None:
        tree, commit, ref = self.run_record()
        self.assertEqual([t["path"] for t in tree[2]["tree"]], [self.PLAN["path"]])
        self.assertEqual(commit[2]["parents"], [self.PLAN["head"]])
        self.assertEqual(ref[:2], ("PATCH", "git/refs/heads/birth-registry/x"))
        self.assertIs(ref[2]["force"], False)

    def test_a_plan_for_anything_else_is_refused(self) -> None:
        for change in (
            {"branch": "main"},
            {"path": "ops/x.py"},
            {"path": f"{ra.RELEASES}/v3.62.3/../../../ops/{ra.PACKET}"},
        ):
            with self.subTest(change), self.assertRaises(ra.Refused):
                self.run_record(**change)

    def test_a_present_packet_sends_nothing(self) -> None:
        self.assertEqual(self.run_record(status="present"), [])


class Workflows(unittest.TestCase):
    """The trust boundary of the two workflows, read as text."""

    @staticmethod
    def load(name: str) -> tuple[str, dict[Any, Any]]:
        text = (ROOT / ".github/workflows" / name).read_text("utf-8")
        return text, yaml.safe_load(text)

    def test_the_pull_request_workflow_holds_no_credential(self) -> None:
        text, doc = self.load("registry-decision.yml")
        self.assertEqual(list(doc[True]), ["pull_request"])
        self.assertNotIn("secrets.", text)
        self.assertEqual(list(doc["jobs"]), ["decision"])
        self.assertNotIn("environment", doc["jobs"]["decision"])

    def test_steps_after_the_judgement_run_only_for_a_plan(self) -> None:
        _, doc = self.load("registry-admission.yml")
        steps = doc["jobs"]["decide"]["steps"]
        judged = [step.get("id") for step in steps].index("judge")
        self.assertEqual(len(steps) - judged, 4)
        for step in steps[judged + 1 :]:
            self.assertEqual(step["if"], "steps.judge.outputs.planned == 'true'")

    def test_the_writing_workflow_follows_the_decision_run_and_nothing_else(
        self,
    ) -> None:
        # workflow_run runs the default branch's copy: a pull request cannot change it.
        text, doc = self.load("registry-admission.yml")
        _, decision = self.load("registry-decision.yml")
        self.assertEqual(
            doc[True],
            {"workflow_run": {"workflows": [decision["name"]], "types": ["completed"]}},
        )
        self.assertNotIn("GH_TOKEN: ${{ secrets.", text)
        condition = doc["jobs"]["decide"]["if"]
        for needed in (
            "github.event.workflow_run.event == 'pull_request' &&",
            "github.event.workflow_run.head_repository.full_name == github.repository &&",
            "startsWith(github.event.workflow_run.head_branch, 'birth-registry/')",
            "startsWith(github.event.workflow_run.head_branch, 'org-registry/')",
        ):
            self.assertIn(needed, condition)
        # Nothing the run left behind is read, and no checkout or run names the event's ref.
        self.assertNotIn("download-artifact", text)
        for step in doc["jobs"]["decide"]["steps"]:
            self.assertNotIn("workflow_run", str(step.get("with", "")))

    def test_both_run_main_with_read_only_defaults_and_no_interpolation(self) -> None:
        for name in ("registry-decision.yml", "registry-admission.yml"):
            _, doc = self.load(name)
            self.assertEqual(set(doc["permissions"].values()), {"read"})
            for job in doc["jobs"].values():
                self.assertNotIn("permissions", job)
                for step in job["steps"]:
                    self.assertNotIn("${{", step.get("run", ""), step.get("name"))
                    if step.get("uses", "").startswith("actions/checkout@"):
                        ref = "${{ github.event.repository.default_branch }}"
                        self.assertEqual(step["with"]["ref"], ref)
                        self.assertIs(step["with"]["persist-credentials"], False)


if __name__ == "__main__":
    unittest.main()
