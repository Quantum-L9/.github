#!/usr/bin/env python3
"""Render, or check, domain successor payload schemas, and rehearse their production.

    render.py --compiler ../l9-semantic-compiler-engine            write the schemas
    render.py --compiler ../l9-semantic-compiler-engine --check    compare, write nothing
    render.py --compiler ../l9-semantic-compiler-engine --produce  project and compose each pair twice

The default members are the four v3.65.0 successors. `--member contracts-conformance@3` (repeatable)
names others.

Run it with the compiler's own interpreter. It works in a temporary clone of this checkout and
commits only there. The compiler renders every descriptor (grammar draft, catalog, synthesis,
``registered_schema_documents``); this script writes none by hand. The output is a proposal: it
admits nothing. ``derivation.candidate_digest`` names temporary commits, so ``--check`` compares
everything else.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yaml

ROOT = Path(__file__).resolve().parents[4]
REPOSITORY = "Quantum-L9/.github"
VERSIONS = {
    "architecture": 2,
    "governance": 2,
    "evidence-provenance": 2,
    "capabilities-dependencies": 2,
}
KINDS = ("projection", "composition")
CLI = "import sys; from l9_semantic_compiler.cli import main; sys.exit(main(sys.argv[1:]))"


def run(*args: object) -> str:
    done = subprocess.run([str(a) for a in args], capture_output=True, text=True)
    if done.returncode:
        raise SystemExit(f"{args[:5]} exit {done.returncode}\n{done.stderr[-2500:]}")
    return done.stdout


def schema_path(name: str, kind: str) -> str:
    return f"semantics/domain_{name.replace('-', '_')}_{kind}_v{VERSIONS[name]}.schema.yaml"


def each(step: Any) -> list[Any]:
    with ThreadPoolExecutor(len(VERSIONS)) as pool:
        return list(pool.map(step, VERSIONS))


class Rehearsal:
    def __init__(self, compiler: Path, work: Path) -> None:
        self.compiler = compiler
        self.work = work
        self.repo = work / "repo"
        self.tool = compiler / "tools/build_schema_grammar_candidate.py"
        self.revision = run("git", "-C", compiler, "rev-parse", "HEAD").strip()
        if run("git", "-C", compiler, "status", "--porcelain", "--", "src", "tools"):
            raise SystemExit("the compiler checkout is modified")
        archive = subprocess.run(
            ["git", "-C", str(compiler), "archive", self.revision, "src"],
            capture_output=True,
            check=True,
        ).stdout
        self.executable = "sha256:" + hashlib.sha256(archive).hexdigest()
        run("git", "clone", "-q", "--no-hardlinks", ROOT, self.repo)
        for key, value in (
            ("user.name", "rehearsal"),
            ("user.email", "rehearsal@example.invalid"),
        ):
            run("git", "-C", self.repo, "config", key, value)

    def commit(self, *paths: str) -> str:
        run("git", "-C", self.repo, "add", "--", *paths)
        if run("git", "-C", self.repo, "diff", "--cached", "--name-only"):
            run("git", "-C", self.repo, "commit", "-q", "-m", "rehearsal")
        return run("git", "-C", self.repo, "rev-parse", "HEAD").strip()

    def grammar_tool(self, phase: str, name: str, *args: object) -> None:
        pack = f"docs/candidates/schema-grammar-domain-{name}-v{VERSIONS[name]}"
        run(
            sys.executable,
            self.tool,
            phase,
            "--github-root",
            self.repo,
            "--pack-dir",
            pack,
            *args,
        )

    def cli(self, *args: object) -> str:
        return run(sys.executable, "-c", CLI, *args)

    def documents(self) -> dict[str, dict[str, Any]]:
        from l9_semantic_compiler.passes.payload_validation import (
            registered_schema_documents,
        )

        # A first render: the manifest may already list a schema this run is to write.
        manifest = self.repo / "semantics/generic_compiler_manifest.yaml"
        rows = manifest.read_text("utf-8")
        for path in (schema_path(n, k) for n in VERSIONS for k in KINDS):
            if not (self.repo / path).is_file():
                rows = rows.replace(f"  - {Path(path).name}\n", "")
        manifest.write_text(rows, encoding="utf-8")
        base = self.commit("semantics")
        packs = [
            f"docs/candidates/schema-grammar-domain-{n}-v{v}" for n, v in VERSIONS.items()
        ]
        each(
            lambda n: self.grammar_tool(
                "grammars",
                n,
                "--authority-revision",
                base,
                "--projection",
                f"l9.projection/{n}@{VERSIONS[n]}",
                "--composition",
                f"l9.compose/{n}@{VERSIONS[n]}",
            )
        )
        grammars = self.commit(*packs)
        each(
            lambda n: self.grammar_tool("catalog", n, "--grammar-revision", grammars)
        )
        governance = self.commit(*packs)

        def synthesize(name: str) -> dict[str, Any]:
            request = self.work / f"request-{name}.yaml"
            self.grammar_tool(
                "request",
                name,
                "--governance-revision",
                governance,
                "--compiler-revision",
                self.revision,
                "--compiler-executable-digest",
                self.executable,
                "--output",
                request,
            )
            return json.loads(self.cli("schema-synthesize", request))

        found: dict[str, dict[str, Any]] = {}
        for name, pair in zip(VERSIONS, each(synthesize), strict=True):
            rendered = registered_schema_documents(
                pair,
                owner=REPOSITORY,
                projection_artifact_id=f"l9.schema/domain-{name}-projection@{VERSIONS[name]}",
                composition_artifact_id=f"l9.schema/domain-{name}-composition@{VERSIONS[name]}",
            )
            for kind, document in zip(KINDS, rendered, strict=True):
                found[schema_path(name, kind)] = {"canonical": True, **document}
        return found

    def produce(self) -> bool:
        from l9_semantic_compiler.engine.registry import CanonicalAuthority

        revision = run("git", "-C", self.repo, "rev-parse", "HEAD").strip()
        authority = {
            "repository": REPOSITORY,
            "root": str(self.repo),
            "revision": revision,
        }

        def once(name: str, out: Path) -> dict[str, bytes]:
            out.mkdir(parents=True)
            located = yaml.safe_load(
                self.cli(
                    "projection-coordinates",
                    "--authority-root",
                    self.repo,
                    "--revision",
                    revision,
                    "--repository",
                    REPOSITORY,
                    "--profile",
                    f"l9.projection/{name}@{VERSIONS[name]}",
                )
            )
            request = out / "request.json"
            request.write_text(
                json.dumps(
                    {
                        "schema": "l9.semantic-projection-request/v1",
                        "authority": authority,
                        "projection_profile": located["projection_profile"],
                        "sources": located["sources"],
                        "output_root": str(out / "projections"),
                    }
                ),
                encoding="utf-8",
            )
            self.cli("project", request)
            profile = CanonicalAuthority(
                self.repo, revision, repository=REPOSITORY
            ).resolve_profile(f"l9.compose/{name}@{VERSIONS[name]}")
            request.write_text(
                json.dumps(
                    {
                        "schema": "l9.semantic-composition-request/v1",
                        "authority": authority,
                        "composition_profile": {
                            "ref": profile.ref,
                            "digest": profile.digest,
                        },
                        "components": [
                            str(p)
                            for p in sorted(
                                (out / "projections").rglob("*.projection.json")
                            )
                        ],
                        "output_root": str(out / "composed"),
                    }
                ),
                encoding="utf-8",
            )
            self.cli("compose", request)
            return {
                str(p.relative_to(out)): p.read_bytes()
                for p in sorted(out.rglob("*.json"))
                if p != request
            }

        def twice(name: str) -> tuple[bool, str]:
            first, second = (once(name, self.work / f"{name}-{i}") for i in (1, 2))
            receipts = [json.loads(v) for k, v in first.items() if "receipts" in k]
            open_criteria = [
                c for r in receipts for c in r["verification_basis"]["unresolved_criteria"]
            ]
            results = sorted({r["result"] for r in receipts})
            good = (
                first == second
                and bool(receipts)
                and results == ["pass"]
                and not open_criteria
            )
            return good, (
                f"{name}@{VERSIONS[name]}: {len(receipts)} receipts {results}, unresolved {open_criteria}, "
                f"identical replay {first == second}"
            )

        outcomes = each(twice)
        print("\n".join(line for _, line in outcomes))
        return all(good for good, _ in outcomes)


def comparable(document: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in document.items() if k != "derivation"}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler", type=Path, required=True)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--check", action="store_true")
    mode.add_argument("--produce", action="store_true")
    parser.add_argument("--member", action="append", metavar="NAME@VERSION")
    args = parser.parse_args()
    if args.member:
        VERSIONS.clear()
        for member in args.member:
            name, _, version = member.rpartition("@")
            VERSIONS[name] = int(version)
    compiler = args.compiler.resolve()
    if run("git", "-C", ROOT, "status", "--porcelain", "--", "semantics") and (
        args.check or args.produce
    ):
        raise SystemExit("commit semantics/ first: the rehearsal reads the commit")
    with tempfile.TemporaryDirectory() as work:
        rehearsal = Rehearsal(compiler, Path(work))
        print(f"compiler {rehearsal.revision}")
        if args.produce:
            return 0 if rehearsal.produce() else 1
        documents = rehearsal.documents()
        stale = []
        for path, document in documents.items():
            target = ROOT / path
            if args.check:
                committed = yaml.safe_load(target.read_text("utf-8"))
                if comparable(committed) != comparable(document):
                    stale.append(path)
            else:
                target.write_text(
                    yaml.safe_dump(
                        document, sort_keys=False, width=100, allow_unicode=True
                    ),
                    encoding="utf-8",
                )
        print("\n".join(f"STALE {p}" for p in stale) or f"{len(documents)} schemas OK")
        return 1 if stale else 0


if __name__ == "__main__":
    raise SystemExit(main())
