"""Read-only negative controls for autonomy@1 + technical-coordination@3 (M-ASN-FND-170).

Projects tc@2, tc@3 and autonomy@1 with the compiler's own project_profile() (selector
evaluation and registered payload-schema validation are the compiler's, not this script's)
at an exact authority revision, then compares the selected node sets.

A node is one selected leaf, keyed (source_class, path); list items carrying an `id` are
keyed by that id, so ordering cannot hide a difference.

usage: negative_controls.py <github-checkout> <revision>
"""

import json
import sys
from importlib.metadata import version

from l9_semantic_compiler.engine.candidate_authority import CandidateCanonicalAuthority
from l9_semantic_compiler.passes.projection import (
    project_profile,
    resolve_projection_profile,
)

root, revision = sys.argv[1], sys.argv[2]
authority = CandidateCanonicalAuthority(root, revision, repository="Quantum-L9/.github")


def leaves(value, path):
    if isinstance(value, dict):
        for key in sorted(value):
            yield from leaves(value[key], f"{path}.{key}")
    elif (
        isinstance(value, list)
        and value
        and all(isinstance(v, dict) and "id" in v for v in value)
    ):
        for item in value:
            yield from leaves(item, f"{path}[id={item['id']}]")
    else:
        yield path, json.dumps(value, sort_keys=True)


def project(ref):
    profile = resolve_projection_profile(authority, ref)
    pins = {}
    for cls in profile.record["sources"]:
        source = authority.resolve_source(profile.catalog, cls)
        pins[source.ref] = source.document.digest
    artifacts = project_profile(
        authority,
        profile_ref=ref,
        profile_digest=profile.digest,
        source_pins=pins,
        compiler_version=version("l9-semantic-compiler"),
    )
    nodes, records = set(), {}
    by_ref = {
        authority.resolve_source(profile.catalog, c).ref: c
        for c in profile.record["sources"]
    }
    for artifact in artifacts:
        cls = by_ref[artifact["source_ref"]]
        payload = artifact["payload"]
        for path, leaf in leaves(payload, "$"):
            nodes.add((cls, path, leaf))
        records[cls] = sorted(
            {
                p.split("]")[0] + "]" if "[id=" in p else ".".join(p.split(".")[:3])
                for p, _ in leaves(payload, "$")
            }
        )
    return nodes, records


tc2, r2 = project("l9.projection/technical-coordination@2")
tc3, r3 = project("l9.projection/technical-coordination@3")
auto, ra = project("l9.projection/autonomy@1")
autonomy_ids = {"L9-AUTONOMY-001", "L9-AUTONOMY-002", "L9-AUTONOMY-003"}


def ids(records):
    return {
        p.split("[id=")[1].rstrip("]")
        for p in records.get("invariants", [])
        if "[id=" in p
    }


checks = {
    "tc@3 selects no L9-AUTONOMY id": not (ids(r3) & autonomy_ids),
    "autonomy@1 selects all three L9-AUTONOMY ids": ids(ra) == autonomy_ids,
    "autonomy@1 selects $.terms.bounded_autonomy": "$.terms.bounded_autonomy"
    in ra.get("vocabulary", []),
    "tc@3 does not select $.terms.bounded_autonomy": "$.terms.bounded_autonomy"
    not in r3.get("vocabulary", []),
    "tc@3 and autonomy@1 are disjoint": not (tc3 & auto),
    "tc@3 union autonomy@1 equals tc@2 exactly": (tc3 | auto) == tc2,
}
print(f"revision={revision}")
for name, (n, r) in {
    "tc@2": (tc2, r2),
    "tc@3": (tc3, r3),
    "autonomy@1": (auto, ra),
}.items():
    per = {cls: len(v) for cls, v in sorted(r.items())}
    print(
        f"{name}: leaf_nodes={len(n)} selected_records={sum(per.values())} per_class={per}"
    )
print(
    f"union leaf_nodes={len(tc3 | auto)} (tc@2 {len(tc2)}); missing={sorted(tc2 - (tc3 | auto))[:5]} extra={sorted((tc3 | auto) - tc2)[:5]}"
)
for name, ok in checks.items():
    print(("PASS " if ok else "FAIL ") + name)
sys.exit(0 if all(checks.values()) else 1)
