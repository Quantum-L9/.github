#!/usr/bin/env python3
"""Give a registration pull request the packet that makes its own merge the decision.

A registration pull request (ops/register-birth.py, ops/register-org-repository.py) adds one
registry entry and its release record. The admission runtime admits that release only from an
AdmissionDecisionPacket. The packet names this pull request, so its merge through the merge
queue decides, under the owner's standing decision (policies/admission-delegation.yaml).
Nobody writes a comment for it.

    registry-admission.py decide [--pull N] --branch BRANCH --out PLAN
    registry-admission.py record --plan PLAN
    registry-admission.py check  --pull N --head SHA

`decide` judges the pull request and writes its packet to a plan file; it only reads GitHub.
Without `--pull` it takes the one open pull request of `--branch`. `record` adds that packet
to the branch as one commit. They are separate so that only `record` runs with a credential
that can write. `check` passes only once the pull request carries the packet, and judges that
packet again.

`decide` refuses while main's rules cannot produce the evidence the runtime reads after the
merge: a decision merged then is never effective and cannot be changed.

This decides nothing. The packet is built by the skill's own materializer, and the admission
runtime still judges it, unchanged, after the merge. Both commands refuse unless the pull
request is exactly what the registration tool would generate again from its one new entry:
`prove_registry_only` rebuilds the registry and the release record from the base and compares
every byte. The candidate is only ever read as data.

Before it plans a packet, `decide` also reads the repository being registered. GitHub must
serve it under the exact name the entry gives, not archived, with the id the entry records
when it records one. The token of that step reads this repository and every public one. A
private repository looks missing to it, so it is refused (`repository_unreadable`), never
assumed: once someone has checked it, `materialize_packet.py --pull N --write` writes the
same packet.

A registration never changes who holds authority, which the owner did not delegate: it adds
one registry entry. If the release below it was passed over and leaves such a change in this
one's subject, the materializer refuses, and the owner decides with the line that
`materialize_packet.py --line` prints.
"""

from __future__ import annotations

import argparse
import contextlib
import importlib.util
import io
import json
import os
import re
import subprocess
import sys
import tarfile
import tempfile
import urllib.parse
from collections.abc import Callable, Iterator
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / ".claude/skills/l9-projection-admission/scripts"
REPOSITORY = "Quantum-L9/.github"
REGISTRY = "semantics/repository_registry.yaml"
CLASSES = "semantics/repository_classes.yaml"
RELEASES = "docs/semantic-foundation"
RECORD = ("HASHES.sha256", "MANIFEST.md", "README.md", "RELEASE_VALIDATION.md")
PACKET = "admission-decision.json"
BRANCH = re.compile(r"^(birth|org)-registry/[A-Za-z0-9._-]{1,100}$")
PACKET_PATH = re.compile(rf"^{RELEASES}/v\d+\.\d+\.\d+/{re.escape(PACKET)}$")
MAIN_REF = "origin/main"
VERSION = re.compile(r"^v\d+\.\d+\.\d+$")
SHA = re.compile(r"^[0-9a-f]{40}$")


class Refused(RuntimeError):
    """The pull request is not one this path may decide. Nothing was written."""


