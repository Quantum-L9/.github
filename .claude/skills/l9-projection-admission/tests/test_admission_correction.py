"""Governed admission correction (verify_admission_evidence._admission_correction).

An accepted ADR whose status line fails the fail-closed `accepted_adr` check at its admission
commit (here: an unquoted "candidate") may be corrected only through a declared
`## Admission correction` record. These tests build that case on a synthetic repository and
prove the one accepted shape, and that every deviation fails closed. Every decision field is
read from the admitted bytes, so a correction cannot rewrite one (FND-L3 F1/F2).
"""

import hashlib
import shutil
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path
from typing import ClassVar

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

PRODUCTION_PINS = tuple(vae.PINNED_CORRECTIONS)
HEAD40 = "a" * 40
SENTENCE = f"The candidate is Quantum-L9/.github#9, head `{HEAD40}`."
# The admitted status line uses only the closed residual forms (FND-A115), in ADR-047's
# order, with the pointer where ADR-047 carried it.
ACCEPT = "**Status:** Accepted for semantic-foundation v1.0.0."
CONFIRMED = (
    "On 2026-12-11 the repository owner confirmed admission for the exact subject "
    f"`ADMIT-SUBJECT v1.0.0 {'b' * 40} sha256:{'c' * 64} verify=PASS`."
)
RELAYED = (
    "The decision was relayed verbatim from the operator by the Master CTO session "
    "`session_01fixturemaster000000001` at 2026-12-11T02:03Z, and by the Foundation CTO "
    "session `session_01fixturefoundation00001` (`[FND-A46]`) to the session that wrote "
    "this record."
)
TAKES_EFFECT = (
    "As the decision states, it takes effect upon the operator-approved merge of "
    "ADR-001 following successful final qualification."
)
EFFECT = (
    "This record is in force only from the `main` commit that merges the "
    "finalization pull request adding it."
)
REQUIRED = (
    "It is the explicit decision record that "
    "`semantics/authority_model.yaml#admission_rules` requires."
)
WROTE = "The owner wrote:"


def status_line(*, extra="", accept=ACCEPT, pointer=SENTENCE, **swap):
    """An admitted status line from the closed forms; `extra` is inserted after the
    pointer, and `swap` replaces a form by name."""
    forms = {
        "confirmed": CONFIRMED,
        "relayed": RELAYED,
        "takes_effect": TAKES_EFFECT,
        "effect": EFFECT,
        "required": REQUIRED,
        "wrote": WROTE,
    }
    forms.update(swap)
    parts = [
        accept,
        forms["confirmed"],
        forms["relayed"],
        pointer,
        extra,
        forms["takes_effect"],
        forms["effect"],
        forms["required"],
        forms["wrote"],
    ]
    return " ".join(p for p in parts if p)


STATUS = status_line()
GRAMMAR = "residual sentence outside the provenance allow-grammar"
CORRECTED = f'Status line: the sentence "{SENTENCE}" moved, verbatim, into the body.'
REASON = "Clerical: the fail-closed check reads the unquoted word as a disclaimer."
NOT_ACCEPTING = "no ADR accepting exactly this version existed at the admission commit"
SHAPE = "changed beyond removing the sentences the record names"


