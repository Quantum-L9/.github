"""FND-L7 acceptance tests T1-T9 for the packet-based admission runtime.

Phase A (campaign foundation-12-10) commits these tests as strict expected failures. The
recorded rule (test-integrity policy) is:

* condition: the runtime they exercise lands in Phase C [FND-A141]. Phase C is held until
  the Founder rules on the gap list [FND-A140], admits the Phase B candidates (M1 packet
  schema, M2 admission WorkflowSpec) and pins the SCE release that carries the generic
  validate entry point (M4);
* owner: lane FND-L7;
* removal trigger: Phase C removes every marker. ``strict=True`` turns an early pass into a
  failing XPASS. Each marker also pins ``raises=`` to the exception its stated reason
  produces today, so a failure for any other reason fails the test instead of hiding.

Today T1-T7, T9, G1 and G2 fail with ``ModuleNotFoundError``, because ``admission_runtime`` (the M5
runner) does not exist. T8 fails with ``AssertionError``, because decision-prose and selector
matching are still defined in the successor admission path.

The runtime contract below is a lane-local choice. It is recorded in the FND-L7 PR, and Phase C
may refine it while removing the markers:

``admission_runtime.evaluate_release(checkout, version, *, github, base=None) -> Verdict``
    ``Verdict.status`` is one of ADMITTED, NOT_ADMITTED or REFUSED. ``Verdict.reasons`` is a
    list of strings. ``Verdict.legacy_reader_consulted`` is a bool. ``Verdict.verifier_base``
    is the admitted version whose machinery verified the release.
    ``Verdict.correction_record_required`` is a bool.
``admission_runtime.RecordedGitHub(pulls=..., reviews=..., comments=..., permissions=..., main_commits=...)``
    A recorded REST reader. The runtime reads owner records only through it and never reads
    ``merged_by``.
``admission_runtime.CUTOVER_VERSION`` and ``admission_runtime.LEGACY_READER_PIN``
    ``LEGACY_READER_PIN`` maps ``commit`` and ``files`` (path to sha256) for the frozen legacy
    reader (delta section 6).
"""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import subprocess
import sys
from pathlib import Path

import pytest

SKILL = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL / "scripts"
REPO = Path(__file__).resolve().parents[5]
sys.path.insert(0, str(SCRIPTS))

PHASE_C = "runtime lands in Phase C [FND-A141]"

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


def runtime():
    """The M5 runner. It is absent until Phase C, so this raises ModuleNotFoundError today."""
    return importlib.import_module("admission_runtime")


def xfail(gap: str, raises: type[BaseException] = ModuleNotFoundError):
    return pytest.mark.xfail(
        strict=True, raises=raises, reason=f"FND-L7 {gap}: {PHASE_C}"
    )


def _subject(version: str = "v9.0.0") -> dict:
    commit = "1" * 40
    digest = hashlib.sha256(f"subject:{version}".encode()).hexdigest()
    return {"version": version, "commit": commit, "digest": digest}


