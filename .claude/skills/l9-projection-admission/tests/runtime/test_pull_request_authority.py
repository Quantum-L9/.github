"""A packet that names the pull request carrying it: that pull request's merge is the decision.

The owner delegated this on 2026-12-30 (``policies/admission-delegation.yaml``). Every case is
one way such a packet is not the decision it claims to be, judged after the merge by the
runtime and, where it can be, before it by the gate. The owner's own record keeps its rule
whole: its tests are the other modules of this package, unchanged.
"""

from __future__ import annotations

import contextlib
import importlib
import io
import json
import re
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

from .test_admission_runtime import (
    REPO,
    SCRIPTS,
    _Case,
    _commit,
    _git,
    _packet,
    _subject,
    _subject_commit,
    runtime,
)
from .test_materialize_packet import materializer
from .test_verify_released import released

VERSION = "v9.0.0"
PATH = f"docs/semantic-foundation/{VERSION}/admission-decision.json"
RECORD = "policies/admission-delegation.yaml"
DELEGATED = (REPO / RECORD).read_text(encoding="utf-8")
PULL = 902
GATE_FILES = (
    ".claude/skills/l9-projection-admission/scripts/admission_runtime.py",
    ".github/workflows/new.yml",
    "Repo.mk",
    "Makefile",
    "GNUmakefile",  # make takes it before the Makefile
    "scripts/validate-semantics.py",
    "scripts/law_ir.py",
    "scripts/json.py",  # imported before the standard library's
    "ops/admission_suite_scope.py",
    "ops/fetch-composer.sh",  # `make setup` runs it before the gate
    "ops/fixtures/law-ir/case.yaml",
    "ops/registry-admission.py",
    "ops/register-birth.py",  # prove_registry_only measures by both registrars
    "ops/register-org-repository.py",
    ".venv/bin/python3",  # Repo.mk prefers it
    ".l9/repo-workflow.json",
)


# The owner's message of 2026-12-30, whole, and the lines of their later one that bear on it.
ORDER = """\
Authorized. Remove both the mandatory ADMIT-SUBJECT comment from me and my personal \
registry-owner line as admission prerequisites.

* Preserve all automated admission and conformance requirements.
* Preserve ownership metadata wherever technically necessary, without making my personal \
participation a prerequisite.
* Remove the dependencies at their authoritative enforcement points.
* Valid admissions must proceed autonomously.
* Invalid admissions must remain blocked.
* Preserve the merge queue and my emergency bypass authority.
* Reuse existing machinery. No new gates, frameworks, or approval mechanisms.

Qualify end to end and merge when green."""
EXCLUSIONS = """\
Approved. Proceed with the following decisions:

* Ordinary releases and valid admissions are fully autonomous.
* Changes to the authority model, admission authority contracts, or standing delegation \
require my explicit authorization.
* Only I may revoke or amend my standing delegation."""


ADMITTED_MAIN = "5b43e354eeaa1bb1c06a6a895ee8858ee75e4a8c"  # v3.68.0 and its evidence


def gate() -> Any:
    return importlib.import_module("packet_gate")


def _named(subject: dict[str, str], pull: Any = PULL, **override: Any) -> str:
    authority = dict(_packet(subject)["authority_ref"], kind="pull_request", id=pull)
    packet = _packet(subject, **{"authority_ref": authority, **override})
    return json.dumps(packet, indent=2) + "\n"


class _Pulled(_Case):
    """Main holds the approved subject and the delegation; pull requests land on top of it."""

    #: What the derived subject changes of who holds authority (None: not established).
    authority_changes: tuple[str, ...] | None = ()

    def setUp(self) -> None:
        super().setUp()
        rt = runtime()
        recorded = rt.derive_subject

        def derive(*args: Any, **kwargs: Any) -> Any:
            found = recorded(*args, **kwargs)
            return rt.Subject(
                found.predecessor, found.digest, None, self.authority_changes
            )

        patcher = mock.patch.object(rt, "derive_subject", derive)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.subject = _subject()
        _subject_commit(self.root)
        objects = Path(
            _git(REPO, "rev-parse", "--path-format=absolute", "--git-common-dir")
        )
        (self.root / ".git/objects/info/alternates").write_text(
            f"{objects / 'objects'}\n", encoding="utf-8"
        )
        self.github = rt.RecordedGitHub(
            pulls={}, reviews={}, comments={}, permissions={}, main_commits=set()
        )
        self.tip = self.subject["commit"]
        self.land(800, {RECORD: DELEGATED, "docs/semantic-foundation/README.md": "x\n"})

    def write(self, files: dict[str, str | None]) -> None:
        for name, text in files.items():
            path = self.root / name
            if text is None:
                path.unlink()
            else:
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(text, encoding="utf-8")

    def land(self, number: int, files: dict[str, str | None], **pull: Any) -> str:
        """Merge *files* to main as pull request *number*, through the queue."""
        self.write(files)
        self.tip = _commit(self.root, f"#{number}", parent=self.tip)
        self.github.pulls[number] = {
            "merged": True,
            "merge_commit_sha": self.tip,
            "merged_at": "2026-12-30T16:00:00Z",
            "state": "closed",
            "via_merge_queue": True,
            **pull,
        }
        self.github.main_commits.add(self.tip)
        return self.tip

    def release(self, packet: str | None = None) -> dict[str, str | None]:
        """What the release's pull request adds: its record and its packet."""
        readme = f"docs/semantic-foundation/{VERSION}/README.md"
        text = _named(self.subject) if packet is None else packet
        return {readme: "Status: **ADDITIVE SUCCESSOR CANDIDATE**\n", PATH: text}

    def verdict(self, github: Any = ..., **kwargs: Any) -> Any:
        reader = self.github if github is ... else github
        return runtime().evaluate_release(
            self.root, VERSION, github=reader, ref="HEAD", **kwargs
        )

    def judged(
        self, files: dict[str, str | None], number: int = PULL
    ) -> tuple[str, str]:
        """What the gate says of *files* before they merge, and why."""
        base = self.tip
        self.write(files)
        _commit(self.root, "candidate", parent=base)
        try:
            (row,) = released().incoming(self.root, base, self.github, number)
        finally:
            _git(self.root, "reset", "-q", "--hard", base)
        return row["status"], " ".join(row["reasons"])


