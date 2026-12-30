#!/usr/bin/env python3
"""Suite for the corpus copies scripts/validate-semantics.py gives its negative cases.

A negative case breaks a copy of the parsed corpus to prove a check fails closed.
The copy is made one ledger at a time, when the case first reads that ledger. This
suite proves the copy is as independent as copy.deepcopy(docs) was, whichever way
the case reaches a ledger, and that the validator fails when a check changes the
corpus every later check reads. No network; it writes nothing.
"""

from __future__ import annotations

import contextlib
import copy
import importlib.util
import io
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
TOOL_PATH = ROOT / "scripts" / "validate-semantics.py"

spec = importlib.util.spec_from_file_location("validate_semantics", TOOL_PATH)
assert spec is not None and spec.loader is not None
vs = importlib.util.module_from_spec(spec)
sys.modules["validate_semantics"] = vs
spec.loader.exec_module(vs)


def corpus() -> dict:
    shared = ["x", "y"]
    return {
        "semantics/a.yaml": {"artifact_id": "a", "items": [{"id": 1}, {"id": 2}]},
        "semantics/b.yaml": {"artifact_id": "b", "left": shared, "right": shared},
        "semantics/c.yaml": {
            "artifact_id": "c",
            "nested": {"deep": {"leaf": [1, 2, 3]}},
        },
    }


# Every way a negative case can get at the ledgers of its copy. Each returns something
# whose ledgers the test then breaks; the source corpus must not change.
REACH = {
    "getitem": lambda case: {key: case[key] for key in list(case)},
    "get": lambda case: {key: case.get(key) for key in list(case)},
    "items": lambda case: dict(case.items()),
    "values": lambda case: list(case.values()),
    "dict()": dict,
    "unpack": lambda case: {**case},
    "copy()": lambda case: case.copy(),
    "copy.copy": copy.copy,
    "copy.deepcopy": copy.deepcopy,
    "or": lambda case: case | {},
    "ror": lambda case: {} | case,
    "pop": lambda case: [case.pop(key) for key in list(case)],
    "popitem": lambda case: [case.popitem()[1] for _ in range(len(case))],
    "setdefault": lambda case: [case.setdefault(key, {}) for key in list(case)],
    "nested case": lambda case: vs.CorpusCase(case),
    "comprehension": lambda case: {key: value for key, value in case.items()},
}


class CorpusCaseIndependence(unittest.TestCase):
    def test_no_route_to_a_ledger_reaches_the_source(self) -> None:
        for name, reach in REACH.items():
            with self.subTest(route=name):
                docs = corpus()
                before = vs.corpus_digest(docs)
                pristine = copy.deepcopy(docs)
                reached = reach(vs.CorpusCase(docs))
                ledgers = (
                    list(reached.values()) if isinstance(reached, dict) else reached
                )
                self.assertEqual(len(ledgers), len(docs))
                for ledger in ledgers:
                    ledger["artifact_id"] = "broken"
                    ledger.setdefault("added", []).append("x")
                self.assertEqual(vs.corpus_digest(docs), before)
                self.assertEqual(docs, pristine)

    def test_in_place_updates_do_not_reach_the_source(self) -> None:
        docs = corpus()
        before = vs.corpus_digest(docs)
        case = vs.CorpusCase(docs)
        case["semantics/a.yaml"]["items"].append({"id": 3})
        del case["semantics/b.yaml"]
        case["semantics/new.yaml"] = {"artifact_id": "new"}
        case.update({"semantics/c.yaml": {"artifact_id": "replaced"}})
        case |= {"semantics/d.yaml": {"artifact_id": "d"}}
        case["semantics/d.yaml"]["artifact_id"] = "changed"
        self.assertEqual(vs.corpus_digest(docs), before)
        self.assertEqual(case["semantics/d.yaml"], {"artifact_id": "changed"})
        self.assertNotIn("semantics/b.yaml", case)

    def test_one_case_never_sees_another(self) -> None:
        docs = corpus()
        first = vs.CorpusCase(docs)
        first["semantics/a.yaml"]["items"].clear()
        second = vs.CorpusCase(docs)
        self.assertEqual(second["semantics/a.yaml"], corpus()["semantics/a.yaml"])
        child = vs.CorpusCase(first)
        child["semantics/a.yaml"]["items"].append("child")
        self.assertEqual(first["semantics/a.yaml"]["items"], [])

    def test_a_copy_equals_what_deepcopy_gave(self) -> None:
        docs = corpus()
        case = vs.CorpusCase(docs)
        expected = copy.deepcopy(docs)
        self.assertEqual(list(case), list(expected))
        self.assertEqual(list(case.keys()), list(expected.keys()))
        self.assertEqual(len(case), len(expected))
        self.assertIn("semantics/a.yaml", case)
        self.assertNotIn("semantics/z.yaml", case)
        self.assertIsNone(case.get("semantics/z.yaml"))
        self.assertEqual(dict(case), expected)
        self.assertEqual(case, expected)
        # Sharing inside one ledger survives, as it does under copy.deepcopy.
        ledger = case["semantics/b.yaml"]
        self.assertIs(ledger["left"], ledger["right"])
        self.assertIsNot(ledger["left"], docs["semantics/b.yaml"]["left"])

    def test_a_ledger_nobody_reads_is_not_copied(self) -> None:
        docs = corpus()
        case = vs.CorpusCase(docs)
        read = case["semantics/a.yaml"]
        self.assertIsNot(read, docs["semantics/a.yaml"])
        self.assertEqual(read, docs["semantics/a.yaml"])
        self.assertIs(
            dict.__getitem__(case, "semantics/c.yaml"), docs["semantics/c.yaml"]
        )
        self.assertIs(case["semantics/a.yaml"], read)


