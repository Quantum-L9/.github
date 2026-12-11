"""CNV-17 witnesses: a reference reading of `artifact_model.yaml#artifacts.product_authored_source`.

Non-normative. It shows that the candidate class decides each witness the way the consumer
requirement says, using only admitted inputs: the owner-declared repository_structure roots,
the bound product topology digest, the committed bytes at the commit (raw-byte sha256, the
fixture_ir product_authored_file basis), and the compiler's own attestation record. It never
reads a repository-authored list, header or manifest claim as provenance.

Each witness builds a throwaway git repository in a temporary directory, so nothing outside it
is written. Exit 0 when every witness is decided as expected; 1 otherwise.

Usage: python3 -I witnesses.py
"""

from __future__ import annotations

import hashlib
import subprocess
import sys
import tempfile
from pathlib import Path

ROLES = {
    "semantic_roots": "semantic_contract",
    "implementation_roots": "implementation",
    "validation_roots": "verification",
}
TOPOLOGY = "product-topology.yaml"


def git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args],
        check=True,
        capture_output=True,
        text=True,
        env={
            "GIT_AUTHOR_NAME": "witness",
            "GIT_AUTHOR_EMAIL": "witness@invalid",
            "GIT_COMMITTER_NAME": "witness",
            "GIT_COMMITTER_EMAIL": "witness@invalid",
            "GIT_AUTHOR_DATE": "2026-12-10T00:00:00Z",
            "GIT_COMMITTER_DATE": "2026-12-10T00:00:00Z",
            "PATH": "/usr/bin:/bin:/usr/local/bin",
            "HOME": str(repo),
        },
    ).stdout


def sha(data: bytes) -> str:
    return "sha256:" + hashlib.sha256(data).hexdigest()


def committed(repo: Path, commit: str, path: str) -> bytes | None:
    """Raw bytes of `path` at `commit`, or None when the commit does not hold it."""
    proc = subprocess.run(
        ["git", "-C", str(repo), "cat-file", "blob", f"{commit}:{path}"],
        capture_output=True,
        check=False,
    )
    return proc.stdout if proc.returncode == 0 else None


def classify(
    repo: Path,
    commit: str,
    topology_digest: str,
    roots: dict[str, list[str]],
    compiler_attested: set[str],
    records: dict[str, str] | None = None,
) -> dict[str, str]:
    """Classify every file under the declared roots in the working tree.

    `records` are product_authored_source evidence records (path -> digest) to verify; when
    absent the records are computed from the commit. Outcomes: compiled_artifact,
    product_authored_source:<role>, or unprovenanced:<reason>.
    """
    topology = committed(repo, commit, TOPOLOGY)
    if topology is None or sha(topology) != topology_digest:
        return {"*": "unresolved:topology digest is not bound at the commit"}
    out: dict[str, str] = {}
    for group, role in ROLES.items():
        for root in roots.get(group, []):
            for path in sorted((repo / root).rglob("*")):
                if not path.is_file() or ".git" in path.parts:
                    continue
                rel = path.relative_to(repo).as_posix()
                if rel in compiler_attested:
                    out[rel] = "compiled_artifact"
                    continue
                blob = committed(repo, commit, rel)
                if blob is None:
                    out[rel] = "unprovenanced:not committed at the bound commit"
                    continue
                if path.read_bytes() != blob:
                    out[rel] = "unprovenanced:working bytes differ from the commit"
                    continue
                if records is not None and records.get(rel) != sha(blob):
                    out[rel] = (
                        "unprovenanced:record digest does not match the committed bytes"
                    )
                    continue
                out[rel] = f"product_authored_source:{role}"
    return out


def repo_like_state(tmp: Path) -> tuple[Path, str, str, dict[str, list[str]]]:
    repo = tmp / "product"
    repo.mkdir()
    git(repo, "init", "-q")
    files = {
        TOPOLOGY: "product: l9.example\n",
        "contracts/OPERATION_SEMANTICS.yaml": "operations: []\n",
        "src/example/service.py": "def serve():\n    return 1\n",
        "tests/test_service.py": "def test_serve():\n    assert True\n",
    }
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text)
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "hand-authored product")
    commit = git(repo, "rev-parse", "HEAD").strip()
    digest = sha((repo / TOPOLOGY).read_bytes())
    roots = {
        "semantic_roots": ["contracts/"],
        "implementation_roots": ["src/"],
        "validation_roots": ["tests/"],
    }
    return repo, commit, digest, roots


def compiler_attested_paths(repo: Path) -> set[str]:
    """Paths the compiler's own node artifact manifest attests (as the engine reads it)."""
    import yaml

    manifest_path = repo / "evidence" / "artifact-manifest.yaml"
    if not manifest_path.is_file():
        return set()
    manifest = yaml.safe_load(manifest_path.read_text()) or {}
    # The engine's _NODE_MANIFEST_FILE and _NODE_RECEIPT_FILE (product/compiler.py:3433-3434).
    paths = {"evidence/artifact-manifest.yaml", "evidence/compilation-receipt.yaml"}
    paths.update(str(e.get("path")) for e in manifest.get("generated") or [])
    paths.update(
        str(e.get("path"))
        for e in (manifest.get("packaging") or {}).get("included_bound_sources") or []
    )
    pyproject = (manifest.get("distribution") or {}).get("pyproject")
    if pyproject is not None:
        paths.add(str(pyproject.get("path")))
    paths.update(
        str(e.get("path")) for e in (manifest.get("birth") or {}).get("artifacts") or []
    )
    return paths


