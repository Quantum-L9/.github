"""Auditor check (Quantum-L9/.github#324, identity-assurance@1 surface-status revision, RC-045).

RC-045 pins the surfaces[].status descriptor to exactly {type: string, enum: <the
registry's surface_statuses>} in both @1 payload schemas, so the revision widens nothing
beyond the registry's own set. But the l9.schema-definition/v1 interpreter is open: a
property that is not required may simply be absent. Dropping "status" from
surfaces.items.required lets a surface carry no status at all, a widening of the same
constraint, and RC-045 still passes. RC-045 must pin presence as well as the value set.
The positive is checked with the repository's own interpreter, not a hand-rolled one.
Fails closed: the validator missing is an error, not a skip.
"""

import copy
import importlib.util
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _docs():
    return {
        f"semantics/{p.name}": yaml.safe_load(p.read_text())
        for p in sorted((ROOT / "semantics").glob("*.yaml"))
    }


def _items(vs, docs, i):
    path, prefix = vs.IA_V1_SURFACE_STATUS[i]
    return vs._rc045_node(docs[path], prefix)["surfaces"]["items"]


class SurfaceStatusStaysRequired(unittest.TestCase):
    def test_every_registered_surface_passes_the_real_interpreter(self):
        vs = _load("validate_semantics_i1", "scripts/validate-semantics.py")
        fci = _load("fixture_conformance_ir_i1", "scripts/fixture_conformance_ir.py")
        docs = _docs()
        surfaces = docs["semantics/surface_registry.yaml"]["surfaces"]
        for i, (path, _) in enumerate(vs.IA_V1_SURFACE_STATUS):
            items = _items(vs, docs, i)
            for surface in surfaces:
                with self.subTest(schema=path, surface=surface.get("id")):
                    self.assertEqual(fci.schema_violations(surface, items), [])

    def test_rc045_rejects_status_made_optional(self):
        vs = _load("validate_semantics_i1b", "scripts/validate-semantics.py")
        docs = _docs()
        base = vs.Report()
        vs._evaluate_rc045(copy.deepcopy(docs), base)
        self.assertEqual(base.failures, [], "RC-045 baseline must pass")
        for i, (path, _) in enumerate(vs.IA_V1_SURFACE_STATUS):
            with self.subTest(schema=path):
                d = copy.deepcopy(docs)
                _items(vs, d, i)["required"].remove("status")
                probe = vs.Report()
                vs._evaluate_rc045(d, probe)
                self.assertTrue(
                    probe.failures, f"RC-045 accepted optional status: {path}"
                )


if __name__ == "__main__":
    unittest.main()
