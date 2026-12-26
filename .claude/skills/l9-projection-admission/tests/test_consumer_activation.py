"""Producer qualification is not consumer activation (L9-FOUNDATION-ADMISSION-CLOSURE-01).

``apply_consumers`` folds each consumer's own reconcile report into the closure report. It
runs the consumer's entry point and reads its verdict; these cases use a stub consumer, so
they prove only this gate's reading of that report. A missing, malformed, stale or pending
consumer never reaches OPERATIONALLY_ACTIVATED, and an unreadable pre-admission impact holds
the verdict at REGISTERED.
"""

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
from _invocation import load_tests  # noqa: F401

HEAD = {"release": "v9.1.0", "commit": "a" * 40, "activation_pending": []}


def consumer(**over):
    report = {
        "schema": cac.CONSUMER_REPORT_SCHEMA,
        "status": "CURRENT",
        "target": {
            "admitted_release": "v9.1.0",
            "is_admitted_head": True,
            "activation_pending": [],
        },
        "bundles": [{"output": "generated/x", "status": "CURRENT"}],
        "activation": {
            "bindings": {"bindings/x.yaml": {"status": "ADMITTED_AND_CURRENT"}},
            "modes": {"cto": {"loadable": True, "blockers": []}},
        },
    }
    report.update(over)
    return report


def closure(verdict, downstream="pass"):
    return {"verdict": verdict, "head": "b" * 40, "downstream": {"status": downstream}}


def fold(report, found, head=HEAD):
    calls = []

    def run(root, checkout, extra):
        calls.append(extra)
        return found

    out = cac.apply_consumers(
        report,
        {"cursor-governance": Path("/consumer")},
        Path("/authority"),
        "origin/main",
        run=run,
        head_of=lambda repo, main: head,
    )
    return out, calls


class ActivationRung(unittest.TestCase):
    def test_a_reconciled_consumer_on_the_admitted_head_is_activated(self) -> None:
        out, calls = fold(closure("DOWNSTREAM_USABLE"), consumer())
        self.assertEqual(out["verdict"], "OPERATIONALLY_ACTIVATED")
        self.assertEqual(out["consumer_activation"]["gaps"], [])
        self.assertEqual(calls, [["--verify"]])

    def test_a_subject_with_no_profile_activates_from_admitted(self) -> None:
        out, _ = fold(closure("ADMITTED", "not_applicable"), consumer())
        self.assertEqual(out["verdict"], "OPERATIONALLY_ACTIVATED")

    def test_admitted_without_the_producer_rung_is_not_activated(self) -> None:
        out, _ = fold(closure("ADMITTED", "fail"), consumer())
        self.assertEqual(out["verdict"], "ADMITTED")
        self.assertFalse(out["consumer_activation"]["producer_qualified"])

    def test_a_stale_bundle_keeps_the_producer_verdict(self) -> None:
        stale = consumer(bundles=[{"output": "generated/x", "status": "AFFECTED"}])
        out, _ = fold(closure("DOWNSTREAM_USABLE"), stale)
        self.assertEqual(out["verdict"], "DOWNSTREAM_USABLE")
        self.assertIn(
            "cursor-governance: generated/x is AFFECTED",
            out["consumer_activation"]["gaps"],
        )

    def test_a_blocked_mode_or_binding_is_not_activation(self) -> None:
        blocked = consumer(
            activation={
                "bindings": {"bindings/x.yaml": {"status": "STALE"}},
                "modes": {"cto": {"loadable": False, "blockers": ["x"]}},
            }
        )
        out, _ = fold(closure("DOWNSTREAM_USABLE"), blocked)
        self.assertEqual(out["verdict"], "DOWNSTREAM_USABLE")
        self.assertEqual(len(out["consumer_activation"]["gaps"]), 2)

    def test_a_consumer_still_on_the_previous_release_is_not_activated(self) -> None:
        older = consumer(
            target={
                "admitted_release": "v9.0.0",
                "is_admitted_head": True,
                "activation_pending": ["v9.1.0"],
            }
        )
        out, _ = fold(closure("DOWNSTREAM_USABLE"), older)
        self.assertEqual(out["verdict"], "DOWNSTREAM_USABLE")
        self.assertTrue(any("pending" in g for g in out["consumer_activation"]["gaps"]))

    def test_evidence_pending_above_the_head_is_not_activation(self) -> None:
        pending = {**HEAD, "activation_pending": ["v9.2.0"]}
        out, _ = fold(closure("DOWNSTREAM_USABLE"), consumer(), head=pending)
        self.assertEqual(out["verdict"], "DOWNSTREAM_USABLE")

    def test_missing_or_malformed_consumer_evidence_is_never_activation(self) -> None:
        for found in (
            {"status": "UNRESOLVED", "reason": "absent"},
            {"schema": cac.CONSUMER_REPORT_SCHEMA, "status": "CURRENT"},
            consumer(activation={}),
            consumer(bundles="x"),
        ):
            out, _ = fold(closure("DOWNSTREAM_USABLE"), found)
            self.assertEqual(out["verdict"], "DOWNSTREAM_USABLE", found)
            self.assertEqual(out["consumer_activation"]["status"], "fail")


