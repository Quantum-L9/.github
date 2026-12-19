"""FND-L7 acceptance tests T1-T9, G1 and G2 for the packet-based admission runtime.

Phase A (campaign foundation-12-10) committed these tests as strict expected failures. The W2
runner (``scripts/admission_runtime.py``) removed every marker but T8's; W4 moved the
decision-prose grammar and the selector mirror into ``scripts/legacy/`` and removed T8's. No
marker remains. The ``xfail`` helper below stays for the recorded rule (test-integrity
policy) should a future gap need one: under pytest it is ``pytest.mark.xfail(strict=True,
raises=...)``, under unittest a ``unittest.expectedFailure`` pinned to the same exception.

The skill's suite command
(``python3 -m unittest discover -s .claude/skills/l9-projection-admission/tests``) collects
this package through ``runtime/__init__.py`` and needs only the standard library.

T1-T9, W3, G1 and G2 pass.

The runtime contract below is a lane-local choice. It is recorded in the FND-L7 PR, and the
wiring may refine it while removing the markers:

``admission_runtime.evaluate_release(checkout, version, *, github, main_ref=None, ref=None) -> Verdict``
    ``Verdict.status`` is one of ADMITTED, NOT_ADMITTED or REFUSED. ``Verdict.reasons`` is a
    list of strings. ``Verdict.legacy_reader_consulted`` is a bool. ``Verdict.verifier_base``
    is the admitted predecessor whose machinery verified the release (``None`` until it
    is resolved).
    ``Verdict.correction_record_required`` is a bool.
``admission_runtime.RecordedGitHub(pulls=..., reviews=..., comments=..., permissions=..., main_commits=...)``
    A recorded REST reader. The runtime reads owner records only through it and never reads
    ``merged_by``.
``admission_runtime.CUTOVER_VERSION`` and ``admission_runtime.LEGACY_READER_PIN``
    ``LEGACY_READER_PIN`` maps ``commit`` and ``files`` (path to sha256) for the frozen legacy
    reader (delta section 6).
``admission_runtime.close_membership(profile, sources) -> Closure``
    ``sources`` is a list of ``{"id", "class", "document", "selectors"}``. ``Closure.status`` is
    RESOLVED or UNRESOLVED and ``Closure.gaps`` lists the reasons. It never raises for
    malformed authority input (G1, G2).
"""

from __future__ import annotations

import base64
import functools
import hashlib
import importlib
import json
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from collections.abc import Callable
from pathlib import Path
from typing import Any
from unittest import mock

SKILL = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL / "scripts"
REPO = Path(__file__).resolve().parents[5]
# main at the v3.56.0 admission, where verify_admission_evidence returned pass for it (W3).
ADMITTING_READER = "34616cf413b55f26e01ff5820be02e227b2bc0a5"
if str(SCRIPTS) not in sys.path:
    sys.path.insert(0, str(SCRIPTS))

PHASE_C = "runtime lands with the FND-L7 wiring"
# The runner is decided once, at import: pytest imports itself before it collects.
UNDER_PYTEST = "pytest" in sys.modules

# The status line of ADR-047 as first recorded (commit 2335a17). Its unquoted
# "The candidate is Quantum-L9/.github#358" is what made the prose verifier refuse an
# admitted release (the ADR-047 class).
ADR047_STATUS = (
    "**Status:** Accepted for semantic-foundation {version}. On 2026-12-11 the repository "
    "owner confirmed admission for the exact subject `ADMIT-SUBJECT {version} {commit} "
    "sha256:{digest} verify=PASS`. The candidate is Quantum-L9/.github#358, head "
    "`5bf26f004e10ac94a59ad84281ad4205775bffa9`."
)

OWNER = (
    "repository-owner"  # a human login with the target-class authority (fixture only)
)
AGENT_APP = {"id": 1, "slug": "claude"}


def runtime() -> Any:
    """The M5 runner. It is absent until the wiring lands, so this raises ModuleNotFoundError today."""
    return importlib.import_module("admission_runtime")


def xfail(
    gap: str, raises: type[BaseException] = ModuleNotFoundError
) -> Callable[[Callable[..., None]], Callable[..., None]]:
    """Strict expected failure for `gap`, pinned to `raises`, under pytest and unittest."""
    reason = f"FND-L7 {gap}: {PHASE_C}"

    def mark(test: Callable[..., None]) -> Callable[..., None]:
        if UNDER_PYTEST:
            import pytest

            return pytest.mark.xfail(strict=True, raises=raises, reason=reason)(test)

        @functools.wraps(test)
        def pinned(self: unittest.TestCase) -> None:
            try:
                test(self)
            except raises:
                raise
            except Exception as exc:  # noqa: BLE001 - any other type must not count
                sys.stderr.write(
                    f"{self.id()}: expected {raises.__name__} ({reason}), got {exc!r}\n"
                )
                return  # an unexpected success, which fails the run

        return unittest.expectedFailure(pinned)

    return mark


# Fixed identity and dates, so the subject commit is the same object in every fixture repo.
_GIT_ENV = {
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-12-11T00:00:00+00:00",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_DATE": "2026-12-11T00:00:00+00:00",
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/nonexistent",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env=_GIT_ENV,
    ).stdout.strip()


def _commit(repo: Path, message: str, parent: str | None = None) -> str:
    """Commit the index with plumbing (no hooks, no signing); return the commit id."""
    _git(repo, "add", "-A")
    tree = _git(repo, "write-tree")
    parents = ["-p", parent] if parent else []
    commit = _git(repo, "commit-tree", "--no-gpg-sign", tree, *parents, "-m", message)
    _git(repo, "update-ref", "HEAD", commit)
    return commit


def _subject_commit(repo: Path, semantics: str = "fixture: approved\n") -> str:
    """The approved subject: one root commit holding ``semantics/``."""
    _git(repo, "init", "--quiet")
    (repo / "semantics").mkdir(exist_ok=True)
    (repo / "semantics" / "subject.yaml").write_text(semantics, encoding="utf-8")
    return _commit(repo, "subject")


@functools.cache
def _approved() -> tuple[str, str]:
    """(commit, semantics tree) of the approved subject, computed once."""
    with tempfile.TemporaryDirectory() as tmp:
        commit = _subject_commit(Path(tmp))
        return commit, _git(Path(tmp), "rev-parse", f"{commit}:semantics")


def _subject(version: str = "v9.0.0") -> dict[str, str]:
    commit, tree = _approved()
    digest = hashlib.sha256(f"subject:{version}".encode()).hexdigest()
    return {"version": version, "commit": commit, "tree": tree, "digest": digest}


def _packet(subject: dict[str, str], **override: Any) -> dict[str, Any]:
    packet: dict[str, Any] = {
        "candidate_ref": {"version": subject["version"], "commit": subject["commit"]},
        "candidate_digest": f"sha256:{subject['digest']}",
        "decision": "admit",
        "authority_ref": {
            "repository": "Quantum-L9/.github",
            "kind": "issue_comment",
            "id": 1,
        },
    }
    packet.update(override)
    return packet


def _owner_line(subject: dict[str, str]) -> str:
    """The owner's line names the approved ``semantics/`` tree (v3.56.0 precedent)."""
    return (
        f"ADMIT-SUBJECT {subject['version']} {subject['tree']} "
        f"sha256:{subject['digest']} verify=PASS"
    )


def _github(
    rt: Any,
    subject: dict[str, str],
    *,
    author: str = OWNER,
    app: dict[str, Any] | None = None,
    line: str | None = None,
    merged: bool = True,
    queue: bool = True,
    queue_state: str = "active",
    required_checks: bool = True,
    decided_at: str = "2026-12-11T11:00:00Z",
    edited_at: str | None = None,
    merged_at: str | None = "2026-12-11T12:00:00Z",
) -> Any:
    """A recorded GitHub in which comment 1 carries the owner's decision for `subject`.

    The admission pull request's merge commit is the fixture checkout's HEAD (set by
    ``_release``), so the subject binding is checked against real git objects. The owner
    records the decision (*decided_at*, edited at *edited_at*) before the merge
    (*merged_at*).
    """
    merge = subject.get("merge", "2" * 40)
    pull: dict[str, Any] = {
        "merged": merged,
        "merge_commit_sha": merge,
        "merged_by": {"login": OWNER},  # must never be consulted
        "via_merge_queue": queue,
        "queue_state": queue_state,
        "required_checks": required_checks,
    }
    if merged_at is not None:
        pull["merged_at"] = merged_at
    return rt.RecordedGitHub(
        pulls={900: pull},
        reviews={900: []},
        comments={
            900: [
                {
                    "id": 1,
                    "user": {"login": author, "type": "User"},
                    "performed_via_github_app": app,
                    "body": line if line is not None else _owner_line(subject),
                    "created_at": decided_at,
                    "updated_at": edited_at or decided_at,
                }
            ]
        },
        permissions={OWNER: "admin", "an-agent": "write"},
        main_commits={merge} if merged else set(),
    )


def _release(
    root: Path,
    subject: dict[str, str],
    *,
    packets: tuple[dict[str, Any], ...] | list[dict[str, Any]] = (),
    adr: str | None = None,
    readme: str | None = None,
    merged_semantics: str | None = None,
) -> Path:
    """A git checkout holding one successor release above the cutover.

    The approved subject is its root commit; the release lands in a second commit, the
    admission pull request's merge commit, recorded as ``subject["merge"]``.
    *merged_semantics* changes ``semantics/`` in that merge, so it no longer is the subject.
    """
    _subject_commit(root)
    # This repository's objects, so the recorded predecessor's admitted tree is readable.
    objects = Path(
        _git(REPO, "rev-parse", "--path-format=absolute", "--git-common-dir")
    )
    (root / ".git" / "objects" / "info" / "alternates").write_text(
        f"{objects / 'objects'}\n", encoding="utf-8"
    )
    if merged_semantics is not None:
        (root / "semantics" / "subject.yaml").write_text(
            merged_semantics, encoding="utf-8"
        )
    version = subject["version"]
    rel = root / "docs" / "semantic-foundation" / version
    rel.mkdir(parents=True)
    (rel / "README.md").write_text(
        readme or "Release status: **admitted additive successor**\n", encoding="utf-8"
    )
    for index, packet in enumerate(packets):
        name = (
            "admission-decision.json"
            if index == 0
            else f"admission-decision-{index}.json"
        )
        (rel / name).write_text(json.dumps(packet), encoding="utf-8")
    adr_dir = root / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-999-successor.md").write_text(
        (adr or ADR047_STATUS.format(**subject)) + "\n", encoding="utf-8"
    )
    subject["merge"] = _commit(root, "admission", parent=subject["commit"])
    return root


def _recorded_subject(rt: Any) -> Callable[..., Any]:
    """A recorded complete admission subject for the synthetic checkouts.

    A synthetic checkout holds one release and no admitted history, so the runtime's
    predecessor walk (the pinned legacy reader over main's records) has nothing to verify.
    Like ``RecordedGitHub``, this records the fact those cases are not about: the subject
    derived from the admitted predecessor is exactly the fixture subject's digest. The
    derivation itself runs unrecorded on real history in ``CompleteSubjectDigest``.
    """

    def derive(checkout: Path, version: str, commit: str, **_: Any) -> Any:
        digest = hashlib.sha256(f"subject:{version}".encode()).hexdigest()
        return rt.Subject("fixture-predecessor", f"sha256:{digest}")

    return derive


def _recorded_predecessor(rt: Any) -> Callable[..., Any]:
    """The recorded admitted predecessor of the synthetic checkouts.

    Like ``_recorded_subject``: a synthetic checkout has no admitted history to walk, so
    this records the predecessor those cases are not about. Its admission commit is a
    real commit of this repository (the legacy reader's pin, an admitted tree carrying
    the AdmissionDecisionPacket catalog), reachable from each synthetic checkout through
    the object alternate ``_release`` adds, so the packet fields are still read with git
    from an admitted tree. ``test_admitted_machinery`` resolves it unrecorded on real
    history.
    """
    pin = rt.LEGACY_READER_PIN["commit"]

    def resolve(checkout: Path, version: str, **_: Any) -> tuple[str, str, str]:
        return ("fixture-predecessor", pin, pin)

    return resolve


class _Case(unittest.TestCase):
    """A fresh temporary checkout root per case, with a recorded predecessor and subject."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        rt = runtime()
        # The unrecorded resolver, for the cases that are about predecessor resolution.
        self.real_predecessor = rt.admitted_predecessor
        for name, value in (
            ("derive_subject", _recorded_subject(rt)),
            ("admitted_predecessor", _recorded_predecessor(rt)),
        ):
            patcher = mock.patch.object(rt, name, value)
            patcher.start()
            self.addCleanup(patcher.stop)


def _cases(
    cls: type[unittest.TestCase],
    stem: str,
    gap: str,
    cases: dict[str, Any],
    body: Callable[[Any, Any], None],
) -> None:
    """One test method per case, so each case's state is its own; *gap* names what it covers."""
    for label, value in cases.items():

        def test(self: Any, value: Any = value) -> None:
            body(self, value)

        test.__name__ = f"test_{stem}_{label}"
        test.__doc__ = f"FND-L7 {gap}"
        setattr(cls, test.__name__, test)


# --------------------------------------------------------------------------- T1
T1_PROSE = {
    "trailing_candidate": "**Status:** Accepted for semantic-foundation {version} candidate.",
    "not_admitted": "**Status:** Accepted for semantic-foundation {version}. This is not admitted.",
    "quoted_pending": (
        "**Status:** Accepted for semantic-foundation {version}. "
        "“The candidate is pending.”"
    ),
    "homoglyph_withdrawn": (
        "**Status:** Accepted for semantic-foundation {version}. The cаndidate is withdrawn."
    ),
    "relocated_sentence": (
        "Withdrawn. Superseded.\n\n**Status:** Accepted for semantic-foundation {version}."
    ),
    # The literal ADR-047 case (CTO directive M-ASN-FND-04): the bare unquoted word
    # "candidate" next to a PR reference, "The candidate is Quantum-L9/.github#358, head ...".
    "adr047_literal": ADR047_STATUS,
}


class T1ProseImmunity(_Case):
    """Successor acceptance reads no prose: denial or candidate words change nothing."""


def _t1(self: _Case, template: str) -> None:
    rt = runtime()
    subject = _subject()
    prose = template.format(**subject)
    checkout = _release(
        self.root,
        subject,
        packets=[_packet(subject)],
        adr=prose,
        readme=f"Status: **ADDITIVE SUCCESSOR CANDIDATE**\n{prose}\n",
    )
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    self.assertEqual(verdict.status, "ADMITTED", verdict.reasons)


_cases(T1ProseImmunity, "t1_prose_immunity", "M1+M5", T1_PROSE, _t1)


