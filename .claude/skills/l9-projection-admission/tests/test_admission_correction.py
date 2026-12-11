"""Governed admission correction (verify_admission_evidence._admission_correction).

An accepted ADR whose status line fails the fail-closed `accepted_adr` check at its admission
commit (here: an unquoted "candidate") may be corrected only through a declared
`## Admission correction` record. These tests build that case on a synthetic repository and
prove the one accepted shape, and that every deviation fails closed.
"""

import hashlib
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
import verify_admission_evidence as vae
from test_check_admission_closure import (
    ADMITTED,
    ALL_NAMES,
    LEDGERS,
    MAKEFILE,
    VALIDATOR,
    Repo,
)

DEFECT = "The candidate is Quantum-L9/.github#9. "
STATUS = (
    "**Status:** Accepted for semantic-foundation v1.0.0. "
    + DEFECT
    + "The owner decided in session `session_fixture000001` (Quantum-L9/.github#1)."
)
NOT_ACCEPTING = "no ADR accepting exactly this version existed at the admission commit"


class AdmissionCorrection(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.repo, self.name, self.admitted = self.defective_admission()
        self.path = f"docs/adr/{self.name}"

    def defective_admission(self):
        repo = Repo(self.tmp / "repo")
        repo.root.mkdir(parents=True)
        repo.git("init", "-q")
        repo.git("config", "user.email", "fixture@example.invalid")
        repo.git("config", "user.name", "fixture")
        for name, text in LEDGERS.items():
            repo.write(f"semantics/{name}", text)
        repo.write("scripts/validate-semantics.py", VALIDATOR)
        repo.write("scripts/exit_code", "0")
        repo.write("Makefile", MAKEFILE)
        name = repo.adr(1, "v1.0.0", ALL_NAMES, status=STATUS)
        path = f"docs/adr/{name}"
        tree = repo.semantics_tree()
        text = repo.read(path).replace(
            STATUS,
            STATUS
            + f"\n\n> ADMIT-SUBJECT v1.0.0 {tree} verify=PASS\n>\n> I admit v1.0.0.",
        )
        repo.write(path, text)
        repo.release("v1.0.0", ADMITTED.format(adr="ADR-001"))
        commit = repo.commit("admit v1.0.0 with a status line that names a candidate")
        return repo, name, commit

    def proof(self):
        return vae.release_admission(
            self.repo.root, cac.Tree(self.repo.root, "origin/main"), "v1.0.0"
        )

    def rehash_adr(self):
        hashes = "docs/semantic-foundation/v1.0.0/HASHES.sha256"
        digest = hashlib.sha256((self.repo.root / self.path).read_bytes()).hexdigest()
        lines = []
        for line in self.repo.read(hashes).splitlines():
            if line.endswith(f"  ./{self.path}"):
                line = f"{digest}  ./{self.path}"
            lines.append(line)
        self.repo.write(hashes, "\n".join(lines) + "\n")

    def correct(
        self,
        *,
        fix_status=True,
        reason="Clerical: the fail-closed check reads the unquoted word as a disclaimer.",
        corrected="Status line: the candidate sentence moved into the body.",
        original=None,
        owner_text=None,
        rehash=True,
    ):
        text = self.repo.read(self.path)
        if fix_status:
            text = text.replace(DEFECT, "")
            text = text.replace(
                "\n## Subject", "\nThe candidate pull request is #9.\n\n## Subject", 1
            )
        if owner_text is not None:
            text = text.replace("> I admit v1.0.0.", owner_text)
        text += (
            "\n## Admission correction\n\n| Field | Value |\n|---|---|\n"
            f"| Original admission commit | `{original or self.admitted}` |\n"
            f"| Corrected lines | {corrected} |\n"
            f"| Reason | {reason} |\n"
        )
        self.repo.write(self.path, text)
        if rehash:
            self.rehash_adr()

    def assert_refused(self, proof, text):
        self.assertEqual(proof["status"], "fail")
        joined = "\n".join(proof["gaps"])
        self.assertIn(NOT_ACCEPTING, joined)
        self.assertIn(text, joined)
        self.assertIsNone(proof["adr"])
        self.assertNotIn("admission_correction", proof)

    # ------------------------------------------------------------------ baseline

    def test_uncorrected_defect_is_refused(self):
        proof = self.proof()
        self.assertEqual(proof["status"], "fail")
        self.assertIn(NOT_ACCEPTING, "\n".join(proof["gaps"]))

    # ------------------------------------------------------------------ positive

    def test_declared_correction_is_accepted_and_reports_both_commits(self):
        self.correct()
        fix = self.repo.commit("correct the ADR-001 status line")
        proof = self.proof()
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertEqual(proof["admission_commit"], self.admitted)
        self.assertEqual(proof["adr"], self.name)
        self.assertEqual(
            proof["admission_correction"]["original_admission_commit"], self.admitted
        )
        self.assertEqual(proof["admission_correction"]["correction_commit"], fix)
        self.assertTrue(proof["admission_correction"]["reason"])
        self.assertEqual(
            proof["admitted_semantics_tree"],
            self.repo.git("rev-parse", f"{self.admitted}:semantics"),
        )

    def test_unrelated_change_outside_the_records_does_not_block(self):
        self.correct()
        self.repo.write("scripts/exit_code", "0\n")
        self.repo.commit("correct the ADR and touch a non-record file")
        self.assertEqual(self.proof()["status"], "pass")

    # ------------------------------------------------------------------ negatives

    def test_owner_text_changed_is_refused(self):
        self.correct(owner_text="> I admit v1.0.0 and more.")
        self.repo.commit("correction that rewrites the owner's words")
        self.assert_refused(self.proof(), "ADMIT-SUBJECT block is absent or changed")

    def test_semantics_tree_changed_is_refused(self):
        self.correct()
        self.repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "z: 1\n")
        self.repo.commit("correction that also changes semantics")
        self.assert_refused(self.proof(), "semantics/ tree changed")

    def test_another_record_changed_is_refused(self):
        self.correct()
        readme = "docs/adr/README.md"
        self.repo.write(readme, self.repo.read(readme) + "- ADR-999: Sneaky\n")
        self.repo.commit("correction that also edits the ADR index")
        self.assert_refused(self.proof(), "records other than")

    def test_release_record_other_than_hashes_changed_is_refused(self):
        self.correct()
        notes = "docs/semantic-foundation/v1.0.0/RELEASE_VALIDATION.md"
        self.repo.write(notes, "rewritten\n")
        self.repo.commit("correction that also rewrites the release record")
        self.assert_refused(self.proof(), "records other than")

    def test_correction_without_reason_is_refused(self):
        self.correct(reason=" ")
        self.repo.commit("correction with no reason")
        self.assert_refused(self.proof(), "states no reason")

    def test_correction_without_corrected_lines_is_refused(self):
        self.correct(corrected=" ")
        self.repo.commit("correction naming no corrected lines")
        self.assert_refused(self.proof(), "names no corrected lines")

    def test_correction_that_is_itself_not_accepted_is_refused(self):
        self.correct(fix_status=False)
        self.repo.commit("correction record without fixing the status line")
        self.assert_refused(self.proof(), "does not accept exactly v1.0.0")

    def test_hashes_not_updated_is_refused(self):
        self.correct(rehash=False)
        self.repo.commit("correction without rehashing the ADR")
        self.assert_refused(self.proof(), "does not hash the corrected bytes")

    def test_correction_of_another_commit_is_ignored(self):
        self.correct(original="0" * 40)
        self.repo.commit("correction naming the wrong admission commit")
        proof = self.proof()
        self.assertEqual(proof["status"], "fail")
        self.assertIn(NOT_ACCEPTING, "\n".join(proof["gaps"]))
        self.assertNotIn("admission_correction", proof)

    def test_two_mainline_edits_are_refused(self):
        self.correct()
        self.repo.commit("correct the ADR")
        self.repo.write(self.path, self.repo.read(self.path) + "\nLater edit.\n")
        self.rehash_adr()
        self.repo.commit("edit the ADR again")
        self.assert_refused(self.proof(), "not exactly one")


if __name__ == "__main__":
    unittest.main()
