#!/usr/bin/env python3
"""Evaluate every released successor on main with the packet runtime (route (b)).

Each release above the cutover recorded at *main_ref* is evaluated by
``admission_runtime.evaluate_release`` at that revision, with the live REST reader, so CI
proves what the runtime decides for the releases already merged (v3.57.0 ADMITTED), not
only fixtures. One reader serves the whole run, so every recursive predecessor evaluation
is reused (F04).

Exit status:
- 0 every successor that carries a packet is ADMITTED (a release without a packet yet, or
  whose packet never took effect, is a pending candidate: reported, never a failure);
- 1 a successor carrying a packet is not ADMITTED, or one is REFUSED;
- 3 a successor is UNRESOLVED: evidence could not be read; never treated as admitted.

``--capture-missing DIR`` (F06, l9.projection-admission-ci-evidence/v2 and v3) also records, for
each released successor that is ADMITTED and has no admission evidence in the checkout, every
GitHub record the runtime read to verify it, verbatim, to ``DIR/<version>.json``. A capture
is written only for an ADMITTED release, is evidence and never authority, and is replayed
offline by ``admission_runtime.evaluate_release`` once committed under
``docs/semantic-foundation/admission-evidence/``. Alone it never changes the exit status.

``--require-evidence`` makes that evidence a completion obligation: an ADMITTED released
successor with neither evidence in the checkout nor a capture written by this run is
``evidence_delivery: INCOMPLETE`` and the exit status is 3. An admission is not complete
while the evidence every offline verifier replays does not exist.

``--corroborate`` checks every envelope the checkout adds or changes against *main_ref*
with GitHub itself. An envelope's digests prove its bodies are intact, never where they came
from, and a release whose envelope is in the tree is otherwise verified from it alone. So the
release is captured again live and the two must agree: ADMITTED both ways, the same
authority and merge, the same set of records, and the same owner comment and pull request
facts. A disagreement is exit 1; a live read that cannot complete is exit 3.

``--since BASE`` judges only what the change brings in. A release is *settled* when its packet
and its evidence are the bytes BASE already carries: it was verified and corroborated when
they landed, and is taken as ADMITTED without a replay. Evaluated are the releases without
settled evidence, and every admitted release whose record, packet, evidence or pre-cutover
decision ADR the change touches: that release must still be ADMITTED at HEAD (``touched``),
else exit 1. When BASE cannot be read, everything is evaluated. Without ``--since`` every
released successor is replayed, once each; the scheduled run does that.

``--pull-request N`` judges, before the merge, every decision packet pull request N adds or
changes (``incoming``). A decision takes effect only through the merge of the pull request
its owner record is on, or that it names itself, so a packet whose authority is anywhere else
would land and decide nothing (v3.65.0, #481). That, a packet that replaces one in effect, a
second or renamed packet and a removed one are exit 1. So is a packet that names its pull
request while the revision it lands on carries no standing decision of the owner, together
with a change to what judges it, or for a subject that changes who holds authority.
"""

from __future__ import annotations

import argparse
import base64
import json
import re
import sys
import time
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import admission_runtime as rt
import check_admission_closure as cac


def _bytes_at(checkout: Path, version: str, ref: str) -> tuple[Any, bytes | None]:
    """The packets and the evidence envelope of *version* at *ref*."""
    path = f"{rt.EVIDENCE_DIR}/{version}.json"
    return (
        rt._packet_texts(checkout, version, ref),
        rt._envelope_raw(checkout, path, ref),
    )


def settled(checkout: Path, base: str) -> list[str]:
    """The successors whose one packet and valid evidence *base* carries."""
    found = []
    for version in rt._versions_at(checkout, base):
        if not rt.is_successor(version):
            continue
        try:
            packets, raw = _bytes_at(checkout, version, base)
            if raw is None or len(packets) != 1:
                continue
            rt.checked_envelope(raw, version, f"{rt.EVIDENCE_DIR}/{version}.json")
        except rt.RuntimeInputError:
            continue  # unreadable or malformed: evaluated, never settled
        found.append(version)
    return found