class CorpusGuard(unittest.TestCase):
    def test_digest_sees_a_change_at_any_depth(self) -> None:
        docs = corpus()
        before = vs.corpus_digest(docs)
        docs["semantics/c.yaml"]["nested"]["deep"]["leaf"].append(4)
        self.assertNotEqual(vs.corpus_digest(docs), before)
        docs = corpus()
        del docs["semantics/b.yaml"]
        self.assertNotEqual(vs.corpus_digest(docs), before)

    def test_no_object_is_shared_between_two_ledgers_of_this_tree(self) -> None:
        """Copying one ledger at a time equals copy.deepcopy(docs) only if this holds."""
        docs = vs.check_sc001(ROOT, vs.Report())
        owner: dict[int, str] = {}
        for path, ledger in docs.items():
            stack = [ledger]
            while stack:
                node = stack.pop()
                if not isinstance(node, (dict, list)):
                    continue
                self.assertEqual(owner.setdefault(id(node), path), path)
                stack.extend(node.values() if isinstance(node, dict) else node)

    def _run_with_checks_stubbed(self, mutate: bool) -> tuple[int, str]:
        """main() on this tree with every check but SC-001 and SC-009 replaced."""
        saved = {}
        for name in dir(vs):
            if name.startswith("check_") and name not in ("check_sc001", "check_sc009"):
                saved[name] = getattr(vs, name)
                setattr(vs, name, lambda *args, **kwargs: None)

        def rogue(docs: dict, report) -> None:
            next(iter(docs.values()))["artifact_id"] = "changed by a check"

        if mutate:
            vs.check_sc003 = rogue
        out = io.StringIO()
        try:
            with contextlib.redirect_stdout(out):
                code = vs.main(["--root", str(ROOT)])
        finally:
            for name, value in saved.items():
                setattr(vs, name, value)
        return code, out.getvalue()

    def test_a_check_that_changes_the_corpus_fails_the_run(self) -> None:
        code, out = self._run_with_checks_stubbed(mutate=True)
        self.assertNotEqual(code, 0)
        self.assertRegex(out, r"FAIL SC-009 .*changed the parsed corpus")

    def test_an_unchanged_corpus_raises_no_such_failure(self) -> None:
        _, out = self._run_with_checks_stubbed(mutate=False)
        self.assertNotIn("changed the parsed corpus", out)


if __name__ == "__main__":
    unittest.main()
