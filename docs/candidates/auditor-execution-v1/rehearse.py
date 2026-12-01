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
precedent's own code with the version changed. Stage A then runs the real producer for the
lane's new runtime profile, l9.projection/auditor-execution@1, from the same R commit: two runs
compared byte for byte, every artifact checked by the compiler's verify-projection, and eight
negative controls. Each control is a tampered, re-digested artifact that the verifier must
reject. `--emit` writes the outputs; `--check`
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
AUDITOR_PROFILE = "l9.projection/auditor-execution@1"
AUDITOR_SOURCES = (
    "l9.source/invariants@1",
    "l9.source/contracts@1",
    "l9.source/authority-model@1",
)
AUDITOR_ARCHIVE = "evidence/auditor-producer.tar.gz"


def _drop(collection: str, record_id: str) -> Any:
    def mutate(artifact: dict) -> None:
        records = artifact["payload"][collection]
        records[:] = [r for r in records if r.get("id") != record_id]

    return mutate


def _edit(collection: str, record_id: str, key: str, value: Any) -> Any:
    def mutate(artifact: dict) -> None:
        for record in artifact["payload"][collection]:
            if record.get("id") == record_id:
                record[key] = value

    return mutate


def _set(key: str, value: Any) -> Any:
    def mutate(artifact: dict) -> None:
        artifact[key] = value

    return mutate


def _payload(key: str, value: Any) -> Any:
    def mutate(artifact: dict) -> None:
        if value is None:
            artifact["payload"].pop(key, None)
        else:
            artifact["payload"][key] = value

    return mutate


