"""Captured admission evidence reaches main through one pull request per release.

Delivery is the step that was missing: the capture was uploaded and a person had to notice.
These cases hold the properties that make it safe to run unattended: it is idempotent, it
resumes after an interruption, it never overwrites recorded evidence, and it queues a pull
request only while that pull request adds the one envelope and nothing else.
"""

from __future__ import annotations

import base64
import hashlib
import importlib
import json
import re
from typing import Any

from .test_admission_runtime import _Case, _commit, _git, _subject_commit, runtime
from .test_verify_released import _envelope, _full_bodies


def delivery() -> Any:
    return importlib.import_module("deliver_evidence")


REPO_API = "repos/Quantum-L9/.github"
PATH = "docs/semantic-foundation/admission-evidence/v9.0.0.json"
BRANCH = "admission-evidence/v9.0.0"


class _GitHub:
    """An in-memory GitHub holding refs, branch contents, pull requests and the queue."""

    def __init__(self) -> None:
        self.refs = {"main": "a" * 40}
        self.contents: dict[tuple[str, str], bytes] = {}
        self.pulls: list[dict[str, Any]] = []
        self.extra_files: list[dict[str, str]] = []
        self.queued: list[tuple[int, str]] = []
        self.writes: list[tuple[str, str]] = []
        self.fail_on: str | None = None

    def get(self, path: str) -> Any:
        rest = path[len(REPO_API) + 1 :]
        if rest.startswith("git/ref/heads/"):
            sha = self.refs.get(rest[len("git/ref/heads/") :])
            return None if sha is None else {"object": {"sha": sha}}
        if rest.startswith("contents/"):
            name, _, ref = rest[len("contents/") :].partition("?ref=")
            held = self.contents.get((ref, name))
            return (
                None if held is None else {"content": base64.b64encode(held).decode()}
            )
        if rest.startswith("pulls?"):
            return [p for p in self.pulls if f":{p['head']['ref']}&" in rest]
        if rest.endswith("/files?per_page=100"):
            number = int(rest.split("/")[1])
            pull = next(p for p in self.pulls if p["number"] == number)
            branch = pull["head"]["ref"]
            return [
                {"filename": name, "status": "added"}
                for (ref, name) in self.contents
                if ref == branch
            ] + self.extra_files
        raise AssertionError(f"unexpected read: {path}")

    def send(self, method: str, path: str, body: dict[str, Any]) -> Any:
        rest = path[len(REPO_API) + 1 :]
        if self.fail_on is not None and rest.startswith(self.fail_on):
            self.fail_on = None
            raise delivery().DeliveryError(f"{method} {rest}: HTTP 502")
        self.writes.append((method, rest))
        if rest == "git/refs":
            self.refs[body["ref"].removeprefix("refs/heads/")] = body["sha"]
            return {}
        if rest.startswith("contents/"):
            self.contents[(body["branch"], rest[len("contents/") :])] = (
                base64.b64decode(body["content"])
            )
            return {}
        if rest == "pulls":
            pull = {
                "number": 500 + len(self.pulls),
                "head": {"ref": body["head"], "sha": "b" * 40},
                "body": body["body"],
            }
            self.pulls.append(pull)
            return pull
        raise AssertionError(f"unexpected write: {method} {path}")

    def enqueue(self, number: int, head_sha: str) -> None:
        if (number, head_sha) not in self.queued:
            self.queued.append((number, head_sha))