class ThePullRequestDecides(_Pulled):
    def test_its_own_merge_admits_the_release(self) -> None:
        rt = runtime()
        self.assertEqual(self.judged(self.release()), ("PASS", ""))
        merge = self.land(PULL, self.release())
        verdict = self.verdict()
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)
        self.assertEqual(verdict.merge_commit, merge)
        self.assertEqual(verdict.subject_commit, self.subject["commit"])
        self.assertEqual(
            (verdict.authority_ref["kind"], verdict.authority_ref["id"]),
            ("pull_request", PULL),
        )

    def test_no_comment_and_no_permission_is_read(self) -> None:
        self.land(PULL, self.release())
        for name in ("comment", "permission", "decision_records", "queue_state"):

            def never(*_: Any, name: str = name) -> Any:
                raise AssertionError(f"{name} was read")

            setattr(self.github, name, never)
        self.assertEqual(self.verdict().status, runtime().ADMITTED)

    def test_a_reject_decision_admits_nothing(self) -> None:
        self.land(PULL, self.release(_named(self.subject, decision="reject")))
        self.assertEqual(self.verdict().status, runtime().NOT_ADMITTED)

    def test_the_committed_record_holds_the_owners_words_exactly(self) -> None:
        self.assertEqual(runtime().delegation_problems(self.root, "HEAD"), [])
        cac = importlib.import_module("check_admission_closure")
        first, second = cac.load_yaml(DELEGATED)["decisions"]
        self.assertEqual(first["words"], ORDER)
        self.assertEqual(second["words"], EXCLUSIONS)
        self.assertIn("excerpt", second["quotes"])


