"""Auditor check (Quantum-L9/.github#320, l9.schema/repository-spec@1, RC-042).

The schema's witness.field_rule says a field is required *exactly* when validate_seed
checks it or when its parent is present and both witnesses carry it, and that a field
only one witness carries is optional. "Exactly" has two directions. RC-042 enforces one:
it refuses a declared field no witness carries and a required field the witnesses do not
both carry. It does not refuse the converse: a requirement both witnesses carry can be
dropped (topology.digest, product[].path, repository.id, ...) and a field the witnesses
carry can be removed from the schema, and RC-042 still passes. Those are silent
weakenings of the input contract. Fails closed: the validator missing is an error.

Authoritative source-surface entries are pooled across every group of every witness, as
the schema's open_shapes and RC-042 state; groups other than product and repository are
repository-chosen and not declared.
"""

import copy
import importlib.util
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = "semantics/repository_spec.schema.yaml"
OPEN = ("source_surfaces", "authoritative")


def _validator():
    spec = importlib.util.spec_from_file_location(
        "validate_semantics_r1", ROOT / "scripts/validate-semantics.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _inputs(vs):
    docs = {
        p: yaml.safe_load((ROOT / p).read_text())
        for p in (
            SCHEMA,
            "semantics/canonical_sources.yaml",
            "semantics/generic_compiler_manifest.yaml",
        )
    }
    raw = {
        n: (ROOT / vs.REPO_SPEC_WITNESS_DIR / n).read_bytes()
        for n in vs.REPO_SPEC_WITNESSES
    }
    return docs, raw


def _values(doc, path):
    found = [doc]
    for seg in path:
        nxt = []
        for v in found:
            if seg == "[]":
                nxt.extend(v if isinstance(v, list) else [])
            elif seg == "*":
                nxt.extend(v.values() if isinstance(v, dict) else [])
            elif isinstance(v, dict) and seg in v:
                nxt.append(v[seg])
        found = nxt
    return found


def _scope(witnesses, path):
    if path in {OPEN + (g, "[]") for g in ("product", "repository")}:
        path = OPEN + ("*", "[]")
    return [[v for v in _values(w, path) if isinstance(v, dict)] for w in witnesses]


def _expected(desc, path, witnesses, out):
    """(path, key) -> (carried by both, carried by any) for every object level."""
    scope = _scope(witnesses, path)
    keys = {k for vs in scope for v in vs for k in v}
    if path == OPEN:
        keys &= {"product", "repository"}  # other group names are repository-chosen
    for key in keys:
        both = all(vs and all(key in v for v in vs) for vs in scope)
        out[path + (key,)] = both
    for key, child in (desc.get("properties") or {}).items():
        if path == OPEN and key not in ("product", "repository"):
            continue
        if child.get("type") == "object":
            _expected(child, path + (key,), witnesses, out)
        elif (
            child.get("type") == "array"
            and (child.get("items") or {}).get("type") == "object"
        ):
            _expected(child["items"], path + (key, "[]"), witnesses, out)
    return out


def _declared(desc, path, out):
    for key, child in (desc.get("properties") or {}).items():
        out[path + (key,)] = key in (desc.get("required") or [])
        if child.get("type") == "object":
            _declared(child, path + (key,), out)
        elif (
            child.get("type") == "array"
            and (child.get("items") or {}).get("type") == "object"
        ):
            _declared(child["items"], path + (key, "[]"), out)
    return out


def _p(d):
    return d[SCHEMA]["properties"]


def _auth(d, group):
    return _p(d)["source_surfaces"]["properties"]["authoritative"]["properties"][group][
        "items"
    ]


DROPPED_REQUIREMENTS = {
    "repository.id": lambda d: _p(d)["repository"]["required"].remove("id"),
    "product_binding.topology.digest": lambda d: _p(d)["product_binding"]["properties"][
        "topology"
    ]["required"].remove("digest"),
    "product_binding.exact_binding_required": lambda d: _p(d)["product_binding"][
        "required"
    ].remove("exact_binding_required"),
    "projection_compilation.staleness.policy": lambda d: _p(d)[
        "projection_compilation"
    ]["properties"]["staleness"]["required"].remove("policy"),
    "projection_compilation.outputs[].mode": lambda d: _p(d)["projection_compilation"][
        "properties"
    ]["outputs"]["items"]["required"].remove("mode"),
    "source_surfaces.authoritative.product[].path": lambda d: _auth(d, "product")[
        "required"
    ].remove("path"),
}
DROPPED_FIELDS = {
    "mission": lambda d: _p(d).pop("mission"),
    "provenance": lambda d: _p(d).pop("provenance"),
}


class FieldRuleBothDirections(unittest.TestCase):
    def test_schema_matches_the_field_rule_in_both_directions(self):
        vs = _validator()
        docs, raw = _inputs(vs)
        witnesses = [yaml.safe_load(raw[n]) for n in vs.REPO_SPEC_WITNESSES]
        schema = docs[SCHEMA]
        expected = _expected(schema, (), witnesses, {})
        declared = _declared(schema, (), {})
        top = set(schema["required"])
        for path, both in sorted(expected.items()):
            with self.subTest(field=".".join(path)):
                self.assertIn(path, declared, "a witness field is not declared")
                want = (path[0] in top) if len(path) == 1 else both
                self.assertEqual(declared[path], want, "required != field rule")

    def _assert_rejected(self, cases):
        vs = _validator()
        docs, raw = _inputs(vs)
        base = vs.Report()
        vs._evaluate_rc042(copy.deepcopy(docs), raw, base)
        self.assertEqual(base.failures, [], "RC-042 baseline must pass")
        for label, mutate in cases.items():
            with self.subTest(mutation=label):
                d = copy.deepcopy(docs)
                mutate(d)
                probe = vs.Report()
                vs._evaluate_rc042(d, raw, probe)
                self.assertTrue(probe.failures, f"RC-042 accepted: {label}")

    def test_rc042_rejects_a_dropped_requirement_both_witnesses_carry(self):
        self._assert_rejected(DROPPED_REQUIREMENTS)

    def test_rc042_rejects_a_witness_field_removed_from_the_schema(self):
        self._assert_rejected(DROPPED_FIELDS)


if __name__ == "__main__":
    unittest.main()
