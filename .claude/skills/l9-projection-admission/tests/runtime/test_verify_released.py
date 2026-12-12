"""Route (b) (M-DIR-FND-315): CI evaluates the released successors on main."""

from __future__ import annotations

import importlib
from typing import Any

from .test_admission_runtime import _Case, _github, _packet, _release, _subject, runtime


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
