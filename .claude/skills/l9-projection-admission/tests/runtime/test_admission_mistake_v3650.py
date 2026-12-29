"""The v3.65.0 mistake, kept as a permanent regression on this repository's own history.

The owner's decision for v3.65.0 was written on #474 after it had merged. #481 landed a packet
naming it, which could never take effect; #483 let it be replaced once, and #488 did. Every
revision here is the real one, and every GitHub record is the one v3.65.0's committed evidence
holds, so nothing is read from the network.
"""

from __future__ import annotations

import base64
import importlib
import json
import subprocess
import tempfile
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

from .test_admission_runtime import REPO, _git, runtime

BEFORE_481 = "bd636be87845956fd115e25d4a214c82b2db5e97"  # main, no packet
HEAD_481 = "96a187e77664dd77d40efaf40c876ecbb0bc2ba0"  # the packet #481 brought in
MERGE_481 = "3cc49a58fac5209555cee72440d952863fa7ffd8"
BEFORE_488 = "a0346902c9b1b184fdede5ea335c259c39c33324"
HEAD_488 = "80523c65673c8e8d04ee562c22b5cc2b15722ad4"
EVIDENCE_MERGE = "2994f5fe4fc2830d83022b7037fc869967f5b69c"  # main after #490
RELEASE = "v3.65.0"


def gate() -> Any:
    return importlib.import_module("packet_gate")


def _records() -> dict[str, bytes]:
    """Every GitHub body the committed admission evidence holds, at one revision of main."""
    rt = runtime()
    bodies: dict[str, bytes] = {}
    for version in rt._versions_at(REPO, EVIDENCE_MERGE):
        raw = rt._envelope_raw(
            REPO, f"{rt.EVIDENCE_DIR}/{version}.json", EVIDENCE_MERGE
        )
        if raw is not None:
            for path, record in json.loads(raw)["records"].items():
                bodies[path] = base64.b64decode(record["body_base64"])
    return bodies


class _History(unittest.TestCase):
    """A clone of the real history, checked out where a case needs it; no network."""

    @classmethod
    def setUpClass(cls) -> None:
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        cls.root = Path(holder.name) / "r"
        subprocess.run(
            ["git", "clone", "-q", "--shared", "--no-checkout", str(REPO), cls.root],
            check=True,
            capture_output=True,
        )
        cls.records = _records()
        # What was read of a past revision is read once per class.
        cls.enterClassContext(
            importlib.import_module("check_admission_closure").reuse_scope()
        )

    def setUp(self) -> None:
        records, rt = self.records, runtime()

        def recorded(_: Any, path: str) -> bytes:
            if path not in records:
                raise rt.EvidenceUnavailable(rt.EVIDENCE_UNAVAILABLE, f"offline {path}")
            return records[path]

        for owner, name, value in (
            (rt.RestGitHub, "_fetch", recorded),
            (gate().PublicGitHub, "_fetch", recorded),
            (rt, "MAIN_REF", EVIDENCE_MERGE),  # judge() moves it; put back after a case
        ):
            patcher = mock.patch.object(owner, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)

    def _judge(self, base: str, head: str, number: int) -> list[dict[str, Any]]:
        _git(self.root, "checkout", "-q", "--detach", head)
        return gate().judge(self.root, base, number)

    def _commit(self, base: str, files: dict[str, str | None]) -> str:
        _git(self.root, "checkout", "-q", "--detach", base)
        for path, text in files.items():
            if text is None:
                _git(self.root, "rm", "-q", "--", path)
            else:
                (self.root / path).write_text(text, encoding="utf-8")
                _git(self.root, "add", "--", path)
        _git(self.root, "commit", "-q", "--no-gpg-sign", "-m", "change")
        return _git(self.root, "rev-parse", "HEAD")

    def _show(self, revision: str, path: str) -> str:
        return _git(self.root, "show", f"{revision}:{path}") + "\n"