# Each control tampers one verified artifact; the real verifier must reject every one.
NEGATIVE_CONTROLS = (
    ("drop-audit-invariant", AUDITOR_SOURCES[0], _drop("invariants", "L9-AUDIT-001")),
    (
        "weaken-audit-invariant",
        AUDITOR_SOURCES[0],
        _edit(
            "invariants",
            "L9-AUDIT-001",
            "statement",
            "An audit may be performed by the producer of the change.",
        ),
    ),
    (
        "drop-independent-audit-contract",
        AUDITOR_SOURCES[1],
        _drop("contracts", "l9.contract/independent-audit@1"),
    ),
    (
        "strip-audit-forbidden",
        AUDITOR_SOURCES[1],
        _edit("contracts", "l9.contract/independent-audit@1", "forbidden", []),
    ),
    ("strip-human-authority", AUDITOR_SOURCES[2], _payload("human_authority", None)),
    (
        "inject-publication-authority",
        AUDITOR_SOURCES[2],
        _payload("profile_publication", {"agent_may_publish": True}),
    ),
    (
        "retarget-profile",
        AUDITOR_SOURCES[0],
        _set("projection_profile_ref", "l9.projection/coding-agent-execution@1"),
    ),
    (
        "stale-source-digest",
        AUDITOR_SOURCES[1],
        _set("source_digest", "sha256:" + "0" * 64),
    ),
)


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

    def rehearse(
        dest: Path, compiler: Path, revision: str, python: Path
    ) -> dict[str, Any]:
        result = base_rehearse(dest, compiler, revision, python)
        result["report"]["schema"] = REPORT_SCHEMA
        # Stage A: the new runtime profile itself, produced from the same R commit.
        auditor, members = auditor_stage(
            dest,
            result["report"]["commits"]["R_registrations"],
            lambda *a: base._cli(compiler, python, *a),
        )
        result["report"]["auditor_execution"] = auditor
        result["report"]["auditor_archive"] = f"{base.PACK_REL}/{AUDITOR_ARCHIVE}"
        result["auditor_tar"] = base._deterministic_tar(members)
        return result

    def auditor_produce_once(
        root: Path, revision: str, cli: Any, out: Path
    ) -> tuple[dict[str, Any], dict[str, bytes], list[Path]]:
        located = cli(
            "projection-coordinates",
            "--authority-root",
            str(root),
            "--revision",
            revision,
            "--repository",
            base.REPOSITORY,
            "--profile",
            AUDITOR_PROFILE,
        )
        if located.returncode:
            raise SystemExit(
                f"projection-coordinates failed for {AUDITOR_PROFILE}: {located.stderr[-600:]}"
            )
        coords = base.yaml.safe_load(located.stdout)
        out.mkdir(parents=True)
        request = out / "project-request.json"
        request.write_text(
            json.dumps(
                {
                    "schema": "l9.semantic-projection-request/v1",
                    "authority": {
                        "repository": base.REPOSITORY,
                        "root": str(root),
                        "revision": revision,
                    },
                    "projection_profile": coords["projection_profile"],
                    "sources": coords["sources"],
                    "output_root": str(out / "projections"),
                }
            )
        )
        project = cli("project", str(request))
        artifacts = sorted((out / "projections").rglob("*.projection.json"))
        summary: dict[str, Any] = {
            "project_exit": project.returncode,
            "project_stderr": project.stderr[-1500:] if project.returncode else "",
            "receipts": {},
        }
        members: dict[str, bytes] = {}
        for path in sorted(p for p in out.rglob("*.json") if "request" not in p.name):
            members[str(path.relative_to(out))] = path.read_bytes()
            if path.parent.name != "receipts":
                continue
            receipt = json.loads(path.read_text("utf-8"))
            basis = receipt["verification_basis"]
            summary["receipts"][receipt["exact_subject_ref"]] = {
                "result": receipt["result"],
                "coverage": basis["coverage"],
                "unresolved_criteria": basis["unresolved_criteria"],
                "criteria": {
                    name: criterion.get("status")
                    for name, criterion in sorted(basis["criteria"].items())
                },
            }
        return summary, members, artifacts

    def verify(root: Path, revision: str, cli: Any, artifact: Path) -> int:
        return cli(
            "verify-projection",
            "--authority-root",
            str(root),
            "--revision",
            revision,
            "--repository",
            base.REPOSITORY,
            "--artifact",
            str(artifact),
        ).returncode

    def auditor_stage(
        root: Path, revision: str, cli: Any
    ) -> tuple[dict[str, Any], dict[str, bytes]]:
        from l9_semantic_compiler.passes.projection import envelope_digest

        work = root / ".auditor-rehearsal"
        first, run1, artifacts = auditor_produce_once(root, revision, cli, work / "1")
        _, run2, _ = auditor_produce_once(root, revision, cli, work / "2")
        first["replay"] = {
            "files": len(run1),
            "byte_identical": run1 == run2,
            "differing": sorted(
                k for k in set(run1) | set(run2) if run1.get(k) != run2.get(k)
            ),
        }
        first["independent_verification"] = {
            artifact.name: verify(root, revision, cli, artifact)
            for artifact in artifacts
        }
        by_source = {
            json.loads(a.read_text("utf-8"))["source_ref"]: a for a in artifacts
        }
        controls: dict[str, dict[str, Any]] = {}
        for label, source, mutate in NEGATIVE_CONTROLS:
            artifact = json.loads(by_source[source].read_text("utf-8"))
            mutate(artifact)
            # Re-digest so the envelope is self-consistent and a semantic criterion,
            # not the digest check alone, has to reject the tampered payload.
            artifact["projection_digest"] = envelope_digest(
                artifact, "projection_digest"
            )
            tampered = work / "controls" / f"{label}.projection.json"
            tampered.parent.mkdir(parents=True, exist_ok=True)
            tampered.write_text(json.dumps(artifact), "utf-8")
            proc = cli(
                "verify-projection",
                "--authority-root",
                str(root),
                "--revision",
                revision,
                "--repository",
                base.REPOSITORY,
                "--artifact",
                str(tampered),
            )
            # Exit 3 is a failed verdict; exit 2 is a typed SemanticCompilerError refusal.
            lines = (proc.stderr or proc.stdout).strip().splitlines()
            reason = lines[-1][:300].replace(str(root), "<disposable>") if lines else ""
            controls[label] = {
                "source": source,
                "verify_exit": proc.returncode,
                "rejected": proc.returncode in (2, 3),
                "reason": reason,
            }
        first["negative_controls"] = controls
        first["all_pass"] = (
            first["project_exit"] == 0
            and len(first["receipts"]) == len(AUDITOR_SOURCES)
            and all(
                r["result"] == "pass" and not r["unresolved_criteria"]
                for r in first["receipts"].values()
            )
            and all(code == 0 for code in first["independent_verification"].values())
            and first["replay"]["byte_identical"]
            and all(c["rejected"] for c in controls.values())
        )
        base.shutil.rmtree(work)
        return {"profile": AUDITOR_PROFILE, "revision": revision, **first}, run1

    base_outputs = base._outputs

    def outputs(dest: Path, result: dict[str, Any]) -> dict[str, bytes]:
        out = base_outputs(dest, result)
        out[f"{base.PACK_REL}/{AUDITOR_ARCHIVE}"] = result["auditor_tar"]
        return out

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
    base._outputs = outputs
    return base


if __name__ == "__main__":
    sys.exit(configure(_load_base()).main())