def _packet(subject: dict, **override) -> dict:
    packet = {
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


def _owner_line(subject: dict) -> str:
    return (
        f"ADMIT-SUBJECT {subject['version']} {subject['commit']} "
        f"sha256:{subject['digest']} verify=PASS"
    )


def _github(
    rt, subject: dict, *, author=OWNER, app=None, line=None, merged=True, queue=True
):
    """A recorded GitHub in which comment 1 carries the owner's decision for `subject`."""
    return rt.RecordedGitHub(
        pulls={
            900: {
                "merged": merged,
                "merge_commit_sha": "2" * 40,
                "merged_by": {"login": OWNER},  # must never be consulted
                "via_merge_queue": queue,
            }
        },
        reviews={900: []},
        comments={
            900: [
                {
                    "id": 1,
                    "user": {"login": author, "type": "User"},
                    "performed_via_github_app": app,
                    "body": line if line is not None else _owner_line(subject),
                }
            ]
        },
        permissions={OWNER: "admin", "an-agent": "write"},
        main_commits={"2" * 40} if merged else set(),
    )


def _release(
    tmp_path: Path, subject: dict, *, packets=(), adr=None, readme=None
) -> Path:
    """A minimal checkout holding one successor release above the cutover."""
    version = subject["version"]
    rel = tmp_path / "docs" / "semantic-foundation" / version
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
    adr_dir = tmp_path / "docs" / "adr"
    adr_dir.mkdir(parents=True)
    (adr_dir / "ADR-999-successor.md").write_text(
        (adr or ADR047_STATUS.format(**subject)) + "\n",
        encoding="utf-8",
    )
    return tmp_path


# --------------------------------------------------------------------------- T1
@xfail("M1+M5")
@pytest.mark.parametrize(
    "prose",
    [
        "**Status:** Accepted for semantic-foundation v9.0.0 candidate.",
        "**Status:** Accepted for semantic-foundation v9.0.0. This is not admitted.",
        "**Status:** Accepted for semantic-foundation v9.0.0. “The candidate is pending.”",
        "**Status:** Accepted for semantic-foundation v9.0.0. The cаndidate is withdrawn.",
        "Withdrawn. Superseded.\n\n**Status:** Accepted for semantic-foundation v9.0.0.",
        # The literal ADR-047 case (CTO directive M-ASN-FND-04): the bare unquoted word
        # "candidate" next to a PR reference, "The candidate is Quantum-L9/.github#358, head …".
        ADR047_STATUS,
    ],
)
def test_t1_prose_immunity(tmp_path, prose):
    rt = runtime()
    subject = _subject()
    prose = prose.format(**subject)
    checkout = _release(
        tmp_path,
        subject,
        packets=[_packet(subject)],
        adr=prose,
        readme=f"Status: **ADDITIVE SUCCESSOR CANDIDATE**\n{prose}\n",
    )
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    assert verdict.status == "ADMITTED", verdict.reasons


# --------------------------------------------------------------------------- T2
@xfail("M1")
@pytest.mark.parametrize(
    "mutate",
    ["commit", "digest", "version", "decision", "schema", "two_packets"],
)
def test_t2_packet_binding(tmp_path, mutate):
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
    checkout = _release(tmp_path, subject, packets=packets)
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    assert verdict.status in {"REFUSED", "NOT_ADMITTED"}, verdict
    assert verdict.status != "ADMITTED"


# --------------------------------------------------------------------------- T3
@xfail("M1")
@pytest.mark.parametrize(
    "case", ["agent_author", "app_mediated", "wrong_digest", "no_record"]
)
def test_t3_authority(tmp_path, case):
    rt = runtime()
    subject = _subject()
    checkout = _release(tmp_path, subject, packets=[_packet(subject)])
    if case == "agent_author":
        github = _github(rt, subject, author="an-agent")
    elif case == "app_mediated":
        github = _github(rt, subject, app=AGENT_APP)
    elif case == "wrong_digest":
        github = _github(rt, _subject("v9.0.0-other"))
    else:
        github = _github(rt, subject, line="looks good")
    verdict = rt.evaluate_release(checkout, subject["version"], github=github)
    assert verdict.status != "ADMITTED", verdict


# --------------------------------------------------------------------------- T4
@xfail("M5")
def test_t4_bootstrap_uses_base_machinery(tmp_path):
    rt = runtime()
    subject = _subject()
    checkout = _release(tmp_path, subject, packets=[_packet(subject, decision="maybe")])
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
    assert verdict.verifier_base != subject["version"]
    assert verdict.status != "ADMITTED", verdict


# --------------------------------------------------------------------------- T5
@xfail("M5")
def test_t5_no_fallback_above_cutover(tmp_path):
    rt = runtime()
    subject = _subject()
    checkout = _release(tmp_path, subject, packets=[])
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    assert verdict.status == "NOT_ADMITTED"
    assert verdict.legacy_reader_consulted is False


# --------------------------------------------------------------------------- T6
@xfail("M5")
def test_t6_history_is_byte_identical_through_the_pinned_legacy_reader():
    rt = runtime()
    pin = rt.LEGACY_READER_PIN
    for rel, sha in pin["files"].items():
        raw = subprocess.run(
            ["git", "-C", str(REPO), "show", f"{pin['commit']}:{rel}"],
            check=True,
            capture_output=True,
        ).stdout
        assert hashlib.sha256(raw).hexdigest() == sha, rel
    for version in rt.admitted_versions_at_or_below_cutover(REPO):
        before = rt.legacy_evidence(REPO, version, reader="pinned")
        after = rt.evaluate_release(REPO, version, github=None).evidence_bytes
        assert before == after, version


# --------------------------------------------------------------------------- T7
@xfail("M1+M5")
def test_t7_adr047_replay_is_admitted_without_correction(tmp_path):
    rt = runtime()
    subject = _subject()
    checkout = _release(tmp_path, subject, packets=[_packet(subject)])
    verdict = rt.evaluate_release(
        checkout, subject["version"], github=_github(rt, subject)
    )
    assert verdict.status == "ADMITTED", verdict.reasons
    assert verdict.correction_record_required is False


# --------------------------------------------------------------------------- T8
# Decision-prose grammar and l9.selector mirrors that the successor path must not define
# (delta section 5). Phase C moves the survivors into the frozen legacy reader.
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


@xfail("M5 (delta §5)", raises=AssertionError)
def test_t8_single_implementation():
    offenders = []
    for path in sorted(SCRIPTS.rglob("*.py")):
        if LEGACY_DIR in path.parents:
            continue
        text = path.read_text(encoding="utf-8")
        for name, pattern in FORBIDDEN_DEFINITIONS.items():
            if pattern.search(text):
                offenders.append(f"{path.relative_to(SKILL)}: {name}")
    assert not offenders, offenders


# --------------------------------------------------------------------------- T9
@xfail("M1")
@pytest.mark.parametrize(
    "case", ["no_owner_record", "not_merged", "not_via_queue", "merged_by_only"]
)
def test_t9_effectiveness(tmp_path, case):
    rt = runtime()
    subject = _subject()
    checkout = _release(tmp_path, subject, packets=[_packet(subject)])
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
    assert verdict.status != "ADMITTED", verdict


# ------------------------------------------------------------- G1 / G2 (audit of .github#360)
# Two successor-path gaps recorded by the master audit M-ASN-FND-04. They are fixed only in the
# successor runtime (M5) and never in the frozen legacy reader, whose bytes stay pinned (T6).
# The legacy defects, read at 8dfbd788 in scripts/verify_admission_evidence.py:
#   G1: ProjectionContext._close_membership reads canonical[record["id"]]["source_invariants"]
#       unguarded (:1570): a root contract without that key raises KeyError, not UNRESOLVED.
#   G2: by_class = {s["class"]: ... for ... in self.by_source.items()} (:1524) keeps the last of
#       two sources declaring the same class, silently, instead of failing closed.
#
# Runtime contract (lane-local, Phase C may refine):
#   admission_runtime.close_membership(profile, sources) -> Closure, where `sources` is a list
#   of {"id", "class", "document", "selectors"}. Closure.status is RESOLVED or UNRESOLVED and
#   Closure.gaps lists the reasons. It never raises for malformed authority input.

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


@xfail("G1")
def test_g1_missing_source_invariants_is_unresolved_not_keyerror():
    rt = runtime()
    contracts = {
        "contracts": [{"id": "l9.contract/fixture@1"}]
    }  # no source_invariants key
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
    assert closure.status == "UNRESOLVED"
    assert any("source_invariants" in gap for gap in closure.gaps), closure.gaps


@xfail("G2")
@pytest.mark.parametrize("duplicated", ["invariants", "contracts"])
def test_g2_duplicate_class_source_fails_closed(duplicated):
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
    assert closure.status == "UNRESOLVED"
    assert any(duplicated in gap for gap in closure.gaps), closure.gaps