# --------------------------------------------------------------------------- T2
class T2PacketBinding(_Case):
    """A mismatched or schema-invalid packet, or two packets, is refused."""


def _t2(self: _Case, mutate: str) -> None:
    rt = runtime()
    subject = _subject()
    packet = _packet(subject)
    packets = [packet]
    if mutate == "commit":
        packet["candidate_ref"]["commit"] = "3" * 40
    elif mutate == "digest":
        packet["candidate_digest"] = "sha256:" + "0" * 64
    elif mutate == "version":
        packet["candidate_ref"]["version"] = "v9.0.1"
    elif mutate == "decision":
        packet["decision"] = "reject"
    elif mutate == "schema":
        del packet["authority_ref"]
    else:
        packets = [packet, _packet(subject)]
    checkout = _release(self.root, subject, packets=packets)
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    self.assertIn(verdict.status, {"REFUSED", "NOT_ADMITTED"}, verdict)


_cases(
    T2PacketBinding,
    "t2_packet_binding",
    "M1",
    {
        m: m
        for m in ("commit", "digest", "version", "decision", "schema", "two_packets")
    },
    _t2,
)


# --------------------------------------------------------------------------- T3
class T3Authority(_Case):
    """Only an owner-authored GitHub record bound to the digest is authority."""


def _t3(self: _Case, case: str) -> None:
    rt = runtime()
    subject = _subject()
    checkout = _release(self.root, subject, packets=[_packet(subject)])
    if case == "agent_author":
        github = _github(rt, subject, author="an-agent")
    elif case == "app_mediated":
        github = _github(rt, subject, app=AGENT_APP)
    elif case == "wrong_digest":
        github = _github(rt, _subject("v9.0.0-other"))
    else:
        github = _github(rt, subject, line="looks good")
    verdict = rt.evaluate_release(checkout, subject["version"], github=github)
    self.assertNotEqual(verdict.status, "ADMITTED", verdict)


_cases(
    T3Authority,
    "t3_authority",
    "M1",
    {c: c for c in ("agent_author", "app_mediated", "wrong_digest", "no_record")},
    _t3,
)


# --------------------------------------------------------------------------- T4-T7
class T4ToT7Runtime(_Case):
    def test_t4_bootstrap_uses_base_machinery(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(
            self.root, subject, packets=[_packet(subject, decision="maybe")]
        )
        # The candidate edits its own machinery so that its invalid packet would pass.
        for rel in (
            "semantics/admission_decision_packet.schema.yaml",
            "semantics/admission_workflow.workflow-spec.yaml",
            "semantics/admission_runtime.lock.yaml",
        ):
            path = checkout / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(
                "# candidate machinery that accepts anything\n", encoding="utf-8"
            )
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertNotEqual(verdict.verifier_base, subject["version"])
        self.assertNotEqual(verdict.status, "ADMITTED", verdict)

    def test_t5_no_fallback_above_cutover(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[])
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED")
        self.assertIs(verdict.legacy_reader_consulted, False)

    def test_t6_history_is_byte_identical_through_the_pinned_legacy_reader(
        self,
    ) -> None:
        rt = runtime()
        pin = rt.LEGACY_READER_PIN
        for rel, sha in pin["files"].items():
            raw = subprocess.run(
                ["git", "-C", str(REPO), "show", f"{pin['commit']}:{rel}"],
                check=True,
                capture_output=True,
            ).stdout
            self.assertEqual(hashlib.sha256(raw).hexdigest(), sha, rel)
        for version in rt.admitted_versions_at_or_below_cutover(REPO):
            before = rt.legacy_evidence(REPO, version, reader="pinned")
            after = rt.evaluate_release(REPO, version, github=None).evidence_bytes
            self.assertEqual(before, after, version)

    def test_w3_v3_56_0_replays_byte_identically_against_the_admitting_reader(
        self,
    ) -> None:
        """W3: the wired pipeline reproduces v3.56.0 exactly as main's reader at its admission.

        The reference is verify_admission_evidence as it stood at main 34616cf4, where v3.56.0
        verified ADMITTED, extracted from git (never the working copy) and run through the same
        driver; same status, subject digest and evidence record, byte for byte.
        """
        rt = runtime()
        with tempfile.TemporaryDirectory() as tmp:
            for rel in rt.LEGACY_READER_PIN["files"]:
                raw = subprocess.run(
                    ["git", "-C", str(REPO), "show", f"{ADMITTING_READER}:{rel}"],
                    check=True,
                    capture_output=True,
                ).stdout
                (Path(tmp) / Path(rel).name).write_bytes(raw)
            reference = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "legacy_reader_driver.py"),
                    tmp,
                    str(REPO),
                    rt.MAIN_REF,
                    "v3.56.0",
                ],
                check=True,
                capture_output=True,
            ).stdout
        verdict = rt.evaluate_release(REPO, "v3.56.0", github=None)
        self.assertEqual(verdict.status, "ADMITTED")
        self.assertEqual(json.loads(reference)["status"], "pass")
        self.assertEqual(verdict.evidence_bytes, reference)

    def test_t7_adr047_replay_is_admitted_without_correction(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, "ADMITTED", verdict.reasons)
        self.assertIs(verdict.correction_record_required, False)


# --------------------------------------------------------------------------- T8
# Decision-prose grammar and l9.selector mirrors that the successor path must not define
# (delta section 5). The wiring moves the survivors into the frozen legacy reader.
FORBIDDEN_DEFINITIONS = {
    "NOT_ACCEPTED": re.compile(r"^NOT_ACCEPTED\s*=", re.MULTILINE),
    "QUOTED": re.compile(r"^QUOTED\s*=", re.MULTILINE),
    "classify_status_line": re.compile(r"^def classify_status_line\b", re.MULTILINE),
    "accepted_adr": re.compile(r"^def accepted_adr\b", re.MULTILINE),
    "_FILTER": re.compile(r"^_FILTER\s*=", re.MULTILINE),
    "select_payload": re.compile(r"^def select_payload\b", re.MULTILINE),
    "REFERENCE_CLOSURE_SELECTOR": re.compile(
        r"^REFERENCE_CLOSURE_SELECTOR\s*=", re.MULTILINE
    ),
    "accepted-status grammar": re.compile(r"Accepted for \(\?:semantic-foundation"),
}
LEGACY_DIR = SCRIPTS / "legacy"


class T8SingleImplementation(unittest.TestCase):
    def test_t8_single_implementation(self) -> None:
        offenders = []
        for path in sorted(SCRIPTS.rglob("*.py")):
            if LEGACY_DIR in path.parents:
                continue
            text = path.read_text(encoding="utf-8")
            for name, pattern in FORBIDDEN_DEFINITIONS.items():
                if pattern.search(text):
                    offenders.append(f"{path.relative_to(SKILL)}: {name}")
        self.assertEqual(offenders, [])


# --------------------------------------------------------------------------- T9
class T9Effectiveness(_Case):
    """Effective only with an owner record bound to the digest AND a merge-queue merge."""


def _t9(self: _Case, case: str) -> None:
    rt = runtime()
    subject = _subject()
    checkout = _release(self.root, subject, packets=[_packet(subject)])
    if case == "no_owner_record":
        github = _github(rt, subject, line="")
    elif case == "not_merged":
        github = _github(rt, subject, merged=False)
    elif case == "not_via_queue":
        github = _github(rt, subject, queue=False)
    else:
        # merged_by names the owner, but no owner record binds the digest.
        github = _github(rt, subject, author="an-agent")
    verdict = rt.evaluate_release(checkout, subject["version"], github=github)
    self.assertNotEqual(verdict.status, "ADMITTED", verdict)


_cases(
    T9Effectiveness,
    "t9_effectiveness",
    "M1",
    {
        c: c
        for c in ("no_owner_record", "not_merged", "not_via_queue", "merged_by_only")
    },
    _t9,
)


# ------------------------------------------------------------- review of .github#381
class SubjectBinding(_Case):
    """The owner's decision admits exactly the approved ``semantics/`` tree, nothing else."""

    def test_merge_carrying_other_semantics_is_not_admitted(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(
            self.root,
            subject,
            packets=[_packet(subject)],
            merged_semantics="fixture: edited after approval\n",
        )
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(any("approved tree" in r for r in verdict.reasons), verdict)

    def _candidate_first(
        self,
        subject: dict[str, str],
        *,
        later_release: bool = True,
        later_lands_in_the_decision: bool = False,
        decision_edits_semantics: bool = False,
        subject_in_history: bool = True,
    ) -> Path:
        """Main as the candidate-first flow leaves it.

        The approved subject is the root commit. A later candidate then lands on main on
        top of it (its ``semantics/`` and, with *later_release*, its release record). The
        decision's merge adds this release's record and packet and nothing else, unless a
        flag says otherwise.
        """
        root = self.root
        _subject_commit(root)
        objects = Path(
            _git(REPO, "rev-parse", "--path-format=absolute", "--git-common-dir")
        )
        (root / ".git" / "objects" / "info" / "alternates").write_text(
            f"{objects / 'objects'}\n", encoding="utf-8"
        )
        releases = root / "docs" / "semantic-foundation"

        def record_later() -> None:
            (releases / "v9.1.0").mkdir(parents=True)
            (releases / "v9.1.0" / "README.md").write_text(
                "Status: **ADDITIVE SUCCESSOR CANDIDATE**\n", encoding="utf-8"
            )

        (root / "semantics" / "later.yaml").write_text("fixture: later candidate\n")
        if later_release and not later_lands_in_the_decision:
            record_later()
        parent = subject["commit"] if subject_in_history else None
        on_main = _commit(root, "a later candidate lands on main", parent=parent)
        if later_release and later_lands_in_the_decision:
            record_later()
        if decision_edits_semantics:
            (root / "semantics" / "later.yaml").write_text("fixture: slipped in\n")
        rel = releases / subject["version"]
        rel.mkdir(parents=True)
        (rel / "README.md").write_text(
            "Release status: **admitted additive successor**\n", encoding="utf-8"
        )
        (rel / "admission-decision.json").write_text(
            json.dumps(_packet(subject)), encoding="utf-8"
        )
        subject["merge"] = _commit(root, "admission", parent=on_main)
        return root

    def _verdict(self, checkout: Path, subject: dict[str, str]) -> Any:
        rt = runtime()
        return rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )

    def test_a_release_under_a_later_candidate_on_main_is_admitted(self) -> None:
        """Candidate-first: main carries a later candidate on top of the approved subject,
        so no merge can carry the approved tree. The decision binds the subject commit."""
        subject = _subject()
        verdict = self._verdict(self._candidate_first(subject), subject)
        self.assertEqual(verdict.status, "ADMITTED", verdict)
        self.assertEqual(verdict.approved_tree, subject["tree"], verdict)
        self.assertEqual(verdict.subject_commit, subject["commit"], verdict)

    def test_extra_semantics_no_later_release_accounts_for_are_not_admitted(
        self,
    ) -> None:
        subject = _subject()
        checkout = self._candidate_first(subject, later_release=False)
        verdict = self._verdict(checkout, subject)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(any("no release above" in r for r in verdict.reasons), verdict)

    def test_a_later_release_recorded_only_by_the_decision_does_not_count(self) -> None:
        subject = _subject()
        checkout = self._candidate_first(subject, later_lands_in_the_decision=True)
        verdict = self._verdict(checkout, subject)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(any("no release above" in r for r in verdict.reasons), verdict)

    def test_a_decision_that_changes_semantics_under_a_later_candidate_is_not_admitted(
        self,
    ) -> None:
        subject = _subject()
        checkout = self._candidate_first(subject, decision_edits_semantics=True)
        verdict = self._verdict(checkout, subject)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(
            any("changed semantics/" in r for r in verdict.reasons), verdict
        )

    def test_an_approved_subject_outside_mains_history_is_not_admitted(self) -> None:
        subject = _subject()
        checkout = self._candidate_first(subject, subject_in_history=False)
        verdict = self._verdict(checkout, subject)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(
            any("not in its history" in r for r in verdict.reasons), verdict
        )

    def _unreadable_github(self) -> Any:
        """A reader whose every read fails the way Core's token-less run fails."""
        rt = runtime()

        def read(*_: Any, **__: Any) -> Any:
            raise rt.EvidenceUnavailable(
                rt.EVIDENCE_UNAVAILABLE, "GitHub read failed: no GH_TOKEN"
            )

        reader = rt.RecordedGitHub(
            pulls={}, reviews={}, comments={}, permissions={}, main_commits=set()
        )
        for name in ("comment", "pull", "permission", "on_main"):
            setattr(reader, name, read)
        return reader

    def test_an_unreadable_decision_main_does_not_carry_is_pending(self) -> None:
        """The decision's own pull request before it merges, judged without a GitHub token:
        main holds no packet, so the release is pending, not unresolved."""
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        _git(checkout, "update-ref", "refs/remotes/origin/main", subject["commit"])
        for github in (self._unreadable_github(), None):
            for ref in (None, "HEAD"):
                verdict = rt.evaluate_release(
                    checkout, subject["version"], github=github, ref=ref
                )
                self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
                self.assertEqual(verdict.failure, rt.UNMERGED, verdict)
                self.assertTrue(any("not on origin/main" in r for r in verdict.reasons))

    def test_an_unreadable_decision_main_carries_stays_unresolved(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        _git(checkout, "update-ref", "refs/remotes/origin/main", subject["merge"])
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=self._unreadable_github()
        )
        self.assertEqual(verdict.status, "UNRESOLVED", verdict)

    def test_readable_evidence_decides_whatever_the_checkouts_main_holds(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        _git(checkout, "update-ref", "refs/remotes/origin/main", subject["commit"])
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, "ADMITTED", verdict)

    def test_checkout_without_the_subject_commit_is_not_admitted(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        other = _subject()
        other["commit"] = "4" * 40
        packet = _packet(other)
        name = checkout / "docs" / "semantic-foundation" / subject["version"]
        (name / "admission-decision.json").write_text(
            json.dumps(packet), encoding="utf-8"
        )
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)

    def test_non_git_checkout_is_never_admitted(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        plain = Path(holder.name)
        release = Path("docs") / "semantic-foundation" / subject["version"]
        (plain / release).mkdir(parents=True)
        for item in (checkout / release).iterdir():
            (plain / release / item.name).write_bytes(item.read_bytes())
        verdict = rt.evaluate_release(
            plain, subject["version"], github=_github(rt, subject)
        )
        # The verifier machinery is read with git from the admitted predecessor's tree, so a
        # checkout that is no git repository cannot be verified at all: REFUSED, never admitted.
        self.assertEqual(verdict.status, "REFUSED", verdict)
        self.assertTrue(
            any(
                "admitted predecessor's admission commit" in r for r in verdict.reasons
            ),
            verdict,
        )


class _Runs:
    """A RestGitHub whose REST reads are recorded, so queue evidence is checked offline."""

    def __init__(
        self,
        rt: Any,
        merge: str,
        runs: list[dict[str, Any]],
        extra: dict[str, Any] | None = None,
    ) -> None:
        reader = rt.RestGitHub()
        records = {
            "pulls/381": {
                "merged": True,
                "merge_commit_sha": merge,
                "merged_at": "2026-12-10T12:00:00Z",
                "head": {"sha": "8" * 40},
            },
            f"actions/runs?event=merge_group&head_sha={merge}&per_page=100": {
                "workflow_runs": runs
            },
            **(extra or {}),
        }
        reader._get = lambda path: records.get(path, {})
        self.reader = reader


# Conditional merge evidence (M-DIR-FND-105 finding 2): with a queue active on main at the
# merge, the queue's merge_group evidence; with none, the required checks of the commit
# GitHub tested. M-DIR-FND-118: .github never has a queue, so an unknown state depends on
# no queue: the required checks suffice, and queue evidence also does. Never merged_by.
class ConditionalMergeEvidence(_Case):
    def _verdict(self, **github: Any) -> Any:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        return rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject, **github)
        )

    def test_no_queue_and_required_checks_green_is_admitted(self) -> None:
        verdict = self._verdict(queue=False, queue_state="inactive")
        self.assertEqual(verdict.status, "ADMITTED", verdict)

    def test_no_queue_and_a_required_check_red_is_not_admitted(self) -> None:
        verdict = self._verdict(
            queue=False, queue_state="inactive", required_checks=False
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)

    def test_active_queue_requires_its_merge_group_evidence(self) -> None:
        verdict = self._verdict(queue=False, queue_state="active")
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertTrue(any("merge_group" in r for r in verdict.reasons), verdict)

    def test_active_queue_with_its_evidence_is_admitted(self) -> None:
        verdict = self._verdict(queue=True, queue_state="active")
        self.assertEqual(verdict.status, "ADMITTED", verdict)

    def test_active_queue_ignores_green_checks_without_queue_evidence(self) -> None:
        verdict = self._verdict(queue=False, queue_state="active", required_checks=True)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)

    def test_unknown_state_with_required_checks_green_is_admitted(self) -> None:
        verdict = self._verdict(
            queue=False, queue_state="unknown", required_checks=True
        )
        self.assertEqual(verdict.status, "ADMITTED", verdict)

    def test_unknown_state_with_neither_evidence_is_not_admitted(self) -> None:
        verdict = self._verdict(
            queue=False, queue_state="unknown", required_checks=False
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)

    def test_unknown_state_with_queue_evidence_is_admitted(self) -> None:
        verdict = self._verdict(
            queue=True, queue_state="unknown", required_checks=False
        )
        self.assertEqual(verdict.status, "ADMITTED", verdict)

    def test_no_queue_ignores_queue_evidence_without_green_checks(self) -> None:
        verdict = self._verdict(
            queue=True, queue_state="inactive", required_checks=False
        )
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)

    def test_no_queue_merge_still_needs_the_owner_record(self) -> None:
        verdict = self._verdict(queue=False, queue_state="inactive", author="an-agent")
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)


