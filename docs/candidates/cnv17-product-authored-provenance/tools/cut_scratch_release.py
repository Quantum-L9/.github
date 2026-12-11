"""Cut a scratch successor release record for the CNV-17 candidate, for prediction only.

Writes docs/semantic-foundation/<version>/ in the checkout given, with the same inventory
and hash rule as ops/admit-profiles.py cut_release (SC-008): every canonical source under
semantics/, every ADR plus docs/adr/README.md, and this record's three Markdown files, as
`sha256sum` lines with `./` paths in LC_ALL=C byte order. Run it only in a scratch tree: the
version is assigned at registration, never by this tool, and the record admits nothing.

Usage: python3 -I cut_scratch_release.py <checkout> <version>
"""

from __future__ import annotations

import hashlib
import re
import sys
from pathlib import Path

RELEASES = "docs/semantic-foundation"
STATUS = "ADDITIVE SUCCESSOR CANDIDATE"
VERSION = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")


def _sha(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _versions(root: Path) -> list[tuple[int, int, int]]:
    out = []
    for path in (root / RELEASES).iterdir():
        match = VERSION.match(path.name)
        if match and path.is_dir():
            out.append(tuple(int(g) for g in match.groups()))
    return sorted(out)  # type: ignore[arg-type]


def main(checkout: str, version: str) -> int:
    root = Path(checkout).resolve()
    if not VERSION.match(version):
        print(f"refused: {version!r} is not vX.Y.Z", file=sys.stderr)
        return 2
    major, minor, patch = _versions(root)[-1]
    predecessor = f"v{major}.{minor}.{patch}"
    target = root / RELEASES / version
    if target.exists():
        print(f"refused: {RELEASES}/{version} exists", file=sys.stderr)
        return 2
    sources = sorted(f"semantics/{p.name}" for p in (root / "semantics").glob("*.yaml"))
    adrs = sorted((root / "docs" / "adr").glob("ADR-*.md"))
    texts = {
        "MANIFEST.md": [
            f"# Semantic Foundation Manifest {version}",
            "",
            f"Release status: **{STATUS}**",
            "",
            "## Install surface",
            "",
            f"The release contains **{len(sources)}** canonical semantic YAML files:",
            *[f"- `{path}`" for path in sources],
            "",
            "## Decision records",
            "",
            f"The release contains **{len(adrs)}** accepted ADRs under `docs/adr/` (unchanged).",
            "",
            "## Semantic changes",
            "",
            "- `semantics/artifact_model.yaml#artifacts.product_authored_source` (new class).",
            "- `semantics/vocabulary.yaml#terms.product_authored_source` (new term).",
            "",
            "No other ledger changes. CNV-17 scratch prediction; not a registration.",
            "",
            "## Replacement basis",
            "",
            f"Immediate predecessor: `{RELEASES}/{predecessor}/`, preserved unchanged.",
            "",
        ],
        "README.md": [
            f"# Semantic Foundation {version}",
            "",
            f"Status: **{STATUS}**",
            "",
            (
                "Scratch prediction for the CNV-17 product-authored provenance candidate. It "
                "admits nothing: admission is the owner's explicit decision on the exact "
                "subject (L9-ADMISSION-001)."
            ),
            "",
        ],
        "RELEASE_VALIDATION.md": [
            f"# Release Validation {version}",
            "",
            f"Release status: **{STATUS.lower()}**. No admission is claimed.",
            "",
            (
                "`HASHES.sha256` inventories every canonical source, every ADR plus the index, "
                "and this release's Markdown (`sha256sum` with `./` paths, `LC_ALL=C` order by "
                "path)."
            ),
            "",
        ],
    }
    target.mkdir(parents=True)
    for name, lines in texts.items():
        (target / name).write_text("\n".join(lines), encoding="utf-8")
    inventory = [f"./{p}" for p in sources] + [f"./docs/adr/{p.name}" for p in adrs]
    inventory += [
        "./docs/adr/README.md",
        "./MANIFEST.md",
        "./README.md",
        "./RELEASE_VALIDATION.md",
    ]
    lines = []
    for rel in sorted(inventory, key=lambda p: p.encode("utf-8")):
        on_disk = target / rel[2:] if rel.count("/") == 1 else root / rel[2:]
        lines.append(f"{_sha(on_disk)}  {rel}")
    (target / "HASHES.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"{RELEASES}/{version} cut after {predecessor}")
    return 0


if __name__ == "__main__":
    sys.exit(main(*sys.argv[1:]))
