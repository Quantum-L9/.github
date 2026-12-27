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
from unittest import mock

from .test_admission_runtime import (
    _Case,
    _commit,
    _git,
    _github,
    _later_commit,
    _packet,
    _packet_path,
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


def _unreadable(rt: Any, reader: Any, comment_id: int, failure: str) -> Any:
    """*reader*, except that the owner record *comment_id* cannot be read."""
    served = reader.comment

    def comment(asked: int) -> Any:
        if asked == comment_id:
            raise rt.EvidenceUnavailable(failure, f"comment {asked}: unreadable")
        return served(asked)

    reader.comment = comment
    return reader


class EvidencePending(_Case):
    """A packet main carries, with no evidence in the tree and none readable, is typed.

    It is the gap between an admission merge and its evidence reaching main: UNRESOLVED
    (evidence_pending), never ADMITTED and never a candidate.
    """

    def _checkout(self) -> tuple[Path, dict[str, str]]:
        subject = _subject()
        return _release(self.root, subject, packets=[_packet(subject)]), subject

    def _verdict(self, checkout: Path, github: Any) -> Any:
        return runtime().evaluate_release(
            checkout, "v9.0.0", github=github, main_ref="HEAD", ref="HEAD"
        )

    def test_no_reader_and_no_envelope_is_evidence_pending(self) -> None:
        rt = runtime()
        checkout, _ = self._checkout()
        verdict = self._verdict(checkout, None)
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.UNRESOLVED, rt.EVIDENCE_PENDING)
        )
        self.assertIn("evidence delivery is pending", verdict.reasons[0])

    def test_unreadable_live_record_is_evidence_pending(self) -> None:
        rt = runtime()
        checkout, subject = self._checkout()
        reader = _unreadable(rt, _github(rt, subject), 1, rt.EVIDENCE_UNAVAILABLE)
        verdict = self._verdict(checkout, reader)
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.UNRESOLVED, rt.EVIDENCE_PENDING)
        )

    def test_pending_is_never_admitted_and_never_passes(self) -> None:
        checkout, _ = self._checkout()
        report = released().evaluate(checkout, "HEAD", None)
        self.assertEqual(report["status"], "unresolved", report)
        self.assertEqual(report["unresolved"], ["v9.0.0"])
        self.assertEqual(released().exit_status(report), 3)

    def test_another_unreadable_cause_keeps_its_own_failure(self) -> None:
        # Only missing evidence is pending delivery. A timeout stays a timeout.
        rt = runtime()
        checkout, subject = self._checkout()
        reader = _unreadable(rt, _github(rt, subject), 1, rt.TIMEOUT)
        verdict = self._verdict(checkout, reader)
        self.assertEqual((verdict.status, verdict.failure), (rt.UNRESOLVED, rt.TIMEOUT))

    def test_an_envelope_in_the_tree_is_never_pending(self) -> None:
        # Evidence that is present and lacks a record is unavailable, not pending delivery.
        rt = runtime()
        checkout, subject = self._checkout()
        path = checkout / rt.EVIDENCE_DIR / "v9.0.0.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        bodies = {COMMENT: _bodies()[COMMENT]}
        path.write_text(json.dumps(_envelope(rt, bodies)), encoding="utf-8")
        _commit(checkout, "admission evidence", parent=subject["merge"])
        verdict = self._verdict(checkout, None)
        self.assertEqual(verdict.status, rt.UNRESOLVED)
        self.assertNotEqual(verdict.failure, rt.EVIDENCE_PENDING)

    def test_a_packet_main_does_not_carry_is_never_pending(self) -> None:
        # The working copy holds the packet; the main named does not.
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject)
        packet = checkout / rt.RELEASES / "v9.0.0" / "admission-decision.json"
        packet.write_text(json.dumps(_packet(subject)), encoding="utf-8")
        verdict = rt.evaluate_release(
            checkout, "v9.0.0", github=None, main_ref="HEAD", ref=None
        )
        self.assertNotEqual(verdict.failure, rt.EVIDENCE_PENDING)
        self.assertNotEqual(verdict.status, rt.ADMITTED)


