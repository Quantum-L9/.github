"""Packet-based admission runtime (FND-L7 wiring, M-DIR-FND-17).

The decision input is an AdmissionDecisionPacket (``semantics/packet_catalog.yaml``
``admission_decision``): ``candidate_ref``, ``candidate_digest``, ``decision`` and
``authority_ref``. Successor acceptance reads no prose. It reads:

1. the packet, checked against the admitted field list read with git from the admission
   commit of the predecessor this runtime verifies ADMITTED (``admitted_predecessor``), never
   from the release under evaluation, a working copy or the highest release that merely
   carries a packet (trust bootstrap, delta section 7);
2. the authority ``authority_ref`` names. Its ``kind`` selects the rule:

   - ``issue_comment``: the owner's own record, read over REST: a human-authored record, not
     app-mediated, whose author holds admin permission on the repository, carrying the exact
     ``ADMIT-SUBJECT <version> <semantics tree> sha256:<digest> verify=PASS`` line the packet
     binds. The 40-hex is the approved ``semantics/`` tree, as in the owner's decisions to
     date (v3.56.0 RELEASE_VALIDATION.md): the tree of ``candidate_ref.commit``;
   - ``pull_request`` (above ``PULL_REQUEST_ABOVE`` only): the pull request that carries the
     packet. Its own merge through the merge queue is the decision. That is not this
     runtime's to allow: it accepts one only under the owner's standing decision, the record
     at ``DELEGATION`` in the revision the packet landed on (``landed_decision``). The
     pull request is read from the merge that landed the packet and the packet's claim must
     equal it. The landing change may not touch what judges it (``GATE_PATHS``), and a
     subject that changes who holds authority (``authority_changes``) still needs the
     owner's own record;
3. effectiveness: for an owner record, the pull request holding it is merged and its merge commit is on
   ``main``. How that merge is evidenced depends on whether a merge queue governed ``main``
   when it merged (M-DIR-FND-105): with a queue active, the queue built that very merge (a
   ``merge_group`` run of that pull request whose head is the merge commit); with none,
   every required check succeeded on the commit GitHub tested for it. .github has no
   queue (M-DIR-FND-118), so the no-queue path is the admission path, and an unknown
   state depends on no queue: either evidence suffices. A ``pull_request`` decision always needs the
   queue's own evidence. ``merged_by`` is never read;
4. subject binding: the merge commit's ``semantics/`` tree is the approved tree, so the
   owner's decision cannot admit any other semantics. A checkout that is not a git
   repository holding both commits is never admitted;
5. subject completeness (operator correction 2026-12-12): the complete admission subject,
   derived with the skill's own discovery, registration and canonical digest from the
   predecessor this runtime itself verifies ADMITTED (never the packet's claim, the
   checkout's HEAD or the working tree) to ``candidate_ref.commit``, has exactly the digest
   ``candidate_digest`` names. A partial subject never admits the release; independently
   admitted subjects need separate closed release candidates. An unresolved predecessor or
   an incomplete discovery is REFUSED.

Releases at or below ``CUTOVER_VERSION`` are history: they are evaluated only by the frozen
legacy reader, pinned by commit and file digests (delta section 6), and no packet is read or
written for them. Above the cutover a packet is mandatory and the legacy reader is never
consulted.

Selector and closure mechanics belong to the compiler. ``close_membership`` validates the
authority input shape (G1, G2) and then calls the compiler's own ``close_membership`` through
its public ``l9_semantic_compiler.mechanics`` seam at an exact, clean checkout; it keeps no
copy of the selector grammar.
"""

from __future__ import annotations

import base64
import hashlib
import importlib
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field, replace
from datetime import datetime
from pathlib import Path
from typing import Any, Protocol

import yaml

SKILL_SCRIPTS = Path(__file__).resolve().parent
RELEASES = "docs/semantic-foundation"
PACKET_CATALOG = "semantics/packet_catalog.yaml"
REPOSITORY = "Quantum-L9/.github"

# The last release the legacy reader governs. Above it, a packet is mandatory.
CUTOVER_VERSION = "v3.56.0"
# main's history, as verify_admission_evidence.py --main-ref defaults it.
MAIN_REF = "origin/main"

# The frozen legacy reader: the verifier exactly as merged by Quantum-L9/.github#371.
LEGACY_READER_PIN: dict[str, Any] = {
    "commit": "4eeb77b495275a23811c87ae4516b49f2cb5f237",
    "files": {
        ".claude/skills/l9-projection-admission/scripts/check_admission_closure.py": (
            "b65a891fc935fe6dc1b70622b4467c0891a4a9ee2c517bae64c5db99f35284c1"
        ),
        ".claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py": (
            "9c73f6792b099c4366775a2bb8f83ff6270cef664e753b18d3c8567e5247f0a0"
        ),
        ".claude/skills/l9-projection-admission/scripts/discover_admission_subject.py": (
            "919c4121e6569b8d0977aa5ad5b4d66a42355ac381712f1910b03998ec2ed787"
        ),
    },
}
LEGACY_ENTRY = (
    ".claude/skills/l9-projection-admission/scripts/verify_admission_evidence.py"
)

ADMITTED, NOT_ADMITTED, REFUSED = "ADMITTED", "NOT_ADMITTED", "REFUSED"
# Evidence that could not be read or decided in bounded time (F07): never ADMITTED,
# never REFUSED, never collapsed into a candidate by an entry point.
UNRESOLVED = "UNRESOLVED"
RESOLVED, UNRESOLVED = "RESOLVED", "UNRESOLVED"
DECISIONS = ("admit", "reject")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_VERSION = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
# Every name read as a decision packet, and the one name a packet may have. The others are
# read so that a second or renamed packet is refused, never overlooked.
_PACKET = re.compile(r"^admission-decision.*\.json$")
PACKET_NAME = "admission-decision.json"
_BOTS = frozenset({"github-actions", "dependabot", "copilot"})
# The app a required check must come from when main's rule names none: GitHub Actions,
# which runs the one required check (`Analyze (central Core)`) in this repository.
GITHUB_ACTIONS_APP_ID = 15368
# The required check that is Core's full-suite run. It is judged by the existing CI
# evidence consumer (check_admission_closure.ci_verification + ci_suite_obligations), never
# by its conclusion alone.
CORE_CHECK = "Analyze (central Core)"
# The two kinds of authority a packet may name, and the last release the second may not name.
ISSUE_COMMENT, PULL_REQUEST = "issue_comment", "pull_request"
PULL_REQUEST_ABOVE = "v3.68.0"
# The owner's standing decision that a pull request's own merge admits a release, and the
# canonical-JSON digest of each record that states it, without the ``DELEGATION_POINTERS`` of
# its decisions (where the owner's message is). A release is judged on the record it landed
# on, so a digest is only ever added here: removing one would un-admit what landed under it.
DELEGATION = "policies/admission-delegation.yaml"
DELEGATION_POINTERS = ("decided_at", "session", "event_id")
DELEGATIONS = frozenset(
    {"sha256:8f7b6e07ac0d4bc1fa32b3b6f86ff548e6b041fa9a080d314582be7f0d5f02bd"}
)
# What judges a packet, or allows it. A packet its own merge admits never lands with a change
# to any of these; a trailing slash names a directory. Whole directories, because a new file
# can change what runs as well as an edited one: a module put in scripts/ is imported before
# the standard library's, and make takes a GNUmakefile before the Makefile.
GATE_PATHS = (
    # The gate, this runtime, and the workflows.
    ".claude/skills/l9-projection-admission/scripts/",
    ".github/workflows/",
    # The semantic validator, the modules it imports, and in ops/fixtures/ the cases it must
    # reject; what `make setup` and `make check` run; the registry tool.
    "scripts/",
    "ops/",
    # What starts them: the makefiles make looks for, the interpreter Repo.mk prefers, and
    # the declaration Core reads.
    "GNUmakefile",
    "makefile",
    "Makefile",
    "Repo.mk",
    ".venv/",
    ".l9/",
    DELEGATION,
)
# F06: the recorded admission evidence of one released successor (CTO ruling, #407).
EVIDENCE_SCHEMA_V2 = "l9.projection-admission-ci-evidence/v2"
# The same for a release a pull request's own merge admitted: it binds that pull request where
# v2 binds the owner's comment. v2 is unchanged, and every reader reads both.
EVIDENCE_SCHEMA_V3 = "l9.projection-admission-ci-evidence/v3"
EVIDENCE_DIR = f"{RELEASES}/admission-evidence"
_PAGE = 100


class RuntimeInputError(Exception):
    """Authority or release input the runtime cannot evaluate."""


# Typed failures (F07). Each verdict that is not ADMITTED names exactly one.
MISSING_PACKET = "missing_packet"
GIT_OBJECTS_UNREADABLE = "git_objects_unreadable"
EVIDENCE_MALFORMED = "evidence_malformed"
OWNER_APPROVAL_ABSENT = "owner_approval_absent"
UNMERGED = "unmerged_pull_request"
# The packet on main names an owner record written on a pull request that had already merged:
# it never took effect and decides nothing. Pending until it is replaced, once.
INEFFECTIVE_DECISION = "ineffective_decision"
# The revision a pull_request packet landed on does not carry the owner's standing decision.
DELEGATION_ABSENT = "standing_delegation_absent"
ADMISSION_REFUSED = "refused_admission"
DEPENDENCY_HOLD = "dependency_hold"
EVIDENCE_UNAVAILABLE = "evidence_unavailable"
# The decision packet is on main and no admission evidence can be read: no recorded envelope
# in the tree and no live reader. The release is unresolved, never admitted and never a
# candidate; it is the gap between an admission merge and its evidence reaching main.
EVIDENCE_PENDING = "evidence_pending"
TIMEOUT = "timeout"
SUBJECT_MISMATCH = "subject_mismatch"


class EvidenceUnavailable(RuntimeInputError):
    """Evidence that exists but could not be read: UNRESOLVED, never REFUSED (F07).

    A timeout, a transport or permission failure, or git objects absent from the checkout.
    """

    def __init__(self, failure: str, message: str) -> None:
        super().__init__(message)
        self.failure = failure


# --------------------------------------------------------------------------- bounded runs

# Every git, gh and legacy-reader subprocess is bounded (F05). An operation that does not
# finish in time is an actionable UNRESOLVED naming it, never an indefinite wait.
GIT_TIMEOUT_S = float(os.environ.get("L9_ADMISSION_GIT_TIMEOUT_S", "120"))
GH_TIMEOUT_S = float(os.environ.get("L9_ADMISSION_GH_TIMEOUT_S", "60"))
LEGACY_TIMEOUT_S = float(os.environ.get("L9_ADMISSION_LEGACY_TIMEOUT_S", "900"))
SLOW_S = 5.0
_STARTED = time.monotonic()
STATS: dict[str, int] = {
    "evaluations": 0,
    "reused": 0,
    "settled": 0,
    "git": 0,
    "gh": 0,
    "legacy": 0,
}


def progress(message: str) -> None:
    """One phase line on stderr: elapsed seconds and what is running (F05)."""
    if os.environ.get("L9_ADMISSION_PROGRESS", "1") != "0":
        elapsed = time.monotonic() - _STARTED
        print(f"admission +{elapsed:7.1f}s {message}", file=sys.stderr, flush=True)


def _run(argv: list[str], **kwargs: Any) -> subprocess.CompletedProcess[Any]:
    """``subprocess.run`` with a bound chosen by the program it runs."""
    program = Path(str(argv[0])).name
    if program == "git":
        bound, kind = GIT_TIMEOUT_S, "git"
    elif program == "gh":
        bound, kind = GH_TIMEOUT_S, "gh"
    else:
        bound, kind = LEGACY_TIMEOUT_S, "legacy"
    STATS[kind] += 1
    kwargs.setdefault("timeout", bound)
    check = bool(kwargs.pop("check", False))
    started = time.monotonic()
    shown = " ".join(str(a) for a in argv[:8])
    try:
        return subprocess.run(argv, check=check, **kwargs)
    except subprocess.TimeoutExpired as exc:
        raise EvidenceUnavailable(
            TIMEOUT, f"{shown} did not finish within {exc.timeout:.0f}s"
        ) from exc
    except OSError as exc:
        raise EvidenceUnavailable(
            EVIDENCE_UNAVAILABLE, f"{shown} cannot run: {exc}"
        ) from exc
    finally:
        spent = time.monotonic() - started
        if spent >= SLOW_S:
            progress(f"slow operation {spent:.1f}s: {shown}")


# --------------------------------------------------------------------------- verdicts


@dataclass(frozen=True)
class Verdict:
    status: str
    reasons: list[str]
    legacy_reader_consulted: bool
    verifier_base: str | None
    correction_record_required: bool = False
    evidence_bytes: bytes = b""
    # Successor provenance, as far as evaluation got: the packet read, the approved subject
    # commit and its semantics/ tree, the owner record, and the admission merge commit.
    packet: str | None = None
    subject_commit: str | None = None
    approved_tree: str | None = None
    authority_ref: Any = None
    merge_commit: str | None = None
    # The admitted predecessor and the complete subject digest derived from it.
    predecessor: str | None = None
    subject_digest: str | None = None
    # The typed failure (F07) of a verdict that is not ADMITTED.
    failure: str | None = None