def _unchanged(checkout: Path, version: str, base: str, ref: str) -> bool:
    try:
        return _bytes_at(checkout, version, ref) == _bytes_at(checkout, version, base)
    except rt.RuntimeInputError:
        return False


_RECORD = re.compile(
    rf"^{re.escape(rt.RELEASES)}/(?:admission-evidence/)?(v\d+\.\d+\.\d+)(?:/|\.json$)"
)
_ADR = re.compile(r"^docs/adr/ADR-[^/]+\.md$")
_NAMED = re.compile(r"semantic[- ]foundation\s+\**(v\d+\.\d+\.\d+)", re.IGNORECASE)


def touched(checkout: Path, base: str) -> list[str]:
    """The releases *base* records whose admission the change since *base* could undo.

    A release's own record and evidence, and the ADR a pre-cutover release was decided in
    (above the cutover the packet decides and an ADR is documentation).
    """
    released = set(rt._versions_at(checkout, base))
    changed = cac.git_out(
        checkout,
        *("diff", "--name-only", "--no-renames", base, "HEAD", "--"),
        *(rt.RELEASES, "docs/adr"),
    ).splitlines()
    hit: set[str] = set()
    for path in changed:
        record = _RECORD.match(path)
        if record:
            hit.add(record.group(1))
        elif _ADR.match(path):
            before = cac.Tree(checkout, base).read(path)
            named = _NAMED.findall((before or b"").decode("utf-8", "replace"))
            hit.update(v for v in named if not rt.is_successor(v))
    return sorted(hit & released, key=cac.version_key)


def undone(
    checkout: Path, base: str, versions: list[str], github: rt.GitHub | None
) -> list[dict[str, Any]]:
    """Each of *versions* ADMITTED at *base*, with its status at HEAD."""
    rows = []
    for version in versions:
        if (
            rt.evaluate_release(
                checkout, version, github=github, main_ref=base, ref=base
            ).status
            != rt.ADMITTED
        ):
            continue
        after = rt.evaluate_release(
            checkout, version, github=github, main_ref="HEAD", ref="HEAD"
        )
        rows.append(
            {
                "version": version,
                "status": after.status,
                "failure": after.failure,
                "reasons": after.reasons,
            }
        )
    return rows


def narrow(checkout: Path, since: str, main_ref: str) -> tuple[str, list[str]] | None:
    """``(base, releases not to replay)``; None when *since* cannot be read, so nothing is
    taken and everything is evaluated.

    Each settled release is taken as admitted, in the open invocation, at every revision
    that carries the same packet and evidence. At HEAD a touched release is always judged.
    """
    merge_base = cac.run_git(checkout, "merge-base", since, "HEAD")
    base = merge_base.stdout.strip()
    if merge_base.returncode != 0 or rt._commit_of(checkout, base) is None:
        rt.progress(f"--since {since} is unreadable: evaluating every release")
        return None
    changed = set(touched(checkout, base))
    landed = rt._commit_of(checkout, main_ref) == rt._commit_of(checkout, "HEAD")
    taken = []
    for version in settled(checkout, base):
        rt.settle(checkout, version, base)
        if version not in changed and _unchanged(checkout, version, base, "HEAD"):
            rt.settle(checkout, version, "HEAD")
        if landed and version in changed:
            continue
        if not _unchanged(checkout, version, base, main_ref):
            continue
        rt.settle(checkout, version, main_ref)
        # The envelope this checkout holds is what --corroborate judges.
        held = checkout / rt.EVIDENCE_DIR / f"{version}.json"
        if (
            held.is_file()
            and held.read_bytes() == _bytes_at(checkout, version, base)[1]
        ):
            taken.append(version)
    return base, taken