class AdmittedHead(_Case):
    """Consumers bind to the newest evidence-ready release; what waits above it is named."""

    def _two(self, *, newer_packet: bool = True) -> tuple[Path, Any]:
        rt = runtime()
        older = _subject()
        checkout = _release(self.root, older, packets=[_packet(older)])
        newer = _subject("v9.1.0")
        rel = checkout / rt.RELEASES / "v9.1.0"
        rel.mkdir(parents=True)
        (rel / "README.md").write_text("Release status: candidate\n", encoding="utf-8")
        if newer_packet:
            packet = _packet(newer)
            packet["authority_ref"]["id"] = 2
            (rel / "admission-decision.json").write_text(
                json.dumps(packet), encoding="utf-8"
            )
        _commit(checkout, "the next admission", parent=older["merge"])
        return checkout, _github(rt, older)

    def test_newer_pending_release_is_named_and_older_head_is_bound(self) -> None:
        rt = runtime()
        checkout, reader = self._two()
        _unreadable(rt, reader, 2, rt.EVIDENCE_UNAVAILABLE)
        head = rt.admitted_head(checkout, github=reader, main_ref="HEAD")
        self.assertEqual(head["release"], "v9.0.0")
        self.assertEqual(head["activation_pending"], ["v9.1.0"])
        self.assertEqual(head["subject_commit"], _subject()["commit"])
        self.assertTrue(head["commit"])

    def test_strict_blocks_on_a_pending_release(self) -> None:
        rt = runtime()
        checkout, reader = self._two()
        _unreadable(rt, reader, 2, rt.EVIDENCE_UNAVAILABLE)
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            rt.admitted_head(checkout, github=reader, main_ref="HEAD", strict=True)
        self.assertEqual(caught.exception.failure, rt.EVIDENCE_PENDING)

    def test_any_other_unresolved_release_is_never_passed_over(self) -> None:
        rt = runtime()
        checkout, reader = self._two()
        _unreadable(rt, reader, 2, rt.TIMEOUT)
        with self.assertRaises(rt.EvidenceUnavailable) as caught:
            rt.admitted_head(checkout, github=reader, main_ref="HEAD")
        self.assertEqual(caught.exception.failure, rt.TIMEOUT)

    def test_a_packetless_candidate_is_passed_over_and_not_pending(self) -> None:
        rt = runtime()
        checkout, reader = self._two(newer_packet=False)
        head = rt.admitted_head(checkout, github=reader, main_ref="HEAD")
        self.assertEqual((head["release"], head["activation_pending"]), ("v9.0.0", []))

    def test_newest_admitted_release_has_nothing_pending(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        head = rt.admitted_head(checkout, github=_github(rt, subject), main_ref="HEAD")
        self.assertEqual((head["release"], head["activation_pending"]), ("v9.0.0", []))
        self.assertEqual(head["commit"], subject["merge"])


def _full_bodies() -> dict[str, bytes]:
    return {
        COMMENT: json.dumps(
            {
                "id": 1,
                "issue_url": "https://api.github.com/repos/Quantum-L9/.github/issues/7",
                "body": "ADMIT-SUBJECT v9.0.0",
                "user": {"login": "cryptoxdog", "id": 5, "type": "User"},
                "created_at": "2026-12-11T11:00:00Z",
                "updated_at": "2026-12-11T11:00:00Z",
            }
        ).encode(),
        PULL: json.dumps(
            {
                "number": 7,
                "merged": True,
                "merged_at": "2026-12-11T12:00:00Z",
                "merge_commit_sha": MERGE,
                "head": {"sha": "3" * 40, "repo": {"open_issues": 14}},
                "base": {"ref": "main", "repo": {"open_issues": 14}},
            }
        ).encode(),
    }


def _mutated(bodies: dict[str, bytes], path: str, **change: Any) -> dict[str, bytes]:
    doc = json.loads(bodies[path])
    for key, value in change.items():
        target = doc
        *parents, leaf = key.split("__")
        for parent in parents:
            target = target[parent]
        target[leaf] = value
    return {**bodies, path: json.dumps(doc).encode()}


class Corroboration(_Case):
    """An envelope's digests prove integrity, not origin: GitHub itself must agree."""

    def test_the_evidence_github_serves_agrees(self) -> None:
        rt = runtime()
        doc = _envelope(rt, _full_bodies())
        self.assertEqual(released().envelope_disagreements(doc, doc), [])

    def test_repository_counters_that_move_are_not_a_disagreement(self) -> None:
        rt = runtime()
        later = _mutated(_full_bodies(), PULL, base__repo__open_issues=15)
        self.assertEqual(
            released().envelope_disagreements(
                _envelope(rt, _full_bodies()), _envelope(rt, later)
            ),
            [],
        )

    def test_a_fabricated_owner_record_is_a_disagreement(self) -> None:
        # Self-consistent digests, an owner line GitHub never served.
        rt = runtime()
        forged = _mutated(_full_bodies(), COMMENT, body="ADMIT-SUBJECT v9.0.0 forged")
        problems = released().envelope_disagreements(
            _envelope(rt, forged), _envelope(rt, _full_bodies())
        )
        self.assertEqual(len(problems), 1, problems)
        self.assertIn("body", problems[0])

    def test_another_author_or_merge_is_a_disagreement(self) -> None:
        rt = runtime()
        live = _envelope(rt, _full_bodies())
        author = _mutated(_full_bodies(), COMMENT, user__login="an-agent")
        self.assertTrue(released().envelope_disagreements(_envelope(rt, author), live))
        merge = _mutated(_full_bodies(), PULL, merge_commit_sha="4" * 40)
        self.assertTrue(released().envelope_disagreements(_envelope(rt, merge), live))
        self.assertTrue(
            released().envelope_disagreements(
                _envelope(rt, _full_bodies(), merge_commit_sha="4" * 40), live
            )
        )

    def test_a_missing_or_extra_record_is_a_disagreement(self) -> None:
        rt = runtime()
        live = _envelope(rt, _full_bodies())
        fewer = _envelope(rt, {COMMENT: _full_bodies()[COMMENT]})
        self.assertTrue(released().envelope_disagreements(fewer, live))
        self.assertTrue(released().envelope_disagreements(live, fewer))

    def test_an_uncompared_record_must_be_byte_identical(self) -> None:
        rt = runtime()
        ruleset = "repos/Quantum-L9/.github/rulesets/1?includes_parents=true"
        ours = {**_full_bodies(), ruleset: b'{"enforcement": "disabled"}'}
        theirs = {**_full_bodies(), ruleset: b'{"enforcement": "active"}'}
        problems = released().envelope_disagreements(
            _envelope(rt, ours), _envelope(rt, theirs)
        )
        self.assertEqual(len(problems), 1, problems)

    def _added(self, bodies: dict[str, bytes]) -> tuple[Path, dict[str, Any]]:
        """A checkout whose working copy adds an envelope its main does not carry."""
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        path = checkout / rt.EVIDENCE_DIR / "v9.0.0.json"
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(_envelope(rt, bodies)), encoding="utf-8")
        report = {
            "status": "pass",
            "releases": [{"version": "v9.0.0", "status": rt.ADMITTED}],
        }
        return checkout, report

    def _corroborated(self, live: Any, bodies: dict[str, bytes] | None = None) -> Any:
        checkout, report = self._added(bodies or _full_bodies())
        report["corroboration"] = released().corroborate(checkout, "HEAD", report, live)
        return report

    def test_added_envelope_that_github_confirms_is_corroborated(self) -> None:
        rt = runtime()
        report = self._corroborated(lambda *_: (0, _envelope(rt, _full_bodies())))
        self.assertEqual(
            [c["status"] for c in report["corroboration"]], ["CORROBORATED"]
        )
        self.assertEqual(released().exit_status(report), 0)

    def test_added_envelope_github_contradicts_fails(self) -> None:
        rt = runtime()
        forged = _mutated(_full_bodies(), COMMENT, body="ADMIT-SUBJECT v9.0.0 forged")
        report = self._corroborated(
            lambda *_: (0, _envelope(rt, _full_bodies())), forged
        )
        self.assertEqual([c["status"] for c in report["corroboration"]], ["MISMATCH"])
        self.assertEqual(released().exit_status(report), 1)

    def test_envelope_for_a_release_github_does_not_admit_fails(self) -> None:
        report = self._corroborated(
            lambda *_: (1, {"status": "NOT_ADMITTED", "reasons": ["no owner record"]})
        )
        self.assertEqual([c["status"] for c in report["corroboration"]], ["MISMATCH"])
        self.assertEqual(released().exit_status(report), 1)

    def test_unreadable_github_is_unresolved_never_corroborated(self) -> None:
        report = self._corroborated(
            lambda *_: (3, {"status": "UNRESOLVED", "reasons": ["HTTP 403"]})
        )
        self.assertEqual([c["status"] for c in report["corroboration"]], ["UNRESOLVED"])
        self.assertEqual(released().exit_status(report), 3)

    def test_envelope_main_already_carries_is_not_read_again(self) -> None:
        rt = runtime()
        checkout, report = self._added(_full_bodies())
        _commit(checkout, "admission evidence", parent=_git_head(checkout))

        def never(*_: Any) -> Any:
            raise AssertionError("an envelope main carries was read live again")

        self.assertEqual(released().corroborate(checkout, "HEAD", report, never), [])
        self.assertTrue(rt.EVIDENCE_DIR)


