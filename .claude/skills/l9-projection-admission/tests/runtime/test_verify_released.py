"""Route (b) (M-DIR-FND-315): CI evaluates the released successors on main.

F06 (CTO ruling, #407): v2 admission evidence, recorded once and replayed offline. The
envelope is evidence, never authority: replay feeds the recorded bodies to the unchanged
live checks. A present envelope that is malformed, bound elsewhere or digest-mismatched, or
that lacks a record the live path reads, is a typed UNRESOLVED, never CANDIDATE or PASS.
Synthetic bodies are used only for the negative and plumbing cases; RealEvidence replays
the captured evidence of the real releases.
"""

from __future__ import annotations

import base64
import hashlib
import importlib
import json
from pathlib import Path
from typing import Any
from unittest import TestCase, mock

from .test_admission_runtime import (
    REPO,
    _Case,
    _commit,
    _github,
    _packet,
    _release,
    _subject,
    runtime,
)


def released() -> Any:
    return importlib.import_module("verify_released")


class VerifyReleased(_Case):
    def _report(self, *, packet: bool = True, **github: Any) -> dict[str, Any]:
        rt = runtime()
        subject = _subject()
        checkout = _release(
            self.root, subject, packets=[_packet(subject)] if packet else []
        )
        return released().evaluate(checkout, "HEAD", _github(rt, subject, **github))

    def test_admitted_release_passes(self) -> None:
        report = self._report()
        self.assertEqual(report["status"], "pass", report)
        self.assertEqual([r["status"] for r in report["releases"]], ["ADMITTED"])

    def test_pending_candidate_without_packet_is_reported_not_failed(self) -> None:
        report = self._report(packet=False)
        self.assertEqual(report["status"], "pass", report)
        self.assertEqual(report["releases"][0]["failure"], "missing_packet")

    def test_packet_release_not_admitted_fails(self) -> None:
        report = self._report(author="an-agent")
        self.assertEqual(report["status"], "fail", report)
        self.assertEqual(report["failed"], ["v9.0.0"])

    def test_packet_naming_an_absent_subject_fails(self) -> None:
        # PR #407 review: a packet whose candidate commit is absent from a complete
        # checkout is NOT_ADMITTED before the packet is attached to the verdict; it
        # must still fail the job, because only MISSING_PACKET is a pending candidate.
        rt = runtime()
        subject = _subject()
        absent = dict(subject, commit="0" * 40)
        checkout = _release(
            self.root,
            subject,
            packets=[
                _packet(
                    subject,
                    candidate_ref={
                        "version": subject["version"],
                        "commit": absent["commit"],
                    },
                )
            ],
        )
        report = released().evaluate(checkout, "HEAD", _github(rt, subject))
        self.assertEqual(report["status"], "fail", report)
        self.assertEqual(report["failed"], ["v9.0.0"])
        self.assertNotEqual(report["releases"][0]["failure"], rt.MISSING_PACKET)

    def test_unreadable_evidence_is_unresolved_never_pass(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        reader = rt.RestGitHub()

        def denied(path: str) -> Any:
            raise rt.EvidenceUnavailable(rt.EVIDENCE_UNAVAILABLE, f"{path}: HTTP 403")

        reader._get = denied
        report = released().evaluate(checkout, "HEAD", reader)
        self.assertEqual(report["status"], "unresolved", report)
        self.assertEqual(report["unresolved"], ["v9.0.0"])


COMMENT = "repos/Quantum-L9/.github/issues/comments/1"
PULL = "repos/Quantum-L9/.github/pulls/7"
MERGE = "2" * 40


def _bodies() -> dict[str, bytes]:
    return {
        COMMENT: json.dumps(
            {
                "issue_url": "https://api.github.com/repos/Quantum-L9/.github/issues/7",
                "body": "ADMIT-SUBJECT v9.0.0",
            }
        ).encode(),
        PULL: json.dumps(
            {"merged": True, "merge_commit_sha": MERGE, "head": {"sha": "3" * 40}}
        ).encode(),
    }


def _envelope(rt: Any, bodies: dict[str, bytes], **override: Any) -> dict[str, Any]:
    doc = {
        "schema": rt.EVIDENCE_SCHEMA_V2,
        "version": "v9.0.0",
        "captured_at": "2026-12-13T00:00:00Z",
        "authority_comment_id": 1,
        "merge_commit_sha": MERGE,
        "records": {
            path: {
                "sha256": hashlib.sha256(body).hexdigest(),
                "body_base64": base64.b64encode(body).decode(),
            }
            for path, body in bodies.items()
        },
    }
    doc.update(override)
    return doc


class Envelope(_Case):
    def _write(self, doc: Any) -> Path:
        rt = runtime()
        path = self.root / rt.EVIDENCE_DIR / "v9.0.0.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        text = doc if isinstance(doc, str) else json.dumps(doc)
        path.write_text(text, encoding="utf-8")
        return self.root

    def _refused(self, doc: Any, failure: str) -> None:
        rt = runtime()
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            rt.evidence_envelope(self._write(doc), "v9.0.0", None)
        self.assertEqual(caught.exception.failure, failure)

    def test_absent_envelope_is_none(self) -> None:
        self.assertIsNone(runtime().evidence_envelope(self.root, "v9.0.0", None))

    def test_well_formed_envelope_loads(self) -> None:
        rt = runtime()
        doc = rt.evidence_envelope(
            self._write(_envelope(rt, _bodies())), "v9.0.0", None
        )
        self.assertEqual(doc["authority_comment_id"], 1)

    def test_not_json_is_malformed(self) -> None:
        self._refused("{", runtime().EVIDENCE_MALFORMED)

    def test_v1_or_other_schema_is_malformed(self) -> None:
        rt = runtime()
        doc = _envelope(rt, _bodies(), schema="l9.projection-admission-ci-evidence/v1")
        self._refused(doc, rt.EVIDENCE_MALFORMED)

    def test_another_release_is_malformed(self) -> None:
        rt = runtime()
        self._refused(_envelope(rt, _bodies(), version="v9.0.1"), rt.EVIDENCE_MALFORMED)

    def test_unbound_comment_or_merge_is_malformed(self) -> None:
        rt = runtime()
        self._refused(
            _envelope(rt, _bodies(), authority_comment_id="1"), rt.EVIDENCE_MALFORMED
        )
        self._refused(
            _envelope(rt, _bodies(), merge_commit_sha="main"), rt.EVIDENCE_MALFORMED
        )

    def test_tampered_body_is_malformed(self) -> None:
        rt = runtime()
        doc = _envelope(rt, _bodies())
        doc["records"][COMMENT]["body_base64"] = base64.b64encode(
            b'{"body": "ADMIT-SUBJECT v9.0.1"}'
        ).decode()
        self._refused(doc, rt.EVIDENCE_MALFORMED)

    def test_replay_serves_only_recorded_bodies(self) -> None:
        rt = runtime()
        reader = rt.EnvelopeGitHub(_envelope(rt, _bodies()))
        self.assertEqual(reader.comment(1)[0], 7)
        self.assertEqual(reader.pull(7)["merge_commit_sha"], MERGE)
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            reader.permission("cryptoxdog")
        self.assertEqual(caught.exception.failure, rt.EVIDENCE_UNAVAILABLE)

    def test_replay_refuses_another_comment_or_merge(self) -> None:
        rt = runtime()
        bodies = _bodies()
        bodies["repos/Quantum-L9/.github/issues/comments/2"] = bodies[COMMENT]
        reader = rt.EnvelopeGitHub(_envelope(rt, bodies))
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            reader.comment(2)
        self.assertEqual(caught.exception.failure, rt.EVIDENCE_MALFORMED)
        reader = rt.EnvelopeGitHub(_envelope(rt, _bodies(), merge_commit_sha="4" * 40))
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            reader.pull(7)
        self.assertEqual(caught.exception.failure, rt.EVIDENCE_MALFORMED)

    def test_recording_round_trips_verbatim(self) -> None:
        rt = runtime()
        bodies = _bodies()
        with mock.patch.object(
            rt.RestGitHub, "_fetch", lambda self, path: bodies[path]
        ):
            recorder = rt.RecordingGitHub("v9.0.0")
            comment = recorder.comment(1)
            pull = recorder.pull(7)
        verdict = rt.Verdict(
            rt.ADMITTED,
            [],
            False,
            None,
            authority_ref={"id": 1},
            merge_commit=MERGE,
        )
        doc = recorder.envelope(verdict, "2026-12-13T00:00:00Z")
        self.assertEqual(doc["schema"], rt.EVIDENCE_SCHEMA_V2)
        self.assertEqual(
            (doc["authority_comment_id"], doc["merge_commit_sha"]), (1, MERGE)
        )
        replay = rt.EnvelopeGitHub(doc)
        self.assertEqual(replay.comment(1), comment)
        self.assertEqual(replay.pull(7), pull)


class EnvelopeVerdict(_Case):
    """A release whose evidence is in the tree is verified from it, never from GitHub."""

    def _release_with(self, doc: Any) -> tuple[Path, dict[str, str]]:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        path = checkout / rt.EVIDENCE_DIR / "v9.0.0.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(doc), encoding="utf-8")
        _commit(checkout, "admission evidence", parent=subject["merge"])
        return checkout, subject

    def test_tampered_envelope_is_unresolved_never_candidate(self) -> None:
        rt = runtime()
        doc = _envelope(rt, _bodies())
        doc["records"][COMMENT]["sha256"] = "0" * 64
        checkout, subject = self._release_with(doc)
        verdict = rt.evaluate_release(
            checkout, "v9.0.0", github=_github(rt, subject), main_ref="HEAD", ref="HEAD"
        )
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.UNRESOLVED, rt.EVIDENCE_MALFORMED)
        )

    def test_incomplete_envelope_is_unresolved_and_never_read_live(self) -> None:
        rt = runtime()
        checkout, subject = self._release_with(_envelope(rt, {}))
        # An empty record set is malformed: an envelope must record what it binds.
        verdict = rt.evaluate_release(
            checkout, "v9.0.0", github=_github(rt, subject), main_ref="HEAD", ref="HEAD"
        )
        self.assertEqual(verdict.status, rt.UNRESOLVED)
        self.assertEqual(verdict.failure, rt.EVIDENCE_MALFORMED)


class RealEvidence(TestCase):
    """The captured evidence of the released successors verifies offline, GitHub unreadable."""

    def test_released_successors_admit_offline(self) -> None:
        rt = runtime()
        captured = sorted((REPO / rt.EVIDENCE_DIR).glob("v*.json"))
        self.assertTrue(captured, "no captured admission evidence in the tree")

        def unreachable(self: Any, path: str) -> bytes:
            raise AssertionError(f"offline verification read GitHub: {path}")

        with mock.patch.object(rt.RestGitHub, "_fetch", unreachable):
            for path in captured:
                version = path.stem
                verdict = rt.evaluate_release(
                    REPO,
                    version,
                    github=rt.RestGitHub(checkout=REPO),
                    main_ref="HEAD",
                    ref="HEAD",
                )
                self.assertEqual(verdict.status, rt.ADMITTED, (version, verdict))


from _invocation import load_tests  # noqa: F401  one invocation per test
