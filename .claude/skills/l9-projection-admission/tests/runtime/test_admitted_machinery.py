"""FND-L7 T2 (finding F01): the verifier machinery is the ADMITTED predecessor's git tree.

A successor release is verified with the packet fields its admitted predecessor defines,
resolved by ``admitted_predecessor`` and read with git at that predecessor's admission commit.
Never with the highest release that merely carries a packet, and never with the working copy
the skill happens to run from.

Each witness runs the runtime from a copy of the skill's scripts rooted in a scenario working
copy (``machinery_witness.py``), the way the entry points run it from a candidate checkout, on
the repository's own history: v3.57.0 (#369 at ``34616cf4``, approved tree ``436f9c6a``)
measured from the admitted v3.56.0.

- unadmitted intermediate: v3.57.0 carries a packet but no owner record, so it is not
  admitted; v3.57.1's verifier base is v3.56.0, not v3.57.0;
- candidate-altered criteria: the working copy's catalog admits an extra packet field; the
  packet carrying it is refused against the admitted catalog;
- stale packet catalog: the working copy's catalog declares no AdmissionDecisionPacket; the
  valid packet is still evaluated against the admitted catalog and admits.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

import yaml

SKILL = Path(__file__).resolve().parents[2]
SCRIPTS = SKILL / "scripts"
DRIVER = Path(__file__).resolve().parent / "machinery_witness.py"
REPO = Path(__file__).resolve().parents[5]
MAIN_REF = "origin/main"
CATALOG = "semantics/packet_catalog.yaml"

V357 = "v3.57.0"
V357_COMMIT = "34616cf413b55f26e01ff5820be02e227b2bc0a5"  # #369's merge into main
V357_TREE = "436f9c6a9930bed519c2e9633514e2b4166cc8ed"
V357_UNION = "6ffc2344b5af2bf1bf4a49f346949b6b646f24e59a026ac15e9f38bbb95b9c90"
OWNER = "repository-owner"

_GIT_ENV = {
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


def _git(
    repo: Path, *args: str, env: dict[str, str] | None = None, data: str | None = None
) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        input=data,
        env=env or _GIT_ENV,
    ).stdout.strip()


def _packet(version: str, **extra: Any) -> dict[str, Any]:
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


def _records(*, owner_record: bool) -> dict[str, Any]:
    """GitHub records: comment 1 on #900 carries the owner's v3.57.0 line, when present."""
    line = f"ADMIT-SUBJECT {V357} {V357_TREE} sha256:{V357_UNION} verify=PASS"
    comment = {"id": 1, "user": {"login": OWNER, "type": "User"}, "body": line}
    return {
        "pulls": {
            "900": {
                "merged": True,
                "merge_commit_sha": V357_COMMIT,
                "queue_state": "inactive",
                "required_checks": True,
            }
        },
        "reviews": {"900": []},
        "comments": {"900": [comment] if owner_record else []},
        "permissions": {OWNER: "admin"},
        "main_commits": [V357_COMMIT],
    }


class AdmittedMachinery(unittest.TestCase):
    """C2 witnesses for F01: each fails on the pre-fix runtime and passes on the fixed one."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.main = _git(REPO, "rev-parse", MAIN_REF)
        self.clone = self.root / "clone"
        _git(
            self.root,
            "clone",
            "--quiet",
            "--shared",
            "--no-checkout",
            str(REPO),
            str(self.clone),
        )
        _git(self.clone, "update-ref", f"refs/remotes/{MAIN_REF}", self.main)
        self.admitted_catalog = _git(REPO, "show", f"{self.main}:{CATALOG}")

    def _commit(self, parent: str, files: dict[str, str]) -> str:
        """A commit on *parent* adding *files* (path -> text), built with plumbing."""
        index = {**_GIT_ENV, "GIT_INDEX_FILE": str(self.root / "index")}
        _git(self.clone, "read-tree", parent, env=index)
        for path, text in files.items():
            blob = _git(self.clone, "hash-object", "-w", "--stdin", data=text)
            _git(
                self.clone,
                "update-index",
                "--add",
                "--cacheinfo",
                f"100644,{blob},{path}",
                env=index,
            )
        tree = _git(self.clone, "write-tree", env=index)
        return _git(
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
            json.dumps(_records(owner_record=owner_record)), encoding="utf-8"
        )
        done = subprocess.run(
            [
                sys.executable,
                str(DRIVER),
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
        packet = json.dumps(_packet(V357))
        main = self._commit(
            self.main,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": packet,
                "docs/semantic-foundation/v3.57.1/admission-decision.json": json.dumps(
                    _packet("v3.57.1")
                ),
            },
        )
        _git(self.clone, "update-ref", f"refs/remotes/{MAIN_REF}", main)
        scripts = self._working_copy(
            {
                CATALOG: self.admitted_catalog,
                f"docs/semantic-foundation/{V357}/admission-decision.json": packet,
            }
        )
        verdict = self._verdict(scripts, "v3.57.1", main, owner_record=False)
        self.assertEqual(verdict["verifier_base"], "v3.56.0", verdict)

    def test_candidate_altered_criteria_do_not_admit_an_extra_field(self) -> None:
        catalog = yaml.safe_load(self.admitted_catalog)
        entry = catalog["packets"]["admission_decision"]
        entry["required_semantics"] = [*entry["required_semantics"], "note"]
        record = self._commit(
            V357_COMMIT,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": json.dumps(
                    _packet(V357, note="admitted by the candidate's own catalog")
                )
            },
        )
        scripts = self._working_copy(
            {CATALOG: yaml.safe_dump(catalog, sort_keys=False)}
        )
        verdict = self._verdict(scripts, V357, record)
        self.assertEqual(verdict["status"], "REFUSED", verdict)
        self.assertIn("packet field not admitted: note", verdict["reasons"], verdict)

    def test_stale_working_copy_catalog_is_not_read(self) -> None:
        record = self._commit(
            V357_COMMIT,
            {
                f"docs/semantic-foundation/{V357}/admission-decision.json": json.dumps(
                    _packet(V357)
                )
            },
        )
        scripts = self._working_copy({CATALOG: "packets: {}\n"})
        verdict = self._verdict(scripts, V357, record)
        self.assertEqual(verdict["status"], "ADMITTED", verdict)
        self.assertEqual(verdict["verifier_base"], "v3.56.0", verdict)


if __name__ == "__main__":
    unittest.main()
