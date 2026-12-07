"""Auditor check F03 (scu-2026-12, Quantum-L9/.github#320, l9.schema/repository-spec@1).

Operator handoff SF-PR-AUDIT-2026-12-06-R2: every required field of the RepositorySpec
schema must trace to an owner-grammar line, and no required field may be justified by
occurrence alone. Two witnesses both carrying a field is occurrence. It does not make
the field a requirement of l9.repository-semantics/v1.

The owner grammar is the payload's consumer check, validate_seed in
Quantum-L9/l9-semantic-compiler-engine@fea45a69824713bb61d6c542436146b21f283752,
src/l9_semantic_compiler/passes/validate.py (file sha256
96173b3b52235a808d48bbc6a2e7af3c1229c35e80b4fe7ba21a63bb790eae83), lines 375-385.
There, branch `schema == "l9.repository-semantics/v1"` requires exactly the six
top-level keys below; line 375 itself dispatches on `schema`. It checks nothing nested.

Consequences checked here:
1. Every required field, at any depth, is in OWNER_GRAMMAR.
2. Every OWNER_GRAMMAR field is required at the top level, so the contract does not
   weaken below what the consumer enforces.
3. A seed whose mission carries summary and repository_responsibility and no statement
   (the l9-state mission shape the operator names) is valid under the owner grammar, so
   the schema must not report it missing a required field.

If the owner grammar gains a field, update OWNER_GRAMMAR from the new engine line, with
its coordinate. Never update it from a witness. Fails closed: a missing schema or
witness is an error.
"""

import copy
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
SCHEMA = ROOT / "semantics/repository_spec.schema.yaml"
WITNESS = (
    ROOT
    / "ops/fixtures/repository-spec/witnesses/l9-semantic-compiler-engine.repository-spec.yaml"
)
ENGINE = "l9-semantic-compiler-engine@fea45a69824713bb61d6c542436146b21f283752"
OWNER_GRAMMAR = {
    "schema": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:375",
    "repository": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:377",
    "product_binding": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:378",
    "ownership": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:379",
    "authority_order": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:380",
    "repository_structure": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:381",
    "projection_compilation": f"{ENGINE}:src/l9_semantic_compiler/passes/validate.py:382",
}


def required_paths(node: dict, prefix: str = "") -> list[str]:
    out = [prefix + name for name in node.get("required") or []]
    for name, child in (node.get("properties") or {}).items():
        if isinstance(child, dict):
            out += required_paths(child, f"{prefix}{name}.")
    items = node.get("items")
    if isinstance(items, dict):
        out += required_paths(items, f"{prefix}[].")
    return out


def missing(doc, node: dict, prefix: str = "") -> list[str]:
    """Required fields absent where their parent is present."""
    out = []
    if isinstance(doc, dict):
        out += [prefix + n for n in node.get("required") or [] if n not in doc]
        for name, child in (node.get("properties") or {}).items():
            if name in doc and isinstance(child, dict):
                out += missing(doc[name], child, f"{prefix}{name}.")
    items = node.get("items")
    if isinstance(doc, list) and isinstance(items, dict):
        for index, item in enumerate(doc):
            out += missing(item, items, f"{prefix}[{index}].")
    return out


class F03OwnerGrammar(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.schema = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
        cls.witness = yaml.safe_load(WITNESS.read_text(encoding="utf-8"))
        if cls.schema.get("artifact_id") != "l9.schema/repository-spec@1":
            raise AssertionError(f"{SCHEMA} is not l9.schema/repository-spec@1")

    def test_every_required_field_traces_to_the_owner_grammar(self):
        for path in required_paths(self.schema):
            with self.subTest(required=path):
                self.assertIn(
                    path,
                    OWNER_GRAMMAR,
                    f"{path} is required by occurrence, not by an owner-grammar line",
                )

    def test_owner_grammar_fields_are_required(self):
        top = set(self.schema.get("required") or [])
        for name, line in OWNER_GRAMMAR.items():
            with self.subTest(field=name, owner_line=line):
                self.assertIn(name, top)

    def test_mission_without_statement_is_accepted(self):
        for name in OWNER_GRAMMAR:
            self.assertIn(name, self.witness, f"witness lacks owner-grammar key {name}")
        seed = copy.deepcopy(self.witness)
        seed["mission"] = {
            "summary": "Holds one repository's state records.",
            "repository_responsibility": "Owns the state record store.",
        }
        problems = [p for p in missing(seed, self.schema) if p.startswith("mission.")]
        self.assertEqual(problems, [], "valid under the owner grammar but refused")


if __name__ == "__main__":
    unittest.main()
