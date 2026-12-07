"""Auditor check F04 (scu-2026-12, Quantum-L9/.github#316, python-dependency-package@1).

Negative selection cases for the declared phase-1 selection of
l9.binding/python-dependency-package@1, evaluated by RC-040's own evaluator
(_rc040_select in scripts/validate-semantics.py) over synthetic, product-neutral
ProductTopology documents. No Cog topology is used.

Incompatible target: a declared non-Python technology, or a declared competing
implementation-IR target binding, must never select. It must give the declared
incompatible result, even when Python is declared as well, because incompatibility is
evaluated first. A product kind other than dependency is refused.

Unresolved target: when nothing admitted resolves the ecosystem, the result is the
typed UNKNOWN the declaration names. It carries its code, an owner read from the
topology, and the protected requirements still in force. Free-string fields the
declaration lists as not resolving never resolve it, whatever they say. An UNKNOWN
without an owner is not a typed UNKNOWN.

Fails closed: the validator, its evaluator or the binding missing is an error.
"""

import copy
import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
PY = "technology_capabilities.yaml#technologies[python]"
OTHER_TECH = "technology_capabilities.yaml#technologies[pytest]"
SELF = "l9.binding/python-dependency-package@1"
COMPETING = "l9.binding/python-gate-node@1"
OWNER = "urn:example:owner:pkg-team"
SELECTED = "selected"

BASE = {
    "product": {"kind": "dependency", "name": "example-pkg"},
    "identity": {"semantic_owner": OWNER},
    "technology": {"language_constraints": []},
    "build": {"target_binding_refs": []},
    "interfaces": {
        "public_programmatic_surfaces": [],
    },
}


def _validator():
    spec = importlib.util.spec_from_file_location(
        "validate_semantics_f04", ROOT / "scripts/validate-semantics.py"
    )
    if spec is None or spec.loader is None:
        raise AssertionError("cannot load scripts/validate-semantics.py")
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def topology(**paths):
    doc = copy.deepcopy(BASE)
    for dotted, value in paths.items():
        node = doc
        *parents, leaf = dotted.split("__")
        for part in parents:
            node = node.setdefault(part, {})
        if value is None:
            node.pop(leaf, None)
        else:
            node[leaf] = value
    return doc


class F04DependencyBindingNegativeSelection(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vs = _validator()
        if not hasattr(cls.vs, "_rc040_select"):
            raise AssertionError("RC-040 evaluator _rc040_select missing")
        cls.docs = cls.vs.check_sc001(ROOT, cls.vs.Report())
        binding = cls.vs._rc040_binding(cls.docs, SELF)
        cls.eco = binding["selection"]["python_ecosystem"]

    def select(self, doc):
        return self.vs._rc040_select(doc, self.docs)

    def test_incompatible_targets_never_select(self):
        cases = {
            "other technology only": topology(
                technology__language_constraints=[OTHER_TECH]
            ),
            "python and another technology": topology(
                technology__language_constraints=[PY, OTHER_TECH]
            ),
            "competing implementation-IR binding": topology(
                build__target_binding_refs=[COMPETING]
            ),
            "self and a competing binding": topology(
                build__target_binding_refs=[SELF, COMPETING]
            ),
            "python declared, competing binding": topology(
                technology__language_constraints=[PY],
                build__target_binding_refs=[COMPETING],
            ),
        }
        for name, doc in cases.items():
            with self.subTest(case=name):
                got = self.select(doc)
                self.assertNotEqual(got["result"], SELECTED)
                self.assertEqual(got["result"], self.eco["incompatible_result"])
                self.assertEqual(got["code"], "python_ecosystem_incompatible")

    def test_other_product_kinds_are_refused(self):
        for kind in ("service", "library", "constellation_node", ""):
            with self.subTest(kind=kind):
                got = self.select(topology(product__kind=kind))
                self.assertEqual(got["result"], "refused")
        got = self.select(topology(product__kind=None))
        self.assertNotEqual(got["result"], SELECTED, "absent kind selected")

    def test_unresolved_ecosystem_is_a_typed_unknown(self):
        free = {
            "nothing declared": topology(
                technology__language_constraints=None, build__target_binding_refs=None
            ),
            "empty lists": topology(),
            "python only in free strings": topology(
                deployment__artifact_forms=["python wheel", "pypi"],
                deployment__deployment_unit="python package",
                distribution__artifact_forms=["wheel"],
                consumption__public_entry_modes=["import python module"],
            ),
            "python as a bare label": topology(
                technology__language_constraints=["python"]
            ),
            "language constraints as a string": topology(
                technology__language_constraints=PY
            ),
        }
        for name, doc in free.items():
            with self.subTest(case=name):
                got = self.select(doc)
                self.assertNotEqual(got["result"], SELECTED)
                self.assertEqual(got["result"], self.eco["otherwise"])
                self.assertEqual(got["code"], self.eco["unknown_code"])
                self.assertEqual(got.get("owner"), OWNER)
                self.assertTrue(got["unresolved"], "protected requirements dropped")

    def test_unknown_without_an_owner_is_not_typed(self):
        got = self.select(topology(identity__semantic_owner=None))
        self.assertNotEqual(got["result"], SELECTED)
        if got["result"] == self.eco["otherwise"]:
            self.assertTrue(got.get("owner"), "UNKNOWN carries no owner")

    def test_positive_control_selects(self):
        got = self.select(topology(technology__language_constraints=[PY]))
        self.assertEqual(got["result"], SELECTED, got)


if __name__ == "__main__":
    unittest.main()
