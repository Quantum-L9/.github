"""Run the frozen legacy reader from a directory of pinned copies.

Usage: legacy_reader_driver.py PINNED_DIR REPO MAIN_REF VERSION

``admission_runtime.legacy_evidence`` extracts the reader at ``LEGACY_READER_PIN`` into
PINNED_DIR after checking every file digest, then runs this driver, so only the pinned bytes are
imported (the pinned directory is placed first on ``sys.path``; this skill's working copies are
not on it). It prints the reader's subject-independent ``release_admission`` evidence for
VERSION as canonical JSON (sorted keys) and nothing else.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def main(argv: list[str]) -> int:
    pinned, repo, main_ref, version = argv
    here = str(Path(__file__).resolve().parent)
    sys.path[:] = [p for p in sys.path if Path(p or ".").resolve() != Path(here)]
    sys.path.insert(0, pinned)
    import check_admission_closure as cac
    import verify_admission_evidence as reader

    if Path(reader.__file__).resolve().parent != Path(pinned).resolve():
        raise SystemExit("legacy reader did not load from the pinned directory")
    proof = reader.release_admission(
        Path(repo), cac.Tree(Path(repo), main_ref), version
    )
    sys.stdout.write(json.dumps(proof, sort_keys=True) + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
