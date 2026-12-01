#!/usr/bin/env python3
"""Rehearse the contracts-conformance@2 pair with the pinned compiler; never admits anything.

Decision D7 (ADR-043): the /v2 payload schemas of l9.projection/contracts-conformance@2 and
l9.compose/contracts-conformance@2 are rendered by the compiler, never hand-written. This is
the domain-projection-architecture-v1 rehearsal
(`docs/candidates/domain-projection-architecture-v1/rehearse.py`) run for one successor pair,
in the way `docs/candidates/technical-coordination-v1/rehearse.py` runs it for one new pair.
It loads that module and overrides only what differs: the pair and its version (@2), the pack
paths, the schema file and artifact names (`_v2` / `@2`), the base, and the report schema.

The base is derived, not pinned to a branch commit that a squash merge would discard: it is a
parentless commit, with the precedent's fixed identity and dates, whose tree is the
`semantics/` tree of the checkout's HEAD without this pair's two payload schemas and their
`artifact_schemas` entries. Every stage (G1 grammars, G2 catalog, S synthesis, R registration
with `payload_validation.registered_schema_documents()`, P producer run twice) is the
precedent's own code with the version changed. `--emit` writes the outputs; `--check`
compares a fresh rehearsal with the commit. Nothing is written to the compiler checkout.
"""

from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path
from typing import Any

PACK = Path(__file__).resolve().parent
BASE_MODULE = PACK.parent / "domain-projection-architecture-v1" / "rehearse.py"

PAIR = "contracts-conformance"
VERSION = 2
PROJECTION = f"l9.projection/{PAIR}@{VERSION}"
COMPOSITION = f"l9.compose/{PAIR}@{VERSION}"
SCHEMA_FILES = tuple(
    f"domain_{PAIR.replace('-', '_')}_{kind}_v{VERSION}.schema.yaml"
    for kind in ("projection", "composition")
)
MANIFEST = "semantics/generic_compiler_manifest.yaml"
REPORT_SCHEMA = "l9.candidate-rehearsal/auditor-execution-v1"


def _load_base() -> Any:
    spec = importlib.util.spec_from_file_location("domain_rehearsal", BASE_MODULE)
    if spec is None or spec.loader is None:
        raise SystemExit(f"refusing: precedent rehearsal missing: {BASE_MODULE}")
    module = importlib.util.module_from_spec(spec)
    # The precedent pack is committed evidence; loading it must leave no residue there.
    previous, sys.dont_write_bytecode = sys.dont_write_bytecode, True
    try:
        spec.loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = previous
    return module


