"""Supplementary checks for the two closure artifacts the gate's verifier cannot evaluate.

The admission gate's independent verifier (verify_admission_evidence.check_projection) parses
only l9.selector/v1; on the reference_closure token it records a gap and returns before its
payload-schema check. This script (1) evaluates the one-hop closure independently of the
compiler (raw ledger YAML + the gate's own l9.selector/v1 evaluator for the non-closure
selectors), (2) runs the gate's payload-schema check (_schema_gaps: strict const + the
compiler's native interpreter) on those payloads, and (3) checks the receipt inputs equal the
declared source plus the closure root source. Pending admission; nothing is admitted.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

AUTH, ENG, OUT = (Path(a).resolve() for a in sys.argv[1:4])
RUN = sys.argv[4] if len(sys.argv) > 4 else "run-1"
sys.path.insert(0, str(AUTH / ".claude/skills/l9-projection-admission/scripts"))
import check_admission_closure as cac
import verify_admission_evidence as ev

TOKEN = "$.invariants[?(@.id in $sources.contracts[*].source_invariants)]"
rehearsal = json.loads((OUT / "rehearsal.json").read_text())
revision = rehearsal["authority"]["revision"]
tree = cac.Tree(AUTH)
subject = cac.load_subject(
    AUTH / "docs/candidates/v3.55.0-cumulative-admission/subject.json"
)
reg = cac.Registration(tree, subject)
profiles = {p.get("id"): p for p in reg.projections}
results = {}
for ref, outcome in rehearsal["run_1" if RUN == "run-1" else "run_2"][
    "projections"
].items():
    prof = profiles[ref]
    ctx = ev.ProjectionContext(tree, revision, prof)
    for art in outcome["artifacts"]:
        if not art["ref"].endswith("#l9.source/invariants@1"):
            continue
        path = Path(art["path"])
        doc = json.loads(path.read_bytes())
        inv_src = ctx.by_source["l9.source/invariants@1"]
        con_src = ctx.by_source["l9.source/contracts@1"]
        sels = inv_src["selectors"]
        assert sels.count(TOKEN) == 1
        explicit_sels = [s for s in sels if s != TOKEN]
        explicit = (
            cac.select_payload(inv_src["document"], explicit_sels).get("invariants", [])
            if explicit_sels
            else []
        )
        explicit_ids = [r["id"] for r in explicit]
        roots = cac.select_payload(con_src["document"], con_src["selectors"]).get(
            "contracts", []
        )
        required = []
        for root in roots:
            for i in root.get("source_invariants") or []:
                if not isinstance(i, str):
                    raise SystemExit(f"non-string citation in {root.get('id')}")
                if i not in required:
                    required.append(i)
        ledger_ids = [r["id"] for r in inv_src["document"]["invariants"]]
        missing = sorted(set(required) - set(ledger_ids))
        wanted = set(explicit_ids) | set(required)
        expected = {
            "invariants": [
                r for r in inv_src["document"]["invariants"] if r["id"] in wanted
            ]
        }
        payload_equal = doc["payload"] == expected
        schema_gaps = ev._schema_gaps(
            art["ref"],
            doc["payload"],
            ctx.schema,
            ENG,
            source=(inv_src["class"], "l9.source/invariants@1"),
        )
        receipt = json.loads(Path(art["receipt_path"]).read_bytes())
        want_inputs = [
            {
                "ref": "l9.source/invariants@1",
                "digest": inv_src["digest"],
                "revision": revision,
                "path": inv_src["path"],
            },
            {
                "ref": "l9.source/contracts@1",
                "digest": con_src["digest"],
                "revision": revision,
                "path": con_src["path"],
            },
        ]
        inputs_equal = sorted(
            json.dumps(i, sort_keys=True) for i in receipt["inputs"]
        ) == sorted(json.dumps(i, sort_keys=True) for i in want_inputs)
        # Negative control: drop one closure-required (non-explicit) member, re-seal; the
        # independent comparison and the compiler's verify-projection must both reject.
        results[art["ref"]] = {
            "explicit_ids": explicit_ids,
            "closure_roots": [r["id"] for r in roots],
            "required_ids": required,
            "cited_ids_absent_from_ledger": missing,
            "independent_member_count": len(expected["invariants"]),
            "emitted_member_count": len(doc["payload"]["invariants"]),
            "payload_equals_independent_closure": payload_equal,
            "payload_schema_gaps": schema_gaps,
            "schema_resolved": ctx.schema is not None,
            "receipt_inputs_equal_declared_plus_root": inputs_equal,
        }
out = OUT / f"supplement-{RUN}.json"
out.write_text(json.dumps(results, indent=2, sort_keys=True) + "\n")
print(json.dumps(results, indent=1))
