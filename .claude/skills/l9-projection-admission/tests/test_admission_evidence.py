"""Tests for verify_admission_evidence.py: forged or detached admission evidence is rejected."""

import contextlib
import io
import json
import re
import subprocess
import sys
import unittest
import unittest.mock
from pathlib import Path
from typing import ClassVar

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
sys.path.insert(0, str(Path(__file__).resolve().parent))

import check_admission_closure as cac
import discover_admission_subject as das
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

    SUBJECT_V11: ClassVar[dict] = {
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
                (
                    "the subject is not registered at admission commit "
                    f"{proof['admission_commit'][:12]}"
                )
            ],
        )


X_SOURCE = "l9.source/y-successor@1"
SOURCES_WITH_X = (*SOURCES, ("y-successor", "y_successor.yaml"))
MANIFEST_WITH_X = (
    "requires:\n  semantic_catalogs: ["
    + ", ".join(p for _, p in SOURCES_WITH_X)
    + "]\n  artifact_schemas: [x_projection.schema.yaml, x_composition.schema.yaml]\n"
)


class _PredecessorChain(_Fixture):
    """Fixture chain for predecessor measurement (F-AUD-01, F-AUD-01b, F-AUD-01c).

    Three sequential admissions with an intervening candidate:
      v1.0.0 admitted; v1.1.0 cut, excluding X (`l9.source/y-successor@1`); the v1.2.0
      candidate introducing X lands on main before v1.1.0 is admitted, so the physical
      v1.1.0 admission commit contains X; then v1.2.0 is admitted.
    Measured from the physical v1.1.0 admission commit, X would look already admitted and
    v1.2.0's decision would never have to name it.
    """

    SUBJECT_V11: ClassVar[dict] = {
        "schema": cac.SUBJECT_SCHEMA,
        "canonical_sources": ["l9.source/x-model@1"],
    }
    SUBJECT_V12: ClassVar[dict] = {
        "schema": cac.SUBJECT_SCHEMA,
        "canonical_sources": [X_SOURCE],
    }

    def admit_v11(
        self,
        *,
        tree_cell=None,
        name_candidate=True,
        before_admission=None,
        binds_physical=False,
        inventoried=False,
    ):
        """v1.1.0 admitted after the v1.2.0 candidate carrying X landed first.

        `binds_physical`: ADR-002 binds the physical admission tree, which carries X,
        instead of the approved candidate tree. `inventoried`: the v1.1.0 record is also
        re-cut over that physical tree, so its inventory verifies there.
        """
        repo = self.repo
        repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n")
        repo.release("v1.1.0", CANDIDATE)
        candidate = repo.commit("candidate v1.1.0, excluding X")
        approved = repo.git("rev-parse", "HEAD:semantics")
        repo.write("semantics/y_successor.yaml", "y: 1\n")
        repo.write(
            "semantics/canonical_sources.yaml", canonical_sources(SOURCES_WITH_X)
        )
        repo.write("semantics/generic_compiler_manifest.yaml", MANIFEST_WITH_X)
        repo.release("v1.2.0", CANDIDATE)
        repo.commit("candidate v1.2.0 introduces X and lands first")
        if binds_physical:
            tree_cell = repo.git("rev-parse", "HEAD:semantics")
        repo.adr(
            2,
            "v1.1.0",
            ["l9.source/x-model@1"],
            tree=tree_cell
            or (
                f"{approved}` (candidate `{candidate}`)" if name_candidate else approved
            ),
        )
        if inventoried:
            repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
            self.v11_admission = repo.commit("admit v1.1.0 over the physical tree")
            self.v11_candidate = candidate
            self.v11_approved = approved
            return
        later = {
            p.name: p.read_bytes() for p in (repo.root / "semantics").glob("*.yaml")
        }
        repo.git("checkout", "-q", candidate, "--", "semantics")
        (repo.root / "semantics/y_successor.yaml").unlink()
        repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        for fname, data in later.items():
            (repo.root / "semantics" / fname).write_bytes(data)
        if before_admission:
            before_admission(repo)
        self.v11_admission = repo.commit("admit v1.1.0")
        self.v11_candidate = candidate
        self.v11_approved = approved

    def admit_v12(self, names):
        self.repo.admit("v1.2.0", 3, names)
        self.v12_admission = self.repo.commit("admit v1.2.0")

    def main(self):
        return cac.Tree(self.repo.root, "origin/main")

    def run_cli(self, version, subject):
        path = self.tmp / f"subject-{version}.json"
        path.write_text(json.dumps(subject), encoding="utf-8")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = vae.main(
                [
                    "--checkout",
                    str(self.repo.root),
                    "--subject",
                    str(path),
                    "--release",
                    version,
                ]
            )
        return code, json.loads(out.getvalue())

    def scope_v12(self):
        main = self.main()
        proof = vae.release_admission(self.repo.root, main, "v1.2.0")
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        subject = cac.load_subject(self._subject(self.SUBJECT_V12))
        reg = cac.registration(
            cac.Tree(self.repo.root, proof["admission_commit"]), subject
        )
        self.assertEqual(reg["status"], "pass", reg.get("gaps"))
        records = reg["records"]
        return vae.decision_scope(
            self.repo.root, main, "v1.2.0", proof, subject, records
        )

    def x_in_physical_v11_admission(self):
        listing = self.repo.git(
            "ls-tree", "--name-only", f"{self.v11_admission}:semantics"
        ).split()
        return "y_successor.yaml" in listing


