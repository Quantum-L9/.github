"""Auditor check F02 (scu-2026-12, Quantum-L9/.github#317, harness-surface@2 data_files).

Rule `data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository`
claims the declared data files are unique. Uniqueness is over the repository file a
path denotes, not over its spelling. A surface that declares one file under two
spellings must be rejected under that rule, either as a duplicate or by refusing the
non-canonical spelling. Both outcomes satisfy this check; acceptance does not.

The check is two-sided. Paths that name different files (case, extension, sibling,
a dotted file name) must stay accepted, so rejecting every non-identical pair, or
every path containing a dot, does not pass. Fails closed: a missing runner, schema,
fixture or rule is an error, never a skip.
"""

import importlib.util
import itertools
import posixpath
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
RUNNER = ROOT / "scripts" / "fixture_conformance_ir.py"
SCHEMA = ROOT / "semantics" / "harness_surface_v2.schema.yaml"
POSITIVE = ROOT / "ops/fixtures/fixture-conformance-ir/positive/harness_surface_v2.yaml"
RULE = "data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository"
FILE = "docs/specimen.yaml"

# Spellings of FILE. Each must collide with FILE, and with each other.
SPELLINGS = [
    "docs/./specimen.yaml",  # inner ./
    "./docs/specimen.yaml",  # leading ./
    "././docs/specimen.yaml",  # repeated leading ./
    "docs/././specimen.yaml",  # repeated inner ./
    "docs//specimen.yaml",  # double slash
    "docs///specimen.yaml",  # triple slash
    ".//docs/specimen.yaml",  # leading ./ then empty segment
    "docs/../docs/specimen.yaml",  # a/../a
    "docs/sub/../specimen.yaml",  # descend then return
    "docs/a/b/../../specimen.yaml",  # two levels down and back
    "x/../docs/specimen.yaml",  # sibling detour from the root
    "docs/./sub/.././specimen.yaml",  # mixed
]

# Different files: must not be reported under RULE when declared with FILE.
DISTINCT = [
    "docs/Specimen.yaml",  # POSIX paths are case-sensitive
    "docs/specimen.yml",
    "docs/specimen.yaml.bak",
    "docs/sub/specimen.yaml",
    "specimen.yaml",
    "docs/.specimen.yaml",  # a hidden file, not a ./ segment
    "docs/specimen..yaml",  # dots inside a name are not segments
    "docs/..specimen.yaml",
]


def _runner():
    spec = importlib.util.spec_from_file_location("f02_fixture_conformance_ir", RUNNER)
    if spec is None or spec.loader is None:
        raise AssertionError(f"cannot load {RUNNER}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class F02DataFilesSpellings(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.runner = _runner()
        cls.schema = yaml.safe_load(SCHEMA.read_text(encoding="utf-8"))
        cls.base = yaml.safe_load(POSITIVE.read_text(encoding="utf-8"))
        if RULE not in cls.schema["semantic_rules"]:
            raise AssertionError(f"{RULE} is not a semantic rule of {SCHEMA}")

    def rules_for(self, paths):
        doc = dict(self.base)
        doc["schema"] = "l9.harness-surface/v2"
        doc["data_files"] = list(paths)
        return {v[0] for v in self.runner.harness_surface_violations(doc, self.schema)}

    def test_baseline_single_file_is_accepted(self):
        self.assertNotIn(RULE, self.rules_for([FILE]))

    def test_spellings_are_the_same_file(self):
        for spelling in SPELLINGS:
            with self.subTest(spelling=spelling):
                self.assertEqual(posixpath.normpath(spelling), FILE)

    def test_canonical_plus_spelling_is_rejected(self):
        for spelling in SPELLINGS:
            for pair in ([FILE, spelling], [spelling, FILE]):
                with self.subTest(pair=pair):
                    self.assertIn(
                        RULE, self.rules_for(pair), f"{pair!r} name one file but pass"
                    )

    def test_two_noncanonical_spellings_are_rejected(self):
        for first, second in itertools.pairwise(SPELLINGS):
            with self.subTest(pair=(first, second)):
                self.assertIn(RULE, self.rules_for([first, second]))

    def test_distinct_files_stay_accepted(self):
        for other in DISTINCT:
            with self.subTest(other=other):
                self.assertNotEqual(posixpath.normpath(other), FILE)
                self.assertNotIn(
                    RULE, self.rules_for([FILE, other]), f"{other!r} is another file"
                )


if __name__ == "__main__":
    unittest.main()
