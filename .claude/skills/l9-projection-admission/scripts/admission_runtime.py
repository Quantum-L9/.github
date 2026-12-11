"""Packet-based admission runtime (FND-L7 wiring, M-DIR-FND-17).

The decision input is an AdmissionDecisionPacket (``semantics/packet_catalog.yaml``
``admission_decision``): ``candidate_ref``, ``candidate_digest``, ``decision`` and
``authority_ref``. Successor acceptance reads no prose. It reads:

1. the packet, checked against the admitted field list read from the **base** (the verifier
   machinery), never from the release under evaluation (trust bootstrap, delta section 7);
2. the owner record ``authority_ref`` names, read over REST: a human-authored record, not
   app-mediated, whose author holds admin permission on the repository, carrying the exact
   ``ADMIT-SUBJECT <version> <semantics tree> sha256:<digest> verify=PASS`` line the packet
   binds. The 40-hex is the approved ``semantics/`` tree, as in the owner's decisions to
   date (v3.56.0 RELEASE_VALIDATION.md): the tree of ``candidate_ref.commit``;
3. effectiveness: the pull request holding that record is merged, its merge commit is on
   ``main``, and that very merge was built by the merge queue (a ``merge_group`` run of that
   pull request whose head is the merge commit). ``merged_by`` is never read;
4. subject binding: the merge commit's ``semantics/`` tree is the approved tree, so the
   owner's decision cannot admit any other semantics. A checkout that is not a git
   repository holding both commits is never admitted.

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

import hashlib
import importlib
import json
import re
import subprocess
import sys
import tempfile
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Protocol

import yaml

SKILL_SCRIPTS = Path(__file__).resolve().parent
RUNTIME_REPO = SKILL_SCRIPTS.parents[3]  # scripts -> skill -> skills -> .claude -> repo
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
RESOLVED, UNRESOLVED = "RESOLVED", "UNRESOLVED"
DECISIONS = ("admit", "reject")
_SHA = re.compile(r"^[0-9a-f]{40}$")
_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
_VERSION = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
_PACKET = re.compile(r"^admission-decision(-\d+)?\.json$")
_BOTS = frozenset({"github-actions", "dependabot", "copilot"})


class RuntimeInputError(Exception):
    """Authority or release input the runtime cannot evaluate."""


# --------------------------------------------------------------------------- verdicts


@dataclass(frozen=True)
class Verdict:
    status: str
    reasons: list[str]
    legacy_reader_consulted: bool
    verifier_base: str
    correction_record_required: bool = False
    evidence_bytes: bytes = b""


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
    def permission(self, login: str) -> str | None: ...
    def on_main(self, sha: str) -> bool: ...
    def merged_via_queue(self, number: int) -> bool: ...


@dataclass
class RecordedGitHub:
    """GitHub records captured from REST; the runtime reads owner records only through it."""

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
        return {k: record[k] for k in ("merged", "merge_commit_sha") if k in record}

    def permission(self, login: str) -> str | None:
        return self.permissions.get(login)

    def on_main(self, sha: str) -> bool:
        return sha in self.main_commits

    def merged_via_queue(self, number: int) -> bool:
        return bool((self.pulls.get(number) or {}).get("via_merge_queue"))


class RestGitHub:
    """The live reader: ``gh api`` GET over REST only. ``merged_by`` is never requested."""

    def __init__(self, repository: str = REPOSITORY, main_ref: str = "main") -> None:
        self.repository = repository
        self.main_ref = main_ref

    def _get(self, path: str) -> Any:
        done = subprocess.run(
            ["gh", "api", "--method", "GET", f"repos/{self.repository}/{path}"],
            capture_output=True,
            text=True,
            check=False,
        )
        if done.returncode != 0:
            raise RuntimeInputError(
                f"GitHub read failed: {path}: {done.stderr.strip()}"
            )
        return json.loads(done.stdout)

    def comment(self, comment_id: int) -> tuple[int, dict[str, Any]] | None:
        record = self._get(f"issues/comments/{comment_id}")
        number = int(str(record.get("issue_url", "")).rsplit("/", 1)[-1])
        return number, record

    def pull(self, number: int) -> dict[str, Any] | None:
        record = self._get(f"pulls/{number}")
        return {
            "merged": record.get("merged"),
            "merge_commit_sha": record.get("merge_commit_sha"),
        }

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
        runs = self._get(f"actions/runs?event=merge_group&head_sha={sha}&per_page=100")
        prefix = f"gh-readonly-queue/{self.main_ref}/pr-{number}-"
        return any(
            run.get("head_sha") == sha
            and str(run.get("head_branch") or "").startswith(prefix)
            and run.get("conclusion") == "success"
            for run in runs.get("workflow_runs") or []
        )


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


def verifier_base(base: Path, version: str) -> str:
    """The admitted release whose machinery verifies *version*: the highest packet release
    below it in the base, else the cutover. A release never verifies itself."""
    below = [
        v
        for v in _versions(base)
        if _key(CUTOVER_VERSION) < _key(v) < _key(version) and _packets(base, v)
    ]
    return below[-1] if below else CUTOVER_VERSION


# --------------------------------------------------------------------------- packet


def packet_fields(base: Path) -> list[str]:
    """The admitted AdmissionDecisionPacket fields, read from the base machinery."""
    catalog = yaml.safe_load((base / PACKET_CATALOG).read_text(encoding="utf-8"))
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
        or authority.get("repository") != REPOSITORY
        or authority.get("kind") != "issue_comment"
        or not isinstance(authority.get("id"), int)
    ):
        problems.append(f"authority_ref must name an issue_comment id on {REPOSITORY}")
    return problems


def semantics_tree(repo: Path, commit: str) -> str | None:
    """The ``semantics/`` tree of *commit* in *repo*, or None when it cannot be resolved."""
    if not isinstance(commit, str) or not _SHA.match(commit):
        return None
    done = subprocess.run(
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
        problems.append(f"pull request #{number} holding the decision is not merged")
    sha = pull.get("merge_commit_sha")
    if not isinstance(sha, str) or not github.on_main(sha):
        problems.append(f"pull request #{number} merge commit is not on main")
        sha = None
    if not github.merged_via_queue(number):
        problems.append(
            f"pull request #{number} was not merged through the merge queue"
        )
    return problems, sha


def binding_problems(checkout: Path, tree: str, merge_sha: str) -> list[str]:
    """The merged ``semantics/`` must be exactly the approved tree."""
    merged = semantics_tree(checkout, merge_sha)
    if merged is None:
        return [f"merge commit {merge_sha} has no semantics/ tree in the checkout"]
    if merged != tree:
        return [
            (
                f"merge commit {merge_sha} carries semantics/ tree {merged}, "
                f"not the approved tree {tree}"
            )
        ]
    return []


# --------------------------------------------------------------------------- evaluation


def evaluate_release(
    checkout: Path,
    version: str,
    *,
    github: GitHub | None,
    base: Path | None = None,
    main_ref: str | None = None,
) -> Verdict:
    """Evaluate one release. History goes to the pinned legacy reader; successors to packets.

    *main_ref* names main's history for the legacy reader, as its own CLI does (default
    ``MAIN_REF``). A feature-branch head is not main: walking first parents from one that merged
    main reads that merge as an edit to the release record.
    """
    checkout = Path(checkout)
    if _key(version) <= _key(CUTOVER_VERSION):
        evidence = legacy_evidence(
            checkout, version, reader="pinned", main_ref=main_ref or MAIN_REF
        )
        proof = json.loads(evidence)
        status = ADMITTED if proof.get("status") == "pass" else NOT_ADMITTED
        return Verdict(
            status,
            list(proof.get("gaps") or []),
            True,
            version,
            evidence_bytes=evidence,
        )
    machinery = Path(base) if base is not None else RUNTIME_REPO
    verifier = verifier_base(machinery, version)

    def verdict(status: str, reasons: list[str]) -> Verdict:
        return Verdict(status, reasons, False, verifier)

    packets = _packets(checkout, version)
    if not packets:
        return verdict(NOT_ADMITTED, [f"{version} carries no AdmissionDecisionPacket"])
    if len(packets) > 1:
        return verdict(REFUSED, [f"{version} carries {len(packets)} decision packets"])
    try:
        packet = json.loads(packets[0].read_text(encoding="utf-8"))
        problems = packet_problems(packet, packet_fields(machinery), version)
    except (OSError, ValueError, RuntimeInputError) as exc:
        return verdict(REFUSED, [f"packet unreadable: {exc}"])
    if problems:
        return verdict(REFUSED, problems)
    commit = packet["candidate_ref"]["commit"]
    tree = semantics_tree(checkout, commit)
    if tree is None:
        return verdict(
            NOT_ADMITTED,
            [
                (
                    f"candidate_ref.commit {commit} has no semantics/ tree in the "
                    "checkout: the approved subject cannot be bound"
                )
            ],
        )
    if github is None:
        return verdict(
            NOT_ADMITTED, ["no GitHub reader: the owner record cannot be read"]
        )
    problems, number = authority_problems(packet, github, tree)
    if number is not None:
        merge_problems, merge_sha = effectiveness_problems(number, github)
        problems += merge_problems
        if merge_sha is not None:
            problems += binding_problems(checkout, tree, merge_sha)
    if problems:
        return verdict(NOT_ADMITTED, problems)
    if packet["decision"] != "admit":
        return verdict(NOT_ADMITTED, [f"the owner decision is {packet['decision']!r}"])
    return verdict(ADMITTED, [])


# --------------------------------------------------------------------------- legacy reader


def _pinned_bytes(repo: Path, path: str) -> bytes:
    done = subprocess.run(
        ["git", "-C", str(repo), "show", f"{LEGACY_READER_PIN['commit']}:{path}"],
        capture_output=True,
        check=False,
    )
    if done.returncode != 0:
        raise RuntimeInputError(f"legacy reader pin unreadable: {path}")
    if hashlib.sha256(done.stdout).hexdigest() != LEGACY_READER_PIN["files"][path]:
        raise RuntimeInputError(f"legacy reader file digest mismatch: {path}")
    return done.stdout


def admitted_versions_at_or_below_cutover(repo: Path) -> list[str]:
    return [v for v in _versions(Path(repo)) if _key(v) <= _key(CUTOVER_VERSION)]


def legacy_evidence(
    repo: Path, version: str, *, reader: str = "pinned", main_ref: str | None = None
) -> bytes:
    """The legacy reader's subject-independent admission evidence for *version*, as bytes.

    ``reader="pinned"`` runs the verifier exactly as pinned in ``LEGACY_READER_PIN``, extracted
    from git and digest-checked, never the working copy.
    """
    if reader != "pinned":
        raise RuntimeInputError(f"unknown legacy reader {reader!r}")
    repo = Path(repo).resolve()
    with tempfile.TemporaryDirectory() as tmp:
        for path in LEGACY_READER_PIN["files"]:
            (Path(tmp) / Path(path).name).write_bytes(_pinned_bytes(repo, path))
        done = subprocess.run(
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
