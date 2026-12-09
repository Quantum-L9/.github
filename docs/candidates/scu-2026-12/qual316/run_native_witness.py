"""QUAL-316: run the native semantic compiler on the exact v3.50.0 subject and record what it does.

Usage (manual; CI has no compiler checkout, so the run is recorded, never simulated):
    python3 run_native_witness.py <40-hex subject commit>

Paths are fixed, never taken from the command line. This repository is the checkout holding this
file. The engine is its sibling checkout ``l9-semantic-compiler-engine``. The receipt is written
beside this file as ``native-witness.json``.

The engine is used read-only, through its own Stage 14 candidate route
(``candidate_implementation_authority`` with the pending-admission gate). The candidate authority is
this repository's own object store at <subject-commit>, so the binding catalog and the
implementation-ir@2 schema it reads are the subject's bytes, not a copy. The receipt records the
full engine sha, the subject commit and the git blob ids it read. ``test_qual316_native_witness.py``
binds that receipt to the tree under test.
"""

from __future__ import annotations

import copy
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
GITHUB = HERE.parents[3]
ENGINE = GITHUB.parent / "l9-semantic-compiler-engine"
OUT = HERE / "native-witness.json"


def _commit(raw: str) -> str:
    """A full commit sha only; re-encoded so no command-line text reaches git."""
    if len(raw) != 40:
        raise SystemExit("subject must be a full 40-hex commit sha")
    try:
        return bytes.fromhex(raw).hex()
    except ValueError as exc:
        raise SystemExit("subject must be a full 40-hex commit sha") from exc


def _git(repo: Path, *args: str) -> str:
    return subprocess.run(
        ["git", "-C", str(repo), *args], check=True, capture_output=True, text=True
    ).stdout.strip()


