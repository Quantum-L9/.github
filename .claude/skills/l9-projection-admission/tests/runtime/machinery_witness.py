"""Witness driver for the verifier-machinery tests (FND-L7 T2, finding F01).

Usage: machinery_witness.py <scripts-dir> <checkout> <version> <ref> <github.json>

Imports ``admission_runtime`` from *scripts-dir* (a copy of the skill's scripts rooted in a
scenario working copy, as when the skill runs from a candidate's checkout) and prints the
verdict of ``evaluate_release(checkout, version, github=..., ref=ref)`` as JSON. Only the
arguments every revision of the runtime accepts are passed, so the same witness runs on the
pre-fix and the fixed runtime.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

scripts, checkout, version, ref, records = sys.argv[1:6]
sys.path.insert(0, scripts)
import admission_runtime as rt

raw = json.loads(Path(records).read_text(encoding="utf-8"))
github = rt.RecordedGitHub(
    pulls={int(k): v for k, v in raw["pulls"].items()},
    reviews={int(k): v for k, v in raw["reviews"].items()},
    comments={int(k): v for k, v in raw["comments"].items()},
    permissions=raw["permissions"],
    main_commits=set(raw["main_commits"]),
)
verdict = rt.evaluate_release(Path(checkout), version, github=github, ref=ref)
print(
    json.dumps(
        {
            "status": verdict.status,
            "reasons": verdict.reasons,
            "verifier_base": verdict.verifier_base,
        }
    )
)