class TheMistakeOfV3650(_History):
    def _refused(self, rows: list[dict[str, Any]], why: str) -> None:
        self.assertEqual([r["status"] for r in rows], ["REFUSED"], rows)
        self.assertIn(why, " ".join(rows[0]["reasons"]))

    def test_481_is_refused_before_it_merges(self) -> None:
        self._refused(self._judge(BEFORE_481, HEAD_481, 481), "is on #474")

    def test_what_481_landed_admitted_nothing(self) -> None:
        rt = runtime()
        (packet,) = rt._packet_texts(self.root, RELEASE, MERGE_481)
        github = rt.RestGitHub()
        self.assertTrue(rt.never_took_effect(self.root, RELEASE, packet, github))
        landed = rt.landed_packet_commits(self.root, RELEASE, MERGE_481)
        self.assertEqual(landed, [MERGE_481])
        problems = rt.replacement_problems(self.root, RELEASE, landed, github)
        self.assertEqual(problems, [])

    def test_488_replaces_it_and_takes_effect(self) -> None:
        rt = runtime()
        rows = self._judge(BEFORE_488, HEAD_488, 488)
        self.assertEqual([r["status"] for r in rows], ["PASS"], rows)
        rt.MAIN_REF = EVIDENCE_MERGE  # main moved on
        verdict = rt.evaluate_release(
            self.root,
            RELEASE,
            github=rt.RestGitHub(),
            main_ref=EVIDENCE_MERGE,
            ref=EVIDENCE_MERGE,
        )
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)

    def test_a_digest_the_owner_did_not_derive_is_refused(self) -> None:
        # A decision whose record and packet agree on a subject the release does not have.
        path = "docs/semantic-foundation/v3.65.0/admission-decision.json"
        record = "repos/Quantum-L9/.github/issues/comments/8194249877"
        body = json.loads(self.records[record])
        right = body["body"].split("sha256:")[1].split()[0]
        body["body"] = body["body"].replace(right, "0" * 64)
        text = self._show(HEAD_488, path).replace(right, "0" * 64)
        head = self._commit(BEFORE_488, {path: text})
        with mock.patch.dict(self.records, {record: json.dumps(body).encode()}):
            rows = self._judge(BEFORE_488, head, 488)
        self._refused(rows, "is not the subject")

    def test_488_brought_in_by_another_pull_request_is_refused(self) -> None:
        self._refused(self._judge(BEFORE_488, HEAD_488, 999), "is on #488")

    def test_the_owner_line_without_its_ending_is_refused(self) -> None:
        # The first form of the owner's comment on #488 lacked "verify=PASS".
        path = "repos/Quantum-L9/.github/issues/comments/8194249877"
        body = json.loads(self.records[path])
        body["body"] = body["body"].replace(" verify=PASS", "")
        with mock.patch.dict(self.records, {path: json.dumps(body).encode()}):
            rows = self._judge(BEFORE_488, HEAD_488, 488)
        self._refused(rows, "ADMIT-SUBJECT line")


class EffectiveHistory(_History):
    """No admitted packet or its evidence can be changed by any pull request."""

    def _packets(self) -> list[str]:
        rt = runtime()
        return [
            v
            for v in rt._versions_at(self.root, EVIDENCE_MERGE)
            if rt._packet_texts(self.root, v, EVIDENCE_MERGE)
        ]

    def test_every_admitted_packet_is_irreplaceable(self) -> None:
        rt = runtime()
        admitted = self._packets()
        self.assertIn(RELEASE, admitted)
        self.assertGreaterEqual(len(admitted), 13)
        for version in admitted:
            with self.subTest(version):
                commits = rt.landed_packet_commits(self.root, version, EVIDENCE_MERGE)
                self.assertTrue(
                    rt.replacement_problems(
                        self.root, version, commits, rt.RestGitHub()
                    )
                )

    def test_edit_remove_rename_and_evidence_changes_are_refused(self) -> None:
        releases = "docs/semantic-foundation"
        for version in ("v3.64.0", RELEASE):
            packet = f"{releases}/{version}/admission-decision.json"
            evidence = f"{releases}/admission-evidence/{version}.json"
            text = self._show(EVIDENCE_MERGE, packet)
            other = packet.replace(".json", "-2.json")
            for name, files in {
                "edited": {packet: text.replace("admit", "reject")},
                "reformatted": {packet: json.dumps(json.loads(text))},
                "removed": {packet: None},
                "renamed": {packet: None, other: text},
                "second": {other: text},
                "evidence edited": {evidence: "{}\n"},
                "evidence removed": {evidence: None},
            }.items():
                with self.subTest(version=version, change=name):
                    head = self._commit(EVIDENCE_MERGE, files)
                    rows = self._judge(EVIDENCE_MERGE, head, 999)
                    self.assertEqual([r["status"] for r in rows], ["REFUSED"], rows)