def _load(name: str, path: Path) -> Any:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise Refused(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def _skill(name: str) -> Any:
    if str(SKILL) not in sys.path:
        sys.path.insert(0, str(SKILL))
    return importlib.import_module(name)


def git(root: Path, *args: str) -> bytes:
    done = subprocess.run(
        ["git", "-C", str(root), *args], capture_output=True, check=False
    )
    if done.returncode != 0:
        raise Refused(
            f"git {args[0]}: {done.stderr.decode(errors='replace').strip()[-300:]}"
        )
    return done.stdout


# ─── the mechanical proof ────────────────────────────────────────────────────


def _releases(root: Path, rev: str) -> set[str]:
    names = git(root, "ls-tree", "--name-only", f"{rev}:{RELEASES}").decode().split()
    return {name for name in names if VERSION.match(name)}


def prove_registry_only(
    root: Path, head: str, main_ref: str = MAIN_REF
) -> dict[str, Any]:
    """The one entry and release *head* adds to main, or a refusal.

    Main may have moved since the branch was cut, but not in anything the record hashes.
    """
    if not SHA.match(head):
        raise Refused(f"head {head!r} is not a full commit id")
    base = git(root, "merge-base", main_ref, head).decode().strip()
    hashed = ("semantics", "docs/adr", RELEASES)
    moved = git(root, "diff", "--name-only", base, main_ref, "--", *hashed[:2]).strip()
    if moved or _releases(root, base) != _releases(root, main_ref):
        raise Refused(
            "main's semantics, ADRs or releases moved; register again on current main"
        )

    changed: dict[str, str] = {}
    raw = git(
        root, "diff-tree", "-r", "-z", "--no-renames", "--raw", base, head
    ).decode()
    fields = raw.split("\0")[:-1]
    for meta, path in zip(fields[::2], fields[1::2], strict=True):
        _, mode, _, _, status = meta.lstrip(":").split(" ")
        if mode != "100644":
            raise Refused(f"{path!r}: file mode {mode} is not an ordinary file")
        changed[path] = status

    before = git(root, "show", f"{base}:{REGISTRY}").decode("utf-8")
    after = git(root, "show", f"{head}:{REGISTRY}").decode("utf-8")
    old, new = (
        yaml.safe_load(before)["repositories"],
        yaml.safe_load(after)["repositories"],
    )
    if len(new) != len(old) + 1 or new[:-1] != old:
        raise Refused("the registry does not gain exactly one entry at its end")
    entry = new[-1]
    if not isinstance(entry, dict) or not isinstance(entry.get("coordinate"), dict):
        raise Refused("the new entry is not a registration")

    validator = _load("l9_validate_semantics", ROOT / "scripts/validate-semantics.py")
    birth = _load("l9_register_birth", ROOT / "ops/register-birth.py")
    if "birth_provenance" in entry:
        problems = validator.rc023_factory_entry_problems(entry)
        add, cut = birth.add_entry, birth.cut_release
    else:
        org = _load("l9_register_org", ROOT / "ops/register-org-repository.py")
        problems = validator.rc023_org_entry_problems(entry)

        def add(text: str, item: dict[str, Any]) -> tuple[str, str]:
            return org.add_entry(birth, text, item)

        def cut(tree: Path, item: dict[str, Any]) -> tuple[str, list[str]]:
            return org.cut_release(birth, tree, item)

    classes = yaml.safe_load(git(root, "show", f"{base}:{CLASSES}"))
    if entry.get("lifecycle") != "current":
        problems = [*problems, f"lifecycle is {entry.get('lifecycle')!r}, not current"]
    if entry.get("class_ref") != birth.admitted_class(classes):
        problems = [
            *problems,
            f"class {entry.get('class_ref')!r} is not the one admitted class",
        ]
    if problems:
        raise Refused("the entry is not a registration: " + "; ".join(problems))

    # Generate the registration again from main's own bytes; the branch must equal it.
    with tempfile.TemporaryDirectory() as tmp:
        tree = Path(tmp)
        with tarfile.open(
            fileobj=io.BytesIO(git(root, "archive", base, *hashed))
        ) as archive:
            archive.extractall(tree, filter="data")
        text, status = add(before, entry)
        if status != "added":
            raise Refused("the repository is already registered on main")
        (tree / REGISTRY).write_text(text, encoding="utf-8")
        version, written = cut(tree, entry)
        expected = {p: (tree / p).read_bytes() for p in (REGISTRY, *written)}

    packet = f"{RELEASES}/{version}/{PACKET}"
    want = {p: ("M" if p == REGISTRY else "A") for p in expected}
    decided = changed.pop(packet, None) == "A"
    if changed != want:
        odd = sorted(set(changed.items()) ^ set(want.items()))
        raise Refused(
            f"the pull request changes more or less than one registration: {odd}"
        )
    for path, data in expected.items():
        if git(root, "show", f"{head}:{path}") != data:
            raise Refused(f"{path} is not what the registration tool generates")
    return {"version": version, "entry": entry, "packet": packet, "decided": decided}


# ─── the packet ──────────────────────────────────────────────────────────────


def require_merge_evidence(api: Callable[..., Any]) -> None:
    """Refuse while no merge into main can carry the evidence the runtime requires.

    A packet that names its pull request takes effect only through the merge queue: it needs
    a merge_group run, which only a required workflow starts. No workflow of this repository
    does. The required checks are what an invalid packet is stopped by.
    """
    rules = api("GET", "rules/branches/main?per_page=100")
    types = {rule["type"] for rule in rules}
    missing = []
    if not any(
        (rule.get("parameters") or {}).get("required_status_checks")
        for rule in rules
        if rule["type"] == "required_status_checks"
    ):
        missing.append("no status check is required")
    if "merge_queue" not in types:
        missing.append("there is no merge queue")
    elif "workflows" not in types:
        missing.append("the merge queue is on but no `workflows` rule runs in it")
    if missing:
        raise Refused(
            f"main's rules cannot prove a merge: {'; '.join(missing)}. A decision merged "
            "now would never be effective. Restore the rules, then run this job again"
        )


def undecided(
    root: Path,
    head: str,
    github: Any,
    api: Callable[..., Any],
    main_ref: str = MAIN_REF,
) -> dict[str, Any]:
    """The registration *head* is, refused while an earlier release is undecided."""
    require_merge_evidence(api)
    proof = prove_registry_only(root, head, main_ref)
    rt = _skill("admission_runtime")
    version = proof["version"]
    prior = rt.admitted_predecessor(root, version, github=github, main_ref=main_ref)
    held = rt.pending_between(root, prior[0], version, github=github, main_ref=main_ref)
    if held:
        raise Refused(f"{version} waits for undecided releases: {held}")
    return proof


@contextlib.contextmanager
def _worktree(root: Path, head: str) -> Iterator[Path]:
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "candidate"
        git(root, "worktree", "add", "--quiet", "--detach", str(path), head)
        try:
            yield path
        finally:
            git(root, "worktree", "remove", "--force", str(path))


def pull_of(branch: str, api: Callable[..., Any]) -> int | None:
    """The one open pull request into main of *branch*, or None when there is none."""
    if not BRANCH.match(branch):
        raise Refused(f"not a registration branch: {branch!r}")
    owner = REPOSITORY.split("/", 1)[0]
    query = {"head": f"{owner}:{branch}", "state": "open", "base": "main"}
    found = api("GET", f"pulls?{urllib.parse.urlencode(query)}")
    if len(found) > 1:
        raise Refused(f"{branch!r} has more than one open pull request")
    return int(found[0]["number"]) if found else None


def require_hosted(entry: dict[str, Any], api: Callable[..., Any]) -> None:
    """Refuse an entry whose repository GitHub does not serve as the entry describes it."""
    where = entry["coordinate"]
    name = f"{where['organization']}/{where['repository']}"
    try:
        hosted = api("GET", f"/repos/{urllib.parse.quote(name)}")
    except Refused as exc:
        raise Refused(
            f"repository_unreadable: {name} does not exist or is private to this token: {exc}"
        ) from exc
    recorded = (entry.get("organization_admission") or {}).get("github_repository_id")
    # GitHub answers a renamed or moved repository's old name with the new one.
    if hosted.get("full_name") != name or (
        recorded is not None and hosted.get("id") != recorded
    ):
        raise Refused(
            f"repository_mismatch: the entry names {name} (id {recorded}), GitHub serves "
            f"{hosted.get('full_name')} (id {hosted.get('id')})"
        )
    if hosted.get("archived") is not False:
        raise Refused(f"repository_archived: {name} is archived, not current")


def decide(
    root: Path,
    number: int,
    github: Any,
    api: Callable[..., Any],
    *,
    main_ref: str = MAIN_REF,
) -> dict[str, Any]:
    """The plan that lets this pull request's own merge decide, or a refusal. Reads only."""
    pull = api("GET", f"pulls/{number}")
    head, branch = pull["head"]["sha"], pull["head"]["ref"]
    if not branch.startswith(("birth-registry/", "org-registry/")):
        return {"status": "nothing to do", "reason": f"#{number} is no registration"}
    if pull["state"] != "open" or pull["base"]["ref"] != "main":
        raise Refused(f"#{number} is not an open pull request into main")
    if (pull["head"].get("repo") or {}).get("full_name") != REPOSITORY:
        raise Refused(f"#{number} comes from another repository")
    if not BRANCH.match(branch):
        raise Refused(f"#{number} is not a registration branch: {branch!r}")
    # The decision is for the commit below the packet, so a packet already there is judged like
    # a new one, down to every byte the materializer writes.
    carried = None
    packet = prove_registry_only(root, head, main_ref)
    if packet["decided"]:
        carried = git(root, "show", f"{head}:{packet['packet']}")
        parents = git(root, "rev-parse", f"{head}^@").decode().split()
        if len(parents) != 1:
            raise Refused("the packet is not in one commit of its own")
        head = parents[0]
    stated = undecided(root, head, github, api, main_ref)
    if stated["decided"]:
        raise Refused("the packet is not in one commit of its own")
    if carried is None:
        require_hosted(stated["entry"], api)
    with _worktree(root, head) as candidate:
        result = _skill("materialize_packet").materialize(
            candidate,
            stated["version"],
            head,
            pull=number,
            github=github,
            main_ref=main_ref,
            write=True,
        )
        if result["status"] != "MATERIALIZED":
            raise Refused(f"{result['status']}: {'; '.join(result.get('reasons', []))}")
        content = (candidate / stated["packet"]).read_text("utf-8")
    if carried is not None:
        if carried != content.encode("utf-8"):
            raise Refused(
                f"the branch carries a packet that is not the one for #{number}"
            )
        return {"status": "present", "version": stated["version"]}
    return {
        "status": "planned",
        "version": stated["version"],
        "branch": branch,
        "head": head,
        "base_tree": git(root, "rev-parse", f"{head}^{{tree}}").decode().strip(),
        "path": stated["packet"],
        "content": content,
        "message": (
            f"feat(admission): {stated['version']} decision packet for pull request "
            f"#{number}"
        ),
    }


def check(
    root: Path,
    number: int,
    head: str,
    github: Any,
    api: Callable[..., Any],
    *,
    main_ref: str = MAIN_REF,
) -> dict[str, Any]:
    """The decision *head* carries, judged again; a refusal while it carries none."""
    proof = prove_registry_only(root, head, main_ref)
    if not proof["decided"]:
        raise Refused(
            f"{proof['version']} has no decision packet yet: registry-admission.yml adds "
            "it to this branch, and the merge admits nothing without it"
        )
    if api("GET", f"pulls/{number}")["head"]["sha"] != head:
        raise Refused(f"#{number} moved past {head[:12]}; its newer run judges it")
    return decide(root, number, github, api, main_ref=main_ref)


def record(plan: dict[str, Any], api: Callable[..., Any]) -> dict[str, Any]:
    """Add the planned packet to the branch, only if the branch is still at that head."""
    if plan["status"] == "present":
        return plan
    if not BRANCH.match(plan["branch"]) or not PACKET_PATH.match(plan["path"]):
        raise Refused("the plan writes something other than one decision packet")
    item = {
        "path": plan["path"],
        "mode": "100644",
        "type": "blob",
        "content": plan["content"],
    }
    tree = api("POST", "git/trees", {"base_tree": plan["base_tree"], "tree": [item]})
    body = {"message": plan["message"], "tree": tree["sha"], "parents": [plan["head"]]}
    commit = api("POST", "git/commits", body)
    # Not a force move: a branch that advanced since it was judged refuses this.
    ref = f"git/refs/heads/{plan['branch']}"
    api("PATCH", ref, {"sha": commit["sha"], "force": False})
    return {
        "status": "recorded",
        "version": plan["version"],
        "commit": commit["sha"],
    }


def gh_api(method: str, path: str, body: dict[str, Any] | None = None) -> Any:
    """This repository's *path*, or with a leading slash any path of the API."""
    where = path.removeprefix("/") if path[0] == "/" else f"repos/{REPOSITORY}/{path}"
    argv = ["gh", "api", "--method", method, where]
    if body is not None:
        argv += ["--input", "-"]
    done = subprocess.run(
        argv,
        input=json.dumps(body) if body else None,
        capture_output=True,
        text=True,
        check=False,
    )
    if done.returncode != 0:
        raise Refused(f"GitHub {method} {path}: {done.stderr.strip()[-300:]}")
    return json.loads(done.stdout)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    judge = commands.add_parser("decide")
    judge.add_argument("--pull", type=int)
    judge.add_argument("--branch", required=True)
    judge.add_argument("--out", type=Path, required=True)
    write = commands.add_parser("record")
    write.add_argument("--plan", type=Path, required=True)
    state = commands.add_parser("check")
    state.add_argument("--pull", type=int, required=True)
    state.add_argument("--head", required=True)
    args = parser.parse_args(argv)
    try:
        if args.command == "record":
            result = record(json.loads(args.plan.read_text("utf-8")), gh_api)
        else:
            github = _skill("admission_runtime").default_github(ROOT)
            if args.command == "check":
                result = check(ROOT, args.pull, args.head, github, gh_api)
            else:
                number = args.pull or pull_of(args.branch, gh_api)
                result = (
                    decide(ROOT, number, github, gh_api)
                    if number is not None
                    else {"status": "nothing to do", "reason": "no open pull request"}
                )
                if result["status"] == "planned":
                    args.out.write_text(json.dumps(result), "utf-8")
                    output = os.environ.get("GITHUB_OUTPUT")
                    if output:
                        with open(output, "a", encoding="utf-8") as handle:
                            handle.write("planned=true\n")
    except Exception as exc:  # noqa: BLE001 - any failure refuses, none is a decision
        # Escaped: the text can quote the pull request, and Actions reads log lines.
        print(f"REFUSED: {type(exc).__name__}: {json.dumps(str(exc))}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