class PredecessorApprovedSubject(_PredecessorChain):
    """F-AUD-01: a release's delta is measured from its predecessor's approved subject."""

    def test_w1_predecessor_admission_with_successor_landed_first_succeeds(self):
        self.admit_v11()
        self.assertTrue(self.x_in_physical_v11_admission(), "fixture: X not landed")
        proof = vae.release_admission(self.repo.root, self.main(), "v1.1.0")
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertEqual(proof["subject_commit"], self.v11_candidate)
        self.assertEqual(proof["admitted_semantics_tree"], self.v11_approved)
        code, result = self.run_cli("v1.1.0", self.SUBJECT_V11)
        self.assertEqual((code, result["status"]), (0, "pass"), result["gaps"])
        # Still established after the later v1.2.0 admission.
        self.admit_v12([X_SOURCE])
        code, result = self.run_cli("v1.1.0", self.SUBJECT_V11)
        self.assertEqual((code, result["status"]), (0, "pass"), result["gaps"])

    def test_w1_predecessor_state_is_the_approved_subject_not_the_admission_commit(
        self,
    ):
        self.admit_v11()
        self.admit_v12([X_SOURCE])
        prior, prior_commit, tree, refusal, _ = vae._predecessor_state(
            self.repo.root, self.main(), "v1.2.0", self.v12_admission
        )
        self.assertIsNone(refusal)
        self.assertEqual(prior, "v1.1.0")
        # The physical admission commit stays the provenance coordinate.
        self.assertEqual(prior_commit, self.v11_admission)
        self.assertIsNone(tree.read("semantics/y_successor.yaml"))
        self.assertIsNotNone(tree.read("docs/semantic-foundation/v1.1.0/README.md"))

    def test_w2_successor_admission_omitting_x_is_rejected(self):
        self.admit_v11()
        self.admit_v12(["l9.contract/unrelated@1"])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(scope["predecessor_release"], "v1.1.0")
        self.assertIn(f"source:{X_SOURCE}", scope["introduced"])
        self.assertIn(
            f"do not name source:{X_SOURCE}, which v1.2.0 introduced",
            "\n".join(scope["gaps"]),
        )
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (1, "fail"))

    def test_w3_successor_admission_authorizing_x_is_accepted(self):
        self.admit_v11()
        self.admit_v12([X_SOURCE])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertIn(f"source:{X_SOURCE}", scope["introduced"])
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (0, "pass"), result["gaps"])

    def assert_refused(self, reason):
        self.admit_v12([X_SOURCE])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(scope["introduced"], [])
        gaps = "\n".join(scope["gaps"])
        self.assertIn("v1.2.0: refused: predecessor v1.1.0", gaps)
        self.assertIn(reason, gaps)
        # Even a decision naming X is not established against an unresolved predecessor.
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (1, "fail"))

    def test_w4_predecessor_without_a_resolvable_carrier_is_refused(self):
        # The ADR binds the approved tree but names no candidate commit carrying it.
        self.admit_v11(name_candidate=False)
        self.assert_refused("no commit carrying its approved semantics/ tree")

    def test_w4_predecessor_binding_no_tree_is_refused(self):
        self.admit_v11(tree_cell="no tree recorded")
        self.assert_refused("binds no approved semantics/ tree")

    def test_w4_predecessor_subject_inseparable_from_its_admission_commit_is_refused(
        self,
    ):
        # A later semantics/ change at the v1.1.0 admission commit that no successor
        # candidate accounts for: the approved subject cannot be separated from it.
        def stray(repo):
            repo.write("semantics/z_stray.yaml", "z: 1\n")

        self.admit_v11(before_admission=stray)
        self.assert_refused("not separable from its admission commit")


class DiscoveryFromApprovedSubject(_PredecessorChain):
    """Discovery and the closure gate measure from the admitted base's approved subject.

    The ADR-045 shape: v1.1.0 is admitted with approved tree T after the v1.2.0 candidate
    introducing X merged to main, so the v1.1.0 admission commit's semantics/ is not T.
    Measured from that commit, X looks admitted and disappears from the v1.2.0 subject.
    """

    def physical_base_hides_x(self):
        found = das.discover(
            self.repo.root,
            cac.Tree(self.repo.root, self.v11_admission),
            cac.Tree(self.repo.root),
        )
        return X_SOURCE not in found["admission_subjects"]["canonical_sources"]

    def assert_measures_from_approved_subject(self, base):
        self.assertEqual(base["release"], "v1.1.0")
        self.assertEqual(base["admission_commit"], self.v11_admission)
        self.assertEqual(base["subject_commit"], self.v11_candidate)
        self.assertEqual(base["admitted_semantics_tree"], self.v11_approved)
        self.assertIsNone(base["tree"].read("semantics/y_successor.yaml"))
        found = das.discover(self.repo.root, base["tree"], cac.Tree(self.repo.root))
        self.assertEqual(
            found["identities"]["canonical_sources"]["new"], [X_SOURCE], found
        )
        self.assertEqual(found["base_semantics"], self.v11_candidate)

    def test_fixture_admission_commit_carries_the_unadmitted_successor(self):
        self.admit_v11()
        self.assertTrue(self.x_in_physical_v11_admission())
        self.assertTrue(self.physical_base_hides_x())

    def test_automatic_base_reports_the_successor_identity_as_new(self):
        self.admit_v11()
        self.assert_measures_from_approved_subject(
            das.admitted_base(self.repo.root, self.main())
        )

    def test_named_base_reports_the_successor_identity_as_new(self):
        self.admit_v11()
        base = das.named_admitted_base(self.repo.root, self.main(), "v1.1.0")
        self.assertEqual(base["verification_gaps"], [])
        self.assert_measures_from_approved_subject(base)

    def test_command_line_bases_agree_with_the_approved_subject_commit(self):
        self.admit_v11()
        reports = []
        for extra in (
            [],
            ["--admitted-base", "v1.1.0"],
            ["--base", self.v11_candidate],
        ):
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                das.main(["--checkout", str(self.repo.root), *extra])
            reports.append(json.loads(out.getvalue()))
        for report in reports:
            self.assertEqual(
                report["identities"]["canonical_sources"]["new"], [X_SOURCE], report
            )
        self.assertEqual(
            reports[0]["admitted_base"]["subject_commit"], self.v11_candidate
        )
        self.assertEqual(reports[0]["identities"], reports[2]["identities"])
        self.assertEqual(reports[1]["identities"], reports[2]["identities"])

    def candidate_v12_with_invariant(self):
        self.admit_v11()
        self.repo.write(
            "semantics/invariants.yaml",
            self.repo.read("semantics/invariants.yaml")
            + "- id: L9-Y-002\n  statement: y holds\n  scope: global\n  owner: o\n",
        )
        self.candidate("v1.2.0")

    def test_closure_gate_requires_the_successor_identity_in_the_subject(self):
        self.candidate_v12_with_invariant()
        for named in (None, "v1.1.0"):
            report = self.verdict(
                self.subject(invariants=["L9-Y-002"]), admitted_base_version=named
            )
            self.assertEqual(report["verdict"], "REGISTERED", report.get("scope"))
            self.assertEqual(
                report["admitted_base"]["subject_commit"], self.v11_candidate
            )
            self.assertIn(
                f"scope closure: canonical_sources:{X_SOURCE} is new or changed since "
                "the admitted base but omitted from the subject",
                report["scope"]["gaps"],
            )
            complete = self.verdict(
                self.subject(invariants=["L9-Y-002"], canonical_sources=[X_SOURCE]),
                admitted_base_version=named,
            )
            self.assertEqual(
                complete["verdict"], "RELEASED_CANDIDATE", complete.get("scope")
            )

    def test_unresolvable_approved_subject_is_unresolved_not_the_admission_commit(
        self,
    ):
        # The ADR binds the approved tree but names no commit carrying it.
        self.admit_v11(name_candidate=False)
        with self.assertRaisesRegex(cac.InputError, "does not resolve"):
            das.named_admitted_base(self.repo.root, self.main(), "v1.1.0")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = das.main(
                ["--checkout", str(self.repo.root), "--admitted-base", "v1.1.0"]
            )
        self.assertEqual(
            (code, json.loads(out.getvalue())["status"]), (2, "UNRESOLVED")
        )

    def test_verified_base_with_unresolvable_subject_is_unresolved(self):
        self.admit_v11()
        refusal = (None, self.v11_admission, "predecessor v1.1.0: forced", [])
        with (
            unittest.mock.patch.object(
                vae, "_predecessor_subject", return_value=refusal
            ),
            self.assertRaisesRegex(cac.InputError, "does not resolve"),
        ):
            das.admitted_base(self.repo.root, self.main())


