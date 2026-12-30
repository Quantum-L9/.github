#!/usr/bin/env python3
"""The projection-admission tests that replay this repository's own admitted releases.

They run in `make test` (ops/validate-starters.sh), which Core runs every night, and never on a
pull request, in the merge queue or on a push (founder decision 2026-12-26: validate only what
the change brings in). A settled release cannot change under a pull request: its packet and its
evidence are bytes main already carries, checked when they landed. What a pull request can break
is the checker, and .claude/skills/l9-projection-admission/tests covers its logic on fixtures.

Each release is evaluated once in this whole run: every test shares one reuse scope and one
GitHub reader (``default_github``; a call with ``github=None`` would decide a release a second
time whenever HEAD is main). That reader reaches nothing, so a release is ADMITTED here only
from its committed evidence. Reads the full history; a missing commit is an error, never a
skip.

    python3 ops/test-admission-history.py
"""

from __future__ import annotations

import collections
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any, ClassVar
from unittest import mock

sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / ".claude/skills/l9-projection-admission/scripts"
    ),
)
sys.path.insert(
    0,
    str(
        Path(__file__).resolve().parents[1]
        / ".claude/skills/l9-projection-admission/tests"
    ),
)

import admission_runtime
import check_admission_closure as cac
import discover_admission_subject as das
import verify_admission_evidence as vae
from runtime.test_admission_runtime import (
    _GIT_ENV,
    ADMITTING_READER,
    V357,
    V357_COMMIT,
    V357_TREE,
    V357_UNION,
    _git,
    _github,
    _packet,
    runtime,
)
from test_admission_evidence import _unnamed
from test_check_admission_closure import REAL_CI_EVIDENCE, REAL_CI_REQUIREMENT

REPO = Path(__file__).resolve().parents[1]
REPO_ROOT = REPO
SKILL = REPO / ".claude/skills/l9-projection-admission"
SCRIPTS = SKILL / "scripts"


def setUpModule() -> None:
    """One invocation and one reader for the run; GitHub is unreachable throughout.

    A release of this checkout decided twice at the same revisions fails the run.
    """
    seen: collections.Counter[tuple[Any, ...]] = collections.Counter()
    real = admission_runtime._evaluate_release

    def counted(checkout: Path, version: str, **kwargs: Any) -> Any:
        verdict = real(checkout, version, **kwargs)
        # An unresolved release is asked again on purpose: its evidence may arrive.
        known = verdict.status != admission_runtime.UNRESOLVED
        if known and Path(checkout).resolve() == REPO:
            at = (kwargs.get("main_ref") or admission_runtime.MAIN_REF, kwargs["ref"])
            commits = [r and admission_runtime._commit_of(REPO, r) for r in at]
            seen[(version, *commits)] += 1
        return verdict

    def once_each() -> None:
        repeated = {key: n for key, n in seen.items() if n > 1}
        if repeated:
            raise AssertionError(f"releases evaluated more than once: {repeated}")

    unittest.addModuleCleanup(once_each)

    def unreachable(self: Any, path: str) -> bytes:
        raise admission_runtime.EvidenceUnavailable(
            admission_runtime.EVIDENCE_UNAVAILABLE, f"this run reads no GitHub: {path}"
        )

    unittest.enterModuleContext(cac.reuse_scope())
    unittest.enterModuleContext(
        mock.patch.object(admission_runtime.RestGitHub, "_fetch", unreachable)
    )
    unittest.enterModuleContext(
        mock.patch.object(admission_runtime, "_evaluate_release", counted)
    )


# --------------------------------------------------------------------------- evidence


