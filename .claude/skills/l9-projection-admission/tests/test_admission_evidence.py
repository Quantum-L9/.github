"""Tests for verify_admission_evidence.py: forged or detached admission evidence is rejected."""

import contextlib
import io
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
import verify_admission_evidence as vae
from test_check_admission_closure import (
    ADMITTED,
    ALL_NAMES,
    CANDIDATE,
    LEDGERS,
    MAKEFILE,
    SOURCES,
    SUBJECT,
    VALIDATOR,
    Repo,
    _Fixture,
    canonical_sources,
)


def fresh(root: Path, *, names=ALL_NAMES, **adr) -> Repo:
    """v1.0.0 admitted in one commit, with ADR-001 shaped by `adr` keyword overrides."""
    root.mkdir(parents=True, exist_ok=True)
    repo = Repo(root)
    repo.git("init", "-q")
    repo.git("config", "user.email", "fixture@example.invalid")
    repo.git("config", "user.name", "fixture")
    for name, text in LEDGERS.items():
        repo.write(f"semantics/{name}", text)
    repo.write("scripts/validate-semantics.py", VALIDATOR)
    repo.write("scripts/exit_code", "0")
    repo.write("Makefile", MAKEFILE)
    repo.admit("v1.0.0", 1, names, **adr)
    repo.commit("admit v1.0.0")
    return repo