class PredecessorRefusalRule(_PredecessorChain):
    """F-AUD-01b: which predecessor failures refuse a successor's measurement.

    Refused only when (i) the predecessor's approved subject does not resolve to one
    commit and tree, or (ii) its release inventory fails at that subject tree. Any other
    failure of the predecessor's own evidence is reported, never refused.
    """

    def test_b_binds_physical_is_refused_via_inventory(self):
        # ADR-002 binds the physical tree carrying X; its record hashes the candidate
        # tree, so the inventory fails at the subject tree (ii).
        self.admit_v11(binds_physical=True)
        own = vae.release_admission(self.repo.root, self.main(), "v1.1.0")
        self.assertEqual(own["subject_commit"], self.v11_admission)
        self.admit_v12([X_SOURCE])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "fail")
        gaps = "\n".join(scope["gaps"])
        self.assertIn("v1.2.0: refused: predecessor v1.1.0", gaps)
        self.assertIn("inventory", gaps)
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (1, "fail"))

    def chain(self, **adr):
        """v1.0.0, then v1.1.0 admitted in place (shaped by `adr`), then v1.2.0 adding X."""
        repo = self.repo
        repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n")
        repo.admit("v1.1.0", 2, ["l9.source/x-model@1"], **adr)
        repo.commit("admit v1.1.0")
        repo.write("semantics/y_successor.yaml", "y: 1\n")
        repo.write(
            "semantics/canonical_sources.yaml", canonical_sources(SOURCES_WITH_X)
        )
        repo.write("semantics/generic_compiler_manifest.yaml", MANIFEST_WITH_X)
        self.admit_v12([X_SOURCE])

    def assert_reported(self, text):
        own = vae.release_admission(self.repo.root, self.main(), "v1.1.0")
        self.assertEqual(own["status"], "fail")
        self.assertIn(text, "\n".join(own["gaps"]))
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertIn(f"source:{X_SOURCE}", scope["introduced"])
        self.assertIn(text, "\n".join(scope["predecessor_findings"]))
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (0, "pass"), result["gaps"])

    def test_b_named_candidate_provenance_mismatch_is_reported_not_refused(self):
        # The v3.39.0 / ADR-036 shape: the approved tree equals the admission tree, and
        # the ADR also names a candidate commit that does not carry it.
        self.repo.write(
            "semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n"
        )
        approved = self.repo.semantics_tree()
        stray = self.repo.git("rev-parse", "HEAD")  # v1.0.0: another tree
        self.chain(tree=f"{approved}` (candidate `{stray}`)")
        self.assert_reported("which does not carry the approved semantics/ tree")

    def test_b_missing_decision_reference_is_reported_not_refused(self):
        self.chain(decision_ref=False)
        self.assert_reported("carries no decision reference")

    def test_b_missing_target_class_is_reported_not_refused(self):
        self.chain(target_row=False)
        self.assert_reported("does not name the target authority class")


