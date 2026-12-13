"""The one reference triple l9.selector/v2 admits (semantics/selector_model_v2.yaml).

Registration resolves `$.invariants[?(@.id in $sources.contracts[*].source_invariants)]` one hop
from the contracts the same profile selects. Every failure is a gap (L9-UNKNOWN-001), never a
partial result, and the selector stays outside the grammar everywhere else (select_payload).
"""

from __future__ import annotations

import copy
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac

OWNER = "Quantum-L9/.github"
CONTRACTS = {
    "contracts": [
        {"id": "l9.contract/a@1", "source_invariants": ["L9-A-001", "L9-B-001"]},
        {"id": "l9.contract/b@1", "source_invariants": ["L9-B-001"]},
    ]
}
INVARIANTS = {
    "invariants": [
        {"id": "L9-A-001", "scope": "global", "owner": OWNER},
        {"id": "L9-B-001", "scope": "global", "owner": OWNER},
        {"id": "INV-LOCAL", "scope": "semantic_foundation_release"},
    ]
}
SOURCES = {"contracts": {"selectors": ['$.contracts[?(@.id=="l9.contract/a@1")]']}}


class _Tree:
    def __init__(self, contracts, model=True):
        self.contracts = contracts
        self.model = model

    def read(self, rel):
        return b"x" if rel == cac.REFERENCE_CLOSURE_MODEL and self.model else None

    def yaml_or_empty(self, rel):
        return self.contracts if rel == "semantics/contracts.yaml" else {}


class _Reg:
    def __init__(self, contracts=CONTRACTS, model=True):
        self.tree = _Tree(copy.deepcopy(contracts), model)
        self.gaps: list[str] = []


def run(
    sources=SOURCES,
    cls="invariants",
    contracts=CONTRACTS,
    model=True,
    invariants=INVARIANTS,
):
    reg = _Reg(contracts, model)
    cac.Registration._reference_closure(reg, "p", cls, invariants, sources)
    return reg.gaps


class ReferenceClosure(unittest.TestCase):
    def test_resolves_one_hop_from_selected_contracts(self):
        self.assertEqual(run(), [])

    def test_whole_collection_roots_resolve(self):
        self.assertEqual(run({"contracts": {"selectors": ["$.contracts"]}}), [])

    def test_only_on_the_invariants_source(self):
        self.assertIn("admitted only on invariants", run(cls="vocabulary")[0])

    def test_requires_the_v2_model(self):
        self.assertIn("is not registered", run(model=False)[0])

    def test_requires_a_contracts_source(self):
        self.assertIn("no contracts source", run(sources={})[0])

    def test_unresolved_root_selector_is_a_gap(self):
        gaps = run({"contracts": {"selectors": ['$.contracts[?(@.id=="missing@1")]']}})
        self.assertIn("roots unresolved", gaps[0])

    def test_undeclared_cited_invariant_fails_closed(self):
        bad = copy.deepcopy(CONTRACTS)
        bad["contracts"][0]["source_invariants"].append("L9-NOPE-001")
        self.assertIn("cites undeclared 'L9-NOPE-001'", run(contracts=bad)[0])

    def test_non_string_cited_invariant_fails_closed(self):
        bad = copy.deepcopy(CONTRACTS)
        bad["contracts"][0]["source_invariants"].append(7)
        self.assertIn("cites undeclared 7", run(contracts=bad)[0])

    def test_non_global_target_fails_closed(self):
        bad = copy.deepcopy(CONTRACTS)
        bad["contracts"][0]["source_invariants"].append("INV-LOCAL")
        self.assertIn("non-global invariant INV-LOCAL", run(contracts=bad)[0])

    def test_payload_rederivation_stays_outside_the_grammar(self):
        with self.assertRaises(cac.SelectorError):
            cac.select_payload(INVARIANTS, [cac.REFERENCE_CLOSURE_SELECTOR])


if __name__ == "__main__":
    unittest.main()


from _invocation import load_tests  # noqa: F401  one invocation per test