def incoming(
    checkout: Path, main_ref: str, github: rt.GitHub, number: int
) -> list[dict[str, Any]]:
    """Each decision packet pull request *number* adds, changes or removes, judged at HEAD."""
    merge_base = cac.git_out(checkout, "merge-base", main_ref, "HEAD").strip()
    rows = []
    versions = {
        *rt._versions_at(checkout, "HEAD"),
        *rt._versions_at(checkout, merge_base),
    }
    for version in sorted(versions, key=rt._key):
        if not rt.is_successor(version):
            continue
        envelope = f"{rt.EVIDENCE_DIR}/{version}.json"
        recorded = rt._envelope_raw(checkout, envelope, merge_base)
        if recorded is not None and recorded != rt._envelope_raw(
            checkout, envelope, "HEAD"
        ):
            reason = f"{envelope} is on main and this change edits or removes it"
            rows.append({"version": version, "status": "REFUSED", "reasons": [reason]})
            continue
        before = rt._packet_texts(checkout, version, merge_base)
        after = rt._packet_texts(checkout, version, "HEAD")
        if before == after:
            continue
        try:
            problems = _incoming_problems(
                checkout, version, merge_base, before, after, github, number
            )
            status = "REFUSED" if problems else "PASS"
        except rt.EvidenceUnavailable as exc:
            problems, status = [str(exc)], rt.UNRESOLVED
        except (rt.RuntimeInputError, ValueError, KeyError, TypeError) as exc:
            problems, status = [f"unreadable packet or record: {exc}"], "REFUSED"
        rows.append({"version": version, "status": status, "reasons": problems})
    return rows


def _incoming_problems(
    checkout: Path,
    version: str,
    base: str,
    before: list[tuple[str, str]],
    after: list[tuple[str, str]],
    github: rt.GitHub,
    number: int,
) -> list[str]:
    path = f"{rt.RELEASES}/{version}/{rt.PACKET_NAME}"
    if [name for name, _ in after] != [path]:
        return [
            f"{version} must hold exactly one packet, {path}: this change leaves "
            f"{[name for name, _ in after]}"
        ]
    if before:
        kept = rt.replacement_problems(
            checkout, version, rt.landed_packet_commits(checkout, version, base), github
        )
        if kept:
            return kept
    packet = json.loads(after[0][1])
    commit = packet["candidate_ref"]["commit"]
    tree = rt.semantics_tree(checkout, commit)
    if tree is None:
        return [f"{version}'s approved subject has no semantics/ tree"]
    problems, on = rt.authority_problems(packet, github, tree)
    pulled = rt.by_pull_request(packet)
    if pulled:
        refusals, undelegated = rt.standing_problems(checkout, base, "HEAD")
        problems += refusals + undelegated
        if on != number:
            problems.append(
                f"{version}'s packet names pull request #{on}, and it comes in with "
                f"#{number}: a packet can only name the pull request that carries it"
            )
    elif on is not None and on != number:
        problems.append(
            f"{version}'s owner record is on #{on}, and this packet comes in with "
            f"#{number}: the decision would never take effect. The owner records it on "
            f"#{number} before it merges"
        )
    problems += rt.binding_problems(
        checkout,
        tree,
        rt._commit_of(checkout, "HEAD") or "HEAD",
        version=version,
        commit=commit,
    )
    if problems:
        return problems
    # The authority is good. Last, and slow: that it approves the whole subject.
    predecessor = rt.admitted_predecessor(
        checkout, version, github=github, main_ref=base
    )
    held = rt.pending_between(
        checkout, predecessor[0], version, github=github, main_ref=base
    )
    if held:
        return [
            f"{version} is decided after {', '.join(name for name, _ in held)}, which "
            "is not decided yet"
        ]
    problems = rt.packet_problems(
        packet, rt.packet_fields(checkout, predecessor[1]), version
    )
    subject = rt.derive_subject(
        checkout,
        version,
        commit,
        github=github,
        main_ref=base,
        predecessor=predecessor,
    )
    if subject.refusal is not None:
        problems.append(subject.refusal)
    elif subject.digest != packet["candidate_digest"]:
        problems.append(
            f"{version}'s candidate_digest is not the subject {subject.digest} derived "
            f"from {subject.predecessor}"
        )
    if pulled and subject.refusal is None:
        problems += rt.excluded_problems(subject.authority_changes)
    return problems