class PredecessorCandidateIdentities(_PredecessorChain):
    """F-AUD-01c: an identity in the predecessor's subject is not admitted by being there.

    It counts as already admitted only when an admitted ADR naming it introduced it, or
    when its record value already existed at the declared pre-record baseline. Otherwise
    the successor introduced it and its decision must name it. Applies to new admissions
    only (Q1 = R1): an admission at or before `CRITERION_III_AFTER` keeps its status.
    """

    SUBJECT_V12_WITH_MODEL: ClassVar[dict] = {
        "schema": cac.SUBJECT_SCHEMA,
        "canonical_sources": ["l9.source/x-model@1", X_SOURCE],
    }

    def inventoried_physical(self, names):
        # ADR-002 binds the physical tree carrying X and the v1.1.0 record hashes it, so
        # (i) and (ii) hold and X sits in the predecessor's subject tree, never named.
        self.admit_v11(binds_physical=True, inventoried=True)
        own = vae.release_admission(self.repo.root, self.main(), "v1.1.0")
        self.assertEqual(own["status"], "pass", own["gaps"])
        self.admit_v12(names)
        _, _, tree, refusal, _ = vae._predecessor_state(
            self.repo.root, self.main(), "v1.2.0", self.v12_admission
        )
        self.assertIsNone(refusal)
        self.assertIsNotNone(tree.read("semantics/y_successor.yaml"))

    def test_c_binds_physical_inventoried_omit_is_rejected(self):
        self.inventoried_physical(["l9.contract/unrelated@1"])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "fail")
        self.assertIn(f"source:{X_SOURCE}", scope["introduced"])
        self.assertIn(f"source:{X_SOURCE}", scope["unadmitted_in_predecessor"])
        self.assertIn(
            f"do not name source:{X_SOURCE}, which v1.2.0 introduced",
            "\n".join(scope["gaps"]),
        )
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (1, "fail"))

    def test_c_binds_physical_inventoried_authorize_is_accepted(self):
        self.inventoried_physical([X_SOURCE])
        scope = self.scope_v12()
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertIn(f"source:{X_SOURCE}", scope["introduced"])
        code, result = self.run_cli("v1.2.0", self.SUBJECT_V12)
        self.assertEqual((code, result["status"]), (0, "pass"), result["gaps"])

    def test_c_identity_an_admitted_adr_introduced_stays_admitted(self):
        # x-model changed in v1.1.0, whose ADR-002 names it: v1.2.0 need not name it.
        self.inventoried_physical([X_SOURCE])
        subject = cac.load_subject(self._subject(self.SUBJECT_V12_WITH_MODEL))
        main = self.main()
        proof = vae.release_admission(self.repo.root, main, "v1.2.0")
        records = cac.registration(
            cac.Tree(self.repo.root, proof["admission_commit"]), subject
        )["records"]
        scope = vae.decision_scope(
            self.repo.root, main, "v1.2.0", proof, subject, records
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertNotIn("source:l9.source/x-model@1", scope["introduced"])
        self.assertEqual(
            scope["unadmitted_in_predecessor"],
            [f"source:{X_SOURCE}", f"source_file:{X_SOURCE}"],
        )

    def test_c_admissions_before_the_cutoff_keep_their_status(self):
        # Q1 = R1: an existing admission is not reclassified.
        self.inventoried_physical(["l9.contract/unrelated@1"])
        with unittest.mock.patch.object(vae, "CRITERION_III_AFTER", self.v12_admission):
            scope = self.scope_v12()
        self.assertEqual(scope["status"], "pass", scope["gaps"])
        self.assertEqual(scope["unadmitted_in_predecessor"], [])
        self.assertEqual(scope["criterion_iii"], "not_applicable")


class SuccessorAccountingRefusals(_Fixture):
    """F-AUD-01: malformed, ambiguous or unsupported successor records account for nothing."""

    def build(self, mutate):
        """v1.1.0 cut; v1.2.0 (changing a shared ledger) lands first; v1.1.0 admitted.

        `mutate` edits the successor records in the admission commit's working tree.
        """
        repo = self.repo
        repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n")
        repo.release("v1.1.0", CANDIDATE)
        candidate = repo.commit("candidate v1.1.0")
        approved = repo.git("rev-parse", "HEAD:semantics")
        repo.write("semantics/y_successor.yaml", "y: 1\n")
        repo.write(
            "semantics/canonical_sources.yaml", canonical_sources(SOURCES_WITH_X)
        )
        repo.release("v1.2.0", CANDIDATE)
        repo.commit("candidate v1.2.0 lands first")
        repo.adr(
            2,
            "v1.1.0",
            ["l9.source/x-model@1"],
            tree=f"{approved}` (candidate `{candidate}`)",
        )
        later = {
            p.name: p.read_bytes() for p in (repo.root / "semantics").glob("*.yaml")
        }
        repo.git("checkout", "-q", candidate, "--", "semantics")
        (repo.root / "semantics/y_successor.yaml").unlink()
        repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        for fname, data in later.items():
            (repo.root / "semantics" / fname).write_bytes(data)
        if mutate:
            mutate(repo)
        self.admission = repo.commit("admit v1.1.0")
        self.candidate = candidate

    def gaps(self):
        return vae._successor_accounted(
            self.repo.root,
            cac.Tree(self.repo.root, self.admission),
            "v1.1.0",
            self.candidate,
        )

    def assert_refused(self, mutate, text):
        self.build(mutate)
        gaps = "\n".join(self.gaps())
        self.assertIn(text, gaps)
        proof = vae.release_admission(
            self.repo.root, cac.Tree(self.repo.root, "origin/main"), "v1.1.0"
        )
        self.assertEqual(proof["status"], "fail")
        self.assertIn(text, "\n".join(proof["gaps"]))

    def test_well_formed_successor_accounts(self):
        self.build(None)
        self.assertEqual(self.gaps(), [])

    def test_w5_malformed_successor_hashes_are_refused(self):
        def corrupt(repo):
            path = repo.root / "docs/semantic-foundation/v1.2.0/HASHES.sha256"
            path.write_text(path.read_text() + "not-a-hash  ./semantics/extra.yaml\n")

        self.assert_refused(corrupt, "successor release v1.2.0 has an unreadable")

    def test_w5_duplicate_successor_hash_entry_is_refused(self):
        def duplicate(repo):
            path = repo.root / "docs/semantic-foundation/v1.2.0/HASHES.sha256"
            line = next(
                ln for ln in path.read_text().splitlines() if "canonical_sources" in ln
            )
            path.write_text(path.read_text() + "0" * 64 + "  " + line.split()[1] + "\n")

        self.assert_refused(duplicate, "lists ./semantics/canonical_sources.yaml twice")

    def test_w5_successor_without_hashes_is_refused(self):
        def drop(repo):
            (repo.root / "docs/semantic-foundation/v1.2.0/HASHES.sha256").unlink()

        self.assert_refused(drop, "successor release v1.2.0 has no HASHES.sha256")

    def test_w5_successor_without_a_status_is_refused(self):
        def drop(repo):
            (repo.root / "docs/semantic-foundation/v1.2.0/README.md").unlink()

        self.assert_refused(drop, "successor release v1.2.0 is MISSING")

    def test_w5_conflicting_successor_records_are_ambiguous(self):
        # A second candidate hashes the same changed file at different bytes.
        def conflicting(repo):
            src = repo.root / "docs/semantic-foundation/v1.2.0"
            dst = repo.root / "docs/semantic-foundation/v1.3.0"
            dst.mkdir()
            for f in src.iterdir():
                (dst / f.name).write_bytes(f.read_bytes())
            hashes = dst / "HASHES.sha256"
            hashes.write_text(
                "".join(
                    ("1" * 64 + "  " + ln.split()[1] + "\n")
                    if "canonical_sources" in ln
                    else ln + "\n"
                    for ln in hashes.read_text().splitlines()
                )
            )

        self.assert_refused(conflicting, "the accounting is ambiguous")


class SuccessorChains(_Fixture):
    """F-AUD-01d: successors that modify one path in turn form an ordered chain.

    A path several successors hash at different bytes is accounted for when the
    highest-versioned of them hashes its current bytes and each lower one hashes the
    bytes at its own candidate commit (where its HASHES.sha256 was last written).
    Otherwise the accounting is ambiguous.
    """

    def build(self, mutate=None):
        """v1.1.0 cut; v1.2.0 then v1.3.0 each modify canonical_sources.yaml; v1.1.0
        admitted last. `mutate` edits the admission commit's working tree."""
        repo = self.repo
        repo.write("semantics/x_model.yaml", LEDGERS["x_model.yaml"] + "value2: 2\n")
        repo.release("v1.1.0", CANDIDATE)
        candidate = repo.commit("candidate v1.1.0")
        approved = repo.git("rev-parse", "HEAD:semantics")
        repo.write("semantics/y_successor.yaml", "y: 1\n")
        repo.write(
            "semantics/canonical_sources.yaml", canonical_sources(SOURCES_WITH_X)
        )
        repo.write("semantics/generic_compiler_manifest.yaml", MANIFEST_WITH_X)
        repo.release("v1.2.0", CANDIDATE)
        self.v12_candidate = repo.commit("candidate v1.2.0 modifies the sources")
        repo.write(
            "semantics/canonical_sources.yaml",
            canonical_sources(SOURCES_WITH_X) + "# v1.3.0 note\n",
        )
        repo.release("v1.3.0", CANDIDATE)
        repo.commit("candidate v1.3.0 modifies the sources again")
        repo.adr(
            2,
            "v1.1.0",
            ["l9.source/x-model@1"],
            tree=f"{approved}` (candidate `{candidate}`)",
        )
        later = {
            p.name: p.read_bytes() for p in (repo.root / "semantics").glob("*.yaml")
        }
        repo.git("checkout", "-q", candidate, "--", "semantics")
        (repo.root / "semantics/y_successor.yaml").unlink()
        repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        for fname, data in later.items():
            (repo.root / "semantics" / fname).write_bytes(data)
        if mutate:
            mutate(repo)
        self.admission = repo.commit("admit v1.1.0")
        self.candidate = candidate

    def gaps(self):
        return vae._successor_accounted(
            self.repo.root,
            cac.Tree(self.repo.root, self.admission),
            "v1.1.0",
            self.candidate,
        )

    def hashes_line(self, version, digest_value):
        path = self.repo.root / f"docs/semantic-foundation/{version}/HASHES.sha256"
        path.write_text(
            "".join(
                (digest_value + "  " + ln.split()[1] + "\n")
                if "canonical_sources" in ln
                else ln + "\n"
                for ln in path.read_text().splitlines()
            )
        )

    def test_a8_two_successor_modify_chain_is_accounted(self):
        self.build()
        recorded = {
            v: (
                self.repo.root / f"docs/semantic-foundation/{v}/HASHES.sha256"
            ).read_text()
            for v in ("v1.2.0", "v1.3.0")
        }
        line = [
            next(ln for ln in t.splitlines() if "canonical_sources" in ln)
            for t in recorded.values()
        ]
        self.assertNotEqual(line[0].split()[0], line[1].split()[0], "fixture: no chain")
        self.assertEqual(self.gaps(), [])
        proof = vae.release_admission(
            self.repo.root, cac.Tree(self.repo.root, "origin/main"), "v1.1.0"
        )
        self.assertEqual(proof["status"], "pass", proof["gaps"])

    def test_a8_lower_link_not_hashing_its_own_candidate_is_ambiguous(self):
        self.build(lambda repo: self.hashes_line("v1.2.0", "2" * 64))
        gaps = "\n".join(self.gaps())
        self.assertIn("the accounting is ambiguous", gaps)
        self.assertIn("v1.2.0", gaps)

    def test_a8_highest_link_not_hashing_current_bytes_is_ambiguous(self):
        self.build(lambda repo: self.hashes_line("v1.3.0", "3" * 64))
        self.assertIn("the accounting is ambiguous", "\n".join(self.gaps()))


NUMBER_WORDS = {
    w: i
    for i, w in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ]
    )
}
REPO_ROOT = Path(__file__).resolve().parents[4]
BACKTICKED = re.compile(r"`([^`\s]+)`")


