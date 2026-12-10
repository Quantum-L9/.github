#!/usr/bin/env python3
"""Render the synthesized TC@2 pair with the compiler's registered_schema_documents().

usage: render_tc2.py <pair.json> <out-dir>
Writes technical_coordination_v2_{projection,composition}.schema.yaml exactly as the
TC@1 precedent serialized them ({"canonical": True, **document}, yaml.safe_dump
sort_keys=False width=100 allow_unicode=True).
"""

import json
import sys
from pathlib import Path

import yaml
from l9_semantic_compiler.passes.payload_validation import registered_schema_documents

pair = json.loads(Path(sys.argv[1]).read_text("utf-8"))
out = Path(sys.argv[2])
documents = registered_schema_documents(
    pair,
    owner="Quantum-L9/.github",
    projection_artifact_id="l9.schema/technical-coordination-projection@2",
    composition_artifact_id="l9.schema/technical-coordination-composition@2",
)
for kind, document in zip(("projection", "composition"), documents):
    raw = yaml.safe_dump(
        {"canonical": True, **document}, sort_keys=False, width=100, allow_unicode=True
    )
    (out / f"technical_coordination_v2_{kind}.schema.yaml").write_text(raw, "utf-8")
    print(kind, document["schema_id"], document["derivation"]["candidate_digest"])
