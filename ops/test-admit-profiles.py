"""Tests for ops/admit-profiles.py: the real tool against fixture catalogs and a copy of this tree."""

from __future__ import annotations

import contextlib
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

import yaml

ROOT = Path(__file__).resolve().parent.parent
spec = importlib.util.spec_from_file_location(
    "admit_profiles", ROOT / "ops" / "admit-profiles.py"
)
assert spec is not None and spec.loader is not None
ap = importlib.util.module_from_spec(spec)
sys.modules["admit_profiles"] = ap
spec.loader.exec_module(ap)

ARCHETYPE = "l9.node-archetype/authoritative-state@1"
SCOPE = {"product_kind": "node", "archetype_ref": ARCHETYPE}
REVISION = "a" * 40


def profile_id(cls: str) -> str:
    return f"l9.fixture-profile/fixture-{cls}@1"


LEGACY, PACKAGED = ap.CATALOG_ROOTS  # "" (repository root), "l9_conformance/"


def make_catalog(
    base: Path,
    *,
    unresolved: bool = False,
    membership: bool = True,
    root: str = LEGACY,
) -> Path:
    """An l9-conformance checkout whose catalog sits under `root` (INDEX paths relative to it)."""
    checkout = base / "l9-conformance"
    cat = checkout / root
    (cat / "catalog").mkdir(parents=True)
    entries = []
    for cls in ("core", "adapter"):
        rel = f"catalog/fixture-{cls}-1.yaml"
        body = {
            "schema": "l9-conformance/fixture-profile@1",
            "id": profile_id(cls),
            "status": "candidate",
            "conformance_class": cls,
            "scope": SCOPE,
            "membership": [f"l9.fixture/{cls}@1"] if membership else [],
        }
        if unresolved:
            body["unresolved"] = [
                {
                    "id": f"U-{cls.upper()}-1",
                    "kind": "obligation_content",
                    "statement": f"No law defines class {cls}.",
                    "resolution_requires": "canonical law",
                }
            ]
        (cat / rel).write_text(yaml.safe_dump(body, sort_keys=False))
        digest = "sha256:" + hashlib.sha256((cat / rel).read_bytes()).hexdigest()
        entries.append(
            {
                "id": profile_id(cls),
                "path": rel,
                "digest": digest,
                "status": "candidate",
            }
        )
    (cat / ap.CATALOG_INDEX).write_text(yaml.safe_dump({"profiles": entries}))
    return checkout


def make_requirements(base: Path, refs: dict[str, str | None]) -> Path:
    path = base / "birth-requirements.json"
    path.write_text(
        json.dumps(
            {
                "schema": ap.REQUIREMENTS_SCHEMA,
                "product_ref": "l9.fixture",
                "conformance": {
                    "required": True,
                    "admission_candidates": [
                        {"conformance_class": cls, "scope": SCOPE, "profile_ref": ref}
                        for cls, ref in refs.items()
                    ],
                },
            }
        )
    )
    return path


ALL = {"core": profile_id("core"), "adapter": profile_id("adapter")}


class CheckTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def _check(self, catalog: Path, refs: dict[str, str | None], admitted=()) -> dict:
        _, candidates = ap.load_candidates(make_requirements(self.tmp, refs))
        return ap.check(candidates=candidates, catalog=catalog, admitted=list(admitted))

    def test_specified_catalog_profiles_are_admissible(self) -> None:
        report = self._check(make_catalog(self.tmp), ALL)
        self.assertEqual(report["status"], "admissible")
        self.assertEqual([e["id"] for e in report["admissible"]], list(ALL.values()))
        self.assertEqual(
            report["admissible"][0]["distribution_repository"], ap.CATALOG_REPOSITORY
        )

    def test_every_unresolved_entry_is_reported_as_underspecified(self) -> None:
        report = self._check(make_catalog(self.tmp, unresolved=True), ALL)
        self.assertEqual(report["status"], "refused")
        self.assertEqual(
            [
                (g["conformance_class"], g["code"], g["unknown_id"])
                for g in report["gaps"]
            ],
            [
                ("core", "underspecified", "U-CORE-1"),
                ("adapter", "underspecified", "U-ADAPTER-1"),
            ],
        )
        self.assertEqual(report["admissible"], [])

    def test_undeclared_unknown_and_tampered_profiles_are_gaps(self) -> None:
        catalog = make_catalog(self.tmp)
        (catalog / "catalog/fixture-adapter-1.yaml").write_text("tampered: true\n")
        report = self._check(
            catalog, {"core": None, "adapter": profile_id("adapter"), "runtime": "x@1"}
        )
        self.assertEqual(
            [g["code"] for g in report["gaps"]],
            ["identity_undeclared", "digest_mismatch", "not_in_catalog"],
        )

    def test_empty_membership_is_a_gap(self) -> None:
        report = self._check(
            make_catalog(self.tmp, membership=False), {"core": profile_id("core")}
        )
        self.assertEqual([g["code"] for g in report["gaps"]], ["membership_empty"])

    def test_an_admitted_profile_at_another_digest_is_never_rewritten(self) -> None:
        report = self._check(
            make_catalog(self.tmp),
            {"core": profile_id("core")},
            admitted=[{"id": profile_id("core"), "digest": "sha256:" + "0" * 64}],
        )
        self.assertEqual(
            [g["code"] for g in report["gaps"]], ["admitted_profile_changed"]
        )

    def test_an_identically_admitted_profile_is_present(self) -> None:
        catalog = make_catalog(self.tmp)
        first = self._check(catalog, {"core": profile_id("core")})
        report = self._check(
            catalog, {"core": profile_id("core")}, admitted=first["admissible"]
        )
        self.assertEqual(
            (report["status"], report["present"]), ("admissible", [profile_id("core")])
        )

    def test_malformed_requirements_are_unresolved(self) -> None:
        bad = self.tmp / "bad.json"
        bad.write_text(json.dumps({"schema": "other"}))
        with self.assertRaises(ap.AdmissionInputError):
            ap.load_candidates(bad)

    def test_the_packaged_catalog_is_located_and_paths_are_repository_relative(
        self,
    ) -> None:
        report = self._check(make_catalog(self.tmp, root=PACKAGED), ALL)
        self.assertEqual(report["status"], "admissible")
        self.assertEqual(report["catalog_index"], "l9_conformance/catalog/INDEX.yaml")
        self.assertEqual(
            [e["distribution_path"] for e in report["admissible"]],
            [
                "l9_conformance/catalog/fixture-core-1.yaml",
                "l9_conformance/catalog/fixture-adapter-1.yaml",
            ],
        )

    def test_the_legacy_catalog_keeps_its_root_relative_coordinates(self) -> None:
        report = self._check(make_catalog(self.tmp, root=LEGACY), ALL)
        self.assertEqual(report["catalog_index"], "catalog/INDEX.yaml")
        self.assertEqual(
            report["admissible"][0]["distribution_path"], "catalog/fixture-core-1.yaml"
        )

    def test_both_layouts_report_the_same_unknowns(self) -> None:
        def unknowns(root: str) -> list:
            base = self.tmp / (root or "legacy")
            base.mkdir()
            report = self._check(make_catalog(base, unresolved=True, root=root), ALL)
            return [(g["code"], g["unknown_id"]) for g in report["gaps"]]

        legacy, packaged = unknowns(LEGACY), unknowns(PACKAGED)
        self.assertEqual(legacy, packaged)
        self.assertEqual(
            legacy,
            [("underspecified", "U-CORE-1"), ("underspecified", "U-ADAPTER-1")],
        )

    def test_packaged_profiles_resolve_under_the_package_not_the_repository_root(
        self,
    ) -> None:
        checkout = make_catalog(self.tmp, root=PACKAGED)
        decoy = checkout / "catalog" / "fixture-core-1.yaml"
        decoy.parent.mkdir()
        decoy.write_text("decoy: true\n")
        report = self._check(checkout, ALL)
        self.assertEqual(report["status"], "admissible")

    def test_a_missing_catalog_is_unresolved_naming_both_roots(self) -> None:
        empty = self.tmp / "l9-conformance"
        empty.mkdir()
        with self.assertRaises(ap.AdmissionInputError) as caught:
            self._check(empty, ALL)
        message = str(caught.exception)
        self.assertIn("absent", message)
        self.assertIn("catalog/INDEX.yaml", message)
        self.assertIn("l9_conformance/catalog/INDEX.yaml", message)

    def test_a_catalog_at_both_roots_is_unresolved_never_a_choice(self) -> None:
        checkout = make_catalog(self.tmp, root=PACKAGED)
        legacy = make_catalog(self.tmp / "other", root=LEGACY)
        shutil.copytree(legacy / "catalog", checkout / "catalog")
        with self.assertRaises(ap.AdmissionInputError) as caught:
            self._check(checkout, ALL)
        self.assertIn("ambiguous", str(caught.exception))

    def test_a_malformed_index_is_unresolved(self) -> None:
        checkout = make_catalog(self.tmp, root=PACKAGED)
        (checkout / PACKAGED / ap.CATALOG_INDEX).write_text("")
        with self.assertRaises(ap.AdmissionInputError):
            self._check(checkout, ALL)

    def test_a_packaged_index_path_cannot_escape_the_package(self) -> None:
        checkout = make_catalog(self.tmp, root=PACKAGED)
        index = checkout / PACKAGED / ap.CATALOG_INDEX
        doc = yaml.safe_load(index.read_text())
        doc["profiles"][0]["path"] = "../catalog/fixture-core-1.yaml"
        index.write_text(yaml.safe_dump(doc))
        with self.assertRaises(ap.AdmissionInputError):
            self._check(checkout, ALL)

    def test_cli_exit_codes(self) -> None:
        runner_temp = self.tmp / "runner"
        work = runner_temp / "admission"
        (work / "closure").mkdir(parents=True)
        shutil.copyfile(
            make_requirements(self.tmp, ALL),
            work / "closure" / "birth-requirements.json",
        )
        shutil.copytree(make_catalog(self.tmp, unresolved=True), work / "catalog")
        with (
            mock.patch.dict(os.environ, {"RUNNER_TEMP": str(runner_temp)}),
            contextlib.chdir(ROOT),
        ):
            self.assertEqual(ap.main(["check", "--catalog-revision", REVISION]), 1)
            self.assertEqual(ap.main(["check", "--catalog-revision", "short"]), 2)
            shutil.rmtree(work / "catalog")
            packaged = make_catalog(
                self.tmp / "packaged", unresolved=True, root=PACKAGED
            )
            shutil.copytree(packaged, work / "catalog")
            self.assertEqual(ap.main(["check", "--catalog-revision", REVISION]), 1)
            shutil.rmtree(work / "catalog")
            (work / "catalog").mkdir()
            self.assertEqual(ap.main(["check", "--catalog-revision", REVISION]), 2)


