"""Auditor check (scu-2026-12, Quantum-L9/.github#317, harness-surface@2 data_files).

The phase-1 rule
`data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository`
claims uniqueness of the files named. Two spellings that denote the same repository
file are the same file, so a surface that lists both must be rejected under that rule.
Fails closed: a missing schema, fixture or rule is an error, not a skip.
"""

import importlib.util
import posixpath
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "scripts" / "fixture_conformance_ir.py"
SCHEMA = ROOT / "semantics" / "harness_surface_v2.schema.yaml"
POSITIVE = ROOT / "ops/fixtures/fixture-conformance-ir/positive/harness_surface_v2.yaml"
RULE = "data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository"

# Each pair names one repository file (equal under posixpath.normpath).
SAME_FILE = [
    ("docs/specimen.yaml", "docs/./specimen.yaml"),
    ("docs/specimen.yaml", "./docs/specimen.yaml"),
    ("docs/specimen.yaml", "docs//specimen.yaml"),
    ("docs/specimen.yaml", "docs/x/../specimen.yaml"),
]


def _runner():
    spec = importlib.util.spec_from_file_location("fixture_conformance_ir", RUNNER)
    if spec is None or spec.loader is None:
        raise AssertionError(f"cannot load {RUNNER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class DataFilesCanonicalUniqueness(unittest.TestCase):
    def test_same_file_spelled_twice_is_rejected(self):
        runner = _runner()
        schema = yaml.safe_load(SCHEMA.read_text())
        base = yaml.safe_load(POSITIVE.read_text())
        self.assertIn(RULE, schema["semantic_rules"])
        for first, second in SAME_FILE:
            self.assertEqual(posixpath.normpath(first), posixpath.normpath(second))
            with self.subTest(first=first, second=second):
                doc = dict(base)
                doc["data_files"] = [first, second]
                rules = {v[0] for v in runner.harness_surface_violations(doc, schema)}
                self.assertIn(
                    RULE,
                    rules,
                    f"{first!r} and {second!r} name one file but are accepted as unique",
                )


if __name__ == "__main__":
    unittest.main()
