#!/usr/bin/env python3
"""Render a synthesized pair with the compiler's registered_schema_documents().

usage: render_pair.py <pair.json> <out-dir> <file-stem> <projection-artifact-id> <composition-artifact-id>
Serialized exactly as docs/candidates/autonomy-activation-successors/tools/render_tc2.py
(the TC@1/TC@2 precedent): {"canonical": True, **document}, yaml.safe_dump sort_keys=False
width=100 allow_unicode=True.
"""

import json
import sys
from pathlib import Path

import yaml
from l9_semantic_compiler.passes.payload_validation import registered_schema_documents

pair = json.loads(Path(sys.argv[1]).read_text("utf-8"))
out, stem, proj_id, comp_id = Path(sys.argv[2]), sys.argv[3], sys.argv[4], sys.argv[5]
documents = registered_schema_documents(
    pair,
    owner="Quantum-L9/.github",
    projection_artifact_id=proj_id,
    composition_artifact_id=comp_id,
)
for kind, document in zip(("projection", "composition"), documents):
    raw = yaml.safe_dump(
        {"canonical": True, **document}, sort_keys=False, width=100, allow_unicode=True
    )
    (out / f"{stem}_{kind}.schema.yaml").write_text(raw, "utf-8")
    print(kind, document["schema_id"], document["derivation"]["candidate_digest"])