class ApplyTests(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp())
        self.checkout = self.tmp / "github"
        shutil.copytree(ROOT, self.checkout, ignore=shutil.ignore_patterns(".git"))

    def tearDown(self) -> None:
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_apply_adds_the_ledger_entries_and_a_validated_candidate_release(
        self,
    ) -> None:
        catalog = make_catalog(self.tmp)
        result = ap.apply(
            requirements=make_requirements(self.tmp, ALL),
            catalog=catalog,
            catalog_revision=REVISION,
            checkout=self.checkout,
        )
        self.assertEqual(result["status"], "proposed")
        admitted = {e["id"]: e for e in ap.ledger_entries(self.checkout)}
        for ref in ALL.values():
            self.assertIn(ref, admitted)
        release = self.checkout / ap.RELEASES_PATH / result["release"]
        self.assertIn(ap.STATUS, (release / "README.md").read_text())
        self.assertIn(ap.LEDGER_PATH, result["changed_paths"])
        again = ap.apply(
            requirements=make_requirements(self.tmp, ALL),
            catalog=catalog,
            catalog_revision=REVISION,
            checkout=self.checkout,
        )
        self.assertEqual(again["status"], "present")

    def test_apply_refuses_an_underspecified_profile_and_writes_nothing(self) -> None:
        before = (self.checkout / ap.LEDGER_PATH).read_text()
        requirements = make_requirements(self.tmp, ALL)
        catalog = make_catalog(self.tmp, unresolved=True)
        with self.assertRaises(ap.AdmissionRefused):
            ap.apply(
                requirements=requirements,
                catalog=catalog,
                catalog_revision=REVISION,
                checkout=self.checkout,
            )
        self.assertEqual((self.checkout / ap.LEDGER_PATH).read_text(), before)

    def test_cli_reads_only_the_fixed_work_directory(self) -> None:
        empty = self.tmp / "empty"
        with mock.patch.dict(os.environ, {"RUNNER_TEMP": str(empty)}):
            self.assertEqual(ap._work_dir(), empty.resolve() / "admission")
            self.assertEqual(ap.main(["check", "--catalog-revision", REVISION]), 2)

    def test_catalog_index_path_cannot_escape_the_catalog(self) -> None:
        with self.assertRaises(ap.AdmissionInputError):
            ap._confined(self.tmp, "../../etc/passwd", "catalog profile")