_QUEUE_RULESET = {
    "target": "branch",
    "rules": [{"type": "pull_request"}, {"type": "merge_queue"}],
    "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"], "exclude": []}},
}


class RestQueueState(unittest.TestCase):
    """The queue state at the merge, read from main's rulesets as they stood then."""

    MERGE = "5" * 40

    def _state(self, *rulesets: dict[str, Any]) -> str:
        extra: dict[str, Any] = {
            "rulesets?includes_parents=true&per_page=100": [
                {"id": index} for index, _ in enumerate(rulesets)
            ]
        }
        for index, ruleset in enumerate(rulesets):
            extra[f"rulesets/{index}?includes_parents=true"] = ruleset
        return _Runs(runtime(), self.MERGE, [], extra).reader.queue_state(381)

    def test_queue_enabled_before_the_merge_is_active(self) -> None:
        ruleset = {
            **_QUEUE_RULESET,
            "enforcement": "active",
            "updated_at": "2026-12-01T00:00:00Z",
        }
        self.assertEqual(self._state(ruleset), "active")

    def test_queue_disabled_before_the_merge_is_inactive(self) -> None:
        ruleset = {
            **_QUEUE_RULESET,
            "enforcement": "disabled",
            "updated_at": "2026-12-09T19:23:57.701Z",
        }
        self.assertEqual(self._state(ruleset), "inactive")

    def test_queue_ruleset_changed_after_the_merge_is_unknown(self) -> None:
        ruleset = {
            **_QUEUE_RULESET,
            "enforcement": "disabled",
            "updated_at": "2026-12-11T00:00:00Z",
        }
        self.assertEqual(self._state(ruleset), "unknown")

    def test_no_queue_ruleset_is_inactive(self) -> None:
        other = {
            "target": "branch",
            "rules": [{"type": "required_status_checks"}],
            "conditions": {"ref_name": {"include": ["~DEFAULT_BRANCH"]}},
            "enforcement": "active",
            "updated_at": "2026-12-01T00:00:00Z",
        }
        self.assertEqual(self._state(other), "inactive")

    def test_queue_on_another_branch_does_not_govern_main(self) -> None:
        ruleset = {
            **_QUEUE_RULESET,
            "conditions": {"ref_name": {"include": ["refs/heads/release"]}},
            "enforcement": "active",
            "updated_at": "2026-12-01T00:00:00Z",
        }
        self.assertEqual(self._state(ruleset), "inactive")


class RestRequiredChecks(unittest.TestCase):
    """Required checks are read from main's rules and judged on the tested head commit."""

    MERGE = "5" * 40
    HEAD = "8" * 40
    RULES = (
        {
            "type": "required_status_checks",
            "parameters": {"required_status_checks": [{"context": "Analyze"}]},
        },
    )

    def _passed(self, rules: Any, runs: list[dict[str, Any]]) -> bool:
        # Each row is a check run on the tested head from GitHub Actions (F02).
        rows = [
            {
                "id": index + 1,
                "head_sha": self.HEAD,
                "app": {"id": 15368},
                "status": "completed",
                **run,
            }
            for index, run in enumerate(runs)
        ]
        extra = {
            "rules/branches/main": rules,
            f"commits/{self.HEAD}/check-runs?per_page=100&page=1": {
                "total_count": len(rows),
                "check_runs": rows,
            },
            f"commits/{self.HEAD}/status": {"statuses": []},
        }
        reader = _Runs(runtime(), self.MERGE, [], extra).reader
        return reader.required_checks_passed(381)

    def test_every_required_check_succeeded(self) -> None:
        self.assertTrue(
            self._passed(self.RULES, [{"name": "Analyze", "conclusion": "success"}])
        )

    def test_a_failed_required_check(self) -> None:
        self.assertFalse(
            self._passed(self.RULES, [{"name": "Analyze", "conclusion": "failure"}])
        )

    def test_a_missing_required_check(self) -> None:
        self.assertFalse(
            self._passed(self.RULES, [{"name": "lint", "conclusion": "success"}])
        )

    def test_no_required_check_proves_nothing(self) -> None:
        self.assertFalse(
            self._passed([], [{"name": "Analyze", "conclusion": "success"}])
        )


class PacketAtRef(_Case):
    """Entry points read the successor's packet at main's revision, not the working copy."""

    def test_packet_is_read_at_the_named_revision(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        release = checkout / "docs" / "semantic-foundation" / subject["version"]
        (release / "admission-decision.json").unlink()
        on_disk = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        at_ref = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject), ref="HEAD"
        )
        self.assertEqual(on_disk.status, "NOT_ADMITTED", on_disk)
        self.assertEqual(at_ref.status, "ADMITTED", at_ref)
        self.assertEqual(at_ref.merge_commit, subject["merge"])
        self.assertEqual(at_ref.approved_tree, subject["tree"])


# Complete admission subject (operator correction 2026-12-12, CTO directive FND-L7): before
# ADMITTED the runtime derives the complete subject from the admitted predecessor it verifies
# itself to the candidate's approved tree, with the skill's own discovery, registration and
# digest, and requires that digest to equal candidate_digest exactly. Real history: v3.57.0
# (#369 at 34616cf4, approved tree 436f9c6a) measured from v3.56.0 (8dfbd788).
V357 = "v3.57.0"
V357_COMMIT = ADMITTING_READER  # #369's merge into main
V357_TREE = "436f9c6a9930bed519c2e9633514e2b4166cc8ed"
V357_UNION = "6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90"
V357_FIXTURE_IR = "16ca9937353cc5518a2cf6098146ff3f3036137264777e92a9d346020c1941c5"
V357_CNV17 = "28c9e9dfcf64a35c7d529489aef11fc0db7b8b2818f649325c0661b8d917584a"
# A real commit before v3.56.0: measured from v3.56.0 it removes admitted identities.
PRE_V356_COMMIT = "02ee4b1508cb52b630dab62f192b501eea2d86ac"