def _unnamed(scope):
    """Introduced keys the decision_scope gaps report as not named."""
    return sorted(
        m.group(1)
        for g in scope["gaps"]
        for m in [re.search(r"do not name (.+?), which ", g)]
        if m
    )


def _unresolved(scope):
    """Introduced keys the decision_scope gaps report as unresolved (ambiguous naming)."""
    return sorted(
        m.group(1)
        for g in scope["gaps"]
        for m in [re.search(r": (\S+?), which \S+ introduced, is unresolved: ", g)]
        if m
    )


def _g_bullets(text):
    """The text of each numbered Decision bullet labelled **G<n> — …**, read verbatim."""
    bullets, current = [], None
    for line in text.splitlines():
        if re.match(r"^\d+\.\s", line):
            current = [line] if re.match(r"^\d+\.\s+\*\*G\d+\b", line) else None
            if current is not None:
                bullets.append(current)
        elif line.startswith("#"):
            current = None
        elif current is not None:
            current.append(line)
    return ["\n".join(b) for b in bullets]


class DecisionLayouts(_Fixture):
    """F-AUD-01e on a fixture: the G<n> decision layout and count-named vocabulary terms."""

    def admit_v11(self, body_for_names, contracts_text=None, terms=()):
        repo = self.repo
        if contracts_text:
            repo.write("semantics/contracts.yaml", contracts_text)
        if terms:
            vocab = LEDGERS["vocabulary.yaml"] + "".join(
                f"  {t}:\n    semantic_class: concept\n    definition: {t}\n"
                for t in terms
            )
            repo.write("semantics/vocabulary.yaml", vocab)
        name = repo.adr(2, "v1.1.0", ["PLACEHOLDER"])
        path = f"docs/adr/{name}"
        text = repo.read(path)
        text = text.replace(
            "Admitted definitions:\n\n- `PLACEHOLDER`\n", body_for_names
        )
        repo.write(path, text)
        repo.release("v1.1.0", ADMITTED.format(adr="ADR-002"))
        repo.commit("admit v1.1.0")

    def scope(self, subject, verified=True):
        main = cac.Tree(self.repo.root, "origin/main")
        proof = vae.release_admission(self.repo.root, main, "v1.1.0")
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        if not verified:
            proof = dict(proof, subject_commit=None)
        loaded = cac.load_subject(
            self._subject({"schema": cac.SUBJECT_SCHEMA, **subject})
        )
        reg = cac.registration(
            cac.Tree(self.repo.root, proof["admission_commit"]), loaded
        )
        self.assertEqual(reg["status"], "pass", reg.get("gaps"))
        return vae.decision_scope(
            self.repo.root, main, "v1.1.0", proof, loaded, reg["records"]
        )

    NEW_CONTRACT = LEDGERS["contracts.yaml"] + (
        "- id: l9.contract/y@1\n  purpose: y\n  scope: global\n"
        "  owner: Quantum-L9/.github\n  source_invariants: [L9-X-001]\n"
    )

    def test_g_bullet_naming_an_exact_id_covers_it(self):
        self.admit_v11(
            "## Decision\n\n1. **G1 — `l9.contract/y@1`.** Admitted.\n",
            contracts_text=self.NEW_CONTRACT,
        )
        scope = self.scope({"contracts": ["l9.contract/y@1"]})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_non_g_decision_bullet_does_not_cover(self):
        self.admit_v11(
            "## Decision\n\n1. **Not in this release.** `l9.contract/y@1` later.\n",
            contracts_text=self.NEW_CONTRACT,
        )
        scope = self.scope({"contracts": ["l9.contract/y@1"]})
        self.assertEqual(_unnamed(scope), ["contract:l9.contract/y@1"])

    def test_g_bullet_outside_the_decision_section_does_not_cover(self):
        self.admit_v11(
            "## Options considered\n\n1. **G1 — `l9.contract/y@1`.** Rejected.\n",
            contracts_text=self.NEW_CONTRACT,
        )
        scope = self.scope({"contracts": ["l9.contract/y@1"]})
        self.assertEqual(_unnamed(scope), ["contract:l9.contract/y@1"])

    def test_count_named_terms_cover_exactly_that_many_introduced_terms(self):
        self.admit_v11(
            "Admitted definitions:\n\n- Two vocabulary terms in "
            "`semantics/vocabulary.yaml`.\n",
            terms=("t_one", "t_two"),
        )
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_count_that_differs_from_the_introduced_terms_covers_none(self):
        # Q3: a mismatched count covers none of them, and is reported as unresolved.
        self.admit_v11(
            "Admitted definitions:\n\n- Three vocabulary terms in "
            "`semantics/vocabulary.yaml`.\n",
            terms=("t_one", "t_two"),
        )
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(_unresolved(scope), ["term:t_one", "term:t_two"])

    # Q3 (operator, 13:50Z): a decision whose verified approved tree and text determine
    # the subject unambiguously names it, by count or by description. Ambiguity is
    # unresolved, never covered.

    G_TWO_TERMS = "## Decision\n\n1. **G1 — subject.** Two vocabulary terms.\n"

    def test_a_g_bullet_count_covers_the_terms_when_the_tree_is_verified(self):
        self.admit_v11(self.G_TWO_TERMS, terms=("t_one", "t_two"))
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_g_bullet_count_differing_from_the_tree_delta_is_unresolved(self):
        # Negative 1: the count does not match the identities in the approved tree delta.
        self.admit_v11(
            "## Decision\n\n1. **G1 — subject.** Three vocabulary terms.\n",
            terms=("t_one", "t_two"),
        )
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(_unresolved(scope), ["term:t_one", "term:t_two"])
        self.assertEqual(_unnamed(scope), [])

    def test_two_count_statements_are_unresolved(self):
        self.admit_v11(
            "Admitted definitions:\n\n- Two vocabulary terms in "
            "`semantics/vocabulary.yaml`.\n\n" + self.G_TWO_TERMS,
            terms=("t_one", "t_two"),
        )
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(_unresolved(scope), ["term:t_one", "term:t_two"])

    def test_a_count_outside_the_decision_section_covers_none(self):
        self.admit_v11(
            "## Options considered\n\n1. **G1 — subject.** Two vocabulary terms.\n",
            terms=("t_one", "t_two"),
        )
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]})
        self.assertEqual(_unnamed(scope), ["term:t_one", "term:t_two"])

    def test_a_g_bullet_count_without_a_verified_tree_covers_none(self):
        self.admit_v11(self.G_TWO_TERMS, terms=("t_one", "t_two"))
        scope = self.scope({"vocabulary_terms": ["t_one", "t_two"]}, verified=False)
        self.assertEqual(_unnamed(scope), ["term:t_one", "term:t_two"])

    SCHEMAS: ClassVar[list] = ["x_projection.schema.yaml", "x_composition.schema.yaml"]

    def revise_schemas(self, *names):
        for name in names:
            self.repo.write(f"semantics/{name}", LEDGERS[name] + "# revised\n")

    def test_a_plural_schema_description_covers_every_changed_schema(self):
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schemas.** The native payload schemas "
            "are the admitted descriptors.\n"
        )
        scope = self.scope({"schemas": self.SCHEMAS})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_singular_schema_description_covers_the_one_changed_schema(self):
        self.revise_schemas("x_projection.schema.yaml")
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schema.** The native payload schema "
            "is the admitted descriptor.\n"
        )
        scope = self.scope({"schemas": ["x_projection.schema.yaml"]})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_singular_schema_description_matching_two_schemas_is_unresolved(self):
        # Negative 2: the description matches more than one candidate.
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schema.** The native payload schema "
            "is the admitted descriptor.\n"
        )
        scope = self.scope({"schemas": self.SCHEMAS})
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(
            _unresolved(scope),
            ["schema:x_composition.schema.yaml", "schema:x_projection.schema.yaml"],
        )

    # F-336-Q3-1 (AUD-322W, comment 7521157678): a description covers only on an
    # affirmative admitting statement. Negation or exclusion is unresolved.

    BOTH_UNRESOLVED: ClassVar[list] = [
        "schema:x_composition.schema.yaml",
        "schema:x_projection.schema.yaml",
    ]

    def assert_schemas_unresolved(self, bullet):
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11("## Decision\n\n" + bullet)
        scope = self.scope({"schemas": self.SCHEMAS})
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(_unresolved(scope), self.BOTH_UNRESOLVED, scope["gaps"])

    def test_witness_1_no_payload_schemas_is_unresolved(self):
        self.assert_schemas_unresolved(
            "1. **G3 — no payload schemas.** No payload schemas are admitted in this "
            "release.\n"
        )

    def test_witness_2_neither_any_payload_schemas_is_unresolved(self):
        self.assert_schemas_unresolved(
            "1. **G3 — scope.** The contract is not admitted, and neither are any "
            "payload schemas.\n"
        )

    def test_payload_schemas_with_an_exception_is_unresolved(self):
        self.assert_schemas_unresolved(
            "1. **G3 — payload schemas.** All payload schemas are admitted except "
            "the composition descriptor.\n"
        )

    def test_payload_schemas_excluding_some_is_unresolved(self):
        self.assert_schemas_unresolved(
            "1. **G3 — payload schemas.** The payload schemas are admitted, excluding "
            "the composition descriptor.\n"
        )

    def test_a_schema_count_differing_from_the_delta_is_unresolved(self):
        self.assert_schemas_unresolved(
            "1. **G3 — payload schemas.** Three native payload schemas are admitted.\n"
        )

    def test_a_schema_count_equal_to_the_delta_covers(self):
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schemas.** The two native payload "
            "schemas are the admitted descriptors.\n"
        )
        scope = self.scope({"schemas": self.SCHEMAS})
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_description_without_an_admitting_statement_covers_none(self):
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schemas.** The payload schemas were "
            "reviewed.\n"
        )
        scope = self.scope({"schemas": self.SCHEMAS})
        self.assertEqual(_unnamed(scope), self.BOTH_UNRESOLVED)

    # F-336-Q3-2 (CTO A51): an exact id named in a sentence that negates or excludes it
    # is unresolved, in a G<n> bullet and in an Admitted-definitions block alike.

    Y = "contract:l9.contract/y@1"

    def exact_scope(self, body):
        self.admit_v11(body, contracts_text=self.NEW_CONTRACT)
        return self.scope({"contracts": ["l9.contract/y@1"]})

    def assert_y_unresolved(self, body):
        scope = self.exact_scope(body)
        self.assertEqual(scope["status"], "fail")
        self.assertEqual(_unresolved(scope), [self.Y], scope["gaps"])

    def test_g_bullet_admitting_all_except_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "## Decision\n\n1. **G1 — contracts.** All contracts are admitted except "
            "`l9.contract/y@1`.\n"
        )

    def test_g_bullet_x_is_not_admitted_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "## Decision\n\n1. **G1 — contracts.** `l9.contract/y@1` is not admitted.\n"
        )

    def test_g_bullet_x_is_admitted_covers_x(self):
        scope = self.exact_scope(
            "## Decision\n\n1. **G1 — contracts.** `l9.contract/y@1` is admitted.\n"
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_admitted_definitions_all_except_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- All contracts, except `l9.contract/y@1`.\n"
        )

    def test_admitted_definitions_x_is_not_admitted_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- `l9.contract/y@1` is not admitted.\n"
        )

    def test_admitted_definitions_x_is_admitted_covers_x(self):
        scope = self.exact_scope(
            "Admitted definitions:\n\n- `l9.contract/y@1` is admitted.\n"
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    # F-336-Q3-2a (CTO A56): the Admitted-definitions block admits by its heading, so it
    # refuses an identity only explicitly: a negated admission verb in the identity's
    # clause, or an exclusion word before its code span. A negation about another
    # property of the change ("retired with no successor") refuses nothing.

    def test_admitted_definitions_adr_041_line_covers_x(self):
        # ADR-041:21 verbatim, with the subject's identity in place of the source id.
        scope = self.exact_scope(
            "Admitted definitions:\n\n- Canonical source content changed by this release "
            "(the Claude Code surface correction):\n"
            "  - `l9.contract/y@1` (`semantics/surface_registry.yaml`): "
            "`claude-code-desktop` and `claude-code-ide` retired with no successor; "
            "`claude-code-mobile` superseded with "
            "`successor_refs: [l9.surface-registry/global@1#claude-code-web]`; alias "
            "`claude-mobile` canonicalizes to `claude-code-web`; aliases `claude-desktop` "
            "and `claude-ide` keep their retired coordinates; the "
            "`historical_surface_alias` definition covers aliases of superseded and "
            "retired surfaces; the `claude-code-cli` and `claude-code-web` descriptions "
            "state their bounds. All eleven surface ids stay registered.\n"
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_admitted_definitions_all_admitted_except_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- All admitted except `l9.contract/y@1`.\n"
        )

    def test_admitted_definitions_admitted_excluding_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- Admitted, excluding `l9.contract/y@1`.\n"
        )

    def test_admitted_definitions_exclusion_after_x_does_not_refuse_x(self):
        scope = self.exact_scope(
            "Admitted definitions:\n\n- `l9.contract/y@1`, without a predecessor "
            "version.\n"
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    # A56a (AUD-322W fw3 X3): the inflected exclusion forms exclude too.

    def test_g_bullet_decision_excludes_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "## Decision\n\n1. **G1 — contracts.** All contracts are admitted; the "
            "decision excludes `l9.contract/y@1`.\n"
        )

    def test_admitted_definitions_decision_excludes_x_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- All contracts admitted; the decision excludes "
            "`l9.contract/y@1`.\n"
        )

    def test_admitted_definitions_x_excluded_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- Contracts admitted, with one excluded: "
            "`l9.contract/y@1`.\n"
        )

    # F-336-Q3-2b (CTO A58, AUD-322W Y5-Y8): in the Admitted-definitions block an
    # exclude-form after the identity refuses it, and a negation refuses with any word of
    # the admission family (admit*, admission, release, include*, part of).

    def test_admitted_definitions_excluded_from_this_admission_leaves_x_unresolved(
        self,
    ):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- `l9.contract/y@1` is excluded from this admission.\n"
        )

    def test_admitted_definitions_excluded_from_what_this_release_admitted_leaves_x_unresolved(
        self,
    ):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- `l9.contract/y@1` is excluded from what this release admitted.\n"
        )

    def test_admitted_definitions_parenthesised_excluded_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- `l9.contract/y@1` (excluded).\n"
        )

    def test_admitted_definitions_not_part_of_this_release_leaves_x_unresolved(self):
        self.assert_y_unresolved(
            "Admitted definitions:\n\n- `l9.contract/y@1` is not part of this release.\n"
        )

    def test_a_negating_word_inside_an_identifier_is_not_a_negation(self):
        # `no-op` inside a code span is part of a name, not a negation of the sentence.
        scope = self.exact_scope(
            "## Decision\n\n1. **G1 — contracts.** `l9.contract/y@1` is admitted "
            "beside `l9.no-op/none@1`.\n"
        )
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_schema_description_without_a_verified_tree_covers_none(self):
        self.revise_schemas(*self.SCHEMAS)
        self.admit_v11(
            "## Decision\n\n1. **G3 — payload schemas.** The native payload schemas "
            "are the admitted descriptors.\n"
        )
        scope = self.scope({"schemas": self.SCHEMAS}, verified=False)
        self.assertEqual(
            _unnamed(scope),
            ["schema:x_composition.schema.yaml", "schema:x_projection.schema.yaml"],
        )

    CONTRACTS_SUBJECT: ClassVar[dict] = {
        "canonical_sources": ["l9.source/contracts@1"],
        "contracts": ["l9.contract/y@1"],
    }

    def test_a_ledger_file_whose_every_change_is_named_is_covered(self):
        self.admit_v11(
            "## Decision\n\n1. **G1 — `l9.contract/y@1`.** Admitted.\n",
            contracts_text=self.NEW_CONTRACT,
        )
        scope = self.scope(self.CONTRACTS_SUBJECT)
        self.assertEqual(scope["status"], "pass", scope["gaps"])

    def test_a_ledger_file_with_an_unnamed_change_is_not_covered(self):
        self.admit_v11(
            "## Decision\n\n1. **G1 — `l9.contract/y@1`.** Admitted.\n",
            contracts_text=self.NEW_CONTRACT
            + (
                "- id: l9.contract/z@1\n  purpose: z\n  scope: global\n"
                "  owner: Quantum-L9/.github\n  source_invariants: [L9-X-001]\n"
            ),
        )
        scope = self.scope(self.CONTRACTS_SUBJECT)
        self.assertEqual(_unnamed(scope), ["source_file:l9.source/contracts@1"])

    def test_a_ledger_file_without_a_verified_tree_is_not_covered(self):
        self.admit_v11(
            "## Decision\n\n1. **G1 — `l9.contract/y@1`.** Admitted.\n",
            contracts_text=self.NEW_CONTRACT,
        )
        scope = self.scope(self.CONTRACTS_SUBJECT, verified=False)
        self.assertEqual(_unnamed(scope), ["source_file:l9.source/contracts@1"])