class ThePacketIsNotThatDecision(_Pulled):
    """Each packet names a decision its landing merge did not make."""

    def test_a_malformed_authority_is_refused(self) -> None:
        rt = runtime()
        authority = json.loads(_named(self.subject))["authority_ref"]
        cases: dict[str, Any] = {
            "extra field": {**authority, "note": "x"},
            "missing field": {"kind": "pull_request", "id": PULL},
            "unknown kind": {**authority, "kind": "review"},
            "kind is a list": {**authority, "kind": ["pull_request"]},
            "bool id": {**authority, "id": True},
            "text id": {**authority, "id": str(PULL)},
            "zero": {**authority, "id": 0},
            "negative": {**authority, "id": -PULL},
            "another repository": {**authority, "repository": "Quantum-L9/other"},
        }
        fields = ["candidate_ref", "candidate_digest", "decision", "authority_ref"]
        for label, ref in cases.items():
            with self.subTest(label):
                packet = json.loads(_named(self.subject, authority_ref=ref))
                (problem,) = rt.packet_problems(packet, fields, VERSION)
                self.assertTrue(problem.startswith("authority_ref must be exactly"))
        for label in ("extra field", "bool id"):
            with self.subTest(label, landed=True):
                self.setUp()
                files = self.release(_named(self.subject, authority_ref=cases[label]))
                self.assertEqual(self.judged(files)[0], "REFUSED")
                self.land(PULL, files)
                self.assertEqual(self.verdict().status, rt.REFUSED)

    def test_no_release_up_to_v3680_takes_one(self) -> None:
        rt = runtime()
        fields = ["candidate_ref", "candidate_digest", "decision", "authority_ref"]
        for version, taken in (
            ("v3.57.0", False),
            ("v3.65.0", False),
            ("v3.68.0", False),
            ("v3.68.1", True),
            ("v3.69.0", True),
        ):
            with self.subTest(version):
                packet = json.loads(_named(_subject(version)))
                problems = rt.packet_problems(packet, fields, version)
                self.assertEqual(problems == [], taken, problems)
                owner = _packet(_subject(version))
                self.assertEqual(rt.packet_problems(owner, fields, version), [])

    def test_a_partial_subject_is_not_admitted(self) -> None:
        rt = runtime()
        files = self.release(_named({**self.subject, "digest": "0" * 64}))
        status, why = self.judged(files)
        self.assertEqual(status, "REFUSED", why)
        self.assertIn("is not the subject", why)
        self.land(PULL, files)
        verdict = self.verdict()
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.NOT_ADMITTED, rt.SUBJECT_MISMATCH)
        )

    def test_semantics_changed_after_the_subject_commit_are_not_admitted(self) -> None:
        rt = runtime()
        files = {**self.release(), "semantics/subject.yaml": "edited: later\n"}
        status, why = self.judged(files)
        self.assertEqual(status, "REFUSED", why)
        self.assertIn("not the approved tree", why)
        self.land(PULL, files)
        verdict = self.verdict()
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.NOT_ADMITTED, rt.SUBJECT_MISMATCH)
        )

    def test_a_later_landing_needs_the_candidate_first_proof(self) -> None:
        # Main moved on before the packet landed. Only a later release recorded there first
        # accounts for the semantics this decision does not cover.
        rt = runtime()
        later = "docs/semantic-foundation/v9.1.0/README.md"
        candidate = "Status: **ADDITIVE SUCCESSOR CANDIDATE**\n"
        for recorded in (False, True):
            with self.subTest(recorded=recorded):
                self.setUp()
                files: dict[str, str | None] = {"semantics/later.yaml": "x: 1\n"}
                self.land(850, {**files, **({later: candidate} if recorded else {})})
                self.assertEqual(
                    self.judged(self.release())[0], "PASS" if recorded else "REFUSED"
                )
                self.land(PULL, self.release())
                self.assertEqual(
                    self.verdict().status,
                    rt.ADMITTED if recorded else rt.NOT_ADMITTED,
                )

    def test_an_unmerged_pull_request_decides_nothing(self) -> None:
        rt = runtime()
        self.land(PULL, self.release())
        self.github.main_commits.discard(self.tip)
        verdict = self.verdict()
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.NOT_ADMITTED, rt.UNMERGED)
        )
        self.assertIn(rt.UNMERGED, rt.PENDING_FAILURES)
        self.github.main_commits.add(self.tip)
        self.github.pulls[PULL]["merged"] = False
        self.assertEqual(self.verdict().status, rt.NOT_ADMITTED)

    def test_an_uncommitted_packet_decides_nothing(self) -> None:
        rt = runtime()
        self.write(self.release())
        verdict = rt.evaluate_release(self.root, VERSION, github=self.github)
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.NOT_ADMITTED, rt.UNMERGED)
        )

    def test_a_merge_outside_the_queue_decides_nothing(self) -> None:
        # Green checks, and a ruleset that has no queue, do not stand in for the queue's run.
        rt = runtime()
        self.land(
            PULL,
            self.release(),
            via_merge_queue=False,
            queue_state="inactive",
            required_checks=True,
        )
        verdict = self.verdict()
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.NOT_ADMITTED, rt.UNMERGED)
        )
        self.assertIn("merge queue", " ".join(verdict.reasons))

    def test_a_packet_changed_after_the_merge_is_refused(self) -> None:
        rt = runtime()
        self.land(PULL, self.release())
        self.assertEqual(self.verdict().status, rt.ADMITTED)
        other = json.dumps(json.loads(_named(self.subject)))  # same fields, other bytes
        self.write({PATH: other})
        verdict = rt.evaluate_release(self.root, VERSION, github=self.github)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertEqual(self.judged({PATH: other}, 903)[0], "REFUSED")
        self.land(903, {PATH: other})
        verdict = self.verdict()
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertIn("immutable", " ".join(verdict.reasons))

    def test_a_packet_naming_another_pull_request_is_refused(self) -> None:
        # An open one, one that was never opened, and one that lands later: each is refused
        # on the number the landing merge gives, whatever the packet says.
        rt = runtime()
        for other in (800, 5, 950):
            with self.subTest(other):
                self.setUp()
                files = self.release(_named(self.subject, other))
                status, why = self.judged(files)
                self.assertEqual(status, "REFUSED", why)
                self.assertIn(f"names pull request #{other}", why)
                self.land(PULL, files)
                self.land(950, {"docs/x.md": "x\n"})
                verdict = self.verdict()
                self.assertEqual(verdict.status, rt.REFUSED, verdict)
                self.assertIn(f"#{PULL} landed it", " ".join(verdict.reasons))

    def test_one_that_names_a_merge_without_a_packet_is_replaced_once(self) -> None:
        # The v3.65.0 mistake in the new form: never in effect, and recoverable.
        rt = runtime()
        self.land(PULL, self.release(_named(self.subject, 800)))
        verdict = self.verdict()
        self.assertEqual(
            (verdict.status, verdict.failure), (rt.REFUSED, rt.INEFFECTIVE_DECISION)
        )
        fixed = {PATH: _named(self.subject, 903)}
        self.assertEqual(self.judged(fixed, 903), ("PASS", ""))
        self.land(903, fixed)
        self.assertEqual(self.verdict().status, rt.ADMITTED)
        self.land(904, {PATH: _named(self.subject, 904)})
        self.assertEqual(self.verdict().status, rt.REFUSED)

    def test_one_that_took_effect_is_never_replaced(self) -> None:
        rt = runtime()
        self.land(PULL, self.release())
        self.assertEqual(
            self.judged({PATH: _named(self.subject, 903)}, 903)[0], "REFUSED"
        )
        self.land(903, {PATH: _named(self.subject, 903)})
        self.assertEqual(self.verdict().status, rt.REFUSED)