class CompleteSubjectDigest(unittest.TestCase):
    """The complete-subject gate, unrecorded, on the repository's own history."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.main = _git(REPO, "rev-parse", runtime().MAIN_REF)

    def _clone(self, digest: str) -> tuple[Path, str]:
        """A shared clone of the repository whose v3.57.0 record carries a packet.

        The packet lands in a commit on top of #369's merge (never in the repository under
        test); main's history is the repository's own ``origin/main``.
        """
        clone = Path(tempfile.mkdtemp(dir=self.root)) / "clone"
        _git(
            self.root,
            "clone",
            "--quiet",
            "--shared",
            "--no-checkout",
            str(REPO),
            str(clone),
        )
        _git(clone, "update-ref", f"refs/remotes/{runtime().MAIN_REF}", self.main)
        subject = self._subject(digest)
        blob = subprocess.run(
            ["git", "-C", str(clone), "hash-object", "-w", "--stdin"],
            input=json.dumps(_packet(subject)),
            check=True,
            capture_output=True,
            text=True,
            env=_GIT_ENV,
        ).stdout.strip()
        index = {**_GIT_ENV, "GIT_INDEX_FILE": str(clone.parent / "index")}
        for args in (
            ("read-tree", V357_COMMIT),
            (
                "update-index",
                "--add",
                "--cacheinfo",
                f"100644,{blob},docs/semantic-foundation/{V357}/admission-decision.json",
            ),
        ):
            subprocess.run(["git", "-C", str(clone), *args], check=True, env=index)
        tree = subprocess.run(
            ["git", "-C", str(clone), "write-tree"],
            check=True,
            capture_output=True,
            text=True,
            env=index,
        ).stdout.strip()
        record = _git(
            clone,
            "commit-tree",
            "--no-gpg-sign",
            tree,
            "-p",
            V357_COMMIT,
            "-m",
            "packet",
        )
        return clone, record

    @staticmethod
    def _subject(digest: str, merge: str = V357_COMMIT) -> dict[str, str]:
        return {
            "version": V357,
            "commit": V357_COMMIT,
            "tree": V357_TREE,
            "digest": digest,
            "merge": merge,  # the commit that introduces the packet (F03)
        }

    def _verdict(self, digest: str, **kwargs: Any) -> Any:
        rt = runtime()
        clone, record = self._clone(digest)
        github = _github(
            rt, self._subject(digest, record), queue=False, queue_state="inactive"
        )
        return rt.evaluate_release(clone, V357, github=github, ref=record, **kwargs)

    def test_union_digest_admits(self) -> None:
        verdict = self._verdict(V357_UNION)
        self.assertEqual(verdict.status, "ADMITTED", verdict.reasons)
        self.assertEqual(verdict.predecessor, "v3.56.0")
        self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")

    def test_either_individual_subject_digest_is_not_admitted(self) -> None:
        for name, digest in (("fixture-ir@2", V357_FIXTURE_IR), ("CNV-17", V357_CNV17)):
            with self.subTest(name):
                verdict = self._verdict(digest)
                self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
                self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")
                self.assertTrue(
                    any("partial subject" in r for r in verdict.reasons), verdict
                )

    def test_incorrect_digest_is_not_admitted(self) -> None:
        verdict = self._verdict("0" * 64)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")

    def test_unresolved_predecessor_refuses(self) -> None:
        root = _git(REPO, "rev-list", "--max-parents=0", self.main).split()[-1]
        verdict = self._verdict(V357_UNION, main_ref=root)
        self.assertEqual(verdict.status, "REFUSED", verdict)
        self.assertIsNone(verdict.subject_digest)
        self.assertTrue(
            any("predecessor unresolved" in r for r in verdict.reasons), verdict
        )

    def test_incomplete_discovery_refuses(self) -> None:
        rt = runtime()
        subject = rt.derive_subject(
            REPO, V357, PRE_V356_COMMIT, github=None, main_ref=None
        )
        self.assertEqual(subject.predecessor, "v3.56.0")
        self.assertIsNone(subject.digest)
        self.assertIn("discovery is incomplete", subject.refusal or "")

    def test_predecessor_is_not_taken_from_the_packet_or_main_head(self) -> None:
        """Negative control: moving the checkout's HEAD and main's tip changes nothing.

        The packet names only its own candidate; HEAD is moved to the repository's root
        commit, and ``refs/heads/main`` to the pre-v3.56.0 commit (an empty base and one
        missing v3.56.0's identities). Were the base taken from either, the derived subject
        would differ; it stays v3.56.0's verified subject and the union digest.
        """
        rt = runtime()
        clone, record = self._clone(V357_UNION)
        github = _github(
            rt, self._subject(V357_UNION, record), queue=False, queue_state="inactive"
        )
        before = rt.evaluate_release(clone, V357, github=github, ref=record)
        root = _git(REPO, "rev-list", "--max-parents=0", self.main).split()[-1]
        _git(clone, "update-ref", "refs/heads/main", PRE_V356_COMMIT)
        _git(clone, "update-ref", "--no-deref", "HEAD", root)
        after = rt.evaluate_release(clone, V357, github=github, ref=record)
        self.assertEqual(
            (after.status, after.predecessor, after.subject_digest),
            (before.status, before.predecessor, before.subject_digest),
        )
        self.assertEqual(after.status, "ADMITTED", after.reasons)
        self.assertEqual(after.predecessor, "v3.56.0")
        self.assertEqual(after.subject_digest, f"sha256:{V357_UNION}")


class MergeQueueEvidence(unittest.TestCase):
    """Queue proof is the record of this PR's own merge, never the branch's current rules."""

    MERGE = "5" * 40

    def _queued(self, **run: Any) -> bool:
        record = {
            "head_sha": self.MERGE,
            "head_branch": f"gh-readonly-queue/main/pr-381-{'6' * 40}",
            "conclusion": "success",
        }
        record.update(run)
        return _Runs(runtime(), self.MERGE, [record]).reader.merged_via_queue(381)

    def test_this_prs_successful_merge_group_is_proof(self) -> None:
        self.assertTrue(self._queued())

    def test_another_prs_merge_group_is_not_proof(self) -> None:
        self.assertFalse(
            self._queued(head_branch=f"gh-readonly-queue/main/pr-3810-{'6' * 40}")
        )

    def test_a_group_on_another_commit_is_not_proof(self) -> None:
        self.assertFalse(self._queued(head_sha="7" * 40))

    def test_a_failed_group_is_not_proof(self) -> None:
        self.assertFalse(self._queued(conclusion="failure"))

    def test_no_merge_group_run_is_not_proof(self) -> None:
        self.assertFalse(_Runs(runtime(), self.MERGE, []).reader.merged_via_queue(381))


# ------------------------------------------------------------- G1 / G2 (audit of .github#360)
# Two successor-path gaps recorded by the master audit M-ASN-FND-04. They are fixed only in the
# successor runtime (M5) and never in the frozen legacy reader, whose bytes stay pinned (T6).
# The legacy defects, read at 8dfbd788 in scripts/verify_admission_evidence.py:
#   G1: ProjectionContext._close_membership reads canonical[record["id"]]["source_invariants"]
#       unguarded (:1570): a root contract without that key raises KeyError, not UNRESOLVED.
#   G2: by_class = {s["class"]: ... for ... in self.by_source.items()} (:1524) keeps the last of
#       two sources declaring the same class, silently, instead of failing closed.

CLOSURE_PROFILE = {
    "id": "l9.projection/fixture@1",
    "sources": {
        "invariants": {
            "selectors": [
                "$.invariants[?(@.id in $sources.contracts[*].source_invariants)]"
            ]
        },
        "contracts": {"selectors": ['$.contracts[?(@.id=="l9.contract/fixture@1")]']},
    },
}
INVARIANTS_DOC = {"invariants": [{"id": "L9-FIX-001", "statement": "fixture"}]}


class G1MembershipKeyError(unittest.TestCase):
    def test_g1_missing_source_invariants_is_unresolved_not_keyerror(self) -> None:
        rt = runtime()
        contracts = {"contracts": [{"id": "l9.contract/fixture@1"}]}  # no key
        closure = rt.close_membership(
            CLOSURE_PROFILE,
            [
                {
                    "id": "l9.source/invariants@1",
                    "class": "invariants",
                    "document": INVARIANTS_DOC,
                },
                {
                    "id": "l9.source/contracts@1",
                    "class": "contracts",
                    "document": contracts,
                },
            ],
        )
        self.assertEqual(closure.status, "UNRESOLVED")
        self.assertTrue(
            any("source_invariants" in gap for gap in closure.gaps), closure.gaps
        )


class G2DuplicateClass(unittest.TestCase):
    """Two sources of one class fail closed instead of keeping the last."""


def _g2(self: unittest.TestCase, duplicated: str) -> None:
    rt = runtime()
    contracts = {
        "contracts": [
            {"id": "l9.contract/fixture@1", "source_invariants": ["L9-FIX-001"]}
        ]
    }
    documents = {"invariants": INVARIANTS_DOC, "contracts": contracts}
    sources = [
        {
            "id": "l9.source/invariants@1",
            "class": "invariants",
            "document": INVARIANTS_DOC,
        },
        {"id": "l9.source/contracts@1", "class": "contracts", "document": contracts},
        {
            "id": f"l9.source/{duplicated}-copy@1",
            "class": duplicated,
            "document": documents[duplicated],
        },
    ]
    closure = rt.close_membership(CLOSURE_PROFILE, sources)
    self.assertEqual(closure.status, "UNRESOLVED")
    self.assertTrue(any(duplicated in gap for gap in closure.gaps), closure.gaps)


_cases(
    G2DuplicateClass,
    "g2_duplicate_class_source_fails_closed",
    "G2",
    {"invariants": "invariants", "contracts": "contracts"},
    _g2,
)


# ------------------------------------------------------------- review of .github#381
class G3MalformedClosureInput(unittest.TestCase):
    """Malformed authority input is an UNRESOLVED closure, never an exception."""


def _g3(self: unittest.TestCase, case: str) -> None:
    rt = runtime()
    good = [
        {"id": "i", "class": "invariants", "document": INVARIANTS_DOC},
        {"id": "c", "class": "contracts", "document": {"contracts": []}},
    ]
    profile: Any = CLOSURE_PROFILE
    sources: Any = good
    if case == "empty_profile":
        profile = {}
    elif case == "profile_not_mapping":
        profile = ["sources"]
    elif case == "selectors_not_list":
        profile = {"sources": {"invariants": {"selectors": "$"}, "contracts": {}}}
    elif case == "sources_not_list":
        sources = {"invariants": INVARIANTS_DOC}
    elif case == "source_not_mapping":
        sources = [*good[:1], "contracts"]
    else:
        sources = [good[0], {"id": "c", "class": "contracts", "document": []}]
    closure = rt.close_membership(profile, sources)
    self.assertEqual(closure.status, "UNRESOLVED", closure)
    self.assertTrue(closure.gaps, closure)


_cases(
    G3MalformedClosureInput,
    "g3_malformed_closure_input_is_unresolved",
    "review .github#381",
    {
        c: c
        for c in (
            "empty_profile",
            "profile_not_mapping",
            "selectors_not_list",
            "sources_not_list",
            "source_not_mapping",
            "document_is_list",
        )
    },
    _g3,
)


# ------------------------------------------------------------- M-DIR-FND-105 finding 1
# Every admission entry point decides a successor release through the packet runtime. The
# old acceptance path (the frozen README status grammar and ADR grammar under legacy/)
# serves only releases at or below the cutover; reaching it for a successor fails here.
SUCCESSOR_PROSE_README = "Release status: **admitted additive successor**\n"
SUCCESSOR_PROSE_ADR = "**Status:** Accepted for semantic-foundation {version}."


class _ProseTrap:
    """Sentinels over the legacy acceptance grammar that record any successor use."""

    def __init__(self, version: str) -> None:
        self.version = version
        self.hits: list[str] = []

    def install(self, case: unittest.TestCase) -> None:
        from unittest import mock

        import check_admission_closure as cac
        from legacy import status_grammar

        real_adr, real_line = status_grammar.accepted_adr, cac.classify_status_line

        def adr(tree: Any, version: str) -> Any:
            if version == self.version:
                self.hits.append(f"accepted_adr({version})")
            return real_adr(tree, version)

        def line(text: str, where: str = "status line") -> str:
            if f"/{self.version}/" in where:
                self.hits.append(f"classify_status_line({where})")
            return real_line(text, where)

        for target, value in (
            ("legacy.status_grammar.accepted_adr", adr),
            ("check_admission_closure.accepted_adr", adr),
            ("legacy.status_grammar.classify_status_line", line),
            ("check_admission_closure.classify_status_line", line),
        ):
            patcher = mock.patch(target, value)
            patcher.start()
            case.addCleanup(patcher.stop)


class EntryPointsUseThePacketRuntime(_Case):
    """Each entry point reaches the runtime, and never the prose grammar, for a successor."""

    def _fixture(self, *, packet: bool) -> tuple[Any, dict[str, str], Any]:
        from unittest import mock

        rt = runtime()
        subject = _subject()
        checkout = _release(
            self.root,
            subject,
            packets=[_packet(subject)] if packet else [],
            adr=SUCCESSOR_PROSE_ADR.format(**subject),
            readme=SUCCESSOR_PROSE_README,
        )
        github = _github(rt, subject)
        for target, value in (
            ("admission_runtime.default_github", lambda checkout=None: github),
        ):
            patcher = mock.patch(target, value)
            patcher.start()
            self.addCleanup(patcher.stop)
        self.trap = _ProseTrap(subject["version"])
        self.trap.install(self)
        calls: list[str] = []
        real = rt.evaluate_release

        def spy(*args: Any, **kwargs: Any) -> Any:
            calls.append(args[1])
            return real(*args, **kwargs)

        patcher = mock.patch("admission_runtime.evaluate_release", spy)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.runtime_calls = calls
        return checkout, subject, rt

    def _entry_points(self, checkout: Path, version: str) -> dict[str, Any]:
        import check_admission_closure as cac
        import discover_admission_subject as discover
        import verify_admission_evidence as vae

        main = cac.Tree(checkout, "HEAD")
        subject_file = checkout.parent / f"{checkout.name}-subject.json"
        subject_file.write_text(
            json.dumps(
                {"schema": cac.SUBJECT_SCHEMA, "invariants": ["L9-FIXTURE-001"]}
            ),
            encoding="utf-8",
        )
        self.addCleanup(subject_file.unlink)
        results: dict[str, Any] = {}

        def run(name: str, call: Callable[[], Any]) -> None:
            try:
                results[name] = call()
            except Exception as exc:  # noqa: BLE001 - the path is under test; verdicts are asserted below
                results[name] = exc

        run("release_status", lambda: cac.release_status(main, version))
        run("release_decision", lambda: cac.release_decision(main, version))
        run("admission_commit", lambda: cac.admission_commit(checkout, "HEAD", version))
        run("release_sequence", lambda: cac.release_sequence(main, main))
        run("release_admission", lambda: vae.release_admission(checkout, main, version))
        run("admitted_base", lambda: discover.admitted_base(checkout, main))
        run(
            "verify_cli",
            lambda: vae.main(
                [
                    "--checkout",
                    str(checkout),
                    "--subject",
                    str(subject_file),
                    "--release",
                    version,
                    "--main-ref",
                    "HEAD",
                ]
            ),
        )
        return results

    def test_admitted_successor_is_decided_by_the_runtime_only(self) -> None:
        checkout, subject, _ = self._fixture(packet=True)
        results = self._entry_points(checkout, subject["version"])
        self.assertEqual(self.trap.hits, [], "an entry point reached the prose grammar")
        self.assertEqual(results["release_status"], "ADMITTED", results)
        self.assertEqual(results["admission_commit"], subject["merge"], results)
        self.assertEqual(
            results["release_admission"]["decision_basis"], "AdmissionDecisionPacket"
        )
        self.assertEqual(
            results["release_admission"]["admission_commit"], subject["merge"]
        )
        self.assertIn(subject["version"], self.runtime_calls)

    def test_prose_alone_never_admits_a_successor(self) -> None:
        checkout, subject, _ = self._fixture(packet=False)
        results = self._entry_points(checkout, subject["version"])
        self.assertEqual(self.trap.hits, [], "an entry point reached the prose grammar")
        self.assertEqual(results["release_status"], "CANDIDATE", results)
        self.assertIsNone(results["release_decision"], results)
        self.assertIsNone(results["admission_commit"], results)
        self.assertEqual(results["release_admission"]["status"], "fail", results)
        self.assertEqual(results["verify_cli"], 1, results)
        self.assertIn(subject["version"], self.runtime_calls)

    def test_the_trap_catches_the_old_path(self) -> None:
        """Control: the sentinel fires when the legacy grammar reads a successor."""
        checkout, subject, _ = self._fixture(packet=True)
        import check_admission_closure as cac
        from legacy import status_grammar

        status_grammar.accepted_adr(cac.Tree(checkout, "HEAD"), subject["version"])
        self.assertEqual(self.trap.hits, [f"accepted_adr({subject['version']})"])

    def test_entry_points_read_packet_and_predecessor_at_one_main(self) -> None:
        """The predecessor is resolved on the same main the packet is read at.

        Found by the admission rehearsal: with the predecessor walked on origin/main while
        the packet was read at the given main, a successor whose predecessor is a packet
        release admitted on that main came out CANDIDATE.
        """
        from unittest import mock

        import check_admission_closure as cac

        checkout, subject, rt = self._fixture(packet=True)
        inner = rt.evaluate_release
        seen: list[tuple[str, Any]] = []

        def spy(*args: Any, **kwargs: Any) -> Any:
            seen.append((args[1], kwargs.get("main_ref")))
            return inner(*args, **kwargs)

        patcher = mock.patch("admission_runtime.evaluate_release", spy)
        patcher.start()
        self.addCleanup(patcher.stop)
        main = cac.Tree(checkout, "HEAD")
        cac.successor_verdict(main, subject["version"])
        self.assertTrue(seen, "the entry point did not reach the runtime")
        self.assertEqual(seen[0], (subject["version"], main.ref))

    def test_entry_points_bind_the_core_reader_to_the_checkout(self) -> None:
        """F02: the reader judging "Analyze (central Core)" clones the checkout under test.

        Without a checkout, the reader raises an "unreadable" error at the first Core check.
        """
        from unittest import mock

        checkout, subject, rt = self._fixture(packet=True)
        fixture_github = rt.default_github
        seen: list[Any] = []

        def recorder(checkout: Any = None) -> Any:
            seen.append(checkout)
            return fixture_github()

        patcher = mock.patch("admission_runtime.default_github", recorder)
        patcher.start()
        self.addCleanup(patcher.stop)
        self._entry_points(checkout, subject["version"])
        self.assertTrue(seen, "no entry point built the GitHub reader")
        self.assertEqual(
            {Path(c).resolve() if c is not None else None for c in seen},
            {checkout.resolve()},
        )


# --- FND-L7 T2 (finding F01): the verifier machinery is the ADMITTED predecessor's git tree.
#
# A successor release is verified with the packet fields its admitted predecessor defines,
# resolved by ``admitted_predecessor`` and read with git at that predecessor's admission
# commit. Never with the highest release that merely carries a packet, and never with the
# working copy the skill happens to run from.
#
# Each witness runs the runtime in a subprocess from a copy of the skill's scripts rooted in
# a scenario working copy (``_MACHINERY_DRIVER``), the way the entry points run it from a
# candidate checkout, on the repository's own history: v3.57.0 (#369 at ``34616cf4``,
# approved tree ``436f9c6a``) measured from the admitted v3.56.0.
#
# - unadmitted intermediate: v3.57.0 carries a packet but no owner record, so it is not
#   admitted; v3.57.1's verifier base is v3.56.0, not v3.57.0;
# - candidate-altered criteria: the working copy's catalog admits an extra packet field; the
#   packet carrying it is refused against the admitted catalog;
# - stale packet catalog: the working copy's catalog declares no AdmissionDecisionPacket; the
#   valid packet is still evaluated against the admitted catalog and admits.

# Only the arguments every revision of the runtime accepts are passed, so the same witness
# runs on the pre-fix and the fixed runtime.
_MACHINERY_DRIVER = """
import json, sys
from pathlib import Path
scripts, checkout, version, ref, records = sys.argv[1:6]
sys.path.insert(0, scripts)
import admission_runtime as rt
raw = json.loads(Path(records).read_text(encoding="utf-8"))
github = rt.RecordedGitHub(
    pulls={int(k): v for k, v in raw["pulls"].items()},
    reviews={int(k): v for k, v in raw["reviews"].items()},
    comments={int(k): v for k, v in raw["comments"].items()},
    permissions=raw["permissions"],
    main_commits=set(raw["main_commits"]),
)
verdict = rt.evaluate_release(Path(checkout), version, github=github, ref=ref)
print(json.dumps({"status": verdict.status, "reasons": verdict.reasons,
                  "verifier_base": verdict.verifier_base}))
"""
_M_MAIN_REF = "origin/main"
#: main before v3.57.0's real packet landed (#391); AdmittedMachinery builds on it.
_M_FIXTURE_MAIN = "7245104579f6f2f65abe9588dfcd3941e4320817"
_M_CATALOG = "semantics/packet_catalog.yaml"
_M_GIT_ENV = {
    "GIT_AUTHOR_NAME": "fixture",
    "GIT_AUTHOR_EMAIL": "fixture@example.invalid",
    "GIT_AUTHOR_DATE": "2026-12-12T00:00:00+00:00",
    "GIT_COMMITTER_NAME": "fixture",
    "GIT_COMMITTER_EMAIL": "fixture@example.invalid",
    "GIT_COMMITTER_DATE": "2026-12-12T00:00:00+00:00",
    "PATH": "/usr/local/bin:/usr/bin:/bin",
    "HOME": "/nonexistent",
    "GIT_CONFIG_NOSYSTEM": "1",
}


def _mgit(
    repo: Path, *args: str, env: dict[str, str] | None = None, data: str | None = None
) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        input=data,
        env=env or _M_GIT_ENV,
    ).stdout.strip()


def _m_packet(version: str, **extra: Any) -> dict[str, Any]:
    return {
        "candidate_ref": {"version": version, "commit": V357_COMMIT},
        "candidate_digest": f"sha256:{V357_UNION}",
        "decision": "admit",
        "authority_ref": {
            "repository": "Quantum-L9/.github",
            "kind": "issue_comment",
            "id": 1,
        },
        **extra,
    }


def _m_records(*, owner_record: bool, merge: str = V357_COMMIT) -> dict[str, Any]:
    """GitHub records: comment 1 on #900 carries the owner's v3.57.0 line, when present.

    #900's merge is *merge*, the commit that introduces the packet; the owner's line is
    recorded before it merged.
    """
    line = f"ADMIT-SUBJECT {V357} {V357_TREE} sha256:{V357_UNION} verify=PASS"
    comment = {
        "id": 1,
        "user": {"login": OWNER, "type": "User"},
        "body": line,
        "created_at": "2026-12-11T11:00:00Z",
        "updated_at": "2026-12-11T11:00:00Z",
    }
    return {
        "pulls": {
            "900": {
                "merged": True,
                "merge_commit_sha": merge,
                "merged_at": "2026-12-11T12:00:00Z",
                "queue_state": "inactive",
                "required_checks": True,
            }
        },
        "reviews": {"900": []},
        "comments": {"900": [comment] if owner_record else []},
        "permissions": {OWNER: "admin"},
        "main_commits": [V357_COMMIT, merge],
    }


class AdmittedMachinery(unittest.TestCase):
    """C2 witnesses for F01: each fails on the pre-fix runtime and passes on the fixed one."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        # Pinned: the fixture builds a synthetic v3.57.0 on this base. Live main
        # now carries the real v3.57.0 packet (#391), which the synthetic one would
        # collide with as a "changed after it landed" admitted packet.
        self.main = _mgit(REPO, "rev-parse", _M_FIXTURE_MAIN)
        self.clone = self.root / "clone"
        _mgit(
            self.root,
            "clone",
            "--quiet",
            "--shared",
            "--no-checkout",
            str(REPO),
            str(self.clone),
        )
        _mgit(self.clone, "update-ref", f"refs/remotes/{_M_MAIN_REF}", self.main)
        self.admitted_catalog = _mgit(REPO, "show", f"{self.main}:{_M_CATALOG}")
        self.assertEqual(
            _mgit(
                self.clone,
                "ls-tree",
                "--name-only",
                self.main,
                "--",
                f"docs/semantic-foundation/{V357}/admission-decision.json",
                "docs/semantic-foundation/v3.57.1/admission-decision.json",
            ),
            "",
            "Historical admission fixture must start before packet introduction",
        )

    def _commit(self, parent: str, files: dict[str, str]) -> str:
        """A commit on *parent* adding *files* (path -> text), built with plumbing."""
        index = {**_M_GIT_ENV, "GIT_INDEX_FILE": str(self.root / "index")}
        _mgit(self.clone, "read-tree", parent, env=index)
        for path, text in files.items():
            blob = _mgit(self.clone, "hash-object", "-w", "--stdin", data=text)
            _mgit(
                self.clone,
                "update-index",
                "--add",
                "--cacheinfo",
                f"100644,{blob},{path}",
                env=index,
            )
        tree = _mgit(self.clone, "write-tree", env=index)
        return _mgit(
            self.clone,
            "commit-tree",
            "--no-gpg-sign",
            tree,
            "-p",
            parent,
            "-m",
            "witness",
        )

    def _working_copy(self, files: dict[str, str]) -> Path:
        """A working copy holding the skill's scripts and *files*: the runtime's run root."""
        wc = Path(tempfile.mkdtemp(dir=self.root)) / "wc"
        scripts = wc / ".claude" / "skills" / "l9-projection-admission" / "scripts"
        shutil.copytree(SCRIPTS, scripts, ignore=shutil.ignore_patterns("__pycache__"))
        for path, text in files.items():
            target = wc / path
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
        return scripts

    def _verdict(
        self, scripts: Path, version: str, ref: str, *, owner_record: bool = True
    ) -> dict[str, Any]:
        records = self.root / "records.json"
        records.write_text(
            json.dumps(_m_records(owner_record=owner_record, merge=ref)),
            encoding="utf-8",
        )
        done = subprocess.run(
            [
                sys.executable,
                "-c",
                _MACHINERY_DRIVER,
                str(scripts),
                str(self.clone),
                version,
                ref,
                str(records),
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        self.assertEqual(done.returncode, 0, done.stderr)
        return json.loads(done.stdout)

    def test_unadmitted_intermediate_release_is_not_the_verifier_base(self) -> None:
        packet = json.dumps(_m_packet(V357))
        main = self._commit(
            self.main,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": packet,
                "docs/semantic-foundation/v3.57.1/admission-decision.json": json.dumps(
                    _m_packet("v3.57.1")
                ),
            },
        )
        _mgit(self.clone, "update-ref", f"refs/remotes/{_M_MAIN_REF}", main)
        scripts = self._working_copy(
            {
                _M_CATALOG: self.admitted_catalog,
                f"docs/semantic-foundation/{V357}/admission-decision.json": packet,
            }
        )
        verdict = self._verdict(scripts, "v3.57.1", main, owner_record=False)
        # M-DIR-FND-315 F09 (case 7): v3.57.0 below is still pending (no owner record),
        # so v3.57.1 holds on it instead of being judged against an older predecessor.
        # The verifier base is still the admitted v3.56.0, never the pending v3.57.0.
        self.assertEqual(verdict["status"], "UNRESOLVED", verdict)
        self.assertTrue(
            any("waits for v3.57.0" in r for r in verdict["reasons"]), verdict
        )
        self.assertEqual(verdict["verifier_base"], "v3.56.0", verdict)

    def test_candidate_altered_criteria_do_not_admit_an_extra_field(self) -> None:
        import yaml

        catalog = yaml.safe_load(self.admitted_catalog)
        entry = catalog["packets"]["admission_decision"]
        entry["required_semantics"] = [*entry["required_semantics"], "note"]
        record = self._commit(
            V357_COMMIT,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": json.dumps(
                    _m_packet(V357, note="admitted by the candidate's own catalog")
                )
            },
        )
        scripts = self._working_copy(
            {_M_CATALOG: yaml.safe_dump(catalog, sort_keys=False)}
        )
        verdict = self._verdict(scripts, V357, record)
        self.assertEqual(verdict["status"], "REFUSED", verdict)
        self.assertIn("packet field not admitted: note", verdict["reasons"], verdict)

    def test_stale_working_copy_catalog_is_not_read(self) -> None:
        record = self._commit(
            V357_COMMIT,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": json.dumps(
                    _m_packet(V357)
                )
            },
        )
        scripts = self._working_copy({_M_CATALOG: "packets: {}\n"})
        verdict = self._verdict(scripts, V357, record)
        self.assertEqual(verdict["status"], "ADMITTED", verdict)
        self.assertEqual(verdict["verifier_base"], "v3.56.0", verdict)


