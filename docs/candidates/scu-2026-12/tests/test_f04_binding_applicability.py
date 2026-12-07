"""F04 (operator audit SF-PR-AUDIT-2026-12-06-R2): binding applicability of
l9.binding/python-dependency-package@1, checked item by item through the existing
selection path (scripts/validate-semantics.py `_rc040_select`, which evaluates the
binding's declared `selection` block). No new compatibility framework.

The seven items, each with a positive and a negative witness over mutations of the
byte-exact Cog W2 relay (ops/fixtures/python-dependency-package/w2-product-topology.yaml):

1. actual binding selection path: the declared selection decides; without a declared
   phase-1 selection the path fails closed.
2. resolved target technology: a Python language constraint selects; another
   technology is incompatible_until_resolved.
3. declared distribution compatibility: artifact forms have no admitted vocabulary,
   so the result carries a typed unknown with an owner, and a declared form neither
   selects nor refuses.
4. exact pyproject binding: installable_artifact resolves to exactly
   l9.binding/repository-operations-pyproject@1; any other mapping, or a pyproject
   binding without its ecosystem rule, leaves it unresolved.
5. hosted-Dependency exception preserved: the admitted memory-hosted-service
   exception gives not_selected and keeps the protected requirements unresolved.
6. incompatible target refused: a node or service kind is refused, and another
   implementation_ir target binding is incompatible_until_resolved.
7. unresolved target typed UNKNOWN: with no resolving declaration, the result is
   `unknown` with a code and an owner read from identity.semantic_owner.

Fails closed: a missing validator or fixture is an error, not a skip.
"""

import copy
import importlib.util
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
PY = "technology_capabilities.yaml#technologies[python]"
OTHER_TECH = "technology_capabilities.yaml#technologies[postgresql]"
HOSTED = "l9.product-kind-exception/memory-hosted-service@1"
PROTECTED = {"installable_artifact", "public_programmatic_contract"}
GATE = "forbidden:implicit_gate_registration"


