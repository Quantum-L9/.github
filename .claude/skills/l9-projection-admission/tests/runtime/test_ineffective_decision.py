"""A decision that never took effect is replaced once; one in effect is never replaced.

v3.65.0 (#481): the owner's record was written on #474, which had already merged, so the packet
#481 landed could never take effect. An immutable packet then left the release refused for good
and stopped every later one. Each refusal below keeps the rest of the immutability rule.
"""

from __future__ import annotations

import base64
import json
from pathlib import Path
from typing import Any

from .test_admission_runtime import (
    _Case,
    _git,
    _github,
    _later_commit,
    _packet,
    _packet_path,
    _release,
    _subject,
    runtime,
)
from .test_materialize_packet import materializer
from .test_verify_released import released

LATE = "2026-12-11T13:00:00Z"  # after pull request #900 merged at 12:00


def _named(subject: dict[str, str], comment: int) -> str:
    authority = dict(_packet(subject)["authority_ref"], id=comment)
    return json.dumps(_packet(subject, authority_ref=authority), indent=2) + "\n"


class _Ineffective(_Case):
    """#900 merged the candidate; #901 landed a packet naming a late record on #900."""

    def _landed(self, **github: Any) -> tuple[Path, Any]:
        rt = runtime()
        self.subject = _subject()
        checkout = _release(self.root, self.subject)
        self.candidate = self.subject["merge"]
        reader = _github(rt, self.subject, **{"decided_at": LATE, **github})
        self.head = self._land(checkout, reader, 901, {self.path: self.first})
        return checkout, reader

    @property
    def path(self) -> str:
        return _packet_path(_subject())

    @property
    def first(self) -> str:
        return _named(_subject(), 1)

    def _record(self, reader: Any, number: int, comment: int) -> None:
        """The owner's record *comment*, written on *number* before it merges."""
        reader.comments[number] = [
            {
                **reader.comments[900][0],
                "id": comment,
                "created_at": "2026-12-11T14:00:00Z",
                "updated_at": "2026-12-11T14:00:00Z",
            }
        ]

    def _land(
        self, checkout: Path, reader: Any, number: int, files: dict[str, str | None]
    ) -> str:
        """Merge *files* to main as pull request *number*."""
        head = _later_commit(checkout, _git(checkout, "rev-parse", "HEAD"), files)
        reader.pulls[number] = {
            **reader.pulls[900],
            "merge_commit_sha": head,
            "merged_at": "2026-12-11T15:00:00Z",
        }
        reader.main_commits.add(head)
        return head

    def _verdict(self, checkout: Path, reader: Any) -> Any:
        return runtime().evaluate_release(checkout, "v9.0.0", github=reader, ref="HEAD")


