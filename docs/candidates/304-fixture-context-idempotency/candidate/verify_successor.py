#!/usr/bin/env python3
"""Check that candidate fixture-ir@2 is @1 plus exactly one optional property. Read-only.

usage: verify_successor.py --v1 <fixture_ir.schema.yaml> --v2 <fixture_ir_v2.schema.yaml>

Holds when:
  * @1 bytes have sha256 8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14;
  * after removing the four context descriptors' idempotency_key entries and reverting the
    declared metadata delta (artifact_id, successor_of, canonical_source.artifact, purpose,
    witness, interim_law_input.follow_up, harness.context, properties.schema.const), v2 equals v1;
  * every removed entry is exactly {type: string}, sits under a `context` descriptor, and is not
    in that descriptor's `required`;
  * the context descriptors are exactly the four that @1 declares.
Exit 0 when every check holds, 1 otherwise.
"""

from __future__ import annotations

import argparse
import copy
import hashlib
import sys
from pathlib import Path
from typing import Any

import yaml

V1_SHA256 = "8d9443ba1222171c06464af7279081e19f79be5e0ce2e172e22c08e18dff4a14"
KEY = "idempotency_key"
FREE_TEXT_OR_IDENTITY = (
    ("artifact_id",),
    ("successor_of",),
    ("canonical_source", "artifact"),
    ("purpose",),
    ("witness",),
    ("interim_law_input", "follow_up"),
    ("harness", "context"),
    ("properties", "schema", "const"),
)


def context_descriptors(node: Any, path: str = "$") -> list[tuple[str, dict]]:
    found = []
    if isinstance(node, dict):
        for key, child in node.items():
            here = f"{path}.{key}"
            if key == "context" and isinstance(child, dict) and "properties" in child:
                found.append((here, child))
            found.extend(context_descriptors(child, here))
    elif isinstance(node, list):
        for index, item in enumerate(node):
            found.extend(context_descriptors(item, f"{path}[{index}]"))
    return found


def drop(doc: dict, keys: tuple[str, ...]) -> None:
    node = doc
    for key in keys[:-1]:
        if not isinstance(node, dict) or key not in node:
            return
        node = node[key]
    if isinstance(node, dict):
        node.pop(keys[-1], None)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--v1", required=True, type=Path)
    ap.add_argument("--v2", required=True, type=Path)
    args = ap.parse_args()
    failures: list[str] = []

    def check(ok: bool, message: str) -> None:
        print(("PASS " if ok else "FAIL ") + message)
        if not ok:
            failures.append(message)

    raw1 = args.v1.read_bytes()
    check(
        hashlib.sha256(raw1).hexdigest() == V1_SHA256, f"@1 sha256 is {V1_SHA256[:12]}…"
    )
    v1, v2 = yaml.safe_load(raw1), yaml.safe_load(args.v2.read_text("utf-8"))

    ctx1, ctx2 = context_descriptors(v1), context_descriptors(v2)
    check(
        [p for p, _ in ctx1] == [p for p, _ in ctx2] and len(ctx1) == 4,
        f"the same four context descriptors in both ({len(ctx1)}, {len(ctx2)})",
    )
    stripped = copy.deepcopy(v2)
    for (path, d1), (_, d2) in zip(ctx1, context_descriptors(stripped)):
        added = sorted(set(d2["properties"]) - set(d1["properties"]))
        check(added == [KEY], f"{path}: adds exactly {KEY} ({added})")
        check(
            d2["properties"].get(KEY) == {"type": "string"},
            f"{path}: {KEY} is {{type: string}}",
        )
        check(KEY not in d2.get("required", []), f"{path}: {KEY} is optional")
        check(d2.get("required") == d1.get("required"), f"{path}: required unchanged")
        d2["properties"].pop(KEY, None)

    base = copy.deepcopy(v1)
    for keys in FREE_TEXT_OR_IDENTITY:
        drop(stripped, keys)
        drop(base, keys)
    check(stripped == base, "everything else in @2 equals @1")
    check(
        v2.get("successor_of") == "l9.schema/fixture-ir@1",
        "successor_of l9.schema/fixture-ir@1",
    )
    check(
        v2.get("artifact_id") == "l9.schema/fixture-ir@2",
        "artifact_id l9.schema/fixture-ir@2",
    )
    check(
        v2["properties"]["schema"]["const"] == "l9.fixture-ir/v2",
        "payload const l9.fixture-ir/v2",
    )
    check(
        v2.get("semantic_rules") == v1.get("semantic_rules"), "semantic_rules unchanged"
    )
    check(v2.get("enforcement") == v1.get("enforcement"), "enforcement unchanged")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