class PreAdmissionImpact(unittest.TestCase):
    def test_a_known_impact_is_reported_and_does_not_decide(self) -> None:
        found = consumer(
            status="AFFECTED",
            bundles=[{"output": "generated/x", "status": "AFFECTED", "reasons": ["r"]}],
            affected_modes={"cto": ["p"]},
        )
        out, calls = fold(closure("RELEASED_CANDIDATE"), found)
        self.assertEqual(out["verdict"], "RELEASED_CANDIDATE")
        impact = out["consumer_impact"]["cursor-governance"]
        self.assertEqual(impact["status"], "reported")
        self.assertEqual(
            impact["not_current"],
            {"generated/x": {"status": "AFFECTED", "reasons": ["r"]}},
        )
        self.assertEqual(impact["affected_modes"], {"cto": ["p"]})
        self.assertEqual(calls, [["--candidate", "--target", "b" * 40]])
        self.assertNotIn("consumer_activation", out)

    def test_an_unreadable_impact_holds_the_verdict_at_registered(self) -> None:
        for found in (
            {"status": "UNRESOLVED", "reason": "no report"},
            consumer(bundles=[{"output": "generated/x", "status": "UNRESOLVED"}]),
        ):
            out, _ = fold(closure("RELEASED_CANDIDATE"), found)
            self.assertEqual(out["verdict"], "REGISTERED")
            self.assertEqual(
                out["unresolved_obligations"], ["consumer_impact:cursor-governance"]
            )

    def test_a_candidate_never_reaches_the_activation_rung(self) -> None:
        out, _ = fold(closure("RELEASED_CANDIDATE"), consumer())
        self.assertEqual(out["verdict"], "RELEASED_CANDIDATE")


class ConsumerEntryPoint(unittest.TestCase):
    def test_an_absent_entry_point_is_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            found = cac.consumer_report(Path(tmp), Path(tmp), ["--verify"])
        self.assertEqual(found["status"], "UNRESOLVED")

    def test_output_that_is_not_the_consumer_report_is_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            entry = Path(tmp) / cac.CONSUMER_ENTRYPOINT
            entry.parent.mkdir(parents=True)
            entry.write_text("import json\nprint(json.dumps({'schema': 'other'}))\n")
            found = cac.consumer_report(Path(tmp), Path(tmp), ["--verify"])
            self.assertEqual(found["status"], "UNRESOLVED")
            body = {"schema": cac.CONSUMER_REPORT_SCHEMA, "status": "CURRENT"}
            entry.write_text(f"import json\nprint(json.dumps({body!r}))\n")
            found = cac.consumer_report(Path(tmp), Path(tmp), ["--verify"])
            self.assertEqual(found["status"], "CURRENT")

    def test_the_flag_takes_one_checkout_per_named_consumer(self) -> None:
        self.assertEqual(cac._consumers(["cg=/x"]), {"cg": Path("/x")})
        for bad in (["cg"], ["=x"], ["cg=/x", "cg=/y"]):
            with self.assertRaises(cac.InputError):
                cac._consumers(bad)

    def test_requiring_activation_without_a_consumer_is_unresolved(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            subject = Path(tmp) / "s.json"
            subject.write_text(json.dumps({"schema": cac.SUBJECT_SCHEMA}))
            code = cac.main(
                ["--checkout", tmp, "--subject", str(subject), "--require", "activated"]
            )
        self.assertEqual(code, 2)


if __name__ == "__main__":
    unittest.main()