class ReleaseAdmission(_Fixture):
    def proof(self, repo=None):
        repo = repo or self.repo
        return vae.release_admission(
            repo.root, cac.Tree(repo.root, "origin/main"), "v1.0.0"
        )

    def forged(self, **adr):
        return self.proof(fresh(self.tmp / "forged", **adr))

    def assert_gap(self, proof, text):
        self.assertEqual(proof["status"], "fail")
        self.assertIn(text, "\n".join(proof["gaps"]))

    def test_genuine_admission_binds_every_field(self):
        proof = self.proof()
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertEqual(proof["schema"], vae.EVIDENCE_SCHEMA)
        self.assertEqual(proof["admission_release"], "v1.0.0")
        self.assertEqual(proof["admission_commit"], self.repo.git("rev-parse", "HEAD"))
        self.assertEqual(
            proof["admitted_semantics_tree"],
            self.repo.git("rev-parse", "HEAD:semantics"),
        )
        self.assertEqual(proof["target_authority_class"], "canonical_global_semantics")
        self.assertEqual(
            proof["authorized_decision_ref"],
            ["Quantum-L9/.github#1", "session_fixture000001"],
        )

    def test_adr_binding_another_tree_is_rejected(self):
        self.assert_gap(
            self.forged(tree="0" * 40), "is not the admission commit's tree"
        )

    def test_adr_binding_no_tree_is_rejected(self):
        self.assert_gap(self.forged(tree="none"), "binds no approved semantics/ tree")

    def test_adr_not_naming_the_release_is_rejected(self):
        self.assert_gap(self.forged(release_row=False), "does not name release v1.0.0")

    def test_adr_without_target_class_is_rejected(self):
        self.assert_gap(self.forged(target_row=False), "target authority class")

    def test_adr_without_decision_reference_is_rejected(self):
        self.assert_gap(
            self.forged(decision_ref=False), "carries no decision reference"
        )

    def test_adr_missing_from_the_index_is_rejected(self):
        self.assert_gap(self.forged(index=False), "not listed in docs/adr/README.md")

    def test_adr_added_after_the_admission_commit_is_rejected(self):
        root = self.tmp / "late"
        root.mkdir()
        repo = Repo(root)
        repo.git("init", "-q")
        repo.git("config", "user.email", "f@example.invalid")
        repo.git("config", "user.name", "f")
        for name, text in LEDGERS.items():
            repo.write(f"semantics/{name}", text)
        repo.write("docs/adr/README.md", "# ADRs\n")
        repo.release("v1.0.0", ADMITTED.format(adr="ADR-001"))
        repo.commit("flip status with no decision record")
        repo.adr(1, "v1.0.0", ALL_NAMES)
        repo.commit("add the ADR afterwards")
        self.assert_gap(self.proof(repo), "existed at the admission commit")

    def test_adr_edited_after_admission_is_rejected(self):
        path = "docs/adr/ADR-001-admit-v1.0.0.md"
        self.repo.write(
            path, self.repo.read(path) + "\nAlso admits l9.projection/sneaky@1.\n"
        )
        self.repo.commit("edit the decision afterwards")
        self.assert_gap(
            self.proof(), "edited or removed on main after the admission commit"
        )

    def test_release_record_edited_after_admission_is_rejected(self):
        base = "docs/semantic-foundation/v1.0.0/RELEASE_VALIDATION.md"
        self.repo.write(base, "rewritten\n")
        self.repo.commit("edit the admitted release")
        self.assert_gap(self.proof(), "release record edited after admission")

    def merged_pull_request(self, *, squash: bool) -> Repo:
        """v1.0.0 admitted on a branch, corrected there, then landed on main.

        The branch flips the release to ADMITTED, then rewords the ADR and rehashes:
        both before the pull request lands, which is when the record takes effect.
        """
        repo = Repo(self.tmp / ("squashed" if squash else "merged"))
        repo.root.mkdir(parents=True)
        repo.git("init", "-q")
        repo.git("config", "user.email", "fixture@example.invalid")
        repo.git("config", "user.name", "fixture")
        for name, text in LEDGERS.items():
            repo.write(f"semantics/{name}", text)
        repo.write("scripts/validate-semantics.py", VALIDATOR)
        repo.write("scripts/exit_code", "0")
        repo.write("Makefile", MAKEFILE)
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "base")
        mainline = repo.git("symbolic-ref", "--short", "HEAD")
        repo.git("checkout", "-q", "-b", "pr")
        name = repo.admit("v1.0.0", 1, ALL_NAMES)
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "flip v1.0.0 to ADMITTED on the branch")
        path = f"docs/adr/{name}"
        repo.write(path, repo.read(path) + "\nWording corrected before merge.\n")
        repo.release("v1.0.0", ADMITTED.format(adr="ADR-001"))
        repo.git("add", "-A")
        repo.git("commit", "-q", "-m", "correct the ADR on the branch")
        repo.git("checkout", "-q", mainline)
        if squash:
            repo.git("merge", "-q", "--squash", "pr")
            repo.git("commit", "-q", "-m", "squash pr")
        else:
            repo.git("merge", "-q", "--no-ff", "-m", "merge pr", "pr")
        repo.git("update-ref", "refs/remotes/origin/main", "HEAD")
        return repo

    def test_pull_request_takes_effect_where_it_lands_on_main(self):
        for squash in (False, True):
            repo = self.merged_pull_request(squash=squash)
            proof = self.proof(repo)
            self.assertEqual(proof["status"], "pass", (squash, proof["gaps"]))
            self.assertEqual(
                proof["admission_commit"], repo.git("rev-parse", "HEAD"), squash
            )

    def test_mainline_edit_after_a_merged_admission_is_rejected(self):
        repo = self.merged_pull_request(squash=False)
        path = "docs/adr/ADR-001-admit-v1.0.0.md"
        repo.write(path, repo.read(path) + "\nAlso admits l9.projection/sneaky@1.\n")
        repo.commit("edit the decision on main after it landed")
        self.assert_gap(
            self.proof(repo), "edited or removed on main after the admission commit"
        )

    def test_named_candidate_without_the_approved_tree_is_rejected(self):
        first = self.repo.git("rev-parse", "HEAD")
        self.repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "z: 1\n")
        self.repo.commit("a different tree")
        tree = self.repo.semantics_tree()
        name = self.repo.adr(
            2, "v1.1.0", ["l9.source/x-model@1"], tree=f"{tree}` (candidate `{first}`)"
        )
        self.repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        self.repo.commit("admit v1.1.0 naming a stale candidate")
        proof = vae.release_admission(
            self.repo.root, cac.Tree(self.repo.root, "origin/main"), "v1.1.0"
        )
        self.assertEqual(proof["adr"], name)
        self.assert_gap(proof, "does not carry the approved semantics/ tree")