class RealHistoryDecisionLayouts(unittest.TestCase):
    """F-AUD-01e on the repository's own history (ADR-029, ADR-030, ADR-031).

    Each admitted release's complete delta is discovered against its predecessor state
    and run through decision_scope. The expected names are read from each ADR's text at
    test time, never typed in. Fails closed: missing history is an error, not a skip.
    """

    scopes: ClassVar[dict] = {}

    @classmethod
    def scope(cls, version):
        if version not in cls.scopes:
            main = cac.Tree(REPO_ROOT, "HEAD")
            proof = vae.release_admission(REPO_ROOT, main, version)
            commit = proof["admission_commit"]
            prior = vae._predecessor_state(REPO_ROOT, main, version, commit)
            discovery = das.discover(REPO_ROOT, prior[2], cac.Tree(REPO_ROOT, commit))
            doc = das.subject_document(discovery)
            subject = {k: doc.get(k, []) for k in (*cac.ITEM_KINDS, "revisions")}
            reg = cac.registration(cac.Tree(REPO_ROOT, commit), subject)
            scope = vae.decision_scope(
                REPO_ROOT, main, version, proof, subject, reg["records"]
            )
            adr = (REPO_ROOT / "docs/adr" / proof["adr"]).read_text(encoding="utf-8")
            cls.scopes[version] = (scope, adr)
        return cls.scopes[version]

    @classmethod
    def setUpClass(cls):
        subprocess.run(
            ["git", "-C", str(REPO_ROOT), "cat-file", "-e", "a4bb4618d516^{commit}"],
            check=True,
        )

    def assert_g_ids_named(self, version, expected_in_text):
        scope, adr = self.scope(version)
        named = {
            ident for bullet in _g_bullets(adr) for ident in BACKTICKED.findall(bullet)
        }
        self.assertIn(expected_in_text, named, "ADR text no longer carries the id")
        introduced_named = [
            k for k in scope["introduced"] if k.partition(":")[2] in named
        ]
        self.assertTrue(introduced_named, "no G-named identity was introduced")
        self.assertEqual(
            sorted(set(introduced_named) & set(_unnamed(scope))), [], scope["gaps"]
        )
        return introduced_named

    def test_adr030_g_layout_names_its_exact_ids(self):
        named = self.assert_g_ids_named("v3.33.0", "L9-GT-001")
        self.assertIn("invariant:L9-GT-001", named)

    def test_adr031_g_layout_names_its_exact_ids(self):
        self.assert_g_ids_named(
            "v3.34.0", "l9.contract/strategic-value-interaction-composition@1"
        )

    def test_adr029_eleven_vocabulary_terms_are_named(self):
        scope, adr = self.scope("v3.32.0")
        match = re.search(
            r"^- (\w+) vocabulary terms in `semantics/vocabulary\.yaml`",
            vae._admitted_block(adr),
            re.MULTILINE,
        )
        self.assertIsNotNone(match, "ADR-029 no longer states a term count")
        count = NUMBER_WORDS[match.group(1).lower()]
        terms = [k for k in scope["introduced"] if k.startswith("term:")]
        self.assertEqual(len(terms), count)
        self.assertEqual(sorted(set(terms) & set(_unnamed(scope))), [])


