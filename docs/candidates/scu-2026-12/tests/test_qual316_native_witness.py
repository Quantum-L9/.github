"""QUAL-316: the native compiler's recorded behaviour on the exact v3.50.0 subject.

The receipt ``qual316/native-witness.json`` was produced by ``qual316/run_native_witness.py``,
which runs Quantum-L9/l9-semantic-compiler-engine (read-only, full sha in the receipt) with this
repository's own object store at the subject commit as its candidate authority. CI has no compiler
checkout, so these tests never simulate it. They bind the recorded run to the tree under test, then
check what the compiler did.

F04-1 (a typed unknown must have an owner) is not asserted here: at the recorded engine sha the
compiler emits an ownerless unknown. That is reported to the Foundation CTO as an engine finding
(owner Quantum-L9/l9-semantic-compiler-engine), not encoded as a passing contract.
"""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[4]
RECEIPT = json.loads(
    (Path(__file__).resolve().parents[1] / "qual316" / "native-witness.json").read_text(
        "utf-8"
    )
)
W = RECEIPT["witnesses"]
DEP = "l9.binding/python-dependency-package@1"
GATE = "forbidden:implicit_gate_registration"


def _blob(path: str) -> str:
    return subprocess.run(
        ["git", "hash-object", str(ROOT / "semantics" / path)],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.strip()


def test_receipt_binds_this_subject_and_a_full_engine_sha() -> None:
    assert RECEIPT["schema"] == "l9.qual316.native-witness/v1"
    assert re.fullmatch(r"[0-9a-f]{40}", RECEIPT["engine"]["sha"])
    assert re.fullmatch(r"[0-9a-f]{40}", RECEIPT["subject"]["commit"])
    for path, blob in RECEIPT["subject"]["blobs"].items():
        assert _blob(path) == blob, f"{path} changed since the recorded native run"


def test_installable_dependency_artifact() -> None:
    w = W["installable_dependency_artifact"]
    assert w["product_kind"] == "dependency"
    built = w["as_built"]
    assert built["ir_schema"] == RECEIPT["ir_v2_schema_id"] == "l9.implementation-ir/v2"
    sel = built["binding_selection"]
    assert sel["binding"] == DEP
    assert sel["binding_authority_status"] == "candidate_not_admitted"
    assert sel["candidate_revision"] == RECEIPT["subject"]["commit"]
    # Without a declared ecosystem the artifact stays unresolved; it is never invented.
    assert [u["realization"] for u in sel["unresolved_realizations"]] == [
        "installable_artifact"
    ]
    assert built["receipt_result"] == "unresolved"
    resolved = w["with_python_constraint"]
    assert resolved["result"] == "selected"
    assert resolved["predicates"]["python_ecosystem"] == {"status": "resolved"}
    assert resolved["unresolved_realizations"] == []


def test_public_surfaces_preserved_exactly() -> None:
    w = W["public_surfaces_preserved"]
    assert w["ir_schema"] == "l9.implementation-ir/v2"
    assert w["declared"] == [
        {
            "id": "mission_demand",
            "capability_ref": "l9.cognitive-runtime.capability/mission-demand",
            "contract_ref": "l9.cognitive-runtime.contract/mission-demand@1",
        }
    ]
    assert w["lowered"] == w["declared"]


def test_product_kind_aware_binding() -> None:
    w = W["product_kind_aware"]
    assert w["dependency"]["outcome"] == "returned"
    assert w["dependency"]["value"]["result"] == "selected"
    for kind in ("node", "service"):
        assert w[kind] == {
            "outcome": "raised",
            "error": "SelectionRefused",
            "code": None,
        }


def test_unresolved_bindings_are_rejected_never_selected_into_realization() -> None:
    w = W["unresolved_bindings_rejected"]
    unknown = w["ecosystem_unknown"]
    assert unknown["status"] == "unresolved"
    assert unknown["reason"] == "python_ecosystem_unresolved"
    assert isinstance(unknown["owner"], str) and unknown["owner"].strip()
    assert w["blocks_realization"] is True
    assert w["undeclared_selection"] == {
        "outcome": "raised",
        "error": "SelectionUndeclared",
        "code": "selection_phase_not_declared",
    }


def test_no_implicit_node_or_gate() -> None:
    w = W["no_implicit_node_or_gate"]
    assert [c["requirement"] for c in w["carried"]] == [GATE]
    assert all(c["status"] == "unresolved" for c in w["carried"])
    assert (
        w["carried"][0]["grounded_in"]
        == "product_kinds.yaml#kinds.dependency.forbidden"
    )
    assert w["ir_mentions_gate_registration"] is False
    assert "node" not in w["ir_top_level_keys"]