class DecisionScope(_Fixture):
    def scope(self, repo, version="v1.0.0", subject=SUBJECT):
        main = cac.Tree(repo.root, "origin/main")
        proof = vae.release_admission(repo.root, main, version)
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        loaded = cac.load_subject(self._subject(subject))
        records = cac.registration(
            cac.Tree(repo.root, proof["admission_commit"]), loaded
        )["records"]
        return vae.decision_scope(repo.root, main, version, proof, loaded, records)

    def test_adr_naming_every_introduced_identity_covers_the_subject(self):
        scope = self.scope(self.repo)
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertIn("projection profile:l9.projection/x@1", scope["introduced"])

    def test_adr_not_naming_the_subject_does_not_establish_admission(self):
        repo = fresh(self.tmp / "silent", names=["L9-X-001"])
        scope = self.scope(repo)
        self.assertEqual(scope["status"], "fail")
        self.assertIn(
            "do not name projection profile:l9.projection/x@1",
            "\n".join(scope["gaps"]),
        )

    def test_pair_and_schemas_are_covered_through_the_projection_profile(self):
        names = [n for n in ALL_NAMES if n != "l9.compose/x@1"]
        scope = self.scope(fresh(self.tmp / "pair", names=names))
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_only_what_the_release_introduced_must_be_named(self):
        self.repo.write(
            "semantics/contracts.yaml",
            LEDGERS["contracts.yaml"].replace("purpose: x", "purpose: revised"),
        )
        self.repo.admit("v1.1.0", 2, ["l9.contract/x@1"])
        self.repo.commit("admit v1.1.0")
        scope = self.scope(self.repo, "v1.1.0")
        self.assertEqual(scope["introduced"], ["contract:l9.contract/x@1"])
        self.assertEqual(scope["predecessor_release"], "v1.0.0")
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_name_matching_respects_identifier_boundaries(self):
        self.assertTrue(vae._names("admits `L9-X-001`.", "L9-X-001"))
        self.assertFalse(vae._names("admits L9-X-0012", "L9-X-001"))
        self.assertFalse(vae._names("admits l9.projection/x@12", "l9.projection/x@1"))


class CommandLine(_Fixture):
    def run_main(self, *extra, subject=SUBJECT):
        return vae.main(
            [
                "--checkout",
                str(self.repo.root),
                "--subject",
                str(self._subject(subject)),
                *extra,
            ]
        )

    def test_established(self):
        self.assertEqual(self.run_main("--release", "v1.0.0"), 0)

    def test_unknown_release_is_unresolved(self):
        self.assertEqual(self.run_main("--release", "v9.9.9"), 2)

    def test_subject_not_registered_at_admission_is_not_established(self):
        subject = {"schema": cac.SUBJECT_SCHEMA, "invariants": ["L9-X-404"]}
        self.assertEqual(self.run_main("--release", "v1.0.0", subject=subject), 1)


