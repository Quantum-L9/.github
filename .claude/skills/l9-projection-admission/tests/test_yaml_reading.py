"""load_yaml reads by libyaml only what PyYAML's own parser reads the same.

libyaml is about eight times faster and accepts text the pure parser refuses, so a plain
switch would let a ledger that is refused today be admitted.
"""

from __future__ import annotations

import importlib.util
import sys
import unittest
from pathlib import Path
from typing import Any
from unittest import mock

import yaml

SCRIPTS = Path(__file__).resolve().parents[1] / "scripts"
sys.path.insert(0, str(SCRIPTS))

import check_admission_closure as cac  # noqa: E402

SEMANTICS = Path(__file__).resolve().parents[4] / "semantics"

DUPLICATES = {
    "top level": b"a: 1\nb: 2\na: 3\n",
    "nested": b"x:\n  y:\n    k: 1\n    k: 2\n",
    "in a sequence": b"- id: a\n  id: b\n",
    "flow mapping": b"x: {k: 1, k: 2}\n",
    "quoted and plain": b"a: 1\n'a': 2\n",
    "beside a merge": b"base: &b {k: 1}\nx:\n  <<: *b\n  k: 2\n",
    "in text libyaml may not read": b"q: ok?\na: 1\na: 2\n",
}
MALFORMED = {
    "unclosed flow": b"a: [1, 2\n",
    "bad indentation": b"a: 1\n  b: 2\n",
    "unknown alias": b"a: *missing\n",
    "unclosed quote": b'a: "x\n',
    "not UTF-8": b"a: \xff\n",
    "an object tag": b"a: !!python/object/apply:os.getcwd []\n",
    "an unhashable key": b"? [a, b]\n: c\n",
    "an impossible date": b"a: 2026-02-31\n",
}
#: libyaml alone reads each of these otherwise than the pure parser.
DISAGREE = {
    "tab before a comma": b"a: [b\t, c]\n",
    "question mark in a flow sequence": b"a: [b? , c]\n",
    "comment on a block header": b"a: |#x\n  b\n",
    "comment on a directive": b"%YAML 1.2#x\n---\na: 1\n",
    "byte order mark inside": b"a: 1\n\xef\xbb\xbf# b: 2\nc: 3\n",
    "bare tag": b"a: !\n",
}


def read(loader: Any, data: bytes) -> tuple[str, str]:
    """The value's repr, which tells 1 from 1.0 and True, or the refusal."""
    try:
        return "value", repr(loader(data))
    except Exception as exc:  # noqa: BLE001 - the refusal is what is compared
        return type(exc).__name__, str(exc)


def pure(data: bytes) -> Any:
    return yaml.load(data, Loader=cac._UniqueKeyLoader)


def libyaml(data: bytes) -> Any:
    return yaml.load(data, Loader=cac._FastUniqueKeyLoader)


class YamlReadingTests(unittest.TestCase):
    def test_a_repeated_key_is_refused_by_either_parser(self):
        for name, data in DUPLICATES.items():
            for loader in (cac.load_yaml, pure, libyaml):
                with self.subTest(name, loader=loader.__name__):
                    with self.assertRaisesRegex(yaml.YAMLError, "duplicate mapping"):
                        loader(data)

    def test_a_refusal_is_the_pure_parsers_word_for_word(self):
        for name, data in {**DUPLICATES, **MALFORMED}.items():
            with self.subTest(name):
                refused = read(cac.load_yaml, data)
                self.assertNotEqual(refused[0], "value")
                self.assertEqual(refused, read(pure, data))

    @unittest.skipUnless(yaml.__with_libyaml__, "PyYAML was built without libyaml")
    def test_text_the_parsers_read_apart_is_read_by_the_pure_one(self):
        for name, data in DISAGREE.items():
            with self.subTest(name):
                self.assertNotEqual(read(libyaml, data), read(pure, data))
                self.assertEqual(read(cac.load_yaml, data), read(pure, data))

    @unittest.skipUnless(yaml.__with_libyaml__, "PyYAML was built without libyaml")
    def test_every_ledger_reads_the_same_and_most_by_libyaml(self):
        ledgers = sorted(SEMANTICS.rglob("*.yaml"))
        fast = 0
        for path in ledgers:
            data = path.read_bytes()
            with mock.patch.object(
                cac, "_UniqueKeyLoader", side_effect=AssertionError("pure parser")
            ):
                by_libyaml = read(cac._read_yaml, data)
            if by_libyaml[0] == "value":
                fast += 1
                with self.subTest(path.name):
                    self.assertEqual(by_libyaml, read(pure, data))
        self.assertGreater(fast, len(ledgers) // 2)

    def test_without_libyaml_the_pure_parser_reads_everything(self):
        spec = importlib.util.spec_from_file_location(
            "closure_without_libyaml", SCRIPTS / "check_admission_closure.py"
        )
        module = importlib.util.module_from_spec(spec)
        with (
            mock.patch.dict(sys.modules, {spec.name: module}),
            mock.patch.object(yaml, "CSafeLoader", create=True),
        ):
            del yaml.CSafeLoader
            spec.loader.exec_module(module)
        self.assertTrue(issubclass(module._FastUniqueKeyLoader, yaml.SafeLoader))
        for name, data in {**DUPLICATES, **MALFORMED, **DISAGREE}.items():
            with self.subTest(name):
                self.assertEqual(read(module.load_yaml, data), read(pure, data))


from _invocation import load_tests  # noqa: E402, F401  one invocation per test

if __name__ == "__main__":
    unittest.main()