def _git_head(checkout: Path) -> str:
    from .test_admission_runtime import _git

    return _git(checkout, "rev-parse", "HEAD")


class EvidenceIsACompletionObligation(_Case):
    """An ADMITTED release with no durable and no captured evidence is not complete."""

    def _report(self, **extra: Any) -> dict[str, Any]:
        rt = runtime()
        rows = [{"version": "v9.0.0", "status": rt.ADMITTED}]
        return {"status": "pass", "releases": rows, **extra}

    def test_no_envelope_and_no_capture_is_incomplete(self) -> None:
        report = self._report(captures=[{"version": "v9.0.0", "status": "UNRESOLVED"}])
        report["evidence_delivery"] = released().evidence_delivery(self.root, report)
        self.assertEqual(report["evidence_delivery"]["status"], "INCOMPLETE")
        self.assertEqual(report["evidence_delivery"]["missing"], ["v9.0.0"])
        self.assertEqual(released().exit_status(report), 3)

    def test_a_capture_this_run_wrote_awaits_delivery(self) -> None:
        report = self._report(captures=[{"version": "v9.0.0", "status": "CAPTURED"}])
        report["evidence_delivery"] = released().evidence_delivery(self.root, report)
        self.assertEqual(report["evidence_delivery"]["status"], "CAPTURED_UNDELIVERED")
        self.assertEqual(released().exit_status(report), 0)

    def test_evidence_in_the_checkout_is_complete(self) -> None:
        rt = runtime()
        path = self.root / rt.EVIDENCE_DIR / "v9.0.0.json"
        path.parent.mkdir(parents=True)
        path.write_text("{}", encoding="utf-8")
        report = self._report()
        report["evidence_delivery"] = released().evidence_delivery(self.root, report)
        self.assertEqual(report["evidence_delivery"]["status"], "COMPLETE")

    def test_a_release_not_admitted_owes_no_evidence(self) -> None:
        rt = runtime()
        report = {
            "status": "pass",
            "releases": [{"version": "v9.0.0", "status": rt.NOT_ADMITTED}],
        }
        delivery = released().evidence_delivery(self.root, report)
        self.assertEqual(delivery["status"], "COMPLETE")