class AdmissionCorrection(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        # Test seam (FND-A128): the verifier reads only its committed PINNED_CORRECTIONS;
        # each fixture swaps in a list pinning its own admission. A test that clears the
        # list, or restores PRODUCTION_PINS, sees exactly what production would.
        self.pins = []
        patcher = unittest.mock.patch.object(vae, "PINNED_CORRECTIONS", self.pins)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.repo, self.name, self.admitted = self.defective_admission()
        self.path = f"docs/adr/{self.name}"

    def defective_admission(
        self, status=STATUS, root="repo", *, quote_extra="", pin_sentence=SENTENCE
    ):
        repo = Repo(self.tmp / root)
        repo.root.mkdir(parents=True)
        repo.git("init", "-q")
        repo.git("config", "user.email", "fixture@example.invalid")
        repo.git("config", "user.name", "fixture")
        for name, text in LEDGERS.items():
            repo.write(f"semantics/{name}", text)
        repo.write("scripts/validate-semantics.py", VALIDATOR)
        repo.write("scripts/exit_code", "0")
        repo.write("Makefile", MAKEFILE)
        name = repo.adr(1, "v1.0.0", ALL_NAMES, status=status)
        path = f"docs/adr/{name}"
        tree = repo.semantics_tree()
        text = repo.read(path).replace(
            status,
            status
            + f"\n\n> ADMIT-SUBJECT v1.0.0 {tree} verify=PASS\n>\n> I admit v1.0.0."
            + quote_extra,
        )
        repo.write(path, text)
        repo.release("v1.0.0", ADMITTED.format(adr="ADR-001"))
        commit = repo.commit("admit v1.0.0 with a status line that names a candidate")
        self.pins[:] = [
            {
                "adr_path": path,
                "admission_commit": commit,
                "admitted_blob_sha256": hashlib.sha256(
                    (repo.root / path).read_bytes()
                ).hexdigest(),
                "relocated_sentence_sha256": hashlib.sha256(
                    pin_sentence.encode("utf-8")
                ).hexdigest(),
            }
        ]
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
        reason=REASON,
        corrected=CORRECTED,
        original=None,
        edit=None,
        rehash=True,
    ):
        """The declared correction; `edit(text)` tampers with it before it is written."""
        text = self.repo.read(self.path)
        if fix_status:
            text = text.replace(f"{SENTENCE} ", "", 1)
            text = text.replace("\n## Subject", f"\n{SENTENCE}\n\n## Subject", 1)
        if edit is not None:
            text = edit(text)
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
        # Decision fields come from the admitted bytes.
        self.assertEqual(
            proof["authorized_decision_ref"],
            [
                "Quantum-L9/.github#9",
                "session_01fixturefoundation00001",
                "session_01fixturemaster000000001",
            ],
        )

    def test_correction_in_two_commits_is_judged_cumulatively(self):
        self.correct(rehash=False)
        self.repo.commit("correct the ADR")
        self.rehash_adr()
        self.repo.commit("rehash the corrected ADR")
        self.assertEqual(self.proof()["status"], "pass", self.proof()["gaps"])

    def test_unrelated_change_outside_the_records_does_not_block(self):
        self.correct()
        self.repo.write("scripts/exit_code", "0\n")
        self.repo.commit("correct the ADR and touch a non-record file")
        self.assertEqual(self.proof()["status"], "pass", self.proof()["gaps"])

    # ------------------------------------------------------------------ negatives

    def test_decision_reference_changed_is_refused(self):  # FND-L3 F1
        self.correct(
            edit=lambda t: t.replace(
                "session_01fixturemaster000000001", "session_01fixtureforged000000001"
            )
        )
        self.repo.commit("correction that rewrites the decision reference")
        self.assert_refused(self.proof(), SHAPE)

    def test_target_authority_changed_is_refused(self):  # FND-L3 F2
        self.correct(
            edit=lambda t: t.replace("The owner holds it.", "Delegated to an agent.")
        )
        self.repo.commit("correction that rewrites the target authority")
        self.assert_refused(self.proof(), "changed or removed")

    def test_release_cell_changed_is_refused(self):
        self.correct(
            edit=lambda t: t.replace(
                "| Release | Semantic Foundation **v1.0.0** |",
                "| Release | Semantic Foundation **v1.0.0** and v9.9.9 |",
            )
        )
        self.repo.commit("correction that widens the release cell")
        self.assert_refused(self.proof(), "changed or removed")

    def test_tree_cell_changed_is_refused(self):
        tree = self.repo.git("rev-parse", f"{self.admitted}:semantics")
        self.correct(edit=lambda t: t.replace(tree, "0" * 40))
        self.repo.commit("correction that rebinds the approved tree")
        self.assert_refused(self.proof(), "changed or removed")

    def test_status_word_changed_beyond_the_relocation_is_refused(self):
        self.correct(edit=lambda t: t.replace("relayed verbatim", "relayed", 1))
        self.repo.commit("correction that rewords the status line")
        self.assert_refused(self.proof(), SHAPE)

    def test_relocated_sentence_reworded_is_refused(self):
        self.correct(
            edit=lambda t: t.replace(
                f"\n{SENTENCE}\n", "\nThe candidate pull request is #9.\n", 1
            )
        )
        self.repo.commit("correction that rewords the relocated sentence")
        self.assert_refused(self.proof(), "lines added beyond the relocated sentences")

    def test_line_added_beyond_the_relocation_is_refused(self):
        self.correct(edit=lambda t: t + "\nAlso admits l9.projection/sneaky@1.\n")
        self.repo.commit("correction that adds a line")
        self.assert_refused(self.proof(), "lines added beyond the relocated sentences")

    def test_two_adrs_declaring_one_correction_is_refused(self):
        self.correct()
        copy = "docs/adr/ADR-002-admit-v1.0.0-copy.md"
        self.repo.write(copy, self.repo.read(self.path))
        self.repo.commit("two ADRs declare the same correction")
        self.assert_refused(self.proof(), "not exactly one")

    def test_owner_text_changed_is_refused(self):
        self.correct(edit=lambda t: t.replace("> I admit v1.0.0.", "> I admit more."))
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

    def test_correction_quoting_no_sentence_is_refused(self):
        self.correct(corrected="Status line: a sentence moved into the body.")
        self.repo.commit("correction quoting no sentence")
        self.assert_refused(self.proof(), "quotes no relocated sentence")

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

    def test_word_removed_as_a_fragment_is_refused(self):  # FND-L4 F-A5
        self.correct(
            corrected=CORRECTED + ' And "only".',
            edit=lambda t: t.replace("in force only from", "in force from", 1),
        )
        self.repo.commit("correction that drops 'only' from the effective-date clause")
        self.assert_refused(
            self.proof(), "'only' is not a candidate-provenance pointer"
        )

    def test_sentence_fragment_relocation_is_refused(self):  # FND-L3 L1
        fragment = "to the session that wrote this record."
        self.correct(
            corrected=CORRECTED + f' And "{fragment}".',
            edit=lambda t: t.replace(f" {fragment}", "", 1).replace(
                "\n## Subject", f"\n{fragment}\n\n## Subject", 1
            ),
        )
        self.repo.commit("correction that relocates a fragment of a sentence")
        self.assert_refused(self.proof(), "may be relocated")

    def test_relocation_inside_the_table_is_refused(self):  # FND-L3 L2
        self.correct(
            edit=lambda t: t.replace(
                f"\n{SENTENCE}\n\n## Subject", "\n## Subject", 1
            ).replace("|---|---|\n", f"|---|---|\n{SENTENCE}\n", 1)
        )
        self.repo.commit("correction that places the sentence inside the table")
        self.assert_refused(self.proof(), "is not its own paragraph")

    def test_relocation_inside_the_quote_is_refused(self):  # FND-L3 L2
        self.correct(
            edit=lambda t: t.replace(
                f"\n{SENTENCE}\n\n## Subject", "\n## Subject", 1
            ).replace("> I admit v1.0.0.\n", f"> I admit v1.0.0.\n{SENTENCE}\n", 1)
        )
        self.repo.commit("correction that continues the owner's quote")
        self.assert_refused(self.proof(), "is not its own paragraph")

    def test_line_ending_conversion_is_refused(self):  # FND-L3 L3
        self.correct(edit=lambda t: t.replace("\n", "\r\n"))
        self.repo.commit("correction that converts the ADR to CRLF")
        self.assert_refused(self.proof(), SHAPE)

    # ------------------------------------------- FND-D8: substantive sentences never move

    # One actual denial, withdrawal or disclaimer per NOT_ACCEPTED word class. Each makes
    # the admitted status line fail `accepted_adr`; relocating it out of the status line
    # would make the corrected line accept, so it must never count as a correction.
    DENIALS: ClassVar[dict] = {
        "not accepted": "This candidate is not accepted until the owner confirms it.",
        "withdrawn": "This decision is withdrawn by the owner.",
        "pending": "Admission is pending the owner's final merge.",
        "not admitted": "The release is not admitted yet.",
        "does not admit": "This record does not admit the release.",
        "superseded": "This decision is superseded by a later record.",
        "candidate as disclaimer": "It remains a candidate.",
    }

    def relocate_out_of_status(self, sentence):
        """A repository whose admitted status line carries `sentence`, then a correction
        that relocates exactly that sentence in the otherwise accepted shape."""
        status = status_line(pointer=sentence)
        root = "r-" + "".join(c if c.isalnum() else "-" for c in sentence)[:40]
        self.repo, self.name, self.admitted = self.defective_admission(
            status, root, pin_sentence=sentence
        )
        self.path = f"docs/adr/{self.name}"
        text = self.repo.read(self.path).replace(f"{sentence} ", "", 1)
        text = text.replace("\n## Subject", f"\n{sentence}\n\n## Subject", 1)
        text += (
            "\n## Admission correction\n\n| Field | Value |\n|---|---|\n"
            f"| Original admission commit | `{self.admitted}` |\n"
            f'| Corrected lines | Status line: the sentence "{sentence}" moved into '
            "the body. |\n"
            f"| Reason | {REASON} |\n"
        )
        self.repo.write(self.path, text)
        self.rehash_adr()
        self.repo.commit("relocate a substantive sentence out of the status line")
        return self.proof()

    def test_relocating_a_denial_never_establishes_admission(self):
        for word_class, sentence in self.DENIALS.items():
            with self.subTest(word_class):
                proof = self.relocate_out_of_status(sentence)
                self.assert_refused(proof, "carries non-acceptance semantics")

    def test_relocating_an_acceptance_sentence_is_refused(self):
        sentence = "The owner confirmed this admission in session two."
        self.correct(
            corrected=CORRECTED + f' And "{sentence}".',
        )
        self.repo.commit("correction quoting an acceptance sentence")
        self.assert_refused(self.proof(), "carries acceptance or admission semantics")

    def test_provenance_pointer_without_a_head_is_refused(self):
        bare = "The candidate is Quantum-L9/.github#9."
        self.correct(corrected=f'Status line: the sentence "{bare}" moved.')
        self.repo.commit("correction quoting a pointer outside the grammar")
        self.assert_refused(self.proof(), "may be relocated")

    # FND-L3 F-D8-1: the pointer is the only thing relocated, but the admitted status
    # line also carries a denial the fail-closed NOT_ACCEPTED vocabulary lacks. Lifting
    # the pointer must not expose that denial as an acceptance.
    LEFT_BEHIND: ClassVar[dict] = {
        "rescinded": "The owner has rescinded this decision.",
        "revoked": "Admission was revoked on review.",
        "rejected": "The owner rejected this release.",
        "void": "This admission is void.",
        "annulled": "The owner annulled this decision.",
        "retracted": "This decision was retracted.",
        "cancelled": "The admission was cancelled.",
        "no longer in force": "This decision is no longer in force.",
    }

    def residual_refused(self, status, root, text=GRAMMAR):
        """Relocate only the pointer out of `status`; the residual must be refused."""
        self.repo, self.name, self.admitted = self.defective_admission(status, root)
        self.path = f"docs/adr/{self.name}"
        self.correct()
        self.repo.commit(
            "relocate only the pointer from a residual outside the grammar"
        )
        proof = self.proof()
        self.assert_refused(proof, text)
        return proof

    # FND-A115: the residual is judged by a closed allow-grammar; any sentence outside it
    # fails closed whatever its words, and the deny-list still fires as defence in depth.
    def test_pointer_relocation_never_exposes_a_denial(self):
        for word, denial in self.LEFT_BEHIND.items():
            with self.subTest(word):
                root = "d-" + "".join(c if c.isalnum() else "-" for c in word)
                proof = self.residual_refused(status_line(extra=denial), root)
                self.assertIn("still carries non-acceptance", "\n".join(proof["gaps"]))

    def test_denial_outside_every_word_list_is_refused_by_the_grammar(self):
        proof = self.residual_refused(
            status_line(extra="This admission is moot."), "g-moot"
        )
        self.assertNotIn("still carries non-acceptance", "\n".join(proof["gaps"]))

    def test_extra_sentence_is_refused(self):
        self.residual_refused(status_line(extra="Reviewed by the owner."), "g-extra")

    def test_subject_of_another_version_is_refused(self):
        self.residual_refused(
            status_line(confirmed=CONFIRMED.replace("v1.0.0", "v9.9.9")),
            "g-version",
            "names version v9.9.9, not v1.0.0",
        )

    def test_takes_effect_naming_another_adr_is_refused(self):
        self.residual_refused(
            status_line(takes_effect=TAKES_EFFECT.replace("ADR-001", "ADR-002")),
            "g-adr",
            "names ADR-002, not this record",
        )

    def test_missing_accepting_sentence_is_refused(self):
        self.residual_refused(
            status_line(accept="**Status:** Recorded for semantic-foundation v1.0.0."),
            "g-accept",
            "form 1) is not present exactly once, first",
        )

    def test_admitted_residual_of_adr_047_is_in_the_grammar(self):
        """The real ADR-047 status line at its admission commit, minus the pointer."""
        residual = (
            "**Status:** Accepted for semantic-foundation v3.56.0. On 2026-12-11 the "
            "repository owner confirmed admission for the exact subject `ADMIT-SUBJECT "
            "v3.56.0 8c8de16a2547f3cb7df86d148dd919ae66d487c7 sha256:a7a15350aa62bc975b"
            "a70bd06bd5fe3fac909fbf8ea4c7a55aba3784f848c963 verify=PASS`. The decision "
            "was relayed verbatim from the operator by the Master CTO session "
            "`session_01X2K62Gh7V5LnmLoJUTdmBV` at 2026-12-11T02:03Z, and by the "
            "Foundation CTO session `session_01X2K62JEPCnCdPGWqxz7JPJ` (`[FND-A46]`) to "
            "the session that wrote this record. As the decision states, it takes "
            "effect upon the operator-approved merge of ADR-047 following successful "
            "final qualification. This record is in force only from the `main` commit "
            "that merges the finalization pull request adding it. It is the explicit "
            "decision record that `semantics/authority_model.yaml#admission_rules` "
            "requires. The owner wrote:"
        )
        self.assertEqual(
            vae._residual_grammar_gaps(
                residual, "v3.56.0", "ADR-047-autonomy-activation.md"
            ),
            [],
        )
        self.assertTrue(
            vae._residual_grammar_gaps(residual, "v3.57.0", "ADR-047-x.md"),
        )
        self.assertTrue(
            vae._residual_grammar_gaps(residual, "v3.56.0", "ADR-048-x.md"),
        )

    # FND-A122 hardening (FND-L4's four permissive cases).

    def test_session_id_outside_the_real_format_is_refused(self):
        for label, bad in {
            "fnd-l4 revoked": "session_REVOKEDbyOWNER0000000000",
            "no 01 prefix": "session_fixturemaster00000000001",
            "too long": "session_01fixturemaster000000001x",
            "too short": "session_01fixturemaster00000001",
        }.items():
            with self.subTest(label):
                self.residual_refused(
                    status_line(
                        relayed=RELAYED.replace("session_01fixturemaster000000001", bad)
                    ),
                    "s-" + label.replace(" ", "-"),
                )

    def test_denial_inside_a_session_id_is_refused(self):
        smuggled = "session_01REVOKEDbyOWNER00000000"
        self.assertRegex(smuggled, f"^{vae._SESSION}$")
        proof = self.residual_refused(
            status_line(
                relayed=RELAYED.replace("session_01fixturemaster000000001", smuggled)
            ),
            "s-smuggled",
            "master value 'session_01REVOKEDbyOWNER00000000' carries non-acceptance",
        )
        self.assertNotIn(GRAMMAR, "\n".join(proof["gaps"]))

    def test_impossible_calendar_values_are_refused(self):
        self.residual_refused(
            status_line(confirmed=CONFIRMED.replace("2026-12-11", "2026-99-99")),
            "c-date",
            "date '2026-99-99' is not a real calendar value",
        )
        self.residual_refused(
            status_line(relayed=RELAYED.replace("T02:03Z", "T25:61Z")),
            "c-time",
            "timestamp '2026-12-11T25:61Z' is not a real calendar value",
        )

    def test_forms_out_of_canonical_order_are_refused(self):
        self.residual_refused(
            status_line(takes_effect=EFFECT, effect=TAKES_EFFECT),
            "o-swap",
            "out of the canonical form order",
        )

    def test_duplicated_form_is_refused(self):
        self.residual_refused(
            status_line(effect=f"{EFFECT} {EFFECT}"),
            "o-dup",
            "(form 5) is repeated or out of the canonical form order",
        )
        self.assertIn(
            "form 1) is not present exactly once, first",
            "\n".join(
                vae._residual_grammar_gaps(
                    f"{ACCEPT} {ACCEPT} {EFFECT}", "v1.0.0", "ADR-001-x.md"
                )
            ),
        )

    # FND-A128: pinned targets (primary), the admitted-bytes denial scan (defence in
    # depth) and ASCII-only placeholders. FND-L3's F-OUT and F-SID witnesses included.

    PINNED_GAP = "correction target not pinned"
    ADMITTED_DENIAL_GAP = "the admitted ADR carries non-acceptance semantics"

    def pointer_only(self, status=STATUS, root="p", *, quote_extra=""):
        """A pointer-only relocation of a fresh admission; the fixture pins it."""
        self.repo, self.name, self.admitted = self.defective_admission(
            status, root, quote_extra=quote_extra
        )
        self.path = f"docs/adr/{self.name}"
        self.correct()
        self.repo.commit("relocate only the pointer")
        return self.proof

    def test_unpinned_but_otherwise_perfect_record_is_refused(self):
        self.correct()
        self.repo.commit("correct the ADR")
        self.assertEqual(self.proof()["status"], "pass", self.proof()["gaps"])
        self.pins[:] = []
        self.assert_refused(self.proof(), f"{self.PINNED_GAP}: {self.path}")
        self.pins[:] = PRODUCTION_PINS
        self.assert_refused(self.proof(), "is on no entry of PINNED_CORRECTIONS")

    def test_pinned_path_with_a_wrong_blob_digest_is_refused(self):
        self.correct()
        self.repo.commit("correct the ADR")
        self.pins[0] = dict(self.pins[0], admitted_blob_sha256="0" * 64)
        self.assert_refused(self.proof(), f"{self.PINNED_GAP}: the admitted bytes")

    def test_pinned_record_relocating_another_sentence_is_refused(self):
        self.correct()
        self.repo.commit("correct the ADR")
        self.pins[0] = dict(self.pins[0], relocated_sentence_sha256="0" * 64)
        self.assert_refused(self.proof(), f"{self.PINNED_GAP}: the relocated sentences")

    def test_production_pins_cover_only_adr_047(self):
        self.assertEqual(len(PRODUCTION_PINS), 1)
        pin = PRODUCTION_PINS[0]
        self.assertTrue(pin["adr_path"].startswith("docs/adr/ADR-047-"))
        self.assertEqual(
            pin["admission_commit"], "8dfbd788cd76d92ee2861ddd891815f8237baaea"
        )
        sentence = (
            "The candidate is Quantum-L9/.github#358, head "
            "`5bf26f004e10ac94a59ad84281ad4205775bffa9`."
        )
        self.assertEqual(
            pin["relocated_sentence_sha256"],
            hashlib.sha256(sentence.encode("utf-8")).hexdigest(),
        )

    # FND-L3 F-OUT: a denial present at admission, outside the status line.
    F_OUT: ClassVar[dict] = {
        "void in body": "\n\nThis admission is void.",
        "revoke in quote": "\n> I revoke this admission.",
        "null in quote": "\n> This admission is null.",
    }

    def test_denial_outside_the_status_line_is_refused(self):
        for label, extra in self.F_OUT.items():
            with self.subTest(label):
                proof = self.pointer_only(
                    root="o-" + label.replace(" ", "-"), quote_extra=extra
                )
                self.assert_refused(proof(), self.ADMITTED_DENIAL_GAP)
                self.pins[:] = PRODUCTION_PINS
                self.assert_refused(proof(), self.PINNED_GAP)

    # FND-L3 F-SID: correctly shaped ids that spell a denial.
    F_SID: ClassVar[tuple] = (
        "session_01THISADMISSIONISNULL000",
        "session_01OWNERDENIEDTHISRECORD0",
    )

    def test_session_id_spelling_a_denial_is_refused(self):
        for sid in self.F_SID:
            with self.subTest(sid):
                self.assertRegex(sid, f"^{vae._SESSION}$")
                status = status_line(
                    relayed=RELAYED.replace("session_01fixturemaster000000001", sid)
                )
                proof = self.pointer_only(status, "i-" + sid[-12:])
                self.assert_refused(proof(), f"master value {sid!r}")
                self.pins[:] = PRODUCTION_PINS
                self.assert_refused(proof(), self.PINNED_GAP)

    def test_non_ascii_digits_are_refused(self):
        for label, status in {
            "fullwidth date": status_line(
                confirmed=CONFIRMED.replace("2026-12-11", "２０２６-１２-１１")
            ),
            "arabic-indic timestamp": status_line(
                relayed=RELAYED.replace("T02:03Z", "T٠٢:٠٣Z")
            ),
            "fullwidth version": status_line(
                accept=ACCEPT.replace("v1.0.0", "v１.0.0")
            ),
            "arabic-indic relay tag": status_line(
                relayed=RELAYED.replace("FND-A46", "FND-A٤٦")
            ),
        }.items():
            with self.subTest(label):
                self.residual_refused(status, "u-" + label.replace(" ", "-"))

    def test_later_edit_after_the_correction_is_refused(self):
        self.correct()
        self.repo.commit("correct the ADR")
        self.repo.write(self.path, self.repo.read(self.path) + "\nLater edit.\n")
        self.rehash_adr()
        self.repo.commit("edit the ADR again")
        self.assert_refused(self.proof(), "holds more than its record table")


if __name__ == "__main__":
    unittest.main()


from _invocation import load_tests  # noqa: F401  one invocation per test