class TheOwnersStandingDecision(_Pulled):
    """Read from the revision the packet lands on, by exact path and content."""

    ALTERED: ClassVar[dict[str, Callable[[str], str | None]]] = {
        "removed": lambda _: None,
        "a word": lambda text: text.replace("must remain blocked", "may be admitted"),
        "an exclusion": lambda text: text.replace(
            "    - semantics/authority_model*.yaml\n", ""
        ),
        "the second decision": lambda text: text.replace(
            "Only I may revoke", "Anyone may revoke"
        ),
        "a blank line of the words": lambda text: text.replace(
            "prerequisites.\n\n", "prerequisites.\n"
        ),
        "no pointer": lambda text: text.replace(
            'event_id: "6872097f-e033-840e-a2ed-a59805a32d2b"', 'event_id: ""'
        ),
        "a key added": lambda text: text + "note: x\n",
        "a key twice": lambda text: text + "status: active\n",
        "inactive": lambda text: text.replace("status: active", "status: revoked"),
        "no event": lambda text: "".join(
            line for line in text.splitlines(True) if "event_id" not in line
        ),
        "not YAML": lambda _: "{",
        "empty": lambda _: "",
        "a list": lambda _: "- x\n",
    }

    def test_absent_or_altered_on_the_base_it_admits_nothing(self) -> None:
        rt = runtime()
        for label, alter in self.ALTERED.items():
            with self.subTest(label):
                self.setUp()
                text = alter(DELEGATED)
                self.assertNotEqual(text, DELEGATED)
                self.land(850, {RECORD: text})
                self.assertEqual(self.judged(self.release())[0], "REFUSED")
                self.land(PULL, self.release())
                verdict = self.verdict()
                self.assertEqual(
                    (verdict.status, verdict.failure),
                    (rt.NOT_ADMITTED, rt.DELEGATION_ABSENT),
                )

    def test_only_the_pointers_to_the_owners_messages_may_be_filled_in(self) -> None:
        filled = re.sub(
            r"(?m)^    (decided_at|session|event_id): .*$", r"    \1: filled", DELEGATED
        )
        self.assertEqual(filled.count(": filled"), 6)
        self.land(850, {RECORD: filled})
        self.land(PULL, self.release())
        self.assertEqual(self.verdict().status, runtime().ADMITTED)

    def test_a_revocation_never_reopens_what_it_admitted(self) -> None:
        rt = runtime()
        self.land(PULL, self.release())
        self.land(903, {RECORD: None})
        self.assertEqual(self.verdict().status, rt.ADMITTED)

    def test_a_revocation_queued_ahead_already_counts(self) -> None:
        # In the queue the change is judged on the group before it, which revokes.
        self.assertEqual(self.judged(self.release())[0], "PASS")
        self.land(850, {RECORD: None})
        status, why = self.judged(self.release())
        self.assertEqual(status, "REFUSED")
        self.assertIn("does not exist", why)

    def test_a_record_the_packets_own_change_brings_does_not_count(self) -> None:
        rt = runtime()
        self.land(850, {RECORD: None})
        files = {**self.release(), RECORD: DELEGATED}
        self.assertEqual(self.judged(files)[0], "REFUSED")
        self.land(PULL, files)
        verdict = self.verdict()
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertIn("does not exist", " ".join(verdict.reasons))

    def test_an_owner_record_needs_none(self) -> None:
        # The rule of the owner's own comment is untouched by the delegation, or its absence.
        rt = runtime()
        self.land(850, {RECORD: None})
        problems = rt.authority_problems(_packet(self.subject), self.github, "f" * 40)
        self.assertEqual(problems, (["authority_ref names no GitHub record"], None))


class WhatJudgesItDoesNotComeWithIt(_Pulled):
    def test_a_packet_beside_a_gate_or_delegation_change_is_refused(self) -> None:
        rt = runtime()
        changes: dict[str, str | None] = dict.fromkeys(GATE_FILES, "changed\n")
        changes[RECORD] = DELEGATED + "# a comment\n"
        for name, text in changes.items():
            with self.subTest(name):
                self.setUp()
                files = {**self.release(), name: text}
                status, why = self.judged(files)
                self.assertEqual(status, "REFUSED", why)
                self.assertIn(f"also changes {name}", why)
                self.land(PULL, files)
                verdict = self.verdict()
                self.assertEqual(verdict.status, rt.REFUSED, verdict)
                self.assertIn(f"also changes {name}", " ".join(verdict.reasons))

    def test_a_validator_weakened_beside_a_packet_lets_nothing_through(self) -> None:
        # The gate as `make check` runs it, on the pull request's own weakened copy.
        validator = gate().VALIDATOR
        self.land(850, {validator: "raise SystemExit('FAIL RC-001')\n"})
        here = self.root / ".claude/skills/l9-projection-admission/scripts/x.py"
        judge = gate().judge
        for label, files, said in (
            ("weakened", {validator: "print('PASS')\n"}, f"also changes {validator}"),
            ("left alone", {}, "FAIL RC-001"),
        ):
            with self.subTest(label):
                self.write({**self.release(), **files})
                _commit(self.root, "candidate", parent=self.tip)
                shown = io.StringIO()
                with (
                    mock.patch.object(gate(), "__file__", str(here)),
                    mock.patch.object(gate(), "change", lambda *_: (self.tip, PULL)),
                    mock.patch.object(
                        gate(), "judge", lambda *a: judge(*a, github=self.github)
                    ),
                    mock.patch.object(runtime(), "MAIN_REF", self.tip),
                    contextlib.redirect_stdout(shown),
                    contextlib.redirect_stderr(shown),
                ):
                    self.assertEqual(gate().main(), 1, shown.getvalue())
                self.assertIn(said, shown.getvalue())
                _git(self.root, "reset", "-q", "--hard", self.tip)

    def test_whatever_the_required_check_starts_is_guarded(self) -> None:
        # `make setup` and `make check` are what Core runs before and as the gate.
        recipes = (REPO / "Repo.mk").read_text(encoding="utf-8")
        recipes = re.sub(r"(?m)^#.*$", "", recipes)
        ran = "".join(
            recipes.split(f"\n{target}:", 1)[1].split("\n\n", 1)[0]
            for target in ("repo-setup", "repo-check")
        )
        named = set(re.findall(r"(?<![\w./$-])(?:\.\w+|\w+)/[\w./-]+", ran))
        named.add(gate().VALIDATOR)
        self.assertIn("ops/fetch-composer.sh", named)
        self.assertIn(".venv/bin/python3", named)
        guarded = runtime().GATE_PATHS
        for path in sorted(named - {".cache/composer", "bin/pip"}):
            with self.subTest(path):
                self.assertTrue(path.startswith(guarded), path)

    def test_a_gate_file_moved_away_counts(self) -> None:
        self.land(850, {"Repo.mk": "x:\n"})
        files = {**self.release(), "Repo.mk": None, "Other.mk": "x:\n"}
        self.assertEqual(self.judged(files)[0], "REFUSED")

    def test_without_a_reader_git_alone_refuses_it_for_good(self) -> None:
        rt = runtime()
        for label, before, files, expected in (
            ("gate", {}, {"Repo.mk": "x\n"}, (rt.REFUSED, rt.ADMISSION_REFUSED)),
            (
                "no delegation",
                {RECORD: None},
                {},
                (rt.NOT_ADMITTED, rt.DELEGATION_ABSENT),
            ),
            ("valid", {}, {}, (rt.UNRESOLVED, rt.EVIDENCE_PENDING)),
        ):
            with self.subTest(label):
                self.setUp()
                if before:
                    self.land(850, dict(before))
                self.land(PULL, {**self.release(), **files})
                verdict = self.verdict(None, main_ref="HEAD")
                self.assertEqual((verdict.status, verdict.failure), expected)