def evaluate(
    checkout: Path,
    main_ref: str,
    github: rt.GitHub | None,
    since: str | None = None,
) -> dict[str, Any]:
    versions = [v for v in rt._versions_at(checkout, main_ref) if rt.is_successor(v)]
    scope = narrow(checkout, since, main_ref) if since is not None else None
    taken = scope[1] if scope is not None else []
    versions = [v for v in versions if v not in taken]
    rows: list[dict[str, Any]] = []
    started = time.monotonic()
    for version in versions:
        verdict = rt.evaluate_release(
            checkout, version, github=github, main_ref=main_ref, ref=main_ref
        )
        rows.append(
            {
                "version": version,
                "status": verdict.status,
                "failure": verdict.failure,
                "packet": verdict.packet,
                "subject_digest": verdict.subject_digest,
                "merge_commit": verdict.merge_commit,
                "reasons": verdict.reasons,
            }
        )
    changes = (
        undone(checkout, scope[0], touched(checkout, scope[0]), github)
        if scope is not None
        else []
    )
    failed = [
        r["version"]
        for r in rows
        if r["status"] == rt.REFUSED
        or (
            r["status"] == rt.NOT_ADMITTED
            and r["failure"] not in (rt.MISSING_PACKET, rt.INEFFECTIVE_DECISION)
        )
    ]
    lost = [r for r in changes if r["status"] != rt.ADMITTED]
    failed += [r["version"] for r in lost if r["status"] != rt.UNRESOLVED]
    unresolved = [r["version"] for r in rows + lost if r["status"] == rt.UNRESOLVED]
    status = "fail" if failed else ("unresolved" if unresolved else "pass")
    return {
        "schema": "l9.projection-admission-released/v1",
        "main_ref": main_ref,
        "main_commit": rt._commit_of(checkout, main_ref),
        "status": status,
        "failed": failed,
        "unresolved": unresolved,
        "releases": rows,
        "since": scope[0] if scope is not None else None,
        "settled": taken,
        "touched": changes,
        "elapsed_s": round(time.monotonic() - started, 1),
        "stats": dict(rt.STATS),
    }


def capture(checkout: Path, version: str, main_ref: str) -> tuple[int, dict[str, Any]]:
    """One released successor's v2 admission evidence, read live; (0, envelope) if ADMITTED."""
    if not rt.is_successor(version):
        return 1, {"status": "REFUSED", "reason": f"{version} is not a packet release"}
    recorder = rt.RecordingGitHub(version, checkout=checkout)
    verdict = rt.evaluate_release(
        checkout, version, github=recorder, main_ref=main_ref, ref=main_ref
    )
    if verdict.status != rt.ADMITTED:
        return (3 if verdict.status == rt.UNRESOLVED else 1), {
            "status": verdict.status,
            "failure": verdict.failure,
            "reasons": verdict.reasons,
        }
    captured = datetime.now(UTC).strftime("%Y-%m-%dT%H:%M:%SZ")
    return 0, recorder.envelope(verdict, captured)


# What an envelope binds as the decision: v2 the owner's comment, v3 the pull request.
_AUTHORITY = ("authority_comment_id", "authority_pull_request")


