"""Auditor check (Quantum-L9/.github#316, l9.binding/python-dependency-package@1 selection).

Reissue 2 (after Foundation CTO ruling E-1). The binding declares its phase-1 selection
in binding_catalog.yaml. RC-040 must evaluate that declaration, not a validator-side
evaluator with the predicates hardcoded: otherwise the declared selection can be weakened,
or made Cog-specific, and RC-040 still passes (declaration is not proof; parallel
machinery).

Ruling E-1 removes the gate_actions clause (interfaces.actions is a plain
interface_entry_list in product_topology.schema.yaml, and product_kinds.yaml forbids
implicit_gate_registration for a dependency, not declaring actions); its replacement is
not yet written. So this file names no gate clause. It is data-driven over whatever
clauses the declaration holds: removing any clause, and turning any clause's refusal or
non-selection into a selection, must make RC-040 fail. That pins the replacement too,
whatever it is named. The named mutations below pin the admitted coordinates the ruling
leaves standing. Fails closed: the validator missing is an error, not a skip.
"""

import copy
import importlib.util
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
COG_OWNER = "Quantum-L9/l9-cognitive-runtime-next"
NOT_CLAUSES = {"phase", "rule"}


def _validator():
    spec = importlib.util.spec_from_file_location(
        "validate_semantics_s1", ROOT / "scripts/validate-semantics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _docs():
    return {
        f"semantics/{p.name}": yaml.safe_load(p.read_text())
        for p in sorted((ROOT / "semantics").glob("*.yaml"))
    }


def _sel(vs, d):
    binding = next(
        b
        for b in d["semantics/binding_catalog.yaml"]["bindings"]
        if b["id"] == vs.DEPENDENCY_BINDING
    )
    return binding["selection"]


def _clauses(vs, docs):
    return sorted(
        k
        for k, v in _sel(vs, docs).items()
        if k not in NOT_CLAUSES and isinstance(v, dict)
    )


def _named(vs):
    def s(d):
        return _sel(vs, d)

    return {
        "product_kind selected for service": lambda d: s(d)["product_kind"].update(
            selected_when="equals service"
        ),
        "protected requirements no longer kept": lambda d: s(d)["kind_exception"].pop(
            "protected_requirements_remain"
        ),
        "ecosystem resolved from a free string": lambda d: s(d)["python_ecosystem"][
            "resolved_when_any"
        ].append({"path": "deployment.artifact_forms", "contains": "python_package"}),
        "incompatibility clause removed": lambda d: s(d)["python_ecosystem"].pop(
            "incompatible_when_any"
        ),
        "unknown owner hardcoded to the Cog repository": lambda d: s(d)[
            "python_ecosystem"
        ].update(unknown_owner=COG_OWNER),
    }


def _failures(vs, docs):
    report = vs.Report()
    vs.check_rc040_selection(ROOT, docs, report)
    vs.check_rc040(docs, report)
    return report.failures


class SelectionDeclarationIsChecked(unittest.TestCase):
    def setUp(self):
        self.vs = _validator()
        self.docs = _docs()

    def _assert_rejected(self, label, mutate):
        d = copy.deepcopy(self.docs)
        mutate(d)
        self.assertTrue(_failures(self.vs, d), f"RC-040 accepted: {label}")

    def test_baseline_passes(self):
        self.assertEqual(_failures(self.vs, self.docs), [])

    def test_the_declaration_has_clauses(self):
        self.assertTrue(_clauses(self.vs, self.docs), "no selection clauses declared")

    def test_rc040_rejects_any_declared_clause_removed(self):
        for clause in _clauses(self.vs, self.docs):
            with self.subTest(clause=clause):
                self._assert_rejected(
                    f"{clause} removed", lambda d, c=clause: _sel(self.vs, d).pop(c)
                )

    def test_rc040_rejects_any_refusal_turned_into_a_selection(self):
        for clause in _clauses(self.vs, self.docs):
            other = _sel(self.vs, self.docs)[clause].get("otherwise")
            if other in (None, "selected"):
                continue
            with self.subTest(clause=clause, otherwise=other):
                self._assert_rejected(
                    f"{clause}.otherwise {other} -> selected",
                    lambda d, c=clause: _sel(self.vs, d)[c].update(
                        otherwise="selected"
                    ),
                )

    def test_rc040_rejects_named_weakenings_of_the_admitted_coordinates(self):
        for label, mutate in _named(self.vs).items():
            with self.subTest(mutation=label):
                self._assert_rejected(label, mutate)


if __name__ == "__main__":
    unittest.main()
