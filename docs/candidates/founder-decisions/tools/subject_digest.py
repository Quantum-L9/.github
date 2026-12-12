"""Read-only: canonical-JSON digest of the registration records of a subject.

Usage: python subject_digest.py <checkout> <ref> <subject.json> [<subject.json> ...]
"""
import json
import sys
from pathlib import Path

repo = Path(sys.argv[1]).resolve()
ref = sys.argv[2]
sys.path.insert(0, str(repo / ".claude/skills/l9-projection-admission/scripts"))
import check_admission_closure as cac  # noqa: E402

tree = cac.Tree(repo, ref)
for path in sys.argv[3:]:
    given = json.loads(Path(path).read_text("utf-8"))
    subject = {k: given.get(k, []) for k in (*cac.ITEM_KINDS, "revisions")}
    result = cac.registration(tree, subject)
    records = result["records"]
    print(f"{path}: status={result['status']} gaps={result['gaps']} records={len(records)} "
          f"digest={cac.digest(records)}")
