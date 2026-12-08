"""Independent audit checks for lane F5 (campaign scu-2026-12): ir_catalog
successor candidate for port_obligation_ir.

Contributed by the auditor of Quantum-L9/.github#311 (L9-AUDIT-001). These are
verification criteria for docs/candidates/scu-2026-12/F5-*.md|yaml, never
product implementation. The producer resolves a failure only by correcting the
candidate evidence until the check passes; the checks must not be weakened,
skipped or deleted.

Ground truth comes from the ledgers at the evidence document's declared
authority revision (``git show``/``git archive``) and from re-running the
repository validator on a scratch tree, never from the candidate's own claims.

    python3 -m unittest discover -s docs/candidates/scu-2026-12/tests -v
"""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LANE = ROOT / "docs/candidates/scu-2026-12"
DOC = LANE / "F5-ir-catalog-port-obligation-ir.md"
DELTA = LANE / "F5-ir-catalog-successor.candidate.yaml"
SCHEMA = LANE / "F5-port-obligation-ir.schema.candidate.yaml"
WORDS = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7}


def doc_text():
    return DOC.read_text(encoding="utf-8")


def authority_sha(text):
    m = re.search(r"`main` `([0-9a-f]{40})`", text)
    if not m:
        raise AssertionError("F5 evidence declares no 40-hex authority revision")
    return m.group(1)


def git(*args, binary=False):
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), *args], check=True, capture_output=True, text=not binary
        ).stdout
    except (OSError, subprocess.CalledProcessError) as exc:  # fail closed
        raise AssertionError(f"git {' '.join(args)} failed: {exc}") from exc


def apply_candidate(tree: Path):
    """Apply the F5 candidate to a scratch tree exactly as F5-5 describes:
    irs[] record before l9.provider-binding-ir/v1, transitions appended to
    allowed_transitions[], schema written without candidate-only keys, one
    artifact_schemas line after harness_surface.schema.yaml."""
    cand = yaml.safe_load(DELTA.read_text(encoding="utf-8"))
    cat = tree / "semantics/ir_catalog.yaml"
    text = cat.read_text(encoding="utf-8")
    rec = cand["append"]["irs"][0]
    block = yaml.safe_dump([rec], sort_keys=False, width=1000)
    anchor = "- id: l9.provider-binding-ir/v1\n"
    assert anchor in text, "scratch: provider-binding anchor missing"
    text = text.replace(anchor, block + anchor, 1)
    trans = yaml.safe_dump(cand["append"]["allowed_transitions"], sort_keys=False, width=1000)
    assert "\nabstraction_rules:" in text, "scratch: abstraction_rules anchor missing"
    text = text.replace("\nabstraction_rules:", "\n" + trans.rstrip("\n") + "\nabstraction_rules:", 1)
    cat.write_text(text, encoding="utf-8")
    schema = SCHEMA.read_text(encoding="utf-8")
    schema = re.sub(r"^(admission|approval_status|candidate_of|campaign|lane):.*\n", "", schema, flags=re.M)
    schema = schema.replace("canonical: false", "canonical: true").replace(
        "authority_class: candidate", "authority_class: canonical"
    )
    (tree / "semantics/port_obligation_ir.schema.yaml").write_text(schema, encoding="utf-8")
    man = tree / "semantics/generic_compiler_manifest.yaml"
    mtext = man.read_text(encoding="utf-8")
    line = "  - harness_surface.schema.yaml\n"
    assert line in mtext, "scratch: manifest anchor missing"
    man.write_text(mtext.replace(line, line + "  - port_obligation_ir.schema.yaml\n", 1), encoding="utf-8")


class F5AuditIrCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = doc_text()
        cls.sha = authority_sha(cls.text)

    def test_f5_2_id_form_claim_holds_for_every_other_record(self):
        """If the evidence says the new id follows the `l9.<name>-ir/v1` form of
        every other record, every irs[] id at the authority revision has it."""
        if "form of every other record" not in self.text:
            return
        irs = yaml.safe_load(git("show", f"{self.sha}:semantics/ir_catalog.yaml"))["irs"]
        off = [r["id"] for r in irs if not re.fullmatch(r"l9\.[a-z0-9-]+-ir/v1", r["id"])]
        self.assertEqual(off, [], "records that do not follow the l9.<name>-ir/v1 form")

    def test_f5_5_stated_sc008_line_count_equals_the_validator_run(self):
        """Every SC-008 line count the evidence states for the applied scratch
        tree equals the number of SC-008 FAIL lines the validator prints."""
        stated = [
            WORDS.get(m.group(1).lower(), m.group(1))
            for m in re.finditer(r"\b(\w+) SC-008 lines?", self.text)
        ]
        stated = [int(n) for n in stated if str(n).isdigit()]
        self.assertTrue(stated, "evidence states no SC-008 line count")
        with tempfile.TemporaryDirectory() as tmp:
            tree = Path(tmp)
            tarball = tree.parent / (tree.name + ".tar")
            try:
                # git writes the archive of this repository's own commit; the
                # system tar extracts it. No in-process archive extraction.
                git("archive", "--format=tar", f"--output={tarball}", self.sha)
                subprocess.run(["tar", "-xf", str(tarball), "-C", str(tree)], check=True)
            except (OSError, subprocess.CalledProcessError) as exc:  # fail closed
                raise AssertionError(f"scratch tree from {self.sha} failed: {exc}") from exc
            finally:
                tarball.unlink(missing_ok=True)
            apply_candidate(tree)
            run = subprocess.run(
                [sys.executable, "scripts/validate-semantics.py"],
                cwd=tree,
                capture_output=True,
                text=True,
            )
        fails = [l for l in run.stdout.splitlines() if l.startswith("FAIL SC-008")]
        self.assertNotEqual(run.returncode, 0, "precondition: applied tree must not validate clean")
        for n in stated:
            self.assertEqual(n, len(fails), "SC-008 FAIL lines:\n" + "\n".join(fails))


if __name__ == "__main__":
    unittest.main()