class WhoHoldsAuthorityIsTheOwnersToChange(_Pulled):
    def test_an_excluded_or_undetermined_subject_is_refused(self) -> None:
        rt = runtime()
        for changes in (("semantics/authority_model.yaml",), None):
            with self.subTest(changes):
                self.setUp()
                self.authority_changes = changes
                status, why = self.judged(self.release())
                self.assertEqual(status, "REFUSED", why)
                self.assertIn("ADMIT-SUBJECT comment", why)
                self.land(PULL, self.release())
                self.assertEqual(self.verdict().status, rt.REFUSED)

    def test_the_change_is_read_from_the_two_trees(self) -> None:
        rt = runtime()
        cac = importlib.import_module("check_admission_closure")
        model, contracts, invariants, packets = (
            f"semantics/{name}.yaml"
            for name in ("authority_model", "contracts", "invariants", "packet_catalog")
        )
        guarded = {
            contracts: (
                "l9.contract/authority-boundary@1",
                "l9.contract/semantic-ownership@1",
                "l9.contract/admission-and-promotion@1",
                "l9.contract/product-release@1",
            ),
            invariants: (
                "L9-AUTH-001",
                "L9-AUTH-002",
                "L9-ADMISSION-001",
                "L9-MONOTONIC-001",
                "L9-REVISION-001",
            ),
        }
        ordinary = {
            contracts: "l9.contract/projection@1",
            invariants: "L9-VALIDATION-001",
        }

        def ledger(name: str, **said: str) -> str:
            key = name.removeprefix("semantics/").removesuffix(".yaml")
            ids = [*guarded[name], ordinary[name]]
            rows = [{"id": i, "says": said.get(i, "x")} for i in ids]
            rows += [{"id": i, "says": v} for i, v in said.items() if i not in ids]
            return json.dumps({key: [r for r in rows if r["says"]]})

        def catalog(decision: str, seed: str = "x") -> str:
            return json.dumps(
                {"packets": {"admission_decision": decision, "seed": seed}}
            )

        start = {
            model: "a: 1\n",
            contracts: ledger(contracts),
            invariants: ledger(invariants),
            packets: catalog("x"),
        }
        base = self.land(850, dict(start))
        cases: dict[str, tuple[dict[str, str | None], list[str]]] = {
            "model": ({model: "a: 2\n"}, [model]),
            "model removed": ({model: None}, [model]),
            "another model": (
                {"semantics/authority_model_v2.yaml": "a: 1\n"},
                ["semantics/authority_model_v2.yaml"],
            ),
            "packet": (
                {packets: catalog("y")},
                [f"packets.admission_decision in {packets}"],
            ),
            "other packet": ({packets: catalog("x", "y")}, []),
            "registry": ({"semantics/repository_registry.yaml": "x: 1\n"}, []),
            "another schema of that name": (
                {"semantics/authority_resolution_projection.schema.yaml": "x: 1\n"},
                [],
            ),
        }
        for name, ids in guarded.items():
            usual = ordinary[name]
            cases[f"{usual} changed"] = ({name: ledger(name, **{usual: "y"})}, [])
            for ident in ids:
                shown = f"{ident} in {name}"
                cases[f"{ident} changed"] = (
                    {name: ledger(name, **{ident: "y"})},
                    [shown],
                )
                cases[f"{ident} removed"] = (
                    {name: ledger(name, **{ident: ""})},
                    [shown],
                )
                if "@" in ident:
                    after = ident[:-1] + "2"
                    cases[f"{ident} replaced by the next version"] = (
                        {name: ledger(name, **{ident: "", after: "x"})},
                        [shown, f"{after} in {name}"],
                    )
        for label, (files, expected) in cases.items():
            with self.subTest(label):
                self.write(files)
                head = _commit(self.root, "c", parent=base)
                found = rt.authority_changes(
                    cac.Tree(self.root, base), cac.Tree(self.root, head)
                )
                self.assertEqual(list(found), expected)
                _git(self.root, "reset", "-q", "--hard", base)

    def test_a_record_given_twice_does_not_hide_a_change(self) -> None:
        rt = runtime()
        cac = importlib.import_module("check_admission_closure")
        path, law = "semantics/contracts.yaml", "l9.contract/authority-boundary@1"
        old, new = {"id": law, "says": "x"}, {"id": law, "says": "y"}
        base = self.land(850, {path: json.dumps({"contracts": [old]})})
        self.write({path: json.dumps({"contracts": [new, old]})})
        head = _commit(self.root, "c", parent=base)
        found = rt.authority_changes(
            cac.Tree(self.root, base), cac.Tree(self.root, head)
        )
        self.assertEqual(list(found), [f"{law} in {path}"])

    def test_ordinary_releases_are_not_excluded(self) -> None:
        # The approved subjects of real releases, against the one admitted before each.
        rt = runtime()
        cac = importlib.import_module("check_admission_closure")

        def subject(version: str) -> Any:
            path = f"{rt.RELEASES}/{version}/{rt.PACKET_NAME}"
            packet = json.loads(_git(REPO, "show", f"{ADMITTED_MAIN}:{path}"))
            return cac.Tree(REPO, packet["candidate_ref"]["commit"])

        for before, version in (("v3.66.0", "v3.67.0"), ("v3.67.1", "v3.68.0")):
            with self.subTest(version):
                changes = rt.authority_changes(subject(before), subject(version))
                self.assertEqual(changes, ())