# --- FND-L7 T3 (finding F02) and T5 (finding F04): required checks, Core evidence, typed
# refusal.
#
# F02: each required check is judged by its LATEST run on the tested head, from the app main's
# rule names (GitHub Actions when it names none), over a complete paged listing; commit
# statuses never count. `Analyze (central Core)` is judged by the existing CI evidence consumer
# (check_admission_closure.ci_verification + ci_suite_obligations / core_receipt_verdict) on an
# l9.projection-admission-ci-evidence/v1 envelope built over REST.
# F04: an unreadable owner record, permission, ruleset or check evidence ends as a typed
# REFUSED ("admission evidence unreadable"), never as an exception.
# Each witness fails on the pre-fix runtime (which also reads the unpaged listing and commit
# statuses, recorded beside the new paths) and passes on the fixed one; the controls pass on
# both.

_TESTS = Path(__file__).resolve().parents[1]
if str(_TESTS) not in sys.path:
    sys.path.insert(0, str(_TESTS))

_F_HEAD = "8" * 40
_F_MERGE = "5" * 40


class _Records:
    """A RestGitHub reading recorded REST bodies; an unrecorded or failing path is unreadable."""

    def __init__(
        self,
        rt: Any,
        records: dict[str, Any],
        *,
        other: dict[tuple[str, str], Any] | None = None,
        raw: dict[str, bytes] | None = None,
        fail: tuple[str, ...] = (),
        checkout: Path | None = None,
    ) -> None:
        self.read: list[str] = []
        try:
            reader = rt.RestGitHub(checkout=checkout)
        except TypeError:  # the pre-fix reader takes no checkout
            reader = rt.RestGitHub()

        def lookup(table: dict[Any, Any], key: Any) -> Any:
            self.read.append(str(key))
            if any(str(key).startswith(prefix) for prefix in fail) or key not in table:
                raise rt.RuntimeInputError(f"GitHub read failed: {key}")
            return table[key]

        reader._get = lambda path: lookup(records, path)
        reader._get_in = lambda repo, path: lookup(other or {}, (repo, path))
        reader._get_raw = lambda path: lookup(raw or {}, path)
        self.reader = reader


def _check_rows(head: str, name: str, *rows: dict[str, Any]) -> dict[str, Any]:
    """Check-run records on *head*: the paged listing and the pre-fix unpaged one."""
    runs = [
        {
            "id": index + 1,
            "name": name,
            "head_sha": head,
            "app": {"id": 15368},
            "status": "completed",
            "conclusion": "success",
            **row,
        }
        for index, row in enumerate(rows)
    ]
    return {
        f"commits/{head}/check-runs?per_page=100&page=1": {
            "total_count": len(runs),
            "check_runs": runs,
        },
        f"commits/{head}/check-runs?per_page=100": {"check_runs": runs},
        f"commits/{head}/status": {"statuses": []},
    }


def _required(name: str) -> list[dict[str, Any]]:
    return [
        {
            "type": "required_status_checks",
            "parameters": {"required_status_checks": [{"context": name}]},
        }
    ]


class F02RequiredCheckBinding(unittest.TestCase):
    """F02 binding: the latest run of each required check, bound to head and app, all pages."""

    def _passed(
        self, *rows: dict[str, Any], records: dict[str, Any] | None = None
    ) -> bool:
        rt = runtime()
        base = {
            "pulls/381": {
                "merged": True,
                "merge_commit_sha": _F_MERGE,
                "head": {"sha": _F_HEAD},
            },
            "rules/branches/main": _required("Analyze"),
            **_check_rows(_F_HEAD, "Analyze", *rows),
            **(records or {}),
        }
        return _Records(rt, base).reader.required_checks_passed(381)

    def test_success_beside_a_later_failed_run_is_not_passed(self) -> None:
        self.assertFalse(self._passed({}, {"conclusion": "failure"}))

    def test_success_beside_a_later_pending_run_is_not_passed(self) -> None:
        self.assertFalse(
            self._passed({}, {"status": "in_progress", "conclusion": None})
        )

    def test_check_from_another_app_is_not_passed(self) -> None:
        self.assertFalse(self._passed({"app": {"id": 4376221}}))

    def test_check_run_on_another_revision_is_not_passed(self) -> None:
        self.assertFalse(self._passed({"head_sha": "9" * 40}))

    def test_incomplete_listing_is_unreadable(self) -> None:
        rt = runtime()
        short = {
            f"commits/{_F_HEAD}/check-runs?per_page=100&page=1": {
                "total_count": 2,
                "check_runs": [
                    {
                        "id": 1,
                        "name": "Analyze",
                        "head_sha": _F_HEAD,
                        "app": {"id": 15368},
                        "status": "completed",
                        "conclusion": "success",
                    }
                ],
            },
            f"commits/{_F_HEAD}/check-runs?per_page=100&page=2": {
                "total_count": 2,
                "check_runs": [],
            },
        }
        with self.assertRaises(rt.RuntimeInputError):
            self._passed({}, records=short)

    def test_control_latest_bound_success_is_passed(self) -> None:
        self.assertTrue(self._passed({"conclusion": "failure"}, {}))

    def _conflicting(self, *apps: int) -> dict[str, Any]:
        return {
            "rules/branches/main": [
                {
                    "type": "required_status_checks",
                    "parameters": {
                        "required_status_checks": [
                            {"context": "Analyze", "integration_id": app}
                            for app in apps
                        ]
                    },
                }
            ]
        }

    def test_duplicate_required_context_with_different_apps_is_a_conflict(
        self,
    ) -> None:
        """Gap 2: main naming one context under two apps is refused, never resolved."""
        rt = runtime()
        for apps in ((15368, 4376221), (4376221, 15368)):
            with (
                self.subTest(apps=apps),
                self.assertRaisesRegex(rt.RuntimeInputError, "conflict"),
            ):
                self._passed({}, records=self._conflicting(*apps))

    def test_control_duplicate_required_context_with_one_app_is_passed(
        self,
    ) -> None:
        self.assertTrue(self._passed({}, records=self._conflicting(15368, 15368)))


