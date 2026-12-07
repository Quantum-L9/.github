"""Auditor check F01 (scu-2026-12, integrated release inventory; ADR-045 from #325).

Operator handoff SF-PR-AUDIT-2026-12-06-R2 requires a reconciled integrated release
inventory before any new PASS on the release train. Run this test at the integrated
head: main plus the train plus #325.

1. The highest release record is the integrated inventory. Its MANIFEST counts every
   accepted ADR in docs/adr/, and its HASHES carries each ADR file with a sha256 equal
   to the file's bytes. A candidate cut before ADR-045 that still counts 44 ADRs, or
   omits ADR-045's hash, does not account for it.
2. When ADR-045 is present, docs/adr/README.md indexes it, and the v3.48.0 record (the
   subject ADR-045 admits) says ADMITTED with ADR-045.
3. No previously admitted subject is rewritten. Relative to BASE (main at the start of
   the campaign), every ADR file present at BASE, and every file of a release record
   whose README says it is admitted at BASE, is byte-identical at HEAD. Records not
   admitted at BASE (v3.48.0, admitted by ADR-045) may change.

Fails closed: missing git history for BASE, a missing record or an unparsable count is
an error, never a skip.
"""

import hashlib
import re
import subprocess
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
BASE = "aa10386465ed4945be11b1ce4c37678c8219fd39"
RELEASES = ROOT / "docs/semantic-foundation"
ADR_DIR = ROOT / "docs/adr"
ADR_045 = "ADR-045"
COUNT = re.compile(r"\*\*(\d+)\*\* accepted ADRs")
ADMITTED = re.compile(r"status:\s*\*\*admitted\b[^\n]*\bADR-\d{3}", re.IGNORECASE)


def version_key(name: str) -> tuple[int, ...]:
    return tuple(int(part) for part in name.lstrip("v").split("."))


def git(*args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=True
    ).stdout


def git_bytes(spec: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(ROOT), "show", spec], check=True, capture_output=True
    ).stdout


def adr_files() -> list[Path]:
    return sorted(ADR_DIR.glob("ADR-[0-9][0-9][0-9]-*.md"))


def hashes(record: Path) -> dict[str, str]:
    out = {}
    for line in (record / "HASHES.sha256").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, name = line.split(None, 1)
        name = name.strip()
        rel = name.removeprefix("./")
        if "/" not in rel:
            rel = str((record / rel).relative_to(ROOT))
        out[rel] = digest
    return out


class F01IntegratedInventory(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        git("cat-file", "-e", f"{BASE}^{{commit}}")
        names = [
            p.name
            for p in RELEASES.iterdir()
            if re.fullmatch(r"v\d+\.\d+\.\d+", p.name)
        ]
        cls.highest = RELEASES / max(names, key=version_key)
        cls.adrs = adr_files()
        if not cls.adrs:
            raise AssertionError("no ADR files found")

    def test_highest_record_counts_every_adr(self):
        text = (self.highest / "MANIFEST.md").read_text(encoding="utf-8")
        found = COUNT.findall(text)
        self.assertEqual(len(found), 1, f"{self.highest.name} MANIFEST ADR count")
        self.assertEqual(int(found[0]), len(self.adrs), self.highest.name)

    def test_highest_record_hashes_every_adr(self):
        listed = hashes(self.highest)
        for path in self.adrs:
            rel = str(path.relative_to(ROOT))
            with self.subTest(record=self.highest.name, adr=path.name):
                self.assertTrue(
                    rel in listed, f"{rel} not in {self.highest.name}/HASHES.sha256"
                )
                self.assertEqual(
                    listed[rel], hashlib.sha256(path.read_bytes()).hexdigest()
                )

    def test_adr_045_is_indexed_and_v3_48_0_admitted(self):
        if not any(p.name.startswith(ADR_045 + "-") for p in self.adrs):
            self.assertEqual(len(self.adrs), 44, "ADR-045 absent but count is not 44")
            return
        index = (ADR_DIR / "README.md").read_text(encoding="utf-8")
        self.assertIn(f"- {ADR_045}:", index)
        readme = (RELEASES / "v3.48.0/README.md").read_text(encoding="utf-8")
        status = readme.split("\n", 2)[1]
        self.assertRegex(status, r"ADMITTED[^\n]*\bADR-045\b")

    def test_no_previously_admitted_subject_is_rewritten(self):
        base_files = git(
            "ls-tree", "-r", "--name-only", BASE, "docs/adr", "docs/semantic-foundation"
        )
        admitted = set()
        for name in base_files.splitlines():
            parts = name.split("/")
            if (
                len(parts) == 4
                and parts[3] == "README.md"
                and parts[1] == "semantic-foundation"
                and ADMITTED.search(git_bytes(f"{BASE}:{name}").decode("utf-8"))
            ):
                admitted.add(parts[2])
        self.assertTrue(admitted, "no admitted record found at BASE")
        for name in base_files.splitlines():
            parts = name.split("/")
            frozen = (parts[1] == "adr" and parts[2].startswith("ADR-")) or (
                parts[1] == "semantic-foundation" and parts[2] in admitted
            )
            if not frozen:
                continue
            with self.subTest(path=name):
                head = ROOT / name
                self.assertTrue(head.is_file(), f"{name} removed")
                self.assertEqual(head.read_bytes(), git_bytes(f"{BASE}:{name}"))


if __name__ == "__main__":
    unittest.main()