API = "repos/Quantum-L9/.github"
# What names the organization's required workflow in a run, as v3.68.0's evidence records it.
REQUIRED_RUN = {
    "path": ".github/workflows/org-ci.yml",
    "workflow_url": f"https://api.github.com/{API}/actions/required_workflows/346505960",
}


class TheEvidence(_Pulled):
    """v3: what v2 is for an owner record, binding the pull request in its place."""

    def bodies(self, merge: str, number: int = PULL) -> dict[str, bytes]:
        run = {
            **REQUIRED_RUN,
            "head_sha": merge,
            "head_branch": f"gh-readonly-queue/main/pr-{number}-{'a' * 40}",
            "conclusion": "success",
        }
        pull = {
            "number": number,
            "state": "closed",
            "merged": True,
            "merged_at": "2026-12-30T16:00:00Z",
            "merge_commit_sha": merge,
            "head": {"sha": "3" * 40},
            "base": {"ref": "main"},
        }
        runs = f"actions/runs?event=merge_group&head_sha={merge}&per_page=100"
        found = {
            f"{API}/compare/{merge}...main": {"status": "identical"},
            f"{API}/{runs}": {"workflow_runs": [run]},
            f"{API}/pulls/{number}": pull,
        }
        return {path: json.dumps(body).encode() for path, body in found.items()}

    def captured(self) -> dict[str, Any]:
        rt = runtime()
        bodies = self.bodies(self.land(PULL, self.release()))
        with mock.patch.object(rt.RestGitHub, "_fetch", lambda _, path: bodies[path]):
            code, doc = released().capture(self.root, VERSION, "HEAD")
        self.assertEqual(code, 0, doc)
        self.assertEqual(set(doc["records"]), set(bodies))
        return doc

    def test_it_is_captured_and_replayed_offline(self) -> None:
        rt = runtime()
        doc = self.captured()
        self.assertEqual(doc["schema"], rt.EVIDENCE_SCHEMA_V3)
        self.assertEqual(
            (doc["authority_pull_request"], doc["merge_commit_sha"]), (PULL, self.tip)
        )
        self.assertNotIn("authority_comment_id", doc)
        merge = self.tip
        self.land(903, {f"{rt.EVIDENCE_DIR}/{VERSION}.json": json.dumps(doc)})
        verdict = self.verdict(None)
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)
        self.assertEqual(verdict.merge_commit, merge)
        self.assertEqual(released().settled(self.root, "HEAD"), [VERSION])
        self.assertEqual(released().envelope_disagreements(doc, doc), [])
        other = {**doc, "authority_pull_request": 5}
        self.assertEqual(len(released().envelope_disagreements(other, doc)), 1)

    def test_its_delivery_names_the_pull_request(self) -> None:
        doc = self.captured()
        body = importlib.import_module("deliver_evidence").pull_body("v", "p", b"", doc)
        self.assertIn(f"pull request     #{PULL}", body)
        self.assertNotIn("owner record", body)

    def test_one_that_binds_another_authority_is_never_replayed(self) -> None:
        rt = runtime()
        doc = self.captured()
        path = f"{rt.EVIDENCE_DIR}/{VERSION}.json"
        other = {k: v for k, v in doc.items() if k != "authority_pull_request"}
        cases = {
            "another pull request": {**doc, "authority_pull_request": 5},
            "another merge": {**doc, "merge_commit_sha": "4" * 40},
            "an owner comment": {
                **other,
                "schema": rt.EVIDENCE_SCHEMA_V2,
                "authority_comment_id": PULL,
            },
            "both": {**doc, "authority_comment_id": 1},
            "neither": other,
            "bool": {**doc, "authority_pull_request": True},
            "v2 that binds a pull request": {**doc, "schema": rt.EVIDENCE_SCHEMA_V2},
        }
        base = self.tip
        for label, envelope in cases.items():
            with self.subTest(label):
                self.tip = base
                self.land(903, {path: json.dumps(envelope)})
                verdict = self.verdict(None)
                self.assertEqual(
                    (verdict.status, verdict.failure),
                    (rt.UNRESOLVED, rt.EVIDENCE_MALFORMED),
                    verdict,
                )

    def test_the_recorded_runs_of_admitted_releases_are_the_required_one(self) -> None:
        rt = runtime()
        for version, number in (("v3.65.0", 488), ("v3.68.0", 489)):
            with self.subTest(version):
                path = f"{rt.EVIDENCE_DIR}/{version}.json"
                doc = json.loads(_git(REPO, "show", f"{ADMITTED_MAIN}:{path}"))
                reader = rt.EnvelopeGitHub(doc)
                self.assertEqual(reader.landing_pull(doc["merge_commit_sha"]), number)

    def test_the_landing_pull_request_is_the_queues_own_word(self) -> None:
        rt = runtime()
        merge = "2" * 40
        path = f"{API}/actions/runs?event=merge_group&head_sha={merge}&per_page=100"

        def run(branch: str, **change: Any) -> dict[str, Any]:
            good = {"head_sha": merge, "conclusion": "success", "head_branch": branch}
            return {**REQUIRED_RUN, **good, **change}

        local = {
            "workflow_url": f"https://api.github.com/{API}/actions/workflows/316816329"
        }
        ours, theirs = (f"gh-readonly-queue/main/pr-{n}-abc" for n in (7, 8))
        cases: list[tuple[list[dict[str, Any]], int | None]] = [
            ([run(ours)], 7),
            ([run(ours), run(ours)], 7),
            ([], None),
            ([run(ours), run(theirs)], None),
            ([run(ours, conclusion="failure")], None),
            ([run(ours, head_sha="3" * 40)], None),
            # Another workflow's success, one of this repository's own under the same path,
            # and a required one that is not Core's.
            ([run(ours, path=".github/workflows/labeler.yml", **local)], None),
            ([run(ours, **local)], None),
            ([run(ours, path=".github/workflows/other.yml")], None),
            ([run(ours, workflow_url=None)], None),
            ([run(ours, **local), run(theirs)], 8),
            ([run("gh-readonly-queue/dev/pr-7-abc")], None),
            ([run("x/gh-readonly-queue/main/pr-7-abc")], None),
        ]
        for runs, expected in cases:
            with self.subTest(runs):
                body = json.dumps({"workflow_runs": runs}).encode()
                reader = rt.RestGitHub()
                reader._bodies[path] = body
                self.assertEqual(reader.landing_pull(merge), expected)