class F02CoreEvidenceReuse(unittest.TestCase):
    """F02 Core: `Analyze (central Core)` passes only on its CI evidence and verified receipt."""

    def setUp(self) -> None:
        import check_admission_closure as cac
        from test_check_admission_closure import build, ci_evidence

        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        repo = build(Path(holder.name) / "repo")
        suite = cac.CI_SUITES["l9-projection-admission"]
        repo.write(
            "Repo.mk",
            "repo-test: ## the starter suite\n\t@bash ops/validate-starters.sh\n",
        )
        repo.write("ops/validate-starters.sh", "#!/bin/bash\necho starters\n")
        repo.write(f"{suite}/test_example.py", "def test_x():\n    pass\n")
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "starter CI scope and the admission suites")
        self.cac = cac
        self.repo = repo
        self.main = repo.git("rev-parse", "origin/main")
        self.head = repo.git("rev-parse", "HEAD")
        self.evidence = ci_evidence(repo.root, merge_of=self.main)
        self.tested = self.evidence["tested_revision"]["sha"]

    def _receipt(self, **overrides: Any) -> None:
        from test_ci_evidence_obligation import MATRIX, receipt_files, with_artifact

        run = self.evidence["run"]
        files = receipt_files(
            self.tested, run["id"], event="pull_request", base=self.main, **overrides
        )
        name = f"{self.cac.CORE_RECEIPT_ARTIFACT}{run['id']}-1-{MATRIX}"
        with_artifact(self.evidence, files, name=name)

    def _reader(self) -> _Records:
        cac, evidence = self.cac, self.evidence
        run, job = evidence["run"], evidence["jobs"]["jobs"][0]
        attempt = f"actions/runs/{run['id']}/attempts/{run['run_attempt']}"
        artifacts = evidence.get("test_artifacts") or []
        definition = evidence["workflow_definition"]
        source, ref = definition["repository"], definition["ref"]
        path = cac.CI_DEFAULT_REQUIREMENT["workflow_path"]
        records = {
            "pulls/381": {
                "merged": True,
                "merge_commit_sha": self.tested,
                "merged_at": "2026-12-11T12:00:00Z",
                "head": {"sha": self.head},
            },
            "rules/branches/main": _required(cac.CI_DEFAULT_REQUIREMENT["job"]),
            **_check_rows(
                self.head, cac.CI_DEFAULT_REQUIREMENT["job"], {"id": job["id"]}
            ),
            f"actions/jobs/{job['id']}": {
                "id": job["id"],
                "run_id": run["id"],
                "run_attempt": run["run_attempt"],
            },
            attempt: run,
            f"{attempt}/jobs?per_page=100&page=1": evidence["jobs"],
            f"git/commits/{self.tested}": evidence["tested_revision"],
            f"actions/runs/{run['id']}/artifacts?per_page=100&page=1": {
                "total_count": len(artifacts),
                "artifacts": [a["artifact"] for a in artifacts],
            },
        }
        other = {
            (source, f"contents/{path}?ref={ref}"): definition["content"],
            (source, f"compare/{ref}...main"): evidence["workflow_ancestry"],
        }
        raw = {
            f"actions/jobs/{job['id']}/logs": evidence["job_log"]["text"].encode(),
            **{
                f"actions/artifacts/{a['artifact']['id']}/zip": base64.b64decode(
                    a["archive_base64"]
                )
                for a in artifacts
            },
        }
        return _Records(
            runtime(), records, other=other, raw=raw, checkout=self.repo.root
        )

    def test_ci_binding_that_fails_is_not_passed(self) -> None:
        self._receipt()
        self.evidence["run"]["head_commit"]["tree_id"] = "0" * 40
        self.assertFalse(self._reader().reader.required_checks_passed(381))

    def test_core_check_from_another_repository_is_not_passed(self) -> None:
        self._receipt()
        self.evidence["run"]["repository"]["full_name"] = "Quantum-L9/another"
        self.assertFalse(self._reader().reader.required_checks_passed(381))

    def test_receipt_that_fails_is_not_passed(self) -> None:
        self._receipt(verdict__job_status="failure")
        self.assertFalse(self._reader().reader.required_checks_passed(381))

    def test_no_receipt_is_not_passed(self) -> None:
        self.assertFalse(self._reader().reader.required_checks_passed(381))

    def test_verified_receipt_is_passed_on_its_evidence(self) -> None:
        self._receipt()
        records = self._reader()
        self.assertTrue(records.reader.required_checks_passed(381))
        # Judged on the receipt itself, not on the check's conclusion.
        self.assertTrue(
            any(path.endswith("/zip") for path in records.read), records.read
        )

    def test_satisfied_suites_without_a_satisfied_receipt_verdict_are_refused(
        self,
    ) -> None:
        """Gap 1: a green Core check needs a satisfied Core receipt verdict, always.

        The suite verdicts are rewritten to say "satisfied" while carrying no satisfied
        receipt verdict, the state a future suite path could reach: it must not pass.
        """
        from unittest import mock

        self._receipt()
        real = self.cac.ci_suite_obligations

        def stripped(verdicts: list[dict[str, Any]]) -> Any:
            def obligations(*args: Any, **kwargs: Any) -> Any:
                suites = real(*args, **kwargs)
                for suite in suites.values():
                    suite["status"] = "satisfied"
                    suite["artifact_evidence"]["core_receipt_verdicts"] = verdicts
                return suites

            return obligations

        for label, verdicts in (
            ("no verdict", []),
            ("no satisfied verdict", [{"artifact": "x", "status": "not_satisfied"}]),
        ):
            with (
                self.subTest(label),
                mock.patch.object(self.cac, "ci_suite_obligations", stripped(verdicts)),
            ):
                self.assertFalse(self._reader().reader.required_checks_passed(381))


class F04TypedRefusal(_Case):
    """F04: unreadable admission evidence is a typed REFUSED, never an exception."""

    def _verdict(self, *fail: str) -> Any:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        merge = subject["merge"]
        records = {
            "issues/comments/1": {
                "id": 1,
                "issue_url": "https://api.github.com/repos/Quantum-L9/.github/issues/900",
                "user": {"login": OWNER, "type": "User"},
                "performed_via_github_app": None,
                "body": _owner_line(subject),
                "created_at": "2026-12-11T11:00:00Z",
                "updated_at": "2026-12-11T11:00:00Z",
            },
            f"collaborators/{OWNER}/permission": {"permission": "admin"},
            "pulls/900": {
                "merged": True,
                "merge_commit_sha": merge,
                "merged_at": "2026-12-11T12:00:00Z",
                "head": {"sha": _F_HEAD},
            },
            f"compare/{merge}...main": {"status": "identical"},
            "rulesets?includes_parents=true&per_page=100": [],
            "rules/branches/main": _required("Analyze"),
            **_check_rows(_F_HEAD, "Analyze", {}),
        }
        github = _Records(rt, records, fail=fail).reader
        return rt.evaluate_release(checkout, subject["version"], github=github)

    def _assert_refused(self, *fail: str) -> None:
        verdict = self._verdict(*fail)
        self.assertEqual(verdict.status, "REFUSED", verdict)
        self.assertTrue(
            any(r.startswith("admission evidence unreadable") for r in verdict.reasons),
            verdict,
        )

    def test_inaccessible_comment_is_refused(self) -> None:
        self._assert_refused("issues/comments/")

    def test_permission_read_failure_is_refused(self) -> None:
        self._assert_refused("collaborators/")

    def test_ruleset_read_failure_is_refused(self) -> None:
        self._assert_refused("rulesets")

    def test_check_evidence_failure_is_refused(self) -> None:
        self._assert_refused("commits/")

    def test_control_no_failure_is_admitted(self) -> None:
        verdict = self._verdict()
        self.assertEqual(verdict.status, "ADMITTED", verdict)


# --- FND-L7 T4 (finding F03): one chain from the admitted predecessor to the effective merge.
#
# admitted predecessor -> complete subject -> exact owner decision -> exact packet bytes ->
# effective merge. The packet that admits is the one the decision's own merge introduced,
# byte for byte; the owner's record precedes that merge and was not edited after it.
# Each refusal has its own witness, and each is ADMITTED by the runtime before the fix.


def _later_commit(root: Path, parent: str, files: dict[str, str | None]) -> str:
    """A commit on *parent* writing (or, for None, deleting) *files*; HEAD moves to it."""
    for path, text in files.items():
        target = root / path
        if text is None:
            target.unlink()
        else:
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_text(text, encoding="utf-8")
    return _commit(root, "after the merge", parent=parent)


def _packet_path(subject: dict[str, str]) -> str:
    return f"docs/semantic-foundation/{subject['version']}/admission-decision.json"


class ChainBinding(_Case):
    """C2 witnesses for F03: each fails on the pre-fix runtime and passes on the fixed one."""

    def _evaluate(self, checkout: Path, github: Any, rt: Any) -> Any:
        return rt.evaluate_release(checkout, "v9.0.0", github=github, ref="HEAD")

    def test_chain_baseline_admits(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        verdict = self._evaluate(checkout, _github(rt, subject), rt)
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)

    def test_packet_added_after_the_merge_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[])
        merge = subject["merge"]
        _later_commit(
            checkout, merge, {_packet_path(subject): json.dumps(_packet(subject))}
        )
        verdict = self._evaluate(checkout, _github(rt, subject), rt)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(
            any("not the packet the effective merge" in r for r in verdict.reasons),
            verdict,
        )

    def test_packet_changed_after_the_merge_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        merged = _packet(subject)
        checkout = _release(self.root, subject, packets=[merged])
        changed = json.dumps(merged, indent=2)  # same fields, other bytes
        _later_commit(checkout, subject["merge"], {_packet_path(subject): changed})
        verdict = self._evaluate(checkout, _github(rt, subject), rt)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(
            any("changed after it landed" in r for r in verdict.reasons),
            verdict,
        )

    def test_packet_edited_after_admission_stops_every_later_release(self) -> None:
        """Tampered history fails closed: it is never skipped as a predecessor.

        An admitted packet re-written after its admission merge, keeping a valid shape, is
        REFUSED; a later release then has no admitted predecessor to fall back to.
        """
        rt = runtime()
        subject = _subject()
        merged = _packet(subject)
        checkout = _release(self.root, subject, packets=[merged])
        changed = json.dumps(merged, indent=2)  # same fields, other bytes
        _later_commit(checkout, subject["merge"], {_packet_path(subject): changed})
        with self.assertRaisesRegex(
            rt.RuntimeInputError, f"{subject['version']} cannot be verified"
        ):
            self.real_predecessor(
                checkout, "v9.0.1", github=_github(rt, subject), main_ref="HEAD"
            )

    def _rewrite_authority(self, subject: dict[str, str], checkout: Path) -> None:
        """Tamper the admitted packet AND its authority_ref, so no merge is left to compare."""
        tampered = _packet(subject)
        tampered["authority_ref"] = dict(tampered["authority_ref"], id=987654321)
        _later_commit(
            checkout, subject["merge"], {_packet_path(subject): json.dumps(tampered)}
        )

    def test_authority_ref_rewritten_to_no_record_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        self._rewrite_authority(subject, checkout)
        verdict = self._evaluate(checkout, _github(rt, subject), rt)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(any("changed after it landed" in r for r in verdict.reasons))

    def test_authority_ref_rewritten_stops_every_later_release(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        self._rewrite_authority(subject, checkout)
        with self.assertRaisesRegex(
            rt.RuntimeInputError, f"{subject['version']} cannot be verified"
        ):
            self.real_predecessor(
                checkout, "v9.0.1", github=_github(rt, subject), main_ref="HEAD"
            )

    def test_authority_ref_with_another_field_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        packet = _packet(subject)
        packet["authority_ref"] = dict(packet["authority_ref"], note="extra")
        checkout = _release(self.root, subject, packets=[packet])
        verdict = self._evaluate(checkout, _github(rt, subject), rt)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(
            any("authority_ref must be exactly" in r for r in verdict.reasons)
        )

    def test_packet_amended_on_an_unmerged_branch_is_not_refused(self) -> None:
        """Case A': a lane amends its packet before merge; main has neither commit.

        The packet has not landed, so the amendment is not tampered history: the release
        is NOT_ADMITTED (its pull request is not merged), never REFUSED.
        """
        rt = runtime()
        subject = _subject()
        merged = _packet(subject)
        checkout = _release(self.root, subject, packets=[merged])
        _later_commit(
            checkout,
            subject["merge"],
            {_packet_path(subject): json.dumps(merged, indent=2)},
        )
        _git(checkout, "update-ref", "refs/remotes/origin/main", subject["commit"])
        verdict = self._evaluate(checkout, _github(rt, subject, merged=False), rt)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertFalse(any("changed after it landed" in r for r in verdict.reasons))

    def test_packet_changed_after_landing_on_main_is_refused(self) -> None:
        """The main-side counterpart of case A': both packet commits are on main."""
        rt = runtime()
        subject = _subject()
        merged = _packet(subject)
        checkout = _release(self.root, subject, packets=[merged])
        head = _later_commit(
            checkout,
            subject["merge"],
            {_packet_path(subject): json.dumps(merged, indent=2)},
        )
        _git(checkout, "update-ref", "refs/remotes/origin/main", head)
        verdict = self._evaluate(checkout, _github(rt, subject, merged=False), rt)
        self.assertEqual(verdict.status, rt.REFUSED, verdict)
        self.assertTrue(any("changed after it landed" in r for r in verdict.reasons))

    def test_retrospective_approval_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject, decided_at="2026-12-11T13:00:00Z")
        verdict = self._evaluate(checkout, github, rt)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertTrue(any("after its merge" in r for r in verdict.reasons), verdict)

    def test_approval_edited_after_the_merge_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject, edited_at="2026-12-11T13:00:00Z")
        verdict = self._evaluate(checkout, github, rt)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertTrue(
            any("edited after its merge" in r for r in verdict.reasons), verdict
        )

    def test_unordered_approval_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject, merged_at=None)
        verdict = self._evaluate(checkout, github, rt)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertTrue(any("cannot be ordered" in r for r in verdict.reasons), verdict)

    def test_unrelated_merged_pull_request_is_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        # The owner's line sits on #901, a later merge that never touched the packet.
        unrelated = _later_commit(
            checkout, subject["merge"], {"docs/unrelated.md": "unrelated\n"}
        )
        github = _github(rt, subject)
        github.pulls[901] = {**github.pulls.pop(900), "merge_commit_sha": unrelated}
        github.comments[901] = github.comments.pop(900)
        github.main_commits.add(unrelated)
        verdict = self._evaluate(checkout, github, rt)
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertTrue(
            any("did not introduce the packet" in r for r in verdict.reasons),
            verdict,
        )