class RealEvidence(unittest.TestCase):
    """The captured evidence of the released successors verifies offline, GitHub unreadable."""

    def test_released_successors_admit_offline(self) -> None:
        rt = runtime()
        captured = sorted((REPO / rt.EVIDENCE_DIR).glob("v*.json"))
        self.assertTrue(captured, "no captured admission evidence in the tree")

        for path in captured:
            version = path.stem
            verdict = rt.evaluate_release(
                REPO,
                version,
                github=rt.default_github(checkout=REPO),
                main_ref="HEAD",
                ref="HEAD",
            )
            self.assertEqual(verdict.status, rt.ADMITTED, (version, verdict))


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
BACKTICKED = re.compile(r"`([^`\s]+)`")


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

    def test_an_unadmitted_successors_adr_is_not_counted(self):
        """v3.65.0 was admitted (#488) after v3.66.0's ADR-061 had landed (#478)."""
        main = cac.Tree(REPO_ROOT, "HEAD")
        tree, commit, refusal, _ = vae._predecessor_subject(REPO_ROOT, main, "v3.65.0")
        self.assertIsNone(refusal)
        merged = cac.Tree(REPO_ROOT, commit).listdir("docs/adr")
        self.assertEqual(
            sorted(set(merged) - set(tree.listdir("docs/adr"))),
            ["ADR-061-compositional-product-realization.md"],
        )


# --------------------------------------------------------------------------- release status


# The first main commit on which v3.45.0 is the newest release (it carries the v3.45.0
# record and the PR #280 change after it). Pinned so this regression stays valid after a
# newer release is admitted: on a later main, admitted_base would select that release.
PINNED_MAIN = "d0d292721046cc5e6e5083ee798aa652728d9af1"


def _pinned_tree() -> cac.Tree:
    present = subprocess.run(
        ["git", "-C", str(REPO), "cat-file", "-e", f"{PINNED_MAIN}^{{commit}}"],
        capture_output=True,
        check=False,
    )
    if present.returncode != 0:
        raise AssertionError(
            f"{PINNED_MAIN} must be fetched with full history for this regression"
        )
    return cac.Tree(REPO, PINNED_MAIN)


class RealTree(unittest.TestCase):
    """The v3.45.0 case on this repository's own release records, at a pinned main."""

    def test_v3_45_0_readme_is_admitted(self) -> None:
        tree = _pinned_tree()
        self.assertEqual(cac.release_versions(tree)[-1], "v3.45.0")
        self.assertEqual(cac.release_status(tree, "v3.45.0"), "ADMITTED")
        self.assertEqual(cac.release_status(tree, "v3.44.0"), "ADMITTED")
        self.assertEqual(cac.release_status(tree, "v3.43.0"), "CANDIDATE")

    def test_every_release_record_resolves(self) -> None:
        # HEAD, not the pin: a release record added later must also resolve. A commit, not
        # the working copy, so each release's verdict is the one this run already reached.
        tree = cac.Tree(REPO, "HEAD")
        # One more state is a resolution, not an error: a release whose decision packet main
        # carries while its admission evidence is pending delivery (no envelope in the tree,
        # no live reader). It is reported typed, UNRESOLVED (evidence_pending), and only for
        # that release. Any other unresolved release still fails here.
        for version in cac.release_versions(tree):
            try:
                status = cac.release_status(tree, version)
            except cac.InputError as exc:
                self.assertIn(f"UNRESOLVED {version} (evidence_pending)", str(exc))
                continue
            self.assertIn(status, ("ADMITTED", "CANDIDATE", "NOT_ADMITTED"), version)

    def test_named_admitted_base_resolves_to_v3_45_0(self) -> None:
        base = das.named_admitted_base(REPO, _pinned_tree(), "v3.45.0")
        self.assertEqual(base["release"], "v3.45.0")
        self.assertIsNotNone(base["admission_commit"])

    def test_v3_45_0_is_considered_before_any_older_base(self) -> None:
        # At the pin v3.45.0 is the newest release, so admitted_base must try it first;
        # any fallback to an older base is recorded in `tried`, never silent.
        base = das.admitted_base(REPO, _pinned_tree())
        if base["release"] != "v3.45.0":
            self.assertEqual(base["tried"][0]["release"], "v3.45.0", base["tried"])
            self.assertEqual(base["release"], "v3.44.0", base)


