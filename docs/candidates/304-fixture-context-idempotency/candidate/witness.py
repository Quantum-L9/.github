#!/usr/bin/env python3
"""Run the #304 witnesses (README section 4) against l9.schema/fixture-ir@1 and @2. Read-only.

usage: witness.py --github-root <tree carrying semantics/fixture_ir{,_v2}.schema.yaml>

Base document: ops/fixtures/fixture-conformance-ir/positive/fixture_ir.yaml (the RC-035 positive).
Each witness is a mutation of it, checked by
  * the .github reference interpreter, scripts/fixture_conformance_ir.py (fixture_ir_violations),
  * the engine's passes/fixture_ir.py (shape, the context rule and the no-law rule), when the
    l9_semantic_compiler package is importable; otherwise its column reads NOT RUN.
Prints one JSON record per witness and exits 1 when any outcome differs from its expectation.
"""

from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import sys
from pathlib import Path

import yaml

CONTEXT_RULE = (
    "invocation_context_appears_only_on_gate_action_steps_and_interface_action_observations"
    "_and_its_values_are_fixture_literals_and_budget_ms_is_a_non_negative_integer"
)
NO_LAW_RULE = "fixture_ir_adds_no_law_and_is_never_semantic_authority"
KEY = "op.mismatch"


def first_when_context(doc: dict) -> dict:
    for case in doc["fixture_cases"]:
        if "context" in case["when"]:
            return case["when"]["context"]
    raise SystemExit("base document has no when.context")


def first_harness_control_step(doc: dict) -> dict:
    for case in doc["fixture_cases"]:
        for step in case["given"]["steps"]:
            if step.get("kind") == "harness_control":
                return step
    raise SystemExit("base document has no harness_control step")


def witnesses(base: dict) -> list[tuple[str, str, dict, str, str]]:
    """(id, schema version, document, expected reference outcome, expected engine outcome)."""
    out = []

    def v(version: str, mutate=None) -> dict:
        doc = copy.deepcopy(base)
        doc["schema"] = f"l9.fixture-ir/{version}"
        if mutate:
            mutate(doc)
        return doc

    def key(value):
        return lambda d: first_when_context(d).__setitem__("idempotency_key", value)

    def on_control(d):
        first_harness_control_step(d)["context"] = {
            "tenant_ref": "tenant.a",
            "principal_ref": "agent.a",
            "idempotency_key": KEY,
        }

    out.append(("P2a", "v2", v("v2", key(KEY)), "accept", "accept"))
    out.append(("P2b", "v2", v("v2"), "accept", "accept"))
    out.append(
        (
            "N1",
            "v2",
            v("v2", key({"$from": {"step": "x", "path": "operation_id"}})),
            "shape",
            "shape",
        )
    )
    out.append(("N2", "v2", v("v2", on_control), CONTEXT_RULE, CONTEXT_RULE))
    out.append(("N3a", "v2", v("v2", key(7)), "shape", "shape"))
    out.append(("N3b", "v2", v("v2", key("")), "shape", "shape"))
    out.append(("N4", "v2", v("v1", key(KEY)), "shape", "shape"))
    # F-304-1: a v1 document carrying the key, against @1. The reference suite leaves the
    # no-law rule external and accepts it; the engine refuses it through that rule.
    out.append(("F-304-1", "v1", v("v1", key(KEY)), "accept", NO_LAW_RULE))
    out.append(("P0", "v1", v("v1"), "accept", "accept"))
    return out


def reference_outcome(module, doc: dict, schema: dict) -> tuple[str, list]:
    found = module.fixture_ir_violations(doc, schema)
    if not found:
        return "accept", []
    rule = found[0][0]
    return ("shape" if rule == module.STRUCTURAL else rule), [
        list(v) for v in found[:3]
    ]


def engine_outcome(doc: dict, schema: dict) -> tuple[str, list]:
    try:
        from l9_semantic_compiler.passes import fixture_ir as engine
    except ImportError:
        return "NOT RUN", []
    found = engine.fixture_ir_violations(
        doc, schema, evidence=None, rules=[CONTEXT_RULE, NO_LAW_RULE]
    )
    if not found:
        return "accept", []
    return found[0]["rule"], found[:3]


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--github-root", required=True, type=Path)
    root = ap.parse_args().github_root
    spec = importlib.util.spec_from_file_location(
        "fixture_conformance_ir", root / "scripts/fixture_conformance_ir.py"
    )
    module = importlib.util.module_from_spec(spec)
    sys.dont_write_bytecode = True
    spec.loader.exec_module(module)
    schemas = {
        "v1": yaml.safe_load(
            (root / "semantics/fixture_ir.schema.yaml").read_text("utf-8")
        ),
        "v2": yaml.safe_load(
            (root / "semantics/fixture_ir_v2.schema.yaml").read_text("utf-8")
        ),
    }
    base = yaml.safe_load(
        (
            root / "ops/fixtures/fixture-conformance-ir/positive/fixture_ir.yaml"
        ).read_text("utf-8")
    )
    failed = 0
    for wid, schema_v, doc, want_ref, want_eng in witnesses(base):
        ref, ref_detail = reference_outcome(module, doc, schemas[schema_v])
        eng, eng_detail = engine_outcome(doc, schemas[schema_v])
        ok = ref == want_ref and (eng == want_eng or eng == "NOT RUN")
        failed += not ok
        print(
            json.dumps(
                {
                    "witness": wid,
                    "schema": f"l9.schema/fixture-ir@{schema_v[1]}",
                    "document": doc["schema"],
                    "reference": ref,
                    "engine": eng,
                    "expected": [want_ref, want_eng],
                    "ok": ok,
                    "reference_detail": ref_detail,
                    "engine_detail": eng_detail,
                },
                default=str,
            )
        )
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