def capture_missing(
    checkout: Path, main_ref: str, report: dict[str, Any], out: Path
) -> list[dict[str, Any]]:
    """Capture every ADMITTED released successor without evidence in *checkout* to *out*."""
    results = []
    for row in report["releases"]:
        version = row["version"]
        if row["status"] != rt.ADMITTED:
            continue
        if (checkout / rt.EVIDENCE_DIR / f"{version}.json").exists():
            continue
        code, doc = capture(checkout, version, main_ref)
        if code == 0:
            out.mkdir(parents=True, exist_ok=True)
            target = out / f"{version}.json"
            target.write_text(
                json.dumps(doc, indent=1, sort_keys=True) + "\n", encoding="utf-8"
            )
            results.append(
                {
                    "version": version,
                    "status": "CAPTURED",
                    "path": str(target),
                    "records": len(doc["records"]),
                    **{k: doc[k] for k in _AUTHORITY if k in doc},
                    "merge_commit_sha": doc["merge_commit_sha"],
                }
            )
        else:
            results.append({"version": version, **doc})
    return results


def evidence_delivery(checkout: Path, report: dict[str, Any]) -> dict[str, Any]:
    """Whether every ADMITTED released successor has durable or freshly captured evidence."""
    captured = {
        c["version"]
        for c in report.get("captures", [])
        if c.get("status") == "CAPTURED"
    }
    committed, undelivered, missing = [], [], []
    for row in report["releases"]:
        version = row["version"]
        if row["status"] != rt.ADMITTED or not rt.is_successor(version):
            continue
        if (checkout / rt.EVIDENCE_DIR / f"{version}.json").exists():
            committed.append(version)
        elif version in captured:
            undelivered.append(version)
        else:
            missing.append(version)
    status = (
        "INCOMPLETE"
        if missing
        else ("CAPTURED_UNDELIVERED" if undelivered else "COMPLETE")
    )
    return {
        "status": status,
        "committed": committed,
        "captured_undelivered": undelivered,
        "missing": missing,
    }


# The facts of each record that do not change after the merge. Whole bodies are not compared:
# GitHub embeds repository counters (open issues, size, pushed_at) that move with every push.
_STABLE = {
    "issues/comments/": (
        ("id",),
        ("body",),
        ("created_at",),
        ("updated_at",),
        ("issue_url",),
        ("user", "login"),
        ("user", "id"),
        ("user", "type"),
        ("performed_via_github_app",),
    ),
    "pulls/": (
        ("number",),
        ("merged",),
        ("merged_at",),
        ("merge_commit_sha",),
        ("head", "sha"),
        ("base", "ref"),
    ),
}


def _facts(path: str, record: dict[str, Any]) -> dict[str, Any] | None:
    """The stable facts of one recorded body, or None when the record is not compared."""
    for marker, fields in _STABLE.items():
        if f"/{marker}" not in path or "?" in path:
            continue
        doc = json.loads(base64.b64decode(record["body_base64"]))
        facts: dict[str, Any] = {}
        for field in fields:
            value: Any = doc
            for part in field:
                value = value.get(part) if isinstance(value, dict) else None
            facts[".".join(field)] = value
        return facts
    return None


def envelope_disagreements(
    committed: dict[str, Any], live: dict[str, Any]
) -> list[str]:
    """Why a committed envelope is not the evidence GitHub serves for the same release."""
    problems = []
    for key in ("version", *_AUTHORITY, "merge_commit_sha"):
        if committed.get(key) != live.get(key):
            problems.append(
                f"{key}: the envelope records {committed.get(key)!r}, "
                f"GitHub serves {live.get(key)!r}"
            )
    ours, theirs = committed["records"], live["records"]
    for path in sorted(set(ours) - set(theirs)):
        problems.append(
            f"the envelope records {path}, which verification does not read"
        )
    for path in sorted(set(theirs) - set(ours)):
        problems.append(f"the envelope holds no record of {path}")
    for path in sorted(set(ours) & set(theirs)):
        if ours[path]["sha256"] == theirs[path]["sha256"]:
            continue
        try:
            recorded, served = _facts(path, ours[path]), _facts(path, theirs[path])
        except (ValueError, KeyError, AttributeError) as exc:
            problems.append(f"{path}: unreadable record ({exc})")
            continue
        if recorded is None:
            problems.append(f"{path}: the recorded body is not the body GitHub serves")
        elif recorded != served:
            changed = sorted(k for k in recorded if recorded[k] != served.get(k))
            problems.append(f"{path}: differs from GitHub in {', '.join(changed)}")
    return problems