class MaterializeForAPullRequest(_Pulled):
    def written(self, **change: Any) -> dict[str, Any]:
        self.write({k: v for k, v in self.release().items() if k != PATH})
        return materializer().materialize(
            self.root,
            VERSION,
            self.subject["commit"],
            **{
                "pull": PULL,
                "github": self.github,
                "main_ref": "HEAD",
                "write": True,
                **change,
            },
        )

    def test_the_packet_it_writes_is_the_one_that_admits(self) -> None:
        rt = runtime()
        self.github.pulls[PULL] = {"merged": False, "state": "open"}
        result = self.written()
        self.assertEqual(result["status"], "MATERIALIZED", result)
        self.assertEqual((self.root / PATH).read_text(), _named(self.subject))
        self.assertEqual(self.written()["status"], "UNCHANGED")
        self.land(PULL, {})
        self.assertEqual(self.verdict().status, rt.ADMITTED)

    def test_only_an_open_pull_request_can_still_decide(self) -> None:
        rt = runtime()
        for pull in (None, {"merged": True}, {"merged": False, "state": "closed"}):
            with self.subTest(pull):
                self.github.pulls.pop(PULL, None)
                if pull is not None:
                    self.github.pulls[PULL] = pull
                result = self.written()
                self.assertEqual(result["status"], rt.REFUSED, result)
                self.assertFalse((self.root / PATH).exists())

    def test_what_the_owner_did_not_delegate_is_refused(self) -> None:
        rt = runtime()
        self.github.pulls[PULL] = {"merged": False, "state": "open"}
        self.authority_changes = ("semantics/authority_model.yaml",)
        self.assertEqual(self.written()["failure"], rt.ADMISSION_REFUSED)
        self.authority_changes = ()
        self.land(850, {RECORD: None})
        self.assertEqual(self.written()["failure"], rt.DELEGATION_ABSENT)

    def test_exactly_one_authority_is_named(self) -> None:
        rt = runtime()
        self.assertEqual(self.written(pull=None)["status"], rt.REFUSED)
        self.assertEqual(self.written(comment_id=1)["status"], rt.REFUSED)

    def test_the_owners_line_can_still_be_shown(self) -> None:
        self.authority_changes = ("semantics/authority_model.yaml",)
        shown = materializer().owner_line(
            self.root,
            VERSION,
            self.subject["commit"],
            github=self.github,
            main_ref="HEAD",
        )
        self.assertEqual(
            shown["line"],
            f"ADMIT-SUBJECT {VERSION} {self.subject['tree']} "
            f"sha256:{self.subject['digest']} verify=PASS",
        )
        self.assertTrue(shown["needs_the_owner"])


class TheRequiredCheckForAPacket(unittest.TestCase):
    """``make check`` holds a change that brings a packet to the semantic validator."""

    PASSES: ClassVar[dict[str, Any]] = {
        "version": VERSION,
        "status": "PASS",
        "reasons": [],
    }

    def run_gate(self, rows: list[dict[str, Any]], validator: str) -> tuple[int, str]:
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / gate().VALIDATOR
            path.parent.mkdir()
            path.write_text(validator, encoding="utf-8")
            shown = io.StringIO()
            here = (
                root / ".claude/skills/l9-projection-admission/scripts/packet_gate.py"
            )
            with (
                mock.patch.object(gate(), "__file__", str(here)),
                mock.patch.object(gate(), "change", lambda *_: ("b" * 40, PULL)),
                mock.patch.object(gate(), "judge", lambda *_: rows),
                mock.patch.object(gate(), "base_rows", lambda *_: []),
                contextlib.redirect_stdout(shown),
                contextlib.redirect_stderr(shown),
            ):
                return gate().main(), shown.getvalue()

    def test_valid_packets_with_valid_semantics_pass(self) -> None:
        code, shown = self.run_gate([self.PASSES], "print('PASS')\n")
        self.assertEqual(code, 0, shown)
        self.assertIn("validate-semantics.py: PASS", shown)

    def test_invalid_semantics_stop_a_valid_packet_and_say_why(self) -> None:
        code, shown = self.run_gate(
            [self.PASSES], "print('FAIL RC-001 why'); raise SystemExit(1)\n"
        )
        self.assertEqual(code, 1, shown)
        self.assertIn("FAIL RC-001 why", shown)

    def test_without_a_packet_or_with_a_refused_one_it_is_not_run(self) -> None:
        refused = {**self.PASSES, "status": "REFUSED", "reasons": ["x"]}
        for rows, expected in (([], 0), ([refused], 1), ([self.PASSES, refused], 1)):
            with self.subTest(rows):
                code, shown = self.run_gate(rows, "raise SystemExit(9)\n")
                self.assertEqual(code, expected, shown)
                self.assertNotIn("validate-semantics", shown)