class TheRequiredCheck(_History):
    """``make check`` is what GitHub requires; the gate is in it and reads its events."""

    def test_make_check_runs_the_gate(self) -> None:
        recipe = (REPO / "Repo.mk").read_text(encoding="utf-8")
        check = recipe.split("\nrepo-check:", 1)[1].split("\n\n", 1)[0]
        self.assertIn("scripts/packet_gate.py", check)
        self.assertNotIn("|| true", check)

    def _change(self, event: str, payload: dict[str, Any]) -> Any:
        path = self.root.parent / "event.json"
        path.write_text(json.dumps(payload), encoding="utf-8")
        environ = {"GITHUB_EVENT_NAME": event, "GITHUB_EVENT_PATH": str(path)}
        return gate().change(REPO if event == "pull_request" else self.root, environ)

    def test_a_merge_group_is_judged_against_what_it_is_queued_on(self) -> None:
        _git(self.root, "checkout", "-q", "--detach", MERGE_481)
        ref = f"refs/heads/gh-readonly-queue/main/pr-481-{BEFORE_481}"
        group = {"merge_group": {"head_ref": ref, "base_sha": BEFORE_481}}
        self.assertEqual(self._change("merge_group", group), (BEFORE_481, 481))
        with self.assertRaises(LookupError):
            self._change("merge_group", {"merge_group": {"head_ref": "refs/heads/x"}})

    def test_a_pull_request_is_judged_against_its_base(self) -> None:
        pull = {"number": 7, "base": {"sha": BEFORE_481}, "head": {"sha": "0" * 40}}
        found = self._change("pull_request", {"pull_request": pull})
        self.assertEqual(found, (BEFORE_481, 7))

    def _shallow(self, revision: str) -> Path:
        """*revision* checked out as Core does: two commits, and origin without a token."""
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        root = Path(holder.name) / "shallow"
        # A server that serves a commit by id, as GitHub does.
        _git(self.root, "config", "uploadpack.allowAnySHA1InWant", "true")
        root.mkdir()
        _git(root, "init", "-q")
        _git(root, "remote", "add", "origin", f"file://{self.root}")
        _git(root, "fetch", "-q", "--depth=2", "origin", revision)
        _git(root, "checkout", "-q", "--detach", "FETCH_HEAD")
        return root

    def test_a_two_commit_checkout_is_judged_on_the_whole_history(self) -> None:
        merge_488 = "ffaac6b06e765be1eb6a7abc2dbde68c52a23cbf"
        for merge, number, status in (
            (MERGE_481, 481, "REFUSED"),
            (merge_488, 488, "PASS"),
        ):
            with self.subTest(number):
                root = self._shallow(merge)
                base = _git(root, "rev-parse", "HEAD^1")
                rows = gate().judge(root, base, number)
                self.assertEqual([r["status"] for r in rows], [status], rows)

    def test_history_that_cannot_be_fetched_is_unresolved(self) -> None:
        rt = runtime()
        root = self._shallow(MERGE_481)
        _git(root, "remote", "set-url", "origin", f"file://{root}-absent")
        with self.assertRaises(rt.EvidenceUnavailable):
            gate().judge(root, _git(root, "rev-parse", "HEAD^1"), 481)

    def test_other_events_have_nothing_to_judge(self) -> None:
        self.assertIsNone(gate().change(REPO, {"GITHUB_EVENT_NAME": "schedule"}))

    def test_what_cannot_be_read_is_never_a_pass(self) -> None:
        with mock.patch.dict(self.records, clear=True):
            rows = self._judge(BEFORE_481, HEAD_481, 481)
        self.assertEqual([r["status"] for r in rows], [runtime().UNRESOLVED], rows)
        with mock.patch.object(gate(), "change", side_effect=KeyError("event")):
            self.assertEqual(gate().main(), 3)