#: Stands in for the pinned compiler's CLI, with its binding rule (binding_selection.py,
#: ADR-0010 there): an explicit binding must be the kind's; with none given, the catalog must
#: hold exactly one for the declared kind. A binding that states NAMED_ONLY_RULE is never an
#: implied choice (implementation.py there, since v0.24.0), so it does not count.
NAMED_ONLY_RULE = (
    "is_selected_only_when_named_explicitly_and_is_never_the_implied_choice"
    "_of_a_product_that_names_no_target_binding"
)
#: Admitted kinds without an implied target binding. The one of a service (ADR-061) is chosen only
#: by its name, and this step names none. A birth of such a
#: kind is refused. A kind that gains its binding fails the count below until it leaves here.
KINDS_WITHOUT_TARGET_BINDING = ("service",)
FAKE_COMPILER = (
    f"""
NAMED_ONLY_RULE = {NAMED_ONLY_RULE!r}
"""
    + """
import json, pathlib, sys, yaml
def main(argv):
    out = pathlib.Path(argv[argv.index("--output-dir") + 1])
    out.parent.joinpath("argv.json").write_text(json.dumps(argv))
    kind = yaml.safe_load(open("product-topology.yaml"))["product"].get("kind")
    bindings = yaml.safe_load(open("binding_catalog.yaml"))["bindings"]
    refs = [b["id"] for b in bindings
            if b.get("class") == "target" and isinstance(b.get("target"), dict)
            and (b.get("applies_to") or {}).get("product_kind") == kind]
    if "--target-binding" in argv:
        refs = [r for r in refs if r == argv[argv.index("--target-binding") + 1]]
    else:
        refs = [b["id"] for b in bindings
                if b["id"] in refs and NAMED_ONLY_RULE not in (b.get("rules") or ())]
    if len(refs) != 1:
        print("status: refused")
        return 2
    out.mkdir()
    out.joinpath("birth-requirements.json").write_text(
        json.dumps({"conformance": {"required": True}, "binding": refs[0]}))
    return 0
"""
)