def real_repository(repo: Path) -> int:
    """Classify a real product checkout from its own RepositorySpec, at its HEAD commit."""
    import yaml

    spec = yaml.safe_load((repo / "repository-spec.yaml").read_text())
    structure = spec.get("repository_structure") or {}
    roots = {group: list(structure.get(group) or []) for group in ROLES}
    digest = spec["product_binding"]["topology"]["digest"]
    commit = git(repo, "rev-parse", "HEAD").strip()
    got = classify(repo, commit, digest, roots, compiler_attested_paths(repo))
    got = {
        p: v
        for p, v in got.items()
        if "__pycache__" not in p and Path(p).name not in {".gitkeep", ".keep"}
    }
    tally: dict[str, int] = {}
    for verdict in got.values():
        tally[verdict] = tally.get(verdict, 0) + 1
    print(f"repository {spec['repository']['id']} commit {commit} topology {digest}")
    for verdict, count in sorted(tally.items()):
        print(f"  {count:4d}  {verdict}")
    bad = sorted(
        p for p, v in got.items() if not v.startswith(("product_authored", "compiled"))
    )
    for path in bad:
        print(f"  unprovenanced: {path} -> {got[path]}")
    return 0 if not bad else 1


def main() -> int:
    if len(sys.argv) == 3 and sys.argv[1] == "--repo":
        return real_repository(Path(sys.argv[2]).resolve())
    failures = []

    def expect(name: str, got: dict[str, str], path: str, want: str) -> None:
        verdict = got.get(path) or got.get("*")
        ok = verdict == want if ":" in want else (verdict or "").startswith(want)
        print(
            f"{'PASS' if ok else 'FAIL'} {name}: {path} -> {verdict} (expected {want})"
        )
        if not ok:
            failures.append(name)

    with tempfile.TemporaryDirectory() as tmp_name:
        tmp = Path(tmp_name)
        repo, commit, digest, roots = repo_like_state(tmp)

        # Positive: a State-like hand-authored repository is provenanced in every role.
        got = classify(repo, commit, digest, roots, compiler_attested=set())
        expect(
            "positive",
            got,
            "contracts/OPERATION_SEMANTICS.yaml",
            "product_authored_source:semantic_contract",
        )
        expect(
            "positive",
            got,
            "src/example/service.py",
            "product_authored_source:implementation",
        )
        expect(
            "positive",
            got,
            "tests/test_service.py",
            "product_authored_source:verification",
        )

        # A path the compiler attests stays compiled_artifact, never product-authored.
        got = classify(
            repo, commit, digest, roots, compiler_attested={"src/example/service.py"}
        )
        expect(
            "compiled-stays-compiled",
            got,
            "src/example/service.py",
            "compiled_artifact",
        )

        # Negative: a hand-written manifest claim is not provenance. The file is outside every
        # declared root; a repository-authored list naming it (with a correct digest) changes
        # nothing, because classification never reads such a list.
        (repo / "scripts").mkdir()
        (repo / "scripts/tool.py").write_text("print(1)\n")
        (repo / "provenance-claims.yaml").write_text(
            f"product_authored:\n- path: scripts/tool.py\n  digest: "
            f"{sha(b'print(1)' + bytes([10]))}\n"
        )
        git(repo, "add", "-A")
        git(repo, "commit", "-q", "-m", "a claimed file outside the roots")
        commit2 = git(repo, "rev-parse", "HEAD").strip()
        got = classify(repo, commit2, digest, roots, compiler_attested=set())
        claimed = got.get(
            "scripts/tool.py", "unprovenanced:outside every declared root"
        )
        expect(
            "hand-written-claim",
            {"scripts/tool.py": claimed},
            "scripts/tool.py",
            "unprovenanced",
        )

        # Negative: an unattested file (present in a root, not committed at the bound commit).
        (repo / "src/example/stray.py").write_text("x = 1\n")
        got = classify(repo, commit2, digest, roots, compiler_attested=set())
        expect("unattested", got, "src/example/stray.py", "unprovenanced")
        # A record claiming it, even with the file's true digest, provenances nothing.
        forged = {"src/example/stray.py": sha(b"x = 1\n")}
        got = classify(
            repo, commit2, digest, roots, compiler_attested=set(), records=forged
        )
        expect(
            "unattested-with-forged-record",
            got,
            "src/example/stray.py",
            "unprovenanced",
        )
        (repo / "src/example/stray.py").unlink()

        # Negative: a digest mismatch (the evidence record does not match the committed bytes).
        records = {
            "contracts/OPERATION_SEMANTICS.yaml": sha(b"tampered\n"),
            "src/example/service.py": sha(
                committed(repo, commit2, "src/example/service.py") or b""
            ),
            "tests/test_service.py": sha(
                committed(repo, commit2, "tests/test_service.py") or b""
            ),
        }
        got = classify(
            repo, commit2, digest, roots, compiler_attested=set(), records=records
        )
        expect(
            "digest-mismatch",
            got,
            "contracts/OPERATION_SEMANTICS.yaml",
            "unprovenanced",
        )
        expect(
            "digest-match",
            got,
            "src/example/service.py",
            "product_authored_source:implementation",
        )

        # Negative: working bytes edited after the commit.
        (repo / "tests/test_service.py").write_text(
            "def test_serve():\n    assert False\n"
        )
        got = classify(repo, commit2, digest, roots, compiler_attested=set())
        expect("modified-after-commit", got, "tests/test_service.py", "unprovenanced")

        # Negative: a commit not bound to the topology digest decides nothing.
        got = classify(
            repo, commit2, sha(b"another topology\n"), roots, compiler_attested=set()
        )
        expect("unbound-topology", got, "*", "unresolved")

    print(
        f"{'OK' if not failures else 'FAILED'}: {len(failures)} witness(es) not decided as expected"
    )
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