def _git_show_calls(counter: list[int]):
    real = subprocess.run

    def wrapped(*args: Any, **kwargs: Any) -> Any:
        cmd = args[0] if args else kwargs.get("args")
        if isinstance(cmd, (list, tuple)) and (
            (len(cmd) > 3 and cmd[3] == "show") or (len(cmd) > 1 and cmd[1] == "show")
        ):
            counter[0] += 1
        return real(*args, **kwargs)

    return wrapped


class InvocationLocalReuse(_Case):
    """Repeated identical committed evaluation reuses work; changed inputs do not."""

    def test_repeated_identical_call_reuses_the_committed_verdict(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        first_shows = [0]
        with mock.patch("subprocess.run", side_effect=_git_show_calls(first_shows)):
            first = rt.evaluate_release(
                checkout,
                subject["version"],
                github=github,
                main_ref="HEAD",
                ref="HEAD",
            )
        second_shows = [0]
        with mock.patch("subprocess.run", side_effect=_git_show_calls(second_shows)):
            second = rt.evaluate_release(
                checkout,
                subject["version"],
                github=github,
                main_ref="HEAD",
                ref="HEAD",
            )
        self.assertEqual(first.status, rt.ADMITTED, first)
        self.assertEqual(
            (second.status, second.reasons, second.subject_digest),
            (first.status, first.reasons, first.subject_digest),
        )
        self.assertGreater(first_shows[0], 0)
        self.assertEqual(second_shows[0], 0)
        second.reasons.append("mutated by caller")
        third = rt.evaluate_release(
            checkout,
            subject["version"],
            github=github,
            main_ref="HEAD",
            ref="HEAD",
        )
        self.assertEqual(third.reasons, first.reasons)
        self.assertIsNot(third.reasons, first.reasons)

    def test_different_ref_is_evaluated_again(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        admitted = rt.evaluate_release(
            checkout, subject["version"], github=github, ref=subject["merge"]
        )
        self.assertEqual(admitted.status, rt.ADMITTED, admitted)
        later = _later_commit(
            checkout,
            subject["merge"],
            {_packet_path(subject): json.dumps(_packet(subject, decision="reject"))},
        )
        changed = rt.evaluate_release(
            checkout, subject["version"], github=github, ref=later
        )
        self.assertNotEqual(changed.status, admitted.status, changed)

    def test_working_copy_change_is_never_reused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        before = rt.evaluate_release(
            checkout, subject["version"], github=github, ref=None
        )
        self.assertEqual(before.status, rt.ADMITTED, before)
        packet = checkout / _packet_path(subject)
        packet.write_text(
            json.dumps(_packet(subject, decision="reject")), encoding="utf-8"
        )
        after = rt.evaluate_release(
            checkout, subject["version"], github=github, ref=None
        )
        self.assertNotEqual(after.status, before.status, after)

    def test_different_readers_and_repositories_do_not_alias(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        admitted_reader = _github(rt, subject)
        rejected_reader = _github(rt, subject, line="not the owner line")
        admitted = rt.evaluate_release(
            checkout, subject["version"], github=admitted_reader, ref="HEAD"
        )
        rejected = rt.evaluate_release(
            checkout, subject["version"], github=rejected_reader, ref="HEAD"
        )
        self.assertEqual(admitted.status, rt.ADMITTED, admitted)
        self.assertNotEqual(rejected.status, rt.ADMITTED, rejected)

        other_root = self.root / "other"
        other_root.mkdir()
        other = _release(other_root, _subject(), packets=[])
        missing = rt.evaluate_release(
            other, subject["version"], github=admitted_reader, ref="HEAD"
        )
        self.assertNotEqual(missing.status, rt.ADMITTED, missing)
        again = rt.evaluate_release(
            checkout, subject["version"], github=admitted_reader, ref="HEAD"
        )
        self.assertEqual(again.status, rt.ADMITTED, again)

    def test_changed_owner_record_is_not_a_cache_hit(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        first = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertEqual(first.status, rt.ADMITTED, first)
        github.comments[900][0]["body"] = "edited owner record"
        changed = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertNotEqual(changed.status, rt.ADMITTED, changed)

    def test_wrong_digest_and_unmerged_decision_stay_rejected(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(
            self.root,
            subject,
            packets=[_packet(subject, candidate_digest="sha256:" + "0" * 64)],
        )
        github = _github(rt, subject)
        wrong = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        again = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertEqual(wrong.status, rt.NOT_ADMITTED, wrong)
        self.assertEqual(again.status, wrong.status, again)
        self.assertEqual(again.reasons, wrong.reasons)

        other = self.root / "unmerged"
        other.mkdir()
        unmerged_subject = _subject()
        unmerged_checkout = _release(
            other, unmerged_subject, packets=[_packet(unmerged_subject)]
        )
        unmerged = rt.evaluate_release(
            unmerged_checkout,
            unmerged_subject["version"],
            github=_github(rt, unmerged_subject, merged=False),
            ref="HEAD",
        )
        self.assertNotEqual(unmerged.status, rt.ADMITTED, unmerged)

    def test_default_github_reuses_one_reader_per_checkout(self) -> None:
        rt = runtime()
        first = rt.default_github(checkout=self.root)
        second = rt.default_github(checkout=self.root)
        other = rt.default_github(checkout=self.root / "elsewhere")
        self.assertIs(first, second)
        self.assertIsNot(first, other)

    def test_missing_committed_path_reads_as_absent(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        committed = cac.Tree(checkout, "HEAD")
        self.assertIsNone(
            committed.read("docs/semantic-foundation/missing-packet.json")
        )
        self.assertIsNone(
            committed.read("docs/semantic-foundation/missing-packet.json")
        )
        self.assertEqual(committed.listdir("docs/semantic-foundation/no-such-dir"), [])

    def test_committed_listdir_reuse_does_not_hide_a_working_copy_change(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        committed = cac.Tree(checkout, "HEAD")
        folder = "docs/semantic-foundation"
        first = committed.listdir(folder)
        second = committed.listdir(folder)
        self.assertEqual(first, second)
        self.assertIsNot(first, second)
        first.append("mutated-by-caller")
        self.assertEqual(committed.listdir(folder), second)
        working = cac.Tree(checkout)
        before = working.listdir(folder)
        (checkout / folder / "added-by-test").mkdir()
        after = working.listdir(folder)
        self.assertNotEqual(before, after)
        self.assertEqual(committed.listdir(folder), second)

    def test_committed_blob_reuse_does_not_hide_a_working_copy_change(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        committed = cac.Tree(checkout, "HEAD")
        path = _packet_path(subject)
        first = committed.read(path)
        second = committed.read(path)
        self.assertEqual(first, second)
        working = cac.Tree(checkout)
        before = working.read(path)
        (checkout / path).write_text("changed\n", encoding="utf-8")
        after = working.read(path)
        self.assertNotEqual(before, after)
        self.assertEqual(committed.read(path), first)


def _hide_object(case: unittest.TestCase, repo: Path, rev: str) -> Callable[[], None]:
    """Make the loose object *rev* names unavailable; return the call that restores it.

    The object is renamed in place, never deleted, and a cleanup restores it regardless.
    """
    sha = _git(repo, "rev-parse", rev)
    loose = repo / ".git" / "objects" / sha[:2] / sha[2:]
    case.assertTrue(loose.is_file(), f"{rev} is not a loose object of the fixture")
    aside = loose.with_name(loose.name + ".unavailable")
    loose.rename(aside)

    def restore() -> None:
        if aside.exists():
            aside.rename(loose)

    case.addCleanup(restore)
    return restore


class CommittedReadAvailability(_Case):
    """A genuinely absent committed path differs from an unavailable object (PR 412).

    Absence is decided by the commit's own tree. An object the tree names but git cannot
    read is UNRESOLVED, is never stored as an absence, and is read once it is available.
    """

    # These tests are about the invocation boundary itself: they open their own scopes.
    PER_TEST_INVOCATION = False

    def test_unavailable_object_is_unresolved_then_read_when_available(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        path = _packet_path(subject)
        expected = _git(checkout, "show", f"HEAD:{path}").encode()
        committed = cac.Tree(checkout, "HEAD")
        with cac.reuse_scope():
            restore = _hide_object(self, checkout, f"HEAD:{path}")
            for _ in range(2):  # a failure is not stored: the second read retries
                with self.assertRaises(cac.InputError):
                    committed.read(path)
            self.assertIsNone(committed.read(path + ".absent"))
            restore()
            self.assertEqual(committed.read(path).rstrip(b"\n"), expected)

    def test_unavailable_tree_is_unresolved_then_listed_when_available(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        folder = f"docs/semantic-foundation/{subject['version']}"
        committed = cac.Tree(checkout, "HEAD")
        with cac.reuse_scope():
            restore = _hide_object(self, checkout, f"HEAD:{folder}")
            with self.assertRaises(cac.InputError):
                committed.listdir(folder)
            with self.assertRaises(cac.InputError):
                committed.read(f"{folder}/admission-decision.json")
            self.assertEqual(committed.listdir(folder + "-absent"), [])
            restore()
            self.assertIn("admission-decision.json", committed.listdir(folder))

    def test_unavailable_subject_blob_is_unresolved_discovery(self) -> None:
        import check_admission_closure as cac
        import discover_admission_subject as disc

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        before = cac.Tree(checkout, subject["commit"])
        candidate = cac.Tree(checkout, subject["merge"])
        restore = _hide_object(
            self, checkout, f"{subject['merge']}:semantics/subject.yaml"
        )
        with cac.reuse_scope():
            with self.assertRaises(cac.InputError):
                disc.discover(checkout, before, candidate)
            restore()
            found = disc.discover(checkout, before, candidate)
        self.assertEqual(found["status"], "pass", found)

    def test_independent_evaluations_do_not_share_committed_reads(self) -> None:
        import check_admission_closure as cac

        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        path = _packet_path(subject)
        folder = f"docs/semantic-foundation/{subject['version']}"
        committed = cac.Tree(checkout, "HEAD")
        with cac.reuse_scope() as first:
            data = committed.read(path)
            listing = committed.listdir(folder)
            restore = _hide_object(self, checkout, f"HEAD:{path}")
            # Inside one invocation the committed bytes are reused.
            self.assertEqual(committed.read(path), data)
            self.assertEqual(committed.listdir(folder), listing)
            with cac.reuse_scope() as nested:
                self.assertIs(nested, first)  # a nested entry joins the invocation
                self.assertEqual(committed.read(path), data)
        # A second, independent invocation and a read outside any invocation see git.
        with cac.reuse_scope() as second:
            self.assertIsNot(second, first)
            with self.assertRaises(cac.InputError):
                committed.read(path)
        with self.assertRaises(cac.InputError):
            committed.read(path)
        self.assertIsNone(cac.current_reuse())
        restore()

    def test_unavailable_packet_keeps_the_typed_outcome_and_is_not_memoized(
        self,
    ) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        restore = _hide_object(self, checkout, f"HEAD:{_packet_path(subject)}")
        held = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertEqual(
            (held.status, held.failure),
            (rt.UNRESOLVED, rt.GIT_OBJECTS_UNREADABLE),
            held,
        )
        restore()
        admitted = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertEqual(admitted.status, rt.ADMITTED, admitted)
        # A decided outcome is reused on the same reader; it still comes back as a copy.
        again = rt.evaluate_release(
            checkout, subject["version"], github=github, ref="HEAD"
        )
        self.assertEqual(
            (again.status, again.reasons), (admitted.status, admitted.reasons)
        )
        self.assertIsNot(again.reasons, admitted.reasons)


class CommittedReadGlobAbsence(unittest.TestCase):
    """An absent committed path holding a glob character is absent, not empty (PR 412).

    Without a revision terminator, git show retries an unresolvable ``<commit>:<rel>``
    whose rel holds ``*``, ``?`` or ``[`` as a pathspec and exits 0 with no output. The
    committed read must still report such a path as absent (None), must not store it as
    empty bytes, and SC-008 must still refuse a HASHES entry naming it; a genuinely
    empty committed file still reads as b"".
    """

    GLOBS = ("docs/ghost*.md", "docs/ghost?.md", "docs/[g]host.md")

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.repo = Path(holder.name) / "repo"
        self.repo.mkdir()

    def _commit_files(self, files: dict[str, bytes]) -> None:
        _git(self.repo, "init", "--quiet")
        for rel, data in files.items():
            target = self.repo / rel
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(data)
        _commit(self.repo, "fixture")

    def test_absent_glob_path_reads_as_absent_and_is_not_stored_as_empty(
        self,
    ) -> None:
        import check_admission_closure as cac

        self._commit_files({"docs/empty.md": b"", "docs/kept.md": b"kept\n"})
        committed = cac.Tree(self.repo, "HEAD")
        for rel in self.GLOBS:
            with self.subTest(rel=rel):
                self.assertIsNone(committed.read(rel))
                with cac.reuse_scope():
                    self.assertIsNone(committed.read(rel))
                    self.assertIsNone(committed.read(rel))  # the stored absence
        # A genuinely empty committed file is still empty bytes, not absent.
        self.assertEqual(committed.read("docs/empty.md"), b"")
        with cac.reuse_scope():
            self.assertEqual(committed.read("docs/empty.md"), b"")
            self.assertEqual(committed.read("docs/empty.md"), b"")
        self.assertEqual(committed.read("docs/kept.md"), b"kept\n")

    def test_release_inventory_refuses_a_dangling_glob_hash_entry(self) -> None:
        import check_admission_closure as cac

        def sha(data: bytes) -> str:
            return hashlib.sha256(data).hexdigest()

        version = "v9.9.9"
        base = f"{cac.RELEASES}/{version}"
        manifest = (
            b"contains **1** canonical semantic YAML files\n"
            b"`semantics/a.yaml`\n"
            b"contains **1** accepted ADRs\n"
        )
        files = {
            "semantics/a.yaml": b"a: 1\n",
            "docs/adr/ADR-001-x.md": b"# ADR\n",
            "docs/adr/README.md": b"# index\n",
            f"{base}/MANIFEST.md": manifest,
        }
        for glob in self.GLOBS:
            with self.subTest(entry=glob):
                lines = [
                    f"{sha(files['semantics/a.yaml'])}  ./semantics/a.yaml",
                    f"{sha(files['docs/adr/ADR-001-x.md'])}  ./docs/adr/ADR-001-x.md",
                    f"{sha(files['docs/adr/README.md'])}  ./docs/adr/README.md",
                    f"{sha(manifest)}  ./MANIFEST.md",
                    f"{sha(b'')}  ./{glob}",
                ]
                hashes = ("\n".join(lines) + "\n").encode()
                (self.repo / base).mkdir(parents=True, exist_ok=True)
                self._commit_files({**files, f"{base}/HASHES.sha256": hashes})
                dangling = (
                    f"{version}: HASHES.sha256 hashes ./{glob}, which does not exist"
                )
                for label, tree in (
                    ("committed", cac.Tree(self.repo, "HEAD")),
                    ("worktree", cac.Tree(self.repo)),
                ):
                    verdict = cac.release_inventory(tree, version)
                    self.assertEqual(verdict["status"], "fail", (label, verdict))
                    self.assertIn(dangling, verdict["gaps"], (label, verdict))
                with cac.reuse_scope():
                    verdict = cac.release_inventory(
                        cac.Tree(self.repo, "HEAD"), version
                    )
                self.assertEqual(verdict["status"], "fail", verdict)
                self.assertIn(dangling, verdict["gaps"], verdict)
                # The complete inventory without the dangling entry passes, so the
                # refusal above is the glob entry and nothing else.
                clean = ("\n".join(lines[:-1]) + "\n").encode()
                self._commit_files({**files, f"{base}/HASHES.sha256": clean})
                passed = cac.release_inventory(cac.Tree(self.repo, "HEAD"), version)
                self.assertEqual(passed["status"], "pass", passed)


class LegacyEvidenceBinding(unittest.TestCase):
    """Legacy evidence runs at exactly the commit that keys its reuse (PR 412)."""

    # These tests are about the invocation boundary itself: they open their own scopes.
    PER_TEST_INVOCATION = False

    def test_repeated_legacy_evidence_reuses_identical_bytes(self) -> None:
        import check_admission_closure as cac

        rt = runtime()
        versions = rt.admitted_versions_at_or_below_cutover(REPO)
        self.assertTrue(versions)
        version = versions[0]
        calls = [0]
        real = subprocess.run

        def wrapped(*args: Any, **kwargs: Any) -> Any:
            cmd = args[0] if args else kwargs.get("args")
            if isinstance(cmd, (list, tuple)) and any(
                "legacy_reader_driver.py" in str(part) for part in cmd
            ):
                calls[0] += 1
            return real(*args, **kwargs)

        with cac.reuse_scope():
            first = rt.legacy_evidence(REPO, version, reader="pinned")
            with mock.patch("subprocess.run", side_effect=wrapped):
                second = rt.legacy_evidence(REPO, version, reader="pinned")
            self.assertEqual(first, second)
            self.assertEqual(calls[0], 0)
            if len(versions) > 1:
                other = rt.legacy_evidence(REPO, versions[1], reader="pinned")
                self.assertNotEqual(other, first)
        # A later, independent invocation computes its own evidence.
        with mock.patch("subprocess.run", side_effect=wrapped):
            third = rt.legacy_evidence(REPO, version, reader="pinned")
        self.assertEqual(third, first)
        self.assertEqual(calls[0], 1)

    def test_reader_runs_at_the_resolved_main_commit(self) -> None:
        import check_admission_closure as cac

        rt = runtime()
        seen: list[str] = []

        def legacy(repo: Path, version: str, *, reader: str, main_ref: str) -> bytes:
            seen.append(main_ref)
            return f"{version}@{main_ref}".encode()

        head = _git(REPO, "rev-parse", "HEAD^{commit}")
        parent = _git(REPO, "rev-parse", "HEAD~1^{commit}")
        with mock.patch.object(rt, "_legacy_evidence", side_effect=legacy):
            with cac.reuse_scope():
                by_name = rt.legacy_evidence(REPO, "v3.1.0", main_ref="HEAD")
                by_sha = rt.legacy_evidence(REPO, "v3.1.0", main_ref=head)
                older = rt.legacy_evidence(REPO, "v3.1.0", main_ref=parent)
            fresh = rt.legacy_evidence(REPO, "v3.1.0", main_ref="HEAD")
        # The reader is handed the commit, never the moving name it was resolved from.
        self.assertEqual(seen, [head, parent, head])
        self.assertEqual(by_name, f"v3.1.0@{head}".encode())
        self.assertEqual(by_sha, by_name)  # same commit: reused inside the invocation
        self.assertNotEqual(older, by_name)  # another commit is computed again
        self.assertEqual(fresh, by_name)  # an independent invocation recomputes

    def test_pinned_bytes_are_reused_only_inside_one_invocation(self) -> None:
        import check_admission_closure as cac

        rt = runtime()
        path = next(iter(rt.LEGACY_READER_PIN["files"]))
        shows = [0]
        with mock.patch("subprocess.run", side_effect=_git_show_calls(shows)):
            with cac.reuse_scope():
                first = rt._pinned_bytes(REPO, path)
                second = rt._pinned_bytes(REPO, path)
            third = rt._pinned_bytes(REPO, path)
        self.assertEqual(first, second)
        self.assertEqual(first, third)
        self.assertEqual(shows[0], 2)


# --- M-DIR-FND-315 witnesses: F04 reuse, F05 bounds, F07 typed outcomes, F08 one truth.


class F05BoundedEvidence(_Case):
    """F05: every subprocess is bounded; a read that does not finish is UNRESOLVED/timeout."""

    def test_timed_out_gh_read_raises_typed_timeout(self) -> None:
        rt = runtime()
        expired = subprocess.TimeoutExpired(["gh", "api"], 1)
        with (
            mock.patch.object(rt.subprocess, "run", side_effect=expired),
            self.assertRaises(rt.EvidenceUnavailable) as caught,
        ):
            rt.RestGitHub()._raw("repos/Quantum-L9/.github/pulls/900")
        self.assertEqual(caught.exception.failure, rt.TIMEOUT)

    def test_every_run_carries_a_timeout(self) -> None:
        rt = runtime()
        seen: list[Any] = []

        def record(argv: list[str], **kwargs: Any) -> Any:
            seen.append(kwargs.get("timeout"))
            return subprocess.CompletedProcess(argv, 0, b"{}", b"")

        with mock.patch.object(rt.subprocess, "run", side_effect=record):
            rt._run(["git", "status"], capture_output=True)
            rt._run(["gh", "api", "x"], capture_output=True)
            rt._run(["python3", "legacy.py"], capture_output=True)
        self.assertEqual(seen, [rt.GIT_TIMEOUT_S, rt.GH_TIMEOUT_S, rt.LEGACY_TIMEOUT_S])

    def test_timeout_in_owner_evidence_is_unresolved_not_refused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        reader = rt.RestGitHub()

        def timed_out(path: str) -> Any:
            raise rt.EvidenceUnavailable(rt.TIMEOUT, f"gh api {path} did not finish")

        reader._get = timed_out
        verdict = rt.evaluate_release(checkout, subject["version"], github=reader)
        self.assertEqual(verdict.status, rt.UNRESOLVED, verdict)
        self.assertEqual(verdict.failure, rt.TIMEOUT, verdict)


class F05PendingShortCircuit(_Case):
    """F05: an unmerged admission PR reads no merge, queue or check evidence."""

    def test_unmerged_pull_request_reads_no_merge_evidence(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        records = {
            "issues/comments/1": {
                "id": 1,
                "issue_url": "https://api.github.com/repos/Quantum-L9/.github/issues/900",
                "user": {"login": OWNER, "type": "User"},
                "performed_via_github_app": None,
                "body": _owner_line(subject),
                "created_at": "2026-12-11T11:00:00Z",
                "updated_at": "2026-12-11T11:00:00Z",
            },
            f"collaborators/{OWNER}/permission": {"permission": "admin"},
            "pulls/900": {
                "merged": False,
                "merge_commit_sha": None,
                "merged_at": None,
                "head": {"sha": _F_HEAD},
            },
        }
        recorded = _Records(rt, records)
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=recorded.reader
        )
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertEqual(verdict.failure, rt.UNMERGED, verdict)
        merge_reads = [
            path
            for path in recorded.read
            if path.startswith(
                ("compare/", "rulesets", "rules/", "commits/", "actions/")
            )
        ]
        self.assertEqual(merge_reads, [], recorded.read)


class F07TypedOutcomes(_Case):
    """F07: every non-admission carries a typed failure; unresolved is its own outcome."""

    def _checkout(self, **packet: Any) -> tuple[Path, dict[str, str]]:
        subject = _subject()
        packets = [] if packet.get("absent") else [_packet(subject, **packet)]
        return _release(self.root, subject, packets=packets), subject

    def test_missing_packet_is_typed(self) -> None:
        rt = runtime()
        checkout, subject = self._checkout(absent=True)
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertEqual(verdict.failure, rt.MISSING_PACKET, verdict)

    def test_absent_owner_record_is_typed(self) -> None:
        rt = runtime()
        checkout, subject = self._checkout()
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject, author="an-agent")
        )
        self.assertEqual(verdict.status, rt.NOT_ADMITTED, verdict)
        self.assertEqual(verdict.failure, rt.OWNER_APPROVAL_ABSENT, verdict)

    def test_no_reader_is_unresolved(self) -> None:
        rt = runtime()
        checkout, subject = self._checkout()
        verdict = rt.evaluate_release(checkout, subject["version"], github=None)
        self.assertEqual(verdict.status, rt.UNRESOLVED, verdict)
        self.assertEqual(verdict.failure, rt.EVIDENCE_UNAVAILABLE, verdict)

    def test_admitted_carries_no_failure(self) -> None:
        rt = runtime()
        checkout, subject = self._checkout()
        verdict = rt.evaluate_release(
            checkout, subject["version"], github=_github(rt, subject)
        )
        self.assertEqual(verdict.status, rt.ADMITTED, verdict)
        self.assertIsNone(verdict.failure, verdict)


class F08UnresolvedIsNeverCandidate(_Case):
    """F07/F08: the closure entry point reports UNRESOLVED; it never returns a status."""

    def test_entry_point_raises_unresolved(self) -> None:
        import check_admission_closure as cac

        rt = runtime()
        held = rt.Verdict(
            rt.UNRESOLVED,
            ["dependency v9.0.0 pending"],
            False,
            None,
            failure=rt.DEPENDENCY_HOLD,
        )
        tree = mock.Mock(repo=self.root, ref="HEAD")
        with (
            mock.patch.object(cac.runtime, "evaluate_release", return_value=held),
            mock.patch.object(cac.runtime, "default_github", return_value=None),
            self.assertRaises(cac.InputError) as caught,
        ):
            cac.successor_verdict(tree, "v9.1.0")
        self.assertIn("UNRESOLVED v9.1.0 (dependency_hold)", str(caught.exception))
        self.assertNotIn("CANDIDATE", str(caught.exception))


class F04InvocationReuse(_Case):
    """F04: one release at one pair of revisions is evaluated once per reader."""

    def test_second_evaluation_is_reused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        calls: list[str] = []
        real = rt._evaluate_release

        def counted(*args: Any, **kwargs: Any) -> Any:
            calls.append(args[1])
            return real(*args, **kwargs)

        with mock.patch.object(rt, "_evaluate_release", side_effect=counted):
            first = rt.evaluate_release(
                checkout, subject["version"], github=github, main_ref="HEAD", ref="HEAD"
            )
            second = rt.evaluate_release(
                checkout, subject["version"], github=github, main_ref="HEAD", ref="HEAD"
            )
        self.assertEqual(first, second)
        self.assertEqual(calls, [subject["version"]])

    def test_a_new_reader_is_not_reused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        calls: list[str] = []
        real = rt._evaluate_release

        def counted(*args: Any, **kwargs: Any) -> Any:
            calls.append(args[1])
            return real(*args, **kwargs)

        with mock.patch.object(rt, "_evaluate_release", side_effect=counted):
            for _ in range(2):
                rt.evaluate_release(
                    checkout,
                    subject["version"],
                    github=_github(rt, subject),
                    main_ref="HEAD",
                    ref="HEAD",
                )
        self.assertEqual(len(calls), 2)

    def test_working_copy_is_never_reused(self) -> None:
        rt = runtime()
        subject = _subject()
        checkout = _release(self.root, subject, packets=[_packet(subject)])
        github = _github(rt, subject)
        calls: list[str] = []
        real = rt._evaluate_release

        def counted(*args: Any, **kwargs: Any) -> Any:
            calls.append(args[1])
            return real(*args, **kwargs)

        with mock.patch.object(rt, "_evaluate_release", side_effect=counted):
            for _ in range(2):
                rt.evaluate_release(checkout, subject["version"], github=github)
        self.assertEqual(len(calls), 2)


class PerTestInvocation(unittest.TestCase):
    """Each test method is one invocation: reuse inside a test, nothing across tests."""

    PER_TEST_INVOCATION = False

    def test_each_test_runs_in_its_own_scope_and_opt_out_runs_in_none(self) -> None:
        import _invocation
        import check_admission_closure as cac

        seen: list[Any] = []

        class Probe(unittest.TestCase):
            def test_a(self) -> None:
                seen.append(cac.current_reuse())

            def test_b(self) -> None:
                seen.append(cac.current_reuse())

        class OptedOut(Probe):
            PER_TEST_INVOCATION = False

        loader = unittest.TestLoader()
        for case in (Probe, OptedOut):
            suite = _invocation.load_tests(
                loader, loader.loadTestsFromTestCase(case), None
            )
            self.assertTrue(suite.run(unittest.TestResult()).wasSuccessful())
        scoped, opted = seen[:2], seen[2:]
        self.assertTrue(all(isinstance(s, cac.ReuseStore) for s in scoped), scoped)
        self.assertIsNot(scoped[0], scoped[1])
        self.assertEqual(opted, [None, None])
        self.assertIsNone(cac.current_reuse())


class CliMainsAreOneInvocation(unittest.TestCase):
    """Each CLI ``main`` opens its own invocation scope (``@cac.reuse_invocation``).

    Opted out of the per-test scope: ``reuse_scope`` joins a scope already open, so a
    probe inside a scoped test would see a store even with a decorator removed.
    """

    PER_TEST_INVOCATION = False

    def test_each_cli_main_runs_inside_one_reuse_scope(self) -> None:
        import argparse

        import check_admission_closure as cac

        class _Probed(Exception):
            pass

        seen: list[Any] = []

        def probe(*_args: Any, **_kwargs: Any) -> Any:
            seen.append(cac.current_reuse())
            raise _Probed

        for name in (
            "discover_admission_subject",
            "materialize_packet",
            "verify_admission_evidence",
            "verify_released",
        ):
            with self.subTest(module=name):
                mod = importlib.import_module(name)
                seen.clear()
                self.assertIsNone(cac.current_reuse())
                with (
                    mock.patch.object(
                        argparse.ArgumentParser, "parse_args", side_effect=probe
                    ),
                    self.assertRaises(_Probed),
                ):
                    mod.main([])
                self.assertEqual(len(seen), 1)
                self.assertIsInstance(seen[0], cac.ReuseStore)
                self.assertIsNone(cac.current_reuse())


from _invocation import load_tests  # noqa: F401  one invocation per test