# A main commit after the v3.48.0 admission record (#335) merged. The v3.49.0 candidate
# (#315) merged before it, so the v3.48.0 admission commit 575ed15 carries v3.49.0's
# unadmitted semantics/; ADR-045 approves the tree of 62055483 only.
PINNED_V3_48_MAIN = "fd9b3b90e6df972c5e860bfb6f86b633179cf3b0"
V3_48_ADMISSION = "575ed15e534530ae9f94af3b50fbdd37a12535dc"
V3_48_SUBJECT = "62055483679ba84c9dc94a375a351f70e01a5939"
V3_48_TREE = "13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3"


class RealApprovedSubjectBase(unittest.TestCase):
    """ADR-045 on this repository: the base is v3.48.0's approved subject, not 575ed15."""

    def setUp(self) -> None:
        present = subprocess.run(
            [
                "git",
                "-C",
                str(REPO),
                "cat-file",
                "-e",
                f"{PINNED_V3_48_MAIN}^{{commit}}",
            ],
            capture_output=True,
            check=False,
        )
        if present.returncode != 0:
            raise AssertionError(
                f"{PINNED_V3_48_MAIN} must be fetched with full history for this check"
            )
        self.main = cac.Tree(REPO, PINNED_V3_48_MAIN)

    def test_named_and_automatic_bases_measure_from_the_approved_subject(self) -> None:
        candidate = cac.Tree(REPO, PINNED_V3_48_MAIN)
        for base in (
            das.named_admitted_base(REPO, self.main, "v3.48.0"),
            das.admitted_base(REPO, self.main),
        ):
            self.assertEqual(
                (base["release"], base["admission_commit"], base["subject_commit"]),
                ("v3.48.0", V3_48_ADMISSION, V3_48_SUBJECT),
            )
            self.assertEqual(base["admitted_semantics_tree"], V3_48_TREE)
            found = das.discover(REPO, base["tree"], candidate)
            self.assertEqual(
                found["identities"]["projection_profiles"]["new"],
                [
                    "l9.projection/auditor-execution@2",
                    "l9.projection/strategic-planner-value@2",
                ],
            )
            self.assertEqual(
                found["identities"]["composition_profiles"]["new"],
                ["l9.compose/strategic-planner-value@2"],
            )
            self.assertIn(
                "port_obligation_ir.schema.yaml", found["identities"]["schemas"]["new"]
            )


# --------------------------------------------------------------------------- closure


def _real_prerequisites():
    """The real repository history and producer, or the reason they are unavailable.

    These tests need commits c6ee11d (the v3.28.0 admission) and 9488d8f in this
    repository's object store, an l9-semantic-compiler-engine git checkout
    (L9_SEMANTIC_COMPILER_SRC, else a sibling of this checkout), node and make for the local
    gates (`make validate`, `make check`; the full suite is CI evidence), and
    PyYAML. A synthetic fixture cannot stand in: the point is the real ADR, release history
    and producer. Absent prerequisites are reported as skips, never as passes.
    """
    here = REPO
    for sha in ("c6ee11d", "9488d8f", "453701a"):
        if (
            subprocess.run(
                ["git", "-C", str(here), "cat-file", "-e", f"{sha}^{{commit}}"],
                capture_output=True,
                check=False,
            ).returncode
            != 0
        ):
            return None, None, f"commit {sha} is not in {here}"
    engine = Path(
        os.environ.get(
            "L9_SEMANTIC_COMPILER_SRC", here.parent / "l9-semantic-compiler-engine"
        )
    )
    if not (engine / "src" / "l9_semantic_compiler").is_dir():
        return None, None, f"no l9-semantic-compiler-engine checkout at {engine}"
    if shutil.which("node") is None or shutil.which("make") is None:
        return None, None, "the local make gates need node and make"
    return here, engine, None


