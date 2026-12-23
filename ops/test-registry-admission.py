#!/usr/bin/env python3
"""Suite for ops/registry-admission.py. A temporary copy of this tree; no network."""

from __future__ import annotations

import importlib.util
import json
import shutil
import sys
import tempfile
import types
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar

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

    LINE = "ADMIT-SUBJECT the exact line"

    def run_decide(self, **case: Any) -> dict[str, Any]:
        release = self.register()
        if "packet" in case:
            (release / ra.PACKET).write_text(json.dumps(case["packet"]))
        head = self.commit(self.root)
        self.version, self.head = release.name, head
        self.calls: list[Any] = []
        pull = {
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
        run = {
            "name": ra.LINE_CHECK,
            "app": {"id": ra.ACTIONS_APP_ID},
            "conclusion": "success",
            "completed_at": "2026-12-23T09:00:00Z",
        } | case.get("run", {})
        comment = {
            "body": self.LINE,
            "created_at": "2026-12-23T10:00:00Z",
            "updated_at": "2026-12-23T10:00:00Z",
        } | case.get("comment", {})
        rt = types.SimpleNamespace(
            admitted_predecessor=lambda *a, **k: ("v3.62.0", "e" * 40, "f" * 40),
            pending_between=lambda *a, **k: case.get("held", []),
            derive_subject=lambda *a, **k: types.SimpleNamespace(
                refusal=None, digest="sha256:" + "1" * 64
            ),
            semantics_tree=lambda *a: "2" * 40,
            owner_line=lambda *a: self.LINE,
        )

        def materialize(
            checkout: Path, version: str, commit: str, comment: int, **_: Any
        ) -> dict[str, Any]:
            if case.get("not_owner"):
                return {"status": "REFUSED", "reasons": ["not the owner"]}
            packet = {"candidate_ref": {"version": version, "commit": commit}}
            path = checkout / ra.RELEASES / version / ra.PACKET
            path.write_text(json.dumps(packet))
            return {"status": "MATERIALIZED"}

        def api(method: str, path: str, body: Any = None) -> Any:
            self.calls.append((method, path))
            return {"check_runs": [run]} if "check-runs" in path else pull

        modules = {
            "admission_runtime": rt,
            "materialize_packet": types.SimpleNamespace(materialize=materialize),
        }
        original, ra._skill = ra._skill, modules.__getitem__
        self.addCleanup(setattr, ra, "_skill", original)
        on = case.get("comment_on", 5)
        github = types.SimpleNamespace(comment=lambda _: (on, comment))
        return ra.decide(self.root, 5, 11, github, api)

    def test_a_valid_comment_plans_one_packet_and_writes_nothing(self) -> None:
        plan = self.run_decide()
        self.assertEqual((plan["status"], plan["head"]), ("planned", self.head))
        self.assertEqual(plan["path"], f"{ra.RELEASES}/{self.version}/{ra.PACKET}")
        self.assertEqual({method for method, _ in self.calls}, {"GET"})
        self.assertEqual(ra.git(self.root, "status", "--porcelain"), b"")

    def test_refusals(self) -> None:
        late = {"completed_at": "2026-12-23T10:00:01Z"}
        cases: dict[str, tuple[dict[str, Any], str]] = {
            "earlier release undecided": (
                {"held": [("v3.62.1", "missing_packet")]},
                "waits for undecided",
            ),
            "not the owner": ({"not_owner": True}, "not the owner"),
            "comment on another pull": ({"comment_on": 6}, "is not on #5"),
            "edited comment": (
                {"comment": {"updated_at": "2026-12-23T10:00:05Z"}},
                "was edited",
            ),
            "line with more text": (
                {"comment": {"body": self.LINE + "\nnot really"}},
                "not exactly the line",
            ),
            "line for another head": (
                {"comment": {"body": "ADMIT-SUBJECT other"}},
                "not exactly the line",
            ),
            "push after the comment": ({"run": late}, "was not shown for head"),
            "line check failed": (
                {"run": {"conclusion": "failure"}},
                "was not shown for head",
            ),
            "line check by another app": (
                {"run": {"app": {"id": 1}}},
                "was not shown for head",
            ),
            "fork": (
                {"head": {"repo": {"full_name": "someone/.github"}}},
                "another repository",
            ),
            "deleted fork": ({"head": {"repo": None}}, "another repository"),
            "other branch": ({"head": {"ref": "agent/x"}}, "not a registration branch"),
            "odd branch": (
                {"head": {"ref": "birth-registry/../main"}},
                "not a registration branch",
            ),
            "closed": ({"state": "closed"}, "not an open pull request"),
            "other base": ({"base": {"ref": "dev"}}, "not an open pull request"),
            "forged packet": (
                {"packet": {"authority_ref": {"id": 99}}},
                "another record",
            ),
        }
        for label, (case, why) in cases.items():
            with self.subTest(label):
                self.setUp()
                with self.assertRaisesRegex(ra.Refused, why):
                    self.run_decide(**case)

    def test_the_same_comment_twice_is_a_no_op(self) -> None:
        plan = self.run_decide(packet={"authority_ref": {"id": 11}})
        self.assertEqual(plan, {"status": "present", "version": self.version})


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
        text, doc = self.load("registry-owner-line.yml")
        self.assertEqual(list(doc[True]), ["pull_request"])
        self.assertNotIn("secrets.", text)
        self.assertNotIn("environment", doc["jobs"]["owner-line"])
        self.assertEqual(doc["jobs"]["owner-line"]["name"], ra.LINE_CHECK)

    def test_the_comment_workflow_cannot_be_changed_by_a_pull_request(self) -> None:
        text, doc = self.load("registry-admission.yml")
        self.assertEqual(doc[True], {"issue_comment": {"types": ["created"]}})
        self.assertNotIn("GH_TOKEN: ${{ secrets.", text)

    def test_both_run_main_with_read_only_defaults_and_no_interpolation(self) -> None:
        for name in ("registry-owner-line.yml", "registry-admission.yml"):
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
