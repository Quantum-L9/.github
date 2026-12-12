"""Read-only: canonical-JSON digest of the registration records of each v3.59.0 subject.

Usage: python subject_digests_3590.py <checkout> <ref>
"""

import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
ref = sys.argv[2]
sys.path.insert(0, str(repo / ".claude/skills/l9-projection-admission/scripts"))
import check_admission_closure as cac

tree = cac.Tree(repo, ref)
OWN = {
    "projection_profiles": [
        "l9.projection/autonomy@1",
        "l9.projection/technical-coordination@3",
    ],
    "composition_profiles": [
        "l9.compose/autonomy@1",
        "l9.compose/technical-coordination@3",
    ],
    "schemas": [
        "autonomy_composition.schema.yaml",
        "autonomy_projection.schema.yaml",
        "technical_coordination_v3_composition.schema.yaml",
        "technical_coordination_v3_projection.schema.yaml",
    ],
}
V3570 = {
    "vocabulary_terms": ["product_authored_source"],
    "canonical_sources": ["l9.source/artifact-model@1", "l9.source/ir-catalog@1"],
    "schemas": ["fixture_ir_v2.schema.yaml"],
}
cumulative = {
    k: sorted(set(OWN.get(k, [])) | set(V3570.get(k, [])))
    for k in set(OWN) | set(V3570)
}
subjects = {
    "autonomy@1+tc@3 (own)": OWN,
    "v3.57.0 union": V3570,
    "cumulative on main": cumulative,
}
for name, given in subjects.items():
    subject = {k: given.get(k, []) for k in (*cac.ITEM_KINDS, "revisions")}
    result = cac.registration(tree, subject)
    records = result["records"]
    print(
        f"{name}: status={result['status']} gaps={result['gaps']} records={len(records)} "
        f"digest={cac.digest(records)}"
    )