class Deliver(_Case):
    def setUp(self) -> None:
        super().setUp()
        _subject_commit(self.root)
        self.captured = self.root.parent / f"{self.root.name}-captured"
        self.captured.mkdir()
        self.addCleanup(lambda: __import__("shutil").rmtree(self.captured, True))
        self.raw = (
            json.dumps(_envelope(runtime(), _full_bodies()), indent=1, sort_keys=True)
            + "\n"
        ).encode()
        (self.captured / "v9.0.0.json").write_bytes(self.raw)
        self.github = _GitHub()

    def _deliver(self, **kwargs: Any) -> dict[str, Any]:
        return delivery().deliver(
            self.root, self.captured, main_ref="HEAD", transport=self.github, **kwargs
        )

    def _only(self, report: dict[str, Any]) -> dict[str, Any]:
        self.assertEqual(len(report["deliveries"]), 1, report)
        return report["deliveries"][0]

    def test_captured_evidence_is_queued_through_one_pull_request(self) -> None:
        report = self._deliver()
        result = self._only(report)
        self.assertEqual((report["status"], result["status"]), ("complete", "QUEUED"))
        self.assertEqual(self.github.contents, {(BRANCH, PATH): self.raw})
        self.assertEqual(len(self.github.pulls), 1)
        self.assertEqual(self.github.queued, [(500, "b" * 40)])

    def test_the_pull_request_text_meets_the_pr_gates(self) -> None:
        # The rules of .github/workflows/pr-gates.yml: #490, #496, #497 and #501 failed all three.
        self._deliver()
        body = self.github.pulls[0]["body"]
        sections = dict(re.findall(r"^## (\w+)\n(.*?)(?=^## |\Z)", body, re.M | re.S))
        self.assertEqual(list(sections), ["Problem", "Risk", "Evidence"])
        self.assertGreaterEqual(len(sections["Problem"].strip()), 30)
        self.assertEqual(len(re.findall(r"^- \[x\]", sections["Risk"], re.M)), 1)
        self.assertRegex(sections["Evidence"], r"(?s)```.*```")
        self.assertIn(hashlib.sha256(self.raw).hexdigest(), sections["Evidence"])

    def test_a_second_run_creates_nothing_new(self) -> None:
        self._deliver()
        writes = list(self.github.writes)
        result = self._only(self._deliver())
        self.assertEqual(result["status"], "QUEUED")
        self.assertEqual(self.github.writes, writes)
        self.assertEqual(len(self.github.pulls), 1)
        self.assertEqual(len(self.github.queued), 1)

    def test_an_interrupted_run_is_incomplete_and_resumes(self) -> None:
        for step in ("contents/", "pulls"):
            with self.subTest(interrupted_at=step):
                self.github = _GitHub()
                self.github.fail_on = step
                report = self._deliver()
                self.assertEqual(report["status"], "incomplete", report)
                self.assertEqual(self._only(report)["status"], "INCOMPLETE")
                self.assertEqual(self.github.queued, [])
                self.assertEqual(self._only(self._deliver())["status"], "QUEUED")
                self.assertEqual(len(self.github.pulls), 1)
                self.assertEqual(
                    [w for w in self.github.writes if w[1] == "git/refs"],
                    [("POST", "git/refs")],
                )

    def test_evidence_main_already_carries_is_delivered_with_no_write(self) -> None:
        target = self.root / PATH
        target.parent.mkdir(parents=True)
        target.write_bytes(self.raw)
        _commit(self.root, "evidence", parent=_git(self.root, "rev-parse", "HEAD"))
        report = self._deliver()
        self.assertEqual(self._only(report)["status"], "DELIVERED")
        self.assertEqual((self.github.writes, self.github.pulls), ([], []))

    def test_different_evidence_on_main_is_never_overwritten(self) -> None:
        target = self.root / PATH
        target.parent.mkdir(parents=True)
        target.write_bytes(self.raw + b"\n")
        _commit(self.root, "evidence", parent=_git(self.root, "rev-parse", "HEAD"))
        report = self._deliver()
        self.assertEqual(
            (report["status"], self._only(report)["status"]), ("refused", "REFUSED")
        )
        self.assertEqual(self.github.writes, [])

    def test_different_evidence_on_the_branch_is_never_overwritten(self) -> None:
        self.github.refs[BRANCH] = "c" * 40
        self.github.contents[(BRANCH, PATH)] = b"{}"
        report = self._deliver()
        self.assertEqual(self._only(report)["status"], "REFUSED")
        self.assertEqual((self.github.writes, self.github.queued), ([], []))

    def test_a_pull_request_changing_anything_else_is_not_queued(self) -> None:
        self.github.extra_files = [
            {"filename": "semantics/x.yaml", "status": "modified"}
        ]
        report = self._deliver()
        self.assertEqual(self._only(report)["status"], "REFUSED")
        self.assertEqual(self.github.queued, [])

    def test_malformed_or_tampered_evidence_is_refused_before_any_write(self) -> None:
        doc = json.loads(self.raw)
        record = next(iter(doc["records"].values()))
        record["sha256"] = "0" * 64
        for raw in (b"{", json.dumps(doc).encode()):
            with self.subTest(raw=raw[:8]):
                (self.captured / "v9.0.0.json").write_bytes(raw)
                report = self._deliver()
                self.assertEqual(self._only(report)["status"], "REFUSED")
                self.assertEqual(self.github.writes, [])

    def test_a_file_that_is_not_a_packet_release_is_refused(self) -> None:
        (self.captured / "v9.0.0.json").rename(self.captured / "v3.0.0.json")
        report = self._deliver()
        self.assertEqual(self._only(report)["status"], "REFUSED")
        self.assertEqual(self.github.writes, [])

    def test_dry_run_plans_and_writes_nothing(self) -> None:
        report = self._deliver(dry_run=True)
        self.assertEqual(
            (report["status"], self._only(report)["status"]), ("complete", "PLANNED")
        )
        self.assertEqual((self.github.writes, self.github.queued), ([], []))

    def test_nothing_captured_is_complete(self) -> None:
        (self.captured / "v9.0.0.json").unlink()
        report = self._deliver()
        self.assertEqual((report["status"], report["deliveries"]), ("complete", []))


class Guard(_Case):
    """An evidence branch adds its release's envelope and changes nothing else."""

    def setUp(self) -> None:
        super().setUp()
        self.base = _subject_commit(self.root)

    def _add(self, path: str, text: str = "{}") -> None:
        target = self.root / path
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(text, encoding="utf-8")

    def _guard(self, branch: str = BRANCH) -> dict[str, Any]:
        _commit(self.root, "change", parent=self.base)
        return delivery().guard(self.root, self.base, branch)

    def test_exactly_the_envelope_passes(self) -> None:
        self._add(PATH)
        self.assertEqual(self._guard()["status"], "pass")

    def test_any_other_change_fails(self) -> None:
        self._add(PATH)
        self._add("semantics/subject.yaml", "fixture: changed\n")
        self.assertEqual(self._guard()["status"], "fail")

    def test_another_releases_envelope_fails(self) -> None:
        self._add(PATH.replace("v9.0.0", "v9.0.1"))
        self.assertEqual(self._guard()["status"], "fail")

    def test_no_envelope_fails(self) -> None:
        self._add("docs/note.md")
        self.assertEqual(self._guard()["status"], "fail")

    def test_a_branch_that_is_not_an_evidence_branch_is_not_judged(self) -> None:
        self._add("semantics/subject.yaml", "fixture: changed\n")
        self.assertEqual(self._guard("feature/x")["status"], "not_applicable")


from _invocation import load_tests  # noqa: F401  one invocation per test