class IneffectiveDecision(_Ineffective):
    def test_it_is_pending_and_admits_nothing(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        verdict = self._verdict(checkout, reader)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertEqual(verdict.failure, rt.INEFFECTIVE_DECISION, verdict)
        self.assertIn(rt.INEFFECTIVE_DECISION, rt.PENDING_FAILURES)
        report = released().evaluate(checkout, "HEAD", reader)
        self.assertEqual(report["status"], "pass", report)

    def test_a_valid_decision_replaces_it_once(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        self._record(reader, 902, 2)
        merge = self._land(checkout, reader, 902, {self.path: _named(self.subject, 2)})
        verdict = self._verdict(checkout, reader)
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)
        self.assertEqual(verdict.merge_commit, merge)

    def test_the_replacement_passes_every_ordinary_check(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        self._record(reader, 902, 2)
        reader.comments[902][0]["user"] = {"login": "an-agent", "type": "User"}
        self._land(checkout, reader, 902, {self.path: _named(self.subject, 2)})
        self.assertEqual(self._verdict(checkout, reader).status, rt.NOT_ADMITTED)

    def test_a_second_replacement_is_refused(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        for number, comment in ((902, 2), (903, 3)):
            self._record(reader, number, comment)
            self._land(
                checkout, reader, number, {self.path: _named(self.subject, comment)}
            )
        verdict = self._verdict(checkout, reader)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(any("replaced once" in r for r in verdict.reasons), verdict)

    def test_removing_it_and_adding_another_is_refused(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        self._land(checkout, reader, 902, {self.path: None})
        self._record(reader, 903, 3)
        self._land(checkout, reader, 903, {self.path: _named(self.subject, 3)})
        self.assertEqual(self._verdict(checkout, reader).status, rt.REFUSED)

    def test_an_ineffective_replacement_is_refused(self) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        late = {**reader.comments[900][0], "id": 2, "created_at": LATE}
        reader.comments[900].append(late)
        self._land(checkout, reader, 902, {self.path: _named(self.subject, 2)})
        self.assertEqual(self._verdict(checkout, reader).status, rt.REFUSED)

    def test_a_renamed_or_numbered_packet_is_refused(self) -> None:
        rt = runtime()
        for name in ("admission-decision-2.json", "admission-decision-final.json"):
            for old in (None, self.first):
                with self.subTest(name=name, kept=old is not None):
                    self.setUp()
                    checkout, reader = self._landed()
                    self._record(reader, 902, 2)
                    other = self.path.replace("admission-decision.json", name)
                    files = {other: _named(self.subject, 2)}
                    if old is None:
                        files[self.path] = None
                    self._land(checkout, reader, 902, files)
                    verdict = self._verdict(checkout, reader)
                    self.assertEqual(verdict.status, rt.REFUSED, verdict)

    def test_a_replacement_that_cannot_be_judged_is_never_admitted_or_passed_over(
        self,
    ) -> None:
        rt = runtime()
        checkout, reader = self._landed()
        self._record(reader, 902, 2)
        self._land(checkout, reader, 902, {self.path: _named(self.subject, 2)})
        self.assertEqual(self._verdict(checkout, None).status, rt.UNRESOLVED)

        def unread(_: int) -> Any:
            raise rt.EvidenceUnavailable(rt.EVIDENCE_UNAVAILABLE, "HTTP 403")

        reader.decision_records = unread
        self.assertEqual(self._verdict(checkout, reader).status, rt.UNRESOLVED)


class EffectiveDecision(_Ineffective):
    """No packet that ever could have been in effect is replaceable."""

    def test_a_decision_in_effect_is_not_replaced(self) -> None:
        rt = runtime()
        subject = self.subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        reader = _github(rt, subject)
        self.assertEqual(self._verdict(checkout, reader).status, rt.ADMITTED)
        self._record(reader, 902, 2)
        self._land(checkout, reader, 902, {self.path: _named(subject, 2)})
        verdict = self._verdict(checkout, reader)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(any("immutable" in r for r in verdict.reasons), verdict)

    def test_a_packet_its_own_late_record_s_merge_carries_is_not_replaced(self) -> None:
        # The merge brought the packet in; only the record is late. Never replaceable.
        rt = runtime()
        subject = self.subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        reader = _github(rt, subject, decided_at=LATE)
        self._record(reader, 902, 2)
        self._land(checkout, reader, 902, {self.path: _named(subject, 2)})
        self.assertEqual(self._verdict(checkout, reader).status, rt.REFUSED)

    def test_only_a_record_written_after_that_merge_counts(self) -> None:
        # The record precedes the merge, or a time or the record itself is missing: each is
        # another defect, and none proves the packet could never have taken effect.
        rt = runtime()
        for change in ("before", "no time", "no record", "edited"):
            with self.subTest(change=change):
                self.setUp()
                github = {"decided_at": "2026-12-11T11:00:00Z"}
                if change == "edited":
                    github["edited_at"] = LATE
                if change == "no time":
                    github = {"merged_at": None}
                checkout, reader = self._landed(**github)
                if change == "no record":
                    reader.comments[900][0]["id"] = 77
                self._record(reader, 902, 2)
                self._land(checkout, reader, 902, {self.path: _named(self.subject, 2)})
                self.assertEqual(self._verdict(checkout, reader).status, rt.REFUSED)


class IncomingPacket(_Ineffective):
    """``--pull-request``: the packet is judged before the merge that would land it."""

    def _incoming(self, checkout: Path, reader: Any, number: int) -> list[Any]:
        rows = released().incoming(checkout, "origin/main", reader, number)
        code = released().exit_status({"status": "pass", "incoming": rows})
        self.assertEqual(code, 0 if all(r["status"] == "PASS" for r in rows) else 1)
        return rows

    def _branch(self, checkout: Path, base: str, files: dict[str, str | None]) -> None:
        _git(checkout, "update-ref", "refs/remotes/origin/main", base)
        _later_commit(checkout, base, files)

    def _open(self) -> tuple[Path, Any]:
        rt = runtime()
        subject = self.subject = _subject()
        checkout = _release(self.root, subject)
        return checkout, _github(rt, subject, decided_at=LATE)

    def test_the_mistake_of_481_is_refused(self) -> None:
        checkout, reader = self._open()
        self._branch(checkout, self.subject["merge"], {self.path: self.first})
        (row,) = self._incoming(checkout, reader, 901)
        self.assertEqual(row["status"], "REFUSED", row)
        self.assertIn("is on #900", row["reasons"][0])

    def test_a_record_on_the_pull_request_itself_passes(self) -> None:
        checkout, reader = self._open()
        self._record(reader, 901, 2)
        self._branch(
            checkout, self.subject["merge"], {self.path: _named(self.subject, 2)}
        )
        (row,) = self._incoming(checkout, reader, 901)
        self.assertEqual(row["status"], "PASS", row)

    def test_a_change_without_a_packet_is_not_judged(self) -> None:
        checkout, reader = self._open()
        self._branch(checkout, self.subject["merge"], {"docs/other.md": "x\n"})
        self.assertEqual(self._incoming(checkout, reader, 901), [])

    def test_replacing_the_ineffective_one_passes(self) -> None:
        checkout, reader = self._landed()
        self._record(reader, 902, 2)
        self._branch(checkout, self.head, {self.path: _named(self.subject, 2)})
        (row,) = self._incoming(checkout, reader, 902)
        self.assertEqual(row["status"], "PASS", row)

    def test_every_forbidden_change_is_refused_before_it_merges(self) -> None:
        rt = runtime()
        numbered = self.path.replace(".json", "-2.json")
        for case in ("in effect", "removed", "numbered", "beside", "second"):
            with self.subTest(case=case):
                self.setUp()
                if case == "in effect":
                    subject = self.subject = _subject()
                    checkout = _release(self.root, subject, packets=[_packet(subject)])
                    reader, base = _github(rt, subject), subject["merge"]
                else:
                    checkout, reader = self._landed()
                    base = self.head
                new = _named(self.subject, 3)
                if case == "second":
                    self._record(reader, 902, 2)
                    base = self._land(
                        checkout, reader, 902, {self.path: _named(self.subject, 2)}
                    )
                self._record(reader, 903, 3)
                files: dict[str, str | None] = {
                    "in effect": {self.path: new},
                    "second": {self.path: new},
                    "removed": {self.path: None},
                    "numbered": {self.path: None, numbered: new},
                    "beside": {numbered: new},
                }[case]
                self._branch(checkout, base, files)
                (row,) = self._incoming(checkout, reader, 903)
                self.assertEqual(row["status"], "REFUSED", row)

    def test_an_unreadable_record_is_unresolved(self) -> None:
        rt = runtime()
        checkout, reader = self._open()
        self._branch(checkout, self.subject["merge"], {self.path: self.first})

        def unread(_: int) -> Any:
            raise rt.EvidenceUnavailable(rt.EVIDENCE_UNAVAILABLE, "HTTP 403")

        reader.comment = unread
        (row,) = released().incoming(checkout, "origin/main", reader, 901)
        self.assertEqual(row["status"], rt.UNRESOLVED, row)
        report = {"status": "pass", "incoming": [row]}
        self.assertEqual(released().exit_status(report), 3)


class MaterializeAgain(_Ineffective):
    def _write(self, checkout: Path, reader: Any, comment: int) -> dict[str, Any]:
        return materializer().materialize(
            checkout,
            "v9.0.0",
            self.subject["commit"],
            comment,
            github=reader,
            main_ref="HEAD",
            write=True,
        )

    def test_a_record_on_a_merged_pull_request_is_refused(self) -> None:
        rt = runtime()
        self.subject = _subject()
        checkout = _release(self.root, self.subject)
        result = self._write(checkout, _github(rt, self.subject, decided_at=LATE), 1)
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(result["failure"], rt.INEFFECTIVE_DECISION, result)
        self.assertFalse((checkout / self.path).exists())

    def test_the_ineffective_packet_is_replaced(self) -> None:
        checkout, reader = self._landed()
        self._record(reader, 902, 2)
        reader.pulls[902] = {"merged": False}
        result = self._write(checkout, reader, 2)
        self.assertEqual(result["status"], "REPLACED", result)
        self.assertEqual((checkout / self.path).read_text(), _named(self.subject, 2))

    def test_a_packet_in_effect_is_never_overwritten(self) -> None:
        rt = runtime()
        self.subject = _subject()
        kept = _packet(self.subject)
        checkout = _release(self.root, self.subject, packets=[kept])
        reader = _github(rt, self.subject)
        self._record(reader, 902, 2)
        reader.pulls[902] = {"merged": False}
        result = self._write(checkout, reader, 2)
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(json.loads((checkout / self.path).read_text()), kept)


class ReplacedEvidence(_Case):
    """Offline, the replaced packet's own records are read from the same envelope."""

    def test_an_envelope_serves_the_records_of_the_packet_before(self) -> None:
        rt = runtime()
        prefix = f"repos/{rt.REPOSITORY}"
        issue = f"https://api.github.com/{prefix}/issues/900"
        bodies = {
            f"{prefix}/issues/comments/1": {"id": 1, "issue_url": issue},
            f"{prefix}/pulls/900": {"merged": True, "merge_commit_sha": "3" * 40},
        }
        envelope = {
            "version": "v9.0.0",
            "authority_comment_id": 2,
            "merge_commit_sha": "4" * 40,
            "records": {
                path: {"body_base64": base64.b64encode(json.dumps(b).encode()).decode()}
                for path, b in bodies.items()
            },
        }
        reader = rt.EnvelopeGitHub(envelope)
        record, pull = reader.decision_records(1)
        self.assertEqual((record["id"], pull["merge_commit_sha"]), (1, "3" * 40))
        with self.assertRaises(rt.EvidenceUnavailable):
            reader.comment(1)  # never as the decision in effect
        with self.assertRaises(rt.EvidenceUnavailable):
            reader.decision_records(5)  # not recorded: unavailable, never fetched
