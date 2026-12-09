"""F03 (operator audit SF-PR-AUDIT-2026-12-06-R2): RepositorySpec requirements trace to
the owner-governed grammar of l9.repository-semantics/v1 and nothing else.

That grammar is the compiler's validate_seed (validate.py:341-385 at
Quantum-L9/l9-semantic-compiler-engine@fea45a69): the payload id plus six top-level
keys, nothing below them. Ruling A (as corrected 05:16Z): the schema declares exactly those
seven by presence only; no seed key carries a type, and nothing below them is declared,
typed or required. A
requirement or type inferred from what the witnesses happen to carry is forbidden. Counterexample: Quantum-L9/l9-state@354a177e has a mission with
summary and repository_responsibility but no statement, and is a valid seed.

Specimens replayed through the schema's own interpreter (fixture_conformance_ir._shape),
positive and negative:
- State @354a177e (vendored byte-exact under ops/fixtures/repository-spec/specimens/);
- Cog W2 and the compiler's own seed (the two byte-pinned RC-042 witnesses).
Product-owned extensions such as State's node_runtime are undeclared and stay open.
Fails closed: a missing validator, schema or specimen is an error, not a skip.
"""

import copy
import hashlib
import importlib.util
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = ROOT / "semantics/repository_spec.schema.yaml"
STATE = (
    ROOT
    / "ops/fixtures/repository-spec/specimens/l9-state-354a177e.repository-spec.yaml"
)
STATE_SHA256 = "fbadf64dd7f0d0377e94722944a426d40926a812150318f7374f42064e5bcc4d"
WITNESS_DIR = ROOT / "ops/fixtures/repository-spec/witnesses"
SEED_KEYS = [
    "repository",
    "product_binding",
    "ownership",
    "authority_order",
    "repository_structure",
    "projection_compilation",
]


def _fci():
    spec = importlib.util.spec_from_file_location(
        "fci_f03", ROOT / "scripts/fixture_conformance_ir.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


FCI = _fci()
SCHEMA_DOC = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))


def _shape(doc):
    return [msg for _, _, msg in FCI._shape(doc, SCHEMA_DOC)]


def _specimens():
    out = {"l9-state@354a177e": yaml.safe_load(STATE.read_text(encoding="utf-8"))}
    for path in sorted(WITNESS_DIR.glob("*.yaml")):
        out[path.name] = yaml.safe_load(path.read_text(encoding="utf-8"))
    return out


SPECIMENS = _specimens()


def _nested_required(desc, path=()):
    found = []
    if path and isinstance(desc.get("required"), list):
        found.append(".".join(path))
    for key, child in (desc.get("properties") or {}).items():
        if isinstance(child, dict):
            found += _nested_required(child, (*path, key))
    items = desc.get("items")
    if isinstance(items, dict):
        found += _nested_required(items, (*path, "[]"))
    return found


class F03RepositorySpecOwnerGrammar(unittest.TestCase):
    def test_state_specimen_is_the_pinned_bytes(self):
        self.assertEqual(hashlib.sha256(STATE.read_bytes()).hexdigest(), STATE_SHA256)
        self.assertEqual(len(SPECIMENS), 3)

    def test_top_level_requires_exactly_the_validate_seed_keys(self):
        self.assertEqual(SCHEMA_DOC["required"], ["schema", *SEED_KEYS])

    def test_no_nested_field_is_required(self):
        self.assertEqual(_nested_required(SCHEMA_DOC), [])

    def test_declares_exactly_the_owner_grammar_and_nothing_below_it(self):
        props = SCHEMA_DOC["properties"]
        self.assertEqual(sorted(props), sorted(["schema", *SEED_KEYS]))
        for key in SEED_KEYS:
            with self.subTest(key=key):
                self.assertEqual(
                    props[key], {}, "presence only: no type, nothing nested"
                )

    def test_nested_grammar_is_a_typed_open_item_with_an_owner(self):
        item = SCHEMA_DOC["witness"]["nested_grammar"]
        self.assertEqual(item["status"], "undeclared")
        self.assertEqual(item["value_types"], "undeclared")
        self.assertEqual(item["product_owned_extensions"], "open")
        self.assertIn("l9-semantic-compiler-engine", item["owner"])

    def test_positive_every_specimen_is_accepted(self):
        for name, doc in SPECIMENS.items():
            with self.subTest(specimen=name):
                self.assertEqual(_shape(doc), [])

    def test_positive_the_counterexample_mission_has_no_statement(self):
        mission = SPECIMENS["l9-state@354a177e"]["mission"]
        self.assertNotIn("statement", mission)
        self.assertIn("summary", mission)
        self.assertIn("repository_responsibility", mission)

    def test_positive_product_owned_extensions_stay_open(self):
        self.assertIn("node_runtime", SPECIMENS["l9-state@354a177e"])
        self.assertNotIn("node_runtime", SCHEMA_DOC["properties"])
        self.assertNotIn("mission", SCHEMA_DOC["properties"])

    def test_negative_dropping_a_validate_seed_key_is_rejected(self):
        for name, doc in SPECIMENS.items():
            for key in SEED_KEYS:
                with self.subTest(specimen=name, key=key):
                    probe = copy.deepcopy(doc)
                    probe.pop(key)
                    self.assertTrue(_shape(probe))

    def test_positive_a_seed_key_of_another_json_type_is_accepted(self):
        # validate_seed checks presence, not type, so the owner does not constrain it.
        for name, doc in SPECIMENS.items():
            with self.subTest(specimen=name):
                probe = copy.deepcopy(doc)
                probe["authority_order"] = {"not": "a list"}
                probe["repository"] = ["not", "a", "mapping"]
                self.assertEqual(_shape(probe), [])

    def test_negative_a_different_payload_id_is_rejected(self):
        for name, doc in SPECIMENS.items():
            with self.subTest(specimen=name):
                probe = copy.deepcopy(doc)
                probe["schema"] = "l9.repository-spec/v1"
                self.assertTrue(_shape(probe))

    def test_negative_reinstating_the_occurrence_requirement_rejects_state(self):
        schema = copy.deepcopy(SCHEMA_DOC)
        schema["properties"]["mission"] = {"type": "object"}
        schema["properties"]["mission"]["required"] = [
            "summary",
            "repository_responsibility",
            "statement",
        ]
        msgs = [m for _, _, m in FCI._shape(SPECIMENS["l9-state@354a177e"], schema)]
        self.assertTrue(msgs, "the occurrence-inferred rule would refuse State")


if __name__ == "__main__":
    unittest.main()