def configure(base: Any) -> Any:
    """Point the precedent rehearsal at the @2 pair; its stage code is otherwise unchanged."""
    base_register, base_rehearse = base._register, base.rehearse

    def register(dest: Path, synthesized: list[str], work: Path) -> dict[str, bytes]:
        from l9_semantic_compiler.passes import payload_validation

        render = payload_validation.registered_schema_documents

        def versioned(pair: dict, **ids: str) -> Any:
            return render(
                pair,
                **{k: v.replace("@1", f"@{VERSION}") for k, v in ids.items()},
            )

        payload_validation.registered_schema_documents = versioned
        try:
            return base_register(dest, synthesized, work)
        finally:
            payload_validation.registered_schema_documents = render

    def draft_grammars(
        dest: Path, compiler: Path, python: Path, authority: str, report: dict[str, Any]
    ) -> None:
        for name in base.PAIRS:
            proc = base._tool(
                compiler,
                python,
                "grammars",
                "--github-root",
                str(dest),
                "--authority-revision",
                authority,
                "--projection",
                PROJECTION,
                "--composition",
                COMPOSITION,
                "--pack-dir",
                base._pack_dir(name),
            )
            if proc.returncode not in (0, 3):
                raise SystemExit(f"grammars failed for {name}: {proc.stderr[-800:]}")
            draft = base._yaml_load(
                dest / base._pack_dir(name) / "grammar-draft-report.yaml"
            )
            report["pairs"][name] = {
                "projection": PROJECTION,
                "composition": COMPOSITION,
                "grammars_written": len(draft["written"]),
                "inexpressible": draft["inexpressible"],
                "grammars_exit": proc.returncode,
            }

    def produce_once(
        root: Path, revision: str, name: str, cli: Any, out: Path
    ) -> tuple[dict[str, Any], dict[str, bytes]]:
        spec = {"repository": base.REPOSITORY, "root": str(root), "revision": revision}
        located = cli(
            "projection-coordinates",
            "--authority-root",
            str(root),
            "--revision",
            revision,
            "--repository",
            base.REPOSITORY,
            "--profile",
            PROJECTION,
        )
        if located.returncode:
            raise SystemExit(
                f"projection-coordinates failed for {name}: {located.stderr[-600:]}"
            )
        coords = base.yaml.safe_load(located.stdout)
        out.mkdir(parents=True)
        request = out / "project-request.json"
        request.write_text(
            json.dumps(
                {
                    "schema": "l9.semantic-projection-request/v1",
                    "authority": spec,
                    "projection_profile": coords["projection_profile"],
                    "sources": coords["sources"],
                    "output_root": str(out / "projections"),
                }
            )
        )
        project = cli("project", str(request))
        artifacts = sorted((out / "projections").rglob("*.projection.json"))
        request = out / "compose-request.json"
        request.write_text(
            json.dumps(
                {
                    "schema": "l9.semantic-composition-request/v1",
                    "authority": spec,
                    "composition_profile": base._coordinate(
                        root, revision, COMPOSITION
                    ),
                    "components": [str(p) for p in artifacts],
                    "output_root": str(out / "composed"),
                }
            )
        )
        compose = cli("compose", str(request))
        summary: dict[str, Any] = {
            "project_exit": project.returncode,
            "compose_exit": compose.returncode,
            "project_stderr": project.stderr[-1500:] if project.returncode else "",
            "compose_stderr": compose.stderr[-1500:] if compose.returncode else "",
            "receipts": {},
        }
        members: dict[str, bytes] = {}
        for path in sorted(p for p in out.rglob("*.json") if "request" not in p.name):
            members[str(path.relative_to(out))] = path.read_bytes()
            if path.parent.name != "receipts":
                continue
            receipt = json.loads(path.read_text("utf-8"))
            basis = receipt["verification_basis"]
            criterion = basis["criteria"].get("payload_schema", {})
            summary["receipts"][receipt["exact_subject_ref"]] = {
                "operation": receipt["operation"],
                "result": receipt["result"],
                "coverage": basis["coverage"],
                "unresolved_criteria": basis["unresolved_criteria"],
                "selection_equivalence": basis["criteria"]
                .get("selection_equivalence", {})
                .get("status"),
                "payload_schema": criterion.get("status"),
                "dispatch_basis": criterion.get("dispatch_basis"),
            }
        return summary, members

    def clone_at_base(dest: Path) -> str:
        # The worktree starts empty and only the derived semantics tree is ever checked out,
        # so no other file of the source revision can reach a rehearsal commit.
        repo = base._repo_root()
        base._run(
            [
                "git",
                "clone",
                "-q",
                "--no-checkout",
                "--no-hardlinks",
                str(repo),
                str(dest),
            ]
        )
        source = base._git(repo, "rev-parse", "HEAD")
        base._git(dest, "read-tree", "--empty")
        base._git(dest, "read-tree", "--prefix=semantics/", f"{source}:semantics")
        for name in SCHEMA_FILES:
            base._git(
                dest, "rm", "-q", "--cached", "--ignore-unmatch", f"semantics/{name}"
            )
        manifest = dest / MANIFEST
        manifest.parent.mkdir(parents=True, exist_ok=True)
        manifest.write_text(
            "".join(
                line
                for line in base._run(
                    ["git", "-C", str(dest), "show", f"{source}:{MANIFEST}"]
                ).stdout.splitlines(True)
                if line.strip().removeprefix("- ") not in SCHEMA_FILES
            ),
            "utf-8",
        )
        base._git(dest, "add", "--", MANIFEST)
        tree = base._git(dest, "write-tree")
        commit = base._git(
            dest,
            "commit-tree",
            tree,
            "-m",
            f"rehearsal base: semantics without {PROJECTION} payload schemas",
        )
        base._git(dest, "checkout", "-q", "-f", "--detach", commit)
        return commit

    def rehearse(*args: Any) -> dict[str, Any]:
        result = base_rehearse(*args)
        result["report"]["schema"] = REPORT_SCHEMA
        return result

    base.PACK = PACK
    base.PACK_REL = "docs/candidates/auditor-execution-v1"
    base.PAIRS = (PAIR,)
    # The grammar pack stays inside this lane's candidate pack.
    base._pack_dir = lambda name: (
        f"{base.PACK_REL}/schema-grammar-domain-{name}-v{VERSION}"
    )
    base._schema_file = lambda name, kind: (
        f"domain_{name.replace('-', '_')}_{kind}_v{VERSION}.schema.yaml"
    )
    base._clone_at_base = clone_at_base
    base._draft_grammars = draft_grammars
    base._produce_once = produce_once
    base._register = register
    base.rehearse = rehearse
    return base


if __name__ == "__main__":
    sys.exit(configure(_load_base()).main())
