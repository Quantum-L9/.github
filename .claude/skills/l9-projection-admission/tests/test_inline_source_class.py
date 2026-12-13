"""Registration of a source class whose records are inline in projection_profiles.yaml.

`source_classes.conformance_profiles` (semantics/projection_profiles.yaml) has no
`canonical_artifact`: it declares `canonical_owner` and an inline `admitted_profiles` list.
Registration keys such a class by its declared shape, never by its name: the declaration plus
one record per inline entry (id, digest, distribution_path). A class that declares neither
shape, or a malformed inline list, stays a gap.
"""

import copy
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac

DIGEST = "sha256:" + "a" * 64
INLINE = {
    "canonical_owner": "l9-conformance",
    "admitted_profiles": [
        {
            "id": "l9.fixture-profile/core@1",
            "conformance_class": "core",
            "distribution_repository": "Quantum-L9/l9-conformance",
            "distribution_path": "l9_conformance/catalog/fixture-profile-core-1.yaml",
            "digest": DIGEST,
        },
        {
            "id": "l9.fixture-profile/x-adapter@1",
            "conformance_class": "adapter",
            "distribution_repository": "Quantum-L9/l9-conformance",
            "distribution_path": "l9_conformance/catalog/fixture-profile-x-adapter-1.yaml",
            "digest": "sha256:" + "b" * 64,
        },
    ],
}
NOT_DECLARED = "source class {}: not declared in projection_profiles source_classes"


def subject(*classes: str) -> dict:
    out = {kind: [] for kind in (*cac.ITEM_KINDS, "revisions")}
    out["source_classes"] = list(classes)
    return out


class InlineSourceClass(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        (self.root / "semantics").mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def register(self, classes: dict, *names: str) -> dict:
        (self.root / "semantics" / "projection_profiles.yaml").write_text(
            yaml.safe_dump({"source_classes": classes}, sort_keys=False),
            encoding="utf-8",
        )
        return cac.Registration(cac.Tree(self.root), subject(*names)).run()

    def test_inline_class_registers_one_record_per_entry(self):
        out = self.register({"conformance_profiles": INLINE}, "conformance_profiles")
        self.assertEqual(out["status"], "pass", out["gaps"])
        self.assertEqual(out["gaps"], [])
        records = sorted(
            k for k in out["records"] if k.startswith("source_class_record:")
        )
        self.assertEqual(
            records,
            [
                "source_class_record:conformance_profiles:l9.fixture-profile/core@1",
                "source_class_record:conformance_profiles:l9.fixture-profile/x-adapter@1",
            ],
        )
        self.assertEqual(out["records"]["source_class:conformance_profiles"], INLINE)
        self.assertEqual(
            out["records"][
                "source_class_record:conformance_profiles:l9.fixture-profile/core@1"
            ]["digest"],
            DIGEST,
        )

    def test_shape_not_name_selects_the_inline_path(self):
        out = self.register({"any_inline_class": INLINE}, "any_inline_class")
        self.assertEqual(out["status"], "pass", out["gaps"])
        self.assertIn(
            "source_class_record:any_inline_class:l9.fixture-profile/core@1",
            out["records"],
        )

    def test_record_change_changes_the_subject_digest(self):
        base = cac.digest(
            self.register({"conformance_profiles": INLINE}, "conformance_profiles")[
                "records"
            ]
        )
        moved = copy.deepcopy(INLINE)
        moved["admitted_profiles"][0]["distribution_path"] = (
            "catalog/fixture-profile-core-1.yaml"
        )
        changed = cac.digest(
            self.register({"conformance_profiles": moved}, "conformance_profiles")[
                "records"
            ]
        )
        self.assertNotEqual(base, changed)

    def test_class_declaring_neither_shape_fails_as_before(self):
        for decl in ({"canonical_owner": "l9-conformance"}, {}, None, "x"):
            with self.subTest(decl=decl):
                out = self.register(
                    {"conformance_profiles": decl}, "conformance_profiles"
                )
                self.assertEqual(out["status"], "fail")
                self.assertEqual(
                    out["gaps"], [NOT_DECLARED.format("conformance_profiles")]
                )
                self.assertEqual(out["records"], {})

    def test_undeclared_class_fails_as_before(self):
        out = self.register({"conformance_profiles": INLINE}, "other_class")
        self.assertEqual(out["gaps"], [NOT_DECLARED.format("other_class")])

    def test_malformed_inline_records_fail_closed(self):
        def without(field):
            d = copy.deepcopy(INLINE)
            del d["admitted_profiles"][1][field]
            return d

        def with_value(i, field, value):
            d = copy.deepcopy(INLINE)
            d["admitted_profiles"][i][field] = value
            return d

        duplicate = copy.deepcopy(INLINE)
        duplicate["admitted_profiles"][1]["id"] = duplicate["admitted_profiles"][0][
            "id"
        ]
        no_owner = copy.deepcopy(INLINE)
        del no_owner["canonical_owner"]
        cases = {
            "empty list": dict(INLINE, admitted_profiles=[]),
            "not a list": dict(INLINE, admitted_profiles={"id": "x"}),
            "null list": dict(INLINE, admitted_profiles=None),
            "entry not a mapping": dict(INLINE, admitted_profiles=["x"]),
            "missing id": without("id"),
            "missing digest": without("digest"),
            "missing distribution_path": without("distribution_path"),
            "empty distribution_path": with_value(0, "distribution_path", ""),
            "digest not sha256": with_value(0, "digest", "sha256:abc"),
            "digest without prefix": with_value(0, "digest", "a" * 64),
            "duplicate id": duplicate,
            "no canonical_owner": no_owner,
        }
        for label, decl in cases.items():
            with self.subTest(label):
                out = self.register(
                    {"conformance_profiles": decl}, "conformance_profiles"
                )
                self.assertEqual(out["status"], "fail", label)
                self.assertTrue(out["gaps"], label)
                self.assertFalse(
                    [k for k in out["records"] if k.startswith("source_class")], label
                )

    def test_artifact_class_path_is_unchanged(self):
        (self.root / "semantics" / "x_model.yaml").write_text(
            "x: 1\n", encoding="utf-8"
        )
        out = self.register(
            {"x_model": dict(INLINE, canonical_artifact="x_model.yaml")}, "x_model"
        )
        # The artifact path still applies (and still demands a registered projectable source).
        self.assertIn(
            "source class x_model: semantics/x_model.yaml is bound to 0 registered sources, not exactly one",
            out["gaps"],
        )
        self.assertFalse(
            [k for k in out["records"] if k.startswith("source_class_record:")]
        )


if __name__ == "__main__":
    unittest.main()


from _invocation import load_tests  # noqa: F401  one invocation per test