class RealHistoryCriterionIII(unittest.TestCase):
    """F-AUD-01c on real history: what a new admission must name, measured at v3.47.0.

    `architecture_patterns` was introduced unnamed at v3.32.0 (F-HIST-01, identity 8);
    `L9-AUTH-001` already existed at the v3.27.0 baseline; `L9-GT-001` was introduced by
    v3.33.0, whose ADR-030 names it in Decision G1. Reads the repository's own history.
    """

    SUBJECT: ClassVar[dict] = {
        "canonical_sources": ["l9.source/architecture-patterns@1"],
        "invariants": ["L9-AUTH-001", "L9-GT-001"],
    }

    def test_only_the_never_admitted_identity_is_reclassified(self):
        # Fails closed: missing history is an error, not a skip.
        # HEAD is the tree under test, as in RealHistoryDecisionLayouts: in a pull_request
        # or merge_group run it is the merge commit whose first parent is main, so the
        # history read is main plus the change under test. `origin/main` there is the
        # base without the change, which no corrective change could ever pass.
        main = cac.Tree(REPO_ROOT, "HEAD")
        self.assertIn("v3.47.0", cac.release_versions(main))
        tree, _, refusal, _ = vae._predecessor_subject(REPO_ROOT, main, "v3.47.0")
        self.assertIsNone(refusal)
        subject = {k: self.SUBJECT.get(k, []) for k in (*cac.ITEM_KINDS, "revisions")}
        records = cac.registration(tree, subject)["records"]
        try:
            found, gaps = vae._unadmitted_in_predecessor(
                REPO_ROOT, main, "v99.0.0", subject, records, []
            )
        except cac.InputError as exc:
            # Exact condition: a release on this history has its decision packet on main and
            # its admission evidence pending delivery, and this run has no live reader. What
            # a new admission must name cannot be measured past an unresolved release, and
            # no fixture stands in for the repository's own history. Removal trigger: the
            # release's envelope lands under docs/semantic-foundation/admission-evidence/
            # (verify_released.py --require-evidence fails the workflow until it does).
            # Any other failure, including any other unresolved state, still errors.
            if "(evidence_pending)" not in str(exc):
                raise
            self.skipTest(f"admission evidence pending delivery: {exc}")
        self.assertEqual(gaps, [])
        self.assertEqual(found, ["source_file:l9.source/architecture-patterns@1"])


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