class OnlyTheIncomingChange(_Case):
    """``--since``: a pull request or a push judges what it brings in, once, and a settled
    release is never replayed. A change to a settled release is always judged."""

    def setUp(self) -> None:
        super().setUp()
        rt = runtime()
        self.subject = _subject()
        self.checkout = _release(
            self.root, self.subject, packets=[_packet(self.subject)]
        )
        doc = _envelope(rt, _full_bodies(), merge_commit_sha=self.subject["merge"])
        self.evidence = f"{rt.EVIDENCE_DIR}/v9.0.0.json"
        self.base = _later_commit(
            self.checkout, self.subject["merge"], {self.evidence: json.dumps(doc)}
        )
        self.evaluated: list[tuple[str, str]] = []
        real = rt._evaluate_release

        def recorded(checkout: Path, version: str, **kwargs: Any) -> Any:
            self.evaluated.append((version, kwargs["ref"]))
            return real(checkout, version, **kwargs)

        patcher = mock.patch.object(rt, "_evaluate_release", recorded)
        patcher.start()
        self.addCleanup(patcher.stop)

    def _change(self, files: dict[str, str | None]) -> str:
        return _later_commit(self.checkout, self.base, files)

    def _report(self, *, main_ref: str, since: str | None = None) -> dict[str, Any]:
        return released().evaluate(
            self.checkout,
            main_ref,
            _github(runtime(), self.subject),
            since or self.base,
        )

    def test_a_settled_release_is_not_replayed(self) -> None:
        self._change({"README.md": "docs\n"})
        report = self._report(main_ref=self.base)
        self.assertEqual(self.evaluated, [])
        self.assertEqual(
            (report["status"], report["settled"], report["releases"]),
            ("pass", ["v9.0.0"], []),
        )
        self.assertEqual(released().exit_status(report), 0)

    def test_only_the_incoming_release_is_evaluated_and_once(self) -> None:
        # The push that lands v9.1.0. Its predecessor walk ends at the settled v9.0.0.
        rt = runtime()
        packet = _packet(_subject("v9.1.0"))
        head = self._change({_packet_path(_subject("v9.1.0")): json.dumps(packet)})
        with mock.patch.object(rt, "admitted_predecessor", self.real_predecessor):
            report = self._report(main_ref=head)
            prior = self.real_predecessor(
                self.checkout, "v9.1.0", github=None, main_ref=head
            )
        self.assertEqual(self.evaluated, [("v9.1.0", head)])
        self.assertEqual([r["version"] for r in report["releases"]], ["v9.1.0"])
        self.assertEqual(
            prior, ("v9.0.0", self.subject["merge"], self.subject["commit"])
        )

    def test_a_changed_or_removed_packet_of_a_settled_release_fails(self) -> None:
        path = _packet_path(self.subject)
        altered = json.dumps(
            _packet(self.subject), indent=2
        )  # same fields, other bytes
        for text in (altered, None):
            with self.subTest(removed=text is None):
                self.evaluated.clear()
                self._change({path: text})
                report = self._report(main_ref=self.base)
                self.assertIn(("v9.0.0", "HEAD"), self.evaluated)
                self.assertEqual(report["failed"], ["v9.0.0"], report)
                self.assertEqual(released().exit_status(report), 1)

    def test_a_push_that_touches_a_settled_release_judges_it(self) -> None:
        # Once pushed, main is the change: its own bytes never settle it.
        for files in (
            {_packet_path(self.subject): json.dumps(_packet(self.subject), indent=2)},
            {"docs/semantic-foundation/v9.0.0/README.md": "changed\n"},
        ):
            with self.subTest(files=list(files)):
                self.evaluated.clear()
                head = self._change(dict(files))
                report = self._report(main_ref=head)
                self.assertEqual(report["settled"], [])
                self.assertIn(("v9.0.0", head), self.evaluated)
                self.assertNotEqual(released().exit_status(report), 0, report)

    def test_changed_evidence_of_a_settled_release_is_never_a_pass(self) -> None:
        self._change({self.evidence: "{}"})
        report = self._report(main_ref=self.base)
        self.assertEqual(report["settled"], [])
        self.assertIn("v9.0.0", report["unresolved"])
        self.assertEqual(released().exit_status(report), 3)

    def test_an_unreadable_base_evaluates_everything(self) -> None:
        self._change({"README.md": "docs\n"})
        report = self._report(main_ref=self.base, since="0" * 40)
        self.assertEqual(self.evaluated, [("v9.0.0", self.base)])
        self.assertEqual((report["since"], report["settled"]), (None, []))

    def test_without_since_everything_is_evaluated(self) -> None:
        released().evaluate(self.checkout, "HEAD", _github(runtime(), self.subject))
        self.assertEqual(self.evaluated, [("v9.0.0", "HEAD")])

    def test_a_pre_cutover_decision_adr_names_its_release(self) -> None:
        # #368 changed an admitted decision record and merged with every check green.
        decided = "docs/adr/ADR-010-admit.md"
        other = "docs/adr/ADR-011-note.md"
        base = self._change(
            {
                "docs/semantic-foundation/v3.9.0/README.md": "admitted\n",
                "docs/semantic-foundation/v3.8.0/README.md": "admitted\n",
                decided: "**Status:** Accepted for semantic-foundation v3.9.0.\n",
                other: "**Status:** Accepted.\n",
            }
        )
        for files, expected in (
            ({decided: "changed\n"}, ["v3.9.0"]),
            ({other: "changed\n"}, []),
            ({"docs/adr/ADR-999-successor.md": "changed\n"}, []),
            ({"docs/semantic-foundation/v3.8.0/README.md": "changed\n"}, ["v3.8.0"]),
            ({"docs/semantic-foundation/v9.2.0/README.md": "new\n"}, []),
        ):
            with self.subTest(files=list(files)):
                _git(self.checkout, "checkout", "-q", "--detach", base)
                _later_commit(self.checkout, base, files)
                self.assertEqual(released().touched(self.checkout, base), expected)


from _invocation import load_tests  # noqa: F401  one invocation per test