class RealRepository(unittest.TestCase):
    """The known admitted pair stays usable; staged candidates are never reported admitted."""

    @classmethod
    def setUpClass(cls):
        cls.here, cls.engine, reason = _real_prerequisites()
        if reason:
            raise unittest.SkipTest(reason)
        cls.tmp = Path(tempfile.mkdtemp())

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.tmp, ignore_errors=True)

    def clone_at(self, sha):
        root = self.tmp / f"clone-{sha}"
        if not root.exists():
            subprocess.run(
                ["git", "clone", "-q", str(self.here), str(root)], check=True
            )
            subprocess.run(
                ["git", "-C", str(root), "checkout", "-q", "--detach", sha], check=True
            )
        return root

    def subject(self, **items):
        path = self.tmp / "subject.json"
        path.write_text(json.dumps({"schema": cac.SUBJECT_SCHEMA, **items}))
        return cac.load_subject(path)

    def test_admitted_authority_resolution_pair_is_downstream_usable(self):
        root = self.clone_at("9488d8f")
        report = cac.evaluate(
            root,
            self.subject(
                projection_profiles=["l9.projection/authority-resolution@1"],
                composition_profiles=["l9.compose/authority-resolution@1"],
                schemas=[
                    "authority_resolution_projection.schema.yaml",
                    "authority_resolution_composition.schema.yaml",
                ],
            ),
            "9488d8f",
            self.engine,
            self.tmp / "out",
            # The full suite at 9488d8f is proven by GitHub's records of the real run that
            # executed `make test` (ops/validate-starters.sh) on that commit, not re-run here.
            ci_evidence=cac.load_ci_evidence(REAL_CI_EVIDENCE),
            ci_requirement=REAL_CI_REQUIREMENT,
        )
        # Recorded data, labeled as such; without it the obligation would stay unresolved.
        self.assertTrue(report["ci_verification"]["recorded"])
        self.assertEqual(report["ci_verification"]["status"], "satisfied")
        self.assertEqual(
            report["verdict"], "DOWNSTREAM_USABLE", json.dumps(report, indent=1)[:4000]
        )
        self.assertEqual(report["admission"]["release"], "v3.28.0")
        self.assertEqual(
            report["admission"]["evidence"]["admitted_semantics_tree"],
            "7c6f35ddc701e6913c78054745e1e2179775299f",
        )
        self.assertEqual(
            report["downstream"]["verification"]["verified_projections"], 4
        )
        self.assertEqual(
            report["downstream"]["verification"]["verified_compositions"], 1
        )

    def test_staged_sv_invariant_is_not_admitted_on_main(self):
        root = self.clone_at("9488d8f")
        report = cac.evaluate(root, self.subject(invariants=["L9-SV-001"]), "9488d8f")
        self.assertEqual(report["verdict"], "INCOMPLETE")

    def test_candidate_only_profile_is_never_admitted_before_its_release(self):
        # 453701a: the v3.28.0 pair qualified as a candidate, before ADR-025 admitted it.
        root = self.clone_at("453701a")
        report = cac.evaluate(
            root,
            self.subject(projection_profiles=["l9.projection/authority-resolution@1"]),
            "453701a",
        )
        self.assertNotIn(report["verdict"], ("ADMITTED", "DOWNSTREAM_USABLE"))
        self.assertEqual(report["admission"]["status"], "fail")


# --------------------------------------------------------------------------- runtime