@dataclass(frozen=True)
class Closure:
    status: str
    gaps: list[str]
    selectors: list[str] = field(default_factory=list)
    members: list[dict[str, Any]] = field(default_factory=list)


# --------------------------------------------------------------------------- GitHub records


class GitHub(Protocol):
    def comment(self, comment_id: int) -> tuple[int, dict[str, Any]] | None: ...
    def pull(self, number: int) -> dict[str, Any] | None: ...
    def decision_records(
        self, comment_id: int
    ) -> tuple[dict[str, Any], dict[str, Any]] | None: ...
    def named_pull(self, number: int) -> dict[str, Any] | None: ...
    def landing_pull(self, sha: str) -> int | None: ...
    def permission(self, login: str) -> str | None: ...
    def on_main(self, sha: str) -> bool: ...
    def merged_via_queue(self, number: int) -> bool: ...
    def queue_state(self, number: int) -> str: ...
    def required_checks_passed(self, number: int) -> bool: ...


# Whether a merge queue governed main when the admission pull request merged.
QUEUE_ACTIVE, QUEUE_INACTIVE, QUEUE_UNKNOWN = "active", "inactive", "unknown"


@dataclass
class RecordedGitHub:
    """GitHub records captured from REST; the runtime reads owner records only through it.

    A pull record may carry ``queue_state`` (default ``active``) and ``required_checks``
    (default True): the merge-queue state on main at its merge, and whether every required
    check passed on the commit GitHub tested for it.
    """

    pulls: dict[int, dict[str, Any]]
    reviews: dict[int, list[dict[str, Any]]]
    comments: dict[int, list[dict[str, Any]]]
    permissions: dict[str, str]
    main_commits: set[str]

    def comment(self, comment_id: int) -> tuple[int, dict[str, Any]] | None:
        for number, records in self.comments.items():
            for record in records:
                if record.get("id") == comment_id:
                    return number, record
        return None

    def pull(self, number: int) -> dict[str, Any] | None:
        record = self.pulls.get(number)
        if record is None:
            return None
        return {
            k: record[k]
            for k in ("merged", "merge_commit_sha", "merged_at", "state")
            if k in record
        }

    def decision_records(
        self, comment_id: int
    ) -> tuple[dict[str, Any], dict[str, Any]] | None:
        found = self.comment(comment_id)
        return None if found is None else (found[1], self.pull(found[0]) or {})

    def named_pull(self, number: int) -> dict[str, Any] | None:
        return self.pull(number)

    def landing_pull(self, sha: str) -> int | None:
        found = [
            number
            for number, record in self.pulls.items()
            if record.get("merge_commit_sha") == sha and record.get("via_merge_queue")
        ]
        return found[0] if len(found) == 1 else None

    def permission(self, login: str) -> str | None:
        return self.permissions.get(login)

    def on_main(self, sha: str) -> bool:
        return sha in self.main_commits

    def merged_via_queue(self, number: int) -> bool:
        return bool((self.pulls.get(number) or {}).get("via_merge_queue"))

    def queue_state(self, number: int) -> str:
        return str((self.pulls.get(number) or {}).get("queue_state", QUEUE_ACTIVE))

    def required_checks_passed(self, number: int) -> bool:
        return bool((self.pulls.get(number) or {}).get("required_checks", True))


def _merge_queue_applies(ruleset: dict[str, Any], main_ref: str) -> bool:
    """Whether *ruleset* carries a merge-queue rule targeting the default branch."""
    if ruleset.get("target") not in (None, "branch"):
        return False
    if not any(
        rule.get("type") == "merge_queue" for rule in ruleset.get("rules") or []
    ):
        return False
    include = (((ruleset.get("conditions") or {}).get("ref_name")) or {}).get(
        "include"
    ) or []
    return any(
        ref in ("~DEFAULT_BRANCH", "~ALL", f"refs/heads/{main_ref}") for ref in include
    )