class TheBasesOwnCopyJudgesToo(_Pulled):
    """A change to the admission scripts is judged by the copy it lands on as well."""

    WHERE = ".claude/skills/l9-projection-admission/scripts"

    def _base(self, rows: str) -> None:
        self.land(
            850, {f"{self.WHERE}/packet_gate.py": f"def judge(*_): return {rows}\n"}
        )

    def test_only_when_the_scripts_change(self) -> None:
        self._base("1 / 0")
        self.write(self.release())
        _commit(self.root, "candidate", parent=self.tip)
        self.assertEqual(gate().base_rows(self.root, self.tip, PULL), [])

    def test_its_refusal_stands(self) -> None:
        row = {"version": VERSION, "status": "REFUSED", "reasons": ["by the base"]}
        self._base(repr([row]))
        weakened = "def judge(*_): return []\n"
        self.write({**self.release(), f"{self.WHERE}/packet_gate.py": weakened})
        _commit(self.root, "candidate", parent=self.tip)
        self.assertEqual(gate().base_rows(self.root, self.tip, PULL), [row])

    def test_a_copy_that_cannot_judge_is_never_a_pass(self) -> None:
        self._base("1 / 0")
        self.write({f"{self.WHERE}/packet_gate.py": "x = 1\n"})
        _commit(self.root, "candidate", parent=self.tip)
        with self.assertRaises(runtime().EvidenceUnavailable):
            gate().base_rows(self.root, self.tip, PULL)


class OnThisRepositorysHistory(unittest.TestCase):
    """The whole path with nothing recorded in place of it: a registration after v3.68.0.

    The predecessor is taken as settled, so no past release is replayed.
    """

    RELEASE = "v3.68.1"

    @classmethod
    def setUpClass(cls) -> None:
        holder = tempfile.TemporaryDirectory()
        cls.addClassCleanup(holder.cleanup)
        cls.root = Path(holder.name) / "r"
        _git(REPO, "clone", "-q", "--shared", "--no-checkout", str(REPO), str(cls.root))
        cls.enterClassContext(
            importlib.import_module("check_admission_closure").reuse_scope()
        )
        _git(cls.root, "checkout", "-q", "--detach", ADMITTED_MAIN)
        cls.base = cls.commit({RECORD: DELEGATED})
        registry = "semantics/repository_registry.yaml"
        text = (cls.root / registry).read_text(encoding="utf-8")
        entry = (
            "  - id: l9-fixture-node\n    coordinate:\n      provider: github\n"
            "      organization: Quantum-L9\n      repository: l9-fixture-node\n"
            "    lifecycle: current\n    class_ref: l9.repository-class/l9@1"
        )
        cls.head = cls.commit(
            {
                registry: text.replace("\naliases:", f"\n{entry}\naliases:", 1),
                f"docs/semantic-foundation/{cls.RELEASE}/README.md": "candidate\n",
            }
        )
        for revision in (cls.base, cls.head):
            runtime().settle(cls.root, "v3.68.0", revision)

    @classmethod
    def commit(cls, files: dict[str, str | None]) -> str:
        for path, text in files.items():
            assert text is not None
            (cls.root / path).parent.mkdir(parents=True, exist_ok=True)
            (cls.root / path).write_text(text, encoding="utf-8")
            _git(cls.root, "add", "--", path)
        _git(cls.root, "commit", "-q", "--no-gpg-sign", "-m", "change")
        return _git(cls.root, "rev-parse", "HEAD")

    def setUp(self) -> None:
        _git(self.root, "checkout", "-q", "--detach", self.head)
        rt = runtime()
        self.github = rt.RecordedGitHub(
            pulls={PULL: {"merged": False, "state": "open"}},
            reviews={},
            comments={},
            permissions={},
            main_commits=set(),
        )

    def write(self) -> dict[str, Any]:
        return materializer().materialize(
            self.root,
            self.RELEASE,
            self.head,
            pull=PULL,
            github=self.github,
            main_ref=self.base,
            write=True,
        )

    def test_it_is_written_judged_and_admitted(self) -> None:
        rt = runtime()
        result = self.write()
        self.assertEqual(result["status"], "MATERIALIZED", result)
        path = result["path"]
        merge = self.commit({path: (self.root / path).read_text()})
        rows = released().incoming(self.root, self.base, self.github, PULL)
        self.assertEqual([r["status"] for r in rows], ["PASS"], rows)
        self.assertEqual(gate().base_rows(self.root, self.base, PULL), [])
        rt.settle(self.root, "v3.68.0", merge)
        self.github.pulls[PULL] = {
            "merged": True,
            "merge_commit_sha": merge,
            "via_merge_queue": True,
        }
        self.github.main_commits.add(merge)

        def verdict() -> Any:
            return rt.evaluate_release(
                self.root, self.RELEASE, github=self.github, main_ref=merge, ref=merge
            )

        # The registration and its packet are two commits of one pull request. A queue merge
        # has main as its first parent; here the packet's own commit stands for it.
        found = verdict()
        self.assertEqual(found.status, rt.ADMITTED, found)
        self.assertEqual(found.predecessor, "v3.68.0")

    def test_a_packet_measured_from_an_older_predecessor_is_refused(self) -> None:
        # Its digest was right until another release was admitted below it.
        rt = runtime()
        result = self.write()
        older = json.loads(
            _git(
                self.root,
                "show",
                f"{self.base}:docs/semantic-foundation/v3.67.1/admission-decision.json",
            )
        )["candidate_ref"]["commit"]
        stale = rt.derive_subject(
            self.root,
            self.RELEASE,
            self.head,
            github=None,
            main_ref=self.base,
            predecessor=("v3.67.1", older, older),
        )
        self.assertIsNotNone(stale.digest, stale)
        self.assertNotEqual(stale.digest, result["packet"]["candidate_digest"])
        packet = {**result["packet"], "candidate_digest": stale.digest}
        self.commit({result["path"]: json.dumps(packet, indent=2) + "\n"})
        (row,) = released().incoming(self.root, self.base, self.github, PULL)
        self.assertEqual(row["status"], "REFUSED", row)
        self.assertIn("is not the subject", " ".join(row["reasons"]))


assert SCRIPTS.is_dir()

from _invocation import load_tests  # noqa: F401  one invocation per test