from _invocation import load_tests  # noqa: F401  one invocation per test

if __name__ == "__main__":
    unittest.main()


class RealHistoryCandidateFirstAdmission(unittest.TestCase):
    """v3.61.0 was admitted candidate-first: its semantics reached main in #425 with v3.62.0
    stacked into the same merge, so its admission commit (the merge of #432) also carries
    v3.62.0's unadmitted files. Its release record is inventoried against the subject the
    owner approved, not against that merge's tree. Reads the repository's own history."""

    def test_the_release_record_is_proven_against_the_approved_subject(self):
        main = cac.Tree(REPO_ROOT, "HEAD")
        self.assertIn("v3.61.0", cac.release_versions(main))
        proof = vae.release_admission(REPO_ROOT, main, "v3.61.0")
        self.assertEqual(proof["status"], "pass", proof["gaps"])
        self.assertEqual(
            proof["subject_commit"], "f1fec711258a6ae96342bf62823ab464441a84c1"
        )
        self.assertNotEqual(proof["subject_commit"], proof["admission_commit"])
        self.assertEqual(
            proof["admitted_semantics_tree"],
            "35c11222edf24ab3407a56178f44a068c4c48fe8",
        )
        # The admission commit's own tree is not the approved one: inventoried there, the
        # record would name v3.62.0's files as gaps.
        merged = cac.git_out(
            REPO_ROOT, "rev-parse", f"{proof['admission_commit']}:semantics"
        )
        self.assertNotEqual(merged, proof["admitted_semantics_tree"])
        direct = cac.release_inventory(
            cac.Tree(REPO_ROOT, proof["admission_commit"]), "v3.61.0"
        )
        self.assertNotEqual(direct["status"], "pass")
