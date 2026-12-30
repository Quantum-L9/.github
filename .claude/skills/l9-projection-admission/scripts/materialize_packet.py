#!/usr/bin/env python3
"""Materialize a successor's AdmissionDecisionPacket (F01).

``--pull N`` names the open pull request that will carry the packet: its own merge through
the merge queue is then the decision, under the owner's standing one
(``admission_runtime.DELEGATION``). The digest is derived, and nothing is read from a comment.

``--comment-id ID`` names the owner's own record. It is the way for a subject that changes who
holds authority, which ``--pull`` refuses, and it stays valid for any other. ``--line`` prints
the exact line for the owner to write, and writes nothing.

The owner decides, on GitHub, with the line
``ADMIT-SUBJECT <version> <semantics tree> sha256:<digest> verify=PASS``. This writes the
packet that line already determines, so nothing is transcribed by hand:

- ``candidate_ref``  = ``{version, commit}``; *commit* is the candidate subject commit, whose
  ``semantics/`` tree must be the tree the owner named;
- ``candidate_digest`` = the digest the owner named;
- ``decision`` = ``admit``;
- ``authority_ref`` = ``{repository, kind: issue_comment, id}`` of that record, or
  ``{repository, kind: pull_request, id}`` of that pull request.

The field set is the AdmissionDecisionPacket entry of ``semantics/packet_catalog.yaml`` at
the admission commit of the admitted predecessor, the same trust base the runtime verifies
with, and the packet is checked with the runtime's own ``packet_problems`` and
``authority_problems`` before anything is written. Re-running is idempotent: identical
bytes are UNCHANGED, and different bytes already in place are REFUSED, never overwritten.
The one exception is a packet on main that never took effect: it is REPLACED, once
(``admission_runtime.replacement_problems``).

An owner record must be on the pull request that will add the packet, while that is open. One
written on a pull request that had already merged can never take effect: REFUSED. So is a
pull request that is not open.

Statuses (stdout JSON): MATERIALIZED, REPLACED, UNCHANGED, PLANNED (no --write), LINE, REFUSED (exit 1),
UNRESOLVED (exit 3, evidence that could not be read). The runtime, not this tool, decides
admission: the packet is effective only once its pull request merges (T9).
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import admission_runtime as rt
import check_admission_closure as cac

_LINE = re.compile(
    r"^ADMIT-SUBJECT (?P<version>v\d+\.\d+\.\d+) (?P<tree>[0-9a-f]{40}) "
    r"(?P<digest>sha256:[0-9a-f]{64}) verify=PASS$"
)
PACKET_NAME = rt.PACKET_NAME


def packet_bytes(packet: dict[str, Any]) -> bytes:
    """The canonical packet encoding (the v3.57.0 packet's form)."""
    return (json.dumps(packet, indent=2) + "\n").encode("utf-8")


def _result(status: str, version: str, **fields: Any) -> dict[str, Any]:
    return {"status": status, "version": version, **fields}


def owner_line(
    checkout: Path, version: str, commit: str, *, github: rt.GitHub, main_ref: str
) -> dict[str, Any]:
    """The exact line the owner writes to admit *commit* as *version*. Decides nothing."""
    try:
        if not rt.is_successor(version):
            raise rt.RuntimeInputError(f"{version} takes no packet")
        tree = rt.semantics_tree(checkout, commit)
        if tree is None:
            raise rt.EvidenceUnavailable(
                rt.GIT_OBJECTS_UNREADABLE, f"{commit} has no semantics/ tree here"
            )
        subject = rt.derive_subject(
            checkout, version, commit, github=github, main_ref=main_ref
        )
    except rt.EvidenceUnavailable as exc:
        return _result(rt.UNRESOLVED, version, failure=exc.failure, reasons=[str(exc)])
    except rt.RuntimeInputError as exc:
        return _result(
            rt.REFUSED, version, failure=rt.EVIDENCE_MALFORMED, reasons=[str(exc)]
        )
    if subject.refusal is not None:
        return _result(
            rt.REFUSED,
            version,
            failure=rt.ADMISSION_REFUSED,
            reasons=[subject.refusal],
        )
    packet = {
        "candidate_ref": {"version": version, "commit": commit},
        "candidate_digest": subject.digest,
    }
    return _result(
        "LINE",
        version,
        line=rt.owner_line(packet, tree),
        needs_the_owner=rt.excluded_problems(subject.authority_changes),
    )


def materialize(
    checkout: Path,
    version: str,
    commit: str,
    comment_id: int | None = None,
    *,
    pull: int | None = None,
    github: rt.GitHub,
    main_ref: str,
    write: bool,
) -> dict[str, Any]:
    """Build, check and (with *write*) persist the packet one authority determines.

    The authority is the owner's record *comment_id*, or the open pull request *pull* that
    will carry the packet: exactly one of them.
    """

    def refused(reason: str, failure: str = rt.EVIDENCE_MALFORMED) -> dict[str, Any]:
        return _result(rt.REFUSED, version, failure=failure, reasons=[reason])

    if (comment_id is None) == (pull is None):
        return refused("name exactly one authority: a comment or a pull request")
    if not rt.is_successor(version):
        return refused(f"{version} is at or below the cutover: it takes no packet")
    target = checkout / rt.RELEASES / version / PACKET_NAME
    if not target.parent.is_dir():
        return refused(
            f"{target.parent} does not exist: the release is not in this checkout"
        )
    try:
        tree = digest = (
            None  # what the owner's line names; a pull request names neither
        )
        if comment_id is not None:
            found = github.comment(comment_id)
            if found is None:
                return refused(
                    f"comment {comment_id} does not exist", rt.OWNER_APPROVAL_ABSENT
                )
            number, record = found
            late = [
                p
                for p in rt.decision_order_problems(
                    {"authority_ref": {"id": comment_id}}, number, github
                )
                if "recorded after its merge" in p
            ]
            if late:
                return refused(
                    f"{late[0]}. The owner records the decision on the open pull request "
                    "that adds the packet, before it merges",
                    rt.INEFFECTIVE_DECISION,
                )
            distinct = {
                (match["tree"], match["digest"])
                for line in str(record.get("body") or "").splitlines()
                if (match := _LINE.match(line.strip())) and match["version"] == version
            }
            if not distinct:
                return refused(
                    f"comment {comment_id} carries no ADMIT-SUBJECT {version} line",
                    rt.OWNER_APPROVAL_ABSENT,
                )
            if len(distinct) > 1:
                return refused(
                    f"comment {comment_id} names {version} with more than one subject"
                )
            tree, digest = distinct.pop()
        else:
            assert pull is not None
            if (github.pull(pull) or {}).get("state") != "open":
                return refused(
                    f"pull request #{pull} is not open: only a merge still to come can "
                    "decide",
                    rt.INEFFECTIVE_DECISION,
                )
            undelegated = rt.delegation_problems(checkout, main_ref)
            if undelegated:
                return refused(undelegated[0], rt.DELEGATION_ABSENT)
        actual = rt.semantics_tree(checkout, commit)
        if actual is None:
            return _result(
                rt.UNRESOLVED,
                version,
                failure=rt.GIT_OBJECTS_UNREADABLE,
                reasons=[f"{commit} has no semantics/ tree in this checkout"],
            )
        if tree is None:
            tree = actual
        if actual != tree:
            return refused(
                f"{commit}'s semantics/ tree {actual} is not the approved tree {tree}",
                rt.SUBJECT_MISMATCH,
            )
        values: dict[str, Any] = {
            "candidate_ref": {"version": version, "commit": commit},
            "decision": "admit",
            "authority_ref": {
                "repository": rt.REPOSITORY,
                "kind": rt.ISSUE_COMMENT if pull is None else rt.PULL_REQUEST,
                "id": comment_id if pull is None else pull,
            },
        }
        predecessor = rt.admitted_predecessor(
            checkout, version, github=github, main_ref=main_ref
        )
        _, admission_commit, _ = predecessor
        subject = rt.derive_subject(
            checkout,
            version,
            commit,
            github=github,
            main_ref=main_ref,
            predecessor=predecessor,
        )
        if subject.refusal is not None:
            return refused(subject.refusal, rt.ADMISSION_REFUSED)
        if pull is not None:
            digest = subject.digest
            excluded = rt.excluded_problems(subject.authority_changes)
            if excluded:
                return refused("; ".join(excluded), rt.ADMISSION_REFUSED)
        values["candidate_digest"] = digest
        if subject.digest != digest:
            return refused(
                f"the approved digest {digest} is not the complete admission subject "
                f"{subject.digest} of {commit} derived from the admitted predecessor "
                f"{subject.predecessor}: the approval does not cover this subject",
                rt.SUBJECT_MISMATCH,
            )
        fields = rt.packet_fields(checkout, admission_commit)
        missing = [f for f in fields if f not in values]
        if missing:
            return refused(f"the admitted packet catalog requires fields {missing}")
        packet = {field: values[field] for field in fields}
        problems = rt.packet_problems(packet, fields, version)
        if not problems:
            problems, _ = rt.authority_problems(packet, github, tree)
        if problems:
            failure = (
                rt.OWNER_APPROVAL_ABSENT
                if any("authority" in p for p in problems)
                else rt.EVIDENCE_MALFORMED
            )
            return _result(rt.REFUSED, version, failure=failure, reasons=problems)
    except rt.EvidenceUnavailable as exc:
        return _result(rt.UNRESOLVED, version, failure=exc.failure, reasons=[str(exc)])
    except rt.RuntimeInputError as exc:
        return refused(str(exc))
    data = packet_bytes(packet)
    shown = str(target.relative_to(checkout))
    if target.exists():
        if target.read_bytes() == data:
            return _result("UNCHANGED", version, path=shown, packet=packet)
        held = (shown, target.read_text(encoding="utf-8"))
        try:
            kept = (
                [f"{shown} is not the packet main carries"]
                if rt._packet_texts(checkout, version, main_ref) != [held]
                else rt.replacement_problems(
                    checkout,
                    version,
                    rt.landed_packet_commits(checkout, version, main_ref),
                    github,
                )
            )
        except rt.EvidenceUnavailable as exc:
            return _result(
                rt.UNRESOLVED, version, failure=exc.failure, reasons=[str(exc)]
            )
        if kept:
            return refused(
                f"{shown} already holds a different packet; it is never overwritten: "
                f"{kept[0]}"
            )
        status = "REPLACED"
    else:
        status = "MATERIALIZED"
    if not write:
        return _result("PLANNED", version, path=shown, packet=packet)
    target.write_bytes(data)
    return _result(status, version, path=shown, packet=packet)


@cac.reuse_invocation
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, default=Path.cwd())
    parser.add_argument("--version", required=True)
    parser.add_argument("--commit", required=True, help="candidate subject commit")
    authority = parser.add_mutually_exclusive_group(required=True)
    authority.add_argument(
        "--pull", type=int, help="the open pull request that will carry the packet"
    )
    authority.add_argument("--comment-id", type=int, help="the owner's own record")
    authority.add_argument(
        "--line",
        action="store_true",
        help="print the line for the owner; write nothing",
    )
    parser.add_argument("--main-ref", default=rt.MAIN_REF)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args(argv)
    checkout = args.checkout.resolve()
    github = rt.default_github(checkout=checkout)
    if args.line:
        result = owner_line(
            checkout,
            args.version,
            args.commit,
            github=github,
            main_ref=args.main_ref,
        )
    else:
        result = materialize(
            checkout,
            args.version,
            args.commit,
            args.comment_id,
            pull=args.pull,
            github=github,
            main_ref=args.main_ref,
            write=args.write,
        )
    print(json.dumps(result, indent=2, sort_keys=True))
    return {rt.REFUSED: 1, rt.UNRESOLVED: 3}.get(result["status"], 0)


if __name__ == "__main__":
    sys.exit(main())
