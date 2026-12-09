"""Auditor check (Quantum-L9/.github#317, harness-surface@2 data_files, P1 criterion 2).

The path rule says each data_files entry names a file. #317 refuses a trailing slash
(`docs/product/`, h16) because it names a directory. A final `.` or `..` segment is the same
fact in another spelling: `docs/product/.` and `docs/product/..` name directories, and
`docs/a.yaml/..` names `docs`. All are document-decidable, so each must be refused under
H_DATA exactly as h16 is. Fails closed: the module missing is an error, not a skip.
"""

import importlib.util
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RULE = "data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository"
DIRECTORY_FORMS = [
    "docs/product/.",
    "docs/product/..",
    "docs/product/product-topology.yaml/..",
]


def _module():
    spec = importlib.util.spec_from_file_location(
        "fixture_conformance_ir_h3", ROOT / "scripts/fixture_conformance_ir.py"
    )
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


class DirectoryForms(unittest.TestCase):
    def test_a_final_dot_segment_is_refused_like_a_trailing_slash(self):
        mod = _module()
        self.assertTrue(mod.data_file_problem("docs/product/"), "h16 baseline")
        for path in DIRECTORY_FORMS:
            with self.subTest(path=path):
                self.assertTrue(mod.data_file_problem(path), f"{path!r} names no file")

    def test_refused_under_h_data_in_a_document(self):
        import yaml

        mod = _module()
        doc = yaml.safe_load(
            (
                ROOT
                / "ops/fixtures/fixture-conformance-ir/positive/harness_surface_v2.yaml"
            ).read_text()
        )
        schema = yaml.safe_load(
            (ROOT / "semantics/harness_surface_v2.schema.yaml").read_text()
        )
        for path in DIRECTORY_FORMS:
            with self.subTest(path=path):
                case = dict(doc, data_files=[*doc["data_files"], path])
                rules = {v[0] for v in mod.harness_surface_violations(case, schema)}
                self.assertIn(RULE, rules)


if __name__ == "__main__":
    unittest.main()