class BirthRequirementsStepTest(unittest.TestCase):
    """The real `requirements` step of profile-admission.yml, for each kind of newborn."""

    def run_step(self, product: dict | None, extra: list[dict] | None = None):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        base = Path(tmp.name) / "admission"
        newborn, package = base / "newborn", base / "engine/src/l9_semantic_compiler"
        newborn.mkdir(parents=True)
        package.mkdir(parents=True)
        (package / "__init__.py").touch()
        (package / "cli.py").write_text(FAKE_COMPILER)
        catalog = yaml.safe_load((ROOT / "semantics/binding_catalog.yaml").read_text())
        catalog["bindings"] += extra or []
        (newborn / "binding_catalog.yaml").write_text(yaml.safe_dump(catalog))
        if product is not None:
            (newborn / "product-topology.yaml").write_text(
                yaml.safe_dump({"product": product})
            )
        workflow = yaml.safe_load(
            (ROOT / ".github/workflows/profile-admission.yml").read_text()
        )
        step = next(
            s
            for s in workflow["jobs"]["admit"]["steps"]
            if s.get("id") == "requirements"
        )
        output = Path(tmp.name) / "output"
        output.touch()
        done = subprocess.run(
            ["bash", "-c", step["run"]],
            env={
                **os.environ,
                "RUNNER_TEMP": tmp.name,
                "GITHUB_OUTPUT": str(output),
                "ROOT_SHA": REVISION,
            },
            capture_output=True,
            text=True,
            check=False,
        )
        written = base / "closure/birth-requirements.json"
        binding = (
            json.loads(written.read_text())["binding"] if written.is_file() else None
        )
        return done.returncode, output.read_text(), binding

    def test_each_kind_gets_its_own_binding(self) -> None:
        for kind, binding in (
            ("node", "l9.binding/python-gate-node@1"),
            ("dependency", "l9.binding/python-dependency-package@1"),
        ):
            with self.subTest(kind):
                self.assertEqual(
                    self.run_step({"kind": kind}), (0, "required=true\n", binding)
                )

    def test_an_unknown_or_undeclared_kind_stops_the_step(self) -> None:
        for product in ({"kind": "gadget"}, {}):
            with self.subTest(product):
                self.assertEqual(self.run_step(product), (2, "", None))

    def test_a_kind_without_a_target_binding_is_refused_never_guessed(self) -> None:
        for kind in KINDS_WITHOUT_TARGET_BINDING:
            with self.subTest(kind):
                self.assertEqual(self.run_step({"kind": kind}), (2, "", None))

    def test_two_bindings_for_one_kind_are_refused_never_chosen(self) -> None:
        second = {
            "id": "l9.binding/other-node@1",
            "class": "target",
            "target": {"technology": "python"},
            "applies_to": {"product_kind": "node"},
        }
        self.assertEqual(self.run_step({"kind": "node"}, [second]), (2, "", None))

    def test_a_named_only_binding_is_never_the_implied_choice(self) -> None:
        named_only = {
            "id": "l9.binding/other-node@1",
            "class": "target",
            "target": {"technology": "python"},
            "applies_to": {"product_kind": "node"},
            "rules": [NAMED_ONLY_RULE],
        }
        self.assertEqual(
            self.run_step({"kind": "node"}, [named_only]),
            (0, "required=true\n", "l9.binding/python-gate-node@1"),
        )

    def test_a_newborn_without_a_product_is_a_no_op(self) -> None:
        self.assertEqual(self.run_step(None), (0, "required=false\n", None))

    def test_the_catalog_holds_exactly_one_implied_target_binding_per_admitted_kind(
        self,
    ) -> None:
        """Omitting the flag is exact only while this holds. A listed kind must have none."""

        def load(name: str):
            return yaml.safe_load((ROOT / "semantics" / name).read_text())

        kinds = [
            b["applies_to"]["product_kind"]
            for b in load("binding_catalog.yaml")["bindings"]
            if b.get("class") == "target"
            and "applies_to" in b
            and NAMED_ONLY_RULE not in (b.get("rules") or ())
        ]
        self.assertCountEqual(
            [*kinds, *KINDS_WITHOUT_TARGET_BINDING], load("product_kinds.yaml")["kinds"]
        )


if __name__ == "__main__":
    unittest.main()