class PinnedLegacyReader(unittest.TestCase):
    """T6 and W3: history through the pinned legacy reader, byte for byte."""

    def test_t6_history_is_byte_identical_through_the_pinned_legacy_reader(
        self,
    ) -> None:
        rt = runtime()
        pin = rt.LEGACY_READER_PIN
        for rel, sha in pin["files"].items():
            raw = subprocess.run(
                ["git", "-C", str(REPO), "show", f"{pin['commit']}:{rel}"],
                check=True,
                capture_output=True,
            ).stdout
            self.assertEqual(hashlib.sha256(raw).hexdigest(), sha, rel)
        for version in rt.admitted_versions_at_or_below_cutover(REPO):
            before = rt.legacy_evidence(REPO, version, reader="pinned")
            after = rt.evaluate_release(
                REPO, version, github=rt.default_github(checkout=REPO), ref="HEAD"
            ).evidence_bytes
            self.assertEqual(before, after, version)

    def test_w3_v3_56_0_replays_byte_identically_against_the_admitting_reader(
        self,
    ) -> None:
        """W3: the wired pipeline reproduces v3.56.0 exactly as main's reader at its admission.

        The reference is verify_admission_evidence as it stood at main 34616cf4, where v3.56.0
        verified ADMITTED, extracted from git (never the working copy) and run through the same
        driver; same status, subject digest and evidence record, byte for byte.
        """
        rt = runtime()
        with tempfile.TemporaryDirectory() as tmp:
            for rel in rt.LEGACY_READER_PIN["files"]:
                raw = subprocess.run(
                    ["git", "-C", str(REPO), "show", f"{ADMITTING_READER}:{rel}"],
                    check=True,
                    capture_output=True,
                ).stdout
                (Path(tmp) / Path(rel).name).write_bytes(raw)
            reference = subprocess.run(
                [
                    sys.executable,
                    str(SCRIPTS / "legacy_reader_driver.py"),
                    tmp,
                    str(REPO),
                    rt.MAIN_REF,
                    "v3.56.0",
                ],
                check=True,
                capture_output=True,
            ).stdout
        verdict = rt.evaluate_release(
            REPO, "v3.56.0", github=rt.default_github(checkout=REPO), ref="HEAD"
        )
        self.assertEqual(verdict.status, "ADMITTED")
        self.assertEqual(json.loads(reference)["status"], "pass")
        self.assertEqual(verdict.evidence_bytes, reference)


V357_FIXTURE_IR = "16ca9937353cc5518a2cf6098146ff3f3036137264777e92a9d346020c1941c5"
V357_CNV17 = "28c9e9dfcf64a35c7d529489aef11fc0db7b8b2818f649325c0661b8d917584a"
PRE_V356_COMMIT = "02ee4b1508cb52b630dab62f192b501eea2d86ac"