def main(subject: str) -> int:
    engine, github, out = ENGINE, GITHUB, OUT
    if _git(engine, "status", "--porcelain", "--untracked-files=no"):
        raise SystemExit(
            "engine checkout is dirty: the witness binds a clean commit only"
        )
    engine_sha = _git(engine, "rev-parse", "HEAD")
    if _git(github, "cat-file", "-t", subject) != "commit":
        raise SystemExit(f"{subject} is not a commit in {github}")
    blobs = {
        p: _git(github, "rev-parse", f"{subject}:semantics/{p}")
        for p in (
            "binding_catalog.yaml",
            "implementation_ir_v2.schema.yaml",
            "product_kinds.yaml",
        )
    }
    sys.path[:0] = [str(engine / "src"), str(engine / "tests")]
    os.chdir(engine)
    import yaml
    from l9_semantic_compiler.engine.errors import InvalidTargetBinding
    from l9_semantic_compiler.passes import declared_selection as ds
    from l9_semantic_compiler.passes.implementation import IMPLEMENTATION_IR_V2_SCHEMA
    from l9_semantic_compiler.product.compiler import (
        IMPLEMENTATION_IR_V2_PENDING_ADMISSION_GATE,
        candidate_implementation_authority,
        compile_implementation,
        compile_product,
    )
    from test_implementation import _rewrite_topology, _state

    dep = "l9.binding/python-dependency-package@1"
    python = "technology_capabilities.yaml#technologies[python]"
    catalog = yaml.safe_load(
        _git(github, "show", f"{subject}:semantics/binding_catalog.yaml")
    )
    kinds = yaml.safe_load(
        _git(github, "show", f"{subject}:semantics/product_kinds.yaml")
    )
    (binding,) = [b for b in catalog["bindings"] if b["id"] == dep]
    store = github / ".git"

    def candidate(lock: str):
        return candidate_implementation_authority(
            lock,
            gate=IMPLEMENTATION_IR_V2_PENDING_ADMISSION_GATE,
            authority_root=store,
            candidate_revision=subject,
        )

    def select(manifest, decl=None):
        return ds.evaluate_selection(
            manifest,
            binding_ref=dep,
            binding=decl or binding,
            binding_catalog=catalog,
            product_kinds=kinds,
        )

    def with_(manifest, path, value):
        m = copy.deepcopy(manifest)
        node = m
        *parents, leaf = path.split(".")
        for part in parents:
            node = node.setdefault(part, {})
        node[leaf] = value
        return m

    def outcome(fn):
        try:
            return {"outcome": "returned", "value": fn()}
        except (
            ds.SelectionRefused,
            ds.SelectionUndeclared,
        ) as exc:  # the typed refusal is the witness
            return {
                "outcome": "raised",
                "error": type(exc).__name__,
                "code": getattr(exc, "code", None),
            }

    self_build = compile_product()  # the engine's own product: kind dependency
    manifest = self_build.product_manifest
    witnesses: dict[str, object] = {}

    # 1. Installable Dependency artifact: a declared Python constraint resolves the ecosystem, and
    #    installable_artifact is no longer an unresolved realization.
    built = compile_implementation(
        self_build,
        authority_lock_path="semantics.lock.yaml",
        repository_path="repository-spec.yaml",
        target_binding=dep,
        candidate=candidate("semantics.lock.yaml"),
    )
    witnesses["installable_dependency_artifact"] = {
        "product_kind": manifest["product"]["kind"],
        "as_built": {
            "ir_schema": built.implementation_ir["schema"],
            "receipt_result": built.receipt["result"],
            "binding_selection": built.receipt["verification_basis"][
                "binding_selection"
            ],
        },
        "with_python_constraint": select(
            with_(manifest, "technology.language_constraints", [python])
        ),
    }

    # 2. Public surfaces preserved: the Cog W2 entry, lowered through the subject's v2 schema.
    w2 = yaml.safe_load(
        (
            engine
            / "docs/evidence/cog-rebirth-01/W2/run1/product/product-topology.yaml"
        ).read_text()
    )["interfaces"]["public_programmatic_surfaces"]
    with tempfile.TemporaryDirectory() as tmp:
        args = _state(Path(tmp))
        _rewrite_topology(
            args,
            lambda t: t.setdefault("interfaces", {}).__setitem__(
                "public_programmatic_surfaces", w2
            ),
        )
        product = compile_product(**args)
        gated = compile_implementation(
            product,
            authority_lock_path=args["authority_lock_path"],
            repository_path=args["repository_path"],
            target_binding="l9.binding/python-gate-node@1",
            candidate=candidate(args["authority_lock_path"]),
        )
        witnesses["public_surfaces_preserved"] = {
            "declared": w2,
            "ir_schema": gated.implementation_ir["schema"],
            "lowered": gated.implementation_ir["interfaces"].get(
                "public_programmatic_surfaces"
            ),
        }

    # 3. Product-kind-aware binding: only the dependency kind selects.
    witnesses["product_kind_aware"] = {
        kind: outcome(lambda kind=kind: select(with_(manifest, "product.kind", kind)))
        for kind in ("dependency", "node", "service")
    }

    # 4. Unresolved bindings are rejected, never selected; F04-1: a typed unknown needs an owner.
    no_owner = with_(manifest, "identity.semantic_owner", "")
    undeclared = copy.deepcopy(binding)
    undeclared["selection"]["phase"] = (
        "realization"  # a phase the declaration does not use
    )
    witnesses["unresolved_bindings_rejected"] = {
        "ecosystem_unknown": select(manifest)["predicates"]["python_ecosystem"],
        "f04_1_owner_missing": outcome(lambda: select(no_owner)),
        "undeclared_selection": outcome(lambda: select(manifest, undeclared)),
        "blocks_realization": ds.selection_blocks_realization(select(manifest)),
    }

    # 5. No implicit Node or Gate: the Gate prohibition is carried unresolved, and the dependency IR
    #    registers no gate and declares no node.
    ir = built.implementation_ir
    witnesses["no_implicit_node_or_gate"] = {
        "carried": select(manifest)["carried"],
        "ir_top_level_keys": sorted(ir),
        "ir_mentions_gate_registration": "gate_registration" in json.dumps(ir),
    }

    receipt = {
        "schema": "l9.qual316.native-witness/v1",
        "engine": {
            "repository": "Quantum-L9/l9-semantic-compiler-engine",
            "sha": engine_sha,
        },
        "subject": {
            "repository": "Quantum-L9/.github",
            "commit": subject,
            "blobs": blobs,
        },
        "ir_v2_schema_id": IMPLEMENTATION_IR_V2_SCHEMA,
        "invalid_target_binding_error": InvalidTargetBinding.__name__,
        "witnesses": witnesses,
    }
    out.write_text(json.dumps(receipt, indent=1, sort_keys=True, default=str) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(_commit(sys.argv[1])))
