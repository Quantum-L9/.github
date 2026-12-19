"""F01 (M-DIR-FND-315): the packet is materialized from the owner's record, idempotently."""

from __future__ import annotations

import importlib
import json
from pathlib import Path
from typing import Any

from .test_admission_runtime import (
    _Case,
    _commit,
    _github,
    _owner_line,
    _packet,
    _release,
    _subject,
    runtime,
)


def materializer() -> Any:
    return importlib.import_module("materialize_packet")


class F01Materialize(_Case):
    def _run(
        self, *, write: bool = True, **github: Any
    ) -> tuple[dict[str, Any], Path, Any]:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject)
        reader = _github(rt, subject, **github)
        result = materializer().materialize(
            checkout,
            subject["version"],
            subject["commit"],
            1,
            github=reader,
            main_ref="HEAD",
            write=write,
        )
        target = checkout / rt.RELEASES / subject["version"] / "admission-decision.json"
        return result, target, subject

    def test_writes_the_packet_the_owner_line_determines(self) -> None:
        result, target, subject = self._run()
        self.assertEqual(result["status"], "MATERIALIZED", result)
        self.assertEqual(json.loads(target.read_bytes()), _packet(subject))
        self.assertTrue(target.read_bytes().endswith(b"}\n"))

    def test_materialized_packet_admits_once_its_merge_carries_it(self) -> None:
        rt = runtime()
        result, _, subject = self._run()
        self.assertEqual(result["status"], "MATERIALIZED", result)
        # Uncommitted, the packet is not what the decision's merge introduced (T9).
        pending = rt.evaluate_release(
            self.root, subject["version"], github=_github(rt, subject)
        )
        self.assertNotEqual(pending.status, rt.ADMITTED, pending)
        merged = {
            **subject,
            "merge": _commit(self.root, "packet", parent=subject["merge"]),
        }
        verdict = rt.evaluate_release(
            self.root, subject["version"], github=_github(rt, merged)
        )
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)

    def test_second_run_is_unchanged(self) -> None:
        rt = runtime()
        _, target, subject = self._run()
        before = target.read_bytes()
        second = materializer().materialize(
            self.root,
            subject["version"],
            subject["commit"],
            1,
            github=_github(rt, subject),
            main_ref="HEAD",
            write=True,
        )
        self.assertEqual(second["status"], "UNCHANGED", second)
        self.assertEqual(target.read_bytes(), before)

    def test_a_different_packet_in_place_is_refused_and_kept(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject)
        target = checkout / rt.RELEASES / subject["version"] / "admission-decision.json"
        target.write_text(
            json.dumps(_packet(subject, decision="reject")), encoding="utf-8"
        )
        before = target.read_bytes()
        result = materializer().materialize(
            checkout,
            subject["version"],
            subject["commit"],
            1,
            github=_github(rt, subject),
            main_ref="HEAD",
            write=True,
        )
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(target.read_bytes(), before)

    def test_without_write_nothing_is_written(self) -> None:
        result, target, _ = self._run(write=False)
        self.assertEqual(result["status"], "PLANNED", result)
        self.assertFalse(target.exists())

    def test_agent_authored_record_is_refused(self) -> None:
        rt = runtime()
        result, target, _ = self._run(author="an-agent")
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(result["failure"], rt.OWNER_APPROVAL_ABSENT, result)
        self.assertFalse(target.exists())

    def test_app_mediated_record_is_refused(self) -> None:
        rt = runtime()
        result, target, _ = self._run(app={"id": 1, "slug": "claude"})
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertFalse(target.exists())

    def test_record_without_the_line_is_refused(self) -> None:
        rt = runtime()
        result, target, _ = self._run(line="looks good, admit it")
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(result["failure"], rt.OWNER_APPROVAL_ABSENT, result)
        self.assertFalse(target.exists())

    def test_line_naming_another_tree_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        wrong = _owner_line({**subject, "tree": "f" * 40})
        result, target, _ = self._run(line=wrong)
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(result["failure"], rt.SUBJECT_MISMATCH, result)
        self.assertFalse(target.exists())

    def test_line_digest_other_than_the_derived_subject_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        wrong = _owner_line({**subject, "digest": "0" * 64})
        result, target, _ = self._run(line=wrong)
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertEqual(result["failure"], rt.SUBJECT_MISMATCH, result)
        self.assertFalse(target.exists())

    def test_two_subjects_for_one_version_are_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        both = (
            _owner_line(subject) + "\n" + _owner_line({**subject, "digest": "0" * 64})
        )
        result, target, _ = self._run(line=both)
        self.assertEqual(result["status"], rt.REFUSED, result)
        self.assertFalse(target.exists())

    def test_unreadable_record_is_unresolved(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject)
        reader = rt.RestGitHub()

        def timed_out(path: str) -> Any:
            raise rt.EvidenceUnavailable(rt.TIMEOUT, f"gh api {path} did not finish")

        reader._get = timed_out
        result = materializer().materialize(
            checkout,
            subject["version"],
            subject["commit"],
            1,
            github=reader,
            main_ref="HEAD",
            write=True,
        )
        self.assertEqual(result["status"], rt.UNRESOLVED, result)
        self.assertEqual(result["failure"], rt.TIMEOUT, result)

    def test_history_takes_no_packet(self) -> None:
        rt = runtime()
        result = materializer().materialize(
            self.root,
            "v3.56.0",
            "0" * 40,
            1,
            github=rt.RestGitHub(),
            main_ref="HEAD",
            write=True,
        )
        self.assertEqual(result["status"], rt.REFUSED, result)


from _invocation import load_tests  # noqa: F401  one invocation per test