class SuccessorLandedFirst(_Fixture):
    """v1.1.0 is admitted after its successor candidate v1.2.0 already landed on main.

    The admission commit's `semantics/` then also carries v1.2.0's unadmitted meaning. The
    evidence binds to the subject: the newest named candidate carrying the approved tree.
    """

    SUBJECT_V11 = {
        "schema": cac.SUBJECT_SCHEMA,
        "canonical_sources": ["l9.source/x-model@1"],
    }

    def build(
        self,
        *,
        successor_edit=None,
        side_candidate=False,
        record_from="candidate",
        account=True,
    ):
        repo = self.repo
        repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n")
        repo.release("v1.1.0", CANDIDATE)
        candidate = repo.commit("candidate v1.1.0")
        approved = repo.git("rev-parse", "HEAD:semantics")
        if side_candidate:
            mainline = repo.git("symbolic-ref", "--short", "HEAD")
            repo.git("checkout", "-q", "-b", "side")
            repo.write("docs/side.md", "a side commit carrying the same tree\n")
            repo.git("add", "-A")
            repo.git("commit", "-q", "-m", "side")
            candidate = repo.git("rev-parse", "HEAD")
            repo.git("checkout", "-q", mainline)
        repo.write("semantics/y_successor.yaml", "y: 1\n")
        if successor_edit:
            path, text = successor_edit
            repo.write(path, text)
        if account:
            repo.release("v1.2.0", CANDIDATE)
        repo.commit("candidate v1.2.0 lands first")
        name = repo.adr(
            2,
            "v1.1.0",
            ["l9.source/x-model@1"],
            tree=f"{approved}` (candidate `{candidate}`)",
        )
        if record_from == "candidate":
            later = {
                p.name: p.read_bytes() for p in (repo.root / "semantics").glob("*.yaml")
            }
            repo.git("checkout", "-q", candidate, "--", "semantics")
            for extra in set(later) - {
                p
                for p in repo.git(
                    "ls-tree", "--name-only", f"{candidate}:semantics"
                ).split()
            }:
                (repo.root / "semantics" / extra).unlink()
            repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
            for fname, data in later.items():
                (repo.root / "semantics" / fname).write_bytes(data)
        else:
            repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        repo.commit("admit v1.1.0")
        self.assertEqual(
            repo.git("rev-parse", "HEAD:semantics") == approved, False, "fixture"
        )
        return name

    def run_main(self):
        path = self.tmp / "subject-v11.json"
        path.write_text(json.dumps(self.SUBJECT_V11), encoding="utf-8")
        with contextlib.redirect_stdout(io.StringIO()):
            return vae.main(
                [
                    "--checkout",
                    str(self.repo.root),
                    "--subject",
                    str(path),
                    "--release",
                    "v1.1.0",
                ]
            )

    def proof(self):
        return vae.release_admission(
            self.repo.root, cac.Tree(self.repo.root, "origin/main"), "v1.1.0"
        )

    def gaps(self, proof):
        return "\n".join(proof["gaps"])

    def test_admission_after_the_successor_landed_passes(self):
        self.build()
        proof = self.proof()
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertNotEqual(proof["subject_commit"], proof["admission_commit"])
        self.assertEqual(self.run_main(), 0)

    def test_closure_admission_covers_the_subject_tree_when_the_successor_landed_first(
        self,
    ):
        # check_admission_closure.admission judges release coverage on the subject tree.
        # The successor also edits a shared ledger (no subject record drifts), so the
        # admission commit's bytes for it differ from the release hash.
        self.build(
            successor_edit=(
                "semantics/canonical_sources.yaml",
                canonical_sources(SOURCES + (("y-successor", "y_successor.yaml"),)),
            )
        )
        subject = cac.load_subject(self._subject(self.SUBJECT_V11))
        head = cac.registration(cac.Tree(self.repo.root, "HEAD"), subject)
        result = cac.admission(self.repo.root, "origin/main", subject, head["records"])
        self.assertEqual(result["status"], "pass", result.get("reason"))
        self.assertEqual(result["release"], "v1.1.0")

    def test_subject_file_changed_after_the_candidate_fails(self):
        self.build(
            successor_edit=(
                "semantics/x_model.yaml",
                LEDGERS["x_model.yaml"] + "value2: 3\n",
            )
        )
        proof = self.proof()
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertEqual(self.run_main(), 1)
        self.assertIn(
            "semantics/x_model.yaml: a file the subject covers changed",
            "\n".join(
                vae.subject_untouched(
                    self.repo.root,
                    self.proof(),
                    cac.load_subject(self._subject(self.SUBJECT_V11)),
                )
            ),
        )

    def test_approved_tree_on_no_ancestor_fails(self):
        self.build(side_candidate=True)
        proof = self.proof()
        self.assertIn("no named candidate that is an ancestor", self.gaps(proof))
        self.assertEqual(self.run_main(), 1)

    def test_inventory_mismatch_at_the_candidate_fails(self):
        self.build(record_from="admission")
        proof = self.proof()
        self.assertIn("with semantics/ of", self.gaps(proof))
        self.assertEqual(self.run_main(), 1)

    def test_change_no_unadmitted_successor_records_fails(self):
        self.build(account=False)
        proof = self.proof()
        self.assertIn("no unadmitted successor release", self.gaps(proof))
        self.assertEqual(self.run_main(), 1)

    def test_subject_unregistered_at_the_admission_commit_fails_closed(self):
        # A standalone caller of subject_untouched must not get an empty result when
        # the subject is no longer registered at the admission commit. Only the shared
        # ledger changes, so no per-file gap can stand in for the registration gap.
        self.build()
        proof = dict(self.proof())
        self.repo.write(
            "semantics/canonical_sources.yaml",
            canonical_sources(tuple(e for e in SOURCES if e[0] != "x-model")),
        )
        proof["admission_commit"] = self.repo.commit("unregister x-model")
        gaps = vae.subject_untouched(
            self.repo.root, proof, cac.load_subject(self._subject(self.SUBJECT_V11))
        )
        self.assertEqual(
            gaps,
            [
                "the subject is not registered at admission commit "
                f"{proof['admission_commit'][:12]}"
            ],
        )