def _validator():
    spec = importlib.util.spec_from_file_location(
        "validate_semantics_f04", ROOT / "scripts/validate-semantics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


VS = _validator()


def _docs():
    return {
        f"semantics/{p.name}": yaml.safe_load(p.read_text(encoding="utf-8"))
        for p in sorted((ROOT / "semantics").glob("*.yaml"))
    }


DOCS = _docs()
W2 = yaml.safe_load((ROOT / VS.RC040_W2).read_text(encoding="utf-8"))


def _put(doc, path, value):
    *head, last = path.split(".")
    for key in head:
        doc = doc.setdefault(key, {})
    doc[last] = value


def _topology(**paths):
    topo = copy.deepcopy(W2)
    for path, value in paths.items():
        _put(topo, path.replace("__", "."), value)
    return topo


def _binding(docs, binding_id):
    return next(
        b
        for b in docs["semantics/binding_catalog.yaml"]["bindings"]
        if b["id"] == binding_id
    )


def _select(topo, docs=DOCS):
    return VS._rc040_select(topo, docs)


PYTHON = {"technology__language_constraints": [PY]}


class F04BindingApplicability(unittest.TestCase):
    def test_fixture_is_the_byte_exact_w2_relay(self):
        import hashlib

        digest = hashlib.sha256((ROOT / VS.RC040_W2).read_bytes()).hexdigest()
        self.assertEqual(digest, VS.RC040_W2_SHA256)

    # 1. actual binding selection path
    def test_1_positive_the_declared_selection_decides(self):
        got = _select(_topology(**PYTHON))
        self.assertEqual(got["result"], "selected")

    def test_1_negative_no_declared_phase_fails_closed(self):
        docs = copy.deepcopy(DOCS)
        _binding(docs, VS.DEPENDENCY_BINDING)["selection"].pop("phase")
        got = _select(_topology(**PYTHON), docs)
        self.assertIsNone(got["result"])
        self.assertEqual(got["code"], "selection_phase_not_declared")

    # 2. resolved target technology
    def test_2_positive_python_language_constraint_selects(self):
        self.assertEqual(_select(_topology(**PYTHON))["result"], "selected")

    def test_2_negative_another_technology_is_incompatible(self):
        got = _select(_topology(technology__language_constraints=[OTHER_TECH]))
        self.assertEqual(got["result"], "incompatible_until_resolved")
        self.assertEqual(got["code"], "python_ecosystem_incompatible")

    # 3. declared distribution compatibility
    def test_3_positive_distribution_form_is_a_typed_unknown_with_an_owner(self):
        got = _select(_topology(**PYTHON))
        self.assertEqual(
            got["distribution_form"],
            {
                "status": "unknown",
                "code": "artifact_form_vocabulary_unadmitted",
                "owner": "Quantum-L9/.github",
            },
        )

    def test_3_negative_a_declared_artifact_form_neither_selects_nor_refuses(self):
        for path in ("deployment__artifact_forms", "distribution__artifact_forms"):
            with self.subTest(path=path):
                got = _select(_topology(**{path: ["python_package"]}))
                self.assertEqual(got["result"], "unknown")
                self.assertEqual(got["code"], "python_ecosystem_unresolved")

    # 4. exact pyproject binding
    def test_4_positive_installable_artifact_is_exactly_the_pyproject_binding(self):
        got = _select(_topology(**PYTHON))
        self.assertEqual(got["installable_artifact"], VS.PYPROJECT_BINDING)
        self.assertNotIn("installable_artifact", got["unresolved"])

    def test_4_negative_any_other_installable_mapping_stays_unresolved(self):
        mutations = {
            "mapped to another binding": lambda d: _binding(d, VS.DEPENDENCY_BINDING)[
                "maps"
            ].update(installable_artifact="l9.binding/python-gate-node@1"),
            "pyproject loses its ecosystem rule": lambda d: _binding(
                d, VS.PYPROJECT_BINDING
            )["rules"].remove("applies_only_when_python_ecosystem_is_resolved"),
        }
        for label, mutate in mutations.items():
            with self.subTest(label):
                docs = copy.deepcopy(DOCS)
                mutate(docs)
                got = _select(_topology(**PYTHON), docs)
                self.assertEqual(got["result"], "selected")
                self.assertIsNone(got["installable_artifact"])
                self.assertIn("installable_artifact", got["unresolved"])

    # 5. hosted-Dependency exception preserved
    def test_5_positive_hosted_exception_is_not_selected_and_keeps_protected(self):
        got = _select(_topology(product__kind_exception_ref=HOSTED, **PYTHON))
        self.assertEqual(got["result"], "not_selected")
        self.assertEqual(got["code"], "kind_exception")
        self.assertLessEqual(PROTECTED, set(got["unresolved"]))
        self.assertIn(GATE, got["unresolved"])

    def test_5_negative_without_the_exception_the_binding_is_selected(self):
        got = _select(_topology(product__kind_exception_ref=None, **PYTHON))
        self.assertEqual(got["result"], "selected")

    # 6. incompatible target refused
    def test_6_positive_other_kinds_and_targets_are_refused_or_incompatible(self):
        for kind in ("node", "service"):
            with self.subTest(kind=kind):
                got = _select(_topology(product__kind=kind, **PYTHON))
                self.assertEqual(got["result"], "refused")
                self.assertNotIn(GATE, got["unresolved"])
        got = _select(
            _topology(build__target_binding_refs=["l9.binding/python-gate-node@1"])
        )
        self.assertEqual(got["result"], "incompatible_until_resolved")

    def test_6_negative_a_dependency_naming_this_binding_is_not_refused(self):
        got = _select(_topology(build__target_binding_refs=[VS.DEPENDENCY_BINDING]))
        self.assertEqual(got["result"], "selected")

    # 7. unresolved target typed UNKNOWN
    def test_7_positive_unresolved_ecosystem_is_a_typed_unknown_with_owner(self):
        got = _select(_topology())
        self.assertEqual(got["result"], "unknown")
        self.assertEqual(got["code"], "python_ecosystem_unresolved")
        self.assertEqual(got["owner"], W2["identity"]["semantic_owner"])
        self.assertLessEqual(PROTECTED, set(got["unresolved"]))
        moved = _select(_topology(identity__semantic_owner="Quantum-L9/other-owner"))
        self.assertEqual(moved["owner"], "Quantum-L9/other-owner")

    def test_7_negative_a_resolved_target_is_not_unknown(self):
        got = _select(_topology(**PYTHON))
        self.assertNotEqual(got["result"], "unknown")
        self.assertNotIn("owner", got)

    def test_7_negative_an_unknown_without_an_owner_fails_closed(self):
        for owner in (None, "", "  "):
            with self.subTest(owner=owner):
                topo = _topology()
                if owner is None:
                    topo["identity"].pop("semantic_owner")
                else:
                    topo["identity"]["semantic_owner"] = owner
                got = _select(topo)
                self.assertIsNone(got["result"])
                self.assertEqual(
                    got["code"], "python_ecosystem_unknown_owner_unresolved"
                )
                self.assertNotIn("owner", got)


if __name__ == "__main__":
    unittest.main()
