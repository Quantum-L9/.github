"""Closure-specific negative controls (pending admission). The gate verifier's controls on the
invariants artifacts are vacuous (its checker refuses the closure selector unconditionally),
so these controls target the compiler's own gated verify-projection: an artifact whose
closure membership was altered and then resealed must be refused."""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
from pathlib import Path

AUTH, ENG, OUT = (Path(a).resolve() for a in sys.argv[1:4])
sys.path.insert(0, str(AUTH / ".claude/skills/l9-projection-admission/scripts"))
import check_admission_closure as cac

GATE = "l9.semantic-compiler.gate/membership-closure-pending-foundation-admission@1"
rev = cac.git_out(AUTH, "rev-parse", "HEAD")
d = OUT / "logs" / "closure-controls"
d.mkdir(parents=True, exist_ok=True)
env = dict(os.environ, PYTHONPATH=str(ENG / "src"))


def verify(p):
    return subprocess.run(
        [
            sys.executable,
            "-m",
            "l9_semantic_compiler",
            "verify-projection",
            "--authority-root",
            str(AUTH),
            "--revision",
            rev,
            "--repository",
            cac.REPOSITORY,
            "--artifact",
            str(p),
            "--pending-admission-gate",
            GATE,
        ],
        capture_output=True,
        text=True,
        env=env,
    )


def reseal(doc):
    doc["projection_digest"] = cac.digest(
        {k: v for k, v in doc.items() if k != "projection_digest"}
    )
    return doc


res = {}
cases = [
    (
        "spv2-drop-L9-DERIVED-001",
        "run-1/l9.projection_strategic-planner-value_2/l9.source_invariants_1.projection.json",
        lambda p: p["invariants"].__setitem__(
            slice(None), [r for r in p["invariants"] if r["id"] != "L9-DERIVED-001"]
        ),
    ),
    (
        "auditor2-drop-L9-AUDIT-001",
        "run-1/l9.projection_auditor-execution_2/l9.source_invariants_1.projection.json",
        lambda p: p["invariants"].__setitem__(
            slice(None), [r for r in p["invariants"] if r["id"] != "L9-AUDIT-001"]
        ),
    ),
    (
        "auditor2-add-second-hop-L9-SCOPE-002-or-extra",
        "run-1/l9.projection_auditor-execution_2/l9.source_invariants_1.projection.json",
        None,
    ),
    (
        "spv2-reorder-members",
        "run-1/l9.projection_strategic-planner-value_2/l9.source_invariants_1.projection.json",
        lambda p: p["invariants"].reverse(),
    ),
]
ledger = __import__("yaml").safe_load((AUTH / "semantics/invariants.yaml").read_text())[
    "invariants"
]
for name, rel, mut in cases:
    doc = json.loads((OUT / rel).read_text())
    if mut is None:
        have = {r["id"] for r in doc["payload"]["invariants"]}
        extra = next(r for r in ledger if r["id"] not in have)
        doc["payload"]["invariants"].append(copy.deepcopy(extra))
        name = f"auditor2-add-unselected-{extra['id']}"
    else:
        mut(doc["payload"])
    p = d / f"{name}.json"
    p.write_text(json.dumps(reseal(doc), sort_keys=True, indent=2))
    r = verify(p)
    (d / f"{name}.stdout.yaml").write_text(r.stdout)
    (d / f"{name}.stderr.txt").write_text(r.stderr)
    code = next(
        (
            l.split(":", 1)[1].strip()
            for l in r.stdout.splitlines()
            if l.strip().startswith(("error_code:", "typed_failure:"))
        ),
        None,
    )
    crit = [
        l.strip()
        for l in r.stdout.splitlines()
        if l.strip().startswith(("criterion:", "result:"))
    ][:3]
    res[name] = {
        "exit": r.returncode,
        "error_code": code,
        "detail": crit,
        "rejected": r.returncode != 0,
    }
(OUT / "closure-controls.json").write_text(
    json.dumps(res, indent=2, sort_keys=True) + "\n"
)
print(json.dumps(res, indent=1))