class ProducerChecks(unittest.TestCase):
    def test_strict_const_distinguishes_booleans_from_numbers(self):
        schema = {
            "type": "object",
            "properties": {"flag": {"const": True}, "level": {"enum": [0, 1]}},
        }
        self.assertEqual(
            vae.strict_const_violations({"flag": True, "level": 1}, schema), []
        )
        self.assertTrue(vae.strict_const_violations({"flag": 1}, schema))
        self.assertTrue(vae.strict_const_violations({"level": True}, schema))
        self.assertTrue(
            vae.strict_const_violations(
                [{"flag": 1}], {"type": "array", "items": schema}
            )
        )

    def test_compare_runs(self):
        import tempfile

        root = Path(tempfile.mkdtemp())
        for run, text in (("a", "x"), ("b", "x")):
            (root / run / "receipts").mkdir(parents=True)
            (root / run / "receipts" / "r.json").write_text(text)
            (root / run / "requests").mkdir()
            (root / run / "requests" / "q.yaml").write_text(run)  # names its own root
        self.assertEqual(vae.compare_runs(root / "a", root / "b")["status"], "pass")
        (root / "b" / "receipts" / "r.json").write_text("y")
        self.assertEqual(
            vae.compare_runs(root / "a", root / "b")["differing"], ["receipts/r.json"]
        )
        empty = root / "empty"
        empty.mkdir()
        self.assertEqual(vae.compare_runs(empty, empty)["status"], "fail")

    def test_receipt_must_state_an_empty_unresolved_list_and_complete_coverage(self):
        base = {
            "result": "pass",
            "output": {"ref": "o", "digest": "d"},
            "profile": {"ref": "p", "digest": "e"},
            "inputs": [{"ref": "i"}],
            "verification_basis": {
                "coverage": "complete",
                "unresolved_criteria": [],
                "criteria": {"c": {"status": "pass"}},
            },
        }
        kwargs = {
            "output": base["output"],
            "profile": base["profile"],
            "inputs": base["inputs"],
        }

        def gaps(receipt):
            receipt["receipt_digest"] = vae._self_digest(receipt, "receipt_digest")
            return vae.check_receipt(receipt, "r", **kwargs)

        self.assertEqual(gaps(json.loads(json.dumps(base))), [])
        for mutate in (
            lambda r: r["verification_basis"].pop("unresolved_criteria"),
            lambda r: r["verification_basis"].__setitem__("unresolved_criteria", ["x"]),
            lambda r: r["verification_basis"].__setitem__("coverage", "incomplete"),
            lambda r: r["verification_basis"]["criteria"].__setitem__(
                "c", {"status": "unresolved"}
            ),
            lambda r: r.__setitem__("inputs", [{"ref": "other"}]),
            lambda r: r.__setitem__("result", "unknown"),
        ):
            receipt = json.loads(json.dumps(base))
            mutate(receipt)
            self.assertTrue(gaps(receipt), receipt)


if __name__ == "__main__":
    unittest.main()