def corroborate(
    checkout: Path,
    main_ref: str,
    report: dict[str, Any],
    live: Any = None,
) -> list[dict[str, Any]]:
    """Check each envelope the checkout adds or changes against a fresh live capture."""
    live = live or capture
    statuses = {row["version"]: row["status"] for row in report["releases"]}
    results = []
    folder = checkout / rt.EVIDENCE_DIR
    for target in sorted(folder.glob("v*.json")) if folder.is_dir() else []:
        version = target.stem
        path = f"{rt.EVIDENCE_DIR}/{target.name}"
        if target.read_bytes() == rt._envelope_raw(checkout, path, main_ref):
            continue  # main already carries these bytes: corroborated when they landed
        result: dict[str, Any] = {"version": version, "path": path}
        try:
            committed = rt.checked_envelope(target.read_bytes(), version, path)
        except rt.EvidenceUnavailable as exc:
            results.append({**result, "status": "MISMATCH", "reasons": [str(exc)]})
            continue
        if statuses.get(version) != rt.ADMITTED:
            results.append(
                {
                    **result,
                    "status": "MISMATCH",
                    "reasons": [
                        (
                            f"replayed from this envelope, {version} is "
                            f"{statuses.get(version, 'not a release on ' + main_ref)}"
                        )
                    ],
                }
            )
            continue
        code, served = live(checkout, version, main_ref)
        if code == 3:
            results.append(
                {**result, "status": "UNRESOLVED", "reasons": served.get("reasons")}
            )
        elif code != 0:
            results.append(
                {
                    **result,
                    "status": "MISMATCH",
                    "reasons": [
                        f"read live, {version} is {served.get('status')}",
                        *(served.get("reasons") or []),
                    ],
                }
            )
        else:
            problems = envelope_disagreements(committed, served)
            results.append(
                {
                    **result,
                    "status": "MISMATCH" if problems else "CORROBORATED",
                    "reasons": problems,
                }
            )
    return results


def exit_status(report: dict[str, Any]) -> int:
    """0 pass; 1 a refused release or a contradicted envelope; 3 anything unresolved."""
    checks = report.get("corroboration", [])
    packets = report.get("incoming", [])
    if (
        report["status"] == "fail"
        or any(c["status"] == "MISMATCH" for c in checks)
        or any(p["status"] == "REFUSED" for p in packets)
    ):
        return 1
    if (
        report["status"] == "unresolved"
        or any(p["status"] == rt.UNRESOLVED for p in packets)
        or any(c["status"] == "UNRESOLVED" for c in checks)
        or (report.get("evidence_delivery") or {}).get("status") == "INCOMPLETE"
    ):
        return 3
    return 0


@cac.reuse_invocation
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    parser.add_argument("--since", default=None, metavar="BASE")
    parser.add_argument("--pull-request", type=int, default=None, metavar="N")
    parser.add_argument("--capture-missing", type=Path, default=None, metavar="DIR")
    parser.add_argument("--require-evidence", action="store_true")
    parser.add_argument("--corroborate", action="store_true")
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    github = rt.default_github(checkout=checkout)
    report = evaluate(checkout, args.main_ref, github, args.since)
    if args.pull_request is not None:
        report["incoming"] = incoming(
            checkout, args.main_ref, github, args.pull_request
        )
    if args.capture_missing is not None:
        report["captures"] = capture_missing(
            checkout, args.main_ref, report, args.capture_missing
        )
    if args.require_evidence:
        report["evidence_delivery"] = evidence_delivery(checkout, report)
    if args.corroborate:
        report["corroboration"] = corroborate(checkout, args.main_ref, report)
    print(json.dumps(report, indent=2, sort_keys=True))
    return exit_status(report)


if __name__ == "__main__":
    sys.exit(main())