class RestGitHub:
    """The live reader: ``gh api`` GET over REST only. ``merged_by`` is never requested."""

    def __init__(
        self,
        repository: str = REPOSITORY,
        main_ref: str = "main",
        checkout: Path | None = None,
    ) -> None:
        self.repository = repository
        self.main_ref = main_ref
        # Used only to clone the candidate head the Core evidence is judged against.
        self.checkout = checkout
        # F04: within one invocation each GET is read once; nothing outlives the process.
        self._bodies: dict[str, bytes] = {}

    def _raw(self, path: str) -> bytes:
        """The body of ``GET /{path}`` exactly as GitHub serves it, read once per reader."""
        if path in self._bodies:
            return self._bodies[path]
        body = self._fetch(path)
        self._bodies[path] = body
        return body

    def _fetch(self, path: str) -> bytes:
        done = _run(
            ["gh", "api", "--method", "GET", "--allow-escape-sequences", path],
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            raise EvidenceUnavailable(
                EVIDENCE_UNAVAILABLE,
                f"GitHub read failed: {path}: {done.stderr.decode(errors='replace').strip()}",
            )
        self._bodies[path] = done.stdout
        return done.stdout

    def _get_in(self, repository: str, path: str) -> Any:
        """A JSON body of ``repos/{repository}/{path}``; unreadable is RuntimeInputError."""
        body = self._raw(f"repos/{repository}/{path}")
        try:
            return json.loads(body)
        except ValueError as exc:
            raise RuntimeInputError(f"GitHub read is not JSON: {path}: {exc}") from exc

    def _get(self, path: str) -> Any:
        return self._get_in(self.repository, path)

    def _get_raw(self, path: str) -> bytes:
        """A non-JSON body (a job log, an artifact zip) of this repository."""
        return self._raw(f"repos/{self.repository}/{path}")

    def comment(self, comment_id: int) -> tuple[int, dict[str, Any]] | None:
        record = self._get(f"issues/comments/{comment_id}")
        issue_url = record.get("issue_url") if isinstance(record, dict) else None
        tail = str(issue_url or "").rsplit("/", 1)[-1]
        if not isinstance(issue_url, str) or not tail.isdigit():
            raise RuntimeInputError(
                f"comment {comment_id} names no issue (issue_url {issue_url!r})"
            )
        return int(tail), record

    def pull(self, number: int) -> dict[str, Any] | None:
        record = self._get(f"pulls/{number}")
        return {
            "merged": record.get("merged"),
            "merge_commit_sha": record.get("merge_commit_sha"),
            "merged_at": record.get("merged_at"),
            "head_sha": (record.get("head") or {}).get("sha"),
            "state": record.get("state"),
        }

    def decision_records(
        self, comment_id: int
    ) -> tuple[dict[str, Any], dict[str, Any]] | None:
        """An owner record and the pull request it is on, whichever decision they belong to.

        For a packet that was replaced: an envelope binds ``comment`` and ``pull`` to the
        decision in effect, and this reads the recorded bodies of the one before it.
        """
        found = RestGitHub.comment(self, comment_id)
        if found is None:
            return None
        return found[1], RestGitHub.pull(self, found[0]) or {}

    def named_pull(self, number: int) -> dict[str, Any] | None:
        """The pull request a packet names, whichever decision it belongs to.

        For a packet that was replaced, as ``decision_records`` is for an owner record.
        """
        return RestGitHub.pull(self, number)

    def permission(self, login: str) -> str | None:
        return self._get(f"collaborators/{login}/permission").get("permission")

    def on_main(self, sha: str) -> bool:
        compare = self._get(f"compare/{sha}...{self.main_ref}")
        return compare.get("status") in {"identical", "ahead"}

    def merged_via_queue(self, number: int) -> bool:
        """Whether this pull request's own merge was built by the merge queue.

        Branch policy says nothing about how one pull request merged (a bypass, or a merge
        before the rule existed), so this reads the record of that merge: a successful
        ``merge_group`` run on ``gh-readonly-queue/<main>/pr-<number>-…`` whose head is the
        pull request's merge commit (the queue moves main to the group's commit).
        """
        sha = (self.pull(number) or {}).get("merge_commit_sha")
        if not isinstance(sha, str) or not _SHA.match(sha):
            return False
        prefix = f"gh-readonly-queue/{self.main_ref}/pr-{number}-"
        return any(
            str(run.get("head_branch") or "").startswith(prefix)
            for run in self._queue_runs(sha)
        )

    def _queue_runs(self, sha: str) -> list[dict[str, Any]]:
        """The successful ``merge_group`` runs whose head is *sha*."""
        runs = self._get(f"actions/runs?event=merge_group&head_sha={sha}&per_page=100")
        return [
            run
            for run in runs.get("workflow_runs") or []
            if run.get("head_sha") == sha and run.get("conclusion") == "success"
        ]

    def landing_pull(self, sha: str) -> int | None:
        """The one pull request whose merge the queue built as *sha*; None when it built none.

        Read from the landed commit alone, by the record ``merged_via_queue`` reads: nothing a
        packet or a pull request's text claims takes part. Only the run of the workflow the
        organization requires counts (Core's, ``CI_DEFAULT_REQUIREMENT``). GitHub serves that
        run under ``required_workflows``, and a workflow of this repository never, whatever
        its path or name.
        """
        import check_admission_closure as cac  # local: check_admission_closure imports this

        required = cac.CI_DEFAULT_REQUIREMENT["workflow_path"]
        owned = f"/repos/{self.repository}/actions/required_workflows/"
        named = re.compile(rf"^gh-readonly-queue/{re.escape(self.main_ref)}/pr-(\d+)-")
        found = {
            int(match[1])
            for run in self._queue_runs(sha)
            if run.get("path") == required
            and owned in str(run.get("workflow_url") or "")
            and (match := named.match(str(run.get("head_branch") or "")))
        }
        return found.pop() if len(found) == 1 else None

    def queue_state(self, number: int) -> str:
        """The merge-queue state on main when this pull request merged.

        A ruleset carrying a ``merge_queue`` rule for main counts as it stood at the merge:
        last changed at or before ``merged_at``, its current enforcement is the enforcement
        then. A queue ruleset changed after the merge leaves that state unknown; GitHub
        keeps no ruleset history to read it from.
        """
        merged_at = (self.pull(number) or {}).get("merged_at")
        if not isinstance(merged_at, str):
            return QUEUE_UNKNOWN
        listed = self._get("rulesets?includes_parents=true&per_page=100")
        state = QUEUE_INACTIVE
        for entry in listed if isinstance(listed, list) else []:
            ruleset = self._get(f"rulesets/{entry.get('id')}?includes_parents=true")
            if not _merge_queue_applies(ruleset, self.main_ref):
                continue
            updated = ruleset.get("updated_at")
            if not isinstance(updated, str) or _instant(updated) > _instant(merged_at):
                state = QUEUE_UNKNOWN if state != QUEUE_ACTIVE else state
            elif ruleset.get("enforcement") == "active":
                state = QUEUE_ACTIVE
        return state

    def _paged(self, path: str, key: str) -> list[dict[str, Any]]:
        """Every entry of a paged REST listing; a listing short of its total is unreadable."""
        entries: list[dict[str, Any]] = []
        page = 1
        while True:
            doc = self._get(
                f"{path}{'&' if '?' in path else '?'}per_page={_PAGE}&page={page}"
            )
            batch = doc.get(key) if isinstance(doc, dict) else None
            total = doc.get("total_count") if isinstance(doc, dict) else None
            if (
                not isinstance(batch, list)
                or isinstance(total, bool)
                or not isinstance(total, int)
            ):
                raise RuntimeInputError(f"{path}: the listing is malformed")
            entries += batch
            if not batch or len(entries) >= total:
                break
            page += 1
        if len(entries) != total or not all(isinstance(e, dict) for e in entries):
            raise RuntimeInputError(
                f"{path}: the listing is incomplete ({len(entries)} of {total} {key})"
            )
        return entries

    def required_checks_passed(self, number: int) -> bool:
        """Whether every check main requires succeeded on the commit GitHub tested.

        A pull request's checks run on its merge ref and report on its head commit, which
        is the commit GitHub gated the merge on. No required check means nothing proves CI.
        Each required check is judged by its LATEST run on that commit (a later failed or
        pending run supersedes an earlier success), bound to the tested head and to the app
        main's rule names (GitHub Actions when it names none). Commit statuses never count.
        Core's check is judged by its CI evidence (``core_check_passed``). Evidence that
        cannot be read completely raises RuntimeInputError.
        """
        head = (self.pull(number) or {}).get("head_sha")
        if not isinstance(head, str) or not _SHA.match(head):
            return False
        required: dict[str, Any] = {}
        for rule in self._get(f"rules/branches/{self.main_ref}") or []:
            if rule.get("type") != "required_status_checks":
                continue
            for check in (rule.get("parameters") or {}).get(
                "required_status_checks"
            ) or []:
                context = check.get("context")
                if not context:
                    continue
                app = check.get("integration_id")
                if context in required and required[context] != app:
                    raise RuntimeInputError(
                        f"main's rules require {context!r} from conflicting apps "
                        f"({required[context]} and {app}): the conflict is not resolved"
                    )
                required[context] = app
        if not required:
            return False
        runs = self._paged(f"commits/{head}/check-runs", "check_runs")
        for context, app in required.items():
            named = [run for run in runs if run.get("name") == context]
            if not named:
                return False
            latest = max(named, key=lambda run: int(run.get("id") or 0))
            if (
                latest.get("head_sha") != head
                or (latest.get("app") or {}).get("id") != (app or GITHUB_ACTIONS_APP_ID)
                or latest.get("status") != "completed"
                or latest.get("conclusion") != "success"
            ):
                return False
            if context == CORE_CHECK and not self.core_check_passed(
                number, head, latest
            ):
                return False
        return True

    def core_evidence(self, check: dict[str, Any]) -> dict[str, Any]:
        """The existing ``l9.projection-admission-ci-evidence/v1`` envelope, over REST.

        It groups GitHub's own records of the run attempt behind Core's check run (whose id
        is its job id), as ``check_admission_closure.load_ci_evidence`` documents them.
        """
        import check_admission_closure as cac  # local: check_admission_closure imports this

        job_id = check.get("id")
        job = self._get(f"actions/jobs/{job_id}")
        run_id, attempt = job.get("run_id"), job.get("run_attempt")
        base = f"actions/runs/{run_id}/attempts/{attempt}"
        jobs = self._paged(f"{base}/jobs", "jobs")
        text = self._get_raw(f"actions/jobs/{job_id}/logs").decode("utf-8", "replace")
        run = self._get(base)
        evidence: dict[str, Any] = {
            "schema": cac.CI_EVIDENCE_SCHEMA,
            "run": run,
            "jobs": {"total_count": len(jobs), "jobs": jobs},
            "job_log": {"job_id": job_id, "text": text},
        }
        lines = cac._log_lines(text)
        requirement = cac.CI_DEFAULT_REQUIREMENT
        core = sorted(cac._log_values(lines, "CORE_SHA"))
        if len(core) == 1:
            source = requirement["workflow_repository"]
            evidence["workflow_definition"] = {
                "repository": source,
                "ref": core[0],
                "content": self._get_in(
                    source, f"contents/{requirement['workflow_path']}?ref={core[0]}"
                ),
            }
            evidence["workflow_ancestry"] = self._get_in(
                source, f"compare/{core[0]}...main"
            )
        revisions = sorted(set(cac._log_entries(lines, "REVISION")))
        if run.get("event") in cac.CI_MERGE_EVENTS and len(revisions) == 1:
            evidence["tested_revision"] = self._get(f"git/commits/{revisions[0]}")
        artifacts = self._paged(f"actions/runs/{run_id}/artifacts", "artifacts")
        evidence["test_artifacts"] = [
            {
                "artifact": artifact,
                "archive_base64": base64.b64encode(
                    self._get_raw(f"actions/artifacts/{artifact.get('id')}/zip")
                ).decode(),
            }
            for artifact in artifacts
            if str(artifact.get("name") or "").startswith(cac.CORE_RECEIPT_ARTIFACT)
        ]
        return evidence

    def core_check_passed(self, number: int, head: str, check: dict[str, Any]) -> bool:
        """Core's check, judged by the existing CI evidence consumer on the candidate head.

        ``ci_verification`` binds the run to the head, its tested merge to main as it stood
        at the decision's merge (the merge commit's first parent), and the workflow to Core;
        ``ci_suite_obligations`` then requires every suite satisfied, which only a verified
        Core receipt does.
        """
        import check_admission_closure as cac  # local: check_admission_closure imports this

        if self.checkout is None:
            raise RuntimeInputError(
                "no checkout: the Core evidence cannot be judged against the candidate head"
            )
        evidence = self.core_evidence(check)
        merge = (self.pull(number) or {}).get("merge_commit_sha")
        with tempfile.TemporaryDirectory() as tmp:
            clone = Path(tmp) / "candidate"
            steps = (
                [
                    "clone",
                    "--quiet",
                    "--shared",
                    "--no-checkout",
                    str(self.checkout),
                    str(clone),
                ],
                ["-C", str(clone), "update-ref", "--no-deref", "HEAD", head],
            )
            for args in steps:
                done = _run(["git", *args], capture_output=True, text=True, check=False)
                if done.returncode != 0:
                    raise RuntimeInputError(
                        f"candidate head {head} unreadable: {done.stderr.strip()}"
                    )
            main = _run(
                [
                    "git",
                    "-C",
                    str(clone),
                    "rev-parse",
                    "--verify",
                    "--quiet",
                    f"{merge}^1",
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if main.returncode != 0:
                raise RuntimeInputError(
                    f"the merge {merge} has no readable first parent"
                )
            ci = cac.ci_verification(clone, evidence, main_revision=main.stdout.strip())
            if ci["status"] != "satisfied":
                return False
            suites = cac.ci_suite_obligations(clone, ci, evidence)
        return bool(suites) and all(
            s["status"] == "satisfied"
            and any(
                verdict.get("status") == "satisfied"
                for verdict in (s.get("artifact_evidence") or {}).get(
                    "core_receipt_verdicts"
                )
                or []
            )
            for s in suites.values()
        )


class RecordingGitHub(RestGitHub):
    """The live reader for one *target* release, keeping every body it reads (F06 capture).

    Only the target's own evaluation is recorded: a predecessor evaluated on the way is read
    by ``plain``, so each envelope holds one release's evidence.
    """

    def __init__(self, target: str, checkout: Path | None = None) -> None:
        super().__init__(checkout=checkout)
        self.target = target
        self.plain = RestGitHub(checkout=checkout)
        self.records: dict[str, bytes] = {}

    def _fetch(self, path: str) -> bytes:
        body = super()._fetch(path)
        self.records[path] = body
        return body

    def envelope(self, verdict: Verdict, captured_at: str) -> dict[str, Any]:
        ref = verdict.authority_ref if isinstance(verdict.authority_ref, dict) else {}
        by_pull = ref.get("kind") == PULL_REQUEST
        return {
            "schema": EVIDENCE_SCHEMA_V3 if by_pull else EVIDENCE_SCHEMA_V2,
            "version": self.target,
            "captured_at": captured_at,
            "authority_pull_request" if by_pull else "authority_comment_id": ref.get(
                "id"
            ),
            "merge_commit_sha": verdict.merge_commit,
            "records": {
                path: {
                    "sha256": hashlib.sha256(body).hexdigest(),
                    "body_base64": base64.b64encode(body).decode(),
                }
                for path, body in sorted(self.records.items())
            },
        }


class EnvelopeGitHub(RestGitHub):
    """Offline replay of one release's envelope: the live checks over recorded bodies.

    A body the envelope does not hold is unavailable, never fetched. The authority (the owner
    comment, or in v3 the pull request) and the admission merge it serves must be the ones the
    envelope binds.
    """

    def __init__(self, envelope: dict[str, Any], checkout: Path | None = None) -> None:
        super().__init__(checkout=checkout)
        self.envelope = envelope
        self.bodies = {
            path: base64.b64decode(record["body_base64"])
            for path, record in envelope["records"].items()
        }

    def _fetch(self, path: str) -> bytes:
        if path not in self.bodies:
            raise EvidenceUnavailable(
                EVIDENCE_UNAVAILABLE,
                f"{self.envelope['version']} admission evidence holds no record of {path}",
            )
        return self.bodies[path]

    def bind(self, authority: dict[str, Any]) -> None:
        """Refuse a packet whose pull request, or whose kind, the envelope does not bind."""
        bound = self.envelope.get("authority_pull_request")
        named = authority["id"] if authority["kind"] == PULL_REQUEST else None
        if bound != named:
            raise EvidenceUnavailable(
                EVIDENCE_MALFORMED,
                f"{self.envelope['version']} admission evidence binds "
                f"{f'pull request #{bound}' if bound else 'an owner comment'}, the packet "
                f"names {authority['kind']} {authority['id']}",
            )

    def comment(self, comment_id: int) -> tuple[int, dict[str, Any]] | None:
        bound = self.envelope.get("authority_comment_id")
        if comment_id != bound:
            raise EvidenceUnavailable(
                EVIDENCE_MALFORMED,
                f"{self.envelope['version']} admission evidence binds comment {bound}, "
                f"the packet names {comment_id}",
            )
        return super().comment(comment_id)

    def pull(self, number: int) -> dict[str, Any] | None:
        record = super().pull(number)
        bound = self.envelope["merge_commit_sha"]
        if (record or {}).get("merge_commit_sha") != bound:
            raise EvidenceUnavailable(
                EVIDENCE_MALFORMED,
                f"{self.envelope['version']} admission evidence binds merge {bound}, "
                f"its pull request #{number} record names "
                f"{(record or {}).get('merge_commit_sha')}",
            )
        return record


def _envelope_raw(checkout: Path, path: str, ref: str | None) -> bytes | None:
    """The envelope bytes at *ref*, or from the working tree when *ref* is None."""
    if ref is None:
        target = Path(checkout) / path
        if not target.is_file():
            return None
        return target.read_bytes()
    listed = _run(
        ["git", "-C", str(checkout), "ls-tree", "--name-only", ref, "--", path],
        capture_output=True,
        text=True,
    )
    if listed.returncode != 0:
        raise EvidenceUnavailable(
            GIT_OBJECTS_UNREADABLE, f"{ref}: {listed.stderr.strip()}"
        )
    if not listed.stdout.strip():
        return None
    shown = _run(
        ["git", "-C", str(checkout), "show", f"{ref}:{path}"], capture_output=True
    )
    if shown.returncode != 0:
        raise EvidenceUnavailable(GIT_OBJECTS_UNREADABLE, f"{ref}:{path} is unreadable")
    return shown.stdout


def evidence_envelope(
    checkout: Path, version: str, ref: str | None
) -> dict[str, Any] | None:
    """The admission evidence of *version* at *ref*, checked; None when there is none.

    A present envelope that is unreadable, malformed, bound to another release or whose body
    digests do not match raises EvidenceUnavailable (EVIDENCE_MALFORMED): typed UNRESOLVED.

    Predecessor evaluation reads an admitted release at origin/main. The captured envelope
    for that release is committed on the candidate before it is on main, so an absent
    envelope at *ref* is read from this checkout when the file is present there.
    """
    path = f"{EVIDENCE_DIR}/{version}.json"
    raw = _envelope_raw(Path(checkout), path, ref)
    if raw is None and ref is not None:
        raw = _envelope_raw(Path(checkout), path, None)
    if raw is None:
        return None
    return checked_envelope(raw, version, path)


def checked_envelope(raw: bytes, version: str, path: str) -> dict[str, Any]:
    """*raw* as the admission evidence of *version*; EvidenceUnavailable when it is not."""

    def malformed(why: str) -> EvidenceUnavailable:
        return EvidenceUnavailable(EVIDENCE_MALFORMED, f"{path}: {why}")

    try:
        doc = json.loads(raw)
    except ValueError as exc:
        raise malformed(f"not JSON ({exc})") from exc
    schema = doc.get("schema") if isinstance(doc, dict) else None
    if schema not in (EVIDENCE_SCHEMA_V2, EVIDENCE_SCHEMA_V3):
        raise malformed(f"not a {EVIDENCE_SCHEMA_V2} or {EVIDENCE_SCHEMA_V3} object")
    if doc.get("version") != version:
        raise malformed(f"records {doc.get('version')!r}, not {version}")
    if not isinstance(doc.get("captured_at"), str):
        raise malformed("no capture time")
    binds = {
        EVIDENCE_SCHEMA_V2: "authority_comment_id",
        EVIDENCE_SCHEMA_V3: "authority_pull_request",
    }
    for name in binds.values():
        if name != binds[schema] and name in doc:
            raise malformed(f"{schema} does not bind {name}")
    authority = doc.get(binds[schema])
    if isinstance(authority, bool) or not isinstance(authority, int):
        raise malformed(f"{binds[schema]} is not an integer")
    if not isinstance(doc.get("merge_commit_sha"), str) or not _SHA.match(
        doc["merge_commit_sha"]
    ):
        raise malformed("merge_commit_sha is not a commit sha")
    records = doc.get("records")
    if not isinstance(records, dict) or not records:
        raise malformed("no records")
    for name, record in records.items():
        if not isinstance(record, dict) or not isinstance(
            record.get("body_base64"), str
        ):
            raise malformed(f"record {name} is malformed")
        try:
            body = base64.b64decode(record["body_base64"], validate=True)
        except ValueError as exc:
            raise malformed(f"record {name} is not base64") from exc
        if hashlib.sha256(body).hexdigest() != record.get("sha256"):
            raise malformed(f"record {name} does not match its sha256")
    return doc


def _instant(stamp: str) -> datetime:
    return datetime.fromisoformat(stamp.replace("Z", "+00:00"))


# --------------------------------------------------------------------------- versions


def _key(version: str) -> tuple[int, int, int]:
    match = _VERSION.match(version)
    if not match:
        raise RuntimeInputError(f"not a release version: {version}")
    return int(match[1]), int(match[2]), int(match[3])


def _versions(repo: Path) -> list[str]:
    root = repo / RELEASES
    if not root.is_dir():
        return []
    return sorted((p.name for p in root.iterdir() if _VERSION.match(p.name)), key=_key)


def _packets(repo: Path, version: str) -> list[Path]:
    root = repo / RELEASES / version
    if not root.is_dir():
        return []
    return sorted(p for p in root.iterdir() if _PACKET.match(p.name))


def _packet_texts(repo: Path, version: str, ref: str | None) -> list[tuple[str, str]]:
    """``(path, text)`` of each decision packet of *version*, at git *ref* or on disk."""
    if ref is None:
        return [
            (f"{RELEASES}/{version}/{p.name}", p.read_text(encoding="utf-8"))
            for p in _packets(repo, version)
        ]
    where = f"{ref}:{RELEASES}/{version}"
    if not _resolves(repo, ref):
        raise EvidenceUnavailable(
            GIT_OBJECTS_UNREADABLE, f"revision {ref} is not a commit in the checkout"
        )
    listed = _run(
        [
            "git",
            "-C",
            str(repo),
            "ls-tree",
            "--name-only",
            f"{ref}",
            "--",
            f"{RELEASES}/{version}/",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if listed.returncode != 0:
        raise EvidenceUnavailable(
            GIT_OBJECTS_UNREADABLE,
            f"{where} unreadable: {listed.stderr.strip()[-300:]}",
        )
    texts = []
    names = (n.rsplit("/", 1)[-1] for n in listed.stdout.splitlines())
    for name in sorted(n for n in names if _PACKET.match(n)):
        shown = _run(
            ["git", "-C", str(repo), "show", f"{where}/{name}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if shown.returncode != 0:
            raise EvidenceUnavailable(
                GIT_OBJECTS_UNREADABLE, f"{where}/{name} listed but unreadable"
            )
        texts.append((f"{RELEASES}/{version}/{name}", shown.stdout))
    return texts


def is_successor(version: str) -> bool:
    """Whether *version* is above the cutover: admitted only by its decision packet."""
    return _key(version) > _key(CUTOVER_VERSION)


def default_github(checkout: Path | None = None) -> GitHub:
    """The GitHub reader the skill's entry points use. Tests replace it.

    *checkout* is used only to clone the candidate head Core's evidence is judged on. One
    reader per checkout for the life of the process (F04), so every entry point and every
    recursive predecessor evaluation shares its read-once GitHub bodies.
    """
    key = str(Path(checkout).resolve()) if checkout is not None else ""
    reader = _READERS.get(key)
    if reader is None:
        reader = _READERS[key] = RestGitHub(checkout=checkout)
    return reader


_READERS: dict[str, GitHub] = {}


# --------------------------------------------------------------------------- packet


def packet_fields(checkout: Path, admission_commit: str) -> list[str]:
    """The admitted AdmissionDecisionPacket fields, read with git at *admission_commit*.

    *admission_commit* is the admission commit of the predecessor ``admitted_predecessor``
    verifies ADMITTED: the verifier machinery is that admitted tree, never a working copy,
    the release under evaluation or a release that merely carries a packet. The admitted
    tree defines the packet catalog as the admission machinery; no admission workflow spec,
    criteria profile or compiler pin is admitted, so none is read.
    """
    shown = _run(
        ["git", "-C", str(checkout), "show", f"{admission_commit}:{PACKET_CATALOG}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if shown.returncode != 0:
        raise RuntimeInputError(
            f"{PACKET_CATALOG} unreadable at the admitted predecessor's admission "
            f"commit {admission_commit}"
        )
    catalog = yaml.safe_load(shown.stdout) or {}
    entry = (catalog.get("packets") or {}).get("admission_decision") or {}
    if entry.get("canonical_name") != "AdmissionDecisionPacket":
        raise RuntimeInputError(f"{PACKET_CATALOG} declares no AdmissionDecisionPacket")
    fields = entry.get("required_semantics")
    if not isinstance(fields, list) or not fields:
        raise RuntimeInputError(
            "AdmissionDecisionPacket declares no required semantics"
        )
    return [str(f) for f in fields]


def packet_problems(packet: Any, fields: list[str], version: str) -> list[str]:
    if not isinstance(packet, dict):
        return ["packet is not a JSON object"]
    problems = [f"packet field missing: {f}" for f in fields if f not in packet]
    extra = sorted(set(packet) - set(fields))
    problems += [f"packet field not admitted: {f}" for f in extra]
    if problems:
        return problems
    ref = packet["candidate_ref"]
    if not isinstance(ref, dict) or set(ref) != {"version", "commit"}:
        problems.append("candidate_ref must be {version, commit}")
    else:
        if ref["version"] != version:
            problems.append(
                f"candidate_ref.version {ref['version']!r} is not {version}"
            )
        if not isinstance(ref["commit"], str) or not _SHA.match(ref["commit"]):
            problems.append("candidate_ref.commit is not a full commit id")
    if not isinstance(packet["candidate_digest"], str) or not _DIGEST.match(
        packet["candidate_digest"]
    ):
        problems.append("candidate_digest is not a sha256 digest")
    if packet["decision"] not in DECISIONS:
        problems.append(f"decision must be one of {list(DECISIONS)}")
    authority = packet["authority_ref"]
    if (
        not isinstance(authority, dict)
        or set(authority) != {"repository", "kind", "id"}
        or authority.get("repository") != REPOSITORY
        or authority.get("kind") not in (ISSUE_COMMENT, PULL_REQUEST)
        or type(authority.get("id")) is not int
        or authority["id"] <= 0
    ):
        problems.append(
            f"authority_ref must be exactly {{repository, kind, id}} naming an "
            f"{ISSUE_COMMENT} or {PULL_REQUEST} id on {REPOSITORY}"
        )
    elif authority["kind"] == PULL_REQUEST and _key(version) <= _key(
        PULL_REQUEST_ABOVE
    ):
        problems.append(
            f"a {PULL_REQUEST} decision is accepted only above {PULL_REQUEST_ABOVE}: "
            f"{version} is admitted by the owner's own record"
        )
    return problems


def by_pull_request(packet: Any) -> bool:
    """Whether *packet* names a pull request, not an owner's comment, as its authority."""
    authority = packet.get("authority_ref") if isinstance(packet, dict) else None
    return isinstance(authority, dict) and authority.get("kind") == PULL_REQUEST


def semantics_tree(repo: Path, commit: str) -> str | None:
    """The ``semantics/`` tree of *commit* in *repo*, or None when it cannot be resolved."""
    if not isinstance(commit, str) or not _SHA.match(commit):
        return None
    done = _run(
        [
            "git",
            "-C",
            str(repo),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{commit}:semantics",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    tree = done.stdout.strip()
    return tree if done.returncode == 0 and _SHA.match(tree) else None


def owner_line(packet: dict[str, Any], tree: str) -> str:
    """The exact line the owner writes: version, approved ``semantics/`` tree, subject digest."""
    ref = packet["candidate_ref"]
    return f"ADMIT-SUBJECT {ref['version']} {tree} {packet['candidate_digest']} verify=PASS"


def authority_problems(
    packet: dict[str, Any], github: GitHub, tree: str
) -> tuple[list[str], int | None]:
    """Problems with the authority the packet names, and the pull request it is on.

    A pull request carries no record to read: whether its merge may decide is
    ``landed_decision`` after the merge and ``verify_released.incoming`` before it.
    """
    if by_pull_request(packet):
        return [], packet["authority_ref"]["id"]
    found = github.comment(packet["authority_ref"]["id"])
    if found is None:
        return ["authority_ref names no GitHub record"], None
    number, record = found
    user = record.get("user") or {}
    login = str(user.get("login") or "")
    problems = []
    if user.get("type") != "User" or login.endswith("[bot]") or login in _BOTS:
        problems.append(f"authority record author {login!r} is not a human account")
    if record.get("performed_via_github_app"):
        problems.append("authority record was posted through a GitHub App")
    if github.permission(login) != "admin":
        problems.append(f"authority record author {login!r} lacks admin permission")
    lines = str(record.get("body") or "").splitlines()
    if owner_line(packet, tree) not in (line.strip() for line in lines):
        problems.append(
            "authority record does not carry the packet's ADMIT-SUBJECT line"
        )
    return problems, number


def effectiveness_problems(number: int, github: GitHub) -> tuple[list[str], str | None]:
    """Problems with the decision's merge, and the merge commit when there is one."""
    pull = github.pull(number) or {}
    problems = []
    if pull.get("merged") is not True:
        # Known pending: nothing about a merge that has not happened is read (F05).
        return [f"pull request #{number} holding the decision is not merged"], None
    sha = pull.get("merge_commit_sha")
    if not isinstance(sha, str) or not github.on_main(sha):
        problems.append(f"pull request #{number} merge commit is not on main")
        sha = None
    problems += merge_evidence_problems(number, github)
    return problems, sha


def merge_evidence_problems(number: int, github: GitHub) -> list[str]:
    """How the admission merge must be evidenced, by the queue state on main at the merge.

    The path is read from the rulesets as they stood at the merge, never assumed. A queue
    that was demonstrably active at the merge must have built it (its ``merge_group``
    evidence): that is main since ruleset ``merge-que`` became active (#434). With no queue
    active at the merge (the releases merged under M-DIR-FND-118), every required check
    passed on the commit GitHub tested for the pull request. A state that cannot be
    established (a disabled queue ruleset edited after the merge) depends on no queue:
    either evidence proves the merge. ``merged_by`` is never read.
    """
    state = github.queue_state(number)
    where = f"pull request #{number}"
    if state == QUEUE_ACTIVE:
        if github.merged_via_queue(number):
            return []
        reason = (
            f"{where}: a merge queue was active on main at its merge, but no "
            "merge_group run of this pull request built the merge commit"
        )
        return [reason]
    if github.required_checks_passed(number):
        return []
    if state != QUEUE_INACTIVE and github.merged_via_queue(number):
        return []
    reason = (
        f"{where}: no merge queue was active on main at its merge, and its "
        "required checks did not all succeed"
        if state == QUEUE_INACTIVE
        else f"{where}: the merge-queue state on main at its merge cannot be "
        "established, its required checks did not all succeed, and no merge_group "
        "run of this pull request built the merge commit"
    )
    return [reason]


def binding_problems(
    checkout: Path,
    tree: str,
    merge_sha: str,
    *,
    version: str | None = None,
    commit: str | None = None,
) -> list[str]:
    """The owner's decision admits exactly the approved tree, and main must carry it.

    The plain case: the decision's merge commit carries exactly the approved ``semantics/``
    tree. That is every release admitted by the pull request that introduced its semantics.

    The candidate-first case: a release whose semantics were merged to main as a candidate
    before the decision, with a later candidate merged on top of it. Main then carries more
    than this release, and no merge can carry the approved tree again. The decision still
    binds when all of these hold, and nothing else does:

    - the approved subject commit (*commit*) is an ancestor of the decision's merge, so main
      contains the approved subject;
    - the decision's merge changes no ``semantics/`` (its tree is its first parent's), so the
      decision brings in nothing the owner did not see;
    - a release above *version* was already recorded on main before the merge (at its first
      parent). The semantics main holds beyond the approved tree belong to that release,
      which needs its own decision: until then it is pending and is never read as admitted.

    The approved tree stays the tree of the subject commit, and the subject is still derived
    from the admitted predecessor to that commit, so the owner's line is unchanged.
    """
    merged = semantics_tree(checkout, merge_sha)
    if merged is None:
        return [f"merge commit {merge_sha} has no semantics/ tree in the checkout"]
    if merged == tree:
        return []
    mismatch = (
        f"merge commit {merge_sha} carries semantics/ tree {merged}, "
        f"not the approved tree {tree}"
    )
    if version is None or commit is None:
        return [mismatch]
    parent = _commit_of(checkout, f"{merge_sha}^1")
    if parent is None:
        return [mismatch + f": merge commit {merge_sha} has no parent in the checkout"]
    if not _is_ancestor(checkout, commit, merge_sha):
        return [mismatch + f": the approved subject {commit} is not in its history"]
    if semantics_tree(checkout, parent) != merged:
        return [mismatch + ": the decision's own merge changed semantics/"]
    try:
        later = [v for v in _versions_at(checkout, parent) if _key(v) > _key(version)]
    except RuntimeInputError:
        later = []
    if not later:
        return [
            mismatch
            + f": no release above {version} was recorded on main before the merge, "
            "so nothing accounts for the difference"
        ]
    return []


def packet_merge_problems(
    checkout: Path,
    version: str,
    packet: tuple[str, str],
    merge_sha: str,
    *,
    replaces: bool = False,
) -> tuple[list[str], list[str]]:
    """The packet must be exactly the bytes the decision's own merge introduced.

    Returns (refusals, problems). A packet the effective merge does not carry, byte for byte
    (added or changed after the merge), is not the packet the owner's decision took effect
    with: that is tampered history, a refusal, so it is never passed over as a predecessor
    and stops every later release. A packet already on main before that merge was
    introduced by another pull request: the decision's pull request is unrelated to it.
    With *replaces*, main carried another packet before it, which ``replacement_problems``
    accepted: only these same bytes would make the pull request unrelated.
    """
    path, text = packet
    parent = _run(
        [
            "git",
            "-C",
            str(checkout),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{merge_sha}^1",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if parent.returncode != 0:
        return [], [f"merge commit {merge_sha} has no parent in the checkout"]
    merged = _packet_texts(checkout, version, merge_sha)
    before = _packet_texts(checkout, version, parent.stdout.strip())
    if (path, text) not in merged:
        return [
            (
                f"{path} is not the packet the effective merge {merge_sha} carries: a "
                "packet added or changed after the merge cannot admit the release"
            )
        ], []
    if any(name == path and (not replaces or old == text) for name, old in before):
        return [], [
            (
                f"merge commit {merge_sha} did not introduce the packet: {path} was on "
                "main before it, so the decision's pull request is unrelated to it"
            )
        ]
    return [], []


def _resolves(checkout: Path, rev: str) -> bool:
    return (
        _run(
            [
                "git",
                "-C",
                str(checkout),
                "rev-parse",
                "--verify",
                "--quiet",
                f"{rev}^{{commit}}",
            ],
            capture_output=True,
            check=False,
        ).returncode
        == 0
    )


def _is_ancestor(checkout: Path, commit: str, rev: str) -> bool:
    """Whether *commit* is an ancestor of *rev*; an error (missing objects) is unresolved."""
    done = _run(
        ["git", "-C", str(checkout), "merge-base", "--is-ancestor", commit, rev],
        capture_output=True,
        check=False,
    )
    if done.returncode in (0, 1):
        return done.returncode == 0
    raise EvidenceUnavailable(
        GIT_OBJECTS_UNREADABLE,
        f"ancestry of {commit[:12]} on {rev} unreadable: "
        f"{done.stderr.decode(errors='replace').strip()[-300:]}",
    )


def landed_packet_commits(checkout: Path, version: str, ref: str | None) -> list[str]:
    """The commits that put, changed or removed a decision packet of *version*, newest first.

    Read from the git history of the release's packet paths on *ref*'s first-parent line,
    under every name a packet may be given, never from a packet's content (its
    ``authority_ref`` can be rewritten too). Only commits already on main (``MAIN_REF``)
    count once there is more than one: a packet amended on an unmerged branch before its
    merge has not landed. Where ``MAIN_REF`` does not resolve, every commit counts (fail
    closed). With *ref* None the packet is the working copy's and its history is HEAD's.
    """
    rev = ref or "HEAD"
    done = _run(
        [
            "git",
            "-C",
            str(checkout),
            "log",
            "--first-parent",
            "--format=%H",
            rev,
            "--",
            f":(glob){RELEASES}/{version}/admission-decision*.json",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        if ref is None:
            return []  # not a git checkout: the working copy has no history to judge
        raise RuntimeInputError(f"history of {version}'s packet at {rev} unreadable")
    commits = done.stdout.split()
    if len(commits) > 1 and _resolves(checkout, MAIN_REF):
        commits = [c for c in commits if _is_ancestor(checkout, c, MAIN_REF)]
    return commits


def never_took_effect(
    checkout: Path, version: str, packet: tuple[str, str], github: GitHub
) -> bool:
    """Whether *packet* is proven never to have been a decision in effect.

    Exactly one case: the owner's record it names was written on a pull request that had
    already merged, and that merge does not carry the packet. A record is written once and
    a merge happens once, so no later event can make such a packet effective. A packet that
    ever admitted a release cannot meet this: its record precedes the merge that carries it.
    Anything else, a missing record or time included, is not this case.

    For a packet that names a pull request the same fact is: that pull request has merged,
    and its merge brought no packet for this release at all.
    """
    try:
        document = json.loads(packet[1])
        comment_id = document["authority_ref"]["id"]
    except (ValueError, KeyError, TypeError):
        return False
    if isinstance(comment_id, bool) or not isinstance(comment_id, int):
        return False
    if by_pull_request(document):
        named = github.named_pull(comment_id) or {}
        merge = named.get("merge_commit_sha")
        return (
            named.get("merged") is True
            and isinstance(merge, str)
            and not _packet_texts(checkout, version, merge)
        )
    found = github.decision_records(comment_id)
    if found is None:
        return False
    record, pull = found
    created, merged_at = record.get("created_at"), pull.get("merged_at")
    sha = pull.get("merge_commit_sha")
    if (
        pull.get("merged") is not True
        or not isinstance(created, str)
        or not isinstance(merged_at, str)
        or not isinstance(sha, str)
        or _instant(created) <= _instant(merged_at)
    ):
        return False
    return packet not in _packet_texts(checkout, version, sha)


def replacement_problems(
    checkout: Path, version: str, commits: list[str], github: GitHub
) -> list[str]:
    """Why the packet *commits* landed may not be replaced; empty when it may, once.

    *commits* are those of ``landed_packet_commits`` before the replacement. A landed packet
    is immutable. The one exception is a packet that never took effect
    (``never_took_effect``): it decided nothing, and without a correction its release, and
    every later one, could never be decided. It is corrected in place, under the one packet
    name, by a decision that passes every check an ordinary one does.
    """
    landed = f"{version}'s decision packet was changed after it landed"
    if len(commits) != 1:
        return [
            f"{landed}: {len(commits)} commits on main's first-parent line change it "
            f"({', '.join(c[:12] for c in commits)}); a packet that never took effect is "
            "replaced once"
        ]
    packets = _packet_texts(checkout, version, commits[0])
    if len(packets) != 1 or not never_took_effect(
        checkout, version, packets[0], github
    ):
        return [
            f"{landed} in {commits[0][:12]}, and it is not a packet that never took "
            "effect; an admitted packet is immutable"
        ]
    return []


def decision_not_on_main(checkout: Path, version: str) -> str | None:
    """Why the packet being evaluated cannot be effective yet, or None.

    A decision takes effect only when its pull request merges and that merge puts the packet
    on main (``effectiveness_problems``, ``packet_merge_problems``). So when the checkout
    knows main (``MAIN_REF``) and main holds no packet for *version*, the packet under
    evaluation is a decision that has not merged: pending, never admitted. That is read
    from git alone. It can only ever say "not yet": a checkout whose main is stale reports a
    merged decision as pending until it fetches, never the reverse. A checkout that does not
    know main (no ``MAIN_REF``) is not judged here.

    Consulted only when the GitHub evidence could not be read. Evidence that can be read
    decides the release, whatever this checkout's main holds.
    """
    if not _resolves(checkout, MAIN_REF):
        return None
    if _packet_texts(checkout, version, MAIN_REF):
        return None
    return (
        f"{version}: its decision packet is not on {MAIN_REF}: "
        "the pull request holding the decision is not merged"
    )


def decision_order_problems(
    packet: dict[str, Any], number: int, github: GitHub
) -> list[str]:
    """The owner's record precedes the decision's merge and was not edited after it.

    A pull request's merge is itself the decision, so it has no record to order.
    """
    if by_pull_request(packet):
        return []
    found = github.comment(packet["authority_ref"]["id"])
    record = found[1] if found is not None else {}
    merged_at = (github.pull(number) or {}).get("merged_at")
    created_at = record.get("created_at")
    where = f"pull request #{number}"
    if not isinstance(merged_at, str) or not isinstance(created_at, str):
        return [
            (
                f"the owner decision and the merge of {where} cannot be ordered: "
                "a timestamp is missing"
            )
        ]
    merged = _instant(merged_at)
    if _instant(created_at) > merged:
        return [
            f"the owner decision was recorded after its merge ({where}): retrospective"
        ]
    updated_at = record.get("updated_at")
    if isinstance(updated_at, str) and _instant(updated_at) > merged:
        return [
            f"the owner decision was edited after its merge ({where}): retrospective"
        ]
    return []


# --------------------------------------------------------------------------- pull requests


def delegation_problems(checkout: Path, base: str) -> list[str]:
    """Why *base* does not carry the owner's standing decision; empty when it does.

    The record is read at one exact path and must be one the owner made (``DELEGATIONS``),
    whole: a value added, removed or changed is another record. Only each decision's
    ``DELEGATION_POINTERS`` are left out of the digest, and every one must still be there.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this

    where = f"{DELEGATION} at {base[:12]}"
    try:
        raw = cac.Tree(checkout, base).read(DELEGATION)
    except cac.InputError as exc:
        raise EvidenceUnavailable(GIT_OBJECTS_UNREADABLE, f"{where}: {exc}") from exc
    if raw is None:
        return [f"{where} does not exist: the owner delegates no admission there"]
    try:
        record = cac.parse_yaml_mapping(raw, DELEGATION)
        pointers = [d.pop(k) for d in record["decisions"] for k in DELEGATION_POINTERS]
        known = all(isinstance(p, str) and p.strip() for p in pointers)
        known = known and cac.digest(record) in DELEGATIONS
    except (cac.InputError, LookupError, TypeError, ValueError, AttributeError):
        known = False
    return [] if known else [f"{where} is not a record the owner made"]


def gate_changes(checkout: Path, base: str, landed: str) -> list[str]:
    """The ``GATE_PATHS`` files that differ between *base* and *landed*."""
    done = _run(
        ["git", "-C", str(checkout), "diff", "--name-only", "--no-renames", "-z"]
        + [base, landed, "--", *GATE_PATHS],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        raise EvidenceUnavailable(
            GIT_OBJECTS_UNREADABLE,
            f"the change {base[:12]}..{landed[:12]} is unreadable: "
            f"{done.stderr.strip()[-300:]}",
        )
    return [name for name in done.stdout.split("\0") if name]


def standing_problems(
    checkout: Path, base: str, landed: str
) -> tuple[list[str], list[str]]:
    """``(refusals, problems)`` of a pull_request packet that lands as *base*..*landed*.

    What git alone decides, before the merge and after it: the owner's standing decision is
    in the revision the packet lands on, and the packet comes with no change to what judges
    it.
    """
    changed = gate_changes(checkout, base, landed)
    refusals = [
        f"the change that brings the packet also changes {name}: a change to what judges "
        "a decision lands without one"
        for name in changed
    ]
    return refusals, delegation_problems(checkout, base)


def excluded_problems(changes: tuple[str, ...] | None) -> list[str]:
    """Why a subject with these ``authority_changes`` still needs the owner's own record."""
    if changes is None:
        return [
            "whether the subject changes who holds authority is not established: it needs "
            "the owner's own ADMIT-SUBJECT comment"
        ]
    return [
        f"the subject changes {name}: who holds authority changes only by the owner's own "
        "ADMIT-SUBJECT comment"
        for name in changes
    ]


@dataclass(frozen=True)
class Landed:
    """What the merge that landed a pull_request packet decides."""

    merge: str | None
    failure: str | None = None
    refusals: list[str] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)


def landed_decision(
    checkout: Path,
    version: str,
    text: tuple[str, str],
    packet: dict[str, Any],
    tree: str,
    landed: list[str],
    github: GitHub,
) -> Landed:
    """The decision a pull_request packet records, read from the merge that landed it.

    Everything starts from that merge (the newest of ``landed_packet_commits``): which pull
    request the queue merged there, what it was merged onto, and what it carried. The number
    in the packet is only compared with the first.
    """
    merge = landed[0] if landed else None
    if merge is None or not github.on_main(merge):
        return Landed(None, UNMERGED, [], ["the change that brings it has not merged"])
    base = _commit_of(checkout, f"{merge}^1")
    if base is None:
        return Landed(
            merge,
            SUBJECT_MISMATCH,
            [],
            [f"merge commit {merge} has no parent in the checkout"],
        )
    replaces = len(landed) > 1
    refusals, problems = standing_problems(checkout, base, merge)
    failure = DELEGATION_ABSENT if problems else None
    changed, unrelated = packet_merge_problems(
        checkout, version, text, merge, replaces=replaces
    )
    refusals += changed
    named = packet["authority_ref"]["id"]
    number = github.landing_pull(merge)
    if number is None:
        problems.append(
            f"no required merge_group run built {merge}, which landed the packet: only a "
            "merge through the merge queue decides"
        )
        failure = failure or UNMERGED
    elif number != named:
        refusals.append(
            f"the packet names pull request #{named}, and #{number} landed it: the "
            "merge that lands a packet is the only one it can name"
        )
    else:
        pull = github.pull(number) or {}
        if pull.get("merged") is not True or pull.get("merge_commit_sha") != merge:
            problems.append(f"pull request #{number} did not merge as {merge}")
            failure = failure or UNMERGED
    unrelated += binding_problems(
        checkout,
        tree,
        merge,
        version=version,
        commit=packet["candidate_ref"]["commit"],
    )
    if unrelated:
        failure = failure or SUBJECT_MISMATCH
    if refusals:
        failure = ADMISSION_REFUSED
        try:
            if not replaces and never_took_effect(checkout, version, text, github):
                failure = INEFFECTIVE_DECISION
                refusals.append(
                    f"pull request #{named} had merged without a packet: this one never "
                    "took effect, and it may be replaced once"
                )
        except EvidenceUnavailable:
            pass  # not proven, so it is not that case; the packet is refused either way
    return Landed(merge, failure, refusals, problems + unrelated)


def _settled_by_git(
    checkout: Path, landed: list[str], main_ref: str
) -> tuple[str, list[str], str] | None:
    """The verdict git alone gives a pull_request packet *main_ref* carries, or None.

    Only ever a refusal: ``standing_problems`` of the merge that landed it.
    """
    if not landed or not _resolves(checkout, main_ref):
        return None
    base = _commit_of(checkout, f"{landed[0]}^1")
    if base is None or not _is_ancestor(checkout, landed[0], main_ref):
        return None
    refusals, problems = standing_problems(checkout, base, landed[0])
    if refusals:
        return REFUSED, refusals + problems, ADMISSION_REFUSED
    return (NOT_ADMITTED, problems, DELEGATION_ABSENT) if problems else None


# --------------------------------------------------------------------------- evaluation


def _public_verdict(verdict: Verdict) -> Verdict:
    """A caller-owned copy, so a cached verdict cannot be mutated through a return value."""
    authority = verdict.authority_ref
    if isinstance(authority, dict):
        authority = dict(authority)
    elif isinstance(authority, list):
        authority = list(authority)
    return replace(verdict, reasons=list(verdict.reasons), authority_ref=authority)


def _evidence_fingerprint(github: GitHub) -> tuple[Any, ...]:
    """Bind the memo to the current recorded evidence, so an edited record is not reused."""
    pulls = getattr(github, "pulls", None)
    if isinstance(pulls, dict):
        commits = getattr(github, "main_commits", set()) or set()
        return (
            "recorded",
            repr(pulls),
            repr(getattr(github, "reviews", None)),
            repr(getattr(github, "comments", None)),
            repr(getattr(github, "permissions", None)),
            repr(sorted(commits)),
        )
    return ("reader",)


# Releases whose evaluation is pending, not decided: a successor measured past one of them
# waits for it (F09) instead of being judged against an older predecessor.
PENDING_FAILURES = frozenset(
    {
        MISSING_PACKET,
        UNMERGED,
        OWNER_APPROVAL_ABSENT,
        DEPENDENCY_HOLD,
        INEFFECTIVE_DECISION,
    }
)


def _commit_of(checkout: Path, rev: str) -> str | None:
    done = _run(
        [
            "git",
            "-C",
            str(checkout),
            "rev-parse",
            "--verify",
            "--quiet",
            f"{rev}^{{commit}}",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    sha = done.stdout.strip()
    return sha if done.returncode == 0 and _SHA.match(sha) else None


def evaluate_release(
    checkout: Path,
    version: str,
    *,
    github: GitHub | None,
    main_ref: str | None = None,
    ref: str | None = None,
) -> Verdict:
    """One release's verdict (see ``_memoized_release``).

    A top-level call is one invocation: its committed reads, legacy evidence and pin bytes
    are reused inside it and dropped when it returns. A predecessor walk joins the
    invocation already open, so an independent evaluation never sees another's reads.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this

    with cac.reuse_scope():
        return _memoized_release(
            checkout, version, github=github, main_ref=main_ref, ref=ref
        )


def _memoized_release(
    checkout: Path,
    version: str,
    *,
    github: GitHub | None,
    main_ref: str | None,
    ref: str | None,
) -> Verdict:
    """One release's verdict, evaluated once per GitHub reader for the same revisions (F04).

    The memo lives on the reader, so it is scoped to one invocation and to one set of
    GitHub records: the same release at the same resolved ``main_ref`` and ``ref`` commits is
    not re-evaluated by a second entry point or a second recursive predecessor walk. With no
    reader (no token) the evidence is what those commits hold, so the memo lives in the open
    invocation's reuse scope; without it every release re-evaluated all of its predecessors
    and the work grew with the square of the release count. A working-copy read (``ref``
    None) is never reused.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this

    store = cac.current_reuse()
    settled = store.table("settled") if store is not None else {}
    if settled and ref is not None:
        at = [_commit_of(Path(checkout), r) for r in (main_ref or MAIN_REF, ref)]
        taken = settled.get((str(Path(checkout).resolve()), version, *at))
        if taken is not None:
            STATS["settled"] += 1
            return _public_verdict(taken)
    STATS["evaluations"] += 1
    # F06: a replay or recording reader serves one release; the memo and every other release
    # go through the reader the entry point gave.
    github = getattr(github, "_l9_live", github)
    memo: dict[tuple[Any, ...], Verdict] | None = None
    key: tuple[Any, ...] | None = None
    if ref is not None:
        if github is None:
            memo = store.table("offline_verdicts") if store is not None else None
        else:
            try:
                memo = github.__dict__.setdefault("_l9_verdicts", {})
            except AttributeError:
                memo = None
        if memo is not None:
            try:
                key = (
                    str(Path(checkout).resolve()),
                    version,
                    _commit_of(Path(checkout), main_ref or MAIN_REF),
                    _commit_of(Path(checkout), ref),
                    MAIN_REF,
                    _evidence_fingerprint(github) if github is not None else (),
                )
            except EvidenceUnavailable:
                key = None
            if key is not None and all(key[2:4]):
                if key in memo:
                    STATS["reused"] += 1
                    return _public_verdict(memo[key])
            else:
                key = None
    progress(f"{version}: evaluating at {ref or 'the working copy'}")
    try:
        reader = release_reader(checkout, version, github, ref)
    except EvidenceUnavailable as exc:
        verdict = Verdict(
            UNRESOLVED, [f"admission evidence: {exc}"], False, None, failure=exc.failure
        )
    else:
        verdict = _evaluate_release(
            checkout, version, github=reader, main_ref=main_ref, ref=ref
        )
    progress(
        f"{version}: {verdict.status}"
        + (f" ({verdict.failure})" if verdict.failure else "")
    )
    if (
        memo is not None
        and key is not None
        and verdict.status in {ADMITTED, NOT_ADMITTED}
    ):
        memo[key] = verdict
    return _public_verdict(verdict)


def settle(checkout: Path, version: str, ref: str) -> None:
    """Take *version* as ADMITTED at *ref* for the open invocation, without replaying it.

    For a caller that has proven the release's packet and evidence are bytes main already
    carried (``verify_released.settled``). The verdict binds what those bytes state: the
    approved subject and the admission merge. Every other caller evaluates.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this

    store, commit = cac.current_reuse(), _commit_of(checkout, ref)
    envelope = evidence_envelope(checkout, version, ref)
    packets = _packet_texts(checkout, version, ref)
    if store is None or commit is None or envelope is None or len(packets) != 1:
        raise RuntimeInputError(f"{version} at {ref} cannot be taken as settled")
    packet = json.loads(packets[0][1])
    subject = packet["candidate_ref"]["commit"]
    tree = semantics_tree(checkout, subject)
    if tree is None:
        raise RuntimeInputError(
            f"{version}: its approved subject is not in the checkout"
        )
    key = (str(Path(checkout).resolve()), version, commit, commit)
    store.table("settled")[key] = Verdict(
        ADMITTED,
        [],
        False,
        None,
        packet=packets[0][0],
        subject_commit=subject,
        approved_tree=tree,
        authority_ref=packet["authority_ref"],
        merge_commit=envelope["merge_commit_sha"],
        subject_digest=packet["candidate_digest"],
    )


def release_reader(
    checkout: Path, version: str, github: GitHub | None, ref: str | None
) -> GitHub | None:
    """The reader one release is verified through (F06).

    A successor whose v2 admission evidence is in the tree at *ref* is verified offline from
    it; any other release uses *github*, the entry point's reader. A capture records only its
    target release. Each returned reader carries ``_l9_live``, the entry point's reader, so
    every other release, and the verdict memo, stay on it.
    """
    if not is_successor(version):
        return github
    if isinstance(github, RecordingGitHub):
        if github.target == version:
            return github
        github.plain.__dict__["_l9_live"] = github
        return github.plain
    envelope = evidence_envelope(Path(checkout), version, ref)
    if envelope is None:
        return github
    reader = EnvelopeGitHub(envelope, checkout=Path(checkout))
    reader.__dict__["_l9_live"] = github
    return reader


def _evaluate_release(
    checkout: Path,
    version: str,
    *,
    github: GitHub | None,
    main_ref: str | None = None,
    ref: str | None = None,
) -> Verdict:
    """Evaluate one release. History goes to the pinned legacy reader; successors to packets.

    *main_ref* names main's history for the legacy reader, as its own CLI does (default
    ``MAIN_REF``). A feature-branch head is not main: walking first parents from one that merged
    main reads that merge as an edit to the release record. *ref*, when given, is the git
    revision the successor's packet is read at (the skill's entry points pass main's);
    otherwise it is read from the working copy.

    A successor is verified by the machinery of the predecessor ``admitted_predecessor``
    resolves ADMITTED on *main_ref* (its ``verifier_base``), resolved once and used for both
    the packet fields and the complete subject.
    """
    checkout = Path(checkout)
    if _key(version) <= _key(CUTOVER_VERSION):
        try:
            evidence = legacy_evidence(
                checkout, version, reader="pinned", main_ref=main_ref or MAIN_REF
            )
        except EvidenceUnavailable as exc:
            return Verdict(
                UNRESOLVED, [f"legacy reader: {exc}"], True, None, failure=exc.failure
            )
        proof = json.loads(evidence)
        status = ADMITTED if proof.get("status") == "pass" else NOT_ADMITTED
        return Verdict(
            status,
            list(proof.get("gaps") or []),
            True,
            version,
            evidence_bytes=evidence,
            failure=None if status == ADMITTED else ADMISSION_REFUSED,
        )
    bound: dict[str, Any] = {}
    verifier: str | None = None

    def verdict(status: str, reasons: list[str], failure: str | None = None) -> Verdict:
        return Verdict(status, reasons, False, verifier, failure=failure, **bound)

    def unreadable(prefix: str, exc: Exception) -> Verdict:
        # Evidence that could not be read is unresolved; evidence read and malformed refuses.
        if isinstance(exc, EvidenceUnavailable):
            return verdict(UNRESOLVED, [f"{prefix}: {exc}"], exc.failure)
        return verdict(REFUSED, [f"{prefix}: {exc}"], EVIDENCE_MALFORMED)

    try:
        packets = _packet_texts(checkout, version, ref)
    except RuntimeInputError as exc:
        return unreadable("packet unreadable", exc)
    if not packets:
        return verdict(
            NOT_ADMITTED,
            [f"{version} carries no AdmissionDecisionPacket"],
            MISSING_PACKET,
        )
    if len(packets) > 1:
        return verdict(
            REFUSED,
            [f"{version} carries {len(packets)} decision packets"],
            ADMISSION_REFUSED,
        )
    if not packets[0][0].endswith(f"/{PACKET_NAME}"):
        return verdict(
            REFUSED,
            [f"{packets[0][0]} is not named {PACKET_NAME}: a packet has one name"],
            ADMISSION_REFUSED,
        )
    # Whether the packet replaces one that never took effect is read from GitHub. While that
    # cannot be read the release is unresolved: never admitted, and never passed over.
    unread: Verdict | None = None
    try:
        landed = landed_packet_commits(checkout, version, ref)
    except RuntimeInputError as exc:
        return unreadable("packet unreadable", exc)
    replaces = len(landed) > 1
    if replaces and github is None:
        unread = verdict(
            UNRESOLVED,
            ["no GitHub reader: the packet this one replaced cannot be judged"],
            EVIDENCE_UNAVAILABLE,
        )
    elif replaces:
        try:
            tampered = replacement_problems(checkout, version, landed[1:], github)
        except EvidenceUnavailable as exc:
            unread = unreadable("the replaced packet cannot be judged", exc)
        except (RuntimeInputError, ValueError) as exc:
            return unreadable("the replaced packet cannot be judged", exc)
        else:
            if tampered:
                return verdict(REFUSED, tampered, ADMISSION_REFUSED)
    progress(f"{version}: resolving the admitted predecessor")
    try:
        predecessor = admitted_predecessor(
            checkout, version, github=github, main_ref=main_ref or MAIN_REF
        )
    except EvidenceUnavailable as exc:
        return verdict(
            UNRESOLVED, [f"admitted predecessor unresolved: {exc}"], DEPENDENCY_HOLD
        )
    except RuntimeInputError as exc:
        return verdict(
            REFUSED, [f"admitted predecessor unresolved: {exc}"], ADMISSION_REFUSED
        )
    verifier = predecessor[0]
    try:
        held = pending_between(
            checkout,
            predecessor[0],
            version,
            github=github,
            main_ref=main_ref or MAIN_REF,
        )
    except RuntimeInputError as exc:
        return unreadable("an intermediate release is unreadable", exc)
    if held:
        return verdict(
            UNRESOLVED,
            [
                f"{version} waits for {name} ({failure}): it is between the admitted "
                f"predecessor {predecessor[0]} and {version} and is not yet decided"
                for name, failure in held
            ],
            DEPENDENCY_HOLD,
        )
    try:
        packet = json.loads(packets[0][1])
        problems = packet_problems(
            packet, packet_fields(checkout, predecessor[1]), version
        )
    except (OSError, ValueError, RuntimeInputError) as exc:
        return unreadable("packet unreadable", exc)
    if problems:
        return verdict(REFUSED, problems, EVIDENCE_MALFORMED)
    commit = packet["candidate_ref"]["commit"]
    try:
        tree = semantics_tree(checkout, commit)
    except EvidenceUnavailable as exc:
        return unreadable("approved subject unreadable", exc)
    if tree is None:
        # A complete checkout without the commit means the packet names the wrong subject
        # (T2): not admitted. Only a shallow checkout can be missing the objects: that is
        # unresolved evidence, never a refusal of the owner's decision (F07).
        shallow = _run(
            ["git", "-C", str(checkout), "rev-parse", "--is-shallow-repository"],
            capture_output=True,
            text=True,
            check=False,
        ).stdout.strip()
        reason = (
            f"candidate_ref.commit {commit} has no semantics/ tree in the "
            "checkout: the approved subject cannot be bound"
        )
        if shallow == "true":
            return verdict(
                UNRESOLVED, [reason + " (shallow checkout)"], GIT_OBJECTS_UNREADABLE
            )
        return unread or verdict(NOT_ADMITTED, [reason], SUBJECT_MISMATCH)
    bound.update(
        packet=packets[0][0],
        subject_commit=commit,
        approved_tree=tree,
        authority_ref=packet["authority_ref"],
    )

    def unmerged_or(unresolved: Verdict) -> Verdict:
        # The owner record and the merge could not be read (Core's run has no GitHub token).
        # One thing is still known from git alone: a packet main does not carry cannot have
        # taken effect. That is the decision's own pull request before it merges: pending,
        # never unresolved. A packet main does carry stays unresolved until it can be read.
        try:
            waiting = decision_not_on_main(checkout, version)
        except RuntimeInputError:
            return unresolved
        if waiting is None:
            return evidence_pending_or(unresolved)
        return verdict(NOT_ADMITTED, [waiting, *unresolved.reasons], UNMERGED)

    def evidence_pending_or(unresolved: Verdict) -> Verdict:
        # Main carries the packet, the records could not be read, and the tree holds no
        # recorded evidence for this release: its evidence has not been delivered yet. Typed,
        # so a consumer can tell this gap from any other unreadable evidence. Still UNRESOLVED.
        if unresolved.failure != EVIDENCE_UNAVAILABLE:
            return unresolved
        try:
            # "Main carries it" is read from git, never assumed: a checkout that does not
            # know main proves nothing about where the packet is.
            carried = main_ref or MAIN_REF
            if not _resolves(checkout, carried) or not _packet_texts(
                checkout, version, carried
            ):
                return unresolved
            if evidence_envelope(checkout, version, ref) is not None:
                return unresolved
        except RuntimeInputError:
            return unresolved
        return verdict(
            UNRESOLVED,
            [
                (
                    f"{version}: main carries the decision packet and its admission "
                    f"evidence is not in the tree ({EVIDENCE_DIR}/{version}.json) and "
                    "could not be read live: evidence delivery is pending"
                ),
                *unresolved.reasons,
            ],
            EVIDENCE_PENDING,
        )

    if unread is not None:
        return unmerged_or(replace(unread, **bound))
    pulled = by_pull_request(packet)
    if github is None and pulled:
        # Git alone settles some packets main carries: without this, one that can never be
        # admitted would be unresolved for ever for a reader with no token.
        try:
            settled = _settled_by_git(checkout, landed, main_ref or MAIN_REF)
        except RuntimeInputError as exc:
            return unreadable("the landed change is unreadable", exc)
        if settled is not None:
            return verdict(*settled)
    if github is None:
        return unmerged_or(
            verdict(
                UNRESOLVED,
                ["no GitHub reader: the owner record cannot be read"],
                EVIDENCE_UNAVAILABLE,
            )
        )
    if isinstance(github, EnvelopeGitHub):
        try:
            github.bind(packet["authority_ref"])
        except EvidenceUnavailable as exc:
            return unreadable("admission evidence unreadable", exc)
    if pulled:
        progress(f"{version}: reading the merge that landed the packet")
        try:
            decided = landed_decision(
                checkout, version, packets[0], packet, tree, landed, github
            )
        except RuntimeInputError as exc:
            failed = unreadable("admission evidence unreadable", exc)
            return unmerged_or(failed) if failed.status == UNRESOLVED else failed
        if decided.merge is not None:
            bound["merge_commit"] = decided.merge
        if decided.refusals:
            return verdict(
                REFUSED, decided.refusals + decided.problems, decided.failure
            )
        if decided.problems:
            return verdict(NOT_ADMITTED, decided.problems, decided.failure)
    else:
        # Every GitHub and git read of the owner record, the merge and its binding is inside
        # one typed boundary: evidence that cannot be read is UNRESOLVED, evidence that is read
        # and malformed is REFUSED, never an exception (F07).
        refusals: list[str] = []
        ineffective = False
        failure: str | None = None
        progress(f"{version}: reading the owner record and the admission merge")
        try:
            problems, number = authority_problems(packet, github, tree)
            if problems or number is None:
                failure = OWNER_APPROVAL_ABSENT
            if number is not None:
                merge_problems, merge_sha = effectiveness_problems(number, github)
                problems += merge_problems
                if merge_problems and failure is None:
                    failure = UNMERGED
                order = decision_order_problems(packet, number, github)
                problems += order
                if order and failure is None:
                    failure = OWNER_APPROVAL_ABSENT
                if merge_sha is not None:
                    bound_problems = binding_problems(
                        checkout, tree, merge_sha, version=version, commit=commit
                    )
                    problems += bound_problems
                    if bound_problems and failure is None:
                        failure = SUBJECT_MISMATCH
                    # One chain (F03): the packet admitted is exactly the bytes the decision's
                    # own merge introduced, not what the requested revision holds. A packet
                    # re-written after that merge is tampered history: REFUSED, never skipped.
                    refusals, unrelated = packet_merge_problems(
                        checkout, version, packets[0], merge_sha, replaces=replaces
                    )
                    ineffective = (
                        bool(refusals)
                        and not replaces
                        and never_took_effect(checkout, version, packets[0], github)
                    )
                    problems += unrelated
                    if unrelated and failure is None:
                        failure = SUBJECT_MISMATCH
                    bound["merge_commit"] = merge_sha
        except RuntimeInputError as exc:
            failed = unreadable("admission evidence unreadable", exc)
            return unmerged_or(failed) if failed.status == UNRESOLVED else failed
        if ineffective:
            return verdict(
                NOT_ADMITTED,
                [
                    f"{version}'s packet never took effect: its owner record was written on "
                    "a pull request that had already merged. It may be replaced once",
                    *refusals,
                    *problems,
                ],
                INEFFECTIVE_DECISION,
            )
        if refusals:
            return verdict(REFUSED, refusals + problems, ADMISSION_REFUSED)
        if problems:
            return verdict(NOT_ADMITTED, problems, failure or OWNER_APPROVAL_ABSENT)
    if packet["decision"] != "admit":
        return verdict(
            NOT_ADMITTED,
            [f"the {'' if pulled else 'owner '}decision is {packet['decision']!r}"],
            ADMISSION_REFUSED,
        )
    progress(f"{version}: deriving the complete subject from {predecessor[0]}")
    subject = derive_subject(
        checkout,
        version,
        commit,
        github=github,
        main_ref=main_ref,
        predecessor=predecessor,
    )
    bound.update(predecessor=subject.predecessor, subject_digest=subject.digest)
    if subject.refusal is not None:
        return verdict(REFUSED, [subject.refusal], ADMISSION_REFUSED)
    if subject.digest != packet["candidate_digest"]:
        return verdict(
            NOT_ADMITTED,
            [
                (
                    f"candidate_digest {packet['candidate_digest']} is not the complete "
                    f"admission subject {subject.digest} derived from the admitted "
                    f"predecessor {subject.predecessor}: a partial subject cannot admit "
                    "the release"
                )
            ],
            SUBJECT_MISMATCH,
        )
    if pulled and (excluded := excluded_problems(subject.authority_changes)):
        return verdict(REFUSED, excluded, ADMISSION_REFUSED)
    return verdict(ADMITTED, [])


# --------------------------------------------------------------------------- subject


@dataclass(frozen=True)
class Subject:
    """The complete admission subject the runtime derives for a successor."""

    predecessor: str | None
    digest: str | None
    refusal: str | None = None
    # The changes of who holds authority (``authority_changes``); None when not established.
    authority_changes: tuple[str, ...] | None = None


# Whose change changes who holds authority: the ids of contracts and of invariants.
_AUTHORITY_MODEL = re.compile(r"^authority_model.*\.yaml$")
_AUTHORITY_CONTRACT = re.compile(
    r"^l9\.contract/[^@]*(authority|admission|promotion|release|semantic-ownership)"
)
_AUTHORITY_INVARIANT = re.compile(r"^L9-(AUTH|ADMISSION|MONOTONIC)-|^L9-REVISION-001$")


def _authority_records(tree: Any) -> dict[str, list[Any]]:
    """Every record of *tree* that says who holds authority, by the name a reader knows it by."""
    found: dict[str, list[Any]] = {}
    for name in tree.listdir("semantics"):
        if _AUTHORITY_MODEL.match(name):
            found[f"semantics/{name}"] = [tree.read(f"semantics/{name}")]
    for ledger, key, ids in (
        ("semantics/contracts.yaml", "contracts", _AUTHORITY_CONTRACT),
        ("semantics/invariants.yaml", "invariants", _AUTHORITY_INVARIANT),
    ):
        for record in tree.yaml_or_empty(ledger).get(key) or []:
            if ids.match(str(record["id"])):
                found.setdefault(f"{record['id']} in {ledger}", []).append(record)
    packets = tree.yaml_or_empty(PACKET_CATALOG).get("packets") or {}
    if "admission_decision" in packets:
        name = f"packets.admission_decision in {PACKET_CATALOG}"
        found[name] = [packets["admission_decision"]]
    return found


def authority_changes(before: Any, candidate: Any) -> tuple[str, ...]:
    """What between two trees changes who holds authority, read from the trees themselves.

    A record added, changed or removed counts, in any version. The owner's standing decision
    is not among them: it is no part of a release's subject, and a packet never lands beside a
    change to it (``GATE_PATHS``).
    """
    old, new = _authority_records(before), _authority_records(candidate)
    return tuple(
        name for name in sorted({*old, *new}) if old.get(name) != new.get(name)
    )


def _versions_at(repo: Path, ref: str) -> list[str]:
    """Release versions recorded at *ref*, oldest first."""
    done = _run(
        ["git", "-C", str(repo), "ls-tree", "--name-only", f"{ref}:{RELEASES}"],
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeInputError(f"no release records at {ref}")
    return sorted((n for n in done.stdout.split() if _VERSION.match(n)), key=_key)


def admitted_predecessor(
    checkout: Path,
    version: str,
    *,
    github: GitHub | None,
    main_ref: str,
) -> tuple[str, str, str]:
    """(release, admission commit, subject commit) of the predecessor this runtime verifies.

    The predecessor is the highest release below *version* in main's release history that
    this same runtime evaluates ADMITTED: the pinned legacy reader at or below the cutover,
    the release's own packet above it. Its commits come from that verification, never from
    the candidate's packet, the checkout's HEAD or the working tree. A release that is not
    admitted is not history and is passed over; one whose verification cannot complete
    (REFUSED, or a reader failure) leaves the predecessor unresolved.
    """
    for prior in reversed(
        [v for v in _versions_at(checkout, main_ref) if _key(v) < _key(version)]
    ):
        verdict = evaluate_release(
            checkout, prior, github=github, main_ref=main_ref, ref=main_ref
        )
        if verdict.status == REFUSED:
            raise RuntimeInputError(
                f"{prior} cannot be verified: {'; '.join(verdict.reasons)}"
            )
        if verdict.status == UNRESOLVED:
            raise EvidenceUnavailable(
                verdict.failure or DEPENDENCY_HOLD,
                f"{prior} is unresolved: {'; '.join(verdict.reasons)}",
            )
        if verdict.status != ADMITTED:
            continue
        if verdict.legacy_reader_consulted:
            proof = json.loads(verdict.evidence_bytes)
            commit, subject = proof.get("admission_commit"), proof.get("subject_commit")
        else:
            commit, subject = verdict.merge_commit, verdict.subject_commit
        if not commit or not subject:
            raise RuntimeInputError(
                f"{prior} is admitted but its admission or subject commit is not bound"
            )
        return prior, commit, subject
    raise RuntimeInputError(f"no release below {version} is admitted on {main_ref}")


def pending_between(
    checkout: Path, base: str, version: str, *, github: GitHub | None, main_ref: str
) -> list[tuple[str, str]]:
    """Releases strictly between *base* and *version* on *main_ref* that are still pending.

    A successor is approved against the release directly below it. While that release is
    only pending (no packet yet, an unmerged decision, no owner record), the successor
    holds: it is neither judged against an older predecessor nor re-checked (F09). A
    release that was decided and not admitted (a reject) is passed over, as before.
    Evaluations are the memoized ones ``admitted_predecessor`` just made.
    """
    if not _VERSION.match(str(base)):
        return []  # a verifier that is not a release (a pinned fixture) bounds nothing
    held = []
    for prior in _versions_at(checkout, main_ref):
        if not (_key(base) < _key(prior) < _key(version)):
            continue
        verdict = evaluate_release(
            checkout, prior, github=github, main_ref=main_ref, ref=main_ref
        )
        if verdict.status != ADMITTED and verdict.failure in PENDING_FAILURES:
            held.append((prior, str(verdict.failure)))
    return held


def admitted_head(
    checkout: Path,
    *,
    github: GitHub | None,
    main_ref: str | None = None,
    strict: bool = False,
) -> dict[str, Any]:
    """The admitted release consumers may bind to on *main_ref*, and what waits above it.

    Three states are kept apart: an admission is *effective* once its decision packet is on
    main; it is *evidence-ready* once this runtime verifies it ADMITTED (live, or offline from
    its recorded evidence); a consumer *activates* it only then. The result names the newest
    evidence-ready release as ``release`` with its admission ``commit`` and approved
    ``subject_commit``, and lists in ``activation_pending`` every newer release whose packet
    main carries while its evidence is pending delivery (``EVIDENCE_PENDING``). Those are
    never reported admitted, and the older release is never reported as the newest: the
    caller sees both. A newer release that is unresolved for any other reason, or any
    unresolved release with *strict*, raises ``EvidenceUnavailable``: nothing is passed over
    silently. A release that is decided and not admitted, or has no packet yet, is a
    candidate and is passed over, as every entry point does.
    """
    main = main_ref or MAIN_REF
    pending: list[str] = []
    for version in reversed(_versions_at(Path(checkout), main)):
        verdict = evaluate_release(
            checkout, version, github=github, main_ref=main, ref=main
        )
        if verdict.status == UNRESOLVED:
            if verdict.failure == EVIDENCE_PENDING and not strict:
                pending.append(version)
                continue
            raise EvidenceUnavailable(
                verdict.failure or EVIDENCE_UNAVAILABLE,
                f"{version} is unresolved: {'; '.join(verdict.reasons)}",
            )
        if verdict.status != ADMITTED:
            continue
        if verdict.legacy_reader_consulted:
            proof = json.loads(verdict.evidence_bytes)
            commit, subject = proof.get("admission_commit"), proof.get("subject_commit")
        else:
            commit, subject = verdict.merge_commit, verdict.subject_commit
        if not commit or not subject:
            raise RuntimeInputError(
                f"{version} is admitted but its admission or subject commit is not bound"
            )
        return {
            "release": version,
            "commit": commit,
            "subject_commit": subject,
            "activation_pending": sorted(pending, key=_key),
        }
    raise RuntimeInputError(f"no release is admitted on {main}")


def derive_subject(
    checkout: Path,
    version: str,
    commit: str,
    *,
    github: GitHub | None,
    main_ref: str | None,
    predecessor: tuple[str, str, str] | None = None,
) -> Subject:
    """The complete admission subject of *commit*, measured from the admitted predecessor.

    Reuses the skill's own machinery, unchanged: the verifier's approved-subject tree
    (``verify_admission_evidence._SubjectTree``), ``discover_admission_subject.discover`` and
    ``subject_document`` for the subject, ``check_admission_closure.registration`` for its
    records and ``check_admission_closure.digest`` for the digest (the method behind
    v3.57.0's union ``sha256:6ffc2344…``). Any unresolved step is a refusal; nothing falls
    back, defaults or admits a subset. *predecessor*, when given, is the triple
    ``admitted_predecessor`` already resolved for this evaluation; it is never re-resolved.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this
    import discover_admission_subject as disc
    import verify_admission_evidence as vae

    checkout = Path(checkout)
    try:
        prior, admission, subject_commit = predecessor or admitted_predecessor(
            checkout,
            version,
            github=github,
            main_ref=main_ref or MAIN_REF,
        )
    except RuntimeInputError as exc:
        return Subject(None, None, f"admitted predecessor unresolved: {exc}")
    try:
        before = (
            cac.Tree(checkout, admission)
            if subject_commit == admission
            else vae._SubjectTree(checkout, admission, subject_commit)
        )
        candidate = cac.Tree(checkout, commit)
        found = disc.discover(checkout, before, candidate)
        if found["status"] != "pass":
            return Subject(
                prior,
                None,
                "admission subject discovery is incomplete: "
                + "; ".join(found["gaps"]),
            )
        document = disc.subject_document(found)
        subject = {k: list(document.get(k, [])) for k in (*cac.ITEM_KINDS, "revisions")}
        if not any(subject[k] for k in cac.ITEM_KINDS):
            return Subject(prior, None, f"nothing changed since {prior}: no subject")
        registered = cac.registration(candidate, subject)
        try:
            changes = authority_changes(before, candidate)
        except (cac.InputError, LookupError, TypeError, AttributeError):
            changes = None  # not established: the owner's own record is needed
    except cac.InputError as exc:
        return Subject(prior, None, f"admission subject unresolved: {exc}")
    if (
        registered["status"] != "pass"
        or registered["gaps"]
        or registered["unresolvable_declarations"]
    ):
        reasons = list(registered["gaps"]) + list(
            registered["unresolvable_declarations"]
        )
        return Subject(
            prior,
            None,
            "admission subject registration is incomplete: "
            + ("; ".join(map(str, reasons)) or registered["status"]),
        )
    return Subject(prior, cac.digest(registered["records"]), None, changes)


# --------------------------------------------------------------------------- legacy reader


def _pinned_bytes(repo: Path, path: str) -> bytes:
    """Digest-checked bytes of one pinned legacy-reader file, reused inside one invocation."""
    import check_admission_closure as cac  # local: check_admission_closure imports this

    store = cac.current_reuse()
    table = store.table("pinned_bytes") if store is not None else None
    key = (str(Path(repo).resolve()), LEGACY_READER_PIN["commit"], path)
    if table is not None and key in table:
        return table[key]
    done = _run(
        ["git", "-C", str(repo), "show", f"{LEGACY_READER_PIN['commit']}:{path}"],
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeInputError(f"legacy reader pin unreadable: {path}")
    if hashlib.sha256(done.stdout).hexdigest() != LEGACY_READER_PIN["files"][path]:
        raise RuntimeInputError(f"legacy reader file digest mismatch: {path}")
    if table is not None:
        table[key] = done.stdout
    return done.stdout


def admitted_versions_at_or_below_cutover(repo: Path) -> list[str]:
    return [v for v in _versions(Path(repo)) if _key(v) <= _key(CUTOVER_VERSION)]


def legacy_evidence(
    repo: Path, version: str, *, reader: str = "pinned", main_ref: str | None = None
) -> bytes:
    """The legacy reader's subject-independent admission evidence for *version*, as bytes.

    ``reader="pinned"`` runs the verifier exactly as pinned in ``LEGACY_READER_PIN``, extracted
    from git and digest-checked, never the working copy. ``main_ref`` is resolved to one commit
    first, and the reader runs at that commit, so the evidence is computed at exactly the
    revision that keys its reuse. Inside one invocation identical inputs reuse those bytes.
    """
    import check_admission_closure as cac  # local: check_admission_closure imports this

    if reader != "pinned":
        raise RuntimeInputError(f"unknown legacy reader {reader!r}")
    repo = Path(repo).resolve()
    main_name = main_ref or MAIN_REF
    with cac.reuse_scope() as store:
        main_commit = _commit_of(repo, main_name)
        if main_commit is None:
            # Unresolvable: run as before so the reader reports it; nothing is reused.
            return _legacy_evidence(repo, version, reader=reader, main_ref=main_name)
        table = store.table("legacy_evidence")
        key = (str(repo), version, reader, main_commit)
        if key not in table:
            table[key] = _legacy_evidence(
                repo, version, reader=reader, main_ref=main_commit
            )
        return table[key]


def _legacy_evidence(repo: Path, version: str, *, reader: str, main_ref: str) -> bytes:
    """Run the pinned legacy reader for one version."""
    with tempfile.TemporaryDirectory() as tmp:
        for path in LEGACY_READER_PIN["files"]:
            (Path(tmp) / Path(path).name).write_bytes(_pinned_bytes(repo, path))
        done = _run(
            [
                sys.executable,
                str(SKILL_SCRIPTS / "legacy_reader_driver.py"),
                tmp,
                str(repo),
                main_ref or MAIN_REF,
                version,
            ],
            capture_output=True,
            check=False,
        )
    if done.returncode != 0:
        raise RuntimeInputError(
            f"legacy reader failed for {version}: {done.stderr.decode()[-400:]}"
        )
    return done.stdout


# --------------------------------------------------------------------------- closure


def _shape_gaps(profile: Any, sources: Any) -> list[str]:
    """Structural refusals for the closure inputs, so malformed authority is a gap."""
    if not isinstance(profile, dict) or not isinstance(profile.get("sources"), dict):
        return ["profile is not a mapping with a mapping of sources"]
    if not isinstance(sources, list) or not all(isinstance(s, dict) for s in sources):
        return ["sources is not a list of mappings"]
    gaps = []
    for cls in ("contracts", "invariants"):
        entry = profile["sources"].get(cls)
        if not isinstance(entry, dict) or not isinstance(entry.get("selectors"), list):
            gaps.append(f"profile source {cls} declares no selector list")
    for source in sources:
        if source.get("class") in ("contracts", "invariants") and not isinstance(
            source.get("document"), dict
        ):
            gaps.append(f"the {source.get('class')} source document is not a mapping")
    return gaps


def _source_shape_gaps(
    profile: dict[str, Any], sources: Iterable[dict[str, Any]]
) -> tuple[list[str], dict[str, Any]]:
    gaps: list[str] = []
    by_class: dict[str, Any] = {}
    for source in sources:
        cls = source.get("class")
        if cls in by_class:
            gaps.append(f"two sources declare the {cls} class: closure is ambiguous")
        else:
            by_class[cls] = source.get("document")
    for cls in profile.get("sources") or {}:
        if cls not in by_class:
            gaps.append(f"no source declares the {cls} class")
    contracts = by_class.get("contracts")
    records = contracts.get("contracts") if isinstance(contracts, dict) else None
    for record in records if isinstance(records, list) else []:
        if isinstance(record, dict) and "source_invariants" not in record:
            gaps.append(f"contract {record.get('id')!r} declares no source_invariants")
    return gaps, by_class


def _mechanics(compiler_src: Path | None) -> Any:
    """The compiler's public seam at an exact, clean checkout."""
    if compiler_src is None:
        raise RuntimeInputError(
            "no compiler checkout: closure is computed by the compiler only"
        )
    src = (Path(compiler_src) / "src").resolve()
    if str(src) not in sys.path:
        sys.path.insert(0, str(src))
    return importlib.import_module("l9_semantic_compiler.mechanics")


def close_membership(
    profile: dict[str, Any],
    sources: list[dict[str, Any]],
    *,
    compiler_src: Path | None = None,
    mechanics: Callable[[Path | None], Any] = _mechanics,
) -> Closure:
    """The profile's membership closure. Never raises for malformed authority input."""
    gaps = _shape_gaps(profile, sources)
    if gaps:
        return Closure(UNRESOLVED, gaps)
    gaps, by_class = _source_shape_gaps(profile, sources)
    if gaps:
        return Closure(UNRESOLVED, gaps)
    selectors = profile["sources"]
    try:
        seam = mechanics(compiler_src)
        closed = seam.close_membership(
            by_class["contracts"],
            selectors["contracts"]["selectors"],
            by_class["invariants"],
            [s for s in selectors["invariants"]["selectors"] if "$sources." not in s],
        )
    except Exception as exc:  # noqa: BLE001 - every compiler refusal is a typed gap here
        return Closure(UNRESOLVED, [f"{type(exc).__name__}: {exc}"])
    return Closure(RESOLVED, [], closed["selectors"], closed["members"])