class CompleteSubjectDigest(unittest.TestCase):
    """The complete-subject gate, unrecorded, on the repository's own history."""

    def setUp(self) -> None:
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.main = _git(REPO, "rev-parse", runtime().MAIN_REF)

    def _clone(self, digest: str) -> tuple[Path, str]:
        """A shared clone of the repository whose v3.57.0 record carries a packet.

        The packet lands in a commit on top of #369's merge (never in the repository under
        test); main's history is the repository's own ``origin/main``.
        """
        clone = Path(tempfile.mkdtemp(dir=self.root)) / "clone"
        _git(
            self.root,
            "clone",
            "--quiet",
            "--shared",
            "--no-checkout",
            str(REPO),
            str(clone),
        )
        _git(clone, "update-ref", f"refs/remotes/{runtime().MAIN_REF}", self.main)
        subject = self._subject(digest)
        blob = subprocess.run(
            ["git", "-C", str(clone), "hash-object", "-w", "--stdin"],
            input=json.dumps(_packet(subject)),
            check=True,
            capture_output=True,
            text=True,
            env=_GIT_ENV,
        ).stdout.strip()
        index = {**_GIT_ENV, "GIT_INDEX_FILE": str(clone.parent / "index")}
        for args in (
            ("read-tree", V357_COMMIT),
            (
                "update-index",
                "--add",
                "--cacheinfo",
                f"100644,{blob},docs/semantic-foundation/{V357}/admission-decision.json",
            ),
        ):
            subprocess.run(["git", "-C", str(clone), *args], check=True, env=index)
        tree = subprocess.run(
            ["git", "-C", str(clone), "write-tree"],
            check=True,
            capture_output=True,
            text=True,
            env=index,
        ).stdout.strip()
        record = _git(
            clone,
            "commit-tree",
            "--no-gpg-sign",
            tree,
            "-p",
            V357_COMMIT,
            "-m",
            "packet",
        )
        return clone, record

    @staticmethod
    def _subject(digest: str, merge: str = V357_COMMIT) -> dict[str, str]:
        return {
            "version": V357,
            "commit": V357_COMMIT,
            "tree": V357_TREE,
            "digest": digest,
            "merge": merge,  # the commit that introduces the packet (F03)
        }

    def _verdict(self, digest: str, **kwargs: Any) -> Any:
        rt = runtime()
        clone, record = self._clone(digest)
        github = _github(
            rt, self._subject(digest, record), queue=False, queue_state="inactive"
        )
        return rt.evaluate_release(clone, V357, github=github, ref=record, **kwargs)

    def test_union_digest_admits(self) -> None:
        verdict = self._verdict(V357_UNION)
        self.assertEqual(verdict.status, "ADMITTED", verdict.reasons)
        self.assertEqual(verdict.predecessor, "v3.56.0")
        self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")

    def test_either_individual_subject_digest_is_not_admitted(self) -> None:
        for name, digest in (("fixture-ir@2", V357_FIXTURE_IR), ("CNV-17", V357_CNV17)):
            with self.subTest(name):
                verdict = self._verdict(digest)
                self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
                self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")
                self.assertTrue(
                    any("partial subject" in r for r in verdict.reasons), verdict
                )

    def test_incorrect_digest_is_not_admitted(self) -> None:
        verdict = self._verdict("0" * 64)
        self.assertEqual(verdict.status, "NOT_ADMITTED", verdict)
        self.assertEqual(verdict.subject_digest, f"sha256:{V357_UNION}")

    def test_unresolved_predecessor_refuses(self) -> None:
        root = _git(REPO, "rev-list", "--max-parents=0", self.main).split()[-1]
        verdict = self._verdict(V357_UNION, main_ref=root)
        self.assertEqual(verdict.status, "REFUSED", verdict)
        self.assertIsNone(verdict.subject_digest)
        self.assertTrue(
            any("predecessor unresolved" in r for r in verdict.reasons), verdict
        )

    def test_incomplete_discovery_refuses(self) -> None:
        rt = runtime()
        subject = rt.derive_subject(
            REPO,
            V357,
            PRE_V356_COMMIT,
            github=runtime().default_github(checkout=REPO),
            main_ref=None,
        )
        self.assertEqual(subject.predecessor, "v3.56.0")
        self.assertIsNone(subject.digest)
        self.assertIn("discovery is incomplete", subject.refusal or "")

    def test_predecessor_is_not_taken_from_the_packet_or_main_head(self) -> None:
        """Negative control: moving the checkout's HEAD and main's tip changes nothing.

        The packet names only its own candidate; HEAD is moved to the repository's root
        commit, and ``refs/heads/main`` to the pre-v3.56.0 commit (an empty base and one
        missing v3.56.0's identities). Were the base taken from either, the derived subject
        would differ; it stays v3.56.0's verified subject and the union digest.
        """
        rt = runtime()
        clone, record = self._clone(V357_UNION)
        github = _github(
            rt, self._subject(V357_UNION, record), queue=False, queue_state="inactive"
        )
        before = rt.evaluate_release(clone, V357, github=github, ref=record)
        root = _git(REPO, "rev-list", "--max-parents=0", self.main).split()[-1]
        _git(clone, "update-ref", "refs/heads/main", PRE_V356_COMMIT)
        _git(clone, "update-ref", "--no-deref", "HEAD", root)
        after = rt.evaluate_release(clone, V357, github=github, ref=record)
        self.assertEqual(
            (after.status, after.predecessor, after.subject_digest),
            (before.status, before.predecessor, before.subject_digest),
        )
        self.assertEqual(after.status, "ADMITTED", after.reasons)
        self.assertEqual(after.predecessor, "v3.56.0")
        self.assertEqual(after.subject_digest, f"sha256:{V357_UNION}")


if __name__ == "__main__":
    sys.exit(0 if unittest.main(exit=False, verbosity=2).result.wasSuccessful() else 1)
