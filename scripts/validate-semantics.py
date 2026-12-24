#!/usr/bin/env python3
"""Semantic Foundation closure validator. Read-only, deterministic, offline.

Checks the structural closure of the canonical semantic ledgers under
``semantics/`` and the current release record under
``docs/semantic-foundation/<version>/``. It never modifies a file, never
decides whether semantic law is correct, and never admits a capability or a
technology. Every unresolved reference fails closed with file, field, and
offending value.

Usage: scripts/validate-semantics.py [--root DIR] [--release vX.Y.Z]
Exit status: 0 when every check passes, 1 on any failure, 2 when the
validator itself cannot run (missing dependency, unreadable tree).
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import os
import re
import sys
from pathlib import Path
from typing import Any

try:
    import yaml
except ImportError:  # fail closed: a missing parser is not a pass
    print(
        "FAIL SC-000 validator: PyYAML is not installed; install python3-yaml (pip install pyyaml)"
    )
    sys.exit(2)


class Report:
    def __init__(self) -> None:
        self.failures: list[str] = []
        self.passes: list[str] = []

    def fail(
        self, check: str, path: str, field: str, value: object, message: str
    ) -> None:
        self.failures.append(f"FAIL {check} {path} {field}={value!r}: {message}")

    def ok(self, check: str, message: str) -> None:
        self.passes.append(f"PASS {check} {message}")


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def load_yaml(path: Path, report: Report, check: str) -> dict | None:
    try:
        data = yaml.safe_load(path.read_text(encoding="utf-8"))
    except (yaml.YAMLError, OSError, UnicodeDecodeError) as exc:
        report.fail(check, str(path), "yaml", "-", f"parse failed: {exc}")
        return None
    if not isinstance(data, dict):
        report.fail(
            check,
            str(path),
            "document",
            type(data).__name__,
            "top-level document is not a mapping",
        )
        return None
    return data


def rel(root: Path, path: Path) -> str:
    return str(path.relative_to(root))


# The candidate surface every check reads. SC-009 snapshots it before the
# checks run and compares afterwards, so "observational" is evaluated, not
# asserted.
OBSERVED_TREES = ("semantics", "docs")
# Snapshot value for a file that could not be read; never a sha256 hex digest.
UNREADABLE = "unreadable"


def candidate_snapshot(root: Path) -> dict[str, str]:
    snapshot: dict[str, str] = {}
    for tree in OBSERVED_TREES:
        base = root / tree
        if not base.is_dir():
            continue
        for path in sorted(base.rglob("*")):
            if path.is_file() and not path.is_symlink():
                try:
                    snapshot[rel(root, path)] = sha256_file(path)
                except OSError as exc:
                    snapshot[rel(root, path)] = f"{UNREADABLE}: {type(exc).__name__}"
    return snapshot


def check_sc009(before: dict[str, str], root: Path, report: Report) -> None:
    after = candidate_snapshot(root)
    unreadable = sorted(
        path
        for snapshot in (before, after)
        for path, value in snapshot.items()
        if value.startswith(UNREADABLE)
    )
    if unreadable:
        report.fail(
            "SC-009",
            ",".join(f"{tree}/" for tree in OBSERVED_TREES),
            "files",
            sorted(set(unreadable)),
            "candidate file could not be read, so the run cannot be shown to be observational",
        )
        return
    changed = sorted(
        path for path in set(before) | set(after) if before.get(path) != after.get(path)
    )
    if changed:
        report.fail(
            "SC-009",
            ",".join(f"{tree}/" for tree in OBSERVED_TREES),
            "files",
            changed,
            "validation changed the candidate it was evaluating",
        )
        return
    report.ok(
        "SC-009",
        f"validation was observational: {len(after)} candidate files under "
        f"{' and '.join(f'{tree}/' for tree in OBSERVED_TREES)} are byte-identical before and after",
    )


def check_sc001(root: Path, report: Report) -> dict[str, dict]:
    docs: dict[str, dict] = {}
    files = sorted((root / "semantics").glob("*.yaml"))
    if not files:
        report.fail(
            "SC-001", "semantics/", "files", 0, "no canonical semantic sources found"
        )
        return docs
    before = len(report.failures)
    for path in files:
        data = load_yaml(path, report, "SC-001")
        if data is not None:
            docs[rel(root, path)] = data
    if len(report.failures) == before:
        report.ok(
            "SC-001", f"{len(files)} canonical semantic sources parse as YAML mappings"
        )
    return docs


def check_sc002(root: Path, docs: dict[str, dict], report: Report) -> None:
    registry_path = "semantics/canonical_sources.yaml"
    registry = docs.get(registry_path)
    if registry is None:
        report.fail(
            "SC-002",
            registry_path,
            "file",
            "-",
            "canonical source registry missing or unparsable",
        )
        return
    sources = registry.get("sources")
    if not isinstance(sources, list) or not sources:
        report.fail(
            "SC-002",
            registry_path,
            "sources",
            type(sources).__name__,
            "registry has no source list",
        )
        return
    before = len(report.failures)
    seen_ids: dict[str, int] = {}
    seen_paths: dict[str, int] = {}
    for index, source in enumerate(sources):
        if not isinstance(source, dict):
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}]",
                source,
                "source entry is not a mapping",
            )
            continue
        source_id = source.get("id")
        source_path = source.get("path")
        if not source_id:
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}].id",
                source_id,
                "missing canonical source id",
            )
        elif source_id in seen_ids:
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}].id",
                source_id,
                f"duplicate canonical source id (first at sources[{seen_ids[source_id]}])",
            )
        else:
            seen_ids[source_id] = index
        if not source_path:
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}].path",
                source_path,
                "missing registered path",
            )
            continue
        if source_path in seen_paths:
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}].path",
                source_path,
                f"duplicate registered path (first at sources[{seen_paths[source_path]}])",
            )
        else:
            seen_paths[source_path] = index
        if not (root / source_path).is_file():
            report.fail(
                "SC-002",
                registry_path,
                f"sources[{index}].path",
                source_path,
                "registered path does not exist",
            )
            continue
        target = docs.get(source_path)
        if target is None or target.get("canonical") is not True:
            report.fail(
                "RC-007",
                registry_path,
                f"sources[{index}].path",
                source_path,
                "registered path is not a parsed ledger declaring canonical: true",
            )
    if len(report.failures) == before:
        report.ok(
            "SC-002",
            f"{len(sources)} registered canonical sources resolve to existing files with unique ids and paths",
        )
        report.ok(
            "RC-007",
            "every registered path resolves to a canonical ledger (RC-008 uniqueness is SC-002)",
        )


def check_sc003(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    seen: dict[str, str] = {}
    for path, data in sorted(docs.items()):
        artifact_id = data.get("artifact_id")
        if not artifact_id:
            report.fail(
                "SC-003",
                path,
                "artifact_id",
                artifact_id,
                "canonical ledger declares no artifact_id",
            )
            continue
        if artifact_id in seen:
            report.fail(
                "SC-003",
                path,
                "artifact_id",
                artifact_id,
                f"duplicate artifact_id (also in {seen[artifact_id]})",
            )
        else:
            seen[artifact_id] = path
    if len(report.failures) == before:
        report.ok("SC-003", f"{len(seen)} artifact_id values are present and unique")


def check_sc004(root: Path, docs: dict[str, dict], report: Report) -> None:
    contracts_path = "semantics/contracts.yaml"
    contracts = docs.get(contracts_path)
    if contracts is None:
        report.fail(
            "SC-004",
            contracts_path,
            "file",
            "-",
            "contract catalog missing or unparsable",
        )
        return
    derivation = contracts.get("derivation")
    if not isinstance(derivation, dict):
        report.fail(
            "SC-004",
            contracts_path,
            "derivation",
            derivation,
            "derivation block missing",
        )
        return
    before = len(report.failures)
    source_artifact = derivation.get("source_artifact")
    source_path = f"semantics/{source_artifact}" if source_artifact else None
    source_doc = docs.get(source_path) if source_path else None
    if source_doc is None:
        report.fail(
            "SC-004",
            contracts_path,
            "derivation.source_artifact",
            source_artifact,
            "derivation source is not a parsed canonical semantic source",
        )
        return
    recorded_id = derivation.get("source_artifact_id")
    actual_id = source_doc.get("artifact_id")
    if recorded_id != actual_id:
        report.fail(
            "SC-004",
            contracts_path,
            "derivation.source_artifact_id",
            recorded_id,
            f"source artifact declares artifact_id {actual_id!r}",
        )
    recorded_digest = derivation.get("source_digest_sha256")
    actual_digest = sha256_file(root / source_path)
    if recorded_digest != actual_digest:
        report.fail(
            "SC-004",
            contracts_path,
            "derivation.source_digest_sha256",
            recorded_digest,
            f"sha256 of {source_path} is {actual_digest}",
        )
    invariants = source_doc.get("invariants")
    actual_count = len(invariants) if isinstance(invariants, list) else None
    recorded_count = derivation.get("source_invariant_count")
    if actual_count is None:
        report.fail(
            "SC-004",
            source_path,
            "invariants",
            type(invariants).__name__,
            "invariant corpus is not a list",
        )
    elif recorded_count != actual_count:
        report.fail(
            "SC-004",
            contracts_path,
            "derivation.source_invariant_count",
            recorded_count,
            f"{source_path} contains {actual_count} invariant records",
        )
    if len(report.failures) == before:
        report.ok(
            "SC-004",
            f"contracts.yaml derivation matches {source_path} "
            f"(artifact_id={actual_id}, sha256={actual_digest[:12]}…, invariants={actual_count})",
        )


def check_sc005(docs: dict[str, dict], report: Report) -> None:
    capabilities_path = "semantics/capabilities.yaml"
    patterns_path = "semantics/architecture_patterns.yaml"
    capabilities = docs.get(capabilities_path)
    patterns = docs.get(patterns_path)
    if capabilities is None or patterns is None:
        report.fail(
            "SC-005",
            capabilities_path if capabilities is None else patterns_path,
            "file",
            "-",
            "required ledger missing or unparsable",
        )
        return
    before = len(report.failures)
    entries = capabilities.get("capabilities")
    if not isinstance(entries, list):
        report.fail(
            "SC-005",
            capabilities_path,
            "capabilities",
            type(entries).__name__,
            "catalog is not a list",
        )
        return
    required_fields = (capabilities.get("capability_entry_contract") or {}).get(
        "required_fields"
    ) or []
    catalog_ids: set[str] = set()
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            report.fail(
                "SC-005",
                capabilities_path,
                f"capabilities[{index}]",
                entry,
                "catalog entry is not a mapping",
            )
            continue
        for field in required_fields:
            if field not in entry:
                report.fail(
                    "SC-005",
                    capabilities_path,
                    f"capabilities[{index}].{field}",
                    None,
                    "required capability field missing",
                )
        entry_id = entry.get("id")
        if entry_id in catalog_ids:
            report.fail(
                "SC-005",
                capabilities_path,
                f"capabilities[{index}].id",
                entry_id,
                "duplicate capability id",
            )
        elif entry_id:
            catalog_ids.add(entry_id)
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        requires = entry.get("requires") or {}
        for ref in (
            (requires.get("capabilities") or []) if isinstance(requires, dict) else []
        ):
            if ref not in catalog_ids:
                report.fail(
                    "SC-005",
                    capabilities_path,
                    f"capabilities[{index}].requires.capabilities",
                    ref,
                    "required capability does not resolve through the canonical capability catalog",
                )
    recorded_count = (capabilities.get("catalog_status") or {}).get(
        "admitted_capability_count"
    )
    if recorded_count != len(entries):
        report.fail(
            "SC-005",
            capabilities_path,
            "catalog_status.admitted_capability_count",
            recorded_count,
            f"catalog holds {len(entries)} admitted capability entries",
        )
    # Only fields the foundation types as canonical capability references are
    # resolved through capabilities.yaml (``capability_refs``, the ProductTopology
    # field name). Pattern-level ``architecture_obligations`` are architectural
    # traits, not capability identities, and are never resolved here (RC-012
    # checks their shape).
    pattern_list = patterns.get("patterns")
    if not isinstance(pattern_list, list):
        report.fail(
            "SC-005",
            patterns_path,
            "patterns",
            type(pattern_list).__name__,
            "pattern list missing",
        )
    else:
        for index, pattern in enumerate(pattern_list):
            if not isinstance(pattern, dict):
                continue
            for ref in pattern.get("capability_refs") or []:
                if ref not in catalog_ids:
                    report.fail(
                        "SC-005",
                        patterns_path,
                        f"patterns[{index}].capability_refs",
                        ref,
                        "canonical capability reference does not resolve through capabilities.yaml",
                    )
    if len(report.failures) == before:
        report.ok(
            "SC-005",
            f"capability model closed: {len(catalog_ids)} admitted capabilities, "
            "typed capability references resolve, traits are not resolved as capabilities",
        )


def check_sc006(docs: dict[str, dict], report: Report) -> None:
    bindings_path = "semantics/binding_catalog.yaml"
    technologies_path = "semantics/technology_capabilities.yaml"
    bindings = docs.get(bindings_path)
    technologies = docs.get(technologies_path)
    if bindings is None or technologies is None:
        report.fail(
            "SC-006",
            bindings_path if bindings is None else technologies_path,
            "file",
            "-",
            "required ledger missing or unparsable",
        )
        return
    before = len(report.failures)
    registered = {
        t.get("id")
        for t in technologies.get("technologies") or []
        if isinstance(t, dict)
    }
    binding_list = bindings.get("bindings")
    if not isinstance(binding_list, list):
        report.fail(
            "SC-006",
            bindings_path,
            "bindings",
            type(binding_list).__name__,
            "binding list missing",
        )
        return
    resolved = 0
    for index, binding in enumerate(binding_list):
        if not isinstance(binding, dict):
            continue
        for family in ("target", "provider"):
            block = binding.get(family)
            if isinstance(block, dict) and "technology" in block:
                technology = block.get("technology")
                if technology in registered:
                    resolved += 1
                else:
                    report.fail(
                        "SC-006",
                        bindings_path,
                        f"bindings[{index}].{family}.technology",
                        technology,
                        "technology is not registered in technology_capabilities.yaml",
                    )
    if len(report.failures) == before:
        report.ok(
            "SC-006",
            f"{resolved} binding technology targets resolve to registered technologies",
        )


def check_sc007(docs: dict[str, dict], report: Report) -> None:
    bindings_path = "semantics/binding_catalog.yaml"
    bindings = docs.get(bindings_path)
    if bindings is None:
        report.fail(
            "SC-007",
            bindings_path,
            "file",
            "-",
            "binding catalog missing or unparsable",
        )
        return
    before = len(report.failures)
    seen: set[str] = set()
    for index, binding in enumerate(bindings.get("bindings") or []):
        if not isinstance(binding, dict):
            report.fail(
                "SC-007",
                bindings_path,
                f"bindings[{index}]",
                binding,
                "binding entry is not a mapping",
            )
            continue
        binding_id = binding.get("id")
        if not binding_id or not isinstance(binding_id, str):
            report.fail(
                "SC-007",
                bindings_path,
                f"bindings[{index}].id",
                binding_id,
                "binding identifier missing",
            )
        elif binding_id in seen:
            report.fail(
                "SC-007",
                bindings_path,
                f"bindings[{index}].id",
                binding_id,
                "duplicate binding identifier",
            )
        else:
            seen.add(binding_id)
    if len(report.failures) == before:
        report.ok(
            "SC-007",
            f"{len(seen)} binding identifiers present and unique; no registered ledger declares a "
            "canonical binding-ID grammar, so grammar conformance is not enforced",
        )


def check_sc008(root: Path, release: str | None, report: Report) -> None:
    base = root / "docs" / "semantic-foundation"
    if release is None:
        # Numeric version order: v3.10.0 must outrank v3.5.0.
        versions = (
            sorted(
                (p.name for p in base.iterdir() if p.is_dir()),
                key=lambda name: ([int(n) for n in re.findall(r"\d+", name)], name),
            )
            if base.is_dir()
            else []
        )
        if not versions:
            report.fail(
                "SC-008",
                str(base.relative_to(root)),
                "release",
                None,
                "no release record directory found",
            )
            return
        release = versions[-1]
    release_dir = base / release
    manifest = release_dir / "MANIFEST.md"
    hashes = release_dir / "HASHES.sha256"
    if not manifest.is_file() or not hashes.is_file():
        report.fail(
            "SC-008",
            rel(root, release_dir),
            "files",
            "MANIFEST.md,HASHES.sha256",
            "release record incomplete",
        )
        return
    before = len(report.failures)
    semantics_files = sorted(
        f"semantics/{p.name}" for p in (root / "semantics").glob("*.yaml")
    )
    manifest_text = manifest.read_text(encoding="utf-8")
    listed = set(re.findall(r"`(semantics/[^`]+\.yaml)`", manifest_text))
    for path in semantics_files:
        if path not in listed:
            report.fail(
                "SC-008",
                rel(root, manifest),
                "install surface",
                path,
                "canonical source is not listed in the manifest",
            )
    for path in sorted(listed):
        if path not in semantics_files:
            report.fail(
                "SC-008",
                rel(root, manifest),
                "install surface",
                path,
                "manifest lists a file that does not exist",
            )
    count_match = re.search(
        r"contains \*\*(\d+)\*\* canonical semantic YAML files", manifest_text
    )
    if count_match is None:
        report.fail(
            "SC-008",
            rel(root, manifest),
            "install surface count",
            None,
            "manifest does not state the canonical file count",
        )
    elif int(count_match.group(1)) != len(semantics_files):
        report.fail(
            "SC-008",
            rel(root, manifest),
            "install surface count",
            int(count_match.group(1)),
            f"semantics/ holds {len(semantics_files)} canonical YAML files",
        )
    recorded: dict[str, str] = {}
    for line_no, line in enumerate(
        hashes.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{64}", parts[0]):
            report.fail(
                "SC-008",
                rel(root, hashes),
                f"line {line_no}",
                line,
                "malformed sha256 inventory line",
            )
            continue
        recorded[parts[1]] = parts[0]
    adr_files = sorted((root / "docs" / "adr").glob("ADR-*.md"))
    adr_match = re.search(r"contains \*\*(\d+)\*\* accepted ADRs", manifest_text)
    if adr_match is None:
        report.fail(
            "SC-008",
            rel(root, manifest),
            "ADR count",
            None,
            "manifest does not state the accepted ADR count",
        )
    elif int(adr_match.group(1)) != len(adr_files):
        report.fail(
            "SC-008",
            rel(root, manifest),
            "ADR count",
            int(adr_match.group(1)),
            f"docs/adr/ holds {len(adr_files)} ADR-*.md records",
        )
    # Inventory is what the manifest declares: every canonical source, every
    # accepted ADR plus the ADR index, and the release record's own documents.
    expected = {f"./{p}" for p in semantics_files}
    expected |= {f"./docs/adr/{p.name}" for p in adr_files}
    expected.add("./docs/adr/README.md")
    expected |= {f"./{p.name}" for p in release_dir.glob("*.md")}
    for entry in sorted(expected - set(recorded)):
        report.fail(
            "SC-008",
            rel(root, hashes),
            "inventory",
            entry,
            "release hash inventory omits this file",
        )
    for entry, digest in sorted(recorded.items()):
        target = (
            release_dir / entry[2:]
            if not entry.startswith(("./semantics/", "./docs/"))
            else root / entry[2:]
        )
        if not target.is_file():
            report.fail(
                "SC-008",
                rel(root, hashes),
                "inventory",
                entry,
                "hashed file does not exist",
            )
            continue
        actual = sha256_file(target)
        if actual != digest:
            report.fail(
                "SC-008",
                rel(root, hashes),
                entry,
                digest,
                f"delivered bytes hash to {actual}",
            )
    if len(report.failures) == before:
        report.ok(
            "SC-008",
            f"release {release}: manifest lists all {len(semantics_files)} canonical sources and "
            f"{len(recorded)} hashed files match delivered bytes",
        )


# The validator's own path, used as the receipt location for negative-case
# batches that prove a closure check fails closed.
VALIDATOR_PATH = "scripts/validate-semantics.py"
# Field label for a ledger's canonical owner, reported by RC-016 and RC-018.
AUTHORITY_OWNER_FIELD = "authority.owner"

DERIVATION_ITEM_KEYS = {
    "invariants.yaml": "invariants",
    "contracts.yaml": "contracts",
    "capabilities.yaml": "capabilities",
}


def check_derivation_sources(
    check: str, ledger_path: str, root: Path, docs: dict[str, dict], report: Report
) -> None:
    ledger = docs.get(ledger_path)
    if ledger is None:
        report.fail(check, ledger_path, "file", "-", "ledger missing or unparsable")
        return
    sources = (ledger.get("derivation") or {}).get("source_artifacts")
    if not isinstance(sources, list) or not sources:
        report.fail(
            check,
            ledger_path,
            "derivation.source_artifacts",
            sources,
            "derivation source list missing",
        )
        return
    before = len(report.failures)
    for index, source in enumerate(sources):
        field = f"derivation.source_artifacts[{index}]"
        if not isinstance(source, dict):
            report.fail(check, ledger_path, field, source, "entry is not a mapping")
            continue
        artifact = source.get("artifact")
        source_path = f"semantics/{artifact}" if artifact else None
        source_doc = docs.get(source_path) if source_path else None
        if source_doc is None:
            report.fail(
                check,
                ledger_path,
                f"{field}.artifact",
                artifact,
                "derivation source is not a parsed canonical semantic source",
            )
            continue
        if source.get("artifact_id") != source_doc.get("artifact_id"):
            report.fail(
                check,
                ledger_path,
                f"{field}.artifact_id",
                source.get("artifact_id"),
                f"source artifact declares artifact_id {source_doc.get('artifact_id')!r}",
            )
        actual_digest = sha256_file(root / source_path)
        if source.get("sha256") != actual_digest:
            report.fail(
                check,
                ledger_path,
                f"{field}.sha256",
                source.get("sha256"),
                f"sha256 of {source_path} is {actual_digest}",
            )
        if "item_count" in source:
            item_key = DERIVATION_ITEM_KEYS.get(artifact)
            items = source_doc.get(item_key) if item_key else None
            if not isinstance(items, list):
                report.fail(
                    check,
                    ledger_path,
                    f"{field}.item_count",
                    source.get("item_count"),
                    f"no countable record list is known for {artifact}",
                )
            elif source.get("item_count") != len(items):
                report.fail(
                    check,
                    ledger_path,
                    f"{field}.item_count",
                    source.get("item_count"),
                    f"{source_path} contains {len(items)} {item_key} records",
                )
    if len(report.failures) == before:
        report.ok(
            check,
            f"{ledger_path} derivation matches the bytes of its {len(sources)} declared sources",
        )


# RC-050 (v3.61.0, ADR-053, Quantum-L9/.github#425 F-425-3): evidence reuse in
# the receipt catalog is pinned by a semantic check, not only by HASHES drift.
# Once the catalog declares any part of reuse (reuse_basis, reuse_rule,
# reuse_is_authority or the reusable_as_current_for relation), every part must be
# present: reuse_basis stays optional (outside required_semantics), reuse confers
# no authority, the relation binds receipt to reuse_basis, the specialization rule
# is declared, and the global verification rule stays true. A catalog that
# declares no reuse (every release before v3.61.0) passes unchanged.
RECEIPT_CATALOG_PATH = "semantics/receipt_catalog.yaml"
RC050_SPECIALIZATION_RULE = (
    "specialization_declaring_reuse_must_name_its_reuse_basis_fields"
)


def _evaluate_rc050(docs: dict[str, dict], report: Report) -> bool:
    """Return True when the catalog declares reuse (and was checked)."""
    catalog = docs.get(RECEIPT_CATALOG_PATH)
    if not isinstance(catalog, dict):
        report.fail(
            "RC-050", RECEIPT_CATALOG_PATH, "document", None, "receipt catalog missing"
        )
        return True
    kernel = catalog.get("receipt_kernel") or {}
    fields = kernel.get("field_semantics") or {}
    currentness = kernel.get("currentness") or {}
    relations = catalog.get("receipt_relations") or {}
    declared = (
        "reuse_basis" in fields
        or "reuse_rule" in currentness
        or "reuse_is_authority" in currentness
        or "reusable_as_current_for" in relations
    )
    if not declared:
        return False
    path = RECEIPT_CATALOG_PATH
    if not str(fields.get("reuse_basis") or "").strip():
        report.fail(
            "RC-050",
            path,
            "receipt_kernel.field_semantics.reuse_basis",
            fields.get("reuse_basis"),
            "reuse is declared but reuse_basis is not defined",
        )
    if "reuse_basis" in (kernel.get("required_semantics") or []):
        report.fail(
            "RC-050",
            path,
            "receipt_kernel.required_semantics",
            "reuse_basis",
            "reuse_basis must stay optional (outside required_semantics)",
        )
    if not str(currentness.get("reuse_rule") or "").strip():
        report.fail(
            "RC-050",
            path,
            "receipt_kernel.currentness.reuse_rule",
            currentness.get("reuse_rule"),
            "reuse is declared but reuse_rule is not defined",
        )
    if currentness.get("reuse_is_authority") is not False:
        report.fail(
            "RC-050",
            path,
            "receipt_kernel.currentness.reuse_is_authority",
            currentness.get("reuse_is_authority"),
            "reuse must confer no authority (must be false)",
        )
    relation = relations.get("reusable_as_current_for")
    if (
        not isinstance(relation, dict)
        or relation.get("subject") != "receipt"
        or relation.get("object") != "reuse_basis"
    ):
        report.fail(
            "RC-050",
            path,
            "receipt_relations.reusable_as_current_for",
            relation,
            "relation must bind subject receipt to object reuse_basis",
        )
    rules = (catalog.get("specialization_contract") or {}).get("rules") or []
    if RC050_SPECIALIZATION_RULE not in rules:
        report.fail(
            "RC-050",
            path,
            "specialization_contract.rules",
            RC050_SPECIALIZATION_RULE,
            "a reuse-declaring specialization must be required to name its reuse_basis fields",
        )
    global_rules = catalog.get("global_rules") or {}
    if (
        global_rules.get("verification_must_not_depend_only_on_the_recorded_verdict")
        is not True
    ):
        report.fail(
            "RC-050",
            path,
            "global_rules.verification_must_not_depend_only_on_the_recorded_verdict",
            global_rules.get(
                "verification_must_not_depend_only_on_the_recorded_verdict"
            ),
            "declaring reuse must not relax the global verification rule",
        )
    return True


def check_rc050(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    declared = _evaluate_rc050(docs, report)
    if len(report.failures) != before:
        return
    if not declared:
        report.ok(
            "RC-050", "receipt catalog declares no evidence reuse; nothing to pin"
        )
        return

    def m(fn):
        d = copy.deepcopy(docs)
        fn(d[RECEIPT_CATALOG_PATH])
        return d

    def kernel(c: dict) -> dict:
        return c["receipt_kernel"]

    cases = [
        (
            "reuse_is_authority true",
            lambda c: kernel(c)["currentness"].update(reuse_is_authority=True),
        ),
        (
            "reuse_is_authority removed",
            lambda c: kernel(c)["currentness"].pop("reuse_is_authority"),
        ),
        (
            "reuse_basis made required",
            lambda c: kernel(c)["required_semantics"].append("reuse_basis"),
        ),
        (
            "reuse_basis removed",
            lambda c: kernel(c)["field_semantics"].pop("reuse_basis"),
        ),
        ("reuse_rule removed", lambda c: kernel(c)["currentness"].pop("reuse_rule")),
        (
            "relation retargeted",
            lambda c: c["receipt_relations"]["reusable_as_current_for"].update(
                object="claim"
            ),
        ),
        (
            "specialization rule removed",
            lambda c: c["specialization_contract"]["rules"].remove(
                RC050_SPECIALIZATION_RULE
            ),
        ),
        (
            "global verification rule relaxed",
            lambda c: c["global_rules"].update(
                verification_must_not_depend_only_on_the_recorded_verdict=False
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc050(m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-050",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-050",
            "receipt-catalog evidence reuse is complete: reuse_basis optional, reuse_is_authority false, "
            "reusable_as_current_for binds receipt to reuse_basis, specialization rule declared, global "
            f"verification rule true; {rejected} negative cases rejected",
        )


def check_rc004(docs: dict[str, dict], report: Report) -> None:
    profiles_path = "semantics/projection_profiles.yaml"
    catalog = docs.get(profiles_path)
    if catalog is None:
        report.fail(
            "RC-004",
            profiles_path,
            "file",
            "-",
            "projection catalog missing or unparsable",
        )
        return
    source_classes = catalog.get("source_classes")
    profiles = catalog.get("projection_profiles")
    if not isinstance(source_classes, dict) or not isinstance(profiles, list):
        report.fail(
            "RC-004",
            profiles_path,
            "source_classes/projection_profiles",
            None,
            "catalog shape missing",
        )
        return
    before = len(report.failures)
    resolved = 0
    for index, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            continue
        sources = profile.get("sources")
        names = (
            list(sources.keys())
            if isinstance(sources, dict)
            else list(sources)
            if isinstance(sources, list)
            else None
        )
        if names is None:
            report.fail(
                "RC-004",
                profiles_path,
                f"projection_profiles[{index}].sources",
                sources,
                "profile declares no source mapping or list",
            )
            continue
        for name in names:
            if name in source_classes:
                resolved += 1
            else:
                report.fail(
                    "RC-004",
                    profiles_path,
                    f"projection_profiles[{index}].sources",
                    name,
                    "projection source does not resolve to source_classes",
                )
    if len(report.failures) == before:
        report.ok(
            "RC-004",
            f"{resolved} projection source references across {len(profiles)} profiles resolve to source_classes",
        )


IDENTITY_PROFILE_ID = "l9.projection/product-identity-topology@1"
IDENTITY_TOPOLOGY_SELECTORS = (
    "$.identity",
    "$.governance",
    "$.product.id",
    "$.product.kind",
)
STAGE_CONSUMER_PREFIX = "semantic_build_stage."
OLD_PATTERN_FIELD = "required_capabilities"
OBLIGATION_FIELD = "architecture_obligations"
COMPILATION_PROFILES_PATH = "semantics/compilation_profiles.yaml"
VOCABULARY_PATH = "semantics/vocabulary.yaml"
# Stage fields the canonical compilation profile owns and the vocabulary only
# represents. Presentation and indirection fields (label, validation.*) are
# vocabulary-owned and intentionally not compared.
STAGE_PARITY_FIELDS = ("consumes", "operations", "produces")

# RC-014 identity registry closure. The two registries name identity
# coordinates only (identity_model.yaml authority sources
# actor_registry_and_identity_resolution_contract and
# surface_registry_and_runtime_evidence). Equal strings across the two
# dimensions are legal; ownership fields of another dimension and any
# runtime-resolution structure are not.
ACTOR_REGISTRY_PATH = "semantics/actor_registry.yaml"
SURFACE_REGISTRY_PATH = "semantics/surface_registry.yaml"
IDENTITY_ID_PATTERN = re.compile(r"^[a-z0-9]+(-[a-z0-9]+)*$")
CROSS_DIMENSION_FIELDS = (
    "governance_profile_ref",
    "provider_ref",
    "adapter_ref",
    "credential_ref",
    "signing_key_ref",
    "grants",
    "permissions",
    "roles",
    "token",
    "tokens",
)
ACTOR_FORBIDDEN_ENTRY_FIELDS = ("surface_ref",) + CROSS_DIMENSION_FIELDS
SURFACE_FORBIDDEN_ENTRY_FIELDS = ("actor_ref",) + CROSS_DIMENSION_FIELDS
RESOLVER_LEAKAGE_KEYS = (
    "environment_variables",
    "environment_variable",
    "env_vars",
    "env",
    "environment_markers",
    "runtime_markers",
    "marker_precedence",
    "marker_interpretation",
    "host_detection",
    "detection_rules",
    "resolution_rules",
    "resolver",
    "memory_write",
    "memory_write_behavior",
    "credential_provisioning",
    "governance_profile_inference",
)


def _profile_label(index: int, profile: dict) -> str:
    return f"projection_profiles[{index}] ({profile.get('id') or 'no id'})"


def _profile_catalog(
    check: str, docs: dict[str, dict], report: Report
) -> tuple[dict, list] | None:
    profiles_path = "semantics/projection_profiles.yaml"
    catalog = docs.get(profiles_path)
    if catalog is None:
        report.fail(
            check,
            profiles_path,
            "file",
            "-",
            "projection catalog missing or unparsable",
        )
        return None
    profiles = catalog.get("projection_profiles")
    if not isinstance(profiles, list):
        report.fail(
            check,
            profiles_path,
            "projection_profiles",
            profiles,
            "profile list missing",
        )
        return None
    return catalog, profiles


def check_rc003(docs: dict[str, dict], report: Report) -> None:
    loaded = _profile_catalog("RC-003", docs, report)
    if loaded is None:
        return
    catalog, profiles = loaded
    profiles_path = "semantics/projection_profiles.yaml"
    classes = catalog.get("profile_classes")
    if not isinstance(classes, dict) or not classes:
        report.fail(
            "RC-003",
            profiles_path,
            "profile_classes",
            classes,
            "class registry missing",
        )
        return
    before = len(report.failures)
    for index, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            continue
        if profile.get("class") not in classes:
            report.fail(
                "RC-003",
                profiles_path,
                f"{_profile_label(index, profile)}.class",
                profile.get("class"),
                "profile class does not resolve to profile_classes",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-003",
            f"{len(profiles)} projection profile classes resolve to the {len(classes)} declared profile_classes",
        )


def check_rc005(docs: dict[str, dict], report: Report) -> None:
    loaded = _profile_catalog("RC-005", docs, report)
    if loaded is None:
        return
    catalog, profiles = loaded
    profiles_path = "semantics/projection_profiles.yaml"
    source_classes = catalog.get("source_classes") or {}
    vocabulary = docs.get("semantics/vocabulary.yaml") or {}
    stage_ids = {
        str(stage.get("id"))
        for stage in vocabulary.get("semantic_build_stages") or []
        if isinstance(stage, dict)
    }
    before = len(report.failures)
    identity_seen = False
    stage_count = 0
    for index, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            continue
        label = _profile_label(index, profile)
        if profile.get("class") == "stage":
            stage_count += 1
            consumer = str(profile.get("consumer") or "")
            if not consumer.startswith(STAGE_CONSUMER_PREFIX):
                report.fail(
                    "RC-005",
                    profiles_path,
                    f"{label}.consumer",
                    profile.get("consumer"),
                    f"stage profile consumer must start with {STAGE_CONSUMER_PREFIX!r}",
                )
            elif consumer.removeprefix(STAGE_CONSUMER_PREFIX) not in stage_ids:
                report.fail(
                    "RC-005",
                    profiles_path,
                    f"{label}.consumer",
                    consumer,
                    "referenced stage is not declared in vocabulary.semantic_build_stages",
                )
        if profile.get("id") != IDENTITY_PROFILE_ID:
            continue
        identity_seen = True
        sources = profile.get("sources")
        if not isinstance(sources, dict):
            report.fail(
                "RC-005",
                profiles_path,
                f"{label}.sources",
                sources,
                "identity projection sources must be a source-local selector mapping",
            )
            continue
        if "selects" in profile:
            report.fail(
                "RC-005",
                profiles_path,
                f"{label}.selects",
                profile.get("selects"),
                "identity projection must not carry a profile-level selects field",
            )
        for name in ("product_topology", "identity_model"):
            block = sources.get(name)
            if name not in source_classes:
                report.fail(
                    "RC-005",
                    profiles_path,
                    f"{label}.sources.{name}",
                    name,
                    "source does not resolve to source_classes",
                )
            selectors = block.get("selectors") if isinstance(block, dict) else None
            if not isinstance(selectors, list) or not selectors:
                report.fail(
                    "RC-005",
                    profiles_path,
                    f"{label}.sources.{name}.selectors",
                    selectors,
                    "source must own a non-empty selectors list",
                )
                continue
            if name == "product_topology" and set(map(str, selectors)) != set(
                IDENTITY_TOPOLOGY_SELECTORS
            ):
                report.fail(
                    "RC-005",
                    profiles_path,
                    f"{label}.sources.product_topology.selectors",
                    selectors,
                    f"ProductTopology selection must be exactly {list(IDENTITY_TOPOLOGY_SELECTORS)}",
                )
    if not identity_seen:
        report.fail(
            "RC-005",
            profiles_path,
            "projection_profiles",
            IDENTITY_PROFILE_ID,
            "identity projection profile is missing",
        )
    if len(report.failures) == before:
        report.ok(
            "RC-005",
            f"identity projection uses source-local selectors; {stage_count} stage profiles bind "
            "to declared semantic_build_stages",
        )


def check_rc012(docs: dict[str, dict], report: Report) -> None:
    patterns_path = "semantics/architecture_patterns.yaml"
    profiles_path = "semantics/projection_profiles.yaml"
    patterns = docs.get(patterns_path)
    loaded = _profile_catalog("RC-012", docs, report)
    if patterns is None or loaded is None:
        if patterns is None:
            report.fail(
                "RC-012",
                patterns_path,
                "file",
                "-",
                "pattern catalog missing or unparsable",
            )
        return
    _catalog, profiles = loaded
    before = len(report.failures)
    obligation_count = 0
    for index, pattern in enumerate(patterns.get("patterns") or []):
        if not isinstance(pattern, dict):
            continue
        if OLD_PATTERN_FIELD in pattern:
            report.fail(
                "RC-012",
                patterns_path,
                f"patterns[{index}].{OLD_PATTERN_FIELD}",
                pattern.get("id"),
                f"architecture obligations must be declared as {OBLIGATION_FIELD}",
            )
        if OBLIGATION_FIELD in pattern:
            values = pattern.get(OBLIGATION_FIELD)
            if not isinstance(values, list) or not all(
                isinstance(v, str) and v.strip() for v in values
            ):
                report.fail(
                    "RC-012",
                    patterns_path,
                    f"patterns[{index}].{OBLIGATION_FIELD}",
                    values,
                    "architecture obligations must be a list of non-empty strings",
                )
            else:
                obligation_count += len(values)
    for name, block in (patterns.get("projection_profiles") or {}).items():
        includes = block.get("include") if isinstance(block, dict) else None
        if isinstance(includes, list) and OLD_PATTERN_FIELD in includes:
            report.fail(
                "RC-012",
                patterns_path,
                f"projection_profiles.{name}.include",
                OLD_PATTERN_FIELD,
                f"pattern projection include must name {OBLIGATION_FIELD}",
            )
    old_selector = f"$.patterns[*].{OLD_PATTERN_FIELD}"
    new_selector = f"$.patterns[*].{OBLIGATION_FIELD}"
    selecting_profiles = 0
    for index, profile in enumerate(profiles):
        if not isinstance(profile, dict):
            continue
        sources = profile.get("sources")
        blocks = sources.values() if isinstance(sources, dict) else []
        selectors = [
            str(s)
            for block in blocks
            if isinstance(block, dict)
            for s in block.get("selectors") or []
        ]
        if old_selector in selectors:
            report.fail(
                "RC-012",
                profiles_path,
                f"{_profile_label(index, profile)}.sources.architecture_patterns.selectors",
                old_selector,
                f"selector must target {new_selector}",
            )
        if new_selector in selectors:
            selecting_profiles += 1
    if selecting_profiles == 0:
        report.fail(
            "RC-012",
            profiles_path,
            "projection_profiles",
            new_selector,
            "no projection selects architecture-pattern obligations",
        )
    if len(report.failures) == before:
        report.ok(
            "RC-012",
            f"{obligation_count} architecture obligations typed as {OBLIGATION_FIELD}; "
            f"{selecting_profiles} profiles select them; no {OLD_PATTERN_FIELD} field or selector remains",
        )


def _stage_sequence(
    check: str, path: str, field: str, stages: object, report: Report
) -> list[tuple[int, str]] | None:
    """Return [(ordinal, id)] in list order, or None after failing closed.

    Each entry must be a mapping with a non-empty string ``id`` and an integer
    ``ordinal``; ids and ordinals must be unique; ordinals must equal the list
    position (1..N) because both ledgers declare stages as ordered.
    """
    if not isinstance(stages, list) or not stages:
        report.fail(check, path, field, stages, "stage list missing or empty")
        return None
    sequence: list[tuple[int, str]] = []
    before = len(report.failures)
    for index, stage in enumerate(stages):
        label = f"{field}[{index}]"
        if not isinstance(stage, dict):
            report.fail(check, path, label, stage, "stage entry is not a mapping")
            continue
        stage_id = stage.get("id")
        ordinal = stage.get("ordinal")
        if not isinstance(stage_id, str) or not stage_id:
            report.fail(check, path, f"{label}.id", stage_id, "stage id missing")
            continue
        if not isinstance(ordinal, int) or isinstance(ordinal, bool):
            report.fail(
                check, path, f"{label}.ordinal", ordinal, "stage ordinal missing"
            )
            continue
        if ordinal != index + 1:
            report.fail(
                check,
                path,
                f"{label}.ordinal",
                ordinal,
                f"stage {stage_id!r} is listed at position {index + 1}; ordinals must follow list order",
            )
        sequence.append((ordinal, stage_id))
    ids = [stage_id for _, stage_id in sequence]
    for stage_id in sorted(set(ids)):
        if ids.count(stage_id) > 1:
            report.fail(check, path, field, stage_id, "duplicate stage id")
    ordinals = [ordinal for ordinal, _ in sequence]
    for ordinal in sorted(set(ordinals)):
        if ordinals.count(ordinal) > 1:
            report.fail(check, path, field, ordinal, "duplicate stage ordinal")
    return sequence if len(report.failures) == before else None


def check_rc013(docs: dict[str, dict], report: Report) -> None:
    """Stage-domain equality: vocabulary.semantic_build_stages must list exactly
    the stages of the canonical compilation profile, in the same order, with
    the same ordinals. The vocabulary projects the profile; it never defines a
    stage of its own."""
    ledger = docs.get(COMPILATION_PROFILES_PATH)
    if ledger is None:
        report.fail(
            "RC-013",
            COMPILATION_PROFILES_PATH,
            "file",
            "-",
            "compilation profile ledger missing or unparsable",
        )
        return
    if ledger.get("canonical") is not True:
        report.fail(
            "RC-013",
            COMPILATION_PROFILES_PATH,
            "canonical",
            ledger.get("canonical"),
            "compilation profile ledger must declare canonical: true",
        )
        return
    profiles = ledger.get("profiles")
    if not isinstance(profiles, list) or len(profiles) != 1:
        report.fail(
            "RC-013",
            COMPILATION_PROFILES_PATH,
            "profiles",
            len(profiles) if isinstance(profiles, list) else profiles,
            "exactly one canonical compilation profile is expected; no ledger "
            "declares a selection rule for several",
        )
        return
    profile = profiles[0]
    if not isinstance(profile, dict):
        report.fail(
            "RC-013", COMPILATION_PROFILES_PATH, "profiles[0]", profile, "not a mapping"
        )
        return
    profile_id = profile.get("id") or "no id"
    canonical = _stage_sequence(
        "RC-013",
        COMPILATION_PROFILES_PATH,
        f"profiles[0] ({profile_id}).stages",
        profile.get("stages"),
        report,
    )
    vocabulary = docs.get(VOCABULARY_PATH)
    if vocabulary is None:
        report.fail(
            "RC-013", VOCABULARY_PATH, "file", "-", "vocabulary missing or unparsable"
        )
        return
    declared = _stage_sequence(
        "RC-013",
        VOCABULARY_PATH,
        "semantic_build_stages",
        vocabulary.get("semantic_build_stages"),
        report,
    )
    if canonical is None or declared is None:
        return
    before = len(report.failures)
    canonical_ids = {stage_id: ordinal for ordinal, stage_id in canonical}
    declared_ids = {stage_id: ordinal for ordinal, stage_id in declared}
    for stage_id, ordinal in canonical_ids.items():
        if stage_id not in declared_ids:
            report.fail(
                "RC-013",
                VOCABULARY_PATH,
                "semantic_build_stages",
                stage_id,
                f"stage declared at ordinal {ordinal} by {profile_id} is absent from the vocabulary",
            )
    for stage_id, ordinal in declared_ids.items():
        if stage_id not in canonical_ids:
            report.fail(
                "RC-013",
                VOCABULARY_PATH,
                f"semantic_build_stages[{ordinal - 1}].id",
                stage_id,
                f"stage is not declared by the canonical compilation profile {profile_id}",
            )
    for index, (ordinal, stage_id) in enumerate(declared):
        expected = canonical_ids.get(stage_id)
        if expected is not None and expected != ordinal:
            report.fail(
                "RC-013",
                VOCABULARY_PATH,
                f"semantic_build_stages[{index}].ordinal",
                ordinal,
                f"stage {stage_id!r} has ordinal {expected} in {profile_id}",
            )
    if len(report.failures) == before and [s for _, s in declared] != [
        s for _, s in canonical
    ]:
        report.fail(
            "RC-013",
            VOCABULARY_PATH,
            "semantic_build_stages",
            [s for _, s in declared],
            f"stage order differs from {profile_id}: {[s for _, s in canonical]}",
        )
    if len(report.failures) == before:
        _compare_stage_fields(
            profile_id,
            profile.get("stages"),
            vocabulary.get("semantic_build_stages"),
            report,
        )
    if len(report.failures) == before:
        report.ok(
            "RC-013",
            f"vocabulary.semantic_build_stages equals the {len(canonical)}-stage canonical "
            f"profile {profile_id}: ids, order, ordinals, "
            + ", ".join(STAGE_PARITY_FIELDS[:-1])
            + f", and {STAGE_PARITY_FIELDS[-1]} agree",
        )


def _compare_stage_fields(
    profile_id: str, canonical: list, declared: list, report: Report
) -> None:
    """Field-level parity: every vocabulary stage carries the canonical
    profile's exact consumes, operations, and produces lists (same values,
    same order). Called only after ids, order, and ordinals already agree."""
    canonical_by_id = {stage["id"]: stage for stage in canonical}
    for index, stage in enumerate(declared):
        stage_id = stage["id"]
        canonical_stage = canonical_by_id[stage_id]
        for field in STAGE_PARITY_FIELDS:
            expected = canonical_stage.get(field)
            if not isinstance(expected, list) or not expected:
                report.fail(
                    "RC-013",
                    COMPILATION_PROFILES_PATH,
                    f"stages ({stage_id}).{field}",
                    expected,
                    f"canonical profile {profile_id} must declare a non-empty list",
                )
                continue
            actual = stage.get(field)
            if actual != expected:
                report.fail(
                    "RC-013",
                    VOCABULARY_PATH,
                    f"semantic_build_stages[{index}] ({stage_id}).{field}",
                    actual,
                    f"canonical profile {profile_id} declares {expected!r}",
                )


def _walk_keys(node: object, trail: str, found: list[tuple[str, str]]) -> None:
    if isinstance(node, dict):
        for key, value in node.items():
            path = f"{trail}.{key}" if trail else str(key)
            if str(key) in RESOLVER_LEAKAGE_KEYS:
                found.append((path, str(key)))
            _walk_keys(value, path, found)
    elif isinstance(node, list):
        for index, item in enumerate(node):
            _walk_keys(item, f"{trail}[{index}]", found)


def _check_identity_registry(
    check: str,
    path: str,
    docs: dict[str, dict],
    report: Report,
    entries_key: str,
    status_vocab_key: str,
    kind_vocab_key: str | None,
    forbidden_entry_fields: tuple[str, ...],
) -> tuple[set[str], set[str]] | None:
    """IR-001/IR-003 shape, IR-002/IR-004 aliases, IR-005 dimension
    separation, IR-008 resolver leakage for one registry. Returns
    (canonical ids, alias keys) or None after failing closed."""
    ledger = docs.get(path)
    if ledger is None:
        report.fail(check, path, "file", "-", "registry missing or unparsable")
        return None
    before = len(report.failures)
    artifact_id = ledger.get("artifact_id")
    if not isinstance(artifact_id, str) or not artifact_id:
        report.fail(check, path, "artifact_id", artifact_id, "artifact_id missing")
    else:
        holders = [p for p, d in docs.items() if d.get("artifact_id") == artifact_id]
        if len(holders) != 1:
            report.fail(
                check,
                path,
                "artifact_id",
                artifact_id,
                f"artifact_id is declared by {len(holders)} ledgers: {sorted(holders)}",
            )
    if ledger.get("canonical") is not True:
        report.fail(
            check, path, "canonical", ledger.get("canonical"), "must be canonical: true"
        )
    statuses = ledger.get(status_vocab_key)
    if not isinstance(statuses, dict) or not statuses:
        report.fail(
            check, path, status_vocab_key, statuses, "bounded status vocabulary missing"
        )
        statuses = {}
    kinds: dict = {}
    if kind_vocab_key is not None:
        kinds = ledger.get(kind_vocab_key)
        if not isinstance(kinds, dict) or not kinds:
            report.fail(
                check, path, kind_vocab_key, kinds, "bounded kind vocabulary missing"
            )
            kinds = {}
    entries = ledger.get(entries_key)
    if not isinstance(entries, list) or not entries:
        report.fail(check, path, entries_key, entries, "registry entries missing")
        return None
    ids: list[str] = []
    for index, entry in enumerate(entries):
        label = f"{entries_key}[{index}]"
        if not isinstance(entry, dict):
            report.fail(check, path, label, entry, "entry is not a mapping")
            continue
        entry_id = entry.get("id")
        if not isinstance(entry_id, str) or not IDENTITY_ID_PATTERN.match(entry_id):
            report.fail(
                check,
                path,
                f"{label}.id",
                entry_id,
                "identity id must be non-empty normalized kebab-case",
            )
        else:
            ids.append(entry_id)
        if entry.get("status") not in statuses:
            report.fail(
                check,
                path,
                f"{label}.status",
                entry.get("status"),
                f"status must be one of {sorted(statuses)}",
            )
        if kind_vocab_key is not None and entry.get("kind") not in kinds:
            report.fail(
                check,
                path,
                f"{label}.kind",
                entry.get("kind"),
                f"kind must be one of {sorted(kinds)}",
            )
        for field in forbidden_entry_fields:
            if field in entry:
                report.fail(
                    check,
                    path,
                    f"{label}.{field}",
                    entry.get(field),
                    "cross-dimension ownership field is not allowed in an identity registry",
                )
    for entry_id in sorted(set(ids)):
        if ids.count(entry_id) > 1:
            report.fail(check, path, entries_key, entry_id, "duplicate identity id")
    canonical_ids = set(ids)
    # Lifecycle succession (lifecycle.yaml lifecycle_relations.successor_of):
    # a superseded entry names its successor(s) as <artifact_id>#<id>
    # coordinates of current entries of this registry; no other entry names a
    # successor. History is kept: superseded and retired entries stay
    # addressable and are never removed.
    # Only ids that passed validation above: a malformed (e.g. list or mapping)
    # id is already reported and must not crash this map as an unhashable key.
    status_of = {
        e["id"]: e.get("status")
        for e in entries
        if isinstance(e, dict)
        and isinstance(e.get("id"), str)
        and e["id"] in canonical_ids
    }
    coordinate_prefix = f"{artifact_id}#"
    for index, entry in enumerate(entries):
        if not isinstance(entry, dict):
            continue
        refs = entry.get("successor_refs")
        trail = f"{entries_key}[{index}].successor_refs"
        if entry.get("status") == "superseded":
            if (
                not isinstance(refs, list)
                or not refs
                or len(refs) != len(set(map(str, refs)))
                or any(
                    not isinstance(r, str)
                    or not r.startswith(coordinate_prefix)
                    or status_of.get(r[len(coordinate_prefix) :]) != "current"
                    for r in refs
                )
            ):
                report.fail(
                    check,
                    path,
                    trail,
                    refs,
                    "a superseded identity names its current successor(s) as "
                    "<artifact_id>#<id> coordinates of this registry",
                )
        elif refs is not None:
            report.fail(
                check,
                path,
                trail,
                refs,
                "only a superseded identity names a successor",
            )
    aliases = ledger.get("aliases")
    alias_keys: list[str] = []
    if aliases is None:
        aliases = []
    if not isinstance(aliases, list):
        report.fail(check, path, "aliases", aliases, "aliases must be a list")
        aliases = []
    for index, alias in enumerate(aliases):
        label = f"aliases[{index}]"
        if not isinstance(alias, dict):
            report.fail(check, path, label, alias, "alias entry is not a mapping")
            continue
        key = alias.get("alias")
        target = alias.get("canonical")
        if not isinstance(key, str) or not IDENTITY_ID_PATTERN.match(key):
            report.fail(
                check,
                path,
                f"{label}.alias",
                key,
                "alias must be non-empty normalized kebab-case",
            )
            continue
        alias_keys.append(key)
        if key in canonical_ids:
            report.fail(
                check,
                path,
                f"{label}.alias",
                key,
                "alias shadows a canonical identity id in the same dimension",
            )
        if target not in canonical_ids:
            report.fail(
                check,
                path,
                f"{label}.canonical",
                target,
                "alias target does not resolve to a canonical identity id in this registry",
            )
        elif status_of.get(target) == "superseded":
            report.fail(
                check,
                path,
                f"{label}.canonical",
                target,
                "an alias canonicalizes to the successor of a superseded identity, not to it",
            )
    for key in sorted(set(alias_keys)):
        if alias_keys.count(key) > 1:
            report.fail(check, path, "aliases", key, "duplicate alias key")
    for index, alias in enumerate(aliases):
        if isinstance(alias, dict) and alias.get("canonical") in alias_keys:
            report.fail(
                check,
                path,
                f"aliases[{index}].canonical",
                alias.get("canonical"),
                "alias targets another alias",
            )
    leaks: list[tuple[str, str]] = []
    _walk_keys(ledger, "", leaks)
    for trail, key in leaks:
        report.fail(
            check,
            path,
            trail,
            key,
            "runtime-resolution structure is downstream operating-plane responsibility",
        )
    if len(report.failures) != before:
        return None
    return canonical_ids, set(alias_keys)


def check_rc014(docs: dict[str, dict], report: Report) -> None:
    """Identity registry closure (IR-001..IR-008)."""
    before = len(report.failures)
    actor = _check_identity_registry(
        "RC-014",
        ACTOR_REGISTRY_PATH,
        docs,
        report,
        "actors",
        "actor_statuses",
        "actor_kinds",
        ACTOR_FORBIDDEN_ENTRY_FIELDS,
    )
    surface = _check_identity_registry(
        "RC-014",
        SURFACE_REGISTRY_PATH,
        docs,
        report,
        "surfaces",
        "surface_statuses",
        None,
        SURFACE_FORBIDDEN_ENTRY_FIELDS,
    )
    # IR-007 registration closure: once in canonical_sources, once in the
    # compiler manifest's semantic_catalogs. SC-008 covers release inventory.
    registry = docs.get("semantics/canonical_sources.yaml") or {}
    registered = [
        s.get("path") for s in registry.get("sources") or [] if isinstance(s, dict)
    ]
    manifest = docs.get("semantics/generic_compiler_manifest.yaml") or {}
    requires = manifest.get("requires") or {}
    catalogs = requires.get("semantic_catalogs") if isinstance(requires, dict) else []
    for path in (ACTOR_REGISTRY_PATH, SURFACE_REGISTRY_PATH):
        name = path.removeprefix("semantics/")
        if registered.count(path) != 1:
            report.fail(
                "RC-014",
                "semantics/canonical_sources.yaml",
                "sources",
                path,
                f"registry must be registered exactly once (found {registered.count(path)})",
            )
        classified = sum(
            1
            for entries in (requires.values() if isinstance(requires, dict) else [])
            if isinstance(entries, list)
            for entry in entries
            if entry == name
        )
        if (
            not isinstance(catalogs, list)
            or catalogs.count(name) != 1
            or classified != 1
        ):
            report.fail(
                "RC-014",
                "semantics/generic_compiler_manifest.yaml",
                "requires.semantic_catalogs",
                name,
                "registry must be classified exactly once, under semantic_catalogs",
            )
    if len(report.failures) != before or actor is None or surface is None:
        return
    actor_ids, actor_aliases = actor
    surface_ids, surface_aliases = surface
    # IR-006: cross-dimension string equality is legal and is only reported.
    overlap = sorted((actor_ids | actor_aliases) & (surface_ids | surface_aliases))
    report.ok(
        "RC-014",
        f"identity registries closed: {len(actor_ids)} actors with {len(actor_aliases)} "
        f"typed aliases, {len(surface_ids)} surfaces with {len(surface_aliases)} typed "
        f"aliases; no cross-dimension ownership field, no runtime-resolution structure; "
        f"{len(overlap)} strings legally shared across dimensions {overlap}",
    )


REPO_OPS_IR_ID = "l9.repository-operations-ir/v1"
REPO_OPS_CLASS = "repository_operations_ir"
REPO_OPS_PYPROJECT_BINDING = "l9.binding/repository-operations-pyproject@1"
REPO_OPS_MAKEFILE_BINDING = "l9.binding/repository-operations-makefile@1"
REPO_OPS_PROFILE = "l9.projection/repository-operations-compiler@1"
REPO_OPS_FORBIDDEN = {
    "repository_specific_semantic_invention",
    "dependency_constraint_invention",
    "build_backend_invention",
    "target_artifact_as_semantic_authority",
    "node_or_package_json_semantics_in_first_version",
}


def _unique_entry(entries: object, key: str, value: str) -> tuple[dict | None, int]:
    if not isinstance(entries, list):
        return None, 0
    matches = [
        entry
        for entry in entries
        if isinstance(entry, dict) and entry.get(key) == value
    ]
    return (matches[0] if len(matches) == 1 else None, len(matches))


def _evaluate_rc015(docs: dict[str, dict], report: Report) -> None:
    ir_path = "semantics/ir_catalog.yaml"
    bindings_path = "semantics/binding_catalog.yaml"
    technologies_path = "semantics/technology_capabilities.yaml"
    profiles_path = "semantics/projection_profiles.yaml"
    capabilities_path = "semantics/capabilities.yaml"
    technology_profiles_path = "semantics/technology_profiles.yaml"

    ir_catalog = docs.get(ir_path) or {}
    ir, ir_count = _unique_entry(ir_catalog.get("irs"), "id", REPO_OPS_IR_ID)
    if ir_count != 1:
        report.fail(
            "RC-015",
            ir_path,
            "irs",
            REPO_OPS_IR_ID,
            f"IR must exist exactly once (found {ir_count})",
        )
    elif ir.get("semantic_class") != REPO_OPS_CLASS:
        report.fail(
            "RC-015",
            ir_path,
            f"irs[{REPO_OPS_IR_ID}].semantic_class",
            ir.get("semantic_class"),
            f"must be {REPO_OPS_CLASS!r}",
        )

    transitions = [
        item
        for item in ir_catalog.get("allowed_transitions") or []
        if isinstance(item, dict)
        and item.get("from") == REPO_OPS_IR_ID
        and item.get("to") == "l9.target-ir/v1"
    ]
    if len(transitions) != 1:
        report.fail(
            "RC-015",
            ir_path,
            "allowed_transitions",
            REPO_OPS_IR_ID,
            f"IR -> target transition must exist exactly once (found {len(transitions)})",
        )
    else:
        ops = set(transitions[0].get("operations") or [])
        for required in ("binding_selection", "lowering"):
            if required not in ops:
                report.fail(
                    "RC-015",
                    ir_path,
                    "allowed_transitions.operations",
                    required,
                    "required repository-operations lowering operation missing",
                )

    technologies = (docs.get(technologies_path) or {}).get("technologies") or []
    for technology in ("python", "toml", "makefile"):
        _entry, count = _unique_entry(technologies, "id", technology)
        if count != 1:
            report.fail(
                "RC-015",
                technologies_path,
                "technologies",
                technology,
                f"technology must exist exactly once (found {count})",
            )

    binding_list = (docs.get(bindings_path) or {}).get("bindings") or []
    pyproject, py_count = _unique_entry(binding_list, "id", REPO_OPS_PYPROJECT_BINDING)
    makefile, make_count = _unique_entry(binding_list, "id", REPO_OPS_MAKEFILE_BINDING)
    for binding, count, binding_id, technology, artifact in (
        (pyproject, py_count, REPO_OPS_PYPROJECT_BINDING, "toml", "pyproject.toml"),
        (makefile, make_count, REPO_OPS_MAKEFILE_BINDING, "makefile", "Makefile"),
    ):
        if count != 1 or binding is None:
            report.fail(
                "RC-015",
                bindings_path,
                "bindings",
                binding_id,
                f"binding must exist exactly once (found {count})",
            )
            continue
        if binding.get("source_ir") != REPO_OPS_CLASS:
            report.fail(
                "RC-015",
                bindings_path,
                f"{binding_id}.source_ir",
                binding.get("source_ir"),
                f"must consume {REPO_OPS_CLASS}",
            )
        if binding.get("target_ir") != "target_ir":
            report.fail(
                "RC-015",
                bindings_path,
                f"{binding_id}.target_ir",
                binding.get("target_ir"),
                "must produce target_ir",
            )
        target = binding.get("target") or {}
        if target.get("technology") != technology:
            report.fail(
                "RC-015",
                bindings_path,
                f"{binding_id}.target.technology",
                target.get("technology"),
                f"must target {technology}",
            )
        if target.get("artifact") != artifact:
            report.fail(
                "RC-015",
                bindings_path,
                f"{binding_id}.target.artifact",
                target.get("artifact"),
                f"must target {artifact}",
            )

    if makefile is not None:
        maps = makefile.get("maps")
        expected_maps = {"build": "build", "test": "test", "validate": "validate"}
        if maps != expected_maps:
            report.fail(
                "RC-015",
                bindings_path,
                f"{REPO_OPS_MAKEFILE_BINDING}.maps",
                maps,
                f"Makefile v1 map must be exactly {expected_maps}",
            )

    profile_list = (docs.get(profiles_path) or {}).get("projection_profiles") or []
    profile, profile_count = _unique_entry(profile_list, "id", REPO_OPS_PROFILE)
    if profile_count != 1 or profile is None:
        report.fail(
            "RC-015",
            profiles_path,
            "projection_profiles",
            REPO_OPS_PROFILE,
            f"profile must exist exactly once (found {profile_count})",
        )
    else:
        if profile.get("class") != "consumer":
            report.fail(
                "RC-015",
                profiles_path,
                f"{REPO_OPS_PROFILE}.class",
                profile.get("class"),
                "must be consumer",
            )
        sources = profile.get("sources") or {}
        required_selectors = {
            "ir_catalog": {
                '$.irs[?(@.id=="l9.repository-operations-ir/v1")]',
                '$.irs[?(@.id=="l9.target-ir/v1")]',
                '$.allowed_transitions[?(@.from=="l9.repository-operations-ir/v1")]',
            },
            "binding_catalog": {
                '$.bindings[?(@.id=="l9.binding/repository-operations-pyproject@1")]',
                '$.bindings[?(@.id=="l9.binding/repository-operations-makefile@1")]',
            },
            "technology_capabilities": {
                '$.technologies[?(@.id=="python")]',
                '$.technologies[?(@.id=="toml")]',
                '$.technologies[?(@.id=="makefile")]',
            },
        }
        all_selectors: list[str] = []
        for source_name, required in required_selectors.items():
            block = sources.get(source_name)
            selectors = block.get("selectors") if isinstance(block, dict) else None
            selector_set = set(map(str, selectors or []))
            all_selectors.extend(map(str, selectors or []))
            for selector in required:
                if selector not in selector_set:
                    report.fail(
                        "RC-015",
                        profiles_path,
                        f"{REPO_OPS_PROFILE}.sources.{source_name}.selectors",
                        selector,
                        "required selector missing",
                    )
        if any(
            'id=="node"' in selector or "package.json" in selector
            for selector in all_selectors
        ):
            report.fail(
                "RC-015",
                profiles_path,
                f"{REPO_OPS_PROFILE}.sources",
                all_selectors,
                "Node/package.json semantics are outside repository-operations profile v1",
            )
        forbidden = set(profile.get("forbidden") or [])
        missing_forbidden = sorted(REPO_OPS_FORBIDDEN - forbidden)
        if missing_forbidden:
            report.fail(
                "RC-015",
                profiles_path,
                f"{REPO_OPS_PROFILE}.forbidden",
                missing_forbidden,
                "required forbidden semantics missing",
            )

    capabilities = (docs.get(capabilities_path) or {}).get("capabilities")
    if capabilities != []:
        report.fail(
            "RC-015",
            capabilities_path,
            "capabilities",
            capabilities,
            "this slice must not globalize repository-operation capabilities",
        )

    technology_profiles = (docs.get(technology_profiles_path) or {}).get("profiles")
    if technology_profiles != []:
        report.fail(
            "RC-015",
            technology_profiles_path,
            "profiles",
            technology_profiles,
            "this slice must not add a technology profile for repository build metadata",
        )


def _check_rc015_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases = []

    case = copy.deepcopy(docs)
    binding, _ = _unique_entry(
        case["semantics/binding_catalog.yaml"]["bindings"],
        "id",
        REPO_OPS_PYPROJECT_BINDING,
    )
    binding["target"]["technology"] = "unregistered-toml"
    cases.append(("unregistered pyproject technology", case))

    case = copy.deepcopy(docs)
    binding, _ = _unique_entry(
        case["semantics/binding_catalog.yaml"]["bindings"],
        "id",
        REPO_OPS_MAKEFILE_BINDING,
    )
    binding["source_ir"] = "missing_repository_operations_ir"
    cases.append(("Makefile binding missing IR", case))

    case = copy.deepcopy(docs)
    binding, _ = _unique_entry(
        case["semantics/binding_catalog.yaml"]["bindings"],
        "id",
        REPO_OPS_MAKEFILE_BINDING,
    )
    binding["maps"]["publish"] = "publish"
    cases.append(("Makefile v1 adds publish", case))

    case = copy.deepcopy(docs)
    profile, _ = _unique_entry(
        case["semantics/projection_profiles.yaml"]["projection_profiles"],
        "id",
        REPO_OPS_PROFILE,
    )
    profile["sources"]["ir_catalog"]["selectors"] = [
        selector
        for selector in profile["sources"]["ir_catalog"]["selectors"]
        if REPO_OPS_IR_ID not in str(selector)
    ]
    cases.append(("profile omits repository operations IR", case))

    case = copy.deepcopy(docs)
    profile, _ = _unique_entry(
        case["semantics/projection_profiles.yaml"]["projection_profiles"],
        "id",
        REPO_OPS_PROFILE,
    )
    profile["sources"]["technology_capabilities"]["selectors"].append(
        '$.technologies[?(@.id=="node")]'
    )
    cases.append(("profile adds Node/package.json concern", case))

    case = copy.deepcopy(docs)
    case["semantics/capabilities.yaml"]["capabilities"].append(
        {"id": "l9.capability/repository-build"}
    )
    cases.append(("slice globalizes repository operation capability", case))

    case = copy.deepcopy(docs)
    case["semantics/technology_profiles.yaml"]["profiles"].append(
        {"id": "repo-build", "language": "python", "transport": "none"}
    )
    cases.append(("slice adds transport-bearing repository technology profile", case))

    for label, candidate in cases:
        candidate_report = Report()
        _evaluate_rc015(candidate, candidate_report)
        if not candidate_report.failures:
            report.fail(
                "RC-015",
                VALIDATOR_PATH,
                "negative_case",
                label,
                "negative case did not fail closed",
            )
    if not any(
        f.startswith("FAIL RC-015 scripts/validate-semantics.py negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-015-NEG",
            f"{len(cases)} repository-operations negative cases fail closed",
        )


def check_rc015(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc015(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-015",
            "repository operations IR, Python pyproject binding, Makefile v1 binding, target technologies, and consumer projection are structurally closed",
        )
        _check_rc015_negative_cases(docs, report)


STRATEGY_MODEL_PATH = "semantics/strategic_cognition_model.yaml"
STRATEGY_MODEL_ID = "l9.strategic-cognition-model/global@1"
STRATEGY_SOURCE_ID = "l9.source/strategic-cognition-model@1"
STRATEGY_SCOPE = "l9_global_strategic_cognition_semantics"
STRATEGY_INVARIANT_ID = "L9-STRATEGY-001"
STRATEGY_INVARIANT_STATEMENT = (
    "Plan Keeper owns the Strategic Plan. Strategic Plan Metacognitive Reasoner owns analysis of the reasoning "
    "processes that produce the Strategic Plan. The latter may teach the former but may never modify, supersede, "
    "or become strategic authority."
)
STRATEGY_OWNER = "Quantum-L9/.github"
PLAN_KEEPER = "plan_keeper"
METACOGNITIVE_REASONER = "strategic_plan_metacognitive_reasoner"
STRATEGY_TERMS = (
    "strategy",
    "strategic_cognition",
    "strategic_plan",
    "strategic_intent",
    PLAN_KEEPER,
    METACOGNITIVE_REASONER,
    "current_meta_view",
)
STRATEGY_AUTHORITY_SOURCE = "strategic_authority"
STRATEGY_RESOLUTION_REF = "authority_model.yaml#strategic_cognition_authority"
STRATEGY_COMPILER_BOUNDARY_REF = "vocabulary.yaml#stage_rules.reasoning_plane_rule"
METACOGNITION_DENIED = {
    "strategic_plan_mutation",
    "strategic_plan_supersession",
    "strategic_authority",
}
# The Plan Keeper's admitted permissions, exactly. An allowlist, not a
# blocklist: any other grant is authority self-expansion and fails closed.
# v3.19.0 (ADR-018) admits emission of the planning episode and the revision
# candidate; RC-026 requires both and keeps them zero-authority.
PLAN_KEEPER_MAY = {
    "revise_strategic_plan_within_granted_strategic_authority",
    "consume_planning_cognition_lessons",
    "emit_strategic_planning_episode",
    "emit_strategic_plan_revision_candidate",
}
PLAN_KEEPER_MAY_NOT = {
    "acquire_truth_source_ownership_by_consuming_projections",
    "derive_authority_from_reasoning_capability",
    "become_execution_or_implementation_authority_by_implication",
    "revise_strategic_plan_beyond_granted_strategic_authority",
}
METACOGNITION_MAY_NOT = {
    "modify_strategic_plan",
    "supersede_plan_keeper",
    "become_strategic_authority",
    "grant_itself_strategic_authority",
    "convert_metacognitive_conclusions_into_strategic_decisions",
}
# The Reasoner's admitted permissions, exactly. An allowlist, not a blocklist:
# any other grant (edit, approve, grant, ...) fails closed.
# v3.19.0 (ADR-018) admits emission of the advisory metacognitive analysis.
METACOGNITION_MAY = {
    "analyze_plan_keeper_reasoning_episodes",
    "compare_planning_reasoning_expectations_outcomes_and_revisions",
    "identify_recurring_planning_reasoning_strengths_and_failure_patterns",
    "emit_planning_cognition_lessons_for_plan_keeper",
    "emit_strategic_plan_metacognitive_analysis",
}
# Model sections admitted by v3.8.0, plus the reasoning_artifacts anchors
# admitted by v3.19.0 (ADR-018). Anything else (plan graph, runtime, prompts,
# actor bindings, capabilities, artifact classes) is out of scope.
STRATEGY_MODEL_KEYS = {
    "schema",
    "artifact_id",
    "canonical",
    "authority",
    "canonical_source",
    "governed_by",
    "purpose",
    "plane",
    "global_rules",
    "concepts",
    "reasoning_artifacts",
    "roles",
    "authority_separation",
}


STRATEGY_AUTHORITY_PATH = "semantics/authority_model.yaml"


def _rc016_ledger(docs: dict[str, dict], report: Report) -> dict:
    model_path = STRATEGY_MODEL_PATH
    holders = [
        path
        for path, doc in docs.items()
        if doc.get("artifact_id") == STRATEGY_MODEL_ID
    ]
    if holders != [model_path]:
        report.fail(
            "RC-016",
            model_path,
            "artifact_id",
            holders,
            f"{STRATEGY_MODEL_ID} must be declared exactly once, by {model_path}",
        )
    model = docs.get(model_path) or {}
    authority = model.get("authority") or {}
    if model.get("canonical") is not True:
        report.fail(
            "RC-016",
            model_path,
            "canonical",
            model.get("canonical"),
            "Strategic Cognition ledger must be canonical",
        )
    if authority.get("owner") != STRATEGY_OWNER:
        report.fail(
            "RC-016",
            model_path,
            AUTHORITY_OWNER_FIELD,
            authority.get("owner"),
            f"Strategic Cognition semantics are owned by {STRATEGY_OWNER}",
        )
    if authority.get("scope") != STRATEGY_SCOPE:
        report.fail(
            "RC-016",
            model_path,
            "authority.scope",
            authority.get("scope"),
            f"must be {STRATEGY_SCOPE!r}",
        )
    if authority.get("authority_class") != "canonical":
        report.fail(
            "RC-016",
            model_path,
            "authority.authority_class",
            authority.get("authority_class"),
            "must be canonical",
        )
    extra_keys = sorted(set(model) - STRATEGY_MODEL_KEYS)
    if extra_keys:
        report.fail(
            "RC-016",
            model_path,
            "keys",
            extra_keys,
            "model declares sections outside the admitted Strategic Cognition semantics",
        )
    return model


def _rc016_registration(docs: dict[str, dict], report: Report) -> None:
    model_path = STRATEGY_MODEL_PATH
    registry_path = "semantics/canonical_sources.yaml"
    manifest_path = "semantics/generic_compiler_manifest.yaml"
    sources = (docs.get(registry_path) or {}).get("sources") or []
    registered = [
        s for s in sources if isinstance(s, dict) and s.get("path") == model_path
    ]
    if len(registered) != 1:
        report.fail(
            "RC-016",
            registry_path,
            "sources",
            model_path,
            f"ledger must be registered exactly once (found {len(registered)})",
        )
    elif (
        registered[0].get("id") != STRATEGY_SOURCE_ID
        or registered[0].get("canonical") is not True
    ):
        report.fail(
            "RC-016",
            registry_path,
            "sources.id",
            registered[0].get("id"),
            f"registration must be canonical {STRATEGY_SOURCE_ID}",
        )

    manifest = docs.get(manifest_path) or {}
    requires = manifest.get("requires") or {}
    catalog_name = model_path.removeprefix("semantics/")
    classes = [
        cls
        for cls, names in requires.items()
        if isinstance(names, list) and catalog_name in names
    ]
    if classes != ["semantic_catalogs"]:
        report.fail(
            "RC-016",
            manifest_path,
            "requires",
            classes,
            "ledger must be classified exactly once, as a semantic catalog",
        )
    if "strategic_cognition" not in (manifest.get("does_not_own") or []):
        report.fail(
            "RC-016",
            manifest_path,
            "does_not_own",
            manifest.get("does_not_own"),
            "Semantic Compiler must not own Strategic Cognition",
        )
    if any("strateg" in str(cap) for cap in manifest.get("capabilities") or []):
        report.fail(
            "RC-016",
            manifest_path,
            "capabilities",
            manifest.get("capabilities"),
            "Semantic Compiler must not gain a strategic capability",
        )


def _rc016_invariant(docs: dict[str, dict], report: Report) -> None:
    invariants_path = "semantics/invariants.yaml"
    invariants = (docs.get(invariants_path) or {}).get("invariants") or []
    invariant, count = _unique_entry(invariants, "id", STRATEGY_INVARIANT_ID)
    family = [
        i.get("id")
        for i in invariants
        if isinstance(i, dict) and str(i.get("id", "")).startswith("L9-STRATEGY-")
    ]
    mentions = [
        i.get("id")
        for i in invariants
        if isinstance(i, dict) and "Plan Keeper" in str(i.get("statement", ""))
    ]
    if count != 1 or invariant is None:
        report.fail(
            "RC-016",
            invariants_path,
            "invariants",
            STRATEGY_INVARIANT_ID,
            f"Strategic Cognition invariant must exist exactly once (found {count})",
        )
    else:
        if (
            " ".join(str(invariant.get("statement", "")).split())
            != STRATEGY_INVARIANT_STATEMENT
        ):
            report.fail(
                "RC-016",
                invariants_path,
                f"{STRATEGY_INVARIANT_ID}.statement",
                invariant.get("statement"),
                "statement must preserve the admitted authority separation exactly",
            )
        if (
            invariant.get("scope") != "global"
            or invariant.get("owner") != STRATEGY_OWNER
        ):
            report.fail(
                "RC-016",
                invariants_path,
                f"{STRATEGY_INVARIANT_ID}.scope",
                invariant.get("scope"),
                "must be a global invariant owned by the global authority",
            )
    if family != [STRATEGY_INVARIANT_ID] or mentions != [STRATEGY_INVARIANT_ID]:
        report.fail(
            "RC-016",
            invariants_path,
            "invariants",
            sorted(set(family + mentions)),
            "Strategic Cognition law must be exactly one constitutional invariant",
        )


def _rc016_plan_keeper(model: dict, report: Report) -> dict:
    model_path = STRATEGY_MODEL_PATH
    concepts = model.get("concepts") or {}
    keeper = (model.get("roles") or {}).get(PLAN_KEEPER) or {}
    if (concepts.get("strategic_plan") or {}).get("owner_role") != PLAN_KEEPER:
        report.fail(
            "RC-016",
            model_path,
            "concepts.strategic_plan.owner_role",
            (concepts.get("strategic_plan") or {}).get("owner_role"),
            "Plan Keeper must own the Strategic Plan",
        )
    if keeper.get("owns") != ["strategic_plan"]:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{PLAN_KEEPER}.owns",
            keeper.get("owns"),
            "Plan Keeper owns the Strategic Plan and nothing else; consuming projections transfers no truth-source ownership",
        )
    if "underlying_truth_sources" not in (keeper.get("does_not_own") or []):
        report.fail(
            "RC-016",
            model_path,
            f"roles.{PLAN_KEEPER}.does_not_own",
            keeper.get("does_not_own"),
            "Plan Keeper must not own underlying truth sources",
        )
    if keeper.get("authority_source") != STRATEGY_AUTHORITY_SOURCE:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{PLAN_KEEPER}.authority_source",
            keeper.get("authority_source"),
            "Plan Keeper authority must come only from explicitly granted strategic authority",
        )
    granted = [str(item) for item in keeper.get("may") or []]
    if sorted(granted) != sorted(PLAN_KEEPER_MAY):
        report.fail(
            "RC-016",
            model_path,
            f"roles.{PLAN_KEEPER}.may",
            keeper.get("may"),
            "Plan Keeper may hold exactly its admitted permissions; any other grant is authority self-expansion and fails closed",
        )
    missing_keeper_denials = sorted(
        PLAN_KEEPER_MAY_NOT - set(keeper.get("may_not") or [])
    )
    if missing_keeper_denials:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{PLAN_KEEPER}.may_not",
            missing_keeper_denials,
            "required Plan Keeper prohibitions missing",
        )
    return keeper


def _rc016_reasoner(model: dict, report: Report) -> None:
    model_path = STRATEGY_MODEL_PATH
    reasoner = (model.get("roles") or {}).get(METACOGNITIVE_REASONER) or {}
    if reasoner.get("owns") != ["strategic_plan_reasoning_analysis"]:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.owns",
            reasoner.get("owns"),
            "Reasoner owns only analysis of Strategic Plan reasoning",
        )
    if (
        reasoner.get("subject")
        != "reasoning_processes_that_produce_and_revise_the_strategic_plan"
        or reasoner.get("universal_metacognitive_authority") is not False
    ):
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.subject",
            reasoner.get("subject"),
            "Reasoner subject is Strategic Plan reasoning only, never universal metacognition",
        )
    missing_denials = sorted(METACOGNITION_MAY_NOT - set(reasoner.get("may_not") or []))
    if missing_denials:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.may_not",
            missing_denials,
            "required metacognition prohibitions missing",
        )
    granted = [str(item) for item in reasoner.get("may") or []]
    if sorted(granted) != sorted(METACOGNITION_MAY):
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.may",
            reasoner.get("may"),
            "Reasoner may hold exactly its admitted analysis permissions; any other grant, including Strategic Plan mutation or strategic authority, fails closed",
        )
    if reasoner.get("strategic_authority") is not False:
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.strategic_authority",
            reasoner.get("strategic_authority"),
            "Reasoner must never be strategic authority",
        )
    if (
        reasoner.get("output_authority") != "advisory"
        or reasoner.get("output_consumer") != PLAN_KEEPER
    ):
        report.fail(
            "RC-016",
            model_path,
            f"roles.{METACOGNITIVE_REASONER}.output_authority",
            reasoner.get("output_authority"),
            "Reasoner output is advisory to the Plan Keeper",
        )


def _rc016_roles_not_actors(model: dict, docs: dict[str, dict], report: Report) -> None:
    roles = model.get("roles") or {}
    for role_id in (PLAN_KEEPER, METACOGNITIVE_REASONER):
        role = roles.get(role_id) or {}
        if (
            role.get("role_kind") != "semantic_role"
            or role.get("actor_identity_binding") != "none"
        ):
            report.fail(
                "RC-016",
                STRATEGY_MODEL_PATH,
                f"roles.{role_id}.actor_identity_binding",
                role.get("actor_identity_binding"),
                "strategic roles are semantic roles, not ActorIdentities",
            )
    actors = (docs.get(ACTOR_REGISTRY_PATH) or {}).get("actors") or []
    actor_ids = {str(a.get("id")) for a in actors if isinstance(a, dict)}
    bound = sorted(
        actor_ids
        & {
            PLAN_KEEPER,
            METACOGNITIVE_REASONER,
            "plan-keeper",
            "strategic-plan-metacognitive-reasoner",
        }
    )
    if bound:
        report.fail(
            "RC-016",
            ACTOR_REGISTRY_PATH,
            "actors",
            bound,
            "strategic roles must not be registered as actors",
        )


def _rc016_model_separation(model: dict, report: Report) -> None:
    separation = model.get("authority_separation") or {}
    relation = separation.get("teaching_relation") or {}
    expected = (
        (separation.get("invariant_ref"), STRATEGY_INVARIANT_ID),
        (separation.get("resolution_ref"), STRATEGY_RESOLUTION_REF),
        (separation.get("strategic_plan_owner"), PLAN_KEEPER),
        (
            separation.get("strategic_plan_reasoning_analysis_owner"),
            METACOGNITIVE_REASONER,
        ),
        (relation.get("from"), METACOGNITIVE_REASONER),
        (relation.get("to"), PLAN_KEEPER),
        (relation.get("authority_effect"), "none"),
    )
    if any(actual != wanted for actual, wanted in expected):
        report.fail(
            "RC-016",
            STRATEGY_MODEL_PATH,
            "authority_separation",
            separation,
            "Plan Keeper / metacognition separation must be declared with an authority-free teaching relation",
        )


def _rc016_authority_resolution(
    docs: dict[str, dict], keeper: dict, report: Report
) -> None:
    authority_path = STRATEGY_AUTHORITY_PATH
    resolution = (docs.get(authority_path) or {}).get(
        "strategic_cognition_authority"
    ) or {}
    if (
        resolution.get("strategic_plan_owner") != PLAN_KEEPER
        or resolution.get("global_semantics_owner") != STRATEGY_OWNER
    ):
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.strategic_plan_owner",
            resolution.get("strategic_plan_owner"),
            "authority model must resolve the Strategic Plan to the Plan Keeper",
        )
    linked = (
        resolution.get("detailed_model")
        == STRATEGY_MODEL_PATH.removeprefix("semantics/")
        and resolution.get("invariant_ref") == STRATEGY_INVARIANT_ID
        and resolution.get("strategic_plan_authority_source")
        == keeper.get("authority_source")
    )
    if not linked:
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.detailed_model",
            resolution.get("detailed_model"),
            "authority resolution must reference the model and invariant and agree with the Plan Keeper authority source",
        )
    if (
        resolution.get("strategic_plan_reasoning_analysis_owner")
        != METACOGNITIVE_REASONER
    ):
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.strategic_plan_reasoning_analysis_owner",
            resolution.get("strategic_plan_reasoning_analysis_owner"),
            "authority model must resolve Strategic Plan reasoning analysis to the Reasoner",
        )
    missing_denied = sorted(
        METACOGNITION_DENIED - set(resolution.get("metacognition_denied") or [])
    )
    if missing_denied:
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.metacognition_denied",
            missing_denied,
            "metacognition must be denied Strategic Plan mutation, supersession, and strategic authority",
        )
    if resolution.get("roles_are_actor_identities") is not False:
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.roles_are_actor_identities",
            resolution.get("roles_are_actor_identities"),
            "strategic roles must not be ActorIdentities",
        )
    if "semantic_compiler_does_not_own_strategic_cognition" not in (
        resolution.get("rules") or []
    ):
        report.fail(
            "RC-016",
            authority_path,
            "strategic_cognition_authority.rules",
            resolution.get("rules"),
            "Semantic Compiler exclusion rule missing",
        )


def _rc016_meta_view_authority(model: dict, report: Report) -> None:
    model_path = STRATEGY_MODEL_PATH
    view = (model.get("concepts") or {}).get("current_meta_view") or {}
    properties = view.get("properties") or {}
    if (
        view.get("authority_class") != "derived"
        or view.get("authoritative") is not False
        or view.get("canonical_source") is not False
    ):
        report.fail(
            "RC-016",
            model_path,
            "concepts.current_meta_view.authority_class",
            view.get("authority_class"),
            "Current Meta View is derived and never canonical authority",
        )
    if (
        properties.get("may_reinterpret_source_truth") is not False
        or properties.get("may_create_authority") is not False
    ):
        report.fail(
            "RC-016",
            model_path,
            "concepts.current_meta_view.properties",
            properties,
            "Current Meta View must not reinterpret source truth or create authority",
        )
    for flag in (
        "derived",
        "disposable",
        "provenance_preserving",
        "invalidated_when_source_truth_changes",
    ):
        if properties.get(flag) is not True:
            report.fail(
                "RC-016",
                model_path,
                f"concepts.current_meta_view.properties.{flag}",
                properties.get(flag),
                "required Current Meta View property missing",
            )


def _rc016_meta_view_reuse(model: dict, docs: dict[str, dict], report: Report) -> None:
    model_path = STRATEGY_MODEL_PATH
    artifacts_path = "semantics/artifact_model.yaml"
    view = (model.get("concepts") or {}).get("current_meta_view") or {}
    artifact_classes = (docs.get(artifacts_path) or {}).get("artifacts") or {}
    for field, class_name in (
        ("artifact_class_ref", "composed_projection"),
        ("component_artifact_class_ref", "projection_artifact"),
    ):
        reused = (
            view.get(field) == class_name
            and (artifact_classes.get(class_name) or {}).get("authority_class")
            == "derived"
        )
        if not reused:
            report.fail(
                "RC-016",
                model_path,
                f"concepts.current_meta_view.{field}",
                view.get(field),
                f"Current Meta View must reuse the existing derived {class_name} class",
            )
    schema_ids = {doc.get("artifact_id") for doc in docs.values()}
    if (
        view.get("schema_ref") != "l9.schema/composed-projection@1"
        or view.get("schema_ref") not in schema_ids
    ):
        report.fail(
            "RC-016",
            model_path,
            "concepts.current_meta_view.schema_ref",
            view.get("schema_ref"),
            "Current Meta View must reuse the composed-projection schema",
        )
    if "current_meta_view" in artifact_classes:
        report.fail(
            "RC-016",
            artifacts_path,
            "artifacts",
            "current_meta_view",
            "Current Meta View must not be a new artifact class",
        )


def _rc016_plane_and_terms(model: dict, docs: dict[str, dict], report: Report) -> None:
    plane = model.get("plane") or {}
    expected_plane = (
        plane.get("conceptual_plane") == "reasoning_plane"
        and plane.get("semantic_compiler_owner") is False
        and plane.get("runtime_owned_here") is False
        and plane.get("compiler_boundary_ref") == STRATEGY_COMPILER_BOUNDARY_REF
    )
    if not expected_plane:
        report.fail(
            "RC-016",
            STRATEGY_MODEL_PATH,
            "plane",
            plane,
            "Strategic Cognition belongs to the Reasoning Plane, is not compiler-owned, and owns no runtime",
        )
    vocabulary = docs.get(VOCABULARY_PATH) or {}
    reasoning_rule = (vocabulary.get("stage_rules") or {}).get(
        "reasoning_plane_rule"
    ) or {}
    if reasoning_rule.get(
        "current_dependency_allowed"
    ) is not False or "MUST remain independent" not in str(
        reasoning_rule.get("rule", "")
    ):
        report.fail(
            "RC-016",
            VOCABULARY_PATH,
            "stage_rules.reasoning_plane_rule",
            reasoning_rule,
            "Semantic Compiler must remain independent of the Reasoning Plane",
        )
    terms = vocabulary.get("terms") or {}
    model_name = STRATEGY_MODEL_PATH.removeprefix("semantics/")
    for term in STRATEGY_TERMS:
        if (terms.get(term) or {}).get("detailed_model") != model_name:
            report.fail(
                "RC-016",
                VOCABULARY_PATH,
                f"terms.{term}",
                terms.get(term),
                "Strategic Cognition term must exist and defer to the Strategic Cognition model",
            )


def _evaluate_rc016(docs: dict[str, dict], report: Report) -> None:
    model = _rc016_ledger(docs, report)
    _rc016_registration(docs, report)
    _rc016_invariant(docs, report)
    keeper = _rc016_plan_keeper(model, report)
    _rc016_reasoner(model, report)
    _rc016_roles_not_actors(model, docs, report)
    _rc016_model_separation(model, report)
    _rc016_authority_resolution(docs, keeper, report)
    _rc016_meta_view_authority(model, report)
    _rc016_meta_view_reuse(model, docs, report)
    _rc016_plane_and_terms(model, docs, report)


def _check_rc016_negative_cases(docs: dict[str, dict], report: Report) -> None:
    model = STRATEGY_MODEL_PATH
    authority = "semantics/authority_model.yaml"
    reasoner = f"roles.{METACOGNITIVE_REASONER}"
    cases = []

    case = copy.deepcopy(docs)
    case[model]["roles"][METACOGNITIVE_REASONER]["may"].append("edit_strategic_plan")
    cases.append(
        ("Reasoner gains Strategic Plan mutation", case, model, f"{reasoner}.may")
    )

    case = copy.deepcopy(docs)
    case[model]["roles"][METACOGNITIVE_REASONER]["strategic_authority"] = True
    cases.append(
        (
            "Reasoner becomes strategic authority",
            case,
            model,
            f"{reasoner}.strategic_authority",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["concepts"]["current_meta_view"]["authority_class"] = "canonical"
    cases.append(
        (
            "Current Meta View promoted to canonical authority",
            case,
            model,
            "concepts.current_meta_view.authority_class",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["concepts"]["current_meta_view"]["properties"][
        "may_reinterpret_source_truth"
    ] = True
    cases.append(
        (
            "Current Meta View may reinterpret source truth",
            case,
            model,
            "concepts.current_meta_view.properties",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["roles"][PLAN_KEEPER]["owns"].append("underlying_truth_sources")
    cases.append(
        (
            "Plan Keeper owns truth sources by consuming projections",
            case,
            model,
            f"roles.{PLAN_KEEPER}.owns",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["roles"][PLAN_KEEPER]["may"].append(
        "revise_strategic_plan_without_authority"
    )
    cases.append(
        (
            "Plan Keeper gains an unadmitted permission",
            case,
            model,
            f"roles.{PLAN_KEEPER}.may",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["roles"][PLAN_KEEPER]["may_not"].remove(
        "revise_strategic_plan_beyond_granted_strategic_authority"
    )
    cases.append(
        (
            "Plan Keeper beyond-scope prohibition removed",
            case,
            model,
            f"roles.{PLAN_KEEPER}.may_not",
        )
    )

    case = copy.deepcopy(docs)
    case[model]["authority"]["owner"] = "l9-semantic-compiler"
    cases.append(
        (
            "Strategic Cognition owned by Semantic Compiler",
            case,
            model,
            AUTHORITY_OWNER_FIELD,
        )
    )

    case = copy.deepcopy(docs)
    del case[authority]["strategic_cognition_authority"]["metacognition_denied"]
    cases.append(
        (
            "Plan Keeper / metacognition separation removed",
            case,
            authority,
            "strategic_cognition_authority.metacognition_denied",
        )
    )

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc016(candidate, candidate_report)
        prefix = f"FAIL RC-016 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-016",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith("FAIL RC-016 scripts/validate-semantics.py negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-016-NEG",
            f"{len(cases)} Strategic Cognition negative cases fail closed for their intended reason",
        )


def check_rc016(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc016(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-016",
            "Strategic Cognition ledger, invariant, Plan Keeper / Strategic Plan Metacognitive Reasoner authority separation, Current Meta View projection reuse, and Reasoning Plane boundary are structurally closed",
        )
        _check_rc016_negative_cases(docs, report)


# RC-017 validation-completeness closure. The validation contract must make
# incomplete applicable validation coverage incapable of resolving to
# ``satisfied``, and the Cursor-Governance operating-plane projection must
# carry the operative contract semantics (not only headings and outcomes)
# together with the global invariants those semantics cite. No new contract,
# invariant, profile, or result taxonomy is admitted here; existing law
# (L9-ASSURANCE-001, L9-UNKNOWN-001, L9-VALIDATION-001, L9-CORRECTNESS-001,
# L9-EVIDENCE-001) is operationalized through the existing contract.
CONTRACTS_PATH = "semantics/contracts.yaml"
PROFILES_PATH = "semantics/projection_profiles.yaml"
INVARIANTS_PATH = "semantics/invariants.yaml"
VALIDATION_CONTRACT_ID = "l9.contract/validation-and-correctness@1"
VALIDATION_CONTRACT_OWNER = "Quantum-L9/.github"
# The uniform contract shape of contracts.yaml. A field outside it on the
# validation contract is a result taxonomy or sub-contract smuggled in.
CONTRACT_SHAPE = {
    "id",
    "purpose",
    "scope",
    "owner",
    "source_invariants",
    "applies_to",
    "requires",
    "guarantees",
    "forbidden",
    "outcomes",
}
VALIDATION_SOURCE_INVARIANTS = {
    "L9-VALIDATION-001",
    "L9-CORRECTNESS-001",
    "L9-EVIDENCE-001",
    "L9-UNKNOWN-001",
    "L9-ASSURANCE-001",
}
VALIDATION_REQUIRED_GUARANTEES = {
    # completeness (this change)
    "validation_success_requires_every_applicable_required_criterion_to_be_evaluated_and_satisfied",
    "unavailable_unreadable_unexecuted_or_unresolved_required_criteria_preclude_success",
    "validation_coverage_is_explicit_and_evidence_bound",
    # existing unresolved-stays-unresolved law the completeness obligations rest on
    "unresolved_validation_semantics_remain_unresolved",
}
VALIDATION_REQUIRED_FORBIDDEN = {
    # completeness (this change)
    "silent_skip_of_applicable_required_validation",
    "default_success_on_missing_unreadable_unexecuted_or_unresolved_required_validation",
    "partial_validation_coverage_reported_as_complete",
    # existing coercion prohibition the completeness obligations rest on
    "unknown_to_success_coercion",
}
# The outcome algebra, exactly. Keys are the existing three; ``satisfied`` is
# bound to complete evaluation of every applicable required criterion, and
# incomplete coverage lands in ``unresolved``. Any other mapping fails closed.
VALIDATION_OUTCOMES = {
    "satisfied": "every_applicable_required_criterion_was_evaluated_and_evidence_supports_the_candidate_against_each",
    "rejected": "evidence_refutes_the_candidate_against_declared_criteria",
    "unresolved": "validation_cannot_resolve_the_candidate_against_every_applicable_required_criterion",
}
VALIDATION_SUCCESS_OUTCOME = "satisfied"
CG_PROFILE_ID = "l9.projection/cursor-governance-operating-plane@1"
CG_CONSUMER = "Cursor-Governance"
CG_CONTRACT_SELECTORS = {
    "$.contracts[*].id",
    "$.contracts[*].purpose",
    "$.contracts[*].scope",
    "$.contracts[*].source_invariants",
    "$.contracts[*].requires",
    "$.contracts[*].guarantees",
    "$.contracts[*].forbidden",
    "$.contracts[*].outcomes",
}
GLOBAL_INVARIANTS_SELECTOR = '$.invariants[?(@.scope=="global")]'


def _rc017_contract(docs: dict[str, dict], report: Report) -> dict | None:
    catalog = docs.get(CONTRACTS_PATH) or {}
    contracts = catalog.get("contracts")
    contract, count = _unique_entry(contracts, "id", VALIDATION_CONTRACT_ID)
    if count != 1 or contract is None:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            "contracts",
            VALIDATION_CONTRACT_ID,
            f"validation contract must exist exactly once (found {count})",
        )
        return None
    label = f"contracts[{VALIDATION_CONTRACT_ID}]"
    if contract.get("owner") != VALIDATION_CONTRACT_OWNER:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.owner",
            contract.get("owner"),
            f"validation law is owned by {VALIDATION_CONTRACT_OWNER}",
        )
    if contract.get("scope") != "global":
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.scope",
            contract.get("scope"),
            "validation contract must be global",
        )
    extra_keys = sorted(set(contract) - CONTRACT_SHAPE)
    if extra_keys:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.keys",
            extra_keys,
            "validation contract declares fields outside the uniform contract shape; "
            "no result taxonomy or sub-contract is admitted here",
        )
    # No result taxonomy is defined by the contract catalog.
    outcome_semantics = catalog.get("outcome_semantics") or {}
    if (
        outcome_semantics.get("scope") != "contract_local"
        or outcome_semantics.get("global_error_taxonomy_defined_here") is not False
    ):
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            "outcome_semantics",
            outcome_semantics,
            "contract outcomes stay contract-local; the catalog must not define a result taxonomy",
        )
    return contract


def _rc017_source_invariants(
    contract: dict, docs: dict[str, dict], report: Report
) -> None:
    label = f"contracts[{VALIDATION_CONTRACT_ID}]"
    # A non-list value is RC-027's to report; read it as empty so the run
    # completes and the required invariants surface here as missing.
    declared = [str(item) for item in _list(contract.get("source_invariants"))]
    missing = sorted(VALIDATION_SOURCE_INVARIANTS - set(declared))
    if missing:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.source_invariants",
            missing,
            "validation contract must rest on the existing validation and assurance invariants",
        )
    duplicates = sorted({item for item in declared if declared.count(item) > 1})
    if duplicates:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.source_invariants",
            duplicates,
            "source invariant declared more than once",
        )
    invariants = (docs.get(INVARIANTS_PATH) or {}).get("invariants") or []
    for invariant_id in sorted(VALIDATION_SOURCE_INVARIANTS):
        invariant, count = _unique_entry(invariants, "id", invariant_id)
        if count != 1 or invariant is None:
            report.fail(
                "RC-017",
                INVARIANTS_PATH,
                "invariants",
                invariant_id,
                f"source invariant must exist exactly once (found {count})",
            )
        elif (
            invariant.get("scope") != "global"
            or invariant.get("owner") != VALIDATION_CONTRACT_OWNER
        ):
            report.fail(
                "RC-017",
                INVARIANTS_PATH,
                f"invariants[{invariant_id}].scope",
                invariant.get("scope"),
                "source invariant must be a global invariant owned by the global authority",
            )


def _rc017_obligations(contract: dict, report: Report) -> None:
    label = f"contracts[{VALIDATION_CONTRACT_ID}]"
    for field, required in (
        ("guarantees", VALIDATION_REQUIRED_GUARANTEES),
        ("forbidden", VALIDATION_REQUIRED_FORBIDDEN),
    ):
        values = contract.get(field)
        if not isinstance(values, list) or not all(
            isinstance(v, str) and v.strip() for v in values
        ):
            report.fail(
                "RC-017",
                CONTRACTS_PATH,
                f"{label}.{field}",
                values,
                "must be a list of non-empty strings",
            )
            continue
        missing = sorted(required - set(values))
        if missing:
            report.fail(
                "RC-017",
                CONTRACTS_PATH,
                f"{label}.{field}",
                missing,
                f"required validation-completeness {field} missing",
            )
    requires = contract.get("requires")
    if not isinstance(requires, list) or not requires:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.requires",
            requires,
            "validation contract must declare its requires",
        )


def _rc017_outcomes(contract: dict, report: Report) -> None:
    label = f"contracts[{VALIDATION_CONTRACT_ID}]"
    outcomes = contract.get("outcomes")
    if not isinstance(outcomes, dict):
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.outcomes",
            outcomes,
            "outcome algebra missing",
        )
        return
    if set(outcomes) != set(VALIDATION_OUTCOMES):
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.outcomes",
            sorted(map(str, outcomes)),
            f"outcome keys must be exactly {sorted(VALIDATION_OUTCOMES)}; no new result taxonomy",
        )
        return
    values = [str(v) for v in outcomes.values()]
    if len(set(values)) != len(values):
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.outcomes",
            outcomes,
            "satisfied, rejected, and unresolved must remain distinct outcomes",
        )
        return
    success = outcomes.get(VALIDATION_SUCCESS_OUTCOME)
    for key in ("rejected", "unresolved"):
        if outcomes.get(key) == success:
            report.fail(
                "RC-017",
                CONTRACTS_PATH,
                f"{label}.outcomes",
                outcomes,
                f"{key} must not resolve to the success outcome",
            )
    if outcomes != VALIDATION_OUTCOMES:
        report.fail(
            "RC-017",
            CONTRACTS_PATH,
            f"{label}.outcomes",
            outcomes,
            "outcome algebra must bind satisfied to complete evaluation of every applicable "
            f"required criterion and route incomplete coverage to unresolved: {VALIDATION_OUTCOMES}",
        )


def _rc017_projection(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(PROFILES_PATH) or {}
    profiles = catalog.get("projection_profiles")
    profile, count = _unique_entry(profiles, "id", CG_PROFILE_ID)
    if count != 1 or profile is None:
        report.fail(
            "RC-017",
            PROFILES_PATH,
            "projection_profiles",
            CG_PROFILE_ID,
            f"Cursor-Governance operating-plane profile must exist exactly once (found {count})",
        )
        return
    _rc017_profile_identity(profile, report)
    label = f"projection_profiles[{CG_PROFILE_ID}]"
    sources = profile.get("sources")
    if not isinstance(sources, dict):
        report.fail(
            "RC-017",
            PROFILES_PATH,
            f"{label}.sources",
            sources,
            "profile sources must be a source-local selector mapping",
        )
        return
    source_classes = catalog.get("source_classes") or {}
    for name in ("contracts", "invariants"):
        if name not in source_classes:
            report.fail(
                "RC-017",
                PROFILES_PATH,
                f"{label}.sources.{name}",
                name,
                "source does not resolve to source_classes",
            )
    _rc017_projection_selectors(label, sources, report)
    _rc017_cited_invariants(docs, report)


def _rc017_cited_invariants(docs: dict[str, dict], report: Report) -> None:
    # The profile projects every contract's source_invariants and only the
    # invariants selected by GLOBAL_INVARIANTS_SELECTOR. A citation of a
    # declared invariant outside that selection reaches the consumer as a
    # dangling reference. A citation of an undeclared invariant is RC-027's.
    # Malformed collections are RC-027's to report; skipping them here keeps
    # the validator from raising before RC-027 runs.
    scope_by_id: dict[str, object] = {}
    for invariant in _list(_mapping(docs.get(INVARIANTS_PATH)).get("invariants")):
        if isinstance(invariant, dict) and "id" in invariant:
            scope_by_id.setdefault(str(invariant["id"]), invariant.get("scope"))
    for contract in _list(_mapping(docs.get(CONTRACTS_PATH)).get("contracts")):
        if not isinstance(contract, dict):
            continue
        field = f"contracts[{contract.get('id')}].source_invariants"
        for cited in _list(contract.get("source_invariants")):
            if str(cited) in scope_by_id and scope_by_id[str(cited)] != "global":
                report.fail(
                    "RC-017",
                    CONTRACTS_PATH,
                    field,
                    cited,
                    f"cited invariant is not carried by the operating-plane selector "
                    f"{GLOBAL_INVARIANTS_SELECTOR}",
                )


def _rc017_profile_identity(profile: dict, report: Report) -> None:
    label = f"projection_profiles[{CG_PROFILE_ID}]"
    if profile.get("class") != "consumer" or profile.get("consumer") != CG_CONSUMER:
        report.fail(
            "RC-017",
            PROFILES_PATH,
            f"{label}.consumer",
            profile.get("consumer"),
            f"must be a consumer profile for {CG_CONSUMER}",
        )


def _rc017_projection_selectors(label: str, sources: dict, report: Report) -> None:
    contracts_block = sources.get("contracts")
    contract_selectors = (
        contracts_block.get("selectors") if isinstance(contracts_block, dict) else None
    )
    if not isinstance(contract_selectors, list):
        report.fail(
            "RC-017",
            PROFILES_PATH,
            f"{label}.sources.contracts.selectors",
            contract_selectors,
            "contract projection must own a selectors list",
        )
    else:
        missing = sorted(CG_CONTRACT_SELECTORS - set(map(str, contract_selectors)))
        if missing:
            report.fail(
                "RC-017",
                PROFILES_PATH,
                f"{label}.sources.contracts.selectors",
                missing,
                "operating-plane contract projection must carry the operative contract "
                "semantics, not only headings and outcomes",
            )
    invariants_block = sources.get("invariants")
    invariant_selectors = (
        invariants_block.get("selectors")
        if isinstance(invariants_block, dict)
        else None
    )
    if not isinstance(
        invariant_selectors, list
    ) or GLOBAL_INVARIANTS_SELECTOR not in set(map(str, invariant_selectors)):
        report.fail(
            "RC-017",
            PROFILES_PATH,
            f"{label}.sources.invariants.selectors",
            invariant_selectors,
            f"operating-plane projection must carry the global invariants its contracts cite "
            f"via {GLOBAL_INVARIANTS_SELECTOR}",
        )


def _evaluate_rc017(docs: dict[str, dict], report: Report) -> None:
    contract = _rc017_contract(docs, report)
    if contract is not None:
        _rc017_source_invariants(contract, docs, report)
        _rc017_obligations(contract, report)
        _rc017_outcomes(contract, report)
    _rc017_projection(docs, report)


def _check_rc017_negative_cases(docs: dict[str, dict], report: Report) -> None:
    contract_field = f"contracts[{VALIDATION_CONTRACT_ID}]"
    profile_field = f"projection_profiles[{CG_PROFILE_ID}]"
    cases = []

    def mutated_contract() -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        contract, _ = _unique_entry(
            case[CONTRACTS_PATH]["contracts"], "id", VALIDATION_CONTRACT_ID
        )
        return case, contract

    def mutated_profile() -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        profile, _ = _unique_entry(
            case[PROFILES_PATH]["projection_profiles"], "id", CG_PROFILE_ID
        )
        return case, profile

    for guarantee in (
        "validation_success_requires_every_applicable_required_criterion_to_be_evaluated_and_satisfied",
        "unavailable_unreadable_unexecuted_or_unresolved_required_criteria_preclude_success",
        "validation_coverage_is_explicit_and_evidence_bound",
        "unresolved_validation_semantics_remain_unresolved",
    ):
        case, contract = mutated_contract()
        contract["guarantees"].remove(guarantee)
        cases.append(
            (
                f"guarantee removed: {guarantee}",
                case,
                CONTRACTS_PATH,
                f"{contract_field}.guarantees",
            )
        )

    for prohibition in (
        "silent_skip_of_applicable_required_validation",
        "default_success_on_missing_unreadable_unexecuted_or_unresolved_required_validation",
        "partial_validation_coverage_reported_as_complete",
        "unknown_to_success_coercion",
    ):
        case, contract = mutated_contract()
        contract["forbidden"].remove(prohibition)
        cases.append(
            (
                f"prohibition removed: {prohibition}",
                case,
                CONTRACTS_PATH,
                f"{contract_field}.forbidden",
            )
        )

    case, contract = mutated_contract()
    contract["source_invariants"].remove("L9-ASSURANCE-001")
    cases.append(
        (
            "assurance basis removed from source_invariants",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.source_invariants",
        )
    )

    case, contract = mutated_contract()
    contract["source_invariants"] = 7
    cases.append(
        (
            "source_invariants is a scalar, not a list",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.source_invariants",
        )
    )

    case, contract = mutated_contract()
    contract["outcomes"]["unresolved"] = contract["outcomes"]["satisfied"]
    cases.append(
        (
            "unresolved validation resolves as satisfied",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.outcomes",
        )
    )

    case, contract = mutated_contract()
    contract["outcomes"]["satisfied"] = (
        "evidence_supports_the_candidate_against_declared_criteria"
    )
    cases.append(
        (
            "satisfied no longer requires every applicable required criterion",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.outcomes",
        )
    )

    case, contract = mutated_contract()
    contract["outcomes"]["partially_satisfied"] = (
        "some_required_criteria_were_evaluated"
    )
    cases.append(
        (
            "new result taxonomy key added to outcomes",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.outcomes",
        )
    )

    case, contract = mutated_contract()
    contract["result_taxonomy"] = {"pass": "any_evaluated_criterion_passed"}
    cases.append(
        (
            "parallel result taxonomy field added to the contract",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.keys",
        )
    )

    case = copy.deepcopy(docs)
    case[CONTRACTS_PATH]["outcome_semantics"]["global_error_taxonomy_defined_here"] = (
        True
    )
    cases.append(
        (
            "contract catalog defines a result taxonomy",
            case,
            CONTRACTS_PATH,
            "outcome_semantics",
        )
    )

    case, contract = mutated_contract()
    contract["owner"] = CG_CONSUMER
    cases.append(
        (
            "validation law owned by the consumer",
            case,
            CONTRACTS_PATH,
            f"{contract_field}.owner",
        )
    )

    for selector in (
        "$.contracts[*].source_invariants",
        "$.contracts[*].requires",
        "$.contracts[*].guarantees",
        "$.contracts[*].forbidden",
    ):
        case, profile = mutated_profile()
        profile["sources"]["contracts"]["selectors"].remove(selector)
        cases.append(
            (
                f"projection selector removed: {selector}",
                case,
                PROFILES_PATH,
                f"{profile_field}.sources.contracts.selectors",
            )
        )

    case, profile = mutated_profile()
    del profile["sources"]["invariants"]
    cases.append(
        (
            "governing invariants projection removed",
            case,
            PROFILES_PATH,
            f"{profile_field}.sources.invariants.selectors",
        )
    )

    case, profile = mutated_profile()
    profile["sources"]["invariants"]["selectors"] = ["$.invariants[*].id"]
    cases.append(
        (
            "invariants projected as headings without their statements",
            case,
            PROFILES_PATH,
            f"{profile_field}.sources.invariants.selectors",
        )
    )

    case = copy.deepcopy(docs)
    contract, _ = _unique_entry(
        case[CONTRACTS_PATH]["contracts"], "id", "l9.contract/projection@1"
    )
    if contract is None:
        report.fail(
            "RC-017",
            VALIDATOR_PATH,
            "negative_case",
            "contract cites an invariant outside the projected global selection",
            "l9.contract/projection@1 is absent, so the case cannot be constructed",
        )
    else:
        contract["source_invariants"] = [
            *_list(contract.get("source_invariants")),
            "INV-VALIDATION-MONOTONICITY",
        ]
        cases.append(
            (
                "contract cites an invariant outside the projected global selection",
                case,
                CONTRACTS_PATH,
                "contracts[l9.contract/projection@1].source_invariants",
            )
        )

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc017(candidate, candidate_report)
        prefix = f"FAIL RC-017 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-017",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-017 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-017-NEG",
            f"{len(cases)} validation-completeness negative cases fail closed for their intended reason",
        )


def check_rc017(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc017(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-017",
            "validation-and-correctness contract binds satisfied to complete evaluation of every applicable "
            "required criterion, routes unavailable, unreadable, unexecuted, or unresolved required criteria to "
            "unresolved, forbids silent skip, default success, and partial coverage reported as complete, and the "
            "Cursor-Governance operating-plane projection carries operative contract semantics with the global invariants, "
            "and every declared invariant a contract cites is inside that global selection",
        )
        _check_rc017_negative_cases(docs, report)


# RC-018 Strategic Plan semantic closure. The Strategic Plan model owns exactly
# four primitives, five relation meanings, and Affected Strategic Closure. It
# reuses the Strategic Plan concept, Plan Keeper ownership, objective, Strategic
# Intent, and lifecycle supersession by reference instead of redefining them,
# and it carries no representation. Every criterion is evaluated on every run:
# an absent section is a failure, never a skip
# (l9.contract/validation-and-correctness@1).
PLAN_MODEL_PATH = "semantics/strategic_plan_model.yaml"
PLAN_MODEL_ID = "l9.strategic-plan-model/global@1"
PLAN_SOURCE_ID = "l9.source/strategic-plan-model@1"
PLAN_SCOPE = "l9_global_strategic_plan_semantics"
PLAN_MODEL_NAME = PLAN_MODEL_PATH.removeprefix("semantics/")
PLAN_CONCEPT_FIELD = "concepts.strategic_plan"
LIFECYCLE_PATH = "semantics/lifecycle.yaml"
# Model sections admitted by v3.10.0, exactly. A missing section is a coverage
# failure; an extra one is out of scope.
PLAN_MODEL_KEYS = {
    "schema",
    "artifact_id",
    "canonical",
    "authority",
    "canonical_source",
    "governed_by",
    "purpose",
    "subject",
    "global_rules",
    "primitives",
    "reused_concepts",
    "relations",
    "relation_rules",
    "reasoning_concepts",
}
PLAN_SUBJECT = {
    "concept_ref": "strategic_cognition_model.yaml#concepts.strategic_plan",
    "resolution_ref": STRATEGY_RESOLUTION_REF,
}
PLAN_PRIMITIVES = {
    "strategic_goal",
    "strategic_target",
    "strategic_hypothesis",
    "strategic_commitment",
}
PLAN_PRIMITIVE_KEYS = {"definition", "question"}
PLAN_MEANING_RELATIONS = {"advances", "enables", "depends_on", "conflicts_with"}
PLAN_SUPERSEDES = {"semantics_ref": "lifecycle.yaml#lifecycle_relations.supersedes"}
PLAN_RELATIONS = PLAN_MEANING_RELATIONS | {"supersedes"}
PLAN_RELATION_RULES = {
    "relations_do_not_transfer_ownership_or_authority",
    "material_causal_enables_claims_remain_attributable_to_a_strategic_hypothesis",
}
PLAN_GLOBAL_RULES = {
    "strategic_plan_represents_strategy_without_absorbing_external_truth_ownership",
    "strategic_hypothesis_is_plan_owned_belief_not_authoritative_truth",
    "reality_change_may_require_reconsideration_but_never_directly_modifies_or_invalidates_strategic_plan",
    "reasoning_workspace_content_is_not_strategic_plan_content_without_authorized_decision",
    "planning_horizon_does_not_create_primitive_types",
    "compound_causal_claims_are_expressible_by_one_strategic_hypothesis",
    "outcome_of_one_primitive_does_not_establish_correctness_of_another",
}
PLAN_REUSED_CONCEPTS = {
    "strategy": "strategic_cognition_model.yaml#concepts.strategy",
    "objective": "vocabulary.yaml#terms.objective",
    "strategic_intent": "strategic_cognition_model.yaml#concepts.strategic_intent",
}
PLAN_CLOSURE = "affected_strategic_closure"
# v3.19.0 (ADR-018) binds the closure to its derived representation schema
# while keeping the closure algorithm undefined here; RC-026 pins the values.
PLAN_CLOSURE_KEYS = {
    "definition",
    "purpose",
    "may_not",
    "representation_schema_ref",
    "authority_class",
    "authoritative",
    "representation_does_not_define_closure_algorithm",
}
PLAN_CLOSURE_MAY_NOT = {
    "decide_strategy",
    "modify_strategic_plan",
    "invalidate_strategic_plan",
    "mark_dependent_strategy_stale_automatically",
}
PLAN_TERMS = (*sorted(PLAN_PRIMITIVES), PLAN_CLOSURE)
# Representation the model leaves to a later campaign. None of these keys may
# appear at any depth of the ledger.
PLAN_REPRESENTATION_KEYS = {
    "fields",
    "properties",
    "required",
    "schema_ref",
    "identifier",
    "id_format",
    "confidence",
    "probability",
    "horizon",
    "duration",
    "date",
    "endpoints",
    "endpoint_types",
    "source_types",
    "target_types",
}


def _mapping(value: object) -> dict:
    """``value`` when it is a mapping, else an empty one.

    A malformed nested block must surface as a located failure on the fields
    its consumer requires, never as an AttributeError that aborts validation.
    """
    return value if isinstance(value, dict) else {}


def _list(value: object) -> list:
    """``value`` when it is a list, else an empty one (see ``_mapping``)."""
    return value if isinstance(value, list) else []


def _resolve_ref(docs: dict[str, dict], ref: str) -> object:
    """Resolve ``<ledger>.yaml#a.b.c`` against parsed ledgers; None if absent."""
    name, _, anchor = ref.partition("#")
    node: object = docs.get(f"semantics/{name}")
    for part in anchor.split(".") if anchor else []:
        node = node.get(part) if isinstance(node, dict) else None
    return node


def _rc018_ledger(docs: dict[str, dict], report: Report) -> dict:
    holders = [
        path for path, doc in docs.items() if doc.get("artifact_id") == PLAN_MODEL_ID
    ]
    if holders != [PLAN_MODEL_PATH]:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "artifact_id",
            holders,
            f"{PLAN_MODEL_ID} must be declared exactly once, by {PLAN_MODEL_PATH}",
        )
    model = docs.get(PLAN_MODEL_PATH) or {}
    authority = _mapping(model.get("authority"))
    if model.get("canonical") is not True:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "canonical",
            model.get("canonical"),
            "Strategic Plan ledger must be canonical",
        )
    if authority.get("owner") != STRATEGY_OWNER:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            AUTHORITY_OWNER_FIELD,
            authority.get("owner"),
            f"Strategic Plan semantics are owned by {STRATEGY_OWNER}",
        )
    if authority.get("scope") != PLAN_SCOPE:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "authority.scope",
            authority.get("scope"),
            f"must be {PLAN_SCOPE!r}",
        )
    if authority.get("authority_class") != "canonical":
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "authority.authority_class",
            authority.get("authority_class"),
            "must be canonical",
        )
    if set(model) != PLAN_MODEL_KEYS:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "keys",
            {
                "missing": sorted(PLAN_MODEL_KEYS - set(model)),
                "extra": sorted(set(model) - PLAN_MODEL_KEYS),
            },
            "model must declare exactly the admitted Strategic Plan sections",
        )
    return model


def _rc018_registration(docs: dict[str, dict], report: Report) -> None:
    registry_path = "semantics/canonical_sources.yaml"
    manifest_path = "semantics/generic_compiler_manifest.yaml"
    sources = _list(_mapping(docs.get(registry_path)).get("sources"))
    registered = [
        s for s in sources if isinstance(s, dict) and s.get("path") == PLAN_MODEL_PATH
    ]
    expected = {
        "id": PLAN_SOURCE_ID,
        "canonical": True,
        "projection_allowed": True,
        "derivation_allowed": False,
    }
    if len(registered) != 1 or any(
        registered[0].get(key) != value for key, value in expected.items()
    ):
        report.fail(
            "RC-018",
            registry_path,
            "sources",
            registered,
            f"ledger must be registered exactly once as {expected}",
        )
    requires = _mapping(_mapping(docs.get(manifest_path)).get("requires"))
    classes = [
        cls
        for cls, names in requires.items()
        if isinstance(names, list) and PLAN_MODEL_NAME in names
    ]
    if classes != ["semantic_catalogs"]:
        report.fail(
            "RC-018",
            manifest_path,
            "requires",
            classes,
            "ledger must be classified exactly once, as a semantic catalog",
        )


def _string_list(value: object) -> list[str] | None:
    """Return ``value`` when it is a list of strings, else None (malformed)."""
    if isinstance(value, list) and all(isinstance(item, str) for item in value):
        return value
    return None


def _rc018_governance(model: dict, docs: dict[str, dict], report: Report) -> None:
    governed = _mapping(model.get("governed_by"))
    invariant_ids = {
        i.get("id")
        for i in _list(_mapping(docs.get(INVARIANTS_PATH)).get("invariants"))
        if isinstance(i, dict)
    }
    cited = _string_list(governed.get("invariants"))
    if (
        cited is None
        or STRATEGY_INVARIANT_ID not in cited
        or not set(cited) <= invariant_ids
    ):
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "governed_by.invariants",
            governed.get("invariants"),
            f"must cite {STRATEGY_INVARIANT_ID} and only existing invariants",
        )
    contract_ids = {
        c.get("id")
        for c in _list(_mapping(docs.get(CONTRACTS_PATH)).get("contracts"))
        if isinstance(c, dict)
    }
    contracts = _string_list(governed.get("contracts"))
    if not contracts or not set(contracts) <= contract_ids:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "governed_by.contracts",
            governed.get("contracts"),
            "must cite existing contracts only",
        )


def _rc018_subject(model: dict, docs: dict[str, dict], report: Report) -> None:
    if model.get("subject") != PLAN_SUBJECT:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "subject",
            model.get("subject"),
            f"Strategic Plan content must anchor to the existing concept and authority resolution {PLAN_SUBJECT}",
        )
    plan = _resolve_ref(docs, PLAN_SUBJECT["concept_ref"])
    plan = plan if isinstance(plan, dict) else {}
    if (
        plan.get("owner_role") != PLAN_KEEPER
        or plan.get("content_defined_here") is not False
        or plan.get("structure_defined_here") is not False
    ):
        report.fail(
            "RC-018",
            STRATEGY_MODEL_PATH,
            PLAN_CONCEPT_FIELD,
            plan,
            "Strategic Plan stays owned by the Plan Keeper and its content and structure stay undefined there",
        )
    resolution = _resolve_ref(docs, PLAN_SUBJECT["resolution_ref"])
    resolution = resolution if isinstance(resolution, dict) else {}
    if resolution.get("strategic_plan_owner") != PLAN_KEEPER:
        report.fail(
            "RC-018",
            STRATEGY_AUTHORITY_PATH,
            "strategic_cognition_authority.strategic_plan_owner",
            resolution.get("strategic_plan_owner"),
            "Strategic Plan ownership must resolve to the Plan Keeper",
        )


def _rc018_rule_set(
    rules: object, admitted: set[str], field: str, report: Report
) -> None:
    rules = rules if isinstance(rules, dict) else {}
    if set(rules) != admitted or any(value is not True for value in rules.values()):
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            field,
            rules,
            f"must declare exactly the admitted rules, each true: {sorted(admitted)}",
        )


def _rc018_primitives(model: dict, report: Report) -> None:
    primitives = model.get("primitives")
    primitives = primitives if isinstance(primitives, dict) else {}
    if set(primitives) != PLAN_PRIMITIVES:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "primitives",
            sorted(primitives),
            f"exactly four Plan-owned primitives are admitted: {sorted(PLAN_PRIMITIVES)}",
        )
    for name in sorted(PLAN_PRIMITIVES & set(primitives)):
        entry = primitives[name]
        if (
            not isinstance(entry, dict)
            or set(entry) != PLAN_PRIMITIVE_KEYS
            or not all(isinstance(v, str) and v.strip() for v in entry.values())
        ):
            report.fail(
                "RC-018",
                PLAN_MODEL_PATH,
                f"primitives.{name}",
                entry,
                "primitive declares exactly a definition and a characteristic question",
            )


def _rc018_reused_concepts(model: dict, docs: dict[str, dict], report: Report) -> None:
    reused = model.get("reused_concepts")
    reused = reused if isinstance(reused, dict) else {}
    if set(reused) != set(PLAN_REUSED_CONCEPTS):
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "reused_concepts",
            sorted(reused),
            f"exactly {sorted(PLAN_REUSED_CONCEPTS)} are reused, and none is owned here",
        )
    for name, ref in sorted(PLAN_REUSED_CONCEPTS.items()):
        if reused.get(name) != {"concept_ref": ref, "owned_here": False}:
            report.fail(
                "RC-018",
                PLAN_MODEL_PATH,
                f"reused_concepts.{name}",
                reused.get(name),
                f"must reference {ref} with owned_here false",
            )
    objective = _resolve_ref(docs, PLAN_REUSED_CONCEPTS["objective"])
    objective = objective if isinstance(objective, dict) else {}
    if (
        objective.get("semantic_class") != "optimization"
        or objective.get("detailed_model") == PLAN_MODEL_NAME
    ):
        report.fail(
            "RC-018",
            VOCABULARY_PATH,
            "terms.objective",
            objective,
            "objective remains the existing optimization criterion and is not redefined by the Strategic Plan",
        )
    intent = _resolve_ref(docs, PLAN_REUSED_CONCEPTS["strategic_intent"])
    if not isinstance(intent, dict) or intent.get("owned_here") is not False:
        report.fail(
            "RC-018",
            STRATEGY_MODEL_PATH,
            "concepts.strategic_intent",
            intent,
            "Strategic Intent remains upstream of the Strategic Plan",
        )


def _rc018_relations(model: dict, docs: dict[str, dict], report: Report) -> None:
    relations = model.get("relations")
    relations = relations if isinstance(relations, dict) else {}
    if set(relations) != PLAN_RELATIONS:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "relations",
            sorted(relations),
            f"exactly five strategic relations are admitted: {sorted(PLAN_RELATIONS)}",
        )
    for name in sorted(PLAN_MEANING_RELATIONS & set(relations)):
        entry = relations[name]
        meaning = entry.get("meaning") if isinstance(entry, dict) else None
        if set(entry or {}) != {"meaning"} or not (
            isinstance(meaning, str) and meaning.strip()
        ):
            report.fail(
                "RC-018",
                PLAN_MODEL_PATH,
                f"relations.{name}",
                entry,
                "relation declares its admitted meaning only; endpoint typing is not admitted",
            )
    if "supersedes" in relations and relations["supersedes"] != PLAN_SUPERSEDES:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "relations.supersedes",
            relations["supersedes"],
            f"supersedes reuses lifecycle supersession: {PLAN_SUPERSEDES}",
        )
    lifecycle_supersedes = _resolve_ref(docs, PLAN_SUPERSEDES["semantics_ref"])
    if not isinstance(lifecycle_supersedes, dict) or not lifecycle_supersedes.get(
        "semantics"
    ):
        report.fail(
            "RC-018",
            LIFECYCLE_PATH,
            "lifecycle_relations.supersedes",
            lifecycle_supersedes,
            "reused supersession semantics must exist",
        )
    _rc018_rule_set(
        model.get("relation_rules"), PLAN_RELATION_RULES, "relation_rules", report
    )


def _rc018_closure(model: dict, report: Report) -> None:
    concepts = model.get("reasoning_concepts")
    concepts = concepts if isinstance(concepts, dict) else {}
    if set(concepts) != {PLAN_CLOSURE}:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "reasoning_concepts",
            sorted(concepts),
            f"{PLAN_CLOSURE} is the single admitted strategic reasoning concept",
        )
    closure = concepts.get(PLAN_CLOSURE)
    closure = closure if isinstance(closure, dict) else {}
    field = f"reasoning_concepts.{PLAN_CLOSURE}"
    if set(closure) != PLAN_CLOSURE_KEYS or not all(
        isinstance(closure.get(key), str) and closure[key].strip()
        for key in ("definition", "purpose")
    ):
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            field,
            closure,
            "closure declares exactly a definition, a purpose, and its prohibitions",
        )
    may_not = _string_list(closure.get("may_not"))
    if (
        may_not is None
        or len(may_not) != len(set(may_not))
        or set(may_not) != PLAN_CLOSURE_MAY_NOT
    ):
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            f"{field}.may_not",
            closure.get("may_not"),
            f"closure identifies reconsideration and may not {sorted(PLAN_CLOSURE_MAY_NOT)}",
        )


def _key_paths(node: object, trail: str = ""):
    """Yield ``(dotted_path, key)`` for every mapping key at any depth."""
    if isinstance(node, dict):
        for key, value in node.items():
            path = f"{trail}.{key}" if trail else str(key)
            yield path, str(key)
            yield from _key_paths(value, path)
    elif isinstance(node, list):
        for index, item in enumerate(node):
            yield from _key_paths(item, f"{trail}[{index}]")


def _rc018_representation(model: dict, report: Report) -> None:
    found = [path for path, key in _key_paths(model) if key in PLAN_REPRESENTATION_KEYS]
    if found:
        report.fail(
            "RC-018",
            PLAN_MODEL_PATH,
            "representation_keys",
            found,
            "Strategic Plan representation is not admitted by the semantic model",
        )


def _rc018_terms(docs: dict[str, dict], report: Report) -> None:
    terms = _mapping(_mapping(docs.get(VOCABULARY_PATH)).get("terms"))
    for term in PLAN_TERMS:
        if _mapping(terms.get(term)).get("detailed_model") != PLAN_MODEL_NAME:
            report.fail(
                "RC-018",
                VOCABULARY_PATH,
                f"terms.{term}",
                terms.get(term),
                "Strategic Plan term must exist and defer to the Strategic Plan model",
            )


def _evaluate_rc018(docs: dict[str, dict], report: Report) -> None:
    model = _rc018_ledger(docs, report)
    _rc018_registration(docs, report)
    _rc018_governance(model, docs, report)
    _rc018_subject(model, docs, report)
    _rc018_rule_set(
        model.get("global_rules"), PLAN_GLOBAL_RULES, "global_rules", report
    )
    _rc018_primitives(model, report)
    _rc018_reused_concepts(model, docs, report)
    _rc018_relations(model, docs, report)
    _rc018_closure(model, report)
    _rc018_representation(model, report)
    _rc018_terms(docs, report)


def _check_rc018_negative_cases(docs: dict[str, dict], report: Report) -> None:
    model = PLAN_MODEL_PATH
    closure = f"reasoning_concepts.{PLAN_CLOSURE}"
    cases = []

    def mutated() -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        return case, case[model]

    case, ledger = mutated()
    ledger["primitives"]["strategic_milestone"] = {"definition": "x", "question": "y"}
    cases.append(("fifth Plan-owned primitive", case, model, "primitives"))

    case, ledger = mutated()
    ledger["primitives"]["strategic_objective"] = {"definition": "x", "question": "y"}
    cases.append(
        ("strategic_objective duplicates objective", case, model, "primitives")
    )

    case, ledger = mutated()
    ledger["reused_concepts"]["capability"] = {
        "concept_ref": "capabilities.yaml#capabilities",
        "owned_here": True,
    }
    cases.append(("Strategic Plan absorbs Capability", case, model, "reused_concepts"))

    case, ledger = mutated()
    ledger["reused_concepts"]["objective"]["owned_here"] = True
    cases.append(
        ("objective redefined as Plan-owned", case, model, "reused_concepts.objective")
    )

    case, ledger = mutated()
    ledger["relations"]["blocks"] = {"meaning": "x"}
    cases.append(("sixth strategic relation", case, model, "relations"))

    case, ledger = mutated()
    ledger["relations"]["supersedes"] = {"meaning": "x"}
    cases.append(("supersedes redefined locally", case, model, "relations.supersedes"))

    case, ledger = mutated()
    ledger["relations"]["enables"]["endpoint_types"] = {"source": ["strategic_target"]}
    cases.append(("relation endpoint type matrix", case, model, "relations.enables"))

    case, ledger = mutated()
    del ledger["relation_rules"][
        "material_causal_enables_claims_remain_attributable_to_a_strategic_hypothesis"
    ]
    cases.append(
        ("causal enables detached from hypothesis", case, model, "relation_rules")
    )

    case, ledger = mutated()
    ledger["relation_rules"]["relations_do_not_transfer_ownership_or_authority"] = False
    cases.append(("relations transfer ownership", case, model, "relation_rules"))

    case, ledger = mutated()
    ledger["global_rules"][
        "reality_change_may_require_reconsideration_but_never_directly_modifies_or_invalidates_strategic_plan"
    ] = False
    cases.append(
        ("reality directly modifies the Strategic Plan", case, model, "global_rules")
    )

    case, ledger = mutated()
    ledger["reasoning_concepts"][PLAN_CLOSURE]["may_not"].remove(
        "modify_strategic_plan"
    )
    cases.append(
        ("closure may modify the Strategic Plan", case, model, f"{closure}.may_not")
    )

    case, ledger = mutated()
    ledger["primitives"]["strategic_hypothesis"]["confidence"] = 0.8
    cases.append(
        ("confidence representation admitted", case, model, "representation_keys")
    )

    case, ledger = mutated()
    ledger["authority"]["owner"] = "graphiti"
    cases.append(
        (
            "Strategic Plan semantics owned by a store",
            case,
            model,
            AUTHORITY_OWNER_FIELD,
        )
    )

    case, ledger = mutated()
    ledger["subject"]["concept_ref"] = "strategic_plan_model.yaml#primitives"
    cases.append(
        (
            "Strategic Plan re-anchored away from Strategic Cognition",
            case,
            model,
            "subject",
        )
    )

    case, ledger = mutated()
    ledger["reasoning_concepts"][PLAN_CLOSURE]["may_not"].append({"x": 1})
    cases.append(
        (
            "malformed closure prohibition fails closed without crashing",
            case,
            model,
            f"{closure}.may_not",
        )
    )

    case, ledger = mutated()
    ledger["authority"] = ["x"]
    cases.append(
        (
            "non-mapping authority fails closed without crashing",
            case,
            model,
            AUTHORITY_OWNER_FIELD,
        )
    )

    case, ledger = mutated()
    ledger["governed_by"] = "x"
    cases.append(
        (
            "non-mapping governed_by fails closed without crashing",
            case,
            model,
            "governed_by.invariants",
        )
    )

    case, ledger = mutated()
    del ledger["relations"]
    cases.append(("relations section absent is not skipped", case, model, "relations"))

    case = copy.deepcopy(docs)
    case[STRATEGY_MODEL_PATH]["concepts"]["strategic_plan"]["owner_role"] = (
        METACOGNITIVE_REASONER
    )
    cases.append(
        (
            "Reasoner becomes Strategic Plan owner",
            case,
            STRATEGY_MODEL_PATH,
            PLAN_CONCEPT_FIELD,
        )
    )

    case = copy.deepcopy(docs)
    case[STRATEGY_MODEL_PATH]["concepts"]["strategic_plan"]["content_defined_here"] = (
        True
    )
    cases.append(
        (
            "Strategic Cognition absorbs Plan content",
            case,
            STRATEGY_MODEL_PATH,
            PLAN_CONCEPT_FIELD,
        )
    )

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc018(candidate, candidate_report)
        prefix = f"FAIL RC-018 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-018",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-018 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-018-NEG",
            f"{len(cases)} Strategic Plan negative cases fail closed for their intended reason",
        )


def check_rc018(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc018(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-018",
            "Strategic Plan ledger declares exactly four Plan-owned primitives, five strategic relations with "
            "supersession reused from lifecycle, and Affected Strategic Closure; it anchors to the existing "
            "Strategic Plan concept and Plan Keeper authority, reuses objective and Strategic Intent without "
            "owning them, and carries no representation",
        )
        _check_rc018_negative_cases(docs, report)


# RC-019 Cursor-Governance identity projection closure. One consumer profile,
# l9.projection/cursor-governance-identity@1, must project the canonical
# ActorIdentity and SurfaceIdentity entries and their typed aliases from the
# two canonical registries so the downstream deterministic projector can
# resolve local actor_ref / surface_ref coordinates. The check governs this
# exact profile coordinate only: it does not define an "identity" profile
# family by name and does not cap how many Cursor-Governance profiles exist
# (GAR-F-161001). It adds no actor, surface, alias, or identity dimension.
CG_IDENTITY_PROFILE_ID = "l9.projection/cursor-governance-identity@1"
CG_IDENTITY_OUTPUT_SCHEMA = "l9.projection.cursor-governance-identity/v1"
# Both registries keep their typed historical aliases under the same key.
ALIASES_SELECTOR = "$.aliases"
ACTOR_REGISTRY_ARTIFACT_ID = "l9.actor-registry/global@1"
SURFACE_REGISTRY_ARTIFACT_ID = "l9.surface-registry/global@1"
# source name -> (canonical ledger path, artifact_id, required selectors)
CG_IDENTITY_SOURCES = {
    "actor_registry": (
        ACTOR_REGISTRY_PATH,
        ACTOR_REGISTRY_ARTIFACT_ID,
        ("$.actors", ALIASES_SELECTOR),
    ),
    "surface_registry": (
        SURFACE_REGISTRY_PATH,
        SURFACE_REGISTRY_ARTIFACT_ID,
        ("$.surfaces", ALIASES_SELECTOR),
    ),
}
# The projection carries identity only. These boundaries stay downstream or
# are owned by other ledgers, and the profile must say so.
CG_IDENTITY_FORBIDDEN = {
    "identity_ownership_transfer",
    "credential_token_or_signing_key_semantics",
    "role_permission_or_grant_semantics",
    "actor_to_surface_assignment",
    "adapter_provider_or_governance_profile_selection",
    "runtime_marker_or_runtime_evidence_interpretation",
    "execution_authority",
}
SIMPLE_SELECTOR = re.compile(r"^\$\.([A-Za-z_]\w*)(\.[A-Za-z_]\w*|\[\*\])*$")
CG_IDENTITY_LABEL = f"projection_profiles[{CG_IDENTITY_PROFILE_ID}]"


def _rc019_selector_root(selector: str) -> str | None:
    """Top-level key a plain field / wildcard selector reads, or None when the
    selector is not in the plain subset this check can resolve statically."""
    match = SIMPLE_SELECTOR.match(selector)
    return match.group(1) if match else None


def _rc019_fail(field: str, value: object, message: str, report: Report) -> None:
    report.fail("RC-019", PROFILES_PATH, field, value, message)


def _rc019_profile_shape(profile: dict, report: Report) -> None:
    label = CG_IDENTITY_LABEL
    if profile.get("class") != "consumer":
        _rc019_fail(
            f"{label}.class",
            profile.get("class"),
            "identity projection must be a consumer profile",
            report,
        )
    if profile.get("consumer") != CG_CONSUMER:
        _rc019_fail(
            f"{label}.consumer",
            profile.get("consumer"),
            f"identity projection consumer must be exactly {CG_CONSUMER!r}",
            report,
        )
    output_schema = (profile.get("output") or {}).get("schema")
    if output_schema != CG_IDENTITY_OUTPUT_SCHEMA:
        _rc019_fail(
            f"{label}.output.schema",
            output_schema,
            f"output schema must be exactly {CG_IDENTITY_OUTPUT_SCHEMA!r}; it is the downstream consumer contract",
            report,
        )
    missing_forbidden = sorted(
        CG_IDENTITY_FORBIDDEN - set(profile.get("forbidden") or [])
    )
    if missing_forbidden:
        _rc019_fail(
            f"{label}.forbidden",
            missing_forbidden,
            "identity projection must declare the ownership boundaries it does not carry",
            report,
        )


def _rc019_source_resolves(
    name: str, catalog: dict, docs: dict[str, dict], report: Report
) -> dict | None:
    """The canonical ledger a profile source names, or None after failing closed
    when source_classes points anywhere but the canonical registry."""
    ledger_path, artifact_id, _required = CG_IDENTITY_SOURCES[name]
    declared = ((catalog.get("source_classes") or {}).get(name) or {}).get(
        "canonical_artifact"
    )
    ledger = docs.get(ledger_path) or {}
    if (
        declared != ledger_path.removeprefix("semantics/")
        or ledger.get("artifact_id") != artifact_id
        or ledger.get("canonical") is not True
    ):
        _rc019_fail(
            f"source_classes.{name}.canonical_artifact",
            declared,
            f"source {name} must resolve to the canonical ledger {ledger_path} ({artifact_id})",
            report,
        )
        return None
    return ledger


def _rc019_source_selectors(
    name: str, block: object, ledger: dict, report: Report
) -> None:
    ledger_path, _artifact_id, required = CG_IDENTITY_SOURCES[name]
    field = f"{CG_IDENTITY_LABEL}.sources.{name}.selectors"
    selectors = block.get("selectors") if isinstance(block, dict) else None
    if not isinstance(selectors, list) or not selectors:
        _rc019_fail(
            field, selectors, "source must own a non-empty selectors list", report
        )
        return
    selector_set = set(map(str, selectors))
    missing = sorted(set(required) - selector_set)
    if missing:
        _rc019_fail(
            field,
            missing,
            f"identity projection must carry the canonical {name} entries and typed aliases",
            report,
        )
    for selector in sorted(selector_set):
        root = _rc019_selector_root(selector)
        if root is None or root not in ledger:
            _rc019_fail(
                field,
                selector,
                f"selector does not resolve to a top-level section of {ledger_path}",
                report,
            )


def _rc019_sources(
    profile: dict, catalog: dict, docs: dict[str, dict], report: Report
) -> None:
    sources = profile.get("sources")
    if not isinstance(sources, dict):
        _rc019_fail(
            f"{CG_IDENTITY_LABEL}.sources",
            sources,
            "profile sources must be a source-local selector mapping",
            report,
        )
        return
    if set(sources) != set(CG_IDENTITY_SOURCES):
        _rc019_fail(
            f"{CG_IDENTITY_LABEL}.sources",
            sorted(map(str, sources)),
            f"identity projection sources must be exactly {sorted(CG_IDENTITY_SOURCES)}; "
            "no other ledger may be substituted for or added beside the canonical registries",
            report,
        )
    for name in CG_IDENTITY_SOURCES:
        if name not in sources:
            continue
        ledger = _rc019_source_resolves(name, catalog, docs, report)
        if ledger is not None:
            _rc019_source_selectors(name, sources.get(name), ledger, report)


def _evaluate_rc019(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(PROFILES_PATH) or {}
    profiles = catalog.get("projection_profiles")
    profile, count = _unique_entry(profiles, "id", CG_IDENTITY_PROFILE_ID)
    if count != 1 or profile is None:
        _rc019_fail(
            "projection_profiles",
            CG_IDENTITY_PROFILE_ID,
            f"Cursor-Governance identity projection profile must exist exactly once (found {count})",
            report,
        )
        return
    _rc019_profile_shape(profile, report)
    _rc019_sources(profile, catalog, docs, report)


def _check_rc019_negative_cases(docs: dict[str, dict], report: Report) -> None:
    field = f"projection_profiles[{CG_IDENTITY_PROFILE_ID}]"
    cases = []

    def mutated() -> tuple[dict, list, dict]:
        case = copy.deepcopy(docs)
        profiles = case[PROFILES_PATH]["projection_profiles"]
        profile, _ = _unique_entry(profiles, "id", CG_IDENTITY_PROFILE_ID)
        return case, profiles, profile

    case, profiles, profile = mutated()
    profiles.remove(profile)
    cases.append(("target profile missing", case, "projection_profiles"))
    case, profiles, profile = mutated()
    profiles.append(copy.deepcopy(profile))
    cases.append(("target profile duplicated", case, "projection_profiles"))
    case, _, profile = mutated()
    profile["consumer"] = VALIDATION_CONTRACT_OWNER
    cases.append(("wrong consumer", case, f"{field}.consumer"))
    case, _, profile = mutated()
    profile["class"] = "governance"
    cases.append(("wrong profile class", case, f"{field}.class"))
    case, _, profile = mutated()
    del profile["sources"]["actor_registry"]
    cases.append(("actor_registry source missing", case, f"{field}.sources"))
    case, _, profile = mutated()
    del profile["sources"]["surface_registry"]
    cases.append(("surface_registry source missing", case, f"{field}.sources"))
    case, _, profile = mutated()
    profile["sources"]["identity_model"] = profile["sources"].pop("actor_registry")
    cases.append(
        ("identity_model substituted for actor_registry", case, f"{field}.sources")
    )
    case, _, profile = mutated()
    profile["sources"]["actor_registry"]["selectors"].remove(ALIASES_SELECTOR)
    cases.append(
        (
            "incomplete actor projection (aliases dropped)",
            case,
            f"{field}.sources.actor_registry.selectors",
        )
    )
    case, _, profile = mutated()
    profile["sources"]["surface_registry"]["selectors"].remove("$.surfaces")
    cases.append(
        (
            "incomplete surface projection (entries dropped)",
            case,
            f"{field}.sources.surface_registry.selectors",
        )
    )
    case, _, profile = mutated()
    profile["sources"]["actor_registry"]["selectors"].append("$.credentials")
    cases.append(
        (
            "selector names a section the actor registry does not have",
            case,
            f"{field}.sources.actor_registry.selectors",
        )
    )
    case, _, profile = mutated()
    profile["output"]["schema"] = "l9.projection.cursor-governance-identity/v2"
    cases.append(("wrong output schema", case, f"{field}.output.schema"))
    case, _, profile = mutated()
    profile["forbidden"].remove("identity_ownership_transfer")
    cases.append(("ownership boundary dropped", case, f"{field}.forbidden"))
    for label, candidate, field_name in cases:
        candidate_report = Report()
        _evaluate_rc019(candidate, candidate_report)
        prefix = f"FAIL RC-019 {PROFILES_PATH} {field_name}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-019",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {PROFILES_PATH} {field_name}",
            )
    if not any(
        f.startswith(f"FAIL RC-019 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-019-NEG",
            f"{len(cases)} identity projection negative cases fail closed for their intended reason",
        )


def check_rc019(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc019(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-019",
            f"{CG_IDENTITY_PROFILE_ID} exists once as a Cursor-Governance consumer profile, projects the "
            "canonical actor and surface entries and typed aliases from the two canonical registries only, "
            f"emits {CG_IDENTITY_OUTPUT_SCHEMA}, and declares its ownership boundaries",
        )
        _check_rc019_negative_cases(docs, report)


# RC-020 Graphiti/Zep technology admission closure (v3.12.0). Two concrete
# provider technologies are admitted to the canonical technology catalog so a
# product may name them in a provider binding. The check governs these exact
# coordinates only: it defines no graph-provider or memory-provider family,
# imposes no rule on any other technology, and does not cap how many
# technologies exist. Registration states technology facts; it grants no
# semantic ownership and authorizes no use.
#
# The admission must reuse what the catalog already admitted. The class and
# role sets are therefore pinned to the v3.11.0 catalog rather than read from
# the live file, so a class or role introduced alongside the admission (or
# beside a decoy registration that uses it) cannot pass as pre-existing. The
# required registration fields are pinned the same way, so relaxing the
# catalog's own grammar cannot excuse a missing field.
TECHNOLOGIES_PATH = "semantics/technology_capabilities.yaml"
RC020_TECHNOLOGY_IDS = ("graphiti-mcp", "zep")
RC020_REQUIRED_FIELDS = ("id", "class", "provides", "target_roles")
# The semantic facts this admission registered, from the provider realization
# l9-graphiti-memory consumes: the class, the minimum provider capability facts,
# and the minimum target role. A successor may add facts or roles; it may not
# substitute or drop these, or the closure would pass on a gutted admission.
RC020_ADMITTED_CLASS = "datastore"
RC020_ADMITTED_PROVIDES = frozenset(
    {"graph_episode_storage", "graph_search", "episode_deletion_by_locator"}
)
RC020_ADMITTED_TARGET_ROLES = frozenset({"persistence_provider"})
RC020_OWNERSHIP_REASON = "does not transfer semantic ownership"
RC020_ADMITTED_CLASSES = frozenset(
    {"language", "framework", "datastore", "transport", "target"}
)
RC020_ADMITTED_ROLES = frozenset(
    {
        "implementation_language",
        "conformance_target",
        "persistence_provider",
        "constellation_transport_binding",
        "late_stage_renderer",
        "schema_target",
        "repository_metadata_target",
        "repository_operator_facade_target",
    }
)


def _rc020_fail(field: str, value: object, message: str, report: Report) -> None:
    report.fail("RC-020", TECHNOLOGIES_PATH, field, value, message)


def _rc020_terms(value: object) -> list[str] | None:
    """A non-empty list of distinct non-empty strings, else None."""
    if not isinstance(value, list) or not value:
        return None
    if not all(isinstance(term, str) and term.strip() for term in value):
        return None
    return value if len(set(value)) == len(value) else None


def _rc020_grammar(catalog: dict, report: Report) -> set[str] | None:
    """Registration fields the catalog declares, or None after failing closed
    when its grammar is malformed or no longer requires the pinned fields."""
    requirements = catalog.get("registration_requirements")
    required = optional = None
    if isinstance(requirements, dict):
        required = _string_list(requirements.get("required"))
        optional = _string_list(requirements.get("optional"))
    if required is None or optional is None:
        _rc020_fail(
            "registration_requirements",
            requirements,
            "registration grammar must declare required and optional field lists",
            report,
        )
        return None
    missing = sorted(set(RC020_REQUIRED_FIELDS) - set(required))
    if missing:
        _rc020_fail(
            "registration_requirements.required",
            missing,
            "registration grammar no longer requires the pinned registration fields",
            report,
        )
        return None
    return set(required) | set(optional)


def _rc020_class(label: str, cls: object, classes: dict, report: Report) -> None:
    if not isinstance(cls, str) or cls not in classes:
        _rc020_fail(
            f"{label}.class",
            cls,
            "class is not an admitted capability class of the technology catalog",
            report,
        )
    elif cls not in RC020_ADMITTED_CLASSES:
        _rc020_fail(
            f"{label}.class",
            cls,
            "class was not admitted before this registration; the admission must "
            "not introduce a technology class",
            report,
        )
    if cls != RC020_ADMITTED_CLASS:
        _rc020_fail(
            f"{label}.class",
            cls,
            f"admitted class must remain {RC020_ADMITTED_CLASS!r}",
            report,
        )


def _rc020_roles(label: str, value: object, report: Report) -> None:
    roles = _rc020_terms(value)
    if roles is None:
        _rc020_fail(
            f"{label}.target_roles",
            value,
            "target roles must be a non-empty list of distinct explicit roles",
            report,
        )
        return
    for role in roles:
        if role not in RC020_ADMITTED_ROLES:
            _rc020_fail(
                f"{label}.target_roles",
                role,
                "role was not admitted before this registration; the admission "
                "must reuse an existing target role",
                report,
            )
    dropped = sorted(RC020_ADMITTED_TARGET_ROLES - set(roles))
    if dropped:
        _rc020_fail(
            f"{label}.target_roles",
            dropped,
            "admitted target role was dropped; a provider binding relies on it",
            report,
        )


def _rc020_optional(label: str, entry: dict, registered: set, report: Report) -> None:
    for field in ("constraints", "compatible_with", "incompatible_with"):
        if field in entry and _rc020_terms(entry.get(field)) is None:
            _rc020_fail(
                f"{label}.{field}",
                entry.get(field),
                "optional registration field must be a non-empty list of distinct terms",
                report,
            )
    for field in ("compatible_with", "incompatible_with"):
        for ref in _rc020_terms(entry.get(field)) or []:
            if ref not in registered:
                _rc020_fail(
                    f"{label}.{field}",
                    ref,
                    "referenced technology is not registered",
                    report,
                )


def _rc020_ownership(label: str, ownership: object, report: Report) -> None:
    if not (
        isinstance(ownership, dict)
        and set(ownership) == {"implied"}
        and ownership["implied"] is False
    ):
        _rc020_fail(
            f"{label}.semantic_ownership",
            ownership,
            "provider technology must declare exactly {'implied': False}; "
            f"registration {RC020_OWNERSHIP_REASON}",
            report,
        )


def _rc020_registration(
    entry: dict,
    allowed: set[str],
    classes: dict,
    registered: set,
    report: Report,
) -> None:
    label = f"technologies[{entry.get('id')}]"
    for field in RC020_REQUIRED_FIELDS:
        if field not in entry:
            _rc020_fail(
                f"{label}.{field}",
                None,
                "required registration field missing",
                report,
            )
    for field in sorted(set(map(str, entry)) - allowed):
        _rc020_fail(
            f"{label}.{field}",
            entry.get(field),
            "field is not a registration field of the technology catalog",
            report,
        )
    _rc020_class(label, entry.get("class"), classes, report)
    provides = _rc020_terms(entry.get("provides"))
    if provides is None:
        _rc020_fail(
            f"{label}.provides",
            entry.get("provides"),
            "capability claims must be a non-empty list of distinct explicit terms",
            report,
        )
    else:
        dropped = sorted(RC020_ADMITTED_PROVIDES - set(provides))
        if dropped:
            _rc020_fail(
                f"{label}.provides",
                dropped,
                "admitted capability facts were dropped; a provider binding "
                "relies on them",
                report,
            )
    _rc020_roles(label, entry.get("target_roles"), report)
    _rc020_optional(label, entry, registered, report)
    _rc020_ownership(label, entry.get("semantic_ownership"), report)


def _evaluate_rc020(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(TECHNOLOGIES_PATH)
    if not isinstance(catalog, dict):
        _rc020_fail("file", "-", "technology catalog missing or unparsable", report)
        return
    technologies = catalog.get("technologies")
    if not isinstance(technologies, list):
        _rc020_fail(
            "technologies",
            type(technologies).__name__,
            "technology list missing",
            report,
        )
        return
    classes = catalog.get("capability_classes")
    if not isinstance(classes, dict):
        _rc020_fail(
            "capability_classes",
            classes,
            "capability classes must be a mapping",
            report,
        )
        return
    allowed = _rc020_grammar(catalog, report)
    if allowed is None:
        return
    registered = {
        entry.get("id")
        for entry in technologies
        if isinstance(entry, dict) and isinstance(entry.get("id"), str)
    }
    for technology_id in RC020_TECHNOLOGY_IDS:
        entry, count = _unique_entry(technologies, "id", technology_id)
        if count != 1 or entry is None:
            _rc020_fail(
                "technologies",
                technology_id,
                f"technology must be registered exactly once (found {count})",
                report,
            )
            continue
        _rc020_registration(entry, allowed, classes, registered, report)


def _check_rc020_negative_cases(docs: dict[str, dict], report: Report) -> None:
    graphiti, zep = RC020_TECHNOLOGY_IDS
    cases = []

    def mutated(technology_id: str) -> tuple[dict, dict, list, dict]:
        case = copy.deepcopy(docs)
        catalog = case[TECHNOLOGIES_PATH]
        technologies = catalog["technologies"]
        entry, _ = _unique_entry(technologies, "id", technology_id)
        return case, catalog, technologies, entry

    def field(technology_id: str, name: str) -> str:
        return f"technologies[{technology_id}].{name}"

    case, _, technologies, entry = mutated(graphiti)
    technologies.remove(entry)
    cases.append(("Graphiti registration missing", case, "technologies", "found 0"))
    case, _, technologies, entry = mutated(zep)
    technologies.remove(entry)
    cases.append(("Zep registration missing", case, "technologies", "found 0"))
    case, _, technologies, entry = mutated(zep)
    technologies.append(copy.deepcopy(entry))
    cases.append(("duplicate exact technology id", case, "technologies", "found 2"))
    case, _, _, entry = mutated(graphiti)
    del entry["class"]
    cases.append(("class missing", case, field(graphiti, "class"), "field missing"))
    case, catalog, technologies, entry = mutated(zep)
    entry["class"] = "memory_provider"
    other, _ = _unique_entry(technologies, "id", "mongodb")
    other["class"] = "memory_provider"
    cases.append(
        (
            "non-admitted class (also held by another registration)",
            case,
            field(zep, "class"),
            "not an admitted capability class",
        )
    )
    case, catalog, technologies, entry = mutated(zep)
    catalog["capability_classes"]["memory_store"] = {
        "definition": "introduced alongside the admission"
    }
    technologies.append(
        {
            "id": "decoy",
            "class": "memory_store",
            "provides": ["decoy_fact"],
            "target_roles": ["persistence_provider"],
        }
    )
    entry["class"] = "memory_store"
    cases.append(
        (
            "class introduced alongside the admission behind a decoy",
            case,
            field(zep, "class"),
            "must not introduce a technology class",
        )
    )
    case, _, _, entry = mutated(zep)
    entry["class"] = ["datastore"]
    cases.append(
        (
            "class not a scalar",
            case,
            field(zep, "class"),
            "not an admitted capability class",
        )
    )
    case, _, _, entry = mutated(graphiti)
    entry["provides"] = []
    cases.append(
        (
            "empty provides",
            case,
            field(graphiti, "provides"),
            "capability claims must be",
        )
    )
    case, _, _, entry = mutated(zep)
    entry["provides"] = ["unrelated_fact"]
    cases.append(
        (
            "admitted capability facts replaced",
            case,
            field(zep, "provides"),
            "admitted capability facts were dropped",
        )
    )
    case, _, _, entry = mutated(graphiti)
    entry["provides"].remove("graph_search")
    cases.append(
        (
            "one admitted capability fact removed",
            case,
            field(graphiti, "provides"),
            "admitted capability facts were dropped",
        )
    )
    case, _, _, entry = mutated(graphiti)
    entry["class"] = "language"
    cases.append(
        (
            "another already-admitted class substituted",
            case,
            field(graphiti, "class"),
            "admitted class must remain",
        )
    )
    case, _, _, entry = mutated(zep)
    entry["target_roles"] = ["implementation_language"]
    cases.append(
        (
            "another already-admitted target role substituted",
            case,
            field(zep, "target_roles"),
            "admitted target role was dropped",
        )
    )
    case, _, _, entry = mutated(zep)
    del entry["target_roles"]
    cases.append(
        (
            "target_roles missing",
            case,
            field(zep, "target_roles"),
            "field missing",
        )
    )
    case, _, technologies, entry = mutated(graphiti)
    technologies.append(
        {
            "id": "decoy",
            "class": "datastore",
            "provides": ["decoy_fact"],
            "target_roles": ["memory_role"],
        }
    )
    entry["target_roles"] = ["memory_role"]
    cases.append(
        (
            "target role introduced behind a decoy",
            case,
            field(graphiti, "target_roles"),
            "must reuse an existing target role",
        )
    )
    case, _, _, entry = mutated(graphiti)
    entry["semantic_ownership"]["implied"] = True
    cases.append(
        (
            "semantic ownership implied",
            case,
            field(graphiti, "semantic_ownership"),
            RC020_OWNERSHIP_REASON,
        )
    )
    case, _, _, entry = mutated(zep)
    entry["semantic_ownership"]["implied"] = 0
    cases.append(
        (
            "semantic ownership falsy but not false",
            case,
            field(zep, "semantic_ownership"),
            RC020_OWNERSHIP_REASON,
        )
    )
    case, _, _, entry = mutated(zep)
    del entry["semantic_ownership"]
    cases.append(
        (
            "semantic ownership undeclared",
            case,
            field(zep, "semantic_ownership"),
            RC020_OWNERSHIP_REASON,
        )
    )
    case, _, _, entry = mutated(zep)
    entry["owns"] = ["memory_admission"]
    cases.append(
        (
            "ownership claim outside the registration grammar",
            case,
            field(zep, "owns"),
            "not a registration field",
        )
    )
    case, catalog, _, entry = mutated(zep)
    requirements = catalog["registration_requirements"]
    requirements["optional"].extend(requirements["required"])
    requirements["required"] = ["id"]
    del entry["provides"]
    cases.append(
        (
            "registration grammar relaxed to excuse a missing field",
            case,
            "registration_requirements.required",
            "no longer requires the pinned registration fields",
        )
    )
    case, catalog, _, _ = mutated(zep)
    catalog["capability_classes"] = ["datastore"]
    cases.append(
        (
            "capability classes not a mapping",
            case,
            "capability_classes",
            "must be a mapping",
        )
    )
    for label, candidate, field_name, reason in cases:
        candidate_report = Report()
        _evaluate_rc020(candidate, candidate_report)
        prefix = f"FAIL RC-020 {TECHNOLOGIES_PATH} {field_name}="
        if not any(
            f.startswith(prefix) and reason in f for f in candidate_report.failures
        ):
            report.fail(
                "RC-020",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {TECHNOLOGIES_PATH} "
                f"{field_name} for its intended reason ({reason!r})",
            )
    if not any(
        f.startswith(f"FAIL RC-020 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-020-NEG",
            f"{len(cases)} Graphiti/Zep technology admission negative cases fail "
            "closed at their intended field with their intended reason",
        )


def check_rc020(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc020(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-020",
            f"{' and '.join(RC020_TECHNOLOGY_IDS)} are each registered exactly once "
            "with every pinned registration field, a class and target roles "
            "admitted before this registration, the admitted class datastore, "
            "capability claims and target roles that retain the admitted facts, "
            "and "
            "semantic_ownership exactly {implied: false}",
        )
        _check_rc020_negative_cases(docs, report)


# RC-021 Product admission authority identity. ProductTopology.admission
# requires `authority_ref: semantic_ref`, and product topologies name
# l9.authority/product-admission there, so that coordinate must resolve to
# exactly one canonical declaration in the authority model. The check governs
# this coordinate only. It pins the whole declaration, the admission and
# escalation law it inherits, the vocabulary term it names, and the admission
# receipt owner to their admitted bytes rather than reading them from the live
# file. Redefining product admission (dropping a requirement or rule, moving
# the decision off the target-class authority, adding an admitter, letting
# admission imply publication, runtime admission, availability, or invocation)
# therefore cannot pass as resolution. Any other occurrence of the coordinate
# in a ledger must be an exact reference under a `*_ref` / `*_refs` field;
# anything else is a shadow declaration.
RC021_AUTHORITY_ID = "l9.authority/product-admission"
RC021_AUTHORITY_PATH = "semantics/authority_model.yaml"
RC021_DECLARATION_KEY = "product_admission_authority"
RC021_RECEIPTS_PATH = "semantics/receipt_catalog.yaml"
# ProductTopology.admission.authority_ref is validated at ProductTopology intake,
# so that stage must receive the declaration and the law it inherits.
RC021_TOPOLOGY_STAGE_PROFILE = "l9.projection/stage-product-topology@1"
RC021_TOPOLOGY_STAGE_SELECTORS = (
    "$.product_admission_authority",
    "$.admission_rules",
    "$.escalation_rules",
)
RC021_DECISION_AUTHORITY = "applicable_target_class_authority"
RC021_OPERATION = "product_admission"
RC021_GLOBAL_REQUIREMENTS = [
    "exact_subject_identity",
    "exact_subject_revision_or_digest_when_revisioned",
    "target_semantic_or_authority_class",
    "target_class_authority",
    "explicit_decision_record",
    "explicit_compatibility_contract_when_reusing_prior_decision_after_material_change",
]
RC021_NOT_IMPLIED = (
    "publication",
    "runtime_admission",
    "runtime_availability",
    "capability_invocation_authorization",
    "implementation_conformance",
    "consumer_compatibility",
)
RC021_DECLARATION = {
    "id": RC021_AUTHORITY_ID,
    "meaning": "Semantic authority role under which an exact ProductTopology or exact "
    "product release may be admitted by the applicable target-class authority.",
    "global_semantics_owner": "Quantum-L9/.github",
    "decision_authority": RC021_DECISION_AUTHORITY,
    "operation": RC021_OPERATION,
    "subjects": ["exact_product_topology", "exact_product_release"],
    "inherits_global_requirements": RC021_GLOBAL_REQUIREMENTS,
    "inherits_rules": ["admission_rules", "escalation_rules"],
    "candidate_generation_is_not_admission": True,
    "self_admission_without_target_class_authority_forbidden": True,
    "implies": {consequence: False for consequence in RC021_NOT_IMPLIED},
    "rules": [
        "product_admission_binds_exact_subject",
        "compilation_or_validation_is_not_product_admission",
        "candidate_does_not_self_admit_because_validation_passes",
        "global_semantics_owner_does_not_admit_products",
        "product_release_admission_is_not_runtime_admission",
    ],
}
# The inherited law, pinned to the v3.12.0 authority model.
RC021_INHERITED = {
    "admission_rules": {
        "global_requirements": RC021_GLOBAL_REQUIREMENTS,
        "candidate_generation_is_not_admission": True,
        "self_admission_without_target_class_authority_forbidden": True,
        "changed_material_subject_requires_new_decision_unless_compatibility_preserves_it": True,
    },
    "escalation_rules": {
        "authority_missing": "block",
        "semantic_conflict": "block",
        "unknown": "remain_unknown",
        "changed_candidate_after_decision": "require_new_decision",
    },
}
RC021_TERM = {
    "semantic_class": "governance_operation",
    "subtype_of": "admission",
    "rules": [
        "admission_binds_exact_subject",
        "admission_does_not_imply_runtime_availability",
        "admission_does_not_authorize_capability_invocation",
    ],
}


def _rc021_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-021", path, field, value, message)


def _rc021_occurrences(
    node: object, trail: str, parent_key: str, found: list[str]
) -> None:
    """Every place a ledger names the coordinate other than an exact reference."""
    if isinstance(node, dict):
        for key, child in node.items():
            key_text = str(key)
            child_trail = f"{trail}.{key_text}" if trail else key_text
            if RC021_AUTHORITY_ID in key_text:
                found.append(child_trail)
            _rc021_occurrences(child, child_trail, key_text, found)
    elif isinstance(node, list):
        for index, child in enumerate(node):
            _rc021_occurrences(child, f"{trail}[{index}]", parent_key, found)
    elif isinstance(node, str) and RC021_AUTHORITY_ID in node:
        is_ref = parent_key.endswith(("_ref", "_refs"))
        if not (is_ref and node == RC021_AUTHORITY_ID):
            found.append(trail)


def _rc021_pinned(
    path: str, field: str, actual: object, expected: dict, report: Report
) -> None:
    """Fail at each key whose value differs from the pinned mapping."""
    if not isinstance(actual, dict):
        _rc021_fail(path, field, actual, "must be the pinned mapping", report)
        return
    for key in sorted(set(expected) | set(actual), key=str):
        if key not in expected:
            _rc021_fail(
                path, f"{field}.{key}", actual[key], "key is not admitted here", report
            )
        elif isinstance(expected[key], dict):
            _rc021_pinned(
                path, f"{field}.{key}", actual.get(key), expected[key], report
            )
        elif actual.get(key) != expected[key] or (
            isinstance(expected[key], bool) and actual.get(key) is not expected[key]
        ):
            _rc021_fail(
                path,
                f"{field}.{key}",
                actual.get(key),
                f"must be exactly {expected[key]!r}",
                report,
            )


def _rc021_projection(docs: dict[str, dict], report: Report) -> None:
    """ProductTopology intake must receive the declaration and the law it inherits."""
    profiles = _mapping(docs.get(PROFILES_PATH)).get("projection_profiles")
    profile, count = _unique_entry(profiles, "id", RC021_TOPOLOGY_STAGE_PROFILE)
    field = f"projection_profiles[{RC021_TOPOLOGY_STAGE_PROFILE}]"
    if count != 1 or profile is None:
        _rc021_fail(
            PROFILES_PATH,
            field,
            count,
            "ProductTopology stage profile must exist exactly once",
            report,
        )
        return
    selectors = _mapping(_mapping(profile.get("sources")).get("authority_model")).get(
        "selectors"
    )
    present = (
        {s for s in selectors if isinstance(s, str)}
        if isinstance(selectors, list)
        else set()
    )
    for selector in RC021_TOPOLOGY_STAGE_SELECTORS:
        if selector not in present:
            _rc021_fail(
                PROFILES_PATH,
                f"{field}.sources.authority_model.selectors",
                selector,
                "ProductTopology intake must project the product admission authority "
                "and every section it inherits",
                report,
            )


def _evaluate_rc021(docs: dict[str, dict], report: Report) -> None:
    path = RC021_AUTHORITY_PATH
    field = RC021_DECLARATION_KEY
    expected = f"{path}#{field}.id"
    found: list[str] = []
    for doc_path in sorted(docs):
        trails: list[str] = []
        _rc021_occurrences(docs[doc_path], "", "", trails)
        found.extend(f"{doc_path}#{trail}" for trail in trails)
    if found != [expected]:
        _rc021_fail(
            path,
            field,
            RC021_AUTHORITY_ID,
            f"authority coordinate must be declared exactly once, at {expected}, and "
            f"otherwise only referenced exactly under *_ref fields (found {found})",
            report,
        )
        return
    model = docs[path]
    _rc021_pinned(path, field, model.get(field), RC021_DECLARATION, report)
    for name, law in RC021_INHERITED.items():
        _rc021_pinned(path, name, model.get(name), law, report)
    _rc021_projection(docs, report)
    term = _mapping(_mapping(docs.get(VOCABULARY_PATH)).get("terms")).get(
        RC021_OPERATION
    )
    term_view = {key: _mapping(term).get(key) for key in RC021_TERM}
    _rc021_pinned(
        VOCABULARY_PATH, f"terms.{RC021_OPERATION}", term_view, RC021_TERM, report
    )
    receipt_owner = _mapping(
        _mapping(_mapping(docs.get(RC021_RECEIPTS_PATH)).get("receipts")).get(
            "admission"
        )
    ).get("semantic_owner")
    if receipt_owner != RC021_DECISION_AUTHORITY:
        _rc021_fail(
            RC021_RECEIPTS_PATH,
            "receipts.admission.semantic_owner",
            receipt_owner,
            f"admission receipts must stay owned by {RC021_DECISION_AUTHORITY}",
            report,
        )


def _check_rc021_negative_cases(docs: dict[str, dict], report: Report) -> None:
    path = RC021_AUTHORITY_PATH
    field = RC021_DECLARATION_KEY
    vocab_field = f"terms.{RC021_OPERATION}"
    cases = []

    def mutated() -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        return case, case[path][field]

    def add(label: str, case: dict, case_path: str, field_name: str) -> None:
        cases.append((label, case, case_path, field_name))

    case, _ = mutated()
    del case[path][field]
    add("coordinate missing", case, path, field)
    case, decl = mutated()
    case[RC021_RECEIPTS_PATH]["shadow_authority"] = {"id": decl["id"]}
    add("coordinate declared twice", case, path, field)
    case, _ = mutated()
    case[RC021_RECEIPTS_PATH]["shadow"] = {"authority_id": RC021_AUTHORITY_ID}
    add("shadow under another id key", case, path, field)
    case, _ = mutated()
    case[path]["shadow"] = {"id": f"{RC021_AUTHORITY_ID}@1"}
    add("shadow with version suffix", case, path, field)
    case, _ = mutated()
    case[path][RC021_AUTHORITY_ID] = {"decision_authority": "producer"}
    add("shadow as mapping key", case, path, field)
    case, _ = mutated()
    case[path]["shadow"] = {"authority_ref": f"{RC021_AUTHORITY_ID} "}
    add("inexact reference", case, path, field)
    for key, value in (
        ("decision_authority", "Quantum-L9/.github"),
        ("decision_authority", "l9-semantic-compiler"),
        ("decision_authority", ["applicable_target_class_authority"]),
        ("operation", "runtime_admission"),
        ("operation", ["product_admission"]),
        ("subjects", ["exact_product_topology", "deployed_node"]),
        ("subjects", [{"a": 1}, "exact_product_release"]),
        ("subjects", ["exact_product_topology", "exact_product_topology"]),
        ("inherits_global_requirements", RC021_GLOBAL_REQUIREMENTS[:-2]),
        ("inherits_rules", []),
        ("inherits_rules", ["promotion_rules"]),
        ("self_admission_without_target_class_authority_forbidden", False),
        ("candidate_generation_is_not_admission", 1),
        ("global_semantics_owner", "l9-semantic-compiler"),
        ("meaning", "Performed by the semantic compiler; implies publication."),
        ("rules", ["candidate_self_admits_when_validation_passes"]),
        ("alternate_decision_authorities", ["l9-semantic-compiler"]),
        ("may_self_admit", True),
        ("implies", []),
    ):
        case, decl = mutated()
        decl[key] = value
        add(f"{key}={value!r}", case, path, f"{field}.{key}")
    for key in ("rules", "inherits_rules", "global_semantics_owner"):
        case, decl = mutated()
        del decl[key]
        add(f"{key} removed", case, path, f"{field}.{key}")
    for consequence in RC021_NOT_IMPLIED:
        case, decl = mutated()
        decl["implies"][consequence] = True
        add(f"implies {consequence}", case, path, f"{field}.implies.{consequence}")
    case, decl = mutated()
    del decl["implies"]["publication"]
    add(
        "publication non-implication omitted",
        case,
        path,
        f"{field}.implies.publication",
    )
    case, decl = mutated()
    decl["implies"]["deployment"] = True
    add("extra implied consequence", case, path, f"{field}.implies.deployment")
    case, _ = mutated()
    case[path]["admission_rules"] = copy.deepcopy(case[path]["admission_rules"])
    case[path]["admission_rules"][
        "self_admission_without_target_class_authority_forbidden"
    ] = False
    add(
        "inherited self-admission ban lifted",
        case,
        path,
        "admission_rules.self_admission_without_target_class_authority_forbidden",
    )
    case, _ = mutated()
    case[path]["admission_rules"]["global_requirements"].pop()
    add(
        "inherited requirement dropped",
        case,
        path,
        "admission_rules.global_requirements",
    )
    case, _ = mutated()
    case[path]["escalation_rules"]["unknown"] = "default_pass"
    add("unknown defaults to pass", case, path, "escalation_rules.unknown")
    case, _ = mutated()
    case[path]["escalation_rules"]["authority_missing"] = "allow"
    add("missing authority allowed", case, path, "escalation_rules.authority_missing")
    case, _ = mutated()
    del case[path]["escalation_rules"]
    add("escalation law removed", case, path, "escalation_rules")
    case, _ = mutated()
    case[VOCABULARY_PATH]["terms"][RC021_OPERATION]["rules"] = [
        "admission_implies_runtime_availability"
    ]
    add("vocabulary rules rewritten", case, VOCABULARY_PATH, f"{vocab_field}.rules")
    case, _ = mutated()
    case[VOCABULARY_PATH]["terms"][RC021_OPERATION]["subtype_of"] = "promotion"
    add("vocabulary subtype moved", case, VOCABULARY_PATH, f"{vocab_field}.subtype_of")
    stage_field = f"projection_profiles[{RC021_TOPOLOGY_STAGE_PROFILE}]"
    for selector in RC021_TOPOLOGY_STAGE_SELECTORS:
        case, _ = mutated()
        stage, _ = _unique_entry(
            case[PROFILES_PATH]["projection_profiles"],
            "id",
            RC021_TOPOLOGY_STAGE_PROFILE,
        )
        stage["sources"]["authority_model"]["selectors"].remove(selector)
        add(
            f"topology stage does not project {selector}",
            case,
            PROFILES_PATH,
            f"{stage_field}.sources.authority_model.selectors",
        )
    case, _ = mutated()
    stage, _ = _unique_entry(
        case[PROFILES_PATH]["projection_profiles"],
        "id",
        RC021_TOPOLOGY_STAGE_PROFILE,
    )
    stage["sources"]["authority_model"]["selectors"] = [
        {"a": 1},
        *RC021_TOPOLOGY_STAGE_SELECTORS[1:],
    ]
    add(
        "topology stage selector is not a string",
        case,
        PROFILES_PATH,
        f"{stage_field}.sources.authority_model.selectors",
    )
    case, _ = mutated()
    stages = case[PROFILES_PATH]["projection_profiles"]
    stage, _ = _unique_entry(stages, "id", RC021_TOPOLOGY_STAGE_PROFILE)
    stages.remove(stage)
    add("topology stage profile missing", case, PROFILES_PATH, stage_field)
    case, _ = mutated()
    case[RC021_RECEIPTS_PATH]["receipts"]["admission"]["semantic_owner"] = "producer"
    add(
        "admission receipt owner moved",
        case,
        RC021_RECEIPTS_PATH,
        "receipts.admission.semantic_owner",
    )
    for label, candidate, case_path, field_name in cases:
        candidate_report = Report()
        try:
            _evaluate_rc021(candidate, candidate_report)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            # A malformed shape must be a located failure, never a crash.
            report.fail(
                "RC-021",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case raised {type(error).__name__} instead of failing closed",
            )
            continue
        prefix = f"FAIL RC-021 {case_path} {field_name}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-021",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {case_path} {field_name}",
            )
    if not any(
        f.startswith(f"FAIL RC-021 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-021-NEG",
            f"{len(cases)} product admission authority negative cases fail closed at "
            "their intended field",
        )


def check_rc021(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc021(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-021",
            f"{RC021_AUTHORITY_ID} resolves exactly once to {RC021_AUTHORITY_PATH}#"
            f"{RC021_DECLARATION_KEY} and is otherwise only referenced exactly; the "
            f"declaration, the admission and escalation law it inherits, the {RC021_OPERATION} "
            f"term, and the admission receipt owner match their pinned bytes: decided by "
            f"{RC021_DECISION_AUTHORITY}, no self-admission, and no implied publication, runtime "
            "admission, runtime availability, capability invocation, implementation "
            f"conformance, or consumer compatibility; {RC021_TOPOLOGY_STAGE_PROFILE} "
            "projects the declaration and the law it inherits",
        )
        _check_rc021_negative_cases(docs, report)


# RC-022 Admission contract / authority-model requirement closure. The
# authority model owns the universal admission prerequisites
# (`admission_rules.global_requirements`); `l9.authority/product-admission`
# inherits that list by anchor and RC-021 pins it. The contract catalog
# operationalizes the same prerequisites as the base `requires` of
# l9.contract/admission-and-promotion@1. v3.13.0 shipped with that consumer
# drifted from its authority: one requirement carried a stale spelling, and a
# conditional cross-domain evidence obligation sat in the unconditional base
# list. RC-022 proves the contract's base `requires` equals the live
# authority-model sequence exactly, and that the conditional recurrence law
# the base list no longer carries still lives where the contract states it
# (guarantees, prohibitions, and the globalization invariant), so removing
# the witness from `requires` cannot become a weakening. It reads the
# authority list live rather than re-pinning it: pinning is RC-021's job,
# and a second pin would be duplicated doctrine. It governs this one
# contract only (L9-VALIDATION-001).
RC022_CONTRACT_ID = "l9.contract/admission-and-promotion@1"
RC022_STALE_SPELLING = "explicit_compatibility_contract_when_reusing_a_prior_decision_after_material_change"
RC022_CONDITIONAL_WITNESS = "independent_domain_witnesses_when_cross_domain_recurrence_is_asserted_as_admission_evidence"
# The recurrence / globalization law that keeps cross-domain evidence a
# conditional obligation rather than a base prerequisite (L9-GLOBALIZATION-001).
RC022_RECURRENCE_GUARANTEES = (
    "recurrence_or_validation_creates_no_implicit_promotion",
    "cross_domain_recurrence_claims_are_evidence_bound_when_used_to_support_higher_scope_admission",
    # The witness obligation relocated verbatim out of the unconditional base
    # list: it must stay here (conditional) and must never re-enter requires.
    RC022_CONDITIONAL_WITNESS,
)
RC022_RECURRENCE_FORBIDDEN = (
    "treating_recurrence_as_global_admission",
    "treating_hypothetical_reuse_repeated_assertion_or_single_domain_repetition_as_cross_domain_recurrence",
)
RC022_GLOBALIZATION_INVARIANT = "L9-GLOBALIZATION-001"


def _rc022_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-022", path, field, value, message)


def _rc022_string_list(
    path: str, field: str, value: object, report: Report
) -> list[str] | None:
    """``value`` as a list of strings, else a located failure and ``None``."""
    if not isinstance(value, list) or not value:
        _rc022_fail(path, field, value, "must be a non-empty list", report)
        return None
    if not all(isinstance(item, str) for item in value):
        _rc022_fail(path, field, value, "every entry must be a string", report)
        return None
    return value


def _evaluate_rc022(docs: dict[str, dict], report: Report) -> None:
    authority_field = "admission_rules.global_requirements"
    requirements = _rc022_string_list(
        RC021_AUTHORITY_PATH,
        authority_field,
        _mapping(_mapping(docs.get(RC021_AUTHORITY_PATH)).get("admission_rules")).get(
            "global_requirements"
        ),
        report,
    )
    if requirements is None:
        return
    if len(set(requirements)) != len(requirements):
        _rc022_fail(
            RC021_AUTHORITY_PATH,
            authority_field,
            requirements,
            "global admission requirements must be unique",
            report,
        )
        return
    contract, count = _unique_entry(
        _mapping(docs.get(CONTRACTS_PATH)).get("contracts"), "id", RC022_CONTRACT_ID
    )
    field = f"contracts[{RC022_CONTRACT_ID}]"
    if count != 1 or contract is None:
        _rc022_fail(
            CONTRACTS_PATH,
            field,
            count,
            "admission-and-promotion contract must exist exactly once",
            report,
        )
        return
    requires = _rc022_string_list(
        CONTRACTS_PATH, f"{field}.requires", contract.get("requires"), report
    )
    if requires is not None:
        for requirement in requirements:
            if requirement not in requires:
                hint = (
                    f" (the contract carries the stale spelling {RC022_STALE_SPELLING!r})"
                    if RC022_STALE_SPELLING in requires
                    and requirement != RC022_STALE_SPELLING
                    and requirement.startswith("explicit_compatibility_contract")
                    else ""
                )
                _rc022_fail(
                    CONTRACTS_PATH,
                    f"{field}.requires",
                    requirement,
                    "authority-model global admission requirement is absent from the "
                    f"contract's base requires{hint}",
                    report,
                )
        for requirement in requires:
            if requirement in requirements:
                continue
            if requirement == RC022_CONDITIONAL_WITNESS:
                reason = (
                    "cross-domain witness evidence is a conditional obligation when "
                    "recurrence is actually asserted (L9-GLOBALIZATION-001), not an "
                    "unconditional base admission requirement"
                )
            elif requirement == RC022_STALE_SPELLING:
                reason = (
                    "stale spelling; the canonical requirement identifier is the one "
                    f"in {RC021_AUTHORITY_PATH}#{authority_field}"
                )
            else:
                reason = (
                    "requirement is not in the authority model's global admission "
                    "requirements; a base admission requirement is admitted there first"
                )
            _rc022_fail(
                CONTRACTS_PATH, f"{field}.requires", requirement, reason, report
            )
        if set(requires) == set(requirements) and requires != requirements:
            _rc022_fail(
                CONTRACTS_PATH,
                f"{field}.requires",
                requires,
                f"must equal {RC021_AUTHORITY_PATH}#{authority_field} as an exact "
                "sequence (same order, no duplicates)",
                report,
            )
    guarantees = _rc022_string_list(
        CONTRACTS_PATH, f"{field}.guarantees", contract.get("guarantees"), report
    )
    for guarantee in RC022_RECURRENCE_GUARANTEES:
        if guarantees is not None and guarantee not in guarantees:
            _rc022_fail(
                CONTRACTS_PATH,
                f"{field}.guarantees",
                guarantee,
                "recurrence guarantee must stay declared; it is where the conditional "
                "cross-domain evidence obligation lives",
                report,
            )
    forbidden = _rc022_string_list(
        CONTRACTS_PATH, f"{field}.forbidden", contract.get("forbidden"), report
    )
    for prohibition in RC022_RECURRENCE_FORBIDDEN:
        if forbidden is not None and prohibition not in forbidden:
            _rc022_fail(
                CONTRACTS_PATH,
                f"{field}.forbidden",
                prohibition,
                "recurrence prohibition must stay declared (L9-GLOBALIZATION-001)",
                report,
            )
    invariants = _rc022_string_list(
        CONTRACTS_PATH,
        f"{field}.source_invariants",
        contract.get("source_invariants"),
        report,
    )
    if invariants is not None and RC022_GLOBALIZATION_INVARIANT not in invariants:
        _rc022_fail(
            CONTRACTS_PATH,
            f"{field}.source_invariants",
            RC022_GLOBALIZATION_INVARIANT,
            "the contract must keep citing the globalization invariant",
            report,
        )


def _check_rc022_negative_cases(docs: dict[str, dict], report: Report) -> None:
    field = f"contracts[{RC022_CONTRACT_ID}]"
    authority_field = "admission_rules.global_requirements"
    cases = []

    def mutated() -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        contract, _ = _unique_entry(
            case[CONTRACTS_PATH]["contracts"], "id", RC022_CONTRACT_ID
        )
        return case, contract

    def add(label: str, case: dict, case_path: str, field_name: str) -> None:
        cases.append((label, case, case_path, field_name))

    case, _ = mutated()
    del case[CONTRACTS_PATH]
    add("contracts ledger missing", case, CONTRACTS_PATH, field)
    case, contract = mutated()
    case[CONTRACTS_PATH]["contracts"].remove(contract)
    add("contract missing", case, CONTRACTS_PATH, field)
    case, contract = mutated()
    case[CONTRACTS_PATH]["contracts"].append(copy.deepcopy(contract))
    add("contract duplicated", case, CONTRACTS_PATH, field)
    case, _ = mutated()
    case[CONTRACTS_PATH]["contracts"] = {"id": RC022_CONTRACT_ID}
    add("contract catalog not a list", case, CONTRACTS_PATH, field)
    for label, value in (
        ("requires is a string", "exact_subject_identity"),
        ("requires is empty", []),
        ("requires holds a mapping", [{"id": "exact_subject_identity"}]),
        ("requires removed", None),
    ):
        case, contract = mutated()
        if value is None:
            del contract["requires"]
        else:
            contract["requires"] = value
        add(label, case, CONTRACTS_PATH, f"{field}.requires")
    case, _ = mutated()
    del case[RC021_AUTHORITY_PATH]["admission_rules"]["global_requirements"]
    add(
        "authority-model admission requirements missing",
        case,
        RC021_AUTHORITY_PATH,
        authority_field,
    )
    case, _ = mutated()
    case[RC021_AUTHORITY_PATH]["admission_rules"] = "exact_subject_identity"
    add(
        "authority-model admission rules not a mapping",
        case,
        RC021_AUTHORITY_PATH,
        authority_field,
    )
    case, _ = mutated()
    case[RC021_AUTHORITY_PATH]["admission_rules"]["global_requirements"] = [
        {"id": "exact_subject_identity"}
    ]
    add(
        "authority-model requirement not a string",
        case,
        RC021_AUTHORITY_PATH,
        authority_field,
    )
    case, _ = mutated()
    case[RC021_AUTHORITY_PATH]["admission_rules"]["global_requirements"].append(
        "exact_subject_identity"
    )
    add(
        "authority-model requirement duplicated",
        case,
        RC021_AUTHORITY_PATH,
        authority_field,
    )
    case, contract = mutated()
    contract["requires"] = contract["requires"][:-1]
    add("requirement missing", case, CONTRACTS_PATH, f"{field}.requires")
    case, contract = mutated()
    contract["requires"] = [*contract["requires"], "producer_attestation"]
    add("extra requirement", case, CONTRACTS_PATH, f"{field}.requires")
    case, contract = mutated()
    contract["requires"] = [
        "subject_identity" if r == "exact_subject_identity" else r
        for r in contract["requires"]
    ]
    add("requirement renamed", case, CONTRACTS_PATH, f"{field}.requires")
    case, contract = mutated()
    contract["requires"] = [
        RC022_STALE_SPELLING if r.startswith("explicit_compatibility_contract") else r
        for r in contract["requires"]
    ]
    add(
        "stale reusing_a_prior_decision spelling",
        case,
        CONTRACTS_PATH,
        f"{field}.requires",
    )
    case, contract = mutated()
    contract["requires"] = [*contract["requires"], RC022_CONDITIONAL_WITNESS]
    add(
        "cross-domain witness reintroduced as unconditional",
        case,
        CONTRACTS_PATH,
        f"{field}.requires",
    )
    case, contract = mutated()
    contract["requires"] = list(reversed(contract["requires"]))
    add("requirement order changed", case, CONTRACTS_PATH, f"{field}.requires")
    case, contract = mutated()
    contract["requires"] = [*contract["requires"], contract["requires"][0]]
    add("requirement duplicated", case, CONTRACTS_PATH, f"{field}.requires")
    case, _ = mutated()
    case[RC021_AUTHORITY_PATH]["admission_rules"]["global_requirements"][0] = (
        "subject_identity"
    )
    add(
        "authority-model requirement renamed under the contract",
        case,
        CONTRACTS_PATH,
        f"{field}.requires",
    )
    for guarantee in RC022_RECURRENCE_GUARANTEES:
        case, contract = mutated()
        contract["guarantees"].remove(guarantee)
        add(f"{guarantee} removed", case, CONTRACTS_PATH, f"{field}.guarantees")
    case, contract = mutated()
    contract["guarantees"] = "recurrence_or_validation_creates_no_implicit_promotion"
    add("guarantees not a list", case, CONTRACTS_PATH, f"{field}.guarantees")
    for prohibition in RC022_RECURRENCE_FORBIDDEN:
        case, contract = mutated()
        contract["forbidden"].remove(prohibition)
        add(f"{prohibition} removed", case, CONTRACTS_PATH, f"{field}.forbidden")
    case, contract = mutated()
    contract["source_invariants"].remove(RC022_GLOBALIZATION_INVARIANT)
    add(
        "globalization invariant no longer cited",
        case,
        CONTRACTS_PATH,
        f"{field}.source_invariants",
    )
    for label, candidate, case_path, field_name in cases:
        candidate_report = Report()
        try:
            _evaluate_rc022(candidate, candidate_report)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            # A malformed shape must be a located failure, never a crash.
            report.fail(
                "RC-022",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case raised {type(error).__name__} instead of failing closed",
            )
            continue
        prefix = f"FAIL RC-022 {case_path} {field_name}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-022",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {case_path} {field_name}",
            )
    if not any(
        f.startswith(f"FAIL RC-022 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-022-NEG",
            f"{len(cases)} admission contract requirement-closure negative cases fail "
            "closed at their intended field",
        )


def check_rc022(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc022(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-022",
            f"{RC022_CONTRACT_ID} exists exactly once and its base requires equals "
            f"{RC021_AUTHORITY_PATH}#admission_rules.global_requirements as an exact "
            "sequence; the stale reusing_a_prior_decision spelling and the unconditional "
            "cross-domain witness are absent; the recurrence guarantees, recurrence "
            f"prohibitions, and {RC022_GLOBALIZATION_INVARIANT} citation that keep "
            "cross-domain evidence conditional stay declared",
        )
        _check_rc022_negative_cases(docs, report)


# RC-023 Repository class / repository registry closure. Until v3.15.0 the
# repository class catalog and the repository registry were registered
# ledgers whose content was an explicit Unknown. v3.15.0 admits exactly one
# RepositoryClass (l9.repository-class/l9@1), one derived memory-namespace
# view over it, and an explicit census of repositories, every one
# assigned that class by decision. RC-023 pins that admission: the class
# identity and its memory obligation, the derived view's selector and output,
# and the exact repository ids and case-sensitive GitHub coordinates. It
# therefore fails on an extra repository, a missing repository, a renamed
# coordinate, a duplicate, a wrong class, an unrecognized lifecycle, and on
# any consumer-side membership expansion or removal. Membership is explicit:
# nothing here infers a class from a repository name, prefix, hosting
# organization, shape, ProductKind or birth profile, and a future repository
# needs a new explicit admission (and a new pin) before it is a member. The
# check governs these two ledgers only (L9-VALIDATION-001).
#
# v3.43.0 (ADR-040) makes the registry organization-complete: every repository
# the organization hosts must be registered. The census pin grows to the 60
# hand-admitted repositories, golden-repo is pinned retired, every id must be
# the folding of its repository name (dot-github grandfathered), and the
# superseding global rules plus the organization_completeness block are pinned.
# A repository created later is proposed by ops/register-org-repository.py
# with an `organization_admission` marker and checked by shape, as factory
# births are (ADR-039). Whether the live organization matches the registry is
# observed by ops/registry-completeness.js, not here: this check reads no
# network and stays deterministic.
RC023_CLASSES_PATH = "semantics/repository_classes.yaml"
RC023_REGISTRY_PATH = "semantics/repository_registry.yaml"
RC023_CLASSES_SCHEMA = "l9.repository-classes/v1"
RC023_CLASSES_ARTIFACT_ID = "l9.repository-classes/global@1"
RC023_REGISTRY_SCHEMA = "l9.repository-registry/v1"
RC023_REGISTRY_ARTIFACT_ID = "l9.repository-registry/global@1"
RC023_CLASS_KEY = "l9"
RC023_CLASS_ID = "l9.repository-class/l9@1"
RC023_NAMESPACE = "l9"
RC023_VIEW_KEY = "l9_memory_namespace"
RC023_VIEW_ID = "l9.repository-view/memory-namespace-l9@1"
RC023_VIEW_LIFECYCLES = ["current", "superseded", "retired"]
RC023_VIEW_PRESERVE_FIELDS = ["id", "coordinate", "lifecycle", "class_ref"]
RC023_LIFECYCLES = ("current", "superseded", "retired")
RC023_PROVIDER = "github"
RC023_ORGANIZATION = "Quantum-L9"
# The admitted class declaration, pinned to its admitted bytes (the RC-021
# style). Every key under classes.l9 is law: a key that drifts, disappears, or
# appears beside these fails as a new admission decision. The projection
# obligation deliberately names no projection profile and no compiler
# receipt: whether a derived view is realized through a canonical profile or
# a declared selector contract is owned by l9.contract/projection@1
# (`declared_projection_profile_or_selector_contract`), and the admitted
# memory-namespace view is realized by a selector contract plus a
# deterministic downstream projector with a projection receipt.
RC023_CLASS_DEFINITION = (
    "A repository admitted as part of the governed L9 organization corpus. Its "
    "repository identity and organization participation are governed by Quantum-L9 "
    "organization law. Where organization-level canonical semantic authority exists, "
    "the repository consumes that authority by reference or admitted projection instead "
    "of maintaining a competing local definition.\n"
)
RC023_PROJECTION_OBLIGATION = {
    "generated_materialization_authority_class": "derived",
    "manual_edit_of_generated_projection": "forbidden",
    "source_coordinate_required": True,
    "source_digest_required": True,
    "provenance_required": True,
    "stale_projection_must_not_be_silently_consumed": True,
    "authority_expansion": "forbidden",
}
RC023_MEMORY_OBLIGATION = {
    "namespace": RC023_NAMESPACE,
    "membership": "required",
    "membership_source": "resolved_repository_class",
    "content_selection_owned_by_memory_plane": True,
    "content_authority_remains_with_source_repository": True,
    "memory_representation_authority_class": "derived",
    "consumer_may_not_independently_add_or_remove_members": True,
    "lifecycle_semantics": {
        "current": "current_source",
        "superseded": "historical_source",
        "retired": "historical_source",
    },
}
RC023_CLASS_DECLARATION = {
    "id": RC023_CLASS_ID,
    "status": "current",
    "definition": RC023_CLASS_DEFINITION,
    "organization_membership": RC023_NAMESPACE,
    "obligations": {
        "canonical_authority_consumption": {
            "when_global_canonical_authority_exists": "reference_or_admitted_projection",
            "local_competing_canonical_copy": "forbidden",
            "local_domain_semantics_within_repository_authority": "allowed",
        },
        "projection": RC023_PROJECTION_OBLIGATION,
        "memory": RC023_MEMORY_OBLIGATION,
    },
    "prohibitions": [
        "redefine_existing_global_canonical_semantics_locally",
        "treat_generated_projection_as_canonical_authority",
        "treat_memory_representation_as_source_repository_authority",
        "infer_repository_membership_from_repository_name",
        "infer_repository_membership_from_repository_prefix",
        "infer_repository_membership_from_organization_hosting",
        "infer_product_kind_from_repository_class",
        "infer_birth_profile_from_repository_class",
        "expand_authority_through_projection",
    ],
}
# The explicit census admitted by v3.15.0 and extended by v3.16.0: registry id -> case-sensitive
# GitHub repository coordinate under Quantum-L9. Thirty-two entries, every
# one lifecycle `current` and class l9.repository-class/l9@1. This is a pin,
# not a rule: a repository is listed because it was admitted, and admitting
# another one is a new semantic decision that extends this mapping.
RC023_REPOSITORIES = {
    "dot-github": ".github",
    "cursor-governance": "Cursor-Governance",
    "igorbot": "igorbot",
    "seo-bot": "SEO-Bot",
    "website-bot": "Website-Bot",
    "l9-original-repo": "L9_Original_Repo",
    "l9-assurance": "l9-assurance",
    "l9-ci-core": "l9-ci-core",
    "l9-ci-debt-intelligence": "l9-ci-debt-intelligence",
    "l9-ci-debt-lsp": "l9-ci-debt-lsp",
    "l9-ci-debt-resolver": "l9-ci-debt-resolver",
    "l9-ci-sdk": "l9-ci-sdk",
    "l9-codegen": "l9-codegen",
    "l9-cognitive-runtime": "l9-cognitive-runtime",
    "l9-conformance": "l9-conformance",
    "l9-constellation-ingest": "l9-constellation-ingest",
    "l9-constellation-topology": "l9-constellation-topology",
    "l9-dependency-template": "l9-dependency-template",
    "l9-deploy": "l9-deploy",
    "l9-devpack-compiler": "l9-devpack-compiler",
    "l9-goose": "l9-goose",
    "l9-graphiti-memory": "l9-graphiti-memory",
    "l9-harness": "l9-harness",
    "l9-meta-injector": "l9-meta-injector",
    "l9-node-chain-of-search": "l9-node-chain-of-search",
    "l9-node-template": "l9-node-template",
    "l9-observability-core": "l9-observability-core",
    "l9-ops-mcp": "L9-Ops-MCP",
    "l9-pr-repair": "l9-pr-repair",
    "l9-prompt-generator": "L9-Prompt-Generator",
    "l9-repo-template": "l9-repo-template",
    "l9-semantic-compiler-engine": "l9-semantic-compiler-engine",
    "l9-wip": "l9-wip",
    # v3.43.0 (ADR-040): the registry becomes organization-complete. These are
    # the 27 repositories the Quantum-L9 organization hosted on 2026-11-17 that
    # no earlier release registered. Each is admitted as an organization member
    # only: class l9, no ProductKind, no Node, no constellation participation.
    # Their ids follow the folding rule (rc023_factory_repository_id).
    "splitwisely-ai": "SplitWisely.ai",
    "llm-router": "LLM-Router",
    "cognitive-engine-graphs": "Cognitive.Engine.Graphs",
    "enrichment-inference-engine": "Enrichment.Inference.Engine",
    "constellation-gate": "Constellation.Gate",
    "gate-sdk": "Gate_SDK",
    "safehavenrr-site": "safehavenrr-site",
    "quantum-website-cursor": "Quantum-Website-Cursor",
    "odoo-enterprise": "odoo-enterprise",
    "clawdbot": "clawdbot",
    "ideaos": "IdeaOS",
    "sm-microbidlocal": "SM-MicroBidLocal",
    "mack-5-0": "Mack-5.0",
    "quantum-dashboard": "quantum-dashboard",
    "sustainabilitysolutions1": "SustainabilitySolutions1",
    "infisical-config": "infisical-config",
    "l9-cto": "l9-cto",
    "platform-state-service": "platform-state-service",
    "venture-forge-toolbox": "venture-forge-toolbox",
    "openclaw": "openclaw",
    "ib-identityos": "IB-IdentityOS",
    "deckhouseodoo": "DeckhouseOdoo",
    "emma-v1-0": "emma_v1.0",
    "governance-active": "Governance-Active",
    "golden-repo": "golden-repo",
    "ib-founderos-runtime": "IB-Founderos-Runtime",
    "deckhouse": "Deckhouse",
}
RC023_REPOSITORY_COUNT = 60
# Pinned lifecycle per pinned id; every pinned id not named here is `current`.
# golden-repo is archived on GitHub, and an archived repository is registered
# retired (organization_completeness.archived_repository_lifecycle).
RC023_REPOSITORY_LIFECYCLES = {"golden-repo": "retired"}
# Ids registered before the folding rule existed whose repository name does
# not fold to them. `.github` folds to no valid id at all. Every other entry,
# pinned, factory-born or organization-admitted, has id == fold(name).
RC023_GRANDFATHERED_IDS = {"dot-github": ".github"}
# v3.42.0 (ADR-039): a factory-born entry. The census above stays a pin for the
# repositories admitted before the factory existed. An entry that carries
# `birth_provenance` is admitted by the merge of the reviewable PR that
# `ops/register-birth.py` opens from the factory's attested birth record, so it
# is checked by shape instead of by a second hand-maintained pin: its id is a
# function of its coordinate, its provenance names the factory, the receipt
# schema, the receipt digest and the commits the receipt binds. Provenance is
# evidence of what the factory produced and confers no authority
# (L9-EVIDENCE-001); a pinned entry never carries it.
RC023_FACTORY = "Quantum-L9/l9-repo-template"
RC023_FACTORY_RECEIPT_SCHEMA = "l9.birth-receipt/v1"
RC023_FACTORY_PROVENANCE_KEYS = (
    "factory",
    "receipt_schema",
    "receipt_digest",
    "root_commit",
    "template_sha",
    "template_version",
    "org_policy_sha",
    "birth_profile",
    "born_at",
)
RC023_FACTORY_ENTRY_KEYS = (
    "id",
    "coordinate",
    "lifecycle",
    "class_ref",
    "birth_provenance",
)
_RC023_REPOSITORY_NAME = re.compile(r"[A-Za-z0-9._-]{1,100}")
_RC023_ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_RC023_SHA = re.compile(r"[0-9a-f]{40}")
_RC023_RECEIPT_DIGEST = re.compile(r"sha256:[0-9a-f]{64}")
_RC023_PROFILE = re.compile(r"[a-z0-9][a-z0-9_]*")


def rc023_factory_repository_id(repository: object) -> str | None:
    """The registry id of a factory-born repository: a function of its name.

    Lowercase, with every run of `.`, `_` and `-` folded to one `-`, then
    stripped. A leading `.` or `_` is a repository name (`.tools` folds to
    `tools`, `_shared` to `shared`). `.github` stays None: that coordinate is
    the grandfathered id `dot-github`, not `github`. None when the name is
    not a repository name or the fold is not an id, so a free-form id can
    never be proposed.
    """
    if repository == ".github":
        return None
    if not isinstance(repository, str) or not _RC023_REPOSITORY_NAME.fullmatch(
        repository
    ):
        return None
    rid = re.sub(r"[._-]+", "-", repository.lower()).strip("-")
    return rid if _RC023_ID.fullmatch(rid) else None


def _rc023_is_sha(value: object) -> bool:
    return isinstance(value, str) and bool(_RC023_SHA.fullmatch(value))


def _rc023_is_text(value: object) -> bool:
    return isinstance(value, str) and bool(value.strip())


RC023_FACTORY_PROVENANCE_RULES = (
    ("factory", lambda v: v == RC023_FACTORY, f"must be {RC023_FACTORY}"),
    (
        "receipt_schema",
        lambda v: v == RC023_FACTORY_RECEIPT_SCHEMA,
        f"must be {RC023_FACTORY_RECEIPT_SCHEMA}",
    ),
    (
        "receipt_digest",
        lambda v: isinstance(v, str) and bool(_RC023_RECEIPT_DIGEST.fullmatch(v)),
        "must be sha256:<64 hex>",
    ),
    ("root_commit", _rc023_is_sha, "must be a 40-hex commit sha"),
    ("template_sha", _rc023_is_sha, "must be a 40-hex commit sha"),
    ("template_version", _rc023_is_text, "must be a non-empty string"),
    ("org_policy_sha", _rc023_is_sha, "must be a 40-hex commit sha"),
    (
        "birth_profile",
        lambda v: isinstance(v, str) and bool(_RC023_PROFILE.fullmatch(v)),
        "must be a birth profile name",
    ),
    ("born_at", _rc023_is_text, "must be a non-empty string"),
)


def rc023_factory_entry_problems(entry: object) -> list[str]:
    """Every way an entry fails the factory-born shape; empty when it holds.

    Lifecycle, class and duplicate rules are the registry-wide RC-023 checks
    and apply to this entry as to every other one.
    """
    if not isinstance(entry, dict):
        return ["entry must be a mapping"]
    problems = [
        f"unexpected key {key}"
        for key in sorted(set(entry) - set(RC023_FACTORY_ENTRY_KEYS))
    ]
    coordinate = entry.get("coordinate")
    repository = coordinate.get("repository") if isinstance(coordinate, dict) else None
    expected_id = rc023_factory_repository_id(repository)
    if expected_id is None:
        problems.append(
            f"coordinate.repository {repository!r} is not a repository name"
        )
    elif entry.get("id") != expected_id:
        problems.append(f"id must be {expected_id!r} for {repository!r}")
    provenance = entry.get("birth_provenance")
    if not isinstance(provenance, dict):
        return [*problems, "birth_provenance must be a mapping"]
    for key in sorted(set(RC023_FACTORY_PROVENANCE_KEYS) - set(provenance)):
        problems.append(f"birth_provenance.{key} is missing")
    for key in sorted(set(provenance) - set(RC023_FACTORY_PROVENANCE_KEYS)):
        problems.append(f"birth_provenance.{key} is not a provenance field")
    for key, holds, message in RC023_FACTORY_PROVENANCE_RULES:
        if key in provenance and not holds(provenance[key]):
            problems.append(f"birth_provenance.{key} {message}")
    return problems


# v3.43.0 (ADR-040): an organization-admitted entry. A repository created in
# the organization after v3.43.0 is proposed by ops/register-org-repository.py
# from the organization listing; the owner's merge of that exact entry admits
# it. Like a factory-born entry it is checked by shape, not by a second
# hand-maintained pin. The marker is evidence of the observation that prompted
# the proposal and confers no authority (L9-EVIDENCE-001).
RC023_ORG_ADMISSION_BASIS = "organization_completeness"
RC023_ORG_ADMISSION_DECISION = "ADR-040"
RC023_ORG_ADMISSION_KEYS = (
    "basis",
    "decision_record",
    "github_repository_id",
    "observed_at",
)
RC023_ORG_ENTRY_KEYS = (
    "id",
    "coordinate",
    "lifecycle",
    "class_ref",
    "organization_admission",
)
RC023_ORG_ADMISSION_RULES = (
    (
        "basis",
        lambda v: v == RC023_ORG_ADMISSION_BASIS,
        f"must be {RC023_ORG_ADMISSION_BASIS}",
    ),
    (
        "decision_record",
        lambda v: v == RC023_ORG_ADMISSION_DECISION,
        f"must be {RC023_ORG_ADMISSION_DECISION}",
    ),
    (
        "github_repository_id",
        lambda v: isinstance(v, int) and not isinstance(v, bool) and v > 0,
        "must be a positive integer",
    ),
    ("observed_at", _rc023_is_text, "must be a non-empty string"),
)


def rc023_org_entry_problems(entry: object) -> list[str]:
    """Every way an entry fails the organization-admitted shape; empty when it holds.

    Lifecycle, class and duplicate rules are the registry-wide RC-023 checks.
    """
    if not isinstance(entry, dict):
        return ["entry must be a mapping"]
    problems = [
        f"unexpected key {key}"
        for key in sorted(set(entry) - set(RC023_ORG_ENTRY_KEYS))
    ]
    coordinate = entry.get("coordinate")
    repository = coordinate.get("repository") if isinstance(coordinate, dict) else None
    expected_id = rc023_factory_repository_id(repository)
    if expected_id is None:
        problems.append(
            f"coordinate.repository {repository!r} is not a repository name"
        )
    elif entry.get("id") != expected_id:
        problems.append(f"id must be {expected_id!r} for {repository!r}")
    marker = entry.get("organization_admission")
    if not isinstance(marker, dict):
        return [*problems, "organization_admission must be a mapping"]
    for key in sorted(set(RC023_ORG_ADMISSION_KEYS) - set(marker)):
        problems.append(f"organization_admission.{key} is missing")
    for key in sorted(set(marker) - set(RC023_ORG_ADMISSION_KEYS)):
        problems.append(f"organization_admission.{key} is not an admission field")
    for key, holds, message in RC023_ORG_ADMISSION_RULES:
        if key in marker and not holds(marker[key]):
            problems.append(f"organization_admission.{key} {message}")
    return problems


# The global rules v3.43.0 pins: the superseded rule must be gone and its
# successors present and true, so the ledger cannot carry both readings.
RC023_SUPERSEDED_GLOBAL_RULE = "organization_hosting_does_not_imply_l9_membership"
RC023_REQUIRED_GLOBAL_RULES = (
    "every_entry_is_an_explicit_admission_decision",
    "organization_hosted_repositories_must_be_registered",
    "membership_is_conferred_by_registry_entry_never_by_organization_hosting",
    "registry_membership_does_not_imply_product_kind",
    "registry_membership_does_not_imply_constellation_participation",
    "unregistered_repository_has_no_implied_l9_membership",
    "repository_id_is_immutable",
    "removed_repository_entries_must_be_retained_with_retired_lifecycle",
)
RC023_ORG_COMPLETENESS = {
    "decision_record": RC023_ORG_ADMISSION_DECISION,
    "scope": {
        "provider": "github",
        "organization": "Quantum-L9",
        "includes_archived_repositories": True,
        "includes_forked_repositories": True,
    },
    "archived_repository_lifecycle": "retired",
    "pinned_entries_never_carry_organization_admission": True,
    "organization_admission_and_birth_provenance_are_exclusive": True,
}


def _rc023_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-023", path, field, value, message)


def _rc023_expect(
    path: str, field: str, actual: object, expected: object, report: Report
) -> bool:
    """Fail at ``field`` unless ``actual`` equals the pinned ``expected``."""
    if actual != expected:
        _rc023_fail(path, field, actual, f"must equal {expected!r}", report)
        return False
    return True


def _rc023_pinned(
    path: str, field: str, actual: object, expected: dict, report: Report
) -> None:
    """Fail at each pinned key whose value differs; extra keys are admitted."""
    if not isinstance(actual, dict):
        _rc023_fail(path, field, actual, "must be a mapping", report)
        return
    for key, value in expected.items():
        _rc023_expect(path, f"{field}.{key}", actual.get(key), value, report)


def _rc023_exact(
    path: str, field: str, actual: object, expected: dict, report: Report
) -> None:
    """Fail at each key whose value differs from the pinned mapping, recursively.

    A key missing from ``actual`` fails at that key; a key ``expected`` does
    not admit fails at that key as well, so an obligation cannot be added or
    dropped without a new admission decision.
    """
    if not isinstance(actual, dict):
        _rc023_fail(path, field, actual, "must be a mapping", report)
        return
    for key in sorted(set(expected) | set(actual), key=str):
        if key not in expected:
            _rc023_fail(
                path,
                f"{field}.{key}",
                actual[key],
                "key is not admitted here; adding an obligation is a new admission decision",
                report,
            )
        elif isinstance(expected[key], dict):
            _rc023_exact(path, f"{field}.{key}", actual.get(key), expected[key], report)
        else:
            _rc023_expect(
                path, f"{field}.{key}", actual.get(key), expected[key], report
            )


def _evaluate_rc023_classes(docs: dict[str, dict], report: Report) -> None:
    path = RC023_CLASSES_PATH
    catalog = docs.get(path)
    if not isinstance(catalog, dict):
        _rc023_fail(path, "file", "-", "repository class catalog missing", report)
        return
    _rc023_expect(path, "schema", catalog.get("schema"), RC023_CLASSES_SCHEMA, report)
    _rc023_expect(
        path,
        "artifact_id",
        catalog.get("artifact_id"),
        RC023_CLASSES_ARTIFACT_ID,
        report,
    )
    _rc023_expect(path, "canonical", catalog.get("canonical"), True, report)
    classes = catalog.get("classes")
    if not isinstance(classes, dict):
        _rc023_fail(path, "classes", classes, "must be a mapping of classes", report)
        return
    with_id = [
        key for key, cls in classes.items() if _mapping(cls).get("id") == RC023_CLASS_ID
    ]
    if len(with_id) != 1 or RC023_CLASS_KEY not in classes:
        _rc023_fail(
            path,
            f"classes[{RC023_CLASS_ID}]",
            len(with_id),
            f"the l9 class must exist exactly once under classes.{RC023_CLASS_KEY}",
            report,
        )
        return
    if set(classes) != {RC023_CLASS_KEY}:
        _rc023_fail(
            path,
            "classes",
            sorted(str(key) for key in classes),
            f"only the admitted class key {RC023_CLASS_KEY!r} may be defined; any "
            "other class is a new admission decision",
            report,
        )
    field = f"classes.{RC023_CLASS_KEY}"
    _rc023_exact(
        path, field, classes.get(RC023_CLASS_KEY), RC023_CLASS_DECLARATION, report
    )
    admitted = _mapping(catalog.get("catalog_status")).get("admitted_classes")
    _rc023_expect(
        path, "catalog_status.admitted_classes", admitted, [RC023_CLASS_ID], report
    )
    views = catalog.get("derived_views")
    if not isinstance(views, dict):
        _rc023_fail(path, "derived_views", views, "must be a mapping of views", report)
        return
    with_view_id = [
        key for key, view in views.items() if _mapping(view).get("id") == RC023_VIEW_ID
    ]
    if len(with_view_id) != 1 or RC023_VIEW_KEY not in views:
        _rc023_fail(
            path,
            f"derived_views[{RC023_VIEW_ID}]",
            len(with_view_id),
            f"the memory-namespace view must exist exactly once under derived_views.{RC023_VIEW_KEY}",
            report,
        )
        return
    if set(views) != {RC023_VIEW_KEY}:
        _rc023_fail(
            path,
            "derived_views",
            sorted(str(key) for key in views),
            f"only the admitted view key {RC023_VIEW_KEY!r} may be defined; any "
            "other derived view is a new admission decision",
            report,
        )
    view = _mapping(views.get(RC023_VIEW_KEY))
    vfield = f"derived_views.{RC023_VIEW_KEY}"
    _rc023_expect(path, f"{vfield}.id", view.get("id"), RC023_VIEW_ID, report)
    selector = _mapping(view.get("selector"))
    _rc023_expect(
        path,
        f"{vfield}.selector.class_ref",
        selector.get("class_ref"),
        RC023_CLASS_ID,
        report,
    )
    _rc023_expect(
        path,
        f"{vfield}.selector.lifecycle_in",
        selector.get("lifecycle_in"),
        RC023_VIEW_LIFECYCLES,
        report,
    )
    _rc023_pinned(
        path,
        f"{vfield}.output",
        view.get("output"),
        {
            "namespace": RC023_NAMESPACE,
            "authority_class": "derived",
            "preserve_fields": RC023_VIEW_PRESERVE_FIELDS,
            "consumer_may_not_add_unregistered_members": True,
            "consumer_may_not_remove_required_members": True,
        },
        report,
    )


def _evaluate_rc023_registry(docs: dict[str, dict], report: Report) -> None:
    path = RC023_REGISTRY_PATH
    registry = docs.get(path)
    if not isinstance(registry, dict):
        _rc023_fail(path, "file", "-", "repository registry missing", report)
        return
    _rc023_expect(path, "schema", registry.get("schema"), RC023_REGISTRY_SCHEMA, report)
    _rc023_expect(
        path,
        "artifact_id",
        registry.get("artifact_id"),
        RC023_REGISTRY_ARTIFACT_ID,
        report,
    )
    _rc023_expect(path, "canonical", registry.get("canonical"), True, report)
    _rc023_expect(
        path,
        "class_catalog_ref",
        registry.get("class_catalog_ref"),
        RC023_CLASSES_ARTIFACT_ID,
        report,
    )
    _evaluate_rc023_completeness_rules(registry, report)
    repositories = registry.get("repositories")
    if not isinstance(repositories, list):
        _rc023_fail(
            path,
            "repositories",
            repositories,
            "must be a list of repository entries",
            report,
        )
        return
    pinned_count = sum(
        1
        for entry in repositories
        if not (
            isinstance(entry, dict)
            and ("birth_provenance" in entry or "organization_admission" in entry)
        )
    )
    if pinned_count != RC023_REPOSITORY_COUNT:
        _rc023_fail(
            path,
            "repositories",
            pinned_count,
            f"exactly {RC023_REPOSITORY_COUNT} pinned repositories are admitted "
            "(factory-born and organization-admitted entries are counted apart)",
            report,
        )
    factory_ids: set[str] = set()
    org_ids: set[str] = set()
    seen_ids: dict[str, int] = {}
    seen_coordinates: dict[tuple[str, str, str], int] = {}
    for index, entry in enumerate(repositories):
        field = f"repositories[{index}]"
        if not isinstance(entry, dict):
            _rc023_fail(
                path, field, entry, "repository entry must be a mapping", report
            )
            continue
        rid = entry.get("id")
        if not isinstance(rid, str) or not rid:
            _rc023_fail(
                path, f"{field}.id", rid, "repository id must be a string", report
            )
            continue
        field = f"repositories[{rid}]"
        seen_ids[rid] = seen_ids.get(rid, 0) + 1
        if "birth_provenance" in entry:
            factory_ids.add(rid)
            if rid in RC023_REPOSITORIES:
                _rc023_fail(
                    path,
                    f"{field}.birth_provenance",
                    rid,
                    "a pinned repository never carries factory birth provenance",
                    report,
                )
            for problem in rc023_factory_entry_problems(entry):
                _rc023_fail(
                    path,
                    f"{field}.birth_provenance",
                    rid,
                    f"factory-born entry: {problem}",
                    report,
                )
        if "organization_admission" in entry:
            org_ids.add(rid)
            if "birth_provenance" in entry:
                _rc023_fail(
                    path,
                    f"{field}.organization_admission",
                    rid,
                    "an entry is factory-born or organization-admitted, never both",
                    report,
                )
            if rid in RC023_REPOSITORIES:
                _rc023_fail(
                    path,
                    f"{field}.organization_admission",
                    rid,
                    "a pinned repository never carries an organization admission marker",
                    report,
                )
            for problem in rc023_org_entry_problems(entry):
                _rc023_fail(
                    path,
                    f"{field}.organization_admission",
                    rid,
                    f"organization-admitted entry: {problem}",
                    report,
                )
        coordinate = entry.get("coordinate")
        _rc023_check_id_fold(path, field, rid, coordinate, report)
        if not isinstance(coordinate, dict):
            _rc023_fail(
                path,
                f"{field}.coordinate",
                coordinate,
                "coordinate must be a mapping",
                report,
            )
        else:
            _rc023_expect(
                path,
                f"{field}.coordinate.provider",
                coordinate.get("provider"),
                RC023_PROVIDER,
                report,
            )
            _rc023_expect(
                path,
                f"{field}.coordinate.organization",
                coordinate.get("organization"),
                RC023_ORGANIZATION,
                report,
            )
            key = (
                str(coordinate.get("provider")),
                str(coordinate.get("organization")),
                str(coordinate.get("repository")),
            )
            seen_coordinates[key] = seen_coordinates.get(key, 0) + 1
            if rid in RC023_REPOSITORIES:
                _rc023_expect(
                    path,
                    f"{field}.coordinate.repository",
                    coordinate.get("repository"),
                    RC023_REPOSITORIES[rid],
                    report,
                )
        lifecycle = entry.get("lifecycle")
        if lifecycle not in RC023_LIFECYCLES:
            _rc023_fail(
                path,
                f"{field}.lifecycle",
                lifecycle,
                f"lifecycle must be one of {list(RC023_LIFECYCLES)}",
                report,
            )
        elif lifecycle != RC023_REPOSITORY_LIFECYCLES.get(rid, "current"):
            _rc023_fail(
                path,
                f"{field}.lifecycle",
                lifecycle,
                "lifecycle must be "
                f"{RC023_REPOSITORY_LIFECYCLES.get(rid, 'current')!r} in this release "
                "(a lifecycle change is a new admission decision)",
                report,
            )
        _rc023_expect(
            path, f"{field}.class_ref", entry.get("class_ref"), RC023_CLASS_ID, report
        )
    for rid, count in sorted(seen_ids.items()):
        if count > 1:
            _rc023_fail(
                path,
                f"repositories[{rid}].id",
                count,
                "repository id is registered more than once",
                report,
            )
        if (
            rid not in RC023_REPOSITORIES
            and rid not in factory_ids
            and rid not in org_ids
        ):
            _rc023_fail(
                path,
                f"repositories[{rid}].id",
                rid,
                "repository is not admitted by this release; admission is an explicit "
                "semantic decision, never inferred from a name, prefix, or hosting",
                report,
            )
    for rid in sorted(set(RC023_REPOSITORIES) - set(seen_ids)):
        _rc023_fail(
            path,
            f"repositories[{rid}].id",
            None,
            "admitted repository is missing from the registry",
            report,
        )
    for key, count in sorted(seen_coordinates.items()):
        if count > 1:
            _rc023_fail(
                path,
                "repositories[].coordinate",
                "/".join(key),
                "provider coordinate is registered more than once",
                report,
            )
    expected_coordinates = {
        (RC023_PROVIDER, RC023_ORGANIZATION, repo)
        for repo in RC023_REPOSITORIES.values()
    }
    for key in sorted(expected_coordinates - set(seen_coordinates)):
        _rc023_fail(
            path,
            "repositories[].coordinate",
            "/".join(key),
            "admitted coordinate is missing from the registry",
            report,
        )


def _rc023_check_id_fold(
    path: str, field: str, rid: str, coordinate: object, report: Report
) -> None:
    """Every id is the folding of its repository name (ADR-040).

    Memory derives namespace addresses from registry ids, so an id that does
    not follow from the coordinate is a second, hand-typed identity. The one
    exception is a grandfathered pre-rule id, which must keep its exact
    coordinate.
    """
    repository = coordinate.get("repository") if isinstance(coordinate, dict) else None
    if rid in RC023_GRANDFATHERED_IDS:
        if repository != RC023_GRANDFATHERED_IDS[rid]:
            _rc023_fail(
                path,
                f"{field}.id",
                rid,
                f"grandfathered id {rid!r} is reserved for repository "
                f"{RC023_GRANDFATHERED_IDS[rid]!r}",
                report,
            )
        return
    expected = rc023_factory_repository_id(repository)
    if expected != rid:
        _rc023_fail(
            path,
            f"{field}.id",
            rid,
            f"id must be the folding of repository {repository!r} "
            f"({expected!r}); only {sorted(RC023_GRANDFATHERED_IDS)} are grandfathered",
            report,
        )


def _evaluate_rc023_completeness_rules(registry: dict, report: Report) -> None:
    """The organization-completeness law v3.43.0 admits (ADR-040), pinned."""
    path = RC023_REGISTRY_PATH
    rules = registry.get("global_rules")
    if not isinstance(rules, dict):
        _rc023_fail(path, "global_rules", rules, "must be a mapping", report)
    else:
        if RC023_SUPERSEDED_GLOBAL_RULE in rules:
            _rc023_fail(
                path,
                f"global_rules.{RC023_SUPERSEDED_GLOBAL_RULE}",
                rules[RC023_SUPERSEDED_GLOBAL_RULE],
                "superseded by organization completeness (ADR-040); it must not "
                "coexist with organization_hosted_repositories_must_be_registered",
                report,
            )
        for key in RC023_REQUIRED_GLOBAL_RULES:
            _rc023_expect(path, f"global_rules.{key}", rules.get(key), True, report)
    block = registry.get("organization_completeness")
    _rc023_pinned(
        path, "organization_completeness", block, RC023_ORG_COMPLETENESS, report
    )
    fields = _mapping(block).get("organization_admission_fields")
    if not isinstance(fields, dict) or sorted(fields) != sorted(
        RC023_ORG_ADMISSION_KEYS
    ):
        _rc023_fail(
            path,
            "organization_completeness.organization_admission_fields",
            sorted(fields) if isinstance(fields, dict) else fields,
            f"must name exactly {sorted(RC023_ORG_ADMISSION_KEYS)}",
            report,
        )
    else:
        for key, expected in (
            ("basis", RC023_ORG_ADMISSION_BASIS),
            ("decision_record", RC023_ORG_ADMISSION_DECISION),
        ):
            _rc023_expect(
                path,
                f"organization_completeness.organization_admission_fields.{key}",
                fields.get(key),
                expected,
                report,
            )


def _evaluate_rc023(docs: dict[str, dict], report: Report) -> None:
    _evaluate_rc023_classes(docs, report)
    _evaluate_rc023_registry(docs, report)


def _check_rc023_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases = []

    def mutated() -> tuple[dict, dict, dict]:
        case = copy.deepcopy(docs)
        return (
            case,
            case[RC023_CLASSES_PATH],
            case[RC023_REGISTRY_PATH],
        )

    def add(label: str, case: dict, case_path: str, field_name: str) -> None:
        cases.append((label, case, case_path, field_name))

    def entry(registry: dict, rid: str) -> dict:
        found, _ = _unique_entry(registry["repositories"], "id", rid)
        assert found is not None
        return found

    cp, rp = RC023_CLASSES_PATH, RC023_REGISTRY_PATH
    cls_field = f"classes.{RC023_CLASS_KEY}"
    view_field = f"derived_views.{RC023_VIEW_KEY}"
    # Class catalog identity.
    case, catalog, _ = mutated()
    del case[cp]
    add("class catalog missing", case, cp, "file")
    for label, key, value in (
        ("class catalog schema wrong", "schema", "l9.repository-classes/v2"),
        (
            "class catalog artifact_id wrong",
            "artifact_id",
            "l9.repository-classes/global@2",
        ),
        ("class catalog not canonical", "canonical", False),
    ):
        case, catalog, _ = mutated()
        catalog[key] = value
        add(label, case, cp, key)
    case, catalog, _ = mutated()
    catalog["classes"] = []
    add("classes not a mapping", case, cp, "classes")
    case, catalog, _ = mutated()
    del catalog["classes"][RC023_CLASS_KEY]
    add("l9 class missing", case, cp, f"classes[{RC023_CLASS_ID}]")
    case, catalog, _ = mutated()
    catalog["classes"]["l9_again"] = copy.deepcopy(catalog["classes"][RC023_CLASS_KEY])
    add("l9 class duplicated", case, cp, f"classes[{RC023_CLASS_ID}]")
    case, catalog, _ = mutated()
    catalog["classes"]["org_auxiliary"] = {
        "id": "l9.repository-class/org-auxiliary@1",
        "status": "current",
        "organization_membership": "auxiliary",
    }
    add("unadmitted class defined beside l9", case, cp, "classes")
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["status"] = "retired"
    add("l9 class not current", case, cp, f"{cls_field}.status")
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["organization_membership"] = "auxiliary"
    add("l9 class membership wrong", case, cp, f"{cls_field}.organization_membership")
    for key, value in (
        ("namespace", "main"),
        ("membership", "optional"),
        ("membership_source", "repository_name"),
        ("consumer_may_not_independently_add_or_remove_members", False),
    ):
        case, catalog, _ = mutated()
        catalog["classes"][RC023_CLASS_KEY]["obligations"]["memory"][key] = value
        add(
            f"memory obligation {key} wrong",
            case,
            cp,
            f"{cls_field}.obligations.memory.{key}",
        )
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["obligations"]["memory"] = "l9"
    add("memory obligation not a mapping", case, cp, f"{cls_field}.obligations.memory")
    for key in ("projection_profile_required", "projection_profile_digest_required"):
        case, catalog, _ = mutated()
        catalog["classes"][RC023_CLASS_KEY]["obligations"]["projection"][key] = True
        add(
            f"projection obligation reintroduces {key}",
            case,
            cp,
            f"{cls_field}.obligations.projection.{key}",
        )
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["obligations"]["projection"][
        "compiler_receipt_required"
    ] = True
    add(
        "projection obligation reintroduces compiler_receipt_required",
        case,
        cp,
        f"{cls_field}.obligations.projection.compiler_receipt_required",
    )
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["obligations"]["projection"][
        "source_digest_required"
    ] = False
    add(
        "projection obligation drops source digest",
        case,
        cp,
        f"{cls_field}.obligations.projection.source_digest_required",
    )
    case, catalog, _ = mutated()
    del catalog["classes"][RC023_CLASS_KEY]["obligations"]["projection"][
        "provenance_required"
    ]
    add(
        "projection obligation missing provenance_required",
        case,
        cp,
        f"{cls_field}.obligations.projection.provenance_required",
    )
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["obligations"]["identity_materialization"] = {
        "actor_registry_ref": "l9.actor-registry/global@1"
    }
    add(
        "unadmitted obligation reintroduced",
        case,
        cp,
        f"{cls_field}.obligations.identity_materialization",
    )
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["prohibitions"].remove(
        "infer_repository_membership_from_repository_name"
    )
    add("prohibition dropped", case, cp, f"{cls_field}.prohibitions")
    case, catalog, _ = mutated()
    catalog["classes"][RC023_CLASS_KEY]["definition"] = (
        "Any repository hosted under Quantum-L9."
    )
    add("class definition rewritten", case, cp, f"{cls_field}.definition")
    case, catalog, _ = mutated()
    catalog["catalog_status"]["admitted_classes"].append(
        "l9.repository-class/org-auxiliary@1"
    )
    add(
        "unadmitted class listed as admitted",
        case,
        cp,
        "catalog_status.admitted_classes",
    )
    # Derived memory-namespace view.
    case, catalog, _ = mutated()
    catalog["derived_views"] = "l9_memory_namespace"
    add("derived views not a mapping", case, cp, "derived_views")
    case, catalog, _ = mutated()
    del catalog["derived_views"][RC023_VIEW_KEY]
    add("memory-namespace view missing", case, cp, f"derived_views[{RC023_VIEW_ID}]")
    case, catalog, _ = mutated()
    catalog["derived_views"]["again"] = copy.deepcopy(
        catalog["derived_views"][RC023_VIEW_KEY]
    )
    add("memory-namespace view duplicated", case, cp, f"derived_views[{RC023_VIEW_ID}]")
    case, catalog, _ = mutated()
    catalog["derived_views"]["l9_everything"] = {
        "id": "l9.repository-view/everything@1",
        "selector": {"class_ref": RC023_CLASS_ID},
        "output": {"namespace": "main", "authority_class": "derived"},
    }
    add("unrelated extra derived view", case, cp, "derived_views")
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["selector"]["class_ref"] = (
        "l9.repository-class/org-auxiliary@1"
    )
    add("view selects a different class", case, cp, f"{view_field}.selector.class_ref")
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["selector"]["lifecycle_in"] = ["current"]
    add(
        "view lifecycle selector narrowed",
        case,
        cp,
        f"{view_field}.selector.lifecycle_in",
    )
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["output"]["namespace"] = "default"
    add("view namespace wrong", case, cp, f"{view_field}.output.namespace")
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["output"]["authority_class"] = "canonical"
    add(
        "view claims canonical authority",
        case,
        cp,
        f"{view_field}.output.authority_class",
    )
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["output"]["preserve_fields"] = [
        "id",
        "coordinate",
    ]
    add("view drops preserved fields", case, cp, f"{view_field}.output.preserve_fields")
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["output"][
        "consumer_may_not_add_unregistered_members"
    ] = False
    add(
        "view allows consumer membership expansion",
        case,
        cp,
        f"{view_field}.output.consumer_may_not_add_unregistered_members",
    )
    case, catalog, _ = mutated()
    catalog["derived_views"][RC023_VIEW_KEY]["output"][
        "consumer_may_not_remove_required_members"
    ] = False
    add(
        "view allows consumer membership removal",
        case,
        cp,
        f"{view_field}.output.consumer_may_not_remove_required_members",
    )
    # Registry identity.
    case, _, registry = mutated()
    del case[rp]
    add("registry missing", case, rp, "file")
    for label, key, value in (
        ("registry schema wrong", "schema", "l9.repository-registry/v2"),
        (
            "registry artifact_id wrong",
            "artifact_id",
            "l9.repository-registry/global@2",
        ),
        ("registry not canonical", "canonical", False),
        (
            "registry class catalog ref wrong",
            "class_catalog_ref",
            "l9.repository-classes/global@2",
        ),
    ):
        case, _, registry = mutated()
        registry[key] = value
        add(label, case, rp, key)
    case, _, registry = mutated()
    registry["repositories"] = {"id": "dot-github"}
    add("repositories not a list", case, rp, "repositories")
    # Census pins.
    case, _, registry = mutated()
    registry["repositories"].append(
        {
            "id": "unadmitted-fixture",
            "coordinate": {
                "provider": "github",
                "organization": "Quantum-L9",
                "repository": "Unadmitted.Fixture",
            },
            "lifecycle": "current",
            "class_ref": RC023_CLASS_ID,
        }
    )
    add("extra repository admitted", case, rp, "repositories[unadmitted-fixture].id")
    case, _, registry = mutated()
    registry["repositories"].append(
        {
            "id": "l9-anything",
            "coordinate": {
                "provider": "github",
                "organization": "Quantum-L9",
                "repository": "l9-anything",
            },
            "lifecycle": "current",
            "class_ref": RC023_CLASS_ID,
        }
    )
    add(
        "l9-prefixed repository not admitted by name",
        case,
        rp,
        "repositories[l9-anything].id",
    )
    case, _, registry = mutated()
    registry["repositories"].remove(entry(registry, "l9-goose"))
    add("admitted repository missing", case, rp, "repositories[l9-goose].id")
    case, _, registry = mutated()
    entry(registry, "l9-ops-mcp")["coordinate"]["repository"] = "l9-ops-mcp"
    add(
        "coordinate case changed",
        case,
        rp,
        "repositories[l9-ops-mcp].coordinate.repository",
    )
    case, _, registry = mutated()
    entry(registry, "cursor-governance")["coordinate"]["repository"] = "Cursor-Gov"
    add(
        "coordinate renamed",
        case,
        rp,
        "repositories[cursor-governance].coordinate.repository",
    )
    case, _, registry = mutated()
    entry(registry, "l9-harness")["coordinate"]["organization"] = "quantum-l9"
    add(
        "organization case changed",
        case,
        rp,
        "repositories[l9-harness].coordinate.organization",
    )
    case, _, registry = mutated()
    entry(registry, "l9-harness")["coordinate"]["provider"] = "gitlab"
    add("provider changed", case, rp, "repositories[l9-harness].coordinate.provider")
    case, _, registry = mutated()
    entry(registry, "l9-harness")["coordinate"] = "Quantum-L9/l9-harness"
    add("coordinate not a mapping", case, rp, "repositories[l9-harness].coordinate")
    case, _, registry = mutated()
    registry["repositories"].append(copy.deepcopy(entry(registry, "l9-deploy")))
    add("repository id duplicated", case, rp, "repositories[l9-deploy].id")
    case, _, registry = mutated()
    duplicate = copy.deepcopy(entry(registry, "l9-deploy"))
    duplicate["id"] = "l9-deploy-again"
    registry["repositories"].append(duplicate)
    add("provider coordinate duplicated", case, rp, "repositories[].coordinate")
    case, _, registry = mutated()
    entry(registry, "l9-goose")["class_ref"] = "l9.repository-class/external-fork@1"
    add("wrong class", case, rp, "repositories[l9-goose].class_ref")
    case, _, registry = mutated()
    del entry(registry, "l9-wip")["class_ref"]
    add("class_ref missing", case, rp, "repositories[l9-wip].class_ref")
    case, _, registry = mutated()
    entry(registry, "l9-wip")["lifecycle"] = "archived"
    add("unrecognized lifecycle", case, rp, "repositories[l9-wip].lifecycle")
    case, _, registry = mutated()
    entry(registry, "l9-wip")["lifecycle"] = "retired"
    add("admitted repository not current", case, rp, "repositories[l9-wip].lifecycle")
    case, _, registry = mutated()
    entry(registry, "golden-repo")["lifecycle"] = "current"
    add(
        "retired repository made current",
        case,
        rp,
        "repositories[golden-repo].lifecycle",
    )
    # Organization completeness law (ADR-040).
    case, _, registry = mutated()
    registry["global_rules"][RC023_SUPERSEDED_GLOBAL_RULE] = True
    add(
        "superseded hosting rule reintroduced",
        case,
        rp,
        f"global_rules.{RC023_SUPERSEDED_GLOBAL_RULE}",
    )
    for key in (
        "organization_hosted_repositories_must_be_registered",
        "registry_membership_does_not_imply_constellation_participation",
        "registry_membership_does_not_imply_product_kind",
    ):
        case, _, registry = mutated()
        registry["global_rules"][key] = False
        add(f"global rule {key} false", case, rp, f"global_rules.{key}")
    case, _, registry = mutated()
    del registry["global_rules"]["every_entry_is_an_explicit_admission_decision"]
    add(
        "explicit admission rule dropped",
        case,
        rp,
        "global_rules.every_entry_is_an_explicit_admission_decision",
    )
    case, _, registry = mutated()
    del registry["organization_completeness"]
    add("completeness block missing", case, rp, "organization_completeness")
    for label, mutate, field_name in (
        (
            "completeness decision record wrong",
            lambda b: b.update(decision_record="ADR-039"),
            "organization_completeness.decision_record",
        ),
        (
            "completeness excludes archived repositories",
            lambda b: b["scope"].update(includes_archived_repositories=False),
            "organization_completeness.scope",
        ),
        (
            "completeness names another organization",
            lambda b: b["scope"].update(organization="quantum-l9"),
            "organization_completeness.scope",
        ),
        (
            "archived lifecycle not retired",
            lambda b: b.update(archived_repository_lifecycle="current"),
            "organization_completeness.archived_repository_lifecycle",
        ),
        (
            "admission fields drift",
            lambda b: b["organization_admission_fields"].pop("observed_at"),
            "organization_completeness.organization_admission_fields",
        ),
        (
            "admission basis drifts",
            lambda b: b["organization_admission_fields"].update(basis="hosting"),
            "organization_completeness.organization_admission_fields.basis",
        ),
    ):
        case, _, registry = mutated()
        mutate(registry["organization_completeness"])
        add(label, case, rp, field_name)
    case, _, registry = mutated()
    entry(registry, "gate-sdk")["id"] = "gate_sdk"
    add("id not folded from its name", case, rp, "repositories[gate_sdk].id")
    case, _, registry = mutated()
    registry["repositories"][0] = "dot-github"
    add("repository entry not a mapping", case, rp, "repositories[0]")
    case, _, registry = mutated()
    del registry["repositories"][0]["id"]
    add("repository id missing", case, rp, "repositories[0].id")
    # Factory-born entries (ADR-039). The positive shape is proven by
    # ops/test-register-birth.py; each mutation below must fail closed.
    factory_entry = {
        "id": "l9-fixture-node",
        "coordinate": {
            "provider": RC023_PROVIDER,
            "organization": RC023_ORGANIZATION,
            "repository": "l9-fixture-node",
        },
        "lifecycle": "current",
        "class_ref": RC023_CLASS_ID,
        "birth_provenance": {
            "factory": RC023_FACTORY,
            "receipt_schema": RC023_FACTORY_RECEIPT_SCHEMA,
            "receipt_digest": "sha256:" + "a" * 64,
            "root_commit": "b" * 40,
            "template_sha": "c" * 40,
            "template_version": "2.1.0",
            "org_policy_sha": "d" * 40,
            "birth_profile": "org_seeded_self_governed",
            "born_at": "2026-11-13T00:00:00Z",
        },
    }
    factory_field = "repositories[l9-fixture-node].birth_provenance"
    for label, mutate in (
        (
            "factory entry names another factory",
            lambda e: e["birth_provenance"].update(factory="Quantum-L9/l9-fork"),
        ),
        (
            "factory entry receipt digest malformed",
            lambda e: e["birth_provenance"].update(receipt_digest="a" * 64),
        ),
        (
            "factory entry receipt schema wrong",
            lambda e: e["birth_provenance"].update(
                receipt_schema="l9.birth-receipt/v2"
            ),
        ),
        (
            "factory entry root commit malformed",
            lambda e: e["birth_provenance"].update(root_commit="HEAD"),
        ),
        (
            "factory entry provenance key missing",
            lambda e: e["birth_provenance"].pop("template_sha"),
        ),
        (
            "factory entry unknown provenance key",
            lambda e: e["birth_provenance"].update(operator="igor"),
        ),
        (
            "factory entry provenance not a mapping",
            lambda e: e.update(birth_provenance="sha256:abc"),
        ),
        ("factory entry free-form id", lambda e: e.update(id="fixture")),
        ("factory entry unknown key", lambda e: e.update(product_admitted=True)),
    ):
        case, _, registry = mutated()
        candidate_entry = copy.deepcopy(factory_entry)
        mutate(candidate_entry)
        field_rid = candidate_entry["id"]
        registry["repositories"].append(candidate_entry)
        add(label, case, rp, factory_field.replace("l9-fixture-node", field_rid))
    case, _, registry = mutated()
    entry(registry, "l9-goose")["birth_provenance"] = copy.deepcopy(
        factory_entry["birth_provenance"]
    )
    add(
        "pinned entry claims factory provenance",
        case,
        rp,
        "repositories[l9-goose].birth_provenance",
    )
    for label, key, value, field_name in (
        (
            "factory entry not current",
            "lifecycle",
            "retired",
            "repositories[l9-fixture-node].lifecycle",
        ),
        (
            "factory entry wrong class",
            "class_ref",
            "l9.repository-class/external-fork@1",
            "repositories[l9-fixture-node].class_ref",
        ),
    ):
        case, _, registry = mutated()
        candidate_entry = copy.deepcopy(factory_entry)
        candidate_entry[key] = value
        registry["repositories"].append(candidate_entry)
        add(label, case, rp, field_name)
    case, _, registry = mutated()
    candidate_entry = copy.deepcopy(factory_entry)
    candidate_entry["id"] = "l9-deploy"
    candidate_entry["coordinate"]["repository"] = "l9-deploy"
    registry["repositories"].append(candidate_entry)
    add(
        "factory entry re-registers a pinned repository",
        case,
        rp,
        "repositories[l9-deploy].birth_provenance",
    )
    # Organization-admitted entries (ADR-040). The positive shape is proven by
    # ops/test-register-org-repository.py; each mutation must fail closed.
    org_entry = {
        "id": "org-fixture-repo",
        "coordinate": {
            "provider": RC023_PROVIDER,
            "organization": RC023_ORGANIZATION,
            "repository": "Org.Fixture_Repo",
        },
        "lifecycle": "current",
        "class_ref": RC023_CLASS_ID,
        "organization_admission": {
            "basis": RC023_ORG_ADMISSION_BASIS,
            "decision_record": RC023_ORG_ADMISSION_DECISION,
            "github_repository_id": 123456789,
            "observed_at": "2026-11-17T00:00:00Z",
        },
    }
    org_field = "repositories[org-fixture-repo].organization_admission"
    for label, mutate in (
        (
            "org entry wrong basis",
            lambda e: e["organization_admission"].update(basis="hosting"),
        ),
        (
            "org entry wrong decision record",
            lambda e: e["organization_admission"].update(decision_record="ADR-039"),
        ),
        (
            "org entry repository id not an integer",
            lambda e: e["organization_admission"].update(github_repository_id="1"),
        ),
        (
            "org entry repository id boolean",
            lambda e: e["organization_admission"].update(github_repository_id=True),
        ),
        (
            "org entry admission key missing",
            lambda e: e["organization_admission"].pop("observed_at"),
        ),
        (
            "org entry unknown admission key",
            lambda e: e["organization_admission"].update(product_kind="node"),
        ),
        (
            "org entry admission not a mapping",
            lambda e: e.update(organization_admission="ADR-040"),
        ),
        ("org entry unknown key", lambda e: e.update(product_kind="node")),
        (
            "org entry also claims factory birth",
            lambda e: e.update(
                birth_provenance=copy.deepcopy(factory_entry["birth_provenance"])
            ),
        ),
    ):
        case, _, registry = mutated()
        candidate_entry = copy.deepcopy(org_entry)
        mutate(candidate_entry)
        registry["repositories"].append(candidate_entry)
        add(label, case, rp, org_field)
    case, _, registry = mutated()
    candidate_entry = copy.deepcopy(org_entry)
    candidate_entry["id"] = "org-fixture"
    registry["repositories"].append(candidate_entry)
    add("org entry free-form id", case, rp, "repositories[org-fixture].id")
    case, _, registry = mutated()
    candidate_entry = copy.deepcopy(org_entry)
    candidate_entry["id"] = "dot-github"
    candidate_entry["coordinate"]["repository"] = "dot-github"
    registry["repositories"].append(candidate_entry)
    add("org entry takes a grandfathered id", case, rp, "repositories[dot-github].id")
    case, _, registry = mutated()
    entry(registry, "gate-sdk")["organization_admission"] = copy.deepcopy(
        org_entry["organization_admission"]
    )
    add(
        "pinned entry claims organization admission",
        case,
        rp,
        "repositories[gate-sdk].organization_admission",
    )
    case, _, registry = mutated()
    candidate_entry = copy.deepcopy(org_entry)
    candidate_entry["id"] = "l9-deploy"
    candidate_entry["coordinate"]["repository"] = "l9-deploy"
    registry["repositories"].append(candidate_entry)
    add(
        "org entry re-registers a pinned repository",
        case,
        rp,
        "repositories[l9-deploy].organization_admission",
    )
    for label, key, value, field_name in (
        (
            "org entry not current",
            "lifecycle",
            "retired",
            "repositories[org-fixture-repo].lifecycle",
        ),
        (
            "org entry wrong class",
            "class_ref",
            "l9.repository-class/external-fork@1",
            "repositories[org-fixture-repo].class_ref",
        ),
    ):
        case, _, registry = mutated()
        candidate_entry = copy.deepcopy(org_entry)
        candidate_entry[key] = value
        registry["repositories"].append(candidate_entry)
        add(label, case, rp, field_name)
    for label, candidate, case_path, field_name in cases:
        candidate_report = Report()
        try:
            _evaluate_rc023(candidate, candidate_report)
        except (AttributeError, KeyError, TypeError, ValueError) as error:
            # A malformed shape must be a located failure, never a crash.
            report.fail(
                "RC-023",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case raised {type(error).__name__} instead of failing closed",
            )
            continue
        prefix = f"FAIL RC-023 {case_path} {field_name}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-023",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {case_path} {field_name}",
            )
    if not any(
        f.startswith(f"FAIL RC-023 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-023-NEG",
            f"{len(cases)} repository class / registry closure negative cases fail "
            "closed at their intended field",
        )


def check_rc023(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc023(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-023",
            f"{RC023_CLASS_ID} is the single admitted repository class and its whole "
            "declaration matches the pinned bytes (current, memory namespace "
            f"{RC023_NAMESPACE}, membership required from the resolved class, projection "
            f"obligation naming no profile or compiler receipt); {RC023_VIEW_ID} selects it over current/superseded/retired and "
            f"derives namespace {RC023_NAMESPACE} preserving id, coordinate, lifecycle, "
            f"class_ref with no consumer membership expansion or removal; the registry "
            f"holds exactly the {RC023_REPOSITORY_COUNT} pinned repositories plus "
            "shape-checked factory-born and organization-admitted entries, with unique "
            "ids folded from their names (dot-github grandfathered), unique "
            "case-sensitive github/Quantum-L9 coordinates and their pinned lifecycles, "
            "every one assigned that class; the organization-completeness rules "
            "(ADR-040) supersede organization_hosting_does_not_imply_l9_membership",
        )
        _check_rc023_negative_cases(docs, report)


def check_rc006(docs: dict[str, dict], report: Report) -> None:
    registry_path = "semantics/canonical_sources.yaml"
    manifest_path = "semantics/generic_compiler_manifest.yaml"
    registry = docs.get(registry_path)
    manifest = docs.get(manifest_path)
    if registry is None or manifest is None:
        report.fail(
            "RC-006",
            registry_path if registry is None else manifest_path,
            "file",
            "-",
            "required ledger missing or unparsable",
        )
        return
    requires = manifest.get("requires")
    if not isinstance(requires, dict) or not isinstance(
        requires.get("semantic_catalogs"), list
    ):
        report.fail(
            "RC-006",
            manifest_path,
            "requires.semantic_catalogs",
            None,
            "generic compiler manifest declares no semantic catalog class",
        )
        return
    before = len(report.failures)
    registered = [
        str(s.get("path", "")).removeprefix("semantics/")
        for s in registry.get("sources") or []
        if isinstance(s, dict)
    ]
    expected = set(requires["semantic_catalogs"])
    for name in sorted(expected - set(registered)):
        report.fail(
            "RC-006",
            registry_path,
            "sources",
            f"semantics/{name}",
            "semantic catalog declared by the generic compiler manifest is not registered",
        )
    for name in sorted(set(registered) - expected):
        report.fail(
            "RC-006",
            registry_path,
            "sources",
            f"semantics/{name}",
            "registered source is not a semantic catalog of the generic compiler manifest",
        )
    classified: dict[str, list[str]] = {}
    for cls, names in requires.items():
        for name in names if isinstance(names, list) else []:
            classified.setdefault(str(name), []).append(str(cls))
    ledgers = {p.removeprefix("semantics/") for p in docs}
    # The manifest cannot require itself; it is the one self-reference exemption.
    manifest_name = manifest_path.removeprefix("semantics/")
    for name in sorted(ledgers - set(classified) - {manifest_name}):
        report.fail(
            "RC-006",
            manifest_path,
            "requires",
            f"semantics/{name}",
            "canonical ledger is not classified by the generic compiler manifest",
        )
    for name, classes in sorted(classified.items()):
        if len(classes) > 1:
            report.fail(
                "RC-006",
                manifest_path,
                "requires",
                f"semantics/{name}",
                f"ledger is classified more than once: {classes}",
            )
        elif name not in ledgers:
            report.fail(
                "RC-006",
                manifest_path,
                f"requires.{classes[0]}",
                f"semantics/{name}",
                "classified ledger does not exist",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-006",
            f"registry equals the {len(expected)} semantic catalogs of the generic compiler "
            f"manifest; the other {len(ledgers) - 1} ledgers are classified exactly once "
            "(the manifest itself is exempt)",
        )


def check_rc009(docs: dict[str, dict], report: Report) -> None:
    model_path = "semantics/artifact_model.yaml"
    model = docs.get(model_path)
    if model is None:
        report.fail(
            "RC-009", model_path, "file", "-", "artifact model missing or unparsable"
        )
        return
    required = ((model.get("artifacts") or {}).get("product_manifest") or {}).get(
        "required"
    )
    if not isinstance(required, list):
        report.fail(
            "RC-009",
            model_path,
            "artifacts.product_manifest.required",
            required,
            "required-field list missing",
        )
        return
    duplicates = sorted({f for f in required if required.count(f) > 1})
    for field in duplicates:
        report.fail(
            "RC-009",
            model_path,
            "artifacts.product_manifest.required",
            field,
            "required field is declared more than once",
        )
    if not duplicates:
        report.ok(
            "RC-009",
            f"ProductManifest declares {len(required)} required fields with no duplicates",
        )


# RC-024 Strategy semantic-root closure. Strategy must be independently defined
# without using strategy/strategic to define itself, and the current strategic
# semantic family must resolve through that root.
RC024_STRATEGY_DEFINITION = (
    "An integrated theory of intended change that identifies desired future conditions, causal beliefs about "
    "how relevant conditions and actions may influence those conditions, and chosen courses of action under uncertainty."
)
RC024_INTENT_DEFINITION = "The purpose supplied by an applicable authority that constrains what the current Strategy is intended to advance."
RC024_PLAN_DEFINITION = (
    "The authoritative maintained record of the current Strategy within a scope for which the Plan Keeper has "
    "been granted Strategic Authority."
)
RC024_AUTHORITY_DEFINITION = (
    "Explicitly granted authority to create, revise, or supersede the Strategy represented by the Strategic Plan "
    "within a bounded scope."
)
RC024_GHOSTS = {
    "maintained_strategic_direction",
    "revise_strategic_direction_within_explicitly_granted_strategic_authority",
    "revise_strategic_direction_beyond_granted_strategic_authority",
    "strategic_plan_owns_strategy_not_reality",
    "semantic_class: strategic_direction",
}


def _rc024_norm(value: object) -> str:
    return " ".join(str(value or "").split())


def _evaluate_rc024(docs: dict[str, dict], report: Report) -> None:
    cognition = _mapping(docs.get(STRATEGY_MODEL_PATH))
    concepts = _mapping(cognition.get("concepts"))
    strategy = _mapping(concepts.get("strategy"))
    root = _rc024_norm(strategy.get("definition"))
    if root != RC024_STRATEGY_DEFINITION:
        report.fail(
            "RC-024",
            STRATEGY_MODEL_PATH,
            "concepts.strategy.definition",
            strategy.get("definition"),
            "Strategy must match the admitted semantic-root definition",
        )
    if re.search(r"\bstrateg(?:y|ic)\b", root, flags=re.IGNORECASE):
        report.fail(
            "RC-024",
            STRATEGY_MODEL_PATH,
            "concepts.strategy.definition",
            strategy.get("definition"),
            "Strategy may not define itself using strategy or strategic",
        )

    intent = _mapping(concepts.get("strategic_intent"))
    if (
        _rc024_norm(intent.get("definition")) != RC024_INTENT_DEFINITION
        or intent.get("authority_ref") != "authority_model.yaml#strategic_authority"
    ):
        report.fail(
            "RC-024",
            STRATEGY_MODEL_PATH,
            "concepts.strategic_intent",
            intent,
            "Strategic Intent must constrain Strategy and resolve Strategic Authority",
        )

    plan = _mapping(concepts.get("strategic_plan"))
    if _rc024_norm(plan.get("definition")) != RC024_PLAN_DEFINITION:
        report.fail(
            "RC-024",
            STRATEGY_MODEL_PATH,
            "concepts.strategic_plan.definition",
            plan.get("definition"),
            "Strategic Plan must be the authoritative maintained record of current Strategy",
        )

    authority = _mapping(
        _mapping(docs.get(STRATEGY_AUTHORITY_PATH)).get("strategic_authority")
    )
    if (
        _rc024_norm(authority.get("definition")) != RC024_AUTHORITY_DEFINITION
        or authority.get("strategy_concept_ref")
        != "strategic_cognition_model.yaml#concepts.strategy"
    ):
        report.fail(
            "RC-024",
            STRATEGY_AUTHORITY_PATH,
            "strategic_authority",
            authority,
            "Strategic Authority must be explicit and resolve to the Strategy root",
        )
    if authority.get("grant_must_be_explicit") is not True:
        report.fail(
            "RC-024",
            STRATEGY_AUTHORITY_PATH,
            "strategic_authority.grant_must_be_explicit",
            authority.get("grant_must_be_explicit"),
            "Strategic Authority must be explicitly granted",
        )

    resolution = _mapping(
        _mapping(docs.get(STRATEGY_AUTHORITY_PATH)).get("strategic_cognition_authority")
    )
    if resolution.get("strategic_plan_authority_source") != "strategic_authority":
        report.fail(
            "RC-024",
            STRATEGY_AUTHORITY_PATH,
            "strategic_cognition_authority.strategic_plan_authority_source",
            resolution.get("strategic_plan_authority_source"),
            "Strategic Plan authority must resolve to Strategic Authority",
        )

    plan_model = _mapping(docs.get(PLAN_MODEL_PATH))
    reused = _mapping(plan_model.get("reused_concepts"))
    if reused.get("strategy") != {
        "concept_ref": "strategic_cognition_model.yaml#concepts.strategy",
        "owned_here": False,
    }:
        report.fail(
            "RC-024",
            PLAN_MODEL_PATH,
            "reused_concepts.strategy",
            reused.get("strategy"),
            "Strategic Plan content must reuse Strategy without ownership transfer",
        )

    vocab = _mapping(_mapping(docs.get(VOCABULARY_PATH)).get("terms"))
    expected = {
        "strategy": (RC024_STRATEGY_DEFINITION, "strategic_cognition_model.yaml"),
        "strategic_intent": (RC024_INTENT_DEFINITION, "strategic_cognition_model.yaml"),
        "strategic_plan": (RC024_PLAN_DEFINITION, "strategic_cognition_model.yaml"),
        "strategic_authority": (RC024_AUTHORITY_DEFINITION, "authority_model.yaml"),
    }
    for name, (definition, model_name) in expected.items():
        term = _mapping(vocab.get(name))
        if (
            _rc024_norm(term.get("definition")) != definition
            or term.get("detailed_model") != model_name
        ):
            report.fail(
                "RC-024",
                VOCABULARY_PATH,
                f"terms.{name}",
                term,
                "strategy-family vocabulary must mirror its canonical semantic owner",
            )

    serialized = "\n".join(
        (_rc024_norm(cognition), _rc024_norm(plan_model), _rc024_norm(vocab))
    )
    for ghost in sorted(RC024_GHOSTS):
        if ghost in serialized:
            report.fail(
                "RC-024",
                STRATEGY_MODEL_PATH,
                "ghost_semantics",
                ghost,
                "retired strategic-direction semantics must be absent from current canonical strategy ledgers",
            )


def _check_rc024_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases = []

    case = copy.deepcopy(docs)
    case[STRATEGY_MODEL_PATH]["concepts"]["strategy"]["definition"] = (
        "The strategic direction maintained by the Strategic Plan."
    )
    cases.append(
        (
            "circular Strategy definition",
            case,
            STRATEGY_MODEL_PATH,
            "concepts.strategy.definition",
        )
    )

    case = copy.deepcopy(docs)
    del case[STRATEGY_AUTHORITY_PATH]["strategic_authority"]
    cases.append(
        (
            "Strategic Authority removed",
            case,
            STRATEGY_AUTHORITY_PATH,
            "strategic_authority",
        )
    )

    case = copy.deepcopy(docs)
    case[STRATEGY_MODEL_PATH]["roles"][PLAN_KEEPER]["may"][0] = (
        "revise_strategic_direction_within_explicitly_granted_strategic_authority"
    )
    cases.append(
        (
            "ghost Plan Keeper permission restored",
            case,
            STRATEGY_MODEL_PATH,
            "ghost_semantics",
        )
    )

    case = copy.deepcopy(docs)
    del case[PLAN_MODEL_PATH]["reused_concepts"]["strategy"]
    cases.append(
        (
            "Strategic Plan detached from Strategy root",
            case,
            PLAN_MODEL_PATH,
            "reused_concepts.strategy",
        )
    )

    case = copy.deepcopy(docs)
    case[VOCABULARY_PATH]["terms"]["strategy"]["definition"] = (
        "A maintained strategic direction."
    )
    cases.append(
        (
            "vocabulary drifts from Strategy root",
            case,
            VOCABULARY_PATH,
            "terms.strategy",
        )
    )

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc024(candidate, candidate_report)
        prefix = f"FAIL RC-024 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-024",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )

    if not any(
        f.startswith(f"FAIL RC-024 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-024-NEG",
            f"{len(cases)} Strategy semantic-root negative cases fail closed for their intended reason",
        )


def check_rc024(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc024(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-024",
            "Strategy is a non-circular semantic root and Intent, Plan, Authority, Plan content, and vocabulary resolve through it without strategic-direction ghosts",
        )
        _check_rc024_negative_cases(docs, report)


# RC-025 Federated authority graphs + Strategic Plan Graph representation closure.
PLAN_GRAPH_SCHEMA_PATH = "semantics/strategic_plan_graph.schema.yaml"
PLAN_GRAPH_SCHEMA_ID = "l9.schema/strategic-plan-graph@1"
PLAN_GRAPH_SOURCE_ID = "l9.source/strategic-plan-graph-schema@1"
PLAN_GRAPH_SCOPE = "l9_global_strategic_plan_graph_schema"
FEDERATED_GRAPH_PATTERN_ID = "l9.pattern/federated-authority-graphs@1"
PLAN_GRAPH_REQUIRED = {
    "schema",
    "plan_ref",
    "revision_ref",
    "strategic_authority_ref",
    "scope",
    "strategic_intent_refs",
    "objective_refs",
    "nodes",
    "relations",
    "provenance",
    "graph_digest",
}
PLAN_GRAPH_NODE_KINDS = {
    "strategic_goal",
    "strategic_target",
    "strategic_hypothesis",
    "strategic_commitment",
}
PLAN_GRAPH_RELATION_KINDS = {
    "advances",
    "enables",
    "depends_on",
    "conflicts_with",
    "supersedes",
}
PLAN_GRAPH_FORBIDDEN_KEYS = {
    "confidence",
    "probability",
    "horizon",
    "duration",
    "date",
    "start_date",
    "end_date",
    "deadline",
    "budget",
    "priority",
    "resource_allocation",
    "owner_actor_id",
    "executor",
    "task",
    "campaign",
    "status",
    "progress",
    "progress_percentage",
    "affected_strategic_closure",
    "graphiti_id",
    "neo4j_id",
    "database_id",
}


def _rc025_pattern(docs: dict[str, dict], report: Report) -> None:
    patterns_doc = _mapping(docs.get("semantics/architecture_patterns.yaml"))
    matches = [
        item
        for item in _list(patterns_doc.get("patterns"))
        if _mapping(item).get("id") == FEDERATED_GRAPH_PATTERN_ID
    ]
    if len(matches) != 1:
        report.fail(
            "RC-025",
            "semantics/architecture_patterns.yaml",
            "patterns",
            len(matches),
            "federated authority graph pattern must exist exactly once",
        )
        return
    pattern = _mapping(matches[0])
    if pattern.get("class") != "projection":
        report.fail(
            "RC-025",
            "semantics/architecture_patterns.yaml",
            "pattern.class",
            pattern.get("class"),
            "federated authority graphs are a projection/composition pattern",
        )
    refs = _mapping(pattern.get("reference_model"))
    if (
        refs.get("authoritative_direction") != "downstream_to_upstream"
        or refs.get("reverse_traversal") != "derived_reverse_adjacency"
    ):
        report.fail(
            "RC-025",
            "semantics/architecture_patterns.yaml",
            "pattern.reference_model",
            refs,
            "reference direction must be downstream-to-upstream with derived reverse adjacency",
        )
    comp = _mapping(pattern.get("composition"))
    if (
        comp.get("profile_ref") != "l9.compose/consumer-view@1"
        or comp.get("output_authority_class") != "derived"
    ):
        report.fail(
            "RC-025",
            "semantics/architecture_patterns.yaml",
            "pattern.composition",
            comp,
            "cross-graph composition must reuse consumer-view and remain derived",
        )
    required_forbidden = {
        "mega_graph_becomes_canonical_authority",
        "cross_domain_reference_transfers_ownership",
        "upstream_authority_tracks_downstream_consumer_inventory",
        "composed_view_mutates_authoritative_sources",
        "graph_database_or_index_provider_becomes_semantic_owner",
        "unresolved_reference_is_silently_treated_as_resolved",
    }
    if not required_forbidden <= set(_list(pattern.get("forbidden"))):
        report.fail(
            "RC-025",
            "semantics/architecture_patterns.yaml",
            "pattern.forbidden",
            pattern.get("forbidden"),
            "federation anti-authority and fail-closed rules must remain explicit",
        )


def _rc025_schema(docs: dict[str, dict], report: Report) -> None:
    graph = _mapping(docs.get(PLAN_GRAPH_SCHEMA_PATH))
    if (
        graph.get("schema") != "l9.schema-definition/v1"
        or graph.get("artifact_id") != PLAN_GRAPH_SCHEMA_ID
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "identity",
            graph.get("artifact_id"),
            "Strategic Plan Graph schema identity must be canonical v1",
        )
    authority = _mapping(graph.get("authority"))
    if (
        graph.get("canonical") is not True
        or authority.get("owner") != STRATEGY_OWNER
        or authority.get("scope") != PLAN_GRAPH_SCOPE
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "authority",
            authority,
            "Strategic Plan Graph schema must be canonical and globally owned by .github",
        )
    if set(_list(graph.get("required"))) != PLAN_GRAPH_REQUIRED:
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "required",
            graph.get("required"),
            "Strategic Plan Graph top-level required fields must remain minimal and exact",
        )
    props = _mapping(graph.get("properties"))
    node = _mapping(_mapping(_mapping(props.get("nodes")).get("items")).get("fields"))
    kinds = set(_list(_mapping(node.get("kind")).get("enum")))
    if kinds != PLAN_GRAPH_NODE_KINDS:
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "properties.nodes.items.fields.kind.enum",
            sorted(kinds),
            "exactly the four admitted Plan-owned primitive kinds may be local nodes",
        )
    relation = _mapping(
        _mapping(_mapping(props.get("relations")).get("items")).get("fields")
    )
    relation_kinds = set(_list(_mapping(relation.get("relation")).get("enum")))
    if relation_kinds != PLAN_GRAPH_RELATION_KINDS:
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "properties.relations.items.fields.relation.enum",
            sorted(relation_kinds),
            "exactly the five admitted strategic relation kinds are representable",
        )
    if "strategy" in kinds:
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "properties.nodes.items.fields.kind.enum",
            "strategy",
            "Strategy is the integrated meaning of the graph, never a fifth node kind",
        )
    found = [
        path for path, key in _key_paths(graph) if key in PLAN_GRAPH_FORBIDDEN_KEYS
    ]
    if found:
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "forbidden_representation_keys",
            found,
            "v3.18 Plan Graph must not absorb deferred planning, execution, storage, or closure fields",
        )
    refs = _mapping(graph.get("reference_rules"))
    if (
        refs.get("external_references_remain_externally_owned") is not True
        or refs.get("reverse_adjacency_is_derived") is not True
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "reference_rules",
            refs,
            "external reference ownership and derived reverse adjacency must remain explicit",
        )
    if refs.get("unresolved_external_reference_result") != "unknown":
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "reference_rules.unresolved_external_reference_result",
            refs.get("unresolved_external_reference_result"),
            "unresolved external references must preserve Unknown",
        )
    constraints = _mapping(graph.get("relation_constraints"))
    all_rules = _mapping(constraints.get("all"))
    enables = _mapping(constraints.get("enables"))
    supersedes = _mapping(constraints.get("supersedes"))
    if (
        all_rules.get("at_least_one_endpoint_must_resolve_to_local_plan_node")
        is not True
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "relation_constraints.all",
            all_rules,
            "every strategic relation must touch at least one local Plan node",
        )
    if (
        enables.get("hypothesis_ref_required") is not True
        or enables.get("hypothesis_ref_must_resolve_to_local_kind")
        != "strategic_hypothesis"
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "relation_constraints.enables",
            enables,
            "enables must remain attributable to one local Strategic Hypothesis",
        )
    if (
        supersedes.get("source_must_resolve_to_local_plan_node") is not True
        or supersedes.get("target_must_resolve_to_same_primitive_kind") is not True
        or supersedes.get("target_may_resolve_to_prior_revision_same_plan_lineage")
        is not True
    ):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "relation_constraints.supersedes",
            supersedes,
            "supersedes must preserve same-kind Plan lineage across immutable revisions",
        )
    revisions = _mapping(graph.get("revision_rules"))
    required_revision_rules = {
        "graph_represents_exactly_one_plan_revision",
        "content_change_requires_new_revision_ref",
        "predecessor_when_present_must_reference_prior_revision_same_plan_lineage",
        "prior_revisions_remain_addressable",
        "historical_revision_content_is_immutable",
        "graph_digest_binds_exact_revision_content",
    }
    if not all(revisions.get(rule) is True for rule in required_revision_rules):
        report.fail(
            "RC-025",
            PLAN_GRAPH_SCHEMA_PATH,
            "revision_rules",
            revisions,
            "Plan revision identity, immutability, lineage, and digest binding must remain closed",
        )


def _rc025_registration(docs: dict[str, dict], report: Report) -> None:
    registry = _mapping(docs.get("semantics/canonical_sources.yaml"))
    entries = [
        item
        for item in _list(registry.get("sources"))
        if _mapping(item).get("id") == PLAN_GRAPH_SOURCE_ID
    ]
    if len(entries) != 1 or _mapping(entries[0]).get("path") != PLAN_GRAPH_SCHEMA_PATH:
        report.fail(
            "RC-025",
            "semantics/canonical_sources.yaml",
            "sources",
            entries,
            "Strategic Plan Graph schema must be registered exactly once as a canonical source",
        )
    manifest = _mapping(docs.get("semantics/generic_compiler_manifest.yaml"))
    requires = _mapping(manifest.get("requires"))
    semantic_catalogs = _list(requires.get("semantic_catalogs"))
    artifact_schemas = _list(requires.get("artifact_schemas"))
    filename = PLAN_GRAPH_SCHEMA_PATH.removeprefix("semantics/")
    if semantic_catalogs.count(filename) != 1:
        report.fail(
            "RC-025",
            "semantics/generic_compiler_manifest.yaml",
            "requires.semantic_catalogs",
            semantic_catalogs,
            "authoritative Strategic Plan Graph schema must be a semantic catalog exactly once",
        )
    if filename in artifact_schemas:
        report.fail(
            "RC-025",
            "semantics/generic_compiler_manifest.yaml",
            "requires.artifact_schemas",
            artifact_schemas,
            "authoritative Strategic Plan Graph schema must not be misclassified as compiler-output artifact schema",
        )


def _evaluate_rc025(docs: dict[str, dict], report: Report) -> None:
    _rc025_pattern(docs, report)
    _rc025_schema(docs, report)
    _rc025_registration(docs, report)


def _check_rc025_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases = []
    model = PLAN_GRAPH_SCHEMA_PATH
    pattern_path = "semantics/architecture_patterns.yaml"
    registry_path = "semantics/canonical_sources.yaml"
    manifest_path = "semantics/generic_compiler_manifest.yaml"

    def pattern(case):
        return next(
            item
            for item in case[pattern_path]["patterns"]
            if item.get("id") == FEDERATED_GRAPH_PATTERN_ID
        )

    case = copy.deepcopy(docs)
    case[model]["properties"]["nodes"]["items"]["fields"]["kind"]["enum"].append(
        "capability"
    )
    cases.append(
        (
            "fifth local primitive",
            case,
            model,
            "properties.nodes.items.fields.kind.enum",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["properties"]["relations"]["items"]["fields"]["relation"][
        "enum"
    ].append("causes")
    cases.append(
        (
            "sixth strategic relation",
            case,
            model,
            "properties.relations.items.fields.relation.enum",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["properties"]["nodes"]["items"]["fields"]["kind"]["enum"].append(
        "strategy"
    )
    cases.append(
        (
            "Strategy becomes local node",
            case,
            model,
            "properties.nodes.items.fields.kind.enum",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["required"].remove("strategic_authority_ref")
    cases.append(("authority ref becomes optional", case, model, "required"))
    case = copy.deepcopy(docs)
    case[model]["properties"]["confidence"] = {"type": "number"}
    cases.append(
        (
            "confidence leaks into Plan Graph",
            case,
            model,
            "forbidden_representation_keys",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["properties"]["affected_strategic_closure"] = {"type": "array"}
    cases.append(
        ("Affected Closure serialized", case, model, "forbidden_representation_keys")
    )
    case = copy.deepcopy(docs)
    case[model]["relation_constraints"]["all"][
        "at_least_one_endpoint_must_resolve_to_local_plan_node"
    ] = False
    cases.append(
        ("world graph relation permitted", case, model, "relation_constraints.all")
    )
    case = copy.deepcopy(docs)
    case[model]["relation_constraints"]["enables"]["hypothesis_ref_required"] = False
    cases.append(
        (
            "enables loses hypothesis attribution",
            case,
            model,
            "relation_constraints.enables",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["relation_constraints"]["enables"][
        "hypothesis_ref_must_resolve_to_local_kind"
    ] = "strategic_commitment"
    cases.append(
        (
            "enables attributed to wrong primitive",
            case,
            model,
            "relation_constraints.enables",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["relation_constraints"]["supersedes"][
        "target_must_resolve_to_same_primitive_kind"
    ] = False
    cases.append(
        (
            "cross-kind supersession allowed",
            case,
            model,
            "relation_constraints.supersedes",
        )
    )
    case = copy.deepcopy(docs)
    case[model]["reference_rules"]["external_references_remain_externally_owned"] = (
        False
    )
    cases.append(("external ownership absorbed", case, model, "reference_rules"))
    case = copy.deepcopy(docs)
    case[model]["reference_rules"]["unresolved_external_reference_result"] = "resolved"
    cases.append(
        (
            "Unknown coerced to resolved",
            case,
            model,
            "reference_rules.unresolved_external_reference_result",
        )
    )
    case = copy.deepcopy(docs)
    pattern(case)["composition"]["output_authority_class"] = "canonical"
    cases.append(
        ("management view becomes authority", case, pattern_path, "pattern.composition")
    )
    case = copy.deepcopy(docs)
    pattern(case)["reference_model"]["authoritative_direction"] = (
        "upstream_to_downstream"
    )
    cases.append(
        ("upstream tracks downstream", case, pattern_path, "pattern.reference_model")
    )
    case = copy.deepcopy(docs)
    case[manifest_path]["requires"]["semantic_catalogs"].remove(
        "strategic_plan_graph.schema.yaml"
    )
    case[manifest_path]["requires"]["artifact_schemas"].append(
        "strategic_plan_graph.schema.yaml"
    )
    cases.append(
        (
            "schema misclassified as compiler output",
            case,
            manifest_path,
            "requires.semantic_catalogs",
        )
    )
    case = copy.deepcopy(docs)
    case[registry_path]["sources"] = [
        x for x in case[registry_path]["sources"] if x.get("id") != PLAN_GRAPH_SOURCE_ID
    ]
    cases.append(("schema registration removed", case, registry_path, "sources"))

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc025(candidate, candidate_report)
        prefix = f"FAIL RC-025 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-025",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-025 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-025-NEG",
            f"{len(cases)} federation / Strategic Plan Graph negative cases fail closed for their intended reason",
        )


def check_rc025(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc025(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-025",
            "federated authority graphs preserve independent ownership and Strategic Plan Graph v1 admits only the minimal 4-node / 5-relation representation with authority, reference, causal-attribution, revision, and compiler-registration closure",
        )
        _check_rc025_negative_cases(docs, report)


# RC-026 Strategic planning cognition representation closure. These schemas
# freeze the Planner / Meta-Planner handoff without admitting runtime algorithms
# or allowing reasoning artifacts to acquire Strategic Authority.
AFFECTED_CLOSURE_SCHEMA_PATH = "semantics/affected_strategic_closure.schema.yaml"
PLANNING_EPISODE_SCHEMA_PATH = "semantics/strategic_planning_episode.schema.yaml"
PLAN_REVISION_CANDIDATE_SCHEMA_PATH = (
    "semantics/strategic_plan_revision_candidate.schema.yaml"
)
METACOG_ANALYSIS_SCHEMA_PATH = (
    "semantics/strategic_plan_metacognitive_analysis.schema.yaml"
)
STRATEGIC_COGNITION_MODEL_PATH = "semantics/strategic_cognition_model.yaml"
STRATEGIC_PLAN_MODEL_PATH = "semantics/strategic_plan_model.yaml"

RC026_SCHEMA_IDS = {
    AFFECTED_CLOSURE_SCHEMA_PATH: "l9.schema/affected-strategic-closure@1",
    PLANNING_EPISODE_SCHEMA_PATH: "l9.schema/strategic-planning-episode@1",
    PLAN_REVISION_CANDIDATE_SCHEMA_PATH: "l9.schema/strategic-plan-revision-candidate@1",
    METACOG_ANALYSIS_SCHEMA_PATH: "l9.schema/strategic-plan-metacognitive-analysis@1",
}
RC026_SOURCE_IDS = {
    AFFECTED_CLOSURE_SCHEMA_PATH: "l9.source/affected-strategic-closure-schema@1",
    PLANNING_EPISODE_SCHEMA_PATH: "l9.source/strategic-planning-episode-schema@1",
    PLAN_REVISION_CANDIDATE_SCHEMA_PATH: "l9.source/strategic-plan-revision-candidate-schema@1",
    METACOG_ANALYSIS_SCHEMA_PATH: "l9.source/strategic-plan-metacognitive-analysis-schema@1",
}
RC026_FILENAMES = [path.removeprefix("semantics/") for path in RC026_SCHEMA_IDS]


def _rc026_fields(node: object) -> dict:
    return _mapping(_mapping(node).get("fields"))


def _rc026_required(schema: dict) -> set[str]:
    return {item for item in _list(schema.get("required")) if isinstance(item, str)}


def _rc026_schema_identity(path: str, schema: dict, report: Report) -> None:
    expected_id = RC026_SCHEMA_IDS[path]
    if schema.get("schema") != "l9.schema-definition/v1":
        report.fail(
            "RC-026",
            path,
            "schema",
            schema.get("schema"),
            "schema-definition identity drift",
        )
    if schema.get("artifact_id") != expected_id:
        report.fail(
            "RC-026",
            path,
            "artifact_id",
            schema.get("artifact_id"),
            f"expected {expected_id}",
        )
    if schema.get("canonical") is not True:
        report.fail(
            "RC-026",
            path,
            "canonical",
            schema.get("canonical"),
            "planning cognition schema must remain canonical",
        )
    authority = _mapping(schema.get("authority"))
    if (
        authority.get("owner") != "Quantum-L9/.github"
        or authority.get("authority_class") != "canonical"
    ):
        report.fail(
            "RC-026",
            path,
            "authority",
            authority,
            "schema authority must remain canonical .github law",
        )


def _rc026_closure(docs: dict[str, dict], report: Report) -> None:
    path = AFFECTED_CLOSURE_SCHEMA_PATH
    schema = _mapping(docs.get(path))
    _rc026_schema_identity(path, schema, report)
    inst = _mapping(schema.get("instance_semantics"))
    if (
        inst.get("authority_class") != "derived"
        or inst.get("authoritative") is not False
        or inst.get("authority_effect") != "none"
    ):
        report.fail(
            "RC-026",
            path,
            "instance_semantics",
            inst,
            "Affected Closure must remain derived, non-authoritative, and effect-free",
        )
    required = _rc026_required(schema)
    expected = {
        "schema",
        "closure_ref",
        "plan_ref",
        "plan_revision_ref",
        "plan_graph_digest",
        "trigger_sources",
        "affected_plan_refs",
        "provenance",
        "closure_digest",
    }
    if required != expected:
        report.fail(
            "RC-026",
            path,
            "required",
            sorted(required),
            "Affected Closure required field set drifted",
        )
    rules = _mapping(schema.get("closure_rules"))
    required_rules = {
        "affected_refs_must_resolve_to_plan_owned_claims_in_bound_revision",
        "empty_closure_is_valid_when_no_plan_owned_claim_materially_depends_on_trigger",
        "unresolved_dependency_is_preserved_as_unknown",
        "closure_algorithm_is_not_defined_by_this_schema",
        "closure_result_is_invalidated_by_bound_plan_revision_or_trigger_digest_change",
    }
    if not all(rules.get(key) is True for key in required_rules):
        report.fail(
            "RC-026",
            path,
            "closure_rules",
            rules,
            "closure must remain bounded, Unknown-preserving, digest-bound, and algorithm-neutral",
        )
    semantic = set(_list(schema.get("semantic_rules")))
    needed = {
        "closure_does_not_decide_strategy",
        "closure_does_not_modify_or_invalidate_strategic_plan",
        "closure_does_not_mark_plan_claims_false_or_stale_automatically",
        "closure_does_not_transfer_truth_source_ownership",
    }
    if not needed <= semantic:
        report.fail(
            "RC-026",
            path,
            "semantic_rules",
            sorted(semantic),
            "Affected Closure anti-authority rules missing",
        )


def _rc026_episode(docs: dict[str, dict], report: Report) -> None:
    path = PLANNING_EPISODE_SCHEMA_PATH
    schema = _mapping(docs.get(path))
    _rc026_schema_identity(path, schema, report)
    inst = _mapping(schema.get("instance_semantics"))
    if (
        inst.get("authority_class") != "derived"
        or inst.get("authoritative") is not False
        or inst.get("authority_effect") != "none"
        or inst.get("producer_role") != "plan_keeper"
    ):
        report.fail(
            "RC-026",
            path,
            "instance_semantics",
            inst,
            "Planning Episode must remain Plan-Keeper-produced derived reasoning with zero authority effect",
        )
    required = _rc026_required(schema)
    expected = {
        "schema",
        "episode_ref",
        "plan_ref",
        "plan_revision_ref",
        "plan_graph_digest",
        "strategic_authority_ref",
        "strategic_intent_refs",
        "objective_refs",
        "current_meta_view",
        "trigger_sources",
        "workspace",
        "recommendation",
        "provenance",
        "episode_digest",
    }
    if required != expected:
        report.fail(
            "RC-026",
            path,
            "required",
            sorted(required),
            "Planning Episode required field set drifted",
        )
    props = _mapping(schema.get("properties"))
    workspace = _mapping(props.get("workspace"))
    workspace_required = set(_list(workspace.get("required")))
    expected_workspace = {
        "decision_question",
        "observations",
        "assumptions",
        "candidate_paths",
        "evaluations",
        "material_unknowns",
    }
    if workspace_required != expected_workspace:
        report.fail(
            "RC-026",
            path,
            "properties.workspace.required",
            sorted(workspace_required),
            "reasoning workspace partitions or material Unknown closure drifted",
        )
    wf = _rc026_fields(workspace)
    candidate_paths = _mapping(wf.get("candidate_paths"))
    cp_fields = _rc026_fields(_mapping(candidate_paths.get("items")))
    disposition = set(_list(_mapping(cp_fields.get("disposition")).get("enum")))
    if disposition != {"considered", "rejected", "recommended_for_candidate"}:
        report.fail(
            "RC-026",
            path,
            "properties.workspace.fields.candidate_paths.items.fields.disposition.enum",
            sorted(disposition),
            "candidate path disposition must never imply commitment",
        )
    evaluations = _mapping(wf.get("evaluations"))
    ev_fields = _rc026_fields(_mapping(evaluations.get("items")))
    ev_results = set(_list(_mapping(ev_fields.get("result")).get("enum")))
    if ev_results != {"favorable", "unfavorable", "mixed", "unknown"}:
        report.fail(
            "RC-026",
            path,
            "properties.workspace.fields.evaluations.items.fields.result.enum",
            sorted(ev_results),
            "evaluation result algebra drifted",
        )
    rec = _mapping(props.get("recommendation"))
    rf = _rc026_fields(rec)
    outcomes = set(_list(_mapping(rf.get("outcome")).get("enum")))
    if outcomes != {"retain_current_plan", "propose_revision", "unresolved"}:
        report.fail(
            "RC-026",
            path,
            "properties.recommendation.fields.outcome.enum",
            sorted(outcomes),
            "Planning Episode recommendation outcomes drifted",
        )
    authority_effect = _mapping(rf.get("authority_effect")).get("const")
    if authority_effect != "none":
        report.fail(
            "RC-026",
            path,
            "properties.recommendation.fields.authority_effect",
            authority_effect,
            "recommendation may not create strategic authority",
        )
    rules = _mapping(schema.get("workspace_rules"))
    required_rules = {
        "observations_reference_sources_but_do_not_take_truth_ownership",
        "assumptions_are_provisional_reasoning_objects_not_plan_owned_beliefs",
        "candidate_paths_are_not_strategic_commitments",
        "evaluations_do_not_create_objective_or_evidence_authority",
        "recommendation_is_not_a_strategic_decision",
        "propose_revision_outcome_requires_separate_revision_candidate_artifact",
        "changed_bound_input_digest_invalidates_episode_currentness",
    }
    if not all(rules.get(key) is True for key in required_rules):
        report.fail(
            "RC-026",
            path,
            "workspace_rules",
            rules,
            "Planning Episode workspace / Strategy boundary drifted",
        )


def _rc026_candidate(docs: dict[str, dict], report: Report) -> None:
    path = PLAN_REVISION_CANDIDATE_SCHEMA_PATH
    schema = _mapping(docs.get(path))
    _rc026_schema_identity(path, schema, report)
    inst = _mapping(schema.get("instance_semantics"))
    if (
        inst.get("authority_class") != "candidate"
        or inst.get("authoritative") is not False
        or inst.get("authority_effect") != "none_until_admitted"
        or inst.get("producer_role") != "plan_keeper"
    ):
        report.fail(
            "RC-026",
            path,
            "instance_semantics",
            inst,
            "Revision Candidate must remain non-authoritative candidate output from Plan Keeper",
        )
    required = _rc026_required(schema)
    expected = {
        "schema",
        "candidate_ref",
        "plan_ref",
        "predecessor",
        "proposed_graph",
        "reasoning_episode",
        "strategic_authority_ref",
        "rationale_refs",
        "provenance",
        "candidate_digest",
    }
    if required != expected:
        report.fail(
            "RC-026",
            path,
            "required",
            sorted(required),
            "Revision Candidate required field set drifted",
        )
    props = _mapping(schema.get("properties"))
    pg = _mapping(props.get("proposed_graph"))
    pg_fields = _rc026_fields(pg)
    schema_ref = _mapping(pg_fields.get("schema_ref")).get("const")
    if schema_ref != "l9.schema/strategic-plan-graph@1":
        report.fail(
            "RC-026",
            path,
            "properties.proposed_graph.fields.schema_ref",
            schema_ref,
            "proposed graph must bind canonical Strategic Plan Graph schema",
        )
    if set(_list(pg.get("required"))) != {"ref", "schema_ref", "digest"}:
        report.fail(
            "RC-026",
            path,
            "properties.proposed_graph.required",
            pg.get("required"),
            "proposed graph exact ref/schema/digest binding required",
        )
    rules = _mapping(schema.get("candidate_rules"))
    required_rules = {
        "proposed_graph_must_conform_to_strategic_plan_graph_schema",
        "proposed_graph_plan_ref_must_equal_candidate_plan_ref",
        "proposed_graph_predecessor_must_bind_exact_predecessor",
        "predecessor_must_be_current_at_admission_or_admission_fails_closed",
        "admission_must_bind_candidate_digest_and_proposed_graph_digest",
        "candidate_change_requires_new_authority_decision",
        "proposed_graph_change_requires_new_authority_decision",
        "candidate_may_be_rejected_without_mutating_current_plan",
    }
    if not all(rules.get(key) is True for key in required_rules):
        report.fail(
            "RC-026",
            path,
            "candidate_rules",
            rules,
            "candidate digest/admission/predecessor closure drifted",
        )
    semantic = set(_list(schema.get("semantic_rules")))
    needed = {
        "revision_candidate_is_candidate_not_strategy",
        "revision_candidate_does_not_self_admit",
        "revision_candidate_does_not_modify_strategic_plan",
        "admission_is_external_to_candidate_artifact",
        "authorization_must_bind_exact_candidate_and_proposed_graph_digests",
    }
    if not needed <= semantic:
        report.fail(
            "RC-026",
            path,
            "semantic_rules",
            sorted(semantic),
            "candidate anti-self-admission / anti-mutation rules missing",
        )


def _rc026_meta(docs: dict[str, dict], report: Report) -> None:
    path = METACOG_ANALYSIS_SCHEMA_PATH
    schema = _mapping(docs.get(path))
    _rc026_schema_identity(path, schema, report)
    inst = _mapping(schema.get("instance_semantics"))
    if (
        inst.get("authority_class") != "derived"
        or inst.get("authoritative") is not False
        or inst.get("output_authority") != "advisory"
        or inst.get("authority_effect") != "none"
        or inst.get("producer_role") != "strategic_plan_metacognitive_reasoner"
    ):
        report.fail(
            "RC-026",
            path,
            "instance_semantics",
            inst,
            "Metacognitive Analysis must remain derived, advisory, and non-authoritative",
        )
    required = _rc026_required(schema)
    expected = {
        "schema",
        "analysis_ref",
        "plan_ref",
        "subject_episodes",
        "plan_revision_refs",
        "outcome_evidence_refs",
        "findings",
        "patterns",
        "lessons",
        "provenance",
        "analysis_digest",
    }
    if required != expected:
        report.fail(
            "RC-026",
            path,
            "required",
            sorted(required),
            "Metacognitive Analysis required field set drifted",
        )
    props = _mapping(schema.get("properties"))
    findings = _mapping(props.get("findings"))
    f_fields = _rc026_fields(_mapping(findings.get("items")))
    finding_kinds = set(_list(_mapping(f_fields.get("kind")).get("enum")))
    expected_findings = {
        "reasoning_strength",
        "reasoning_failure",
        "expectation_outcome_mismatch",
        "revision_pattern",
        "unknown",
    }
    if finding_kinds != expected_findings:
        report.fail(
            "RC-026",
            path,
            "properties.findings.items.fields.kind.enum",
            sorted(finding_kinds),
            "metacognitive findings must remain reasoning-focused",
        )
    patterns = _mapping(props.get("patterns"))
    p_fields = _rc026_fields(_mapping(patterns.get("items")))
    pattern_kinds = set(_list(_mapping(p_fields.get("kind")).get("enum")))
    expected_patterns = {
        "recurring_reasoning_strength",
        "recurring_reasoning_failure",
        "recurring_expectation_outcome_pattern",
        "unknown",
    }
    if pattern_kinds != expected_patterns:
        report.fail(
            "RC-026",
            path,
            "properties.patterns.items.fields.kind.enum",
            sorted(pattern_kinds),
            "metacognitive patterns must remain reasoning-focused",
        )
    lessons = _mapping(props.get("lessons"))
    l_fields = _rc026_fields(_mapping(lessons.get("items")))
    lesson_effect = _mapping(l_fields.get("authority_effect")).get("const")
    if lesson_effect != "none":
        report.fail(
            "RC-026",
            path,
            "properties.lessons.items.fields.authority_effect",
            lesson_effect,
            "planning cognition lesson must remain advisory",
        )
    rules = _mapping(schema.get("analysis_rules"))
    required_rules = {
        "findings_must_trace_to_exact_episode_revision_or_evidence_refs",
        "recurring_pattern_requires_multiple_occurrence_refs",
        "lessons_must_trace_to_findings_patterns_or_exact_source_refs",
        "lesson_is_advisory_input_to_plan_keeper_only",
        "metacognitive_analysis_cannot_modify_or_supersede_strategic_plan",
        "metacognitive_analysis_cannot_grant_strategic_authority",
        "metacognitive_analysis_cannot_reinterpret_external_evidence_as_owned_truth",
        "metacognitive_analysis_is_not_universal_metacognitive_authority",
    }
    if not all(rules.get(key) is True for key in required_rules):
        report.fail(
            "RC-026",
            path,
            "analysis_rules",
            rules,
            "Meta-Planner advisory / ownership boundary drifted",
        )


def _rc026_semantic_anchors(docs: dict[str, dict], report: Report) -> None:
    cognition = _mapping(docs.get(STRATEGIC_COGNITION_MODEL_PATH))
    artifacts = _mapping(cognition.get("reasoning_artifacts"))
    expected = {
        "strategic_planning_episode": "l9.schema/strategic-planning-episode@1",
        "strategic_plan_revision_candidate": "l9.schema/strategic-plan-revision-candidate@1",
        "strategic_plan_metacognitive_analysis": "l9.schema/strategic-plan-metacognitive-analysis@1",
    }
    for name, schema_ref in expected.items():
        item = _mapping(artifacts.get(name))
        if item.get("schema_ref") != schema_ref:
            report.fail(
                "RC-026",
                STRATEGIC_COGNITION_MODEL_PATH,
                f"reasoning_artifacts.{name}.schema_ref",
                item.get("schema_ref"),
                f"expected {schema_ref}",
            )
    plan_keeper = _mapping(_mapping(cognition.get("roles")).get("plan_keeper"))
    may = set(_list(plan_keeper.get("may")))
    if (
        not {
            "emit_strategic_planning_episode",
            "emit_strategic_plan_revision_candidate",
        }
        <= may
    ):
        report.fail(
            "RC-026",
            STRATEGIC_COGNITION_MODEL_PATH,
            "roles.plan_keeper.may",
            sorted(may),
            "Plan Keeper must own emission of planning episode and revision candidate",
        )
    meta = _mapping(
        _mapping(cognition.get("roles")).get("strategic_plan_metacognitive_reasoner")
    )
    meta_may = set(_list(meta.get("may")))
    if "emit_strategic_plan_metacognitive_analysis" not in meta_may:
        report.fail(
            "RC-026",
            STRATEGIC_COGNITION_MODEL_PATH,
            "roles.strategic_plan_metacognitive_reasoner.may",
            sorted(meta_may),
            "Meta-Planner must own its analysis output",
        )
    plan = _mapping(docs.get(STRATEGIC_PLAN_MODEL_PATH))
    closure = _mapping(
        _mapping(plan.get("reasoning_concepts")).get("affected_strategic_closure")
    )
    if (
        closure.get("representation_schema_ref")
        != "l9.schema/affected-strategic-closure@1"
        or closure.get("authority_class") != "derived"
        or closure.get("authoritative") is not False
        or closure.get("representation_does_not_define_closure_algorithm") is not True
    ):
        report.fail(
            "RC-026",
            STRATEGIC_PLAN_MODEL_PATH,
            "reasoning_concepts.affected_strategic_closure",
            closure,
            "Affected Strategic Closure semantic owner must bind derived schema while deferring algorithm",
        )


def _rc026_registration(docs: dict[str, dict], report: Report) -> None:
    registry_path = "semantics/canonical_sources.yaml"
    registry = _mapping(docs.get(registry_path))
    sources = _list(registry.get("sources"))
    for path, source_id in RC026_SOURCE_IDS.items():
        entries = [item for item in sources if _mapping(item).get("id") == source_id]
        if len(entries) != 1 or _mapping(entries[0]).get("path") != path:
            report.fail(
                "RC-026",
                registry_path,
                "sources",
                entries,
                f"{source_id} must register {path} exactly once",
            )
    manifest_path = "semantics/generic_compiler_manifest.yaml"
    manifest = _mapping(docs.get(manifest_path))
    requires = _mapping(manifest.get("requires"))
    semantic_catalogs = _list(requires.get("semantic_catalogs"))
    artifact_schemas = _list(requires.get("artifact_schemas"))
    for filename in RC026_FILENAMES:
        if semantic_catalogs.count(filename) != 1:
            report.fail(
                "RC-026",
                manifest_path,
                "requires.semantic_catalogs",
                semantic_catalogs,
                f"{filename} must be consumed exactly once as a semantic catalog",
            )
        if filename in artifact_schemas:
            report.fail(
                "RC-026",
                manifest_path,
                "requires.artifact_schemas",
                artifact_schemas,
                f"{filename} must not be misclassified as compiler-output artifact schema",
            )


def _evaluate_rc026(docs: dict[str, dict], report: Report) -> None:
    _rc026_closure(docs, report)
    _rc026_episode(docs, report)
    _rc026_candidate(docs, report)
    _rc026_meta(docs, report)
    _rc026_semantic_anchors(docs, report)
    _rc026_registration(docs, report)


def _check_rc026_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases = []

    case = copy.deepcopy(docs)
    case[AFFECTED_CLOSURE_SCHEMA_PATH]["instance_semantics"]["authority_class"] = (
        "canonical"
    )
    cases.append(
        (
            "closure authority inflation",
            case,
            AFFECTED_CLOSURE_SCHEMA_PATH,
            "instance_semantics",
        )
    )

    case = copy.deepcopy(docs)
    case[AFFECTED_CLOSURE_SCHEMA_PATH]["closure_rules"][
        "closure_algorithm_is_not_defined_by_this_schema"
    ] = False
    cases.append(
        (
            "closure algorithm capture",
            case,
            AFFECTED_CLOSURE_SCHEMA_PATH,
            "closure_rules",
        )
    )

    case = copy.deepcopy(docs)
    case[AFFECTED_CLOSURE_SCHEMA_PATH]["semantic_rules"].remove(
        "closure_does_not_modify_or_invalidate_strategic_plan"
    )
    cases.append(
        (
            "closure Plan mutation permission",
            case,
            AFFECTED_CLOSURE_SCHEMA_PATH,
            "semantic_rules",
        )
    )

    case = copy.deepcopy(docs)
    case[PLANNING_EPISODE_SCHEMA_PATH]["instance_semantics"]["authority_class"] = (
        "canonical"
    )
    cases.append(
        (
            "Planning Episode authority inflation",
            case,
            PLANNING_EPISODE_SCHEMA_PATH,
            "instance_semantics",
        )
    )

    case = copy.deepcopy(docs)
    case[PLANNING_EPISODE_SCHEMA_PATH]["properties"]["recommendation"]["fields"][
        "authority_effect"
    ]["const"] = "strategic"
    cases.append(
        (
            "Planning Episode recommendation authority inflation",
            case,
            PLANNING_EPISODE_SCHEMA_PATH,
            "properties.recommendation.fields.authority_effect",
        )
    )

    case = copy.deepcopy(docs)
    case[PLANNING_EPISODE_SCHEMA_PATH]["properties"]["workspace"]["fields"][
        "candidate_paths"
    ]["items"]["fields"]["disposition"]["enum"].append("committed")
    cases.append(
        (
            "candidate path silently becomes commitment",
            case,
            PLANNING_EPISODE_SCHEMA_PATH,
            "properties.workspace.fields.candidate_paths.items.fields.disposition.enum",
        )
    )

    case = copy.deepcopy(docs)
    case[PLANNING_EPISODE_SCHEMA_PATH]["properties"]["workspace"]["required"].remove(
        "material_unknowns"
    )
    cases.append(
        (
            "material Unknown becomes optional",
            case,
            PLANNING_EPISODE_SCHEMA_PATH,
            "properties.workspace.required",
        )
    )

    case = copy.deepcopy(docs)
    case[STRATEGIC_COGNITION_MODEL_PATH]["reasoning_artifacts"][
        "strategic_planning_episode"
    ]["schema_ref"] = "l9.schema/other@1"
    cases.append(
        (
            "Planning Episode semantic-owner schema drift",
            case,
            STRATEGIC_COGNITION_MODEL_PATH,
            "reasoning_artifacts.strategic_planning_episode.schema_ref",
        )
    )

    case = copy.deepcopy(docs)
    case[PLAN_REVISION_CANDIDATE_SCHEMA_PATH]["instance_semantics"][
        "authority_class"
    ] = "canonical"
    cases.append(
        (
            "Revision Candidate authority inflation",
            case,
            PLAN_REVISION_CANDIDATE_SCHEMA_PATH,
            "instance_semantics",
        )
    )

    case = copy.deepcopy(docs)
    case[PLAN_REVISION_CANDIDATE_SCHEMA_PATH]["properties"]["proposed_graph"]["fields"][
        "schema_ref"
    ]["const"] = "l9.schema/other@1"
    cases.append(
        (
            "proposed graph schema drift",
            case,
            PLAN_REVISION_CANDIDATE_SCHEMA_PATH,
            "properties.proposed_graph.fields.schema_ref",
        )
    )

    case = copy.deepcopy(docs)
    case[PLAN_REVISION_CANDIDATE_SCHEMA_PATH]["candidate_rules"][
        "admission_must_bind_candidate_digest_and_proposed_graph_digest"
    ] = False
    cases.append(
        (
            "admission loses proposed graph digest binding",
            case,
            PLAN_REVISION_CANDIDATE_SCHEMA_PATH,
            "candidate_rules",
        )
    )

    case = copy.deepcopy(docs)
    case[PLAN_REVISION_CANDIDATE_SCHEMA_PATH]["semantic_rules"].remove(
        "revision_candidate_does_not_self_admit"
    )
    cases.append(
        (
            "candidate self-admission semantics",
            case,
            PLAN_REVISION_CANDIDATE_SCHEMA_PATH,
            "semantic_rules",
        )
    )

    case = copy.deepcopy(docs)
    case[METACOG_ANALYSIS_SCHEMA_PATH]["instance_semantics"]["output_authority"] = (
        "canonical"
    )
    cases.append(
        (
            "Meta-Planner output authority inflation",
            case,
            METACOG_ANALYSIS_SCHEMA_PATH,
            "instance_semantics",
        )
    )

    case = copy.deepcopy(docs)
    case[METACOG_ANALYSIS_SCHEMA_PATH]["properties"]["lessons"]["items"]["fields"][
        "authority_effect"
    ]["const"] = "strategic"
    cases.append(
        (
            "metacognitive lesson authority inflation",
            case,
            METACOG_ANALYSIS_SCHEMA_PATH,
            "properties.lessons.items.fields.authority_effect",
        )
    )

    case = copy.deepcopy(docs)
    case[METACOG_ANALYSIS_SCHEMA_PATH]["properties"]["findings"]["items"]["fields"][
        "kind"
    ]["enum"].append("strategic_decision")
    cases.append(
        (
            "metacognitive strategic-decision category",
            case,
            METACOG_ANALYSIS_SCHEMA_PATH,
            "properties.findings.items.fields.kind.enum",
        )
    )

    case = copy.deepcopy(docs)
    case[METACOG_ANALYSIS_SCHEMA_PATH]["analysis_rules"][
        "metacognitive_analysis_cannot_modify_or_supersede_strategic_plan"
    ] = False
    cases.append(
        (
            "metacognitive Plan mutation permission",
            case,
            METACOG_ANALYSIS_SCHEMA_PATH,
            "analysis_rules",
        )
    )

    case = copy.deepcopy(docs)
    case[STRATEGIC_PLAN_MODEL_PATH]["reasoning_concepts"]["affected_strategic_closure"][
        "representation_schema_ref"
    ] = "l9.schema/other@1"
    cases.append(
        (
            "Affected Closure semantic-owner schema drift",
            case,
            STRATEGIC_PLAN_MODEL_PATH,
            "reasoning_concepts.affected_strategic_closure",
        )
    )

    case = copy.deepcopy(docs)
    source_id = RC026_SOURCE_IDS[AFFECTED_CLOSURE_SCHEMA_PATH]
    case["semantics/canonical_sources.yaml"]["sources"] = [
        x
        for x in case["semantics/canonical_sources.yaml"]["sources"]
        if x.get("id") != source_id
    ]
    cases.append(
        (
            "canonical registration loss",
            case,
            "semantics/canonical_sources.yaml",
            "sources",
        )
    )

    case = copy.deepcopy(docs)
    filename = "strategic_planning_episode.schema.yaml"
    case["semantics/generic_compiler_manifest.yaml"]["requires"][
        "semantic_catalogs"
    ].remove(filename)
    case["semantics/generic_compiler_manifest.yaml"]["requires"][
        "artifact_schemas"
    ].append(filename)
    cases.append(
        (
            "compiler schema misclassification",
            case,
            "semantics/generic_compiler_manifest.yaml",
            "requires.semantic_catalogs",
        )
    )

    case = copy.deepcopy(docs)
    case[STRATEGIC_COGNITION_MODEL_PATH]["reasoning_artifacts"][
        "strategic_plan_metacognitive_analysis"
    ]["schema_ref"] = "l9.schema/other@1"
    cases.append(
        (
            "Meta-Planner semantic-owner schema drift",
            case,
            STRATEGIC_COGNITION_MODEL_PATH,
            "reasoning_artifacts.strategic_plan_metacognitive_analysis.schema_ref",
        )
    )

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc026(candidate, candidate_report)
        prefix = f"FAIL RC-026 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-026",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-026 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-026-NEG",
            f"{len(cases)} Strategic Planning cognition negative cases fail closed for their intended reason",
        )


def check_rc026(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc026(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-026",
            "Planner / Meta-Planner cognitive interfaces preserve exact source coordinates, workspace/Strategy separation, candidate admission binding, Meta-Planner advisory authority, semantic-owner anchors, and compiler/registry closure",
        )
        _check_rc026_negative_cases(docs, report)


# RC-027 cross-ledger reference closure. The byte-digest checks (SC-008,
# RC-001, RC-002, RC-011) are regenerated at every release, so a dangling
# contract or invariant reference introduced inside a release PR used to pass:
# no check resolved the references themselves (RC-017 pins only the validation
# contract's own invariants). RC-027 resolves the two typed reference lists a
# ledger may carry: ``contracts[*].source_invariants`` against invariants.yaml,
# and ``governed_by.contracts`` / ``governed_by.invariants`` against the two
# canonical catalogs. Anchor-form references (``<ledger>.yaml#path``) stay with
# the checks that pin them (RC-024 .. RC-026).
GOVERNED_BY_FIELD = "governed_by"
RC027_PROBE_CONTRACT_LEDGER = "semantics/product_kinds.yaml"
RC027_PROBE_INVARIANT_LEDGER = "semantics/strategic_plan_model.yaml"


def _rc027_declared_ids(
    docs: dict[str, dict], path: str, collection: str, report: Report
) -> set[str]:
    """Ids declared exactly once in ``path`` ``collection``.

    A missing or duplicate id is reported here: a reference can only resolve
    to exactly one canonical entry, so an ambiguous coordinate is a closure
    failure, not a resolved one.
    """
    declared: set[str] = set()
    for index, entry in enumerate(_list(_mapping(docs.get(path)).get(collection))):
        entry_id = _mapping(entry).get("id")
        label = f"{collection}[{index}].id"
        if not isinstance(entry_id, str) or not entry_id:
            report.fail(
                "RC-027",
                path,
                label,
                entry_id,
                "catalog entry declares no string id; no reference can resolve to it",
            )
        elif entry_id in declared:
            report.fail(
                "RC-027",
                path,
                label,
                entry_id,
                "duplicate catalog id; a reference to it would be ambiguous",
            )
        else:
            declared.add(entry_id)
    return declared


def _rc027_contract_citations(
    docs: dict[str, dict], invariant_ids: set[str], report: Report
) -> int:
    resolved = 0
    for index, entry in enumerate(
        _list(_mapping(docs.get(CONTRACTS_PATH)).get("contracts"))
    ):
        contract = _mapping(entry)
        label = f"contracts[{contract.get('id') or index}].source_invariants"
        cited = contract.get("source_invariants")
        if not isinstance(cited, list):
            report.fail(
                "RC-027",
                CONTRACTS_PATH,
                label,
                cited,
                "source_invariants must be a list of declared invariant ids",
            )
            continue
        for ref in cited:
            if isinstance(ref, str) and ref in invariant_ids:
                resolved += 1
            else:
                report.fail(
                    "RC-027",
                    CONTRACTS_PATH,
                    label,
                    ref,
                    "contract cites an invariant that invariants.yaml does not declare",
                )
    return resolved


def _rc027_governed_by(
    path: str,
    doc: dict,
    catalogs: tuple[tuple[str, set[str], str], ...],
    report: Report,
) -> int:
    """Resolve one ledger's ``governed_by`` reference lists; absent is legal."""
    if GOVERNED_BY_FIELD not in doc:
        return 0
    governed = doc.get(GOVERNED_BY_FIELD)
    if not isinstance(governed, dict):
        report.fail(
            "RC-027",
            path,
            GOVERNED_BY_FIELD,
            governed,
            f"{GOVERNED_BY_FIELD} must be a mapping; a present non-mapping value "
            "drops every governing reference",
        )
        return 0
    resolved = 0
    for field, declared, kind in catalogs:
        if field not in governed:
            continue
        refs = governed.get(field)
        label = f"{GOVERNED_BY_FIELD}.{field}"
        if not isinstance(refs, list):
            report.fail(
                "RC-027",
                path,
                label,
                refs,
                f"{label} must be a list of declared {kind} ids",
            )
            continue
        for ref in refs:
            if isinstance(ref, str) and ref in declared:
                resolved += 1
            else:
                report.fail(
                    "RC-027",
                    path,
                    label,
                    ref,
                    f"ledger is governed by a {kind} that the canonical catalog does not declare",
                )
    return resolved


def _evaluate_rc027(docs: dict[str, dict], report: Report) -> int:
    before = len(report.failures)
    invariant_ids = _rc027_declared_ids(docs, INVARIANTS_PATH, "invariants", report)
    contract_ids = _rc027_declared_ids(docs, CONTRACTS_PATH, "contracts", report)
    if not invariant_ids:
        report.fail(
            "RC-027",
            INVARIANTS_PATH,
            "invariants",
            None,
            "invariant catalog declares no ids; references cannot be resolved",
        )
    if not contract_ids:
        report.fail(
            "RC-027",
            CONTRACTS_PATH,
            "contracts",
            None,
            "contract catalog declares no ids; references cannot be resolved",
        )
    if len(report.failures) != before:
        # An empty, duplicated, or id-less catalog cannot resolve anything
        # unambiguously; do not count references against it.
        return 0
    catalogs = (
        ("contracts", contract_ids, "contract"),
        ("invariants", invariant_ids, "invariant"),
    )
    resolved = _rc027_contract_citations(docs, invariant_ids, report)
    for path, doc in sorted(docs.items()):
        resolved += _rc027_governed_by(path, _mapping(doc), catalogs, report)
    return resolved


def _check_rc027_negative_cases(docs: dict[str, dict], report: Report) -> None:
    cases: list[tuple[str, dict, str, str]] = []

    case = copy.deepcopy(docs)
    contract = _mapping(_list(case[CONTRACTS_PATH]["contracts"])[-1])
    contract["source_invariants"][0] = "L9-NOPE-999"
    cases.append(
        (
            "contract cites an undeclared invariant",
            case,
            CONTRACTS_PATH,
            f"contracts[{contract.get('id')}].source_invariants",
        )
    )

    case = copy.deepcopy(docs)
    case[RC027_PROBE_CONTRACT_LEDGER][GOVERNED_BY_FIELD]["contracts"][0] = (
        "l9.contract/nope@1"
    )
    cases.append(
        (
            "ledger governed by an undeclared contract",
            case,
            RC027_PROBE_CONTRACT_LEDGER,
            f"{GOVERNED_BY_FIELD}.contracts",
        )
    )

    case = copy.deepcopy(docs)
    case[RC027_PROBE_INVARIANT_LEDGER][GOVERNED_BY_FIELD]["invariants"][0] = (
        "L9-NOPE-999"
    )
    cases.append(
        (
            "ledger governed by an undeclared invariant",
            case,
            RC027_PROBE_INVARIANT_LEDGER,
            f"{GOVERNED_BY_FIELD}.invariants",
        )
    )

    case = copy.deepcopy(docs)
    case[RC027_PROBE_CONTRACT_LEDGER][GOVERNED_BY_FIELD]["contracts"] = (
        "l9.contract/product-kind@1"
    )
    cases.append(
        (
            "governed_by.contracts collapsed to a scalar",
            case,
            RC027_PROBE_CONTRACT_LEDGER,
            f"{GOVERNED_BY_FIELD}.contracts",
        )
    )

    case = copy.deepcopy(docs)
    case[RC027_PROBE_CONTRACT_LEDGER][GOVERNED_BY_FIELD] = "invalid"
    cases.append(
        (
            "governed_by replaced by a scalar",
            case,
            RC027_PROBE_CONTRACT_LEDGER,
            GOVERNED_BY_FIELD,
        )
    )

    case = copy.deepcopy(docs)
    contracts = case[CONTRACTS_PATH]["contracts"]
    contracts.append(copy.deepcopy(contracts[0]))
    cases.append(
        (
            "duplicate contract id admitted",
            case,
            CONTRACTS_PATH,
            f"contracts[{len(contracts) - 1}].id",
        )
    )

    case = copy.deepcopy(docs)
    invariants = case[INVARIANTS_PATH]["invariants"]
    invariants.append(copy.deepcopy(invariants[0]))
    cases.append(
        (
            "duplicate invariant id admitted",
            case,
            INVARIANTS_PATH,
            f"invariants[{len(invariants) - 1}].id",
        )
    )

    case = copy.deepcopy(docs)
    case[CONTRACTS_PATH]["contracts"] = []
    cases.append(("contract catalog emptied", case, CONTRACTS_PATH, "contracts"))

    for label, candidate, path, field in cases:
        candidate_report = Report()
        _evaluate_rc027(candidate, candidate_report)
        prefix = f"FAIL RC-027 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-027",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-027 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-027-NEG",
            f"{len(cases)} cross-ledger reference negative cases fail closed at their intended field",
        )


def check_rc027(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    resolved = _evaluate_rc027(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-027",
            f"{resolved} typed cross-ledger references resolve: every contracts[*].source_invariants "
            "entry names a declared invariant and every governed_by.contracts / governed_by.invariants "
            "entry names a declared contract or invariant",
        )
        _check_rc027_negative_cases(docs, report)


# RC-028 Coding-agent execution projection closure. One runtime profile,
# l9.projection/coding-agent-execution@1, selects the admitted global records
# that govern repository work by any coding agent the Cursor-Governance
# operating plane binds. It selects by exact id only: no wildcard, scope
# filter, or field selector, so the payload is a fixed, enumerable set of
# whole records and adds no meaning (L9-PROJECTION-001). The selected set is
# pinned exactly, because an admitted @1 profile is immutable
# (L9-REVISION-001): a different selection is a new version, not an edit. The
# selected contracts must close over their source_invariants, every source
# must be a registered canonical ledger that permits projection, and the
# profile must not name a skill. The check adds no invariant or contract.
CODING_PROFILE_ID = "l9.projection/coding-agent-execution@1"
CODING_OUTPUT_SCHEMA = "l9.projection.coding-agent-execution/v1"
CODING_PROFILE_LABEL = f"projection_profiles[{CODING_PROFILE_ID}]"
CANONICAL_SOURCES_PATH = "semantics/canonical_sources.yaml"
AUTHORITY_MODEL_PATH = "semantics/authority_model.yaml"
CODING_INVARIANT_IDS = (
    "L9-AUTH-001",
    "L9-AUTH-002",
    "L9-OWNER-001",
    "L9-MONOTONIC-001",
    "L9-PROMOTION-001",
    "L9-DERIVED-001",
    "L9-EVIDENCE-001",
    "L9-ASSURANCE-001",
    "L9-UNKNOWN-001",
    "L9-DEGRADE-001",
    "L9-PROV-001",
    "L9-COORD-001",
    "L9-COMPAT-001",
    "L9-REVISION-001",
    "L9-ADMISSION-001",
    "L9-PROJECTION-001",
    "L9-VALIDATION-001",
    "L9-CORRECTNESS-001",
    "L9-GLOBALIZATION-001",
)
PROJECTION_CONTRACT_ID = "l9.contract/projection@1"
CODING_CONTRACT_IDS = (
    "l9.contract/authority-boundary@1",
    "l9.contract/monotonic-subordination@1",
    "l9.contract/admission-and-promotion@1",
    "l9.contract/derived-artifact@1",
    "l9.contract/evidence-and-receipt@1",
    "l9.contract/assurance-and-verification@1",
    "l9.contract/unknown-and-degradation@1",
    "l9.contract/provenance-and-coordinate@1",
    PROJECTION_CONTRACT_ID,
    "l9.contract/validation-and-correctness@1",
)
CODING_AUTHORITY_SECTIONS = (
    "agent_authority",
    "human_authority",
    "escalation_rules",
    "admission_rules",
)
# source name -> (ledger path, artifact_id, collection, pinned ids or sections)
CODING_SOURCES = {
    "invariants": (
        INVARIANTS_PATH,
        "l9.invariants/global@1",
        "invariants",
        CODING_INVARIANT_IDS,
    ),
    "contracts": (
        CONTRACTS_PATH,
        "l9.contracts/global@1",
        "contracts",
        CODING_CONTRACT_IDS,
    ),
    "authority_model": (
        AUTHORITY_MODEL_PATH,
        "l9.authority-model/global@1",
        None,
        CODING_AUTHORITY_SECTIONS,
    ),
}
CODING_FORBIDDEN = {
    "obligation_not_admitted_in_a_selected_source",
    "skill_command_or_routing_semantics",
    "adapter_host_or_surface_specific_semantics",
    "repository_local_policy_as_global_law",
    "execution_publication_or_merge_authority_grant",
}
CODING_PROFILE_KEYS = {
    "id",
    "class",
    "consumer",
    "purpose",
    "sources",
    "output",
    "forbidden",
}
# Canonical-JSON sha256 of the admitted @1 entry (see _rc028_profile_digest).
CODING_PROFILE_DIGEST = (
    "27941a4987ec3861f4e312d991d8016e0769dafa5a5ed6026947c8dfdccc6346"
)
ID_EQUALITY_SELECTOR = re.compile(
    r'^\$\.(?P<collection>[A-Za-z_]\w*)\[\?\(@\.id=="(?P<id>[^"]+)"\)\]$'
)
TOP_LEVEL_SELECTOR = re.compile(r"^\$\.(?P<section>[A-Za-z_]\w*)$")
SKILL_REFERENCE = re.compile(r"l9-coding-agent|skills/|SKILL\.md", re.IGNORECASE)


def _rc028_fail(field: str, value: object, message: str, report: Report) -> None:
    report.fail("RC-028", PROFILES_PATH, field, value, message)


def _rc028_strings(value: object) -> list[str]:
    if isinstance(value, str):
        return [value]
    if isinstance(value, dict):
        return [s for item in value.values() for s in _rc028_strings(item)]
    if isinstance(value, list):
        return [s for item in value for s in _rc028_strings(item)]
    return []


def _rc028_profile_digest(profile: dict) -> str:
    """sha256 of the profile entry as canonical JSON (sorted keys, compact
    separators). A validator-local pin of the admitted entry, not a declaration
    of the ledger's semantic_digest canonicalization."""
    encoded = json.dumps(
        profile, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    ).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def _rc028_profile_shape(profile: dict, report: Report) -> None:
    label = CODING_PROFILE_LABEL
    if set(profile) != CODING_PROFILE_KEYS:
        _rc028_fail(
            f"{label}.keys",
            sorted(map(str, profile)),
            f"profile must carry exactly {sorted(CODING_PROFILE_KEYS)}; an undeclared field "
            "would add meaning the release record does not admit",
            report,
        )
    if profile.get("class") != "runtime":
        _rc028_fail(
            f"{label}.class",
            profile.get("class"),
            "coding-agent execution projection must be a runtime profile",
            report,
        )
    if profile.get("consumer") != CG_CONSUMER:
        _rc028_fail(
            f"{label}.consumer",
            profile.get("consumer"),
            f"coding-agent execution projection consumer must be exactly {CG_CONSUMER!r}, "
            "the operating plane that binds coding-agent surfaces",
            report,
        )
    output = profile.get("output")
    if _mapping(output) != {"schema": CODING_OUTPUT_SCHEMA}:
        _rc028_fail(
            f"{label}.output",
            output,
            f"output must be exactly {{schema: {CODING_OUTPUT_SCHEMA}}}; it is the downstream "
            "consumer contract",
            report,
        )
    forbidden = _list(profile.get("forbidden"))
    if (
        not all(isinstance(item, str) for item in forbidden)
        or len(forbidden) != len(set(forbidden))
        or set(forbidden) != CODING_FORBIDDEN
    ):
        _rc028_fail(
            f"{label}.forbidden",
            profile.get("forbidden"),
            f"forbidden must be exactly {sorted(CODING_FORBIDDEN)}: the boundaries this "
            "profile does not carry",
            report,
        )
    skill_refs = sorted(
        {s for s in _rc028_strings(profile) if SKILL_REFERENCE.search(s)}
    )
    if skill_refs:
        _rc028_fail(
            label,
            skill_refs,
            "coding-agent execution projection must not reference or depend on a skill",
            report,
        )
    digest = _rc028_profile_digest(profile)
    if digest != CODING_PROFILE_DIGEST:
        _rc028_fail(
            f"{label}.digest",
            digest,
            f"{CODING_PROFILE_ID} is immutable (authority_model profile_publication."
            "existing_profile_versions_are_immutable): its entry must hash to "
            f"{CODING_PROFILE_DIGEST}; any change, including purpose text, is a new profile version",
            report,
        )


def _rc028_source_ledger(
    name: str, catalog: dict, docs: dict[str, dict], report: Report
) -> dict | None:
    """The canonical ledger a source names, or None after failing closed when
    the source class, its registration, or the ledger identity does not hold."""
    ledger_path, artifact_id, _collection, _pinned = CODING_SOURCES[name]
    declared = _mapping(_mapping(catalog.get("source_classes")).get(name)).get(
        "canonical_artifact"
    )
    ledger = docs.get(ledger_path) or {}
    if (
        declared != ledger_path.removeprefix("semantics/")
        or ledger.get("artifact_id") != artifact_id
        or ledger.get("canonical") is not True
    ):
        _rc028_fail(
            f"source_classes.{name}.canonical_artifact",
            declared,
            f"source {name} must resolve to the canonical ledger {ledger_path} ({artifact_id})",
            report,
        )
        return None
    registry = (docs.get(CANONICAL_SOURCES_PATH) or {}).get("sources")
    registration, count = _unique_entry(registry, "path", ledger_path)
    if (
        count != 1
        or registration is None
        or registration.get("canonical") is not True
        or registration.get("projection_allowed") is not True
    ):
        _rc028_fail(
            f"source_classes.{name}",
            ledger_path,
            f"source {name} must be registered once in {CANONICAL_SOURCES_PATH} as canonical "
            "with projection_allowed: true",
            report,
        )
        return None
    return ledger


def _rc028_record_selectors(
    name: str, selectors: list, ledger: dict, report: Report
) -> set[str]:
    """Ids selected from one id-keyed collection; fails closed on any selector
    that is not an exact-id equality filter over a declared global record."""
    ledger_path, _artifact_id, collection, _pinned = CODING_SOURCES[name]
    field = f"{CODING_PROFILE_LABEL}.sources.{name}.selectors"
    records = ledger.get(collection)
    scopes: dict[str, list] = {}
    for record in records if isinstance(records, list) else []:
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            scopes.setdefault(record["id"], []).append(record.get("scope"))
    selected: set[str] = set()
    for selector in selectors:
        match = ID_EQUALITY_SELECTOR.fullmatch(str(selector))
        if match is None or match.group("collection") != collection:
            _rc028_fail(
                field,
                selector,
                f'selector must be an exact-id filter $.{collection}[?(@.id=="<id>")]; '
                "wildcard, scope, field, and membership selectors are not admitted here",
                report,
            )
            continue
        record_id = match.group("id")
        if record_id in selected:
            _rc028_fail(field, selector, "selector is declared more than once", report)
        selected.add(record_id)
        found = scopes.get(record_id, [])
        if len(found) != 1:
            _rc028_fail(
                field,
                selector,
                f"selector must resolve to exactly one record in {ledger_path} (found {len(found)})",
                report,
            )
        elif found[0] != "global":
            _rc028_fail(
                field,
                selector,
                f"selected record must have scope global (found {found[0]!r})",
                report,
            )
    return selected


def _rc028_section_selectors(
    name: str, selectors: list, ledger: dict, report: Report
) -> set[str]:
    ledger_path = CODING_SOURCES[name][0]
    field = f"{CODING_PROFILE_LABEL}.sources.{name}.selectors"
    selected: set[str] = set()
    for selector in selectors:
        match = TOP_LEVEL_SELECTOR.fullmatch(str(selector))
        if match is None or match.group("section") not in ledger:
            _rc028_fail(
                field,
                selector,
                f"selector must name one top-level section of {ledger_path}",
                report,
            )
            continue
        if match.group("section") in selected:
            _rc028_fail(field, selector, "selector is declared more than once", report)
        selected.add(match.group("section"))
    return selected


def _rc028_source_selection(
    name: str, sources: dict, catalog: dict, docs: dict[str, dict], report: Report
) -> set[str] | None:
    """Ids or sections one source selects, after checking them against the
    pinned set; None when the source cannot be resolved or has no selectors."""
    _path, _artifact, collection, pinned = CODING_SOURCES[name]
    ledger = _rc028_source_ledger(name, catalog, docs, report)
    if ledger is None:
        return None
    block = sources.get(name)
    selectors = block.get("selectors") if isinstance(block, dict) else None
    field = f"{CODING_PROFILE_LABEL}.sources.{name}.selectors"
    if not isinstance(selectors, list) or not selectors:
        _rc028_fail(
            field,
            selectors,
            "coding-agent execution source must own a non-empty selectors list",
            report,
        )
        return None
    if collection is None:
        chosen = _rc028_section_selectors(name, selectors, ledger, report)
    else:
        chosen = _rc028_record_selectors(name, selectors, ledger, report)
    if chosen != set(pinned):
        _rc028_fail(
            field,
            {
                "missing": sorted(set(pinned) - chosen),
                "unexpected": sorted(chosen - set(pinned)),
            },
            f"{CODING_PROFILE_ID} is immutable: its {name} selection must be exactly the pinned set; "
            "a different selection is a new profile version",
            report,
        )
    return chosen


def _rc028_closure(
    contracts: object, selected: dict[str, set[str]], report: Report
) -> None:
    """Every source_invariants entry of a selected contract must be selected."""
    field = f"{CODING_PROFILE_LABEL}.sources.invariants.selectors"
    for contract in contracts if isinstance(contracts, list) else []:
        contract_id = contract.get("id") if isinstance(contract, dict) else None
        if not isinstance(contract_id, str) or contract_id not in selected["contracts"]:
            continue
        cited = contract.get("source_invariants")
        for invariant in cited if isinstance(cited, list) else []:
            if not isinstance(invariant, str):
                _rc028_fail(
                    field,
                    invariant,
                    f"selected contract {contract_id} cites a non-string source_invariants entry; "
                    "closure cannot be decided, so it fails closed",
                    report,
                )
            elif invariant not in selected["invariants"]:
                _rc028_fail(
                    field,
                    invariant,
                    f"selected contract {contract_id} cites an invariant the profile does not "
                    "select; the projection must close over its contracts' source_invariants",
                    report,
                )


def _rc028_sources(
    profile: dict, catalog: dict, docs: dict[str, dict], report: Report
) -> None:
    sources = profile.get("sources")
    label = CODING_PROFILE_LABEL
    if not isinstance(sources, dict):
        _rc028_fail(
            f"{label}.sources",
            sources,
            "coding-agent execution profile sources must be a source-local selector mapping",
            report,
        )
        return
    if set(sources) != set(CODING_SOURCES):
        _rc028_fail(
            f"{label}.sources",
            sorted(map(str, sources)),
            f"coding-agent execution projection sources must be exactly {sorted(CODING_SOURCES)}",
            report,
        )
    selected: dict[str, set[str]] = {}
    for name in CODING_SOURCES:
        if name in sources:
            chosen = _rc028_source_selection(name, sources, catalog, docs, report)
            if chosen is not None:
                selected[name] = chosen
    if "contracts" in selected and "invariants" in selected:
        _rc028_closure(
            (docs.get(CONTRACTS_PATH) or {}).get("contracts"), selected, report
        )


def _evaluate_rc028(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(PROFILES_PATH) or {}
    profile, count = _unique_entry(
        catalog.get("projection_profiles"), "id", CODING_PROFILE_ID
    )
    if count != 1 or profile is None:
        _rc028_fail(
            "projection_profiles",
            CODING_PROFILE_ID,
            f"coding-agent execution projection profile must exist exactly once (found {count})",
            report,
        )
        return
    _rc028_profile_shape(profile, report)
    _rc028_sources(profile, catalog, docs, report)


def _check_rc028_negative_cases(docs: dict[str, dict], report: Report) -> None:
    field = CODING_PROFILE_LABEL
    selectors = f"{field}.sources.{{}}.selectors"
    invariants_class = "source_classes.invariants.canonical_artifact"
    cases = []

    def mutated() -> tuple[dict, list, dict]:
        case = copy.deepcopy(docs)
        profiles = case[PROFILES_PATH]["projection_profiles"]
        profile, _ = _unique_entry(profiles, "id", CODING_PROFILE_ID)
        return case, profiles, profile

    def selector_list(profile: dict, name: str) -> list:
        return profile["sources"][name]["selectors"]

    case, profiles, profile = mutated()
    profiles.remove(profile)
    cases.append(("profile deleted", case, "projection_profiles"))
    case, profiles, profile = mutated()
    profiles.append(copy.deepcopy(profile))
    cases.append(("profile duplicated", case, "projection_profiles"))
    case, _, profile = mutated()
    profile["consumer"] = "claude-code"
    cases.append(("consumer not authorized", case, f"{field}.consumer"))
    case, _, profile = mutated()
    profile["class"] = "consumer"
    cases.append(("wrong profile class", case, f"{field}.class"))
    case, _, profile = mutated()
    del profile["sources"]["contracts"]
    cases.append(("contracts source missing", case, f"{field}.sources"))
    case, _, profile = mutated()
    profile["sources"]["capabilities"] = {"selectors": ["$.global_rules"]}
    cases.append(("unpinned source added", case, f"{field}.sources"))
    case, _, profile = mutated()
    selector_list(profile, "invariants")[0] = (
        '$.invariants[?(@.id=="L9-NOT-ADMITTED-001")]'
    )
    cases.append(
        ("selector names an undeclared id", case, selectors.format("invariants"))
    )
    case, _, profile = mutated()
    selector_list(profile, "invariants").append("$.invariants[*]")
    cases.append(("arbitrary wildcard selector", case, selectors.format("invariants")))
    case, _, profile = mutated()
    selector_list(profile, "contracts").append('$.contracts[?(@.scope=="global")]')
    cases.append(
        ("arbitrary scope-filter selector", case, selectors.format("contracts"))
    )
    case, _, profile = mutated()
    selector_list(profile, "contracts").append('$.invariants[?(@.id=="L9-AUTH-001")]')
    cases.append(("selector crosses source", case, selectors.format("contracts")))
    case, _, profile = mutated()
    selector_list(profile, "invariants").append(selector_list(profile, "invariants")[0])
    cases.append(("duplicate selector", case, selectors.format("invariants")))
    case, _, profile = mutated()
    selector_list(profile, "invariants")[0] += "\n"
    cases.append(
        ("selector with trailing newline", case, selectors.format("invariants"))
    )
    case, _, profile = mutated()
    selector_list(profile, "invariants").append(
        '$.invariants[?(@.id=="INV-VALIDATION-MONOTONICITY")]'
    )
    cases.append(("non-global record selected", case, selectors.format("invariants")))
    case, _, profile = mutated()
    selector_list(profile, "contracts").remove(
        '$.contracts[?(@.id=="l9.contract/validation-and-correctness@1")]'
    )
    cases.append(("obligation stripped", case, selectors.format("contracts")))
    case, _, profile = mutated()
    selector_list(profile, "invariants").append('$.invariants[?(@.id=="L9-HARD-001")]')
    cases.append(
        ("immutable @1 selection changed", case, selectors.format("invariants"))
    )
    case, _, profile = mutated()
    selector_list(profile, "invariants").remove(
        '$.invariants[?(@.id=="L9-GLOBALIZATION-001")]'
    )
    cases.append(("contract closure broken", case, selectors.format("invariants")))
    case, _, profile = mutated()
    selector_list(profile, "authority_model").remove("$.human_authority")
    cases.append(
        ("human authority stripped", case, selectors.format("authority_model"))
    )
    case, _, profile = mutated()
    selector_list(profile, "authority_model").append("$.self_merge_authority")
    cases.append(
        ("selector names a missing section", case, selectors.format("authority_model"))
    )
    case, _, profile = mutated()
    case[PROFILES_PATH]["source_classes"]["invariants"]["canonical_artifact"] = (
        "vocabulary.yaml"
    )
    cases.append(
        (
            "source class retargeted",
            case,
            invariants_class,
        )
    )
    case, _, profile = mutated()
    registration, _ = _unique_entry(
        case[CANONICAL_SOURCES_PATH]["sources"], "path", AUTHORITY_MODEL_PATH
    )
    registration["projection_allowed"] = False
    cases.append(("source not projectable", case, "source_classes.authority_model"))
    case, _, profile = mutated()
    profile["purpose"] += " Bound through skills/l9-coding-agent."
    cases.append(("skill dependency", case, field))
    case, _, profile = mutated()
    profile["output"]["schema"] = "l9.projection.coding-agent-execution/v2"
    cases.append(("wrong output schema", case, f"{field}.output"))
    case, _, profile = mutated()
    profile["output"] = "bad"
    cases.append(("output not a mapping", case, f"{field}.output"))
    case, _, profile = mutated()
    profile["purpose"] = "Rebound to a different meaning."
    cases.append(("@1 purpose changed in place", case, f"{field}.digest"))
    case, _, profile = mutated()
    profile["grants"] = ["merge"]
    cases.append(("undeclared field added", case, f"{field}.keys"))
    case, _, profile = mutated()
    profile["forbidden"].append("new_prohibition")
    cases.append(("forbidden extended in place", case, f"{field}.forbidden"))
    case, _, profile = mutated()
    profile["forbidden"].append({"boundary": "x"})
    cases.append(("forbidden holds a mapping", case, f"{field}.forbidden"))
    case, _, _ = mutated()
    case[PROFILES_PATH]["source_classes"] = ["invariants"]
    cases.append(
        (
            "source_classes not a mapping",
            case,
            invariants_class,
        )
    )
    case, _, _ = mutated()
    case[PROFILES_PATH]["source_classes"]["invariants"] = "invariants.yaml"
    cases.append(
        (
            "source class entry not a mapping",
            case,
            invariants_class,
        )
    )
    case, _, profile = mutated()
    profile["forbidden"].remove("execution_publication_or_merge_authority_grant")
    cases.append(("authority boundary dropped", case, f"{field}.forbidden"))
    # Ledger-side cases leave the profile untouched, so the pinned-set check
    # cannot mask them: each must fail for its own stated reason.
    reasons: dict[str, str] = {}

    def ledger_record(case: dict, path: str, collection: str, record_id: str) -> dict:
        record, _ = _unique_entry(case[path][collection], "id", record_id)
        return record

    case, _, _ = mutated()
    ledger_record(case, INVARIANTS_PATH, "invariants", "L9-AUTH-001")["scope"] = (
        "domain"
    )
    cases.append(
        ("selected invariant demoted from global", case, selectors.format("invariants"))
    )
    reasons["selected invariant demoted from global"] = "must have scope global"
    case, _, _ = mutated()
    case[INVARIANTS_PATH]["invariants"].remove(
        ledger_record(case, INVARIANTS_PATH, "invariants", "L9-AUTH-001")
    )
    cases.append(("selected invariant deleted", case, selectors.format("invariants")))
    reasons["selected invariant deleted"] = "must resolve to exactly one record"
    case, _, _ = mutated()
    ledger_record(case, CONTRACTS_PATH, "contracts", PROJECTION_CONTRACT_ID)[
        "source_invariants"
    ].append("L9-HARD-001")
    cases.append(
        (
            "selected contract cites an unselected invariant",
            case,
            selectors.format("invariants"),
        )
    )
    reasons["selected contract cites an unselected invariant"] = (
        "cites an invariant the profile does not select"
    )
    case, _, _ = mutated()
    ledger_record(case, CONTRACTS_PATH, "contracts", PROJECTION_CONTRACT_ID)[
        "source_invariants"
    ].append({"id": "L9-AUTH-001"})
    cases.append(
        (
            "selected contract cites a non-string invariant",
            case,
            selectors.format("invariants"),
        )
    )
    reasons["selected contract cites a non-string invariant"] = (
        "non-string source_invariants entry"
    )
    reasons["selector names an undeclared id"] = "must resolve to exactly one record"
    reasons["non-global record selected"] = "must have scope global"
    reasons["contract closure broken"] = (
        "cites an invariant the profile does not select"
    )
    reasons["skill dependency"] = "must not reference or depend on a skill"
    for label, candidate, field_name in cases:
        candidate_report = Report()
        _evaluate_rc028(candidate, candidate_report)
        prefix = f"FAIL RC-028 {PROFILES_PATH} {field_name}="
        reason = reasons.get(label, "")
        if not any(
            f.startswith(prefix) and reason in f for f in candidate_report.failures
        ):
            report.fail(
                "RC-028",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {PROFILES_PATH} {field_name}",
            )
    if not any(
        f.startswith(f"FAIL RC-028 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-028-NEG",
            f"{len(cases)} coding-agent execution projection negative cases fail closed at their intended field, "
            "ledger-side and closure cases for their stated reason",
        )


def check_rc028(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc028(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-028",
            f"{CODING_PROFILE_ID} exists once as a Cursor-Governance runtime profile, selects exactly "
            f"{len(CODING_INVARIANT_IDS)} global invariants, {len(CODING_CONTRACT_IDS)} global contracts "
            f"closed over their source_invariants, and {len(CODING_AUTHORITY_SECTIONS)} authority_model "
            f"sections by exact id from registered projectable ledgers, emits {CODING_OUTPUT_SCHEMA}, "
            "declares its boundaries, and names no skill",
        )
        _check_rc028_negative_cases(docs, report)


# RC-037 Auditor execution projection closure. One runtime profile,
# l9.projection/auditor-execution@1 (ADR-043, candidate v3.46.0), selects the
# admitted global records that govern the independent audit of a candidate
# change for any auditor the Cursor-Governance operating plane binds. It is
# modelled on RC-028: exact-id selection only, a pinned selection that is the
# coding-agent set plus the audit, integration, hard-constraint and scope law,
# contracts closed over their source_invariants, registered projectable
# ledgers, no skill reference, and the profile entry pinned by canonical-JSON
# digest so a changed meaning is a new version (L9-REVISION-001). Beyond
# RC-028 it proves that every forbidden category resolves to a declared
# criterion (so none stays unresolved, PROJECTION-016), that exactly one
# registered payload schema governs the output, and that the selected
# contracts include l9.contract/independent-audit@1 citing L9-AUDIT-001. No
# composition profile composes it (ADR-043 decision D2). The check adds no
# invariant or contract.
AUDITOR_PROFILE_ID = "l9.projection/auditor-execution@1"
AUDITOR_OUTPUT_SCHEMA = "l9.projection.auditor-execution/v1"
AUDITOR_PROFILE_LABEL = f"projection_profiles[{AUDITOR_PROFILE_ID}]"
AUDITOR_SCHEMA_PATH = "semantics/auditor_execution_projection.schema.yaml"
AUDITOR_SCHEMA_ARTIFACT_ID = "l9.schema/auditor-execution-projection@1"
AUDIT_INVARIANT_ID = "L9-AUDIT-001"
AUDIT_CONTRACT_ID = "l9.contract/independent-audit@1"
AUDITOR_INVARIANT_IDS = CODING_INVARIANT_IDS + (
    AUDIT_INVARIANT_ID,
    "L9-INTEGRATION-001",
    "L9-HARD-001",
    "L9-SCOPE-001",
)
AUDITOR_CONTRACT_IDS = CODING_CONTRACT_IDS + (
    AUDIT_CONTRACT_ID,
    "l9.contract/revision-and-supersession@1",
    "l9.contract/hard-constraint@1",
    "l9.contract/conformance-resolution@1",
)
AUDITOR_PINNED = {
    "invariants": AUDITOR_INVARIANT_IDS,
    "contracts": AUDITOR_CONTRACT_IDS,
    "authority_model": CODING_AUTHORITY_SECTIONS,
}
# Canonical-JSON sha256 of the candidate @1 entry (see _rc028_profile_digest).
AUDITOR_PROFILE_DIGEST = (
    "67dc9b094ae69554c40349213122739777dc9b78391a2b4708d880e52b854937"
)
COMPOSITION_PROFILES_PATH = "semantics/composition_profiles.yaml"


def _rc037_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-037", path, field, value, message)


def _rc037_shape(profile: dict, report: Report) -> None:
    label = AUDITOR_PROFILE_LABEL
    if set(profile) != CODING_PROFILE_KEYS:
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.keys",
            sorted(map(str, profile)),
            f"profile must carry exactly {sorted(CODING_PROFILE_KEYS)}; an undeclared field "
            "would add meaning the release record does not admit",
            report,
        )
    if profile.get("class") != "runtime":
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.class",
            profile.get("class"),
            "auditor execution projection must be a runtime profile",
            report,
        )
    if profile.get("consumer") != CG_CONSUMER:
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.consumer",
            profile.get("consumer"),
            f"auditor execution projection consumer must be exactly {CG_CONSUMER!r}",
            report,
        )
    if _mapping(profile.get("output")) != {"schema": AUDITOR_OUTPUT_SCHEMA}:
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.output",
            profile.get("output"),
            f"output must be exactly {{schema: {AUDITOR_OUTPUT_SCHEMA}}}",
            report,
        )
    forbidden = _list(profile.get("forbidden"))
    if (
        not all(isinstance(item, str) for item in forbidden)
        or len(forbidden) != len(set(forbidden))
        or set(forbidden) != CODING_FORBIDDEN
    ):
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.forbidden",
            profile.get("forbidden"),
            f"forbidden must be exactly {sorted(CODING_FORBIDDEN)}, the coding-agent boundaries",
            report,
        )
    skill_refs = sorted(
        {s for s in _rc028_strings(profile) if SKILL_REFERENCE.search(s)}
    )
    if skill_refs:
        _rc037_fail(
            PROFILES_PATH,
            label,
            skill_refs,
            "auditor execution projection must not reference or depend on a skill",
            report,
        )
    try:
        digest = _rc028_profile_digest(profile)
    except (TypeError, ValueError) as exc:
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.digest",
            type(exc).__name__,
            f"{AUDITOR_PROFILE_ID} entry is not canonical-JSON serializable, so its digest "
            "cannot be verified; it fails closed",
            report,
        )
        return
    if digest != AUDITOR_PROFILE_DIGEST:
        _rc037_fail(
            PROFILES_PATH,
            f"{label}.digest",
            digest,
            f"{AUDITOR_PROFILE_ID} must hash to {AUDITOR_PROFILE_DIGEST}; a changed entry, "
            "including purpose text, is a new profile version",
            report,
        )


def _rc037_selection(
    name: str, profile: dict, docs: dict[str, dict], report: Report
) -> set[str] | None:
    ledger_path, artifact_id, collection, _ = CODING_SOURCES[name]
    field = f"{AUDITOR_PROFILE_LABEL}.sources.{name}.selectors"
    catalog = docs.get(PROFILES_PATH) or {}
    declared = _mapping(_mapping(catalog.get("source_classes")).get(name)).get(
        "canonical_artifact"
    )
    ledger = docs.get(ledger_path) or {}
    registration, count = _unique_entry(
        (docs.get(CANONICAL_SOURCES_PATH) or {}).get("sources"), "path", ledger_path
    )
    if (
        declared != ledger_path.removeprefix("semantics/")
        or ledger.get("artifact_id") != artifact_id
        or ledger.get("canonical") is not True
        or count != 1
        or registration is None
        or registration.get("canonical") is not True
        or registration.get("projection_allowed") is not True
    ):
        _rc037_fail(
            PROFILES_PATH,
            f"source_classes.{name}",
            declared,
            f"source {name} must resolve to the registered, canonical, projectable ledger "
            f"{ledger_path} ({artifact_id})",
            report,
        )
        return None
    block = _mapping(profile.get("sources")).get(name)
    selectors = block.get("selectors") if isinstance(block, dict) else None
    if not isinstance(selectors, list) or not selectors:
        _rc037_fail(
            PROFILES_PATH,
            field,
            selectors,
            "source must own a non-empty selectors list",
            report,
        )
        return None
    chosen: set[str] = set()
    records = ledger.get(collection) if collection else None
    scopes: dict[str, list] = {}
    for record in records if isinstance(records, list) else []:
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            scopes.setdefault(record["id"], []).append(record.get("scope"))
    for selector in selectors:
        if collection is None:
            match = TOP_LEVEL_SELECTOR.fullmatch(str(selector))
            key = match.group("section") if match else None
            if key is None or key not in ledger:
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    selector,
                    f"selector must name one top-level section of {ledger_path}",
                    report,
                )
                continue
        else:
            match = ID_EQUALITY_SELECTOR.fullmatch(str(selector))
            if match is None or match.group("collection") != collection:
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    selector,
                    f'selector must be an exact-id filter $.{collection}[?(@.id=="<id>")]',
                    report,
                )
                continue
            key = match.group("id")
            found = scopes.get(key, [])
            if len(found) != 1:
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    selector,
                    f"selector must resolve to exactly one record in {ledger_path} (found {len(found)})",
                    report,
                )
            elif found[0] != "global":
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    selector,
                    f"selected record must have scope global (found {found[0]!r})",
                    report,
                )
        if key in chosen:
            _rc037_fail(
                PROFILES_PATH,
                field,
                selector,
                "selector is declared more than once",
                report,
            )
        chosen.add(key)
    pinned = set(AUDITOR_PINNED[name])
    if chosen != pinned:
        _rc037_fail(
            PROFILES_PATH,
            field,
            {"missing": sorted(pinned - chosen), "unexpected": sorted(chosen - pinned)},
            f"{AUDITOR_PROFILE_ID} {name} selection must be exactly the pinned set; a different "
            "selection is a new profile version",
            report,
        )
    return chosen


def _rc037_sources(profile: dict, docs: dict[str, dict], report: Report) -> None:
    sources = profile.get("sources")
    if not isinstance(sources, dict) or set(sources) != set(CODING_SOURCES):
        _rc037_fail(
            PROFILES_PATH,
            f"{AUDITOR_PROFILE_LABEL}.sources",
            sorted(map(str, sources)) if isinstance(sources, dict) else sources,
            f"auditor execution projection sources must be exactly {sorted(CODING_SOURCES)}",
            report,
        )
        if not isinstance(sources, dict):
            return
    selected = {
        name: chosen
        for name in CODING_SOURCES
        if name in sources
        and (chosen := _rc037_selection(name, profile, docs, report)) is not None
    }
    if "contracts" not in selected or "invariants" not in selected:
        return
    contracts = _list((docs.get(CONTRACTS_PATH) or {}).get("contracts"))
    field = f"{AUDITOR_PROFILE_LABEL}.sources.invariants.selectors"
    for contract in contracts:
        cid = contract.get("id") if isinstance(contract, dict) else None
        if not isinstance(cid, str) or cid not in selected["contracts"]:
            continue
        cited = contract.get("source_invariants")
        for invariant in cited if isinstance(cited, list) else [cited]:
            if not isinstance(invariant, str):
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    invariant,
                    f"selected contract {cid} cites a non-string source_invariants entry; closure fails closed",
                    report,
                )
            elif invariant not in selected["invariants"]:
                _rc037_fail(
                    PROFILES_PATH,
                    field,
                    invariant,
                    f"selected contract {cid} cites an invariant the profile does not select",
                    report,
                )
    audit, count = _unique_entry(contracts, "id", AUDIT_CONTRACT_ID)
    if (
        count != 1
        or audit is None
        or AUDIT_INVARIANT_ID not in _list(audit.get("source_invariants"))
    ):
        _rc037_fail(
            CONTRACTS_PATH,
            f"contracts[{AUDIT_CONTRACT_ID}].source_invariants",
            None if audit is None else audit.get("source_invariants"),
            f"{AUDIT_CONTRACT_ID} must exist once and cite {AUDIT_INVARIANT_ID}",
            report,
        )


def _rc037_bindings(docs: dict[str, dict], report: Report) -> None:
    definitions = _mapping(
        _mapping((docs.get(PROFILES_PATH) or {}).get("forbidden_constraints")).get(
            "definitions"
        )
    )
    for category in sorted(CODING_FORBIDDEN):
        definition = _mapping(definitions.get(category))
        criterion = definition.get("criterion")
        selections = definition.get("excluded_selections")
        well_formed = (
            criterion == "source_authority" and "excluded_selections" not in definition
        ) or (
            criterion == "payload_excludes"
            and isinstance(selections, list)
            and bool(selections)
            and all(
                isinstance(item, dict)
                and isinstance(item.get("source_class"), str)
                and isinstance(item.get("selector"), str)
                for item in selections
            )
        )
        if not well_formed:
            _rc037_fail(
                PROFILES_PATH,
                f"forbidden_constraints.definitions.{category}",
                criterion,
                f"{AUDITOR_PROFILE_ID} declares {category}; it must resolve to a well-formed "
                "criterion (source_authority, or payload_excludes with a non-empty list of "
                "{source_class, selector} excluded_selections) or it stays unresolved",
                report,
            )
    manifest = _mapping(docs.get(COMPILER_MANIFEST_PATH))
    listed = _list(_mapping(manifest.get("requires")).get("artifact_schemas"))
    schema_file = AUDITOR_SCHEMA_PATH.removeprefix("semantics/")
    declaring = [
        path
        for path, doc in docs.items()
        if path.startswith("semantics/")
        and isinstance(doc, dict)
        and _mapping(_mapping(doc.get("properties")).get("schema")).get("const")
        == AUDITOR_OUTPUT_SCHEMA
    ]
    schema = _mapping(docs.get(AUDITOR_SCHEMA_PATH))
    if (
        listed.count(schema_file) != 1
        or declaring != [AUDITOR_SCHEMA_PATH]
        or schema.get("schema") != "l9.schema-definition/v1"
        or schema.get("artifact_id") != AUDITOR_SCHEMA_ARTIFACT_ID
        or _mapping(schema.get("governed_by"))
        != {"projection_profile_ref": AUDITOR_PROFILE_ID}
    ):
        _rc037_fail(
            AUDITOR_SCHEMA_PATH,
            "schema",
            {"listed": listed.count(schema_file), "declaring": declaring},
            f"exactly one payload schema, {AUDITOR_SCHEMA_PATH} ({AUDITOR_SCHEMA_ARTIFACT_ID}), "
            f"listed once in artifact_schemas and governed by {AUDITOR_PROFILE_ID}, must declare "
            f"{AUDITOR_OUTPUT_SCHEMA}",
            report,
        )
    composers = sorted(
        str(entry.get("id"))
        for entry in _list(
            _mapping(docs.get(COMPOSITION_PROFILES_PATH)).get("profiles")
        )
        if isinstance(entry, dict)
        and _mapping(entry.get("composes")).get("projection_profile")
        == AUDITOR_PROFILE_ID
    )
    if composers:
        _rc037_fail(
            COMPOSITION_PROFILES_PATH,
            "profiles",
            composers,
            f"{AUDITOR_PROFILE_ID} has no composition profile at @1 (ADR-043 D2)",
            report,
        )


RC037_SELECTOR = re.compile(r"^\$\.(?P<coll>[A-Za-z_]\w*)(?P<rest>.*)$")
RC037_EXCLUSION_FILTER = re.compile(
    r'^\[\?\(@\.(?P<field>[A-Za-z_]\w*)=="(?P<value>[^"]*)"\)\]$'
)
RC037_EXCLUSION_CHILD = re.compile(r"^\.(?P<child>[A-Za-z_]\w*)$")


def _rc037_excluded_overlaps(
    excluded: str, selectors: list[str], ledger: dict
) -> list[str]:
    """Return the selections of one source that an excluded selection covers.

    Fails closed: an excluded selector outside the forms read here, or a selection
    that cannot be parsed, counts as overlapping.
    """
    ex = RC037_SELECTOR.fullmatch(excluded)
    if ex is None:
        return list(selectors)
    collection, rest = ex["coll"], ex["rest"]
    record_filter = RC037_EXCLUSION_FILTER.fullmatch(rest)
    child = RC037_EXCLUSION_CHILD.fullmatch(rest)
    if rest not in ("", "[*]") and record_filter is None and child is None:
        return list(selectors)
    records = ledger.get(collection)
    by_id = {
        r["id"]: r
        for r in (records if isinstance(records, list) else [])
        if isinstance(r, dict) and isinstance(r.get("id"), str)
    }
    overlapping: list[str] = []
    for selector in selectors:
        selected = RC037_SELECTOR.fullmatch(selector)
        if selected is None:
            overlapping.append(selector)
            continue
        if selected["coll"] != collection:
            continue
        if rest in ("", "[*]"):
            overlapping.append(selector)
        elif record_filter is not None:
            by_selector = ID_EQUALITY_SELECTOR.fullmatch(selector)
            record = by_id.get(by_selector["id"]) if by_selector else None
            if (
                record is None
                or str(record.get(record_filter["field"])) == (record_filter["value"])
            ):
                overlapping.append(selector)
        elif child is not None:
            name = child["child"]
            tail = selected["rest"]
            if (
                tail == ""
                or tail == f".{name}"
                or tail.startswith((f".{name}.", f".{name}["))
            ):
                overlapping.append(selector)
    return overlapping


def _rc037_exclusions(profile: dict, docs: dict[str, dict], report: Report) -> None:
    """No payload_excludes entry of a declared forbidden category may cover a selection.

    The producer decides each criterion against the canonical source, so an
    exclusion that overlaps what the profile selects would fail the receipt; the
    profile digest does not cover the shared forbidden_constraints block.
    """
    definitions = _mapping(
        _mapping((docs.get(PROFILES_PATH) or {}).get("forbidden_constraints")).get(
            "definitions"
        )
    )
    sources = _mapping(profile.get("sources"))
    for category in sorted(CODING_FORBIDDEN):
        definition = _mapping(definitions.get(category))
        if definition.get("criterion") != "payload_excludes":
            continue
        for entry in _list(definition.get("excluded_selections")):
            if not isinstance(entry, dict):
                continue
            source_class = entry.get("source_class")
            # A non-string source_class is reported by _rc037_bindings; skip it here.
            if not isinstance(source_class, str) or source_class not in sources:
                continue
            excluded = str(entry.get("selector", ""))
            selectors = [
                str(s)
                for s in _list(_mapping(sources.get(source_class)).get("selectors"))
            ]
            ledger_path = CODING_SOURCES.get(str(source_class), (None,))[0]
            ledger = _mapping(docs.get(ledger_path)) if ledger_path else {}
            overlapping = _rc037_excluded_overlaps(excluded, selectors, ledger)
            if overlapping:
                _rc037_fail(
                    PROFILES_PATH,
                    f"forbidden_constraints.definitions.{category}",
                    excluded,
                    f"{AUDITOR_PROFILE_ID} {source_class} exclusion overlaps its own "
                    f"selections {overlapping}",
                    report,
                )


def _evaluate_rc037(docs: dict[str, dict], report: Report) -> None:
    profile, count = _unique_entry(
        (docs.get(PROFILES_PATH) or {}).get("projection_profiles"),
        "id",
        AUDITOR_PROFILE_ID,
    )
    if count != 1 or profile is None:
        _rc037_fail(
            PROFILES_PATH,
            "projection_profiles",
            AUDITOR_PROFILE_ID,
            f"auditor execution projection profile must exist exactly once (found {count})",
            report,
        )
        return
    _rc037_shape(profile, report)
    _rc037_sources(profile, docs, report)
    _rc037_bindings(docs, report)
    _rc037_exclusions(profile, docs, report)


def _rc037_negative_cases(
    docs: dict[str, dict],
) -> list[tuple[str, dict, str, str]]:
    field = AUDITOR_PROFILE_LABEL
    selectors = f"{field}.sources.{{}}.selectors"
    cases: list[tuple[str, dict, str, str]] = []

    def mutated() -> tuple[dict, list, dict]:
        case = copy.deepcopy(docs)
        profiles = case[PROFILES_PATH]["projection_profiles"]
        profile, _ = _unique_entry(profiles, "id", AUDITOR_PROFILE_ID)
        return case, profiles, profile

    def add(
        label: str, case: dict, path: str, field_name: str, reason: str = ""
    ) -> None:
        cases.append((label, case, f"{path} {field_name}", reason))

    def contract(case: dict, cid: str) -> dict:
        return _unique_entry(case[CONTRACTS_PATH]["contracts"], "id", cid)[0]

    case, profiles, profile = mutated()
    profiles.remove(profile)
    add("profile deleted", case, PROFILES_PATH, "projection_profiles")
    case, profiles, profile = mutated()
    profiles.append(copy.deepcopy(profile))
    add("profile duplicated", case, PROFILES_PATH, "projection_profiles")
    case, _, profile = mutated()
    profile["consumer"] = "claude-code"
    add("consumer not authorized", case, PROFILES_PATH, f"{field}.consumer")
    case, _, profile = mutated()
    profile["class"] = "consumer"
    add("wrong profile class", case, PROFILES_PATH, f"{field}.class")
    case, _, profile = mutated()
    profile["sources"]["invariants"]["selectors"].remove(
        f'$.invariants[?(@.id=="{AUDIT_INVARIANT_ID}")]'
    )
    add("audit invariant stripped", case, PROFILES_PATH, selectors.format("invariants"))
    case, _, profile = mutated()
    profile["sources"]["contracts"]["selectors"].remove(
        f'$.contracts[?(@.id=="{AUDIT_CONTRACT_ID}")]'
    )
    add("audit contract stripped", case, PROFILES_PATH, selectors.format("contracts"))
    case, _, profile = mutated()
    profile["sources"]["invariants"]["selectors"].remove(
        '$.invariants[?(@.id=="L9-HARD-001")]'
    )
    add(
        "contract closure broken",
        case,
        PROFILES_PATH,
        selectors.format("invariants"),
        "does not select",
    )
    case, _, profile = mutated()
    profile["sources"]["invariants"]["selectors"].append("$.invariants[*]")
    add(
        "arbitrary wildcard selector",
        case,
        PROFILES_PATH,
        selectors.format("invariants"),
    )
    case, _, profile = mutated()
    profile["sources"]["authority_model"]["selectors"].append("$.profile_publication")
    add(
        "publication authority selected",
        case,
        PROFILES_PATH,
        selectors.format("authority_model"),
    )
    case, _, profile = mutated()
    profile["sources"]["capabilities"] = {"selectors": ["$.global_rules"]}
    add("unpinned source added", case, PROFILES_PATH, f"{field}.sources")
    case, _, profile = mutated()
    profile["purpose"] += " Bound through skills/l9-auditor."
    add(
        "skill dependency",
        case,
        PROFILES_PATH,
        field,
        "must not reference or depend on a skill",
    )
    case, _, profile = mutated()
    profile["purpose"] = "Rebound to a different meaning."
    add("@1 purpose changed in place", case, PROFILES_PATH, f"{field}.digest")
    case, _, profile = mutated()
    profile["output"]["schema"] = "l9.projection.coding-agent-execution/v1"
    add("output schema borrowed", case, PROFILES_PATH, f"{field}.output")
    case, _, profile = mutated()
    profile["forbidden"].remove("execution_publication_or_merge_authority_grant")
    add("merge boundary dropped", case, PROFILES_PATH, f"{field}.forbidden")
    case, _, profile = mutated()
    profile["grants"] = ["merge"]
    add("undeclared field added", case, PROFILES_PATH, f"{field}.keys")
    # Ledger-side and binding cases leave the profile untouched.
    case, _, _ = mutated()
    contract(case, AUDIT_CONTRACT_ID)["source_invariants"].remove(AUDIT_INVARIANT_ID)
    add(
        "audit contract no longer cites its law",
        case,
        CONTRACTS_PATH,
        f"contracts[{AUDIT_CONTRACT_ID}].source_invariants",
    )
    case, _, _ = mutated()
    contract(case, AUDIT_CONTRACT_ID)["source_invariants"].append("L9-GT-001")
    add(
        "audit contract cites an unselected invariant",
        case,
        PROFILES_PATH,
        selectors.format("invariants"),
        "does not select",
    )
    case, _, _ = mutated()
    case[INVARIANTS_PATH]["invariants"].remove(
        _unique_entry(case[INVARIANTS_PATH]["invariants"], "id", AUDIT_INVARIANT_ID)[0]
    )
    add(
        "audit invariant deleted",
        case,
        PROFILES_PATH,
        selectors.format("invariants"),
        "must resolve to exactly one record",
    )
    case, _, _ = mutated()
    _unique_entry(case[INVARIANTS_PATH]["invariants"], "id", AUDIT_INVARIANT_ID)[0][
        "scope"
    ] = "domain"
    add(
        "audit invariant demoted from global",
        case,
        PROFILES_PATH,
        selectors.format("invariants"),
        "must have scope global",
    )
    case, _, _ = mutated()
    del case[PROFILES_PATH]["forbidden_constraints"]["definitions"][
        "skill_command_or_routing_semantics"
    ]
    add(
        "forbidden category unresolved",
        case,
        PROFILES_PATH,
        "forbidden_constraints.definitions.skill_command_or_routing_semantics",
    )
    case, _, _ = mutated()
    case[PROFILES_PATH]["forbidden_constraints"]["definitions"][
        "skill_command_or_routing_semantics"
    ].pop("excluded_selections")
    add(
        "payload_excludes without excluded_selections",
        case,
        PROFILES_PATH,
        "forbidden_constraints.definitions.skill_command_or_routing_semantics",
    )
    case, _, _ = mutated()
    case[PROFILES_PATH]["forbidden_constraints"]["definitions"][
        "obligation_not_admitted_in_a_selected_source"
    ]["criterion"] = "unknown_criterion"
    add(
        "undeclared criterion name",
        case,
        PROFILES_PATH,
        "forbidden_constraints.definitions.obligation_not_admitted_in_a_selected_source",
    )
    case, _, profile = mutated()
    profile["purpose"] = datetime.datetime(2026, 12, 1, tzinfo=datetime.timezone.utc)
    add(
        "non-serializable profile entry",
        case,
        PROFILES_PATH,
        f"{field}.digest",
        "not canonical-JSON serializable",
    )
    case, _, _ = mutated()
    case[COMPILER_MANIFEST_PATH]["requires"]["artifact_schemas"].remove(
        "auditor_execution_projection.schema.yaml"
    )
    add("payload schema unregistered", case, AUDITOR_SCHEMA_PATH, "schema")
    case, _, _ = mutated()
    case[AUDITOR_SCHEMA_PATH]["governed_by"]["projection_profile_ref"] = (
        CODING_PROFILE_ID
    )
    add(
        "payload schema governed by another profile",
        case,
        AUDITOR_SCHEMA_PATH,
        "schema",
    )
    case, _, _ = mutated()
    case["semantics/coding_agent_execution_projection.schema.yaml"]["properties"][
        "schema"
    ]["const"] = AUDITOR_OUTPUT_SCHEMA
    add("output schema declared twice", case, AUDITOR_SCHEMA_PATH, "schema")
    case, _, _ = mutated()
    case[COMPOSITION_PROFILES_PATH]["profiles"].append(
        {
            "id": "l9.compose/auditor-execution@1",
            "composes": {"projection_profile": AUDITOR_PROFILE_ID},
        }
    )
    add("composition registered at @1", case, COMPOSITION_PROFILES_PATH, "profiles")
    case, _, _ = mutated()
    registration, _ = _unique_entry(
        case[CANONICAL_SOURCES_PATH]["sources"], "path", CONTRACTS_PATH
    )
    registration["projection_allowed"] = False
    add("source not projectable", case, PROFILES_PATH, "source_classes.contracts")
    definitions = "forbidden_constraints.definitions.{}"
    case, _, _ = mutated()
    case[PROFILES_PATH]["forbidden_constraints"]["definitions"][
        "execution_publication_or_merge_authority_grant"
    ]["excluded_selections"].append(
        {"source_class": "authority_model", "selector": "$.human_authority"}
    )
    add(
        "exclusion overlaps a selected section",
        case,
        PROFILES_PATH,
        definitions.format("execution_publication_or_merge_authority_grant"),
        "overlaps",
    )
    case, _, _ = mutated()
    case[PROFILES_PATH]["forbidden_constraints"]["definitions"][
        "repository_local_policy_as_global_law"
    ]["excluded_selections"].append(
        {"source_class": "invariants", "selector": '$.invariants[?(@.scope=="global")]'}
    )
    add(
        "exclusion filter covers selected records",
        case,
        PROFILES_PATH,
        definitions.format("repository_local_policy_as_global_law"),
        "overlaps",
    )
    return cases


def _check_rc037_negative_cases(docs: dict[str, dict], report: Report) -> int | None:
    try:
        cases = _rc037_negative_cases(docs)
    except (KeyError, StopIteration, ValueError, IndexError, TypeError) as exc:
        # A prerequisite of the fixtures (composition profiles, the coding-agent
        # payload schema, ...) is missing or unreadable: report it, run nothing.
        report.fail(
            "RC-037",
            VALIDATOR_PATH,
            "negative_case",
            "fixture construction",
            f"RC-037-NEG fixtures could not be built: {exc!r}",
        )
        return None
    for label, candidate, target, reason in cases:
        candidate_report = Report()
        _evaluate_rc037(candidate, candidate_report)
        prefix = f"FAIL RC-037 {target}="
        if not any(
            f.startswith(prefix) and reason in f for f in candidate_report.failures
        ):
            report.fail(
                "RC-037",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {target}",
            )
    if not any(
        f.startswith(f"FAIL RC-037 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-037-NEG",
            f"{len(cases)} auditor execution projection negative cases fail closed at their intended field",
        )
    return len(cases)


def check_rc037(docs: dict[str, dict], report: Report) -> int | None:
    """Validate the auditor-execution@1 profile and run its RC-037-NEG suite.

    Args:
        docs: Parsed canonical sources keyed by repository path.
        report: Receives an RC-037 failure for each structural defect, then one
            RC-037 and one RC-037-NEG pass line when the baseline holds.

    Returns:
        The number of RC-037-NEG cases that ran, or None when the baseline failed
        and the negative suite therefore did not run.
    """
    before = len(report.failures)
    _evaluate_rc037(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-037",
            f"{AUDITOR_PROFILE_ID} exists once as a Cursor-Governance runtime profile, selects exactly "
            f"{len(AUDITOR_INVARIANT_IDS)} global invariants, {len(AUDITOR_CONTRACT_IDS)} global contracts "
            f"closed over their source_invariants (including {AUDIT_CONTRACT_ID} citing {AUDIT_INVARIANT_ID}), "
            f"and {len(CODING_AUTHORITY_SECTIONS)} authority_model sections by exact id from registered "
            f"projectable ledgers, emits {AUDITOR_OUTPUT_SCHEMA} governed by one registered payload schema, "
            "resolves every forbidden category to a declared criterion, has no composition, and names no skill",
        )
        return _check_rc037_negative_cases(docs, report)
    return None


# RC-037-REC release-record counts. The v3.46.0 record, ADR-043 and the lane spec
# state how many RC-037 and RC-034 negative cases exist; RC-037-NEG and RC-034-NEG
# report that number as len(cases). The record went stale once (25 and 40 stated,
# 28 and 44 run), so each statement is read back and compared with the count the
# validator computes. A statement that cannot be found is a failure, never a pass.
RC037_RECORD_STATEMENTS: tuple[tuple[str, str, str], ...] = (
    (
        "docs/semantic-foundation/v3.46.0/README.md",
        "RC-037-NEG",
        r"RC-037, with (\d+) negative cases",
    ),
    (
        "docs/semantic-foundation/v3.46.0/RELEASE_VALIDATION.md",
        "RC-037-NEG",
        r"\*\*RC-037-NEG\*\*: all (\d+) mutations",
    ),
    (
        "docs/semantic-foundation/v3.46.0/RELEASE_VALIDATION.md",
        "RC-034-NEG",
        r"\*\*RC-034-NEG\*\* has (\d+) cases",
    ),
    (
        "docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md",
        "RC-037-NEG",
        r"\*\*RC-037-NEG\*\* carries (\d+) mutations",
    ),
    (
        "docs/candidates/auditor-execution-v1/LANE_SPEC.md",
        "RC-037-NEG",
        r"all RC-037-NEG cases fail closed at their intended field \((\d+) at this draft\)",
    ),
)
# RELEASE_VALIDATION.md names the label range of the RC-034 successor-path cases.
RC034_SUCCESSOR_RANGE_STATEMENT = (
    "docs/semantic-foundation/v3.46.0/RELEASE_VALIDATION.md",
    r"including (D\d+)\u2013(D\d+) for the successor path",
)
RC034_FIRST_SUCCESSOR_CASE = 33
# Every file of the record that may name that range; each statement must match (F-299-1).
RC034_SUCCESSOR_RANGE_FILES = (
    "docs/semantic-foundation/v3.46.0/README.md",
    "docs/semantic-foundation/v3.46.0/RELEASE_VALIDATION.md",
    "docs/semantic-foundation/v3.46.0/MANIFEST.md",
    "docs/adr/ADR-043-independent-audit-and-auditor-execution-projection.md",
    "docs/candidates/auditor-execution-v1/LANE_SPEC.md",
)
RC034_SUCCESSOR_RANGE_ANY = re.compile(r"\b(D33)\s*[\u2013-]\s*(D\d+)\b")
# The statements above belong to this release record and are bound to it.
RC037_RECORD_RELEASE = "v3.46.0"


def _release_under_validation(root: Path, release: str | None) -> str | None:
    """The release SC-008 validates: the named one, else the highest version directory."""
    if release is not None:
        return release
    base = root / "docs" / "semantic-foundation"
    versions = sorted(
        (p.name for p in base.iterdir() if p.is_dir()) if base.is_dir() else [],
        key=lambda name: ([int(n) for n in re.findall(r"\d+", name)], name),
    )
    return versions[-1] if versions else None


def check_rc037_release_record(
    root: Path,
    release: str | None,
    rc037_cases: int | None,
    rc034_cases: int | None,
    report: Report,
) -> None:
    """Compare the negative-case counts the v3.46.0 record states with the suites that ran.

    The statements are bound to the v3.46.0 record, so the check applies only while
    v3.46.0 is the release under validation; a later release validates its own
    record. The counts come from the suites check_rc037 and check_rc034 actually
    ran, never from rebuilding fixtures on an invalid baseline.

    Args:
        root: Repository root.
        release: The --release argument, or None for the highest release.
        rc037_cases: RC-037-NEG cases that ran, or None when the baseline failed.
        rc034_cases: RC-034-NEG cases that ran, or None when the baseline failed.
        report: Receives one RC-037-REC failure per differing, missing or
            uncomparable statement, else one pass line.
    """
    validated = _release_under_validation(root, release)
    if validated != RC037_RECORD_RELEASE:
        report.ok(
            "RC-037-REC",
            f"not applicable to release {validated}: the counts it compares are bound to the "
            f"{RC037_RECORD_RELEASE} record",
        )
        return
    before = len(report.failures)
    for check, ran in (("RC-037-NEG", rc037_cases), ("RC-034-NEG", rc034_cases)):
        if ran is None:
            report.fail(
                "RC-037-REC",
                VALIDATOR_PATH,
                check,
                None,
                f"the {check} suite did not run because its baseline failed, so the stated "
                "count cannot be compared",
            )
    if len(report.failures) != before:
        return
    labels = [case[0].split()[0] for case in _rc034_negative_cases()]
    counts = {"RC-037-NEG": rc037_cases, "RC-034-NEG": rc034_cases}
    texts: dict[str, str | None] = {}
    for rel in (
        {rel for rel, _, _ in RC037_RECORD_STATEMENTS}
        | {RC034_SUCCESSOR_RANGE_STATEMENT[0]}
        | set(RC034_SUCCESSOR_RANGE_FILES)
    ):
        try:
            texts[rel] = (root / rel).read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            texts[rel] = None
            report.fail("RC-037-REC", rel, "read", "-", f"unreadable: {exc}")
    for rel, check, pattern in RC037_RECORD_STATEMENTS:
        text = texts[rel]
        if text is None:
            continue
        found = re.findall(pattern, text)
        if len(found) != 1:
            report.fail(
                "RC-037-REC",
                rel,
                check,
                len(found),
                f"expected exactly one statement of the {check} count matching {pattern!r}",
            )
            continue
        if int(found[0]) != counts[check]:
            report.fail(
                "RC-037-REC",
                rel,
                check,
                int(found[0]),
                f"states {found[0]} cases but the validator runs {counts[check]}",
            )
    successors = sorted(
        (label for label in labels if int(label[1:3]) >= RC034_FIRST_SUCCESSOR_CASE),
        key=lambda label: int(label[1:3]),
    )
    rel, pattern = RC034_SUCCESSOR_RANGE_STATEMENT
    text = texts[rel]
    if text is not None:
        found = re.findall(pattern, text)
        expected = (successors[0], successors[-1]) if successors else None
        if len(found) != 1 or tuple(found[0]) != expected:
            report.fail(
                "RC-037-REC",
                rel,
                "RC-034-NEG successor range",
                found,
                f"must state exactly one successor-path range {expected!r}",
            )
    expected = (successors[0], successors[-1]) if successors else None
    for rel in RC034_SUCCESSOR_RANGE_FILES:
        text = texts.get(rel)
        if text is None:
            continue
        for line_no, line in enumerate(text.splitlines(), 1):
            for found in RC034_SUCCESSOR_RANGE_ANY.findall(line):
                if tuple(found) != expected:
                    report.fail(
                        "RC-037-REC",
                        f"{rel}:{line_no}",
                        "RC-034-NEG successor range",
                        "\u2013".join(found),
                        f"states a successor-path range other than {expected!r}",
                    )
    if len(report.failures) == before:
        report.ok(
            "RC-037-REC",
            f"the v3.46.0 record, ADR-043 and the lane spec state {counts['RC-037-NEG']} RC-037-NEG and "
            f"{counts['RC-034-NEG']} RC-034-NEG cases, as the validator runs them, and the RC-034 "
            f"successor-path range {successors[0]}\u2013{successors[-1]}",
        )


# RC-029 ProductKind exception closure. A product-kind exception is canonical
# law admitted by the ProductKind owner (product_kinds.yaml#kind_exceptions)
# that lets one exactly identified product keep its kind while an enumerated
# set of that kind's obligations is displaced. RC-029 pins the single admitted
# exception and the exception model exactly (field pins plus a canonical
# digest), proves every displaced obligation resolves to real, unprotected
# law of the excepted kind, proves each ledger that states kind law carries
# the exact-product qualifier, and evaluates ProductTopology witnesses under
# l9.contract/product-kind@1: ordinary Node and Dependency witnesses and the
# exact Memory hosted-service topology resolve; copied, unbound, malformed,
# unauthorized, authority-inflating, and security-relaxing claims are invalid.
PRODUCT_KINDS_PATH = "semantics/product_kinds.yaml"
ARCH_RULES_PATH = "semantics/architecture_rules.yaml"
ARCH_PATTERNS_PATH = "semantics/architecture_patterns.yaml"
DEPENDENCY_ARCHETYPES_PATH = "semantics/dependency_archetypes.yaml"
TOPOLOGY_SCHEMA_PATH = "semantics/product_topology.schema.yaml"
MANIFEST_SCHEMA_PATH = "semantics/product_manifest.schema.yaml"
SOLVER_CATALOG_PATH = "semantics/solver_catalog.yaml"
REGISTRY_PATH = "semantics/repository_registry.yaml"
RC029_ADR_PATH = "docs/adr/ADR-011-product-kind-node-dependency-taxonomy.md"
RC029_ADR_ANCHOR = "amendment-2026-10-14-memory-hosted-service-exception"
# GitHub derives the anchor above from this heading's text.
RC029_ADR_HEADING = "## Amendment 2026-10-14: Memory hosted-service exception"
RC029_OWNER = "Quantum-L9/.github"
RC029_EXCEPTION_ID = "l9.product-kind-exception/memory-hosted-service@1"
RC029_EXCEPTION_PATH = "kind_exceptions[0]"
# sha256 of json.dumps(<entry>, sort_keys=True, separators=(",", ":")). Any
# change to the admitted bytes, pinned field or not, needs a reviewed
# validator change and a new dated ADR-011 amendment.
RC029_EXCEPTION_DIGEST = (
    "f811ec16abd18e61be27027d44941a3a7030e878d4efecc281be6652a4d3fc41"
)
RC029_MODEL_DIGEST = "2170c30e211e087184f4943912fb36ce956851bee6ac6136abd0f3b11ee499d8"
RC029_SUBJECT = {
    "product_ref": "l9-graphiti-memory:product/l9-graphite-memory",
    "canonical_repository": "Quantum-L9/l9-graphiti-memory",
    "repository_ref": "l9-graphiti-memory",
    "archetype_ref": "l9.dependency-archetype/semantic-subsystem@1",
    "applies_from_release": "3.0.0",
}
RC029_EFFECTIVE_MODELS = {
    "consumption_model": "remote_invocation",
    "deployment_model": "independent_runtime",
}
RC029_PROTOCOL = "mcp_streamable_http"
RC029_REMOTE = {
    "protocol": RC029_PROTOCOL,
    "authentication": "required",
    "authorization": "namespace_scoped",
    "gate_routing": "ordinary_agent_mcp_requests_are_actor_to_service_consumption_not_gate_routed_inter_product_work",
}
RC029_PERSISTENCE_REF = "technology_capabilities.yaml#technologies[postgresql]"
RC029_DEPLOYMENT = {
    "hosting": "one_independent_operational_service",
    "process_lifecycle_owner": "product",
    "operational_health_owner": "product",
    "canonical_persistence": {
        "technology_ref": RC029_PERSISTENCE_REF,
        "role": "shared_canonical_persistence_backend",
        "semantic_owner_unchanged": True,
    },
    "hosting_coordinate": "deployment_owned",
}
RC029_IDENTITY = {
    "identity_dimensions": ["product_identity", "release_identity", "runtime_identity"],
    "runtime_identity_rule": "RuntimeIdentity(memory_service_instance) = RuntimeIdentity(admitted Memory service "
    "deployment); it is never ConstellationIdentity and confers no Gate admission or routability.",
}
RC029_HOSTED_ADMISSION = {
    "states": [
        "deployed",
        "release_identity_bound",
        "runtime_identity_bound",
        "authentication_enforced",
        "health_ready",
        "service_admitted",
        "degraded_or_current",
        "withdrawn",
    ],
    "rule": "Successful deployment does not self-admit the Memory service; service admission binds the exact admitted "
    "release and never confers Constellation identity, Gate admission, or routability.",
    "topology_declaration": {
        "field": "admission.kind_specific_requirements",
        "requires": "service_admitted",
    },
    "distinctions": {
        "declaration": "A bound ProductTopology declares service_admitted as a kind-specific admission requirement.",
        "resolution": "Product release admission resolves that requirement under l9.contract/product-release@1 "
        "without admitting any running service.",
        "admission": "Only the applicable target-class authority admits an exact running Memory service deployment; "
        "topology validation, release admission, and deployment never do.",
    },
}
_RC029_PK = "product_kinds.yaml#kinds.dependency."
_RC029_RULE = "architecture_rules.yaml#rules[l9.arch-rule/product-kind-dependency@1].derive.architecture_obligations."
_RC029_PATTERN = "architecture_patterns.yaml#patterns[l9.pattern/dependency-package@1]."
_RC029_ARCHETYPES = "dependency_archetypes.yaml#"
_RC029_REMOTE_ONLY = "remote_invocation_through_authenticated_mcp_streamable_http_only"
_RC029_ONE_SERVICE = "independent_runtime_as_one_operational_service"
_RC029_OWNED_LIFECYCLE = "product_owned_server_process_lifecycle_and_operational_health"
_RC029_SERVICE_RUNTIME = "service_runtime_identity_rule"
RC029_DEPARTURES = {
    _RC029_PK + "consumption_model": _RC029_REMOTE_ONLY,
    _RC029_PK + "deployment_model": _RC029_ONE_SERVICE,
    _RC029_PK + "requires.consumer_owned_process_lifecycle": _RC029_OWNED_LIFECYCLE,
    _RC029_PK
    + "forbidden.remote_invocation_as_canonical_consumption": "remote_invocation_only_through_authenticated_mcp_streamable_http",
    _RC029_PK
    + "identity_dimensions": "product_release_and_service_runtime_identity_without_constellation_identity",
    _RC029_PK + "runtime_identity_rule": _RC029_SERVICE_RUNTIME,
    _RC029_PK
    + "consumer_binding_required": "hosted_service_admission_and_remote_consumer_authentication",
    _RC029_RULE + "local_composition": _RC029_REMOTE_ONLY,
    _RC029_RULE + "consumer_bound_artifact": _RC029_ONE_SERVICE,
    _RC029_RULE + "consumer_owned_process_lifecycle": _RC029_OWNED_LIFECYCLE,
    _RC029_PATTERN + "lifecycle": _RC029_OWNED_LIFECYCLE,
    _RC029_PATTERN + "runtime_identity": _RC029_SERVICE_RUNTIME,
    _RC029_PATTERN
    + "preconditions.independent_deployment_not_required": _RC029_ONE_SERVICE,
    _RC029_PATTERN
    + "guarantees.consumer_owns_process_lifecycle": _RC029_OWNED_LIFECYCLE,
    _RC029_PATTERN
    + "guarantees.canonical_consumption_is_local_composition": _RC029_REMOTE_ONLY,
    _RC029_PATTERN
    + "guarantees.canonical_deployment_is_consumer_bound_artifact": _RC029_ONE_SERVICE,
    _RC029_PATTERN
    + "forbidden.separate_runtime_identity_without_explicit_node_binding": _RC029_SERVICE_RUNTIME,
    _RC029_ARCHETYPES
    + "global_rules.dependencies_are_locally_composed": _RC029_REMOTE_ONLY,
    _RC029_ARCHETYPES
    + "global_rules.dependency_runtime_identity_is_consumer_bound": _RC029_SERVICE_RUNTIME,
    _RC029_ARCHETYPES
    + "archetypes[l9.dependency-archetype/semantic-subsystem@1].properties.consumer_bound_runtime": _RC029_OWNED_LIFECYCLE,
}
RC029_PROTECTED_REQUIREMENTS = frozenset(
    {
        "installable_artifact",
        "public_programmatic_contract",
        "no_independent_constellation_runtime_identity",
        "no_independent_constellation_identity",
        "actor_identity_when_local_authorship_is_material",
        "surface_identity_when_local_surface_affects_governance_or_projection",
        "product_release_admission",
    }
)
RC029_PROTECTED_PROHIBITIONS = frozenset(
    {
        "implicit_gate_registration",
        "independent_constellation_identity_as_dependency",
        "provider_identity_as_product_identity",
    }
)
RC029_PROTECTED = RC029_PROTECTED_REQUIREMENTS | RC029_PROTECTED_PROHIBITIONS
RC029_RETAINED_REQUIREMENTS = RC029_PROTECTED_REQUIREMENTS | frozenset(
    {
        "l9.pattern/dependency-package@1",
        "canonical_semantic_ownership_by_the_memory_semantic_owner",
        "actor_attribution_for_every_consequential_memory_operation",
        "tenant_isolation",
        "namespace_authorization",
        "credential_protection",
        "lifecycle_consistency",
        "provenance",
        "immutable_release_identity",
        "deployment_admission",
    }
)
RC029_FORBIDDEN = frozenset(
    {
        "constellation_identity_through_exception",
        "gate_admission_through_exception",
        "gate_routing_authority_through_exception",
        "node_archetype_binding_through_exception",
        "runnable_node_pattern_requirement_through_exception",
        "peer_url_awareness_through_exception",
        "unauthenticated_remote_consumption",
        "credential_material_in_topology_or_exception",
        "exception_inheritance_by_another_product",
        "hosting_coordinate_as_semantic_category",
    }
)
RC029_BINDING_REQUIRES = [
    "topology_declares_kind_exception_ref_equal_to_the_exception_id",
    "exception_catalog_is_exactly_the_admitted_set",
    "exception_status_is_admitted",
    "exception_authority_owner_is_the_product_kind_owner",
    "exception_kind_equals_declared_product_kind",
    "subject_product_ref_equals_declared_product_id",
    "subject_canonical_repository_equals_declared_identity_canonical_repository",
    "subject_archetype_ref_equals_declared_product_archetype_ref",
    "subject_repository_ref_resolves_to_a_current_repository_registry_entry_with_the_same_coordinate",
    "release_admitted_under_the_claim_is_at_or_after_subject_applies_from_release",
]
RC029_MODEL_RULES = [
    "exception_applies_only_to_its_exact_subject",
    "matching_configuration_without_exact_subject_binding_is_invalid",
    "exception_displaces_only_its_enumerated_obligations",
    "undisplaced_kind_archetype_and_global_obligations_remain_in_force",
    "exception_never_changes_product_kind_archetype_or_archetype_catalog",
    "exception_never_grants_constellation_identity_gate_admission_or_routing_authority",
    "exception_never_relaxes_security_attribution_isolation_authorization_provenance_or_admission",
    "malformed_unadmitted_or_unbound_exception_claim_is_invalid_not_ignored",
    "absent_exception_claim_means_kind_law_applies_unmodified",
    "release_floor_is_a_product_kind_release_obligation_enforced_at_product_release_admission_through_l9_contract_product_release_at_1",
    "hosting_coordinates_remain_deployment_owned_and_are_not_semantic_categories",
]
RC029_EXCEPTION_KEYS = frozenset(
    {
        "id",
        "status",
        "kind",
        "authority",
        "subject",
        "purpose",
        "effective_models",
        "remote_consumption",
        "deployment",
        "identity",
        "departures",
        "retained_requirements",
        "retained_prohibitions",
        "hosted_service_admission",
        "forbidden",
    }
)
RC029_NODE_ONLY_ADMISSION = frozenset({"gate_admitted", "routable"})
RC029_CREDENTIAL_KEYS = frozenset(
    {
        "token",
        "tokens",
        "secret",
        "secrets",
        "password",
        "dsn",
        "credential",
        "credentials",
        "api_key",
        "bearer",
    }
)
RC029_CREDENTIAL_VALUE = re.compile(
    r"[a-z][a-z0-9+.-]*://[^/\s:@]+:[^@\s]+@|\bbearer\s+\S+|\b(?:ghp|gho|sk)_[A-Za-z0-9]{8,}",
    re.IGNORECASE,
)
# Identity dimensions whose applicability ProductKind law decides; actor and
# surface are conditional obligations of every kind.
RC029_KIND_DIMENSIONS = {
    "product": "product_identity",
    "release": "release_identity",
    "runtime": "runtime_identity",
    "constellation": "constellation_identity",
}
# Global rules that scope kind law; True must be present, and the bare,
# unconditional spelling must be absent.
RC029_GLOBAL_QUALIFIERS = (
    (
        PRODUCT_KINDS_PATH,
        "product_kind_is_determined_by_canonical_consumption_and_deployment_model_unless_an_admitted_product_kind_exception_binds_the_exact_product",
        "product_kind_is_determined_by_canonical_consumption_and_deployment_model",
    ),
    (
        PRODUCT_KINDS_PATH,
        "kind_law_applies_unmodified_unless_an_admitted_product_kind_exception_binds_the_exact_product",
        None,
    ),
    (
        PRODUCT_KINDS_PATH,
        "product_kind_exception_is_not_a_product_kind_archetype_or_waiver_class",
        None,
    ),
    (
        PRODUCT_KINDS_PATH,
        "product_kind_exception_is_admitted_only_by_the_product_kind_owner",
        None,
    ),
    (
        ARCH_RULES_PATH,
        "kind_rule_obligations_apply_unmodified_unless_an_admitted_product_kind_exception_binds_the_exact_product",
        None,
    ),
    (
        ARCH_PATTERNS_PATH,
        "pattern_obligations_apply_unmodified_unless_an_admitted_product_kind_exception_displaces_them_for_its_exact_product",
        None,
    ),
    (
        DEPENDENCY_ARCHETYPES_PATH,
        "archetype_obligations_apply_unmodified_unless_an_admitted_product_kind_exception_displaces_them_for_its_exact_product",
        None,
    ),
)
RC029_DEP_GUARANTEE = "dependency_means_local_composition_plus_consumer_bound_artifact"
RC029_TOPOLOGY_GUARANTEE = "product_kind_constrains_consumption_and_deployment"
RC029_KIND_CONTRACT = {
    "purpose_suffix": "an exactly bound admitted product-kind exception is the only departure from that classification.",
    "source_invariants": ["L9-MONOTONIC-001"],
    "applies_to": ["product_kind_exception_claims"],
    "requires": [
        "exactly_bound_admitted_product_kind_exception_when_declared_models_depart_from_kind"
    ],
    "guarantees": [
        RC029_DEP_GUARANTEE
        + "_unless_an_admitted_product_kind_exception_binds_the_exact_product",
        "product_kind_exception_displaces_only_enumerated_obligations_of_its_exact_subject",
        "product_kind_exception_preserves_kind_archetype_and_all_undisplaced_obligations",
    ],
    "forbidden": [
        "product_kind_exception_claimed_without_exact_subject_binding",
        "product_kind_exception_admitted_by_the_subject_or_a_consumer",
        "product_kind_exception_used_to_acquire_constellation_identity_gate_admission_or_routing_authority",
        "product_kind_exception_used_to_relax_security_attribution_isolation_authorization_or_admission",
    ],
    "outcomes": {
        "resolved": "declared_kind_consumption_deployment_and_archetype_are_coherent_directly_or_through_an_exactly_bound_admitted_product_kind_exception",
        "invalid": "declared_kind_conflicts_with_consumption_or_deployment_without_an_exactly_bound_admitted_product_kind_exception",
    },
}
RC029_TOPOLOGY_GUARANTEE_QUALIFIED = (
    RC029_TOPOLOGY_GUARANTEE
    + "_except_as_an_exactly_bound_admitted_product_kind_exception_enumerates"
)
RC029_DEPENDENCY_TERM_RULES = [
    "departs_only_through_an_admitted_product_kind_exception_bound_to_the_exact_product"
]
RC029_MANIFEST_GATE_ITEMS = (
    "product_kind_exception_absent_or_exactly_bound_and_admitted",
)
RC029_MANIFEST_RULE = "manifest_product_kind_exception_ref_is_required_when_the_source_topology_declares_one"
# ProductTopology and ProductManifest are release-independent; the release
# floor binds at product release admission through this contract.
RC029_RELEASE_CONTRACT = "l9.contract/product-release@1"
DEPENDENCY_MODEL_PATH = "semantics/semantic_dependency_model.yaml"
RC029_SOLVER_FLAG = (
    "applies_admitted_product_kind_exceptions_only_by_exact_subject_binding"
)
RC029_EXCEPTION_SELECTOR = "$.kind_exceptions"
RC029_STAGE_PROFILES = (
    "l9.projection/stage-product-topology@2",
    "l9.projection/stage-semantic-resolution@2",
)
# authority_model.yaml#profile_publication.existing_profile_versions_are_immutable:
# the three @1 profiles stay byte-for-byte as admitted (canonical digest of
# the parsed entry at aedf271), and each @2 successor adds exactly these
# selections while preserving every predecessor selection.
RC029_IMMUTABLE_PROFILE_DIGESTS = {
    "l9.projection/stage-product-topology@1": "a7493b1da0c00ad58494dd0f8a0dd7bc7f72a82b7a53a8fb95646ee653bfb420",
    "l9.projection/stage-semantic-resolution@1": "e59ea6d496a94d3a78eac40a95f195897e1a96d8f0250b832b902341adfce06f",
    "l9.projection/product-identity-topology@1": "e9d88e2772f26b73ef77e14337866a7a7a66161dd4ec2bbb9c09465dc2166972",
}
RC029_PROFILE_SUCCESSORS = {
    "l9.projection/stage-product-topology@1": (
        "l9.projection/stage-product-topology@2",
        {"product_kinds": ["$.kind_exception_model", "$.kind_exceptions"]},
    ),
    "l9.projection/stage-semantic-resolution@1": (
        "l9.projection/stage-semantic-resolution@2",
        {"product_kinds": ["$.kind_exceptions"]},
    ),
    "l9.projection/product-identity-topology@1": (
        "l9.projection/product-identity-topology@2",
        {"product_topology": ["$.product.kind_exception_ref"]},
    ),
}
RC029_REF_SEGMENT = re.compile(r"\.?([A-Za-z_]\w*)(?:\[([^\]]+)\])?")


def _rc029_digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _rc029_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-029", path, field, value, message)


def _rc029_by_id(entries: object, entry_id: str) -> dict | None:
    for entry in _list(entries):
        if _mapping(entry).get("id") == entry_id:
            return _mapping(entry)
    return None


def _rc029_contract(docs: dict[str, dict], contract_id: str) -> dict:
    return (
        _rc029_by_id(_mapping(docs.get(CONTRACTS_PATH)).get("contracts"), contract_id)
        or {}
    )


def _rc029_resolve_ref(docs: dict[str, dict], ref: object) -> object:
    """Resolve <ledger>.yaml#<seg>(.<seg>)*, seg = name | name[id], or None.

    A terminal name under a list is list membership; under a mapping it is a
    key. An entry id matches an ``id`` field of a list entry.
    """
    if not isinstance(ref, str) or "#" not in ref:
        return None
    ledger, _, pointer = ref.partition("#")
    node: object = docs.get(f"semantics/{ledger}")
    segments = RC029_REF_SEGMENT.findall(pointer)
    rebuilt = "".join(f".{n}[{i}]" if i else f".{n}" for n, i in segments)
    if node is None or not segments or rebuilt.lstrip(".") != pointer:
        return None
    for name, entry_id in segments:
        if isinstance(node, dict) and name in node:
            node = node[name]
        elif isinstance(node, list) and not entry_id and name in node:
            node = name
            continue
        else:
            return None
        if entry_id:
            node = _rc029_by_id(node, entry_id)
            if node is None:
                return None
    return node


def _rc029_tokens(node: object, found: set[str]) -> set[str]:
    """Every key and string leaf under ``node``."""
    if isinstance(node, dict):
        for key, value in node.items():
            found.add(str(key))
            _rc029_tokens(value, found)
    elif isinstance(node, list):
        for value in node:
            _rc029_tokens(value, found)
    elif isinstance(node, str):
        found.add(node)
    return found


def _rc029_kind_scope(docs: dict[str, dict], kind_name: str, ref: str) -> bool:
    """A displaced obligation must belong to the excepted kind's own law."""
    kind = _mapping(
        _mapping(_mapping(docs.get(PRODUCT_KINDS_PATH)).get("kinds")).get(kind_name)
    )
    ledger, _, pointer = ref.partition("#")
    if ledger == "product_kinds.yaml":
        return pointer.startswith(f"kinds.{kind_name}.")
    if ledger == "architecture_rules.yaml":
        match = re.match(r"rules\[([^\]]+)\]", pointer)
        rules = _mapping(docs.get(ARCH_RULES_PATH)).get("rules")
        rule = _rc029_by_id(rules, match.group(1)) if match else None
        return (
            rule is not None
            and _mapping(rule.get("when")).get("product_kind") == kind_name
        )
    if ledger == "architecture_patterns.yaml":
        match = re.match(r"patterns\[([^\]]+)\]", pointer)
        return bool(match) and match.group(1) in _list(kind.get("required_patterns"))
    if ledger != kind.get("archetype_catalog"):
        return False
    match = re.match(r"archetypes\[([^\]]+)\]", pointer)
    return match is None or match.group(1) == RC029_SUBJECT["archetype_ref"]


def _rc029_credentials(node: object, trail: str, found: list[str]) -> list[str]:
    """Credential-shaped keys or values anywhere under ``node``."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{trail}.{key}" if trail else str(key)
            if str(key).lower() in RC029_CREDENTIAL_KEYS:
                found.append(here)
            _rc029_credentials(value, here, found)
    elif isinstance(node, list):
        for index, value in enumerate(node):
            _rc029_credentials(value, f"{trail}[{index}]", found)
    elif isinstance(node, str) and RC029_CREDENTIAL_VALUE.search(node):
        found.append(trail)
    return found


def _rc029_model_problems(docs: dict[str, dict]) -> list[tuple[str, object, str]]:
    """Fail-closed pins of product_kinds.yaml#kind_exception_model."""
    model = _mapping(_mapping(docs.get(PRODUCT_KINDS_PATH)).get("kind_exception_model"))
    problems: list[tuple[str, object, str]] = []
    if (
        model.get("admission_authority") != RC029_OWNER
        or model.get("claim_field")
        != "product_topology.schema.yaml#properties.product.fields.kind_exception_ref"
    ):
        problems.append(
            (
                "kind_exception_model",
                model or None,
                "exception model must name the owner and the claim field",
            )
        )
    if model.get("binding_requires") != RC029_BINDING_REQUIRES:
        problems.append(
            (
                "kind_exception_model.binding_requires",
                model.get("binding_requires"),
                "binding requirements must be exactly the admitted set",
            )
        )
    if model.get("rules") != RC029_MODEL_RULES:
        problems.append(
            (
                "kind_exception_model.rules",
                model.get("rules"),
                "exception rules must be exactly the admitted set",
            )
        )
    for field, expected in (
        ("protected_requirements", RC029_PROTECTED_REQUIREMENTS),
        ("protected_prohibitions", RC029_PROTECTED_PROHIBITIONS),
    ):
        value = _list(model.get(field))
        if set(value) != expected or len(value) != len(expected):
            problems.append(
                (
                    f"kind_exception_model.{field}",
                    value,
                    "protected obligations must be exactly the admitted set",
                )
            )
    if _rc029_digest(model) != RC029_MODEL_DIGEST:
        problems.append(
            (
                "kind_exception_model.canonical_digest",
                _rc029_digest(model),
                "exception model bytes differ from the admitted model",
            )
        )
    return problems


def _rc029_departure_problems(
    docs: dict[str, dict], kind_name: str, departures: list
) -> list[tuple[str, object, str]]:
    label = f"{RC029_EXCEPTION_PATH}.departures"
    problems: list[tuple[str, object, str]] = []
    displaced: dict[str, object] = {}
    for index, departure in enumerate(departures):
        ref = _mapping(departure).get("displaces")
        target = _rc029_resolve_ref(docs, ref)
        terminal = ref.rsplit(".", 1)[-1] if isinstance(ref, str) else None
        touched = _rc029_tokens(target, {str(terminal)})
        here = f"{label}[{index}]"
        replacement = _mapping(departure).get("replacement")
        if target is None:
            problems.append(
                (
                    f"{here}.displaces",
                    ref,
                    "departure must resolve to a declared obligation",
                )
            )
        elif not _rc029_kind_scope(docs, kind_name, str(ref)):
            problems.append(
                (
                    f"{here}.scope",
                    ref,
                    "departure must displace the excepted kind's own law",
                )
            )
        if touched & RC029_PROTECTED:
            problems.append(
                (
                    f"{here}.protected",
                    sorted(touched & RC029_PROTECTED),
                    "departure may not displace a protected obligation",
                )
            )
        if replacement != RC029_DEPARTURES.get(str(ref)):
            problems.append(
                (
                    f"{here}.replacement",
                    replacement,
                    "replacement must be the admitted replacement",
                )
            )
        displaced[str(ref)] = _mapping(departure).get("replacement")
    if displaced != RC029_DEPARTURES or len(departures) != len(RC029_DEPARTURES):
        problems.append(
            (
                label,
                sorted(set(displaced) ^ set(RC029_DEPARTURES)),
                "departures must be exactly the admitted set",
            )
        )
    return problems


def _rc029_exception_problems(
    docs: dict[str, dict], entry: object
) -> list[tuple[str, object, str]]:
    """Fail-closed well-formedness, authority, and pins of the one exception."""
    label = RC029_EXCEPTION_PATH
    if not isinstance(entry, dict):
        return [(label, entry, "exception entry must be a mapping")]
    problems: list[tuple[str, object, str]] = []

    def pin(field: str, expected: object, message: str) -> None:
        if entry.get(field) != expected:
            problems.append((f"{label}.{field}", entry.get(field), message))

    if set(entry) != RC029_EXCEPTION_KEYS:
        problems.append(
            (
                label,
                sorted(set(entry) ^ RC029_EXCEPTION_KEYS),
                "exception keys must be exactly the admitted shape",
            )
        )
    pin("status", "admitted", "only an admitted exception may bind")
    authority = _mapping(entry.get("authority"))
    if (
        authority.get("owner") != RC029_OWNER
        or authority.get("authority_class") != "canonical"
    ):
        problems.append(
            (
                f"{label}.authority",
                entry.get("authority"),
                "exception must be canonical law admitted by the ProductKind owner",
            )
        )
    decision = str(authority.get("decision_ref") or "")
    if (
        decision != f"{RC029_ADR_PATH}#{RC029_ADR_ANCHOR}"
        or RC029_ADR_HEADING not in str(docs.get(RC029_ADR_PATH) or "")
    ):
        problems.append(
            (
                f"{label}.authority.decision_ref",
                decision or None,
                "decision must resolve to the dated ADR-011 amendment",
            )
        )
    kinds_doc = _mapping(docs.get(PRODUCT_KINDS_PATH))
    kind_name = str(entry.get("kind"))
    if kind_name not in _list(
        _mapping(kinds_doc.get("catalog_status")).get("admitted_kinds")
    ):
        problems.append(
            (
                f"{label}.kind",
                entry.get("kind"),
                "exception kind must be an admitted ProductKind",
            )
        )
    kind = _mapping(_mapping(kinds_doc.get("kinds")).get(kind_name))
    pin(
        "subject",
        RC029_SUBJECT,
        "exception subject must be the exact admitted Memory subject",
    )
    subject = _mapping(entry.get("subject"))
    repo = _rc029_by_id(
        _mapping(docs.get(REGISTRY_PATH)).get("repositories"),
        str(subject.get("repository_ref")),
    )
    coordinate = _mapping(_mapping(repo).get("coordinate"))
    if (
        repo is None
        or repo.get("lifecycle") != "current"
        or f"{coordinate.get('organization')}/{coordinate.get('repository')}"
        != subject.get("canonical_repository")
    ):
        problems.append(
            (
                f"{label}.subject.repository_ref",
                subject.get("repository_ref"),
                "subject repository must be a current registry entry with the same coordinate",
            )
        )
    catalog = _mapping(docs.get(f"semantics/{kind.get('archetype_catalog')}")).get(
        "archetypes"
    )
    if _rc029_by_id(catalog, str(subject.get("archetype_ref"))) is None:
        problems.append(
            (
                f"{label}.subject.archetype_ref",
                subject.get("archetype_ref"),
                "subject archetype must belong to the exception kind's catalog",
            )
        )
    terms = _mapping(_mapping(docs.get(VOCABULARY_PATH)).get("terms"))
    models = _mapping(entry.get("effective_models"))
    vocabulary_ok = all(
        models.get(name) in _mapping(_mapping(terms.get(name)).get("admitted_values"))
        for name in ("consumption_model", "deployment_model")
    )
    if not vocabulary_ok or models != RC029_EFFECTIVE_MODELS:
        problems.append(
            (
                f"{label}.effective_models",
                entry.get("effective_models"),
                "effective models must be admitted vocabulary values equal to the admitted departure",
            )
        )
    pin(
        "remote_consumption",
        RC029_REMOTE,
        "remote consumption must be authenticated, namespace-authorized MCP Streamable HTTP that is not Gate-routed inter-product work",
    )
    pin(
        "deployment",
        RC029_DEPLOYMENT,
        "deployment must be one product-owned service with unchanged semantic ownership and a deployment-owned coordinate",
    )
    persistence = _rc029_resolve_ref(
        docs,
        _mapping(_mapping(entry.get("deployment")).get("canonical_persistence")).get(
            "technology_ref"
        ),
    )
    if "persistence_provider" not in _list(_mapping(persistence).get("target_roles")):
        problems.append(
            (
                f"{label}.deployment.canonical_persistence",
                _mapping(entry.get("deployment")).get("canonical_persistence"),
                "persistence must resolve to a registered persistence-provider technology",
            )
        )
    pin(
        "identity",
        RC029_IDENTITY,
        "identity must add only service runtime identity, never Constellation identity",
    )
    pin(
        "hosted_service_admission",
        RC029_HOSTED_ADMISSION,
        "hosted admission must not self-admit or confer Gate admission or routability",
    )
    problems += _rc029_departure_problems(
        docs, kind_name, _list(entry.get("departures"))
    )
    for field, expected in (
        ("retained_requirements", RC029_RETAINED_REQUIREMENTS),
        ("retained_prohibitions", RC029_PROTECTED_PROHIBITIONS),
        ("forbidden", RC029_FORBIDDEN),
    ):
        value = _list(entry.get(field))
        if set(value) != expected or len(value) != len(expected):
            problems.append(
                (
                    f"{label}.{field}",
                    sorted(set(value) ^ expected),
                    f"{field} must be exactly the admitted set",
                )
            )
    credentials = _rc029_credentials(entry, label, [])
    if credentials:
        problems.append(
            (
                f"{label}.credentials",
                credentials,
                "credential material may not appear in an exception",
            )
        )
    if _rc029_digest(entry) != RC029_EXCEPTION_DIGEST:
        problems.append(
            (
                f"{label}.canonical_digest",
                _rc029_digest(entry),
                "exception bytes differ from the admitted exception",
            )
        )
    return problems


def _rc029_admitted_exception(
    docs: dict[str, dict], exception_id: object
) -> dict | None:
    """Only the exact, well-formed, owner-authorized exception can bind.

    A catalog holding anything but the exact admitted set, or a drifted
    exception model, binds nothing.
    """
    exceptions = _list(_mapping(docs.get(PRODUCT_KINDS_PATH)).get("kind_exceptions"))
    if [_mapping(e).get("id") for e in exceptions] != [
        RC029_EXCEPTION_ID
    ] or exception_id != RC029_EXCEPTION_ID:
        return None
    if _rc029_model_problems(docs) or _rc029_exception_problems(docs, exceptions[0]):
        return None
    return exceptions[0]


def _rc029_topology_coherence(
    docs: dict[str, dict], topology: dict
) -> list[tuple[str, str]]:
    """Evaluate l9.contract/product-kind@1 coherence for one ProductTopology."""
    found: list[tuple[str, str]] = []
    kinds = _mapping(_mapping(docs.get(PRODUCT_KINDS_PATH)).get("kinds"))
    product = _mapping(topology.get("product"))
    kind_name = product.get("kind")
    admitted = _list(
        _mapping(_mapping(docs.get(PRODUCT_KINDS_PATH)).get("catalog_status")).get(
            "admitted_kinds"
        )
    )
    if kind_name not in admitted:
        return [("product.kind", "kind is not an admitted ProductKind")]
    kind = _mapping(kinds.get(kind_name))
    catalog = _mapping(docs.get(f"semantics/{kind.get('archetype_catalog')}")).get(
        "archetypes"
    )
    if _rc029_by_id(catalog, str(product.get("archetype_ref"))) is None:
        found.append(
            ("product.archetype_ref", "archetype is not in the declared kind's catalog")
        )
    identity = _mapping(topology.get("identity"))
    dimensions = _mapping(identity.get("dimensions"))
    security = _mapping(topology.get("security"))
    required_patterns = set(
        _list(_mapping(topology.get("architecture")).get("required_pattern_refs"))
    )
    expected = {
        name: kind.get(name) for name in ("consumption_model", "deployment_model")
    }
    allowed_dimensions = set(_list(kind.get("identity_dimensions")))
    claim = product.get("kind_exception_ref")
    if claim is not None:
        entry = _rc029_admitted_exception(docs, claim)
        subject = _mapping(_mapping(entry).get("subject"))
        if entry is None:
            found.append(
                (
                    "product.kind_exception_ref",
                    "claim does not resolve to an admitted, well-formed exception",
                )
            )
        elif (
            entry.get("kind") != kind_name
            or subject.get("product_ref") != product.get("id")
            or subject.get("canonical_repository")
            != identity.get("canonical_repository")
            or subject.get("archetype_ref") != product.get("archetype_ref")
        ):
            found.append(
                (
                    "product.kind_exception_ref",
                    "claim is not bound to the exception's exact subject",
                )
            )
        else:
            expected = dict(_mapping(entry.get("effective_models")))
            allowed_dimensions = set(
                _list(_mapping(entry.get("identity")).get("identity_dimensions"))
            )
            protocol = _mapping(entry.get("remote_consumption")).get("protocol")
            if protocol not in _list(
                _mapping(topology.get("consumption")).get("public_entry_modes")
            ):
                found.append(
                    (
                        "consumption.public_entry_modes",
                        "the excepted remote protocol must be declared",
                    )
                )
            if not _list(security.get("authentication_contract_refs")):
                found.append(
                    (
                        "security.authentication_contract_refs",
                        "excepted remote consumption must be authenticated",
                    )
                )
            if not _list(security.get("authorization_contract_refs")):
                found.append(
                    (
                        "security.authorization_contract_refs",
                        "excepted remote consumption must be namespace-authorized",
                    )
                )
            for dimension in ("product", "release", "actor"):
                if _mapping(dimensions.get(dimension)).get("applicable") is not True:
                    found.append(
                        (
                            f"identity.dimensions.{dimension}",
                            "the exception retains product, release, and actor identity",
                        )
                    )
            # The exception's own identity dimensions are positive
            # obligations: the hosted service carries its own runtime
            # identity, which is never Constellation identity.
            if (
                "runtime_identity" in allowed_dimensions
                and _mapping(dimensions.get("runtime")).get("applicable") is not True
            ):
                found.append(
                    (
                        "identity.dimensions.runtime",
                        "the hosted Memory service's own runtime identity is required by the bound exception",
                    )
                )
            declaration = _mapping(
                _mapping(entry.get("hosted_service_admission")).get(
                    "topology_declaration"
                )
            )
            required = declaration.get("requires")
            declared = _list(
                _mapping(topology.get("admission")).get("kind_specific_requirements")
            )
            if not required or required not in declared:
                found.append(
                    (
                        "admission.kind_specific_requirements",
                        "the hosted-service admission requirement must be declared; declaring it does not admit a running service",
                    )
                )
    for name, value in (
        ("consumption_model", _mapping(topology.get("consumption")).get("model")),
        ("deployment_model", _mapping(topology.get("deployment")).get("model")),
    ):
        if value != expected.get(name):
            field = (
                "consumption.model"
                if name == "consumption_model"
                else "deployment.model"
            )
            found.append(
                (
                    field,
                    f"{name} contradicts the declared kind and no bound exception admits it",
                )
            )
    for dimension, coordinate in RC029_KIND_DIMENSIONS.items():
        if (
            _mapping(dimensions.get(dimension)).get("applicable") is True
            and coordinate not in allowed_dimensions
        ):
            found.append(
                (
                    f"identity.dimensions.{dimension}",
                    f"{coordinate} is not an identity dimension of this kind or bound exception",
                )
            )
    if not set(_list(kind.get("required_patterns"))) <= required_patterns:
        found.append(
            (
                "architecture.required_pattern_refs",
                "kind-required patterns are retained",
            )
        )
    if _rc029_credentials(topology, "", []):
        found.append(
            ("credentials", "credential material may not appear in a ProductTopology")
        )
    if kind_name == "dependency":
        node = _mapping(kinds.get("node"))
        if (
            _mapping(topology.get("communication")).get(
                "constellation_boundary_required"
            )
            is True
        ):
            found.append(
                (
                    "communication.constellation_boundary_required",
                    "a Dependency never participates in Gate-routed Constellation communication",
                )
            )
        if required_patterns & set(_list(node.get("required_patterns"))):
            found.append(
                (
                    "architecture.required_pattern_refs",
                    "a Dependency never requires Node patterns",
                )
            )
        if (
            set(
                _list(
                    _mapping(topology.get("admission")).get(
                        "kind_specific_requirements"
                    )
                )
            )
            & RC029_NODE_ONLY_ADMISSION
        ):
            found.append(
                (
                    "admission.kind_specific_requirements",
                    "a Dependency never acquires Gate admission or routability",
                )
            )
    return found


def _rc029_node_witness() -> dict:
    return {
        "schema": "l9.product-topology/v1",
        "product": {
            "id": "rc029-witness:product/ordinary-node",
            "kind": "node",
            "archetype_ref": "l9.node-archetype/semantic-capability@1",
        },
        "identity": {
            "canonical_repository": "Quantum-L9/rc029-ordinary-node",
            "dimensions": {
                "product": {"applicable": True},
                "release": {"applicable": True},
                "runtime": {"applicable": True},
                "constellation": {"applicable": True},
                "actor": {"applicable": True},
            },
        },
        "consumption": {"model": "remote_invocation"},
        "deployment": {"model": "independent_runtime"},
        "architecture": {
            "required_pattern_refs": [
                "l9.pattern/runnable-node@1",
                "l9.pattern/semantic-core-gate-adapter@1",
                "l9.pattern/authority-candidate-admission@1",
            ]
        },
        "communication": {"constellation_boundary_required": True},
        "admission": {"kind_specific_requirements": ["gate_admitted", "routable"]},
    }


def _rc029_dependency_witness() -> dict:
    return {
        "schema": "l9.product-topology/v1",
        "product": {
            "id": "rc029-witness:product/ordinary-dependency",
            "kind": "dependency",
            "archetype_ref": "l9.dependency-archetype/semantic-subsystem@1",
        },
        "identity": {
            "canonical_repository": "Quantum-L9/rc029-ordinary-dependency",
            "dimensions": {
                "product": {"applicable": True},
                "release": {"applicable": True},
                "runtime": {"applicable": False},
                "constellation": {"applicable": False},
                "actor": {"applicable": True},
            },
        },
        "consumption": {
            "model": "local_composition",
            "public_entry_modes": ["python_sdk"],
        },
        "deployment": {"model": "consumer_bound_artifact"},
        "architecture": {"required_pattern_refs": ["l9.pattern/dependency-package@1"]},
        "communication": {"constellation_boundary_required": False},
        "admission": {"kind_specific_requirements": []},
    }


def _rc029_memory_witness() -> dict:
    """The exact Memory hosted-service topology scenario."""
    return {
        "schema": "l9.product-topology/v1",
        "product": {
            "id": RC029_SUBJECT["product_ref"],
            "kind": "dependency",
            "archetype_ref": RC029_SUBJECT["archetype_ref"],
            "kind_exception_ref": RC029_EXCEPTION_ID,
        },
        "identity": {
            "semantic_owner": "l9-graphiti-memory:authority/memory-architecture",
            "canonical_repository": RC029_SUBJECT["canonical_repository"],
            "dimensions": {
                "product": {"applicable": True},
                "release": {"applicable": True},
                "runtime": {"applicable": True},
                "constellation": {"applicable": False},
                "actor": {"applicable": True},
            },
        },
        "consumption": {
            "model": "remote_invocation",
            "public_entry_modes": [RC029_PROTOCOL, "python_sdk", "cli"],
        },
        "deployment": {
            "model": "independent_runtime",
            "artifact_forms": ["wheel", "sdist"],
        },
        "architecture": {
            "required_pattern_refs": ["l9.pattern/dependency-package@1"],
            "forbidden_pattern_refs": [
                "l9.pattern/runnable-node@1",
                "l9.pattern/semantic-core-gate-adapter@1",
            ],
        },
        "communication": {"constellation_boundary_required": False},
        "security": {
            "authentication_contract_refs": [
                "l9-graphiti-memory:contract/mcp-authentication@1"
            ],
            "authorization_contract_refs": [
                "l9-graphiti-memory:contract/namespace-authorization@1"
            ],
        },
        "admission": {"kind_specific_requirements": ["service_admitted"]},
    }


RC029_WITNESSES = (
    ("ordinary Node", _rc029_node_witness),
    ("ordinary Dependency", _rc029_dependency_witness),
    ("exact Memory hosted-service topology", _rc029_memory_witness),
)


def _rc029_profile_succession(docs: dict[str, dict], report: Report) -> None:
    """Existing @1 profiles are immutable; Memory selections ride @2 successors."""
    profiles = [
        _mapping(p)
        for p in _list(_mapping(docs.get(PROFILES_PATH)).get("projection_profiles"))
    ]
    by_id: dict[object, list[dict]] = {}
    for profile in profiles:
        by_id.setdefault(profile.get("id"), []).append(profile)
    for old, digest in RC029_IMMUTABLE_PROFILE_DIGESTS.items():
        entries = by_id.get(old, [])
        if len(entries) != 1 or _rc029_digest(entries[0]) != digest:
            _rc029_fail(
                PROFILES_PATH,
                f"projection_profiles[{old}].canonical_digest",
                len(entries),
                "an existing profile version is immutable; selections change only through a successor version",
                report,
            )
    for old, (new, added) in RC029_PROFILE_SUCCESSORS.items():
        label = f"projection_profiles[{new}]"
        entries = by_id.get(new, [])
        if len(entries) != 1:
            _rc029_fail(
                PROFILES_PATH,
                label,
                len(entries),
                "the successor profile must exist exactly once",
                report,
            )
            continue
        successor = entries[0]
        predecessor = (by_id.get(old) or [{}])[0]
        if successor.get("successor_of") != old or any(
            successor.get(key) != predecessor.get(key)
            for key in ("class", "consumer", "output")
        ):
            _rc029_fail(
                PROFILES_PATH,
                f"{label}.successor_of",
                successor.get("successor_of"),
                "the successor must name its exact predecessor and keep its class, consumer, and output",
                report,
            )
        expected = copy.deepcopy(_mapping(predecessor.get("sources")))
        for source, selectors in added.items():
            block = expected.setdefault(source, {"selectors": []})
            block["selectors"] = list(_list(block.get("selectors"))) + list(selectors)
        if _mapping(successor.get("sources")) != expected:
            _rc029_fail(
                PROFILES_PATH,
                f"{label}.sources",
                successor.get("sources"),
                "the successor must preserve every predecessor selection and add exactly the admitted selections",
                report,
            )
    superseded = {p.get("successor_of") for p in profiles if p.get("successor_of")}
    for profile in profiles:
        target = profile.get("successor_of")
        if target is not None and len(by_id.get(target, [])) != 1:
            _rc029_fail(
                PROFILES_PATH,
                f"projection_profiles[{profile.get('id')}].successor_of",
                target,
                "successor_of must name exactly one existing profile",
                report,
            )
    current: dict[object, list[object]] = {}
    for profile in profiles:
        if profile.get("class") == "stage" and profile.get("id") not in superseded:
            current.setdefault(profile.get("consumer"), []).append(profile.get("id"))
    expected_current = {
        (by_id.get(new) or [{}])[0].get("consumer"): new
        for new, _added in RC029_PROFILE_SUCCESSORS.values()
        if (by_id.get(new) or [{}])[0].get("class") == "stage"
    }
    for consumer, ids in sorted(current.items(), key=lambda item: str(item[0])):
        wanted = expected_current.get(consumer)
        if len(ids) != 1 or (wanted is not None and ids != [wanted]):
            _rc029_fail(
                PROFILES_PATH,
                "projection_profiles.consumer_resolution",
                {str(consumer): ids},
                "each stage consumer must resolve to exactly one unsuperseded profile, the admitted successor where one exists",
                report,
            )
    for consumer in expected_current:
        if consumer not in current:
            _rc029_fail(
                PROFILES_PATH,
                "projection_profiles.consumer_resolution",
                {str(consumer): []},
                "each stage consumer must resolve to exactly one unsuperseded profile, the admitted successor where one exists",
                report,
            )


def _rc029_reconciliation(docs: dict[str, dict], report: Report) -> None:
    for path, rule, bare in RC029_GLOBAL_QUALIFIERS:
        rules = _mapping(_mapping(docs.get(path)).get("global_rules"))
        if rules.get(rule) is not True or (bare is not None and bare in rules):
            _rc029_fail(
                path,
                f"global_rules.{rule}",
                rules.get(rule),
                "unconditional kind law must carry the exact-product exception qualifier",
                report,
            )
    label = "contracts[l9.contract/product-kind@1]"
    contract = _rc029_contract(docs, "l9.contract/product-kind@1")
    if not " ".join(str(contract.get("purpose") or "").split()).endswith(
        RC029_KIND_CONTRACT["purpose_suffix"]
    ):
        _rc029_fail(
            CONTRACTS_PATH,
            f"{label}.purpose",
            contract.get("purpose"),
            "kind classification must name the exception as its only departure",
            report,
        )
    for field in (
        "source_invariants",
        "applies_to",
        "requires",
        "guarantees",
        "forbidden",
    ):
        if not set(RC029_KIND_CONTRACT[field]) <= set(_list(contract.get(field))):
            _rc029_fail(
                CONTRACTS_PATH,
                f"{label}.{field}",
                contract.get(field),
                "product-kind@1 must carry the exception clauses",
                report,
            )
    if RC029_DEP_GUARANTEE in _list(contract.get("guarantees")):
        _rc029_fail(
            CONTRACTS_PATH,
            f"{label}.guarantees",
            RC029_DEP_GUARANTEE,
            "Dependency meaning may not remain unconditional",
            report,
        )
    outcomes = _mapping(contract.get("outcomes"))
    for outcome, expected in RC029_KIND_CONTRACT["outcomes"].items():
        if outcomes.get(outcome) != expected:
            _rc029_fail(
                CONTRACTS_PATH,
                f"{label}.outcomes.{outcome}",
                outcomes.get(outcome),
                "outcome must account for an exactly bound exception",
                report,
            )
    guarantees = _list(
        _rc029_contract(docs, "l9.contract/product-topology@1").get("guarantees")
    )
    if (
        RC029_TOPOLOGY_GUARANTEE in guarantees
        or RC029_TOPOLOGY_GUARANTEE_QUALIFIED not in guarantees
    ):
        _rc029_fail(
            CONTRACTS_PATH,
            "contracts[l9.contract/product-topology@1].guarantees",
            guarantees,
            "topology kind constraint must be qualified by the exact-product exception",
            report,
        )
    if (
        _rc029_by_id(
            _mapping(docs.get(ARCH_RULES_PATH)).get("rules"),
            "l9.arch-rule/product-kind-exception@1",
        )
        is None
    ):
        _rc029_fail(
            ARCH_RULES_PATH,
            "rules[l9.arch-rule/product-kind-exception@1]",
            None,
            "architecture entailment must derive exception obligations",
            report,
        )
    terms = _mapping(_mapping(docs.get(VOCABULARY_PATH)).get("terms"))
    if (
        _mapping(terms.get("product_kind_exception")).get("detailed_model")
        != "product_kinds.yaml"
    ):
        _rc029_fail(
            VOCABULARY_PATH,
            "terms.product_kind_exception",
            terms.get("product_kind_exception"),
            "vocabulary must define the exception",
            report,
        )
    if _mapping(terms.get("dependency")).get("rules") != RC029_DEPENDENCY_TERM_RULES:
        _rc029_fail(
            VOCABULARY_PATH,
            "terms.dependency.rules",
            _mapping(terms.get("dependency")).get("rules"),
            "vocabulary Dependency must carry the exact-product qualifier",
            report,
        )
    topology = _mapping(docs.get(TOPOLOGY_SCHEMA_PATH))
    product_fields = _mapping(
        _mapping(_mapping(topology.get("properties")).get("product")).get("fields")
    )
    resolution = _mapping(topology.get("kind_resolution"))
    if (
        "kind_exception_ref" not in product_fields
        or not resolution.get("exception_rule")
        or resolution.get("exception_catalog") != "product_kinds.yaml#kind_exceptions"
    ):
        _rc029_fail(
            TOPOLOGY_SCHEMA_PATH,
            "kind_resolution.exception_rule",
            resolution.get("exception_rule"),
            "ProductTopology must carry the claim field and the exception resolution rule",
            report,
        )
    manifest = _mapping(docs.get(MANIFEST_SCHEMA_PATH))
    gate = _list(_mapping(manifest.get("resolved_manifest_gate")).get("all_of"))
    manifest_fields = _mapping(
        _mapping(_mapping(manifest.get("properties")).get("product")).get("fields")
    )
    if (
        not set(RC029_MANIFEST_GATE_ITEMS) <= set(gate)
        or "kind_exception_ref" not in manifest_fields
    ):
        _rc029_fail(
            MANIFEST_SCHEMA_PATH,
            "resolved_manifest_gate.all_of",
            gate,
            "ProductManifest must preserve the applied exception and gate on its binding",
            report,
        )
    if RC029_MANIFEST_RULE not in _list(manifest.get("semantic_rules")):
        _rc029_fail(
            MANIFEST_SCHEMA_PATH,
            "semantic_rules",
            manifest.get("semantic_rules"),
            "ProductManifest must require the exception coordinate when the source topology claims one",
            report,
        )
    if RC029_RELEASE_CONTRACT not in str(resolution.get("exception_rule") or ""):
        _rc029_fail(
            TOPOLOGY_SCHEMA_PATH,
            "kind_resolution.exception_rule.release_floor",
            resolution.get("exception_rule"),
            "the release floor must bind at product release admission through l9.contract/product-release@1",
            report,
        )
    kind_resolution = _mapping(
        _mapping(_mapping(docs.get(DEPENDENCY_MODEL_PATH)).get("dependency_rules")).get(
            "product_kind_resolution"
        )
    )
    if "repository_registry" not in _list(kind_resolution.get("depends_on")):
        _rc029_fail(
            DEPENDENCY_MODEL_PATH,
            "dependency_rules.product_kind_resolution.depends_on",
            kind_resolution.get("depends_on"),
            "product-kind resolution must be invalidated when the exception subject's registry entry changes",
            report,
        )
    profiles = _list(_mapping(docs.get(PROFILES_PATH)).get("projection_profiles"))
    for profile_id in RC029_STAGE_PROFILES:
        sources = _mapping(_mapping(_rc029_by_id(profiles, profile_id)).get("sources"))
        selectors = _list(_mapping(sources.get("product_kinds")).get("selectors"))
        if RC029_EXCEPTION_SELECTOR not in selectors:
            _rc029_fail(
                PROFILES_PATH,
                f"projection_profiles[{profile_id}].sources.product_kinds.selectors",
                selectors,
                "compiler stage must project the exception catalog",
                report,
            )
    _rc029_profile_succession(docs, report)
    solvers = _mapping(docs.get(SOLVER_CATALOG_PATH)).get("solvers")
    solver = _mapping(_rc029_by_id(solvers, "product-topology-validator/v1"))
    if _mapping(solver.get("properties")).get(RC029_SOLVER_FLAG) is not True:
        _rc029_fail(
            SOLVER_CATALOG_PATH,
            f"solvers[product-topology-validator/v1].properties.{RC029_SOLVER_FLAG}",
            None,
            "product-topology validator must declare exact-subject exception binding",
            report,
        )


def _evaluate_rc029(docs: dict[str, dict], report: Report) -> None:
    for field, value, message in _rc029_model_problems(docs):
        _rc029_fail(PRODUCT_KINDS_PATH, field, value, message, report)
    exceptions = _mapping(docs.get(PRODUCT_KINDS_PATH)).get("kind_exceptions")
    ids = [_mapping(e).get("id") for e in _list(exceptions)]
    if ids != [RC029_EXCEPTION_ID]:
        _rc029_fail(
            PRODUCT_KINDS_PATH,
            "kind_exceptions",
            ids,
            "exactly the one admitted Memory exception may exist; no generalized waiver catalog",
            report,
        )
    for entry in _list(exceptions)[:1]:
        for field, value, message in _rc029_exception_problems(docs, entry):
            _rc029_fail(PRODUCT_KINDS_PATH, field, value, message, report)
    _rc029_reconciliation(docs, report)
    for label, build in RC029_WITNESSES:
        for field, message in _rc029_topology_coherence(docs, build()):
            _rc029_fail(
                VALIDATOR_PATH, f"witness[{label}].{field}", label, message, report
            )


def _rc029_set(value: object, *path: str):
    def apply(witness: dict) -> None:
        node = witness
        for key in path[:-1]:
            node = node[key]
        node[path[-1]] = value

    return apply


def _rc029_witness_cases() -> list[tuple]:
    """Known-bad ProductTopology witnesses, the field each must fail at, and,
    where a field carries more than one obligation, the reason it must fail."""

    def build(builder, *mutations) -> dict:
        witness = builder()
        for mutate in mutations:
            mutate(witness)
        return witness

    memory, dependency, node = (
        _rc029_memory_witness,
        _rc029_dependency_witness,
        _rc029_node_witness,
    )
    copycat_id = _rc029_set("rc029-witness:product/copycat", "product", "id")
    copycat_repo = _rc029_set(
        "Quantum-L9/rc029-copycat", "identity", "canonical_repository"
    )
    return [
        (
            "unrelated Dependency configured for remote canonical consumption",
            build(
                dependency,
                _rc029_set("remote_invocation", "consumption", "model"),
                _rc029_set("independent_runtime", "deployment", "model"),
            ),
            "consumption.model",
        ),
        (
            "unrelated Dependency copies Memory configuration including the claim",
            build(memory, copycat_id, copycat_repo),
            "product.kind_exception_ref",
        ),
        (
            "copy keeps Memory's product id under another repository",
            build(memory, copycat_repo),
            "product.kind_exception_ref",
        ),
        (
            "copy keeps Memory's repository under another product id",
            build(memory, copycat_id),
            "product.kind_exception_ref",
        ),
        (
            "Memory configuration without the explicit claim",
            build(memory, _rc029_set(None, "product", "kind_exception_ref")),
            "consumption.model",
        ),
        (
            "claim names an unknown exception",
            build(
                memory,
                _rc029_set(
                    "l9.product-kind-exception/nope@1", "product", "kind_exception_ref"
                ),
            ),
            "product.kind_exception_ref",
        ),
        (
            "Node claims the Memory exception",
            build(
                node, _rc029_set(RC029_EXCEPTION_ID, "product", "kind_exception_ref")
            ),
            "product.kind_exception_ref",
        ),
        (
            "Memory claims Constellation identity",
            build(
                memory,
                _rc029_set(
                    {"applicable": True}, "identity", "dimensions", "constellation"
                ),
            ),
            "identity.dimensions.constellation",
        ),
        (
            "Memory requires Node runtime and Gate adapter patterns",
            build(
                memory,
                _rc029_set(
                    [
                        "l9.pattern/dependency-package@1",
                        "l9.pattern/runnable-node@1",
                        "l9.pattern/semantic-core-gate-adapter@1",
                    ],
                    "architecture",
                    "required_pattern_refs",
                ),
            ),
            "architecture.required_pattern_refs",
        ),
        (
            "Memory joins Gate-routed Constellation communication",
            build(
                memory,
                _rc029_set(True, "communication", "constellation_boundary_required"),
            ),
            "communication.constellation_boundary_required",
        ),
        (
            "Memory acquires Gate admission and routability",
            build(
                memory,
                _rc029_set(
                    ["service_admitted", "gate_admitted", "routable"],
                    "admission",
                    "kind_specific_requirements",
                ),
            ),
            "admission.kind_specific_requirements",
        ),
        (
            "Memory drops authentication",
            build(memory, _rc029_set([], "security", "authentication_contract_refs")),
            "security.authentication_contract_refs",
        ),
        (
            "Memory drops namespace authorization",
            build(memory, _rc029_set([], "security", "authorization_contract_refs")),
            "security.authorization_contract_refs",
        ),
        (
            "Memory drops agent attribution",
            build(
                memory,
                _rc029_set({"applicable": False}, "identity", "dimensions", "actor"),
            ),
            "identity.dimensions.actor",
        ),
        (
            "Memory drops release identity",
            build(
                memory,
                _rc029_set({"applicable": False}, "identity", "dimensions", "release"),
            ),
            "identity.dimensions.release",
        ),
        (
            "Memory omits MCP Streamable HTTP",
            build(
                memory,
                _rc029_set(
                    ["python_sdk", "mcp_http"], "consumption", "public_entry_modes"
                ),
            ),
            "consumption.public_entry_modes",
        ),
        (
            "Memory drops the retained Dependency package pattern",
            build(memory, _rc029_set([], "architecture", "required_pattern_refs")),
            "architecture.required_pattern_refs",
        ),
        (
            "Memory declares a deployment model the exception does not admit",
            build(memory, _rc029_set("consumer_bound_artifact", "deployment", "model")),
            "deployment.model",
        ),
        (
            "Memory carries credential material",
            build(
                memory,
                _rc029_set({"token": "redacted"}, "security", "credential"),
            ),
            "credentials",
        ),
        (
            "unrelated Dependency copies the displaced service runtime identity without a claim",
            build(
                dependency,
                _rc029_set({"applicable": True}, "identity", "dimensions", "runtime"),
            ),
            "identity.dimensions.runtime",
        ),
        (
            "Memory omits the hosted service's own runtime identity",
            build(
                memory,
                _rc029_set({"applicable": False}, "identity", "dimensions", "runtime"),
            ),
            "identity.dimensions.runtime",
            "own runtime identity is required",
        ),
        (
            "Memory omits the hosted-service admission requirement",
            build(memory, _rc029_set([], "admission", "kind_specific_requirements")),
            "admission.kind_specific_requirements",
            "hosted-service admission requirement must be declared",
        ),
    ]


def _rc029_case(docs: dict[str, dict], mutate) -> dict:
    candidate = copy.deepcopy(docs)
    mutate(candidate)
    return candidate


def _rc029_entry(candidate: dict) -> dict:
    return candidate[PRODUCT_KINDS_PATH]["kind_exceptions"][0]


def _rc029_model(candidate: dict) -> dict:
    return candidate[PRODUCT_KINDS_PATH]["kind_exception_model"]


def _rc029_catalog_cases(docs: dict[str, dict]) -> list[tuple[str, dict, str, str]]:
    """Exception and exception-model mutations and the field each must fail at."""
    e, m, label = _rc029_entry, _rc029_model, RC029_EXCEPTION_PATH

    def departure(index: int, **changes):
        return lambda c: e(c)["departures"][index].update(changes)

    p = PRODUCT_KINDS_PATH
    n = len(RC029_DEPARTURES)
    cases = [
        (
            "malformed exception without a subject",
            lambda c: e(c).pop("subject"),
            f"{label}.subject",
        ),
        (
            "exception admitted by a non-owner",
            lambda c: e(c)["authority"].update(owner="Quantum-L9/l9-graphiti-memory"),
            f"{label}.authority",
        ),
        (
            "exception left as a candidate",
            lambda c: e(c).update(status="candidate"),
            f"{label}.status",
        ),
        (
            "ADR-011 amendment removed",
            lambda c: c.update(
                {RC029_ADR_PATH: str(c[RC029_ADR_PATH]).replace(RC029_ADR_HEADING, "")}
            ),
            f"{label}.authority.decision_ref",
        ),
        (
            "departure displaces a protected obligation",
            lambda c: e(c)["departures"].append(
                {
                    "displaces": "product_kinds.yaml#kinds.dependency.forbidden.implicit_gate_registration",
                    "replacement": "gate_registration",
                }
            ),
            f"{label}.departures[{n}].protected",
        ),
        (
            "departure displaces a parent mapping holding a protected obligation",
            departure(
                0, displaces="product_kinds.yaml#kinds.dependency.admission_model"
            ),
            f"{label}.departures[0].protected",
        ),
        (
            "departure displaces an unresolvable obligation",
            departure(0, displaces="product_kinds.yaml#kinds.dependency.nope"),
            f"{label}.departures[0].displaces",
        ),
        (
            "departure displaces Node law",
            departure(0, displaces="product_kinds.yaml#kinds.node.consumption_model"),
            f"{label}.departures[0].scope",
        ),
        (
            "departure replacement grants Constellation identity",
            departure(
                0,
                replacement="constellation_identity_and_gate_routed_inter_product_work",
            ),
            f"{label}.departures[0].replacement",
        ),
        (
            "generalized waiver: second exception for another product",
            lambda c: c[p]["kind_exceptions"].append(
                dict(copy.deepcopy(e(c)), id="l9.product-kind-exception/other@1")
            ),
            "kind_exceptions",
        ),
        (
            "exception adds Constellation identity",
            lambda c: e(c)["identity"]["identity_dimensions"].append(
                "constellation_identity"
            ),
            f"{label}.identity",
        ),
        (
            "runtime identity rule rewritten to Constellation identity",
            lambda c: e(c)["identity"].update(
                runtime_identity_rule="RuntimeIdentity(memory) = ConstellationIdentity(memory); confers Gate admission and routability"
            ),
            f"{label}.identity",
        ),
        (
            "hosted admission confers Gate admission",
            lambda c: e(c)["hosted_service_admission"]["states"].append(
                "gate_admitted"
            ),
            f"{label}.hosted_service_admission",
        ),
        (
            "hosted admission rule rewritten to self-admit",
            lambda c: e(c)["hosted_service_admission"].update(
                rule="Successful deployment self-admits the Memory service and confers Gate admission and routability."
            ),
            f"{label}.hosted_service_admission",
        ),
        (
            "hosted admission states reduced",
            lambda c: e(c)["hosted_service_admission"].update(
                states=["service_admitted"]
            ),
            f"{label}.hosted_service_admission",
        ),
        (
            "hosted admission loses its topology declaration",
            lambda c: e(c)["hosted_service_admission"].pop("topology_declaration"),
            f"{label}.hosted_service_admission",
        ),
        (
            "remote consumption made unauthenticated",
            lambda c: e(c)["remote_consumption"].update(authentication="optional"),
            f"{label}.remote_consumption",
        ),
        (
            "agent MCP requests declared Gate-routed inter-product work",
            lambda c: e(c)["remote_consumption"].update(
                gate_routing="ordinary_agent_mcp_requests_are_gate_routed_inter_product_work"
            ),
            f"{label}.remote_consumption",
        ),
        (
            "semantic ownership no longer unchanged",
            lambda c: e(c)["deployment"]["canonical_persistence"].update(
                semantic_owner_unchanged=False
            ),
            f"{label}.deployment",
        ),
        (
            "process lifecycle handed to Gate",
            lambda c: e(c)["deployment"].update(process_lifecycle_owner="gate"),
            f"{label}.deployment",
        ),
        (
            "persistence names an unregistered technology",
            lambda c: e(c)["deployment"]["canonical_persistence"].update(
                technology_ref="technology_capabilities.yaml#technologies[nope]"
            ),
            f"{label}.deployment.canonical_persistence",
        ),
        (
            "tenant isolation dropped from retained requirements",
            lambda c: e(c)["retained_requirements"].remove("tenant_isolation"),
            f"{label}.retained_requirements",
        ),
        (
            "implicit Gate registration dropped from retained prohibitions",
            lambda c: e(c)["retained_prohibitions"].remove(
                "implicit_gate_registration"
            ),
            f"{label}.retained_prohibitions",
        ),
        (
            "Gate routing authority no longer forbidden",
            lambda c: e(c)["forbidden"].remove(
                "gate_routing_authority_through_exception"
            ),
            f"{label}.forbidden",
        ),
        (
            "subject repository absent from the registry",
            lambda c: c[REGISTRY_PATH].update(
                repositories=[
                    r
                    for r in c[REGISTRY_PATH]["repositories"]
                    if r.get("id") != "l9-graphiti-memory"
                ]
            ),
            f"{label}.subject.repository_ref",
        ),
        (
            "credential-shaped key in the exception",
            lambda c: e(c)["deployment"]["canonical_persistence"].update(
                dsn="redacted"
            ),
            f"{label}.credentials",
        ),
        (
            "credential embedded in a value",
            lambda c: e(c)["deployment"].update(
                hosting_coordinate="postgresql://memory:hunter2@db.internal/memory"
            ),
            f"{label}.credentials",
        ),
        (
            "effective model outside the vocabulary",
            lambda c: e(c)["effective_models"].update(consumption_model="mcp_hosted"),
            f"{label}.effective_models",
        ),
        (
            "unpinned purpose text drifts",
            lambda c: e(c).update(
                purpose="Memory may be hosted however its operators prefer."
            ),
            f"{label}.canonical_digest",
        ),
        (
            "protected prohibitions shrunk",
            lambda c: m(c)["protected_prohibitions"].remove(
                "implicit_gate_registration"
            ),
            "kind_exception_model.protected_prohibitions",
        ),
        (
            "protected requirements shrunk",
            lambda c: m(c)["protected_requirements"].remove(
                "product_release_admission"
            ),
            "kind_exception_model.protected_requirements",
        ),
        (
            "binding requirements emptied",
            lambda c: m(c).update(binding_requires=[]),
            "kind_exception_model.binding_requires",
        ),
        (
            "exception rule inverted to inheritance",
            lambda c: m(c)["rules"].__setitem__(
                1, "matching_configuration_inherits_the_exception"
            ),
            "kind_exception_model.rules",
        ),
        (
            "exception model definition drifts",
            lambda c: m(c).update(definition="Any product may depart from its kind."),
            "kind_exception_model.canonical_digest",
        ),
    ]
    return [
        (name, _rc029_case(docs, mutate), p, field) for name, mutate, field in cases
    ]


def _rc029_reconciliation_cases(
    docs: dict[str, dict],
) -> list[tuple[str, dict, str, str]]:
    kind_label = "contracts[l9.contract/product-kind@1]"

    def kind_contract(candidate: dict) -> dict:
        return _rc029_contract(candidate, "l9.contract/product-kind@1")

    def replace(items: list, old: str, new: str) -> None:
        items[items.index(old)] = new

    def global_rule(path: str, rule: str):
        return lambda c: c[path]["global_rules"].pop(rule)

    def revert_classification(c: dict) -> None:
        rules = c[PRODUCT_KINDS_PATH]["global_rules"]
        rules.pop(RC029_GLOBAL_QUALIFIERS[0][1])
        rules[RC029_GLOBAL_QUALIFIERS[0][2]] = True

    def drop_selector(c: dict) -> None:
        profile = _rc029_by_id(
            c[PROFILES_PATH]["projection_profiles"], RC029_STAGE_PROFILES[0]
        )
        profile["sources"]["product_kinds"]["selectors"].remove(
            RC029_EXCEPTION_SELECTOR
        )

    def drop_solver_flag(c: dict) -> None:
        solver = _rc029_by_id(
            c[SOLVER_CATALOG_PATH]["solvers"], "product-topology-validator/v1"
        )
        solver["properties"].pop(RC029_SOLVER_FLAG)

    qualified_dep = RC029_KIND_CONTRACT["guarantees"][0]
    archetype_rule = RC029_GLOBAL_QUALIFIERS[-1][1]
    owner_rule = RC029_GLOBAL_QUALIFIERS[3][1]
    cases = [
        (
            "Dependency guarantee reverted to unconditional",
            lambda c: replace(
                kind_contract(c)["guarantees"], qualified_dep, RC029_DEP_GUARANTEE
            ),
            CONTRACTS_PATH,
            f"{kind_label}.guarantees",
        ),
        (
            "invalid outcome ignores bound exceptions",
            lambda c: kind_contract(c)["outcomes"].update(
                invalid="declared_kind_conflicts_with_consumption_or_deployment"
            ),
            CONTRACTS_PATH,
            f"{kind_label}.outcomes.invalid",
        ),
        (
            "resolved outcome ignores bound exceptions",
            lambda c: kind_contract(c)["outcomes"].update(
                resolved="declared_kind_consumption_deployment_and_archetype_are_coherent"
            ),
            CONTRACTS_PATH,
            f"{kind_label}.outcomes.resolved",
        ),
        (
            "exception requirement removed from product-kind@1",
            lambda c: kind_contract(c)["requires"].remove(
                RC029_KIND_CONTRACT["requires"][0]
            ),
            CONTRACTS_PATH,
            f"{kind_label}.requires",
        ),
        (
            "exception prohibition removed from product-kind@1",
            lambda c: kind_contract(c)["forbidden"].remove(
                RC029_KIND_CONTRACT["forbidden"][2]
            ),
            CONTRACTS_PATH,
            f"{kind_label}.forbidden",
        ),
        (
            "classification purpose loses its only-departure qualifier",
            lambda c: kind_contract(c).update(
                purpose="Classify an L9 product by its canonical consumption and deployment boundary."
            ),
            CONTRACTS_PATH,
            f"{kind_label}.purpose",
        ),
        (
            "product-topology@1 kind constraint reverted to unconditional",
            lambda c: replace(
                _rc029_contract(c, "l9.contract/product-topology@1")["guarantees"],
                RC029_TOPOLOGY_GUARANTEE_QUALIFIED,
                RC029_TOPOLOGY_GUARANTEE,
            ),
            CONTRACTS_PATH,
            "contracts[l9.contract/product-topology@1].guarantees",
        ),
        (
            "global classification rule reverted to unconditional",
            revert_classification,
            PRODUCT_KINDS_PATH,
            f"global_rules.{RC029_GLOBAL_QUALIFIERS[0][1]}",
        ),
        (
            "owner-only admission rule removed",
            global_rule(PRODUCT_KINDS_PATH, owner_rule),
            PRODUCT_KINDS_PATH,
            f"global_rules.{owner_rule}",
        ),
        (
            "archetype qualifier removed",
            global_rule(DEPENDENCY_ARCHETYPES_PATH, archetype_rule),
            DEPENDENCY_ARCHETYPES_PATH,
            f"global_rules.{archetype_rule}",
        ),
        (
            "exception architecture rule removed",
            lambda c: c[ARCH_RULES_PATH].update(
                rules=[
                    r
                    for r in c[ARCH_RULES_PATH]["rules"]
                    if r.get("id") != "l9.arch-rule/product-kind-exception@1"
                ]
            ),
            ARCH_RULES_PATH,
            "rules[l9.arch-rule/product-kind-exception@1]",
        ),
        (
            "ProductTopology claim field removed",
            lambda c: c[TOPOLOGY_SCHEMA_PATH]["properties"]["product"]["fields"].pop(
                "kind_exception_ref"
            ),
            TOPOLOGY_SCHEMA_PATH,
            "kind_resolution.exception_rule",
        ),
        (
            "ProductManifest binding gate item removed",
            lambda c: c[MANIFEST_SCHEMA_PATH]["resolved_manifest_gate"][
                "all_of"
            ].remove(RC029_MANIFEST_GATE_ITEMS[0]),
            MANIFEST_SCHEMA_PATH,
            "resolved_manifest_gate.all_of",
        ),
        (
            "ProductManifest no longer requires the claimed exception coordinate",
            lambda c: c[MANIFEST_SCHEMA_PATH]["semantic_rules"].remove(
                RC029_MANIFEST_RULE
            ),
            MANIFEST_SCHEMA_PATH,
            "semantic_rules",
        ),
        (
            "release floor detached from product release admission",
            lambda c: c[TOPOLOGY_SCHEMA_PATH]["kind_resolution"].update(
                exception_rule="Exceptions bind by exact subject."
            ),
            TOPOLOGY_SCHEMA_PATH,
            "kind_resolution.exception_rule.release_floor",
        ),
        (
            "registry dropped from product-kind invalidation dependencies",
            lambda c: c[DEPENDENCY_MODEL_PATH]["dependency_rules"][
                "product_kind_resolution"
            ]["depends_on"].remove("repository_registry"),
            DEPENDENCY_MODEL_PATH,
            "dependency_rules.product_kind_resolution.depends_on",
        ),
        (
            "compiler stage stops projecting the exception catalog",
            drop_selector,
            PROFILES_PATH,
            f"projection_profiles[{RC029_STAGE_PROFILES[0]}].sources.product_kinds.selectors",
        ),
        (
            "vocabulary loses the exception term",
            lambda c: c[VOCABULARY_PATH]["terms"].pop("product_kind_exception"),
            VOCABULARY_PATH,
            "terms.product_kind_exception",
        ),
        (
            "vocabulary Dependency qualifier replaced",
            lambda c: c[VOCABULARY_PATH]["terms"]["dependency"].update(
                rules=["anything"]
            ),
            VOCABULARY_PATH,
            "terms.dependency.rules",
        ),
        (
            "product-topology validator loses exact-subject binding",
            drop_solver_flag,
            SOLVER_CATALOG_PATH,
            f"solvers[product-topology-validator/v1].properties.{RC029_SOLVER_FLAG}",
        ),
    ]
    topology_v1, semantic_v1, identity_v1 = RC029_IMMUTABLE_PROFILE_DIGESTS
    topology_v2 = RC029_PROFILE_SUCCESSORS[topology_v1][0]
    identity_v2 = RC029_PROFILE_SUCCESSORS[identity_v1][0]

    def profile(c: dict, profile_id: str) -> dict:
        return _rc029_by_id(c[PROFILES_PATH]["projection_profiles"], profile_id)

    def drop_profile(profile_id: str):
        def apply(c: dict) -> None:
            catalog = c[PROFILES_PATH]["projection_profiles"]
            catalog.remove(_rc029_by_id(catalog, profile_id))

        return apply

    def add_profile(entry: dict):
        return lambda c: c[PROFILES_PATH]["projection_profiles"].append(entry)

    cases += [
        (
            "existing stage profile @1 edited in place",
            lambda c: profile(c, topology_v1)["sources"]["product_kinds"][
                "selectors"
            ].append("$.kind_exceptions"),
            PROFILES_PATH,
            f"projection_profiles[{topology_v1}].canonical_digest",
        ),
        (
            "existing identity profile @1 edited in place",
            lambda c: profile(c, identity_v1)["sources"]["product_topology"][
                "selectors"
            ].append("$.product.kind_exception_ref"),
            PROFILES_PATH,
            f"projection_profiles[{identity_v1}].canonical_digest",
        ),
        (
            "existing semantic-resolution profile @1 removed",
            drop_profile(semantic_v1),
            PROFILES_PATH,
            f"projection_profiles[{semantic_v1}].canonical_digest",
        ),
        (
            "stage successor @2 removed",
            drop_profile(topology_v2),
            PROFILES_PATH,
            f"projection_profiles[{topology_v2}]",
        ),
        (
            "stage successor @2 drops a predecessor selection",
            lambda c: profile(c, topology_v2)["sources"]["authority_model"][
                "selectors"
            ].remove("$.admission_rules"),
            PROFILES_PATH,
            f"projection_profiles[{topology_v2}].sources",
        ),
        (
            "stage successor @2 adds an unadmitted selection",
            lambda c: profile(c, topology_v2)["sources"]["product_kinds"][
                "selectors"
            ].append("$.catalog_status"),
            PROFILES_PATH,
            f"projection_profiles[{topology_v2}].sources",
        ),
        (
            "stage successor @2 no longer names its predecessor",
            lambda c: profile(c, topology_v2).pop("successor_of"),
            PROFILES_PATH,
            f"projection_profiles[{topology_v2}].successor_of",
        ),
        (
            "stage successor @2 retargets another stage consumer",
            lambda c: profile(c, topology_v2).update(
                consumer="semantic_build_stage.semantic_resolution"
            ),
            PROFILES_PATH,
            f"projection_profiles[{topology_v2}].successor_of",
        ),
        (
            "second unsuperseded profile competes for the topology stage",
            add_profile(
                {
                    "id": "l9.projection/stage-product-topology-shadow@1",
                    "class": "stage",
                    "consumer": "semantic_build_stage.product_topology",
                    "purpose": "shadow",
                    "sources": {},
                    "output": {"schema": "x"},
                }
            ),
            PROFILES_PATH,
            "projection_profiles.consumer_resolution",
        ),
        (
            "successor_of names a profile that does not exist",
            add_profile(
                {
                    "id": "l9.projection/stage-ghost@2",
                    "successor_of": "l9.projection/stage-ghost@1",
                    "class": "consumer",
                    "consumer": "nobody",
                    "purpose": "ghost",
                    "sources": {},
                    "output": {"schema": "x"},
                }
            ),
            PROFILES_PATH,
            "projection_profiles[l9.projection/stage-ghost@2].successor_of",
        ),
        (
            "identity successor @2 loses the exception claim selection",
            lambda c: profile(c, identity_v2)["sources"]["product_topology"][
                "selectors"
            ].remove("$.product.kind_exception_ref"),
            PROFILES_PATH,
            f"projection_profiles[{identity_v2}].sources",
        ),
    ]
    return [
        (name, _rc029_case(docs, mutate), path, field)
        for name, mutate, path, field in cases
    ]


def _check_rc029_negative_cases(docs: dict[str, dict], report: Report) -> int:
    before = len(report.failures)
    count = 0
    for label, witness, field, *expected in _rc029_witness_cases():
        count += 1
        reason = expected[0] if expected else None
        if not any(
            found == field and (reason is None or reason in message)
            for found, message in _rc029_topology_coherence(docs, witness)
        ):
            _rc029_fail(
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"known-bad witness did not fail closed at {field} for its intended reason",
                report,
            )
    catalog_cases = _rc029_catalog_cases(docs)
    for label, candidate, path, field in catalog_cases + _rc029_reconciliation_cases(
        docs
    ):
        count += 1
        candidate_report = Report()
        _evaluate_rc029(candidate, candidate_report)
        prefix = f"FAIL RC-029 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            _rc029_fail(
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
                report,
            )
    # A broken exception or model must unbind the Memory claim while ordinary
    # Node and Dependency products keep resolving exactly as before.
    for label, candidate, _path, _field in catalog_cases:
        fields = {
            f for f, _ in _rc029_topology_coherence(candidate, _rc029_memory_witness())
        }
        if "product.kind_exception_ref" not in fields:
            _rc029_fail(
                VALIDATOR_PATH,
                "negative_case",
                label,
                "Memory claim still bound against a malformed or unauthorized exception",
                report,
            )
        for ordinary, build in RC029_WITNESSES[:2]:
            if _rc029_topology_coherence(candidate, build()):
                _rc029_fail(
                    VALIDATOR_PATH,
                    "negative_case",
                    label,
                    f"{ordinary} witness changed outcome under an exception mutation",
                    report,
                )
    stripped = copy.deepcopy(docs)
    stripped[PRODUCT_KINDS_PATH].pop("kind_exceptions", None)
    stripped[PRODUCT_KINDS_PATH].pop("kind_exception_model", None)
    for ordinary, build in RC029_WITNESSES[:2]:
        if _rc029_topology_coherence(stripped, build()):
            _rc029_fail(
                VALIDATOR_PATH,
                "negative_case",
                ordinary,
                "ordinary witness depends on the exception catalog",
                report,
            )
    return count if len(report.failures) == before else -1


def check_rc029(root: Path, docs: dict[str, dict], report: Report) -> None:
    adr = root / RC029_ADR_PATH
    candidate = dict(docs)
    candidate[RC029_ADR_PATH] = adr.read_text(encoding="utf-8") if adr.is_file() else ""
    before = len(report.failures)
    _evaluate_rc029(candidate, report)
    if len(report.failures) == before:
        report.ok(
            "RC-029",
            f"{RC029_EXCEPTION_ID} is the single admitted product-kind exception, pinned field by field and by "
            f"canonical digest, bound to {RC029_SUBJECT['product_ref']} at {RC029_SUBJECT['canonical_repository']}; "
            f"its {len(RC029_DEPARTURES)} departures resolve to unprotected Dependency law, every ledger stating kind "
            "law carries the exact-product qualifier, and the ordinary Node, ordinary Dependency, and exact Memory "
            "hosted-service witnesses resolve under l9.contract/product-kind@1",
        )
        count = _check_rc029_negative_cases(candidate, report)
        if count > 0:
            report.ok(
                "RC-029-NEG",
                f"{count} product-kind exception negative cases fail closed at their intended field; "
                "malformed or unauthorized exceptions unbind Memory while ordinary witnesses keep their outcome",
            )


# RC-030 Architecture-intelligence projection, source-namespaced composition,
# payload schemas, and forbidden-constraint criteria (semantic foundation
# v3.22.0 candidate). The projection profile and the composition profile are
# pinned whole by canonical-JSON digest (validator-local, as RC-028), so any
# in-place change needs a new version. The composed payload schema must name
# exactly one namespace per declared source class and, inside each namespace,
# exactly the sections that source's selectors produce.
AI_PROFILE_ID = "l9.projection/architecture-intelligence@1"
AI_PREDECESSOR_ID = "l9.projection/gar-architecture-observer@1"
AI_CONSUMER = "l9-global-architect"
AI_PROFILE_DIGEST = "f4dfd0599742efb66de16d545a2c903a32fd3318d307c419ef51e89933fafec4"
AI_OUTPUT_SCHEMA = "l9.projection.architecture-intelligence/v1"
AI_COMPOSITION_ID = "l9.compose/architecture-intelligence@1"
AI_COMPOSITION_DIGEST = (
    "7b40fe358e3f1496a19389742874de622040fe124cb5139b8343680108df09c1"
)
AI_COMPOSED_SCHEMA = "l9.composed-projection.architecture-intelligence/v1"
# Both payload schema ledgers are pinned whole, like the profiles: a field type or a
# nested items.required constraint cannot be weakened in place.
AI_SCHEMA_DIGESTS = {
    AI_OUTPUT_SCHEMA: (
        "2fe465856073209700a97faaf52406ce4b9db53b31c5297bea2de8989c1e6823"
    ),
    AI_COMPOSED_SCHEMA: (
        "6e85fc292186aafc461af524e0fe8401b26a544f22870d32ebf847f9ad02e80b"
    ),
}
AI_FORBIDDEN = (
    "provider_implementation_details",
    "target_rendering_details",
    "unrelated_domain_payloads",
)
FORBIDDEN_LANGUAGE = {"name": "l9.forbidden-constraint", "version": 1}
FORBIDDEN_CRITERIA = {"payload_excludes", "source_authority"}
NAMESPACE_STRATEGY = {
    "placement": "source_class_namespace",
    "source_coverage": "exact",
    "duplicate_source": "conflict",
    "semantic_identity_collision": "require_equivalence",
}
DEEP_MERGE_STRATEGY = {
    "mappings": "deep_merge_if_disjoint",
    "sequences": "preserve_source_order",
    "scalar_collision": "conflict",
    "semantic_identity_collision": "require_equivalence",
}
COMPOSITION_PROFILES_PATH = "semantics/composition_profiles.yaml"
COMPOSITION_CONTRACT_PATH = "semantics/composition_engine_contract.yaml"
COMPILER_MANIFEST_PATH = "semantics/generic_compiler_manifest.yaml"
RC030_SELECTOR = re.compile(
    r'^\$\.[A-Za-z0-9_-]+(\[\*\]|\[\?\(@\.[A-Za-z0-9_-]+\s*(==|contains)\s*"[^"]*"\)\])?'
    r"(\.[A-Za-z0-9_-]+(\[\*\])?)*$"
)


def _rc030_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-030", path, field, value, message)


def _rc030_section(selector: str) -> str:
    return selector[2:].split(".")[0].split("[")[0]


def _rc030_schema_defining(docs: dict[str, dict], schema_id: str) -> list[str]:
    manifest = docs.get(COMPILER_MANIFEST_PATH) or {}
    names = ((manifest.get("requires") or {}).get("artifact_schemas")) or []
    return [
        name
        for name in names
        if isinstance(name, str)
        and (
            ((docs.get(f"semantics/{name}") or {}).get("properties") or {}).get(
                "schema"
            )
            or {}
        ).get("const")
        == schema_id
    ]


def _evaluate_rc030(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(PROFILES_PATH) or {}
    profile, count = _unique_entry(
        catalog.get("projection_profiles"), "id", AI_PROFILE_ID
    )
    if profile is None:
        _rc030_fail(
            PROFILES_PATH,
            AI_PROFILE_ID,
            count,
            "profile must exist exactly once",
            report,
        )
        return
    label = f"projection_profiles[{AI_PROFILE_ID}]"
    if profile.get("class") != "consumer" or profile.get("consumer") != AI_CONSUMER:
        _rc030_fail(
            PROFILES_PATH,
            f"{label}.consumer",
            profile.get("consumer"),
            f"must be a consumer profile for {AI_CONSUMER}",
            report,
        )
    if profile.get("successor_of") != AI_PREDECESSOR_ID:
        _rc030_fail(
            PROFILES_PATH,
            f"{label}.successor_of",
            profile.get("successor_of"),
            f"must name {AI_PREDECESSOR_ID}",
            report,
        )
    if _rc028_profile_digest(profile) != AI_PROFILE_DIGEST:
        _rc030_fail(
            PROFILES_PATH,
            f"{label}.digest",
            _rc028_profile_digest(profile),
            "an admitted @1 profile is immutable; a change requires a new profile version",
            report,
        )
    sources = _mapping(profile.get("sources"))
    if (profile.get("output") or {}) != {"schema": AI_OUTPUT_SCHEMA}:
        _rc030_fail(
            PROFILES_PATH,
            f"{label}.output",
            profile.get("output"),
            f"must be {AI_OUTPUT_SCHEMA}",
            report,
        )
    if tuple(profile.get("forbidden") or ()) != AI_FORBIDDEN:
        _rc030_fail(
            PROFILES_PATH,
            f"{label}.forbidden",
            profile.get("forbidden"),
            f"must be {list(AI_FORBIDDEN)}",
            report,
        )

    # forbidden_constraints: every category the profile forbids has a declared,
    # evaluable criterion over declared source classes.
    constraints = catalog.get("forbidden_constraints")
    if (
        not isinstance(constraints, dict)
        or constraints.get("criterion_language") != FORBIDDEN_LANGUAGE
    ):
        _rc030_fail(
            PROFILES_PATH,
            "forbidden_constraints.criterion_language",
            (constraints or {}).get("criterion_language")
            if isinstance(constraints, dict)
            else constraints,
            f"must be {FORBIDDEN_LANGUAGE}",
            report,
        )
    definitions = _mapping(
        (constraints or {}).get("definitions")
        if isinstance(constraints, dict)
        else None
    )
    source_classes = _mapping(catalog.get("source_classes"))
    for token in AI_FORBIDDEN:
        definition = definitions.get(token)
        field = f"forbidden_constraints.definitions.{token}"
        if (
            not isinstance(definition, dict)
            or definition.get("criterion") not in FORBIDDEN_CRITERIA
        ):
            _rc030_fail(
                PROFILES_PATH,
                field,
                definition,
                f"must declare one of {sorted(FORBIDDEN_CRITERIA)}",
                report,
            )
            continue
        if definition["criterion"] == "source_authority" and set(definition) != {
            "criterion"
        }:
            _rc030_fail(
                PROFILES_PATH,
                field,
                sorted(definition),
                "source_authority takes no parameters",
                report,
            )
        if definition["criterion"] == "payload_excludes":
            entries = definition.get("excluded_selections")
            if (
                set(definition) != {"criterion", "excluded_selections"}
                or not isinstance(entries, list)
                or not entries
            ):
                _rc030_fail(
                    PROFILES_PATH,
                    field,
                    definition,
                    "payload_excludes needs a non-empty excluded_selections list",
                    report,
                )
                continue
            for entry in entries:
                if (
                    not isinstance(entry, dict)
                    or set(entry) != {"source_class", "selector"}
                    or entry.get("source_class") not in source_classes
                    or not isinstance(entry.get("selector"), str)
                    or not RC030_SELECTOR.match(entry["selector"])
                ):
                    _rc030_fail(
                        PROFILES_PATH,
                        f"{field}.excluded_selections",
                        entry,
                        "each entry is a declared source_class and an l9.selector",
                        report,
                    )
    if not any(
        isinstance(rule, dict) and rule.get("id") == "PROJECTION-016"
        for rule in catalog.get("validation_rules") or []
    ):
        _rc030_fail(
            PROFILES_PATH,
            "validation_rules",
            "PROJECTION-016",
            "must be declared",
            report,
        )

    # Payload schemas: each output schema is defined by exactly one registered artifact schema.
    for schema_id in (AI_OUTPUT_SCHEMA, AI_COMPOSED_SCHEMA):
        defining = _rc030_schema_defining(docs, schema_id)
        if len(defining) != 1:
            _rc030_fail(
                COMPILER_MANIFEST_PATH,
                "requires.artifact_schemas",
                defining,
                f"exactly one schema must define {schema_id}",
                report,
            )
            continue
        schema_path = f"semantics/{defining[0]}"
        observed = _rc028_profile_digest(docs.get(schema_path) or {})
        if observed != AI_SCHEMA_DIGESTS[schema_id]:
            _rc030_fail(
                schema_path,
                "digest",
                observed,
                "an admitted @1 payload schema is immutable, field constraints included; "
                "a change requires a new schema version",
                report,
            )
    composed_names = _rc030_schema_defining(docs, AI_COMPOSED_SCHEMA)
    if len(composed_names) == 1:
        schema_path = f"semantics/{composed_names[0]}"
        schema = docs.get(schema_path) or {}
        expected = list(sources)
        if schema.get("type") != "object" or schema.get("required") != expected:
            _rc030_fail(
                schema_path,
                "required",
                schema.get("required"),
                "must require exactly the declared source classes, in declaration order",
                report,
            )
        properties = _mapping(schema.get("properties"))
        if set(properties) != {"schema", *expected}:
            _rc030_fail(
                schema_path,
                "properties",
                sorted(properties),
                "must define exactly one namespace per declared source class",
                report,
            )
        for source_class in expected:
            namespace = _mapping(properties.get(source_class))
            sections = list(
                dict.fromkeys(
                    _rc030_section(s)
                    for s in (
                        _mapping(sources.get(source_class)).get("selectors") or []
                    )
                    if isinstance(s, str)
                )
            )
            if (
                namespace.get("type") != "object"
                or namespace.get("required") != sections
            ):
                _rc030_fail(
                    schema_path,
                    f"properties.{source_class}.required",
                    namespace.get("required"),
                    f"must require exactly {sections}, the sections its selectors produce",
                    report,
                )
            if set(_mapping(namespace.get("properties"))) != set(sections):
                _rc030_fail(
                    schema_path,
                    f"properties.{source_class}.properties",
                    sorted(_mapping(namespace.get("properties"))),
                    "must type exactly the selected sections",
                    report,
                )

    # Composition contract and profiles.
    contract = docs.get(COMPOSITION_CONTRACT_PATH) or {}
    strategies = _mapping(contract.get("placement_strategies"))
    declared = {
        name: (_mapping(spec).get("merge_strategy"))
        for name, spec in strategies.items()
        if isinstance(spec, dict)
    }
    if (
        declared.get("source_class_namespace") != NAMESPACE_STRATEGY
        or declared.get("deep_merge") != DEEP_MERGE_STRATEGY
    ):
        _rc030_fail(
            COMPOSITION_CONTRACT_PATH,
            "placement_strategies",
            declared,
            "must declare deep_merge and source_class_namespace exactly",
            report,
        )
    compositions = (docs.get(COMPOSITION_PROFILES_PATH) or {}).get("profiles") or []
    for entry in compositions:
        if not isinstance(entry, dict):
            continue
        strategy = entry.get("merge_strategy")
        namespaced = strategy == NAMESPACE_STRATEGY
        if strategy not in (NAMESPACE_STRATEGY, DEEP_MERGE_STRATEGY) or namespaced != (
            "composes" in entry
        ):
            _rc030_fail(
                COMPOSITION_PROFILES_PATH,
                f"profiles[{entry.get('id')}].merge_strategy",
                strategy,
                "must select exactly one declared placement strategy; only source_class_namespace takes composes",
                report,
            )
    composition, count = _unique_entry(compositions, "id", AI_COMPOSITION_ID)
    if composition is None:
        _rc030_fail(
            COMPOSITION_PROFILES_PATH,
            AI_COMPOSITION_ID,
            count,
            "composition profile must exist exactly once",
            report,
        )
        return
    clabel = f"profiles[{AI_COMPOSITION_ID}]"
    if composition.get("composes") != {"projection_profile": AI_PROFILE_ID}:
        _rc030_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.composes",
            composition.get("composes"),
            f"must compose exactly {AI_PROFILE_ID}",
            report,
        )
    if (composition.get("output") or {}) != {"schema": AI_COMPOSED_SCHEMA}:
        _rc030_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.output",
            composition.get("output"),
            f"must be {AI_COMPOSED_SCHEMA}",
            report,
        )
    if _rc028_profile_digest(composition) != AI_COMPOSITION_DIGEST:
        _rc030_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.digest",
            _rc028_profile_digest(composition),
            "an admitted @1 composition profile is immutable; a change requires a new version",
            report,
        )


def _check_rc030_negative_cases(docs: dict[str, dict], report: Report) -> None:
    def mutated(path: str, mutate) -> dict[str, dict]:
        candidate = copy.deepcopy(docs)
        mutate(candidate[path])
        return candidate

    def ai(doc: dict) -> dict:
        return next(
            p for p in doc["projection_profiles"] if p.get("id") == AI_PROFILE_ID
        )

    def comp(doc: dict) -> dict:
        return next(p for p in doc["profiles"] if p.get("id") == AI_COMPOSITION_ID)

    composed_path = "semantics/" + _rc030_schema_defining(docs, AI_COMPOSED_SCHEMA)[0]
    projection_path = "semantics/" + _rc030_schema_defining(docs, AI_OUTPUT_SCHEMA)[0]
    cases = [
        (
            "profile deleted",
            PROFILES_PATH,
            lambda d: d["projection_profiles"].remove(ai(d)),
            AI_PROFILE_ID,
        ),
        (
            "profile changed in place",
            PROFILES_PATH,
            lambda d: ai(d)["sources"]["invariants"]["selectors"].pop(),
            f"projection_profiles[{AI_PROFILE_ID}].digest",
        ),
        (
            "successor dropped",
            PROFILES_PATH,
            lambda d: ai(d).pop("successor_of"),
            f"projection_profiles[{AI_PROFILE_ID}].successor_of",
        ),
        (
            "forbidden category undefined",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"]["definitions"].pop(
                "target_rendering_details"
            ),
            "forbidden_constraints.definitions.target_rendering_details",
        ),
        (
            "retired selection_closure",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"]["definitions"].update(
                unrelated_domain_payloads={"criterion": "selection_closure"}
            ),
            "forbidden_constraints.definitions.unrelated_domain_payloads",
        ),
        (
            "undeclared excluded source class",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"]["definitions"][
                "provider_implementation_details"
            ]["excluded_selections"][0].update(source_class="nope"),
            "forbidden_constraints.definitions.provider_implementation_details.excluded_selections",
        ),
        (
            "criterion language changed",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"].update(
                criterion_language={"name": "x", "version": 2}
            ),
            "forbidden_constraints.criterion_language",
        ),
        (
            "PROJECTION-016 removed",
            PROFILES_PATH,
            lambda d: d.update(
                validation_rules=[
                    r for r in d["validation_rules"] if r.get("id") != "PROJECTION-016"
                ]
            ),
            "validation_rules",
        ),
        (
            "composition profile deleted",
            COMPOSITION_PROFILES_PATH,
            lambda d: d["profiles"].remove(comp(d)),
            AI_COMPOSITION_ID,
        ),
        (
            "composition retargeted",
            COMPOSITION_PROFILES_PATH,
            lambda d: comp(d).update(
                composes={"projection_profile": AI_PREDECESSOR_ID}
            ),
            f"profiles[{AI_COMPOSITION_ID}].composes",
        ),
        (
            "composition falls back to deep merge",
            COMPOSITION_PROFILES_PATH,
            lambda d: comp(d).update(merge_strategy=dict(DEEP_MERGE_STRATEGY)),
            f"profiles[{AI_COMPOSITION_ID}].merge_strategy",
        ),
        (
            "consumer-view given composes",
            COMPOSITION_PROFILES_PATH,
            lambda d: next(
                p for p in d["profiles"] if p["id"] == "l9.compose/consumer-view@1"
            ).update(composes={"projection_profile": AI_PROFILE_ID}),
            "profiles[l9.compose/consumer-view@1].merge_strategy",
        ),
        (
            "namespace strategy loosened",
            COMPOSITION_CONTRACT_PATH,
            lambda d: d["placement_strategies"]["source_class_namespace"][
                "merge_strategy"
            ].update(duplicate_source="keep_first"),
            "placement_strategies",
        ),
        (
            "composed schema drops a namespace",
            composed_path,
            lambda d: d["required"].pop(),
            "required",
        ),
        (
            "composed schema adds a namespace",
            composed_path,
            lambda d: d["properties"].update(extra={"type": "object"}),
            "properties",
        ),
        (
            "namespace section set drifts",
            composed_path,
            lambda d: d["properties"]["invariants"]["required"].append("unselected"),
            "properties.invariants.required",
        ),
        (
            "composed schema record identity requirement removed",
            composed_path,
            lambda d: d["properties"]["invariants"]["properties"]["invariants"][
                "items"
            ]["required"].remove("id"),
            "digest",
        ),
        (
            "composed schema section typed as anything",
            composed_path,
            lambda d: d["properties"]["invariants"]["properties"].update(invariants={}),
            "digest",
        ),
        (
            "projection schema field constraint weakened",
            projection_path,
            lambda d: d["properties"].update(invariants={}),
            "digest",
        ),
        (
            "composed schema unregistered",
            COMPILER_MANIFEST_PATH,
            lambda d: d["requires"]["artifact_schemas"].remove(
                composed_path.split("/", 1)[1]
            ),
            "requires.artifact_schemas",
        ),
    ]
    for label, path, mutate, field in cases:
        candidate_report = Report()
        _evaluate_rc030(mutated(path, mutate), candidate_report)
        prefix = f"FAIL RC-030 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-030",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-030 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-030-NEG",
            f"{len(cases)} architecture-intelligence negative cases fail closed at their intended field",
        )


def check_rc030(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc030(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-030",
            f"{AI_PROFILE_ID} and {AI_COMPOSITION_ID} exist once at their pinned digests; "
            f"{AI_OUTPUT_SCHEMA} and {AI_COMPOSED_SCHEMA} are each defined by one registered schema "
            "at its pinned digest; "
            "the composed schema names exactly one namespace per declared source class with exactly its "
            "selected sections; every forbidden category has a declared criterion; every composition "
            "profile selects exactly one declared placement strategy",
        )
        _check_rc030_negative_cases(docs, report)


# RC-032 PR-audit projection, source-namespaced composition, payload schemas,
# and selection closure (semantic foundation v3.25.0 candidate, ADR-022). One
# consumer profile, l9.projection/pr-audit@1, selects the admitted global law a
# revision-bound pull-request audit cites: by exact id from record collections
# and by whole section from the other ledgers. The profile, its composition
# profile, and both payload schemas are pinned whole by canonical-JSON digest
# (validator-local, as RC-028 and RC-030): an in-place change is a new version.
# Selected contracts close over their source_invariants, every source is a
# registered canonical ledger that permits projection, no selector overlaps a
# forbidden exclusion for its own source class, and the composed schema names
# exactly one namespace per declared source class with exactly the sections
# its selectors produce. The check adds no invariant, contract, or criterion.
PRA_PROFILE_ID = "l9.projection/pr-audit@1"
PRA_CONSUMER = "l9-pr-audit"
PRA_OUTPUT_SCHEMA = "l9.projection.pr-audit/v1"
PRA_COMPOSITION_ID = "l9.compose/pr-audit@1"
PRA_COMPOSED_SCHEMA = "l9.composed-projection.pr-audit/v1"
PRA_PROFILE_LABEL = f"projection_profiles[{PRA_PROFILE_ID}]"
PRA_PROFILE_DIGEST = "f38e47275f08cfe0d14af80d470a7e90af645d9e4612860062c16cbc57812941"
PRA_COMPOSITION_DIGEST = (
    "b5807ebc8cc2d4ddd918a42f527738fe16aff4eda9cfb1d46998a2a50297bb90"
)
PRA_SCHEMA_DIGESTS = {
    PRA_OUTPUT_SCHEMA: (
        "a20fa7af89297ecd2504714c14688191a5e7dc2de328e61c560144c9d719d4fe"
    ),
    PRA_COMPOSED_SCHEMA: (
        "04de5a6495d7f39e88091035e378d188978c74d27cd5f6feebaeb1381e3db7f0"
    ),
}
PRA_FORBIDDEN = (
    "obligation_not_admitted_in_a_selected_source",
    "skill_command_or_routing_semantics",
    "adapter_host_or_surface_specific_semantics",
    "repository_local_policy_as_global_law",
    "execution_publication_or_merge_authority_grant",
)
PRA_PROFILE_KEYS = {
    "id",
    "class",
    "consumer",
    "purpose",
    "sources",
    "output",
    "forbidden",
}
# The consumer is named only by the `consumer` field; no other string may bind
# the profile to a skill pack or a skill file.
PRA_SKILL_REFERENCE = re.compile(r"skills/|SKILL\.md", re.IGNORECASE)
PRA_SECTION_SELECTOR = re.compile(
    r"^\$\.(?P<section>[A-Za-z_]\w*)(?:\.(?P<child>[A-Za-z_]\w*))?$"
)
PRA_EXCLUSION_FILTER = re.compile(
    r'^\$\.(?P<collection>[A-Za-z_]\w*)\[\?\(@\.(?P<field>[A-Za-z_]\w*)=="(?P<value>[^"]*)"\)\]$'
)
# source class -> (ledger path, artifact_id, id-keyed collection or None,
# pinned record ids or pinned section selectors)
PRA_SOURCES: dict[str, tuple[str, str, str | None, tuple[str, ...]]] = {
    "vocabulary": (
        "semantics/vocabulary.yaml",
        "l9.vocabulary/global@1",
        None,
        (
            "$.terms.authority",
            "$.terms.law",
            "$.terms.canonical_source",
            "$.terms.semantic_owner",
            "$.terms.semantic_ownership",
            "$.terms.derived_artifact",
            "$.terms.projection",
            "$.terms.provenance",
            "$.terms.semantic_digest",
            "$.terms.receipt",
            "$.terms.validation",
            "$.terms.validation_receipt",
            "$.terms.mechanical_validation",
            "$.terms.conformance",
            "$.terms.constraint",
            "$.terms.hard_constraint",
            "$.terms.admission_decision",
            "$.terms.state_change",
            "$.terms.invalidation",
            "$.terms.impact_analysis",
            "$.terms.dependency_scoped_invalidation",
            "$.terms.surgical_revision",
            "$.terms.semantic_preservation",
            "$.terms.semantic_equivalence",
            "$.terms.unsat_core",
            "$.terms.bounded_autonomy",
            "$.terms.published",
        ),
    ),
    "invariants": (
        INVARIANTS_PATH,
        "l9.invariants/global@1",
        "invariants",
        (
            "L9-AUTH-001",
            "L9-AUTH-002",
            "L9-OWNER-001",
            "L9-SEM-001",
            "L9-SCOPE-001",
            "L9-MONOTONIC-001",
            "L9-PROMOTION-001",
            "L9-DERIVED-001",
            "L9-PROJECTION-001",
            "L9-GLOBALIZATION-001",
            "L9-EVIDENCE-001",
            "L9-ASSURANCE-001",
            "L9-VALIDATION-001",
            "L9-CORRECTNESS-001",
            "L9-UNKNOWN-001",
            "L9-HARD-001",
            "L9-DEGRADE-001",
            "L9-PROV-001",
            "L9-COORD-001",
            "L9-REVISION-001",
            "L9-ADMISSION-001",
            "L9-IDENTITY-001",
            "L9-COMPAT-001",
            "L9-CAPABILITY-001",
        ),
    ),
    "contracts": (
        CONTRACTS_PATH,
        "l9.contracts/global@1",
        "contracts",
        (
            "l9.contract/authority-boundary@1",
            "l9.contract/semantic-ownership@1",
            "l9.contract/monotonic-subordination@1",
            "l9.contract/admission-and-promotion@1",
            "l9.contract/derived-artifact@1",
            "l9.contract/evidence-and-receipt@1",
            "l9.contract/assurance-and-verification@1",
            "l9.contract/unknown-and-degradation@1",
            "l9.contract/hard-constraint@1",
            "l9.contract/provenance-and-coordinate@1",
            "l9.contract/semantic-identity-and-compatibility@1",
            "l9.contract/revision-and-supersession@1",
            "l9.contract/projection@1",
            "l9.contract/validation-and-correctness@1",
            "l9.contract/capability-state@1",
            "l9.contract/conformance-resolution@1",
        ),
    ),
    "authority_model": (
        AUTHORITY_MODEL_PATH,
        "l9.authority-model/global@1",
        None,
        (
            "$.authority_classes",
            "$.admission_rules",
            "$.global_admission_rules",
            "$.promotion_rules",
            "$.agent_authority",
            "$.human_authority",
            "$.escalation_rules",
        ),
    ),
    "artifact_model": (
        "semantics/artifact_model.yaml",
        "l9.artifact-model/global@1",
        None,
        ("$.authority_classes", "$.derivation_rules"),
    ),
    "architecture_rules": (
        "semantics/architecture_rules.yaml",
        "l9.architecture-rules/global@1",
        "rules",
        ("l9.arch-rule/canonical-source-multiple-views@1",),
    ),
    "architecture_patterns": (
        "semantics/architecture_patterns.yaml",
        "l9.architecture-patterns/global@1",
        "patterns",
        (
            "l9.pattern/canonical-source-derived-projections@1",
            "l9.pattern/global-plus-domain-layering@1",
            "l9.pattern/control-plane-execution-plane-separation@1",
            "l9.pattern/authority-candidate-admission@1",
            "l9.pattern/immutable-revisioned-state@1",
            "l9.pattern/read-model-non-authority@1",
        ),
    ),
    "capabilities": (
        "semantics/capabilities.yaml",
        "l9.capabilities/global@1",
        None,
        ("$.capability_state_dimensions", "$.state_dimension_rules"),
    ),
    "conformance_model": (
        "semantics/conformance_model.yaml",
        "l9.conformance-model/global@1",
        None,
        ("$.global_rules", "$.conformance_requirement_shape"),
    ),
    "receipt_catalog": (
        "semantics/receipt_catalog.yaml",
        "l9.receipt-catalog/global@1",
        None,
        (
            "$.global_rules",
            "$.receipt_kernel",
            "$.receipts.validation",
            "$.receipts.admission",
        ),
    ),
    "lifecycle": (
        "semantics/lifecycle.yaml",
        "l9.lifecycle/global@1",
        None,
        ("$.global_rules", "$.state_semantics", "$.lifecycles.published_artifact"),
    ),
    "semantic_dependency_model": (
        "semantics/semantic_dependency_model.yaml",
        "l9.semantic-dependency-model/global@1",
        None,
        ("$.invalidation_rules",),
    ),
    "error_taxonomy": (
        "semantics/error_taxonomy.yaml",
        "l9.error-taxonomy/global@1",
        None,
        ("$.result_domains",),
    ),
}
# Record collections whose records carry a scope; a selected record must be global.
PRA_SCOPED_COLLECTIONS = {"invariants", "contracts"}


def _rc032_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-032", path, field, value, message)


def _rc032_source_ledger(
    name: str, catalog: dict, docs: dict[str, dict], report: Report
) -> dict | None:
    ledger_path, artifact_id, _collection, _pinned = PRA_SOURCES[name]
    declared = _mapping(_mapping(catalog.get("source_classes")).get(name)).get(
        "canonical_artifact"
    )
    ledger = docs.get(ledger_path) or {}
    if (
        declared != ledger_path.removeprefix("semantics/")
        or ledger.get("artifact_id") != artifact_id
        or ledger.get("canonical") is not True
    ):
        _rc032_fail(
            PROFILES_PATH,
            f"source_classes.{name}.canonical_artifact",
            declared,
            f"source {name} must resolve to the canonical ledger {ledger_path} ({artifact_id})",
            report,
        )
        return None
    registry = (docs.get(CANONICAL_SOURCES_PATH) or {}).get("sources")
    registration, count = _unique_entry(registry, "path", ledger_path)
    if (
        count != 1
        or registration is None
        or registration.get("canonical") is not True
        or registration.get("projection_allowed") is not True
    ):
        _rc032_fail(
            PROFILES_PATH,
            f"source_classes.{name}",
            ledger_path,
            f"source {name} must be registered once in {CANONICAL_SOURCES_PATH} as canonical "
            "with projection_allowed: true",
            report,
        )
        return None
    return ledger


def _rc032_record_selectors(
    name: str, selectors: list, ledger: dict, report: Report
) -> set[str]:
    ledger_path, _artifact_id, collection, _pinned = PRA_SOURCES[name]
    field = f"{PRA_PROFILE_LABEL}.sources.{name}.selectors"
    records = ledger.get(collection)
    scopes: dict[str, list] = {}
    for record in records if isinstance(records, list) else []:
        if isinstance(record, dict) and isinstance(record.get("id"), str):
            scopes.setdefault(record["id"], []).append(record.get("scope"))
    selected: set[str] = set()
    for selector in selectors:
        match = ID_EQUALITY_SELECTOR.fullmatch(str(selector))
        if match is None or match.group("collection") != collection:
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                f'selector must be an exact-id filter $.{collection}[?(@.id=="<id>")]; '
                "wildcard, scope, field, and membership selectors are not admitted here",
                report,
            )
            continue
        record_id = match.group("id")
        if record_id in selected:
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                "selector is declared more than once",
                report,
            )
        selected.add(record_id)
        found = scopes.get(record_id, [])
        if len(found) != 1:
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                f"selector must resolve to exactly one record in {ledger_path} (found {len(found)})",
                report,
            )
        elif name in PRA_SCOPED_COLLECTIONS and found[0] != "global":
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                f"selected record must have scope global (found {found[0]!r})",
                report,
            )
    return selected


def _rc032_section_selectors(
    name: str, selectors: list, ledger: dict, report: Report
) -> set[str]:
    ledger_path = PRA_SOURCES[name][0]
    field = f"{PRA_PROFILE_LABEL}.sources.{name}.selectors"
    selected: set[str] = set()
    for selector in selectors:
        text = str(selector)
        match = PRA_SECTION_SELECTOR.fullmatch(text)
        resolved = False
        if match is not None and match.group("section") in ledger:
            section = ledger[match.group("section")]
            child = match.group("child")
            resolved = child is None or (isinstance(section, dict) and child in section)
        if not resolved:
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                f"selector must name one top-level section of {ledger_path}, or one "
                "named child of a mapping section",
                report,
            )
            continue
        if text in selected:
            _rc032_fail(
                PROFILES_PATH,
                field,
                selector,
                "selector is declared more than once",
                report,
            )
        selected.add(text)
    return selected


def _rc032_source_selection(
    name: str, sources: dict, catalog: dict, docs: dict[str, dict], report: Report
) -> set[str] | None:
    _path, _artifact, collection, pinned = PRA_SOURCES[name]
    ledger = _rc032_source_ledger(name, catalog, docs, report)
    if ledger is None:
        return None
    block = sources.get(name)
    selectors = block.get("selectors") if isinstance(block, dict) else None
    field = f"{PRA_PROFILE_LABEL}.sources.{name}.selectors"
    if not isinstance(selectors, list) or not selectors:
        _rc032_fail(
            PROFILES_PATH,
            field,
            selectors,
            "pr-audit source must own a non-empty selectors list",
            report,
        )
        return None
    if collection is None:
        chosen = _rc032_section_selectors(name, selectors, ledger, report)
    else:
        chosen = _rc032_record_selectors(name, selectors, ledger, report)
    if chosen != set(pinned):
        _rc032_fail(
            PROFILES_PATH,
            field,
            {
                "missing": sorted(set(pinned) - chosen),
                "unexpected": sorted(chosen - set(pinned)),
            },
            f"{PRA_PROFILE_ID} is immutable: its {name} selection must be exactly the pinned "
            "set; a different selection is a new profile version",
            report,
        )
    return chosen


def _rc032_closure(
    contracts: object, selected: dict[str, set[str]], report: Report
) -> None:
    field = f"{PRA_PROFILE_LABEL}.sources.invariants.selectors"
    for contract in contracts if isinstance(contracts, list) else []:
        contract_id = contract.get("id") if isinstance(contract, dict) else None
        if not isinstance(contract_id, str) or contract_id not in selected["contracts"]:
            continue
        cited = contract.get("source_invariants")
        for invariant in cited if isinstance(cited, list) else []:
            if not isinstance(invariant, str):
                _rc032_fail(
                    PROFILES_PATH,
                    field,
                    invariant,
                    f"selected contract {contract_id} cites a non-string source_invariants "
                    "entry; closure cannot be decided, so it fails closed",
                    report,
                )
            elif invariant not in selected["invariants"]:
                _rc032_fail(
                    PROFILES_PATH,
                    field,
                    invariant,
                    f"selected contract {contract_id} cites an invariant the profile does not "
                    "select; the projection must close over its contracts' source_invariants",
                    report,
                )


def _rc032_exclusions(
    profile: dict, catalog: dict, docs: dict[str, dict], report: Report
) -> None:
    """No selector of the profile may overlap a payload_excludes entry for its
    own source class: the producer decides the criterion against the canonical
    source, so an overlapping selection fails the receipt closed."""
    definitions = _mapping(
        _mapping(catalog.get("forbidden_constraints")).get("definitions")
    )
    sources = _mapping(profile.get("sources"))
    for token in PRA_FORBIDDEN:
        definition = definitions.get(token)
        field = f"forbidden_constraints.definitions.{token}"
        if (
            not isinstance(definition, dict)
            or definition.get("criterion") not in FORBIDDEN_CRITERIA
        ):
            _rc032_fail(
                PROFILES_PATH,
                field,
                definition,
                f"must declare one of {sorted(FORBIDDEN_CRITERIA)}",
                report,
            )
            continue
        if definition["criterion"] != "payload_excludes":
            continue
        for entry in _list(definition.get("excluded_selections")):
            if not isinstance(entry, dict):
                continue
            source_class = entry.get("source_class")
            excluded = str(entry.get("selector", ""))
            if source_class not in sources:
                continue
            selectors = [
                str(s)
                for s in _list(_mapping(sources.get(source_class)).get("selectors"))
            ]
            section_match = PRA_SECTION_SELECTOR.fullmatch(excluded)
            filter_match = PRA_EXCLUSION_FILTER.fullmatch(excluded)
            overlapping: list[str] = []
            if section_match is not None:
                ex_section = section_match.group("section")
                ex_child = section_match.group("child")
                for selector in selectors:
                    match = PRA_SECTION_SELECTOR.fullmatch(selector)
                    if match is None:
                        if _rc030_section(selector) == ex_section and ex_child is None:
                            overlapping.append(selector)
                        continue
                    if match.group("section") != ex_section:
                        continue
                    if ex_child is None or match.group("child") in (None, ex_child):
                        overlapping.append(selector)
            elif filter_match is not None:
                ledger_path, _artifact, collection, _pinned = PRA_SOURCES.get(
                    source_class, ("", "", None, ())
                )
                if filter_match.group("collection") != collection:
                    for selector in selectors:
                        if _rc030_section(selector) == filter_match.group("collection"):
                            overlapping.append(selector)
                else:
                    records = (docs.get(ledger_path) or {}).get(collection)
                    by_id = {
                        r["id"]: r
                        for r in (records if isinstance(records, list) else [])
                        if isinstance(r, dict) and isinstance(r.get("id"), str)
                    }
                    for selector in selectors:
                        match = ID_EQUALITY_SELECTOR.fullmatch(selector)
                        if match is None:
                            overlapping.append(selector)
                            continue
                        record = by_id.get(match.group("id"))
                        if record is not None and str(
                            record.get(filter_match.group("field"))
                        ) == filter_match.group("value"):
                            overlapping.append(selector)
            else:
                overlapping = selectors
            if overlapping:
                _rc032_fail(
                    PROFILES_PATH,
                    field,
                    {"excluded": excluded, "selectors": overlapping},
                    f"{PRA_PROFILE_ID} selects a path its own forbidden category excludes for "
                    f"source {source_class}; the producer fails that receipt closed",
                    report,
                )


def _rc032_composition(profile: dict, docs: dict[str, dict], report: Report) -> None:
    sources = _mapping(profile.get("sources"))
    for schema_id in (PRA_OUTPUT_SCHEMA, PRA_COMPOSED_SCHEMA):
        defining = _rc030_schema_defining(docs, schema_id)
        if len(defining) != 1:
            _rc032_fail(
                COMPILER_MANIFEST_PATH,
                "requires.artifact_schemas",
                defining,
                f"exactly one registered schema must define {schema_id}",
                report,
            )
            continue
        schema_path = f"semantics/{defining[0]}"
        observed = _rc028_profile_digest(docs.get(schema_path) or {})
        if observed != PRA_SCHEMA_DIGESTS[schema_id]:
            _rc032_fail(
                schema_path,
                "digest",
                observed,
                "an admitted @1 payload schema is immutable, field constraints included; "
                "a change requires a new schema version",
                report,
            )
    composed_names = _rc030_schema_defining(docs, PRA_COMPOSED_SCHEMA)
    if len(composed_names) == 1:
        schema_path = f"semantics/{composed_names[0]}"
        schema = docs.get(schema_path) or {}
        expected = list(sources)
        if schema.get("type") != "object" or schema.get("required") != expected:
            _rc032_fail(
                schema_path,
                "required",
                schema.get("required"),
                "must require exactly the declared source classes, in declaration order",
                report,
            )
        properties = _mapping(schema.get("properties"))
        if set(properties) != {"schema", *expected}:
            _rc032_fail(
                schema_path,
                "properties",
                sorted(properties),
                "must define exactly one namespace per declared source class",
                report,
            )
        for source_class in expected:
            namespace = _mapping(properties.get(source_class))
            sections = list(
                dict.fromkeys(
                    _rc030_section(s)
                    for s in (
                        _mapping(sources.get(source_class)).get("selectors") or []
                    )
                    if isinstance(s, str)
                )
            )
            if (
                namespace.get("type") != "object"
                or namespace.get("required") != sections
            ):
                _rc032_fail(
                    schema_path,
                    f"properties.{source_class}.required",
                    namespace.get("required"),
                    f"must require exactly {sections}, the sections its selectors produce",
                    report,
                )
            if set(_mapping(namespace.get("properties"))) != set(sections):
                _rc032_fail(
                    schema_path,
                    f"properties.{source_class}.properties",
                    sorted(_mapping(namespace.get("properties"))),
                    "must type exactly the selected sections",
                    report,
                )
    compositions = (docs.get(COMPOSITION_PROFILES_PATH) or {}).get("profiles") or []
    composition, count = _unique_entry(compositions, "id", PRA_COMPOSITION_ID)
    if composition is None:
        _rc032_fail(
            COMPOSITION_PROFILES_PATH,
            PRA_COMPOSITION_ID,
            count,
            "composition profile must exist exactly once",
            report,
        )
        return
    clabel = f"profiles[{PRA_COMPOSITION_ID}]"
    if composition.get("composes") != {"projection_profile": PRA_PROFILE_ID}:
        _rc032_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.composes",
            composition.get("composes"),
            f"must compose exactly {PRA_PROFILE_ID}",
            report,
        )
    if composition.get("merge_strategy") != NAMESPACE_STRATEGY:
        _rc032_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.merge_strategy",
            composition.get("merge_strategy"),
            "must be the source_class_namespace placement strategy exactly",
            report,
        )
    if (composition.get("output") or {}) != {"schema": PRA_COMPOSED_SCHEMA}:
        _rc032_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.output",
            composition.get("output"),
            f"must be {PRA_COMPOSED_SCHEMA}",
            report,
        )
    if _rc028_profile_digest(composition) != PRA_COMPOSITION_DIGEST:
        _rc032_fail(
            COMPOSITION_PROFILES_PATH,
            f"{clabel}.digest",
            _rc028_profile_digest(composition),
            "an admitted @1 composition profile is immutable; a change requires a new version",
            report,
        )


def _evaluate_rc032(docs: dict[str, dict], report: Report) -> None:
    catalog = docs.get(PROFILES_PATH) or {}
    profile, count = _unique_entry(
        catalog.get("projection_profiles"), "id", PRA_PROFILE_ID
    )
    if count != 1 or profile is None:
        _rc032_fail(
            PROFILES_PATH,
            "projection_profiles",
            PRA_PROFILE_ID,
            f"pr-audit projection profile must exist exactly once (found {count})",
            report,
        )
        return
    label = PRA_PROFILE_LABEL
    if set(profile) != PRA_PROFILE_KEYS:
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.keys",
            sorted(map(str, profile)),
            f"profile must carry exactly {sorted(PRA_PROFILE_KEYS)}; an undeclared field "
            "would add meaning the release record does not admit, and `rules` or an extra "
            "output key is reported unresolved by the producer",
            report,
        )
    if profile.get("class") != "consumer" or profile.get("consumer") != PRA_CONSUMER:
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.consumer",
            profile.get("consumer"),
            f"must be a consumer profile for {PRA_CONSUMER}",
            report,
        )
    if _mapping(profile.get("output")) != {"schema": PRA_OUTPUT_SCHEMA}:
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.output",
            profile.get("output"),
            f"output must be exactly {{schema: {PRA_OUTPUT_SCHEMA}}}",
            report,
        )
    if tuple(_list(profile.get("forbidden"))) != PRA_FORBIDDEN:
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.forbidden",
            profile.get("forbidden"),
            f"forbidden must be exactly {list(PRA_FORBIDDEN)}, in order",
            report,
        )
    skill_refs = sorted(
        {
            s
            for key, value in profile.items()
            if key != "consumer"
            for s in _rc028_strings(value)
            if PRA_SKILL_REFERENCE.search(s)
        }
    )
    if skill_refs:
        _rc032_fail(
            PROFILES_PATH,
            label,
            skill_refs,
            "pr-audit projection must not reference a skill pack or skill file; the consumer "
            "is named by the consumer field only",
            report,
        )
    digest = _rc028_profile_digest(profile)
    if digest != PRA_PROFILE_DIGEST:
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.digest",
            digest,
            f"{PRA_PROFILE_ID} is immutable: its entry must hash to {PRA_PROFILE_DIGEST}; "
            "any change, including purpose text, is a new profile version",
            report,
        )
    sources = profile.get("sources")
    if not isinstance(sources, dict):
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.sources",
            sources,
            "pr-audit profile sources must be a source-local selector mapping",
            report,
        )
        return
    if list(sources) != list(PRA_SOURCES):
        _rc032_fail(
            PROFILES_PATH,
            f"{label}.sources",
            list(map(str, sources)),
            f"pr-audit projection sources must be exactly {list(PRA_SOURCES)}, in order",
            report,
        )
    selected: dict[str, set[str]] = {}
    for name in PRA_SOURCES:
        if name in sources:
            chosen = _rc032_source_selection(name, sources, catalog, docs, report)
            if chosen is not None:
                selected[name] = chosen
    if "contracts" in selected and "invariants" in selected:
        _rc032_closure(
            (docs.get(CONTRACTS_PATH) or {}).get("contracts"), selected, report
        )
    _rc032_exclusions(profile, catalog, docs, report)
    _rc032_composition(profile, docs, report)


def _check_rc032_negative_cases(docs: dict[str, dict], report: Report) -> None:
    selectors = f"{PRA_PROFILE_LABEL}.sources.{{}}.selectors"

    def mutated(path: str, mutate) -> dict[str, dict]:
        candidate = copy.deepcopy(docs)
        mutate(candidate[path])
        return candidate

    def pra(doc: dict) -> dict:
        return next(
            p for p in doc["projection_profiles"] if p.get("id") == PRA_PROFILE_ID
        )

    def comp(doc: dict) -> dict:
        return next(p for p in doc["profiles"] if p.get("id") == PRA_COMPOSITION_ID)

    def ledger_record(doc: dict, collection: str, record_id: str) -> dict:
        record, _ = _unique_entry(doc[collection], "id", record_id)
        return record

    composed_path = "semantics/" + _rc030_schema_defining(docs, PRA_COMPOSED_SCHEMA)[0]
    projection_path = "semantics/" + _rc030_schema_defining(docs, PRA_OUTPUT_SCHEMA)[0]
    cases = [
        (
            "profile deleted",
            PROFILES_PATH,
            lambda d: d["projection_profiles"].remove(pra(d)),
            "projection_profiles",
        ),
        (
            "profile duplicated",
            PROFILES_PATH,
            lambda d: d["projection_profiles"].append(copy.deepcopy(pra(d))),
            "projection_profiles",
        ),
        (
            "wrong profile class",
            PROFILES_PATH,
            lambda d: pra(d).update({"class": "runtime"}),
            f"{PRA_PROFILE_LABEL}.consumer",
        ),
        (
            "consumer retargeted",
            PROFILES_PATH,
            lambda d: pra(d).update(consumer="Cursor-Governance"),
            f"{PRA_PROFILE_LABEL}.consumer",
        ),
        (
            "undeclared field added",
            PROFILES_PATH,
            lambda d: pra(d).update(rules=["any"]),
            f"{PRA_PROFILE_LABEL}.keys",
        ),
        (
            "output extended",
            PROFILES_PATH,
            lambda d: pra(d)["output"].update(reshape={"$literal": {}}),
            f"{PRA_PROFILE_LABEL}.output",
        ),
        (
            "forbidden reordered",
            PROFILES_PATH,
            lambda d: pra(d)["forbidden"].reverse(),
            f"{PRA_PROFILE_LABEL}.forbidden",
        ),
        (
            "authority boundary dropped",
            PROFILES_PATH,
            lambda d: pra(d)["forbidden"].remove(
                "execution_publication_or_merge_authority_grant"
            ),
            f"{PRA_PROFILE_LABEL}.forbidden",
        ),
        (
            "skill dependency",
            PROFILES_PATH,
            lambda d: pra(d).update(
                purpose=pra(d)["purpose"] + " Bound through skills/x."
            ),
            PRA_PROFILE_LABEL,
        ),
        (
            "@1 purpose changed in place",
            PROFILES_PATH,
            lambda d: pra(d).update(purpose="Rebound to a different meaning."),
            f"{PRA_PROFILE_LABEL}.digest",
        ),
        (
            "arbitrary wildcard selector",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["invariants"]["selectors"].append(
                "$.invariants[*]"
            ),
            selectors.format("invariants"),
        ),
        (
            "selector names an undeclared id",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["contracts"]["selectors"].append(
                '$.contracts[?(@.id=="l9.contract/not-admitted@1")]'
            ),
            selectors.format("contracts"),
        ),
        (
            "duplicate selector",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["vocabulary"]["selectors"].append(
                "$.terms.authority"
            ),
            selectors.format("vocabulary"),
        ),
        (
            "non-global record selected",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["invariants"]["selectors"].append(
                '$.invariants[?(@.id=="INV-VALIDATION-MONOTONICITY")]'
            ),
            selectors.format("invariants"),
        ),
        (
            "contract closure broken",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["invariants"]["selectors"].remove(
                '$.invariants[?(@.id=="L9-CAPABILITY-001")]'
            ),
            selectors.format("invariants"),
        ),
        (
            "section selector names a missing section",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["authority_model"]["selectors"].append(
                "$.self_merge_authority"
            ),
            selectors.format("authority_model"),
        ),
        (
            "nested selector names a missing child",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["receipt_catalog"]["selectors"].append(
                "$.receipts.merge"
            ),
            selectors.format("receipt_catalog"),
        ),
        (
            "excluded authority section selected",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["authority_model"]["selectors"].append(
                "$.compiler_authority"
            ),
            "forbidden_constraints.definitions.execution_publication_or_merge_authority_grant",
        ),
        (
            "excluded routing path selected",
            PROFILES_PATH,
            lambda d: pra(d)["sources"]["capabilities"]["selectors"].append(
                "$.invocability_contract"
            ),
            "forbidden_constraints.definitions.skill_command_or_routing_semantics",
        ),
        (
            "excluded source class added",
            PROFILES_PATH,
            lambda d: pra(d)["sources"].update(
                repository_classes={"selectors": ["$.classes"]}
            ),
            "forbidden_constraints.definitions.repository_local_policy_as_global_law",
        ),
        (
            "exclusion widened onto a selected section",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"]["definitions"][
                "skill_command_or_routing_semantics"
            ]["excluded_selections"].append(
                {
                    "source_class": "capabilities",
                    "selector": "$.capability_state_dimensions",
                }
            ),
            "forbidden_constraints.definitions.skill_command_or_routing_semantics",
        ),
        (
            "forbidden category undefined",
            PROFILES_PATH,
            lambda d: d["forbidden_constraints"]["definitions"].pop(
                "repository_local_policy_as_global_law"
            ),
            "forbidden_constraints.definitions.repository_local_policy_as_global_law",
        ),
        (
            "source dropped",
            PROFILES_PATH,
            lambda d: pra(d)["sources"].pop("error_taxonomy"),
            f"{PRA_PROFILE_LABEL}.sources",
        ),
        (
            "source not projectable",
            CANONICAL_SOURCES_PATH,
            lambda d: _unique_entry(
                d["sources"], "path", "semantics/receipt_catalog.yaml"
            )[0].update(projection_allowed=False),
            "source_classes.receipt_catalog",
        ),
        (
            "selected invariant demoted from global",
            INVARIANTS_PATH,
            lambda d: ledger_record(d, "invariants", "L9-HARD-001").update(
                scope="domain"
            ),
            selectors.format("invariants"),
        ),
        (
            "selected contract cites an unselected invariant",
            CONTRACTS_PATH,
            lambda d: ledger_record(d, "contracts", "l9.contract/hard-constraint@1")[
                "source_invariants"
            ].append("L9-STRATEGY-001"),
            selectors.format("invariants"),
        ),
        (
            "composition profile deleted",
            COMPOSITION_PROFILES_PATH,
            lambda d: d["profiles"].remove(comp(d)),
            PRA_COMPOSITION_ID,
        ),
        (
            "composition retargeted",
            COMPOSITION_PROFILES_PATH,
            lambda d: comp(d).update(composes={"projection_profile": AI_PROFILE_ID}),
            f"profiles[{PRA_COMPOSITION_ID}].composes",
        ),
        (
            "composition falls back to deep merge",
            COMPOSITION_PROFILES_PATH,
            lambda d: comp(d).update(merge_strategy=dict(DEEP_MERGE_STRATEGY)),
            f"profiles[{PRA_COMPOSITION_ID}].merge_strategy",
        ),
        (
            "composition changed in place",
            COMPOSITION_PROFILES_PATH,
            lambda d: comp(d).update(purpose="Rebound."),
            f"profiles[{PRA_COMPOSITION_ID}].digest",
        ),
        (
            "composed schema drops a namespace",
            composed_path,
            lambda d: d["required"].pop(),
            "required",
        ),
        (
            "composed schema adds a namespace",
            composed_path,
            lambda d: d["properties"].update(extra={"type": "object"}),
            "properties",
        ),
        (
            "namespace section set drifts",
            composed_path,
            lambda d: d["properties"]["lifecycle"]["required"].append("unselected"),
            "properties.lifecycle.required",
        ),
        (
            "composed schema scope pin removed",
            composed_path,
            lambda d: d["properties"]["invariants"]["properties"]["invariants"][
                "items"
            ]["properties"].pop("scope"),
            "digest",
        ),
        (
            "projection schema escalation pin weakened",
            projection_path,
            lambda d: d["properties"]["escalation_rules"]["properties"].update(
                unknown={"enum": ["remain_unknown", "assume_resolved"]}
            ),
            "digest",
        ),
        (
            "projection schema unregistered",
            COMPILER_MANIFEST_PATH,
            lambda d: d["requires"]["artifact_schemas"].remove(
                projection_path.split("/", 1)[1]
            ),
            "requires.artifact_schemas",
        ),
    ]
    # Ledger-side cases leave the profile untouched; their failure is reported
    # against the profile's selection, as RC-028 reports it.
    ledger_side = {CANONICAL_SOURCES_PATH, INVARIANTS_PATH, CONTRACTS_PATH}
    for label, path, mutate, field in cases:
        candidate_report = Report()
        _evaluate_rc032(mutated(path, mutate), candidate_report)
        report_path = PROFILES_PATH if path in ledger_side else path
        prefix = f"FAIL RC-032 {report_path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-032",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-032 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-032-NEG",
            f"{len(cases)} pr-audit projection negative cases fail closed at their intended field",
        )


def check_rc032(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc032(docs, report)
    if len(report.failures) == before:
        pinned = {name: len(spec[3]) for name, spec in PRA_SOURCES.items()}
        report.ok(
            "RC-032",
            f"{PRA_PROFILE_ID} exists once as the {PRA_CONSUMER} consumer profile at its pinned "
            f"digest, selects {pinned['invariants']} global invariants, {pinned['contracts']} "
            "global contracts closed over their source_invariants, and whole sections from "
            f"{len(PRA_SOURCES) - 2} further registered projectable ledgers, overlaps no forbidden "
            f"exclusion, names no skill; {PRA_COMPOSITION_ID} composes it under "
            f"source_class_namespace at its pinned digest; {PRA_OUTPUT_SCHEMA} and "
            f"{PRA_COMPOSED_SCHEMA} are each defined by one registered schema at its pinned digest, "
            "and the composed schema names exactly one namespace per declared source class with "
            "exactly its selected sections",
        )
        _check_rc032_negative_cases(docs, report)


# RC-033 Composition provenance-constraint closure (Strategic Value admission candidate,
# owner decision D2/R2). A composition profile's required_provenance token is evaluated
# only through a criterion the composition catalog declares in provenance_constraints, in
# the language the Semantic Compiler implements; a token left undefined stays unresolved
# there, so here every declared token must be defined. The catalog states that law as a
# global rule, and keeps source projection provenance required.
PROVENANCE_LANGUAGE = {"name": "l9.provenance-constraint", "version": 1}
PROVENANCE_CRITERIA = frozenset(
    {
        "component_projection_refs",
        "component_projection_digests",
        "composition_profile_ref",
        "composition_profile_digest",
    }
)
PROVENANCE_RULE = (
    "required_provenance_is_evaluated_only_through_declared_provenance_constraints"
)


def _rc033_fail(field: str, value: object, message: str, report: Report) -> None:
    report.fail("RC-033", COMPOSITION_PROFILES_PATH, field, value, message)


def _rc033_rules(catalog: dict, report: Report) -> None:
    rules = _mapping(catalog.get("global_rules"))
    for rule in ("source_projection_provenance_required", PROVENANCE_RULE):
        if rules.get(rule) is not True:
            _rc033_fail(f"global_rules.{rule}", rules.get(rule), "must be true", report)


def _rc033_declared_tokens(catalog: dict, report: Report) -> dict[str, list[str]]:
    """Every required_provenance token, mapped to the profiles that declare it."""
    tokens: dict[str, list[str]] = {}
    for profile in catalog.get("profiles") or []:
        record = _mapping(profile)
        declared = record.get("required_provenance")
        if declared is None:
            continue
        if not isinstance(declared, list) or not all(
            isinstance(t, str) for t in declared
        ):
            _rc033_fail(
                f"profiles[{record.get('id')}].required_provenance",
                declared,
                "must be a list of token names",
                report,
            )
            continue
        for token in declared:
            tokens.setdefault(token, []).append(str(record.get("id")))
    return tokens


def _rc033_definitions(
    constraints: dict, tokens: dict[str, list[str]], report: Report
) -> None:
    if constraints["criterion_language"] != PROVENANCE_LANGUAGE:
        _rc033_fail(
            "provenance_constraints.criterion_language",
            constraints["criterion_language"],
            f"must be {PROVENANCE_LANGUAGE}",
            report,
        )
    definitions = _mapping(constraints["definitions"])
    for token, definition in sorted(definitions.items()):
        well_formed = isinstance(definition, dict) and set(definition) == {"criterion"}
        if not well_formed or definition.get("criterion") not in PROVENANCE_CRITERIA:
            _rc033_fail(
                f"provenance_constraints.definitions.{token}",
                definition,
                f"must be exactly one criterion from {sorted(PROVENANCE_CRITERIA)}",
                report,
            )
    for token, profiles in sorted(tokens.items()):
        if token not in definitions:
            _rc033_fail(
                f"provenance_constraints.definitions.{token}",
                None,
                f"required by {sorted(profiles)} but declares no criterion",
                report,
            )


def _evaluate_rc033(docs: dict[str, dict], report: Report) -> None:
    catalog = _mapping(docs.get(COMPOSITION_PROFILES_PATH))
    _rc033_rules(catalog, report)
    tokens = _rc033_declared_tokens(catalog, report)
    constraints = catalog.get("provenance_constraints")
    if not tokens and constraints is None:
        return
    if not isinstance(constraints, dict) or set(constraints) != {
        "criterion_language",
        "definitions",
    }:
        _rc033_fail(
            "provenance_constraints",
            sorted(constraints) if isinstance(constraints, dict) else constraints,
            "must declare exactly criterion_language and definitions",
            report,
        )
        return
    _rc033_definitions(constraints, tokens, report)


def _check_rc033_negative_cases(docs: dict[str, dict], report: Report) -> None:
    def defs(d: dict) -> dict:
        return d["provenance_constraints"]["definitions"]

    cases = [
        (
            "block removed",
            lambda d: d.pop("provenance_constraints"),
            "provenance_constraints",
        ),
        (
            "extra block key",
            lambda d: d["provenance_constraints"].update(rule="x"),
            "provenance_constraints",
        ),
        (
            "language version changed",
            lambda d: d["provenance_constraints"]["criterion_language"].update(
                version=2
            ),
            "provenance_constraints.criterion_language",
        ),
        (
            "token definition removed",
            lambda d: defs(d).pop("source_projection_digests"),
            "provenance_constraints.definitions.source_projection_digests",
        ),
        (
            "unknown criterion",
            lambda d: defs(d).update(source_projection_refs={"criterion": "trusted"}),
            "provenance_constraints.definitions.source_projection_refs",
        ),
        (
            "criterion parameter added",
            lambda d: defs(d)["composition_profile_ref"].update(strict=True),
            "provenance_constraints.definitions.composition_profile_ref",
        ),
        (
            "evaluation rule removed",
            lambda d: d["global_rules"].pop(PROVENANCE_RULE),
            f"global_rules.{PROVENANCE_RULE}",
        ),
        (
            "provenance obligation dropped",
            lambda d: d["global_rules"].update(
                source_projection_provenance_required=False
            ),
            "global_rules.source_projection_provenance_required",
        ),
    ]
    for label, mutate, field in cases:
        candidate = copy.deepcopy(docs)
        mutate(candidate[COMPOSITION_PROFILES_PATH])
        candidate_report = Report()
        _evaluate_rc033(candidate, candidate_report)
        prefix = f"FAIL RC-033 {COMPOSITION_PROFILES_PATH} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-033",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {field}",
            )
    if not any(
        f.startswith(f"FAIL RC-033 {VALIDATOR_PATH} negative_case")
        for f in report.failures
    ):
        report.ok(
            "RC-033-NEG",
            f"{len(cases)} provenance-constraint negative cases fail closed at their intended field",
        )


def check_rc033(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc033(docs, report)
    if len(report.failures) == before:
        catalog = _mapping(docs.get(COMPOSITION_PROFILES_PATH))
        declaring = sorted(
            str(p.get("id"))
            for p in catalog.get("profiles") or []
            if isinstance(p, dict) and "required_provenance" in p
        )
        report.ok(
            "RC-033",
            f"every required_provenance token of {declaring} is defined once in "
            f"provenance_constraints in {PROVENANCE_LANGUAGE['name']}@{PROVENANCE_LANGUAGE['version']} "
            f"with one of {len(PROVENANCE_CRITERIA)} implemented criteria; source projection "
            "provenance stays required and the evaluation rule is declared",
        )
        if "provenance_constraints" in catalog:
            _check_rc033_negative_cases(docs, report)


# RC-034 Domain projection architecture v1 (ADR-033 candidate). Eight reusable
# domain projection profiles (class domain) declared by domain_projection_model.yaml,
# their compositions and registered source-class payload schemas, seven domain consumer
# bindings, and the two domain composition contracts. Rule ids DOMAIN-001..010 are
# declared by the model, BINDING-001..004 and COMPOSE-001..005 by the binding catalog.
# Validation is observational: nothing here repairs, admits or activates anything.
DOMAIN_MODEL_PATH = "semantics/domain_projection_model.yaml"
DOMAIN_BINDINGS_PATH = "semantics/domain_consumer_bindings.yaml"
DOMAIN_COMPILER_MANIFEST_PATH = "semantics/generic_compiler_manifest.yaml"
DOMAIN_CANONICAL_SOURCES_PATH = "semantics/canonical_sources.yaml"
DOMAIN_NAMES = (
    "architecture",
    "strategic-value",
    "signals",
    "governance",
    "evidence-provenance",
    "contracts-conformance",
    "capabilities-dependencies",
    "identity-attribution",
)
# Domain profile successors (ADR-043, decision D6). A successor version keeps its
# domain record, consumer, sources and forbidden set, names its predecessor in
# successor_of, emits a /v<N> output, and is checked against the live contract
# catalog. Its admitted predecessor stays immutable and is checked against the
# contract catalog it was admitted with (DOMAIN_V1_CONTRACT_CATALOG), so a later
# contract cannot break an admitted closure and an enumerated list is never
# edited in place.
DOMAIN_SUCCESSORS: dict[str, tuple[int, ...]] = {"contracts-conformance": (2,)}
DOMAIN_PROFILE_ID = re.compile(
    r"^l9\.projection/(?P<name>[a-z-]+)@(?P<version>[1-9]\d*)$"
)
DOMAIN_V1_CONTRACT_CATALOG = frozenset(
    {
        "l9.contract/authority-boundary@1",
        "l9.contract/semantic-ownership@1",
        "l9.contract/monotonic-subordination@1",
        "l9.contract/admission-and-promotion@1",
        "l9.contract/derived-artifact@1",
        "l9.contract/evidence-and-receipt@1",
        "l9.contract/assurance-and-verification@1",
        "l9.contract/unknown-and-degradation@1",
        "l9.contract/hard-constraint@1",
        "l9.contract/provenance-and-coordinate@1",
        "l9.contract/semantic-identity-and-compatibility@1",
        "l9.contract/revision-and-supersession@1",
        "l9.contract/projection@1",
        "l9.contract/validation-and-correctness@1",
        "l9.contract/capability-state@1",
        "l9.contract/product-kind@1",
        "l9.contract/product-topology@1",
        "l9.contract/requirement-resolution@1",
        "l9.contract/semantic-resolution@1",
        "l9.contract/technology-binding@1",
        "l9.contract/conformance-resolution@1",
        "l9.contract/product-manifest@1",
        "l9.contract/identity-topology@1",
        "l9.contract/identity-resolution@1",
        "l9.contract/identity-assertion@1",
        "l9.contract/product-release@1",
        "l9.contract/strategic-value-assessment@1",
        "l9.contract/strategic-interaction-assessment@1",
        "l9.contract/strategic-value-interaction-composition@1",
        "l9.contract/domain-composition-compatibility@1",
        "l9.contract/domain-composition-provenance@1",
    }
)
DOMAIN_PROFILE_FIELDS = frozenset(
    {
        "id",
        "class",
        "consumer",
        "purpose",
        "sources",
        "output",
        "forbidden",
        "payload_validation",
    }
)
DOMAIN_COMPOSITION_FIELDS = frozenset(
    {
        "id",
        "purpose",
        "accepts",
        "composes",
        "merge_strategy",
        "conflict_result",
        "output",
        "payload_validation",
    }
)
DOMAIN_PAYLOAD_VALIDATION = {
    "protocol": "l9.payload-validation/source-class-dispatch@1"
}
DOMAIN_CONSUMER_PREFIX = "semantic_domain."
DOMAIN_RECORD_FIELDS = frozenset(
    {
        "id",
        "consumer",
        "projection_profile",
        "composition_profile",
        "owned_question",
        "primary_anchors",
        "mandatory_closure",
        "cross_domain_references",
        "irreducible_boundary",
        "negative_witness",
        "forbidden_interpretations",
    }
)
DOMAIN_COMMON_CLOSURE = (
    "L9-AUTH-001",
    "L9-PROV-001",
    "L9-UNKNOWN-001",
    "L9-COMPAT-001",
    "L9-PROJECTION-001",
)
DOMAIN_FORBIDDEN_INTERPRETATIONS = {
    "architecture": {
        "provider_specific_implementation_as_architecture_law",
        "architecture_observation_as_admission",
        "consumer_specific_agent_instructions_as_architecture",
    },
    "strategic-value": {
        "qualitative_claim_as_numeric_measurement",
        "numerical_result_as_independent_verification",
        "consumer_as_numerical_method_authority",
        "missing_evidence_as_zero_value",
    },
    "signals": {
        "signal_propagation_as_proof_of_value",
        "feedback_as_automatic_learning",
        "signal_consumption_as_action_authority",
    },
    "governance": {
        "validation_as_admission",
        "execution_success_as_authority",
        "consumer_self_authorization",
    },
    "evidence-provenance": {
        "evidence_as_semantic_authority",
        "stale_receipt_as_current_assurance",
        "provenance_as_proof_of_correctness",
    },
    "contracts-conformance": {
        "candidate_defined_correctness",
        "validation_mutating_subject",
        "conformance_as_authorization",
    },
    "capabilities-dependencies": {
        "capability_as_authority",
        "declared_as_invocable",
        "undeclared_semantic_substitution",
    },
    "identity-attribution": {
        "surface_identity_as_actor_identity",
        "provider_identity_as_authorship",
        "unresolved_actor_as_consequential_author",
    },
}
DOMAIN_MODEL_RULES = tuple(f"DOMAIN-{n:03d}" for n in range(1, 11))
DOMAIN_BINDING_RULES = tuple(f"BINDING-{n:03d}" for n in range(1, 5)) + tuple(
    f"COMPOSE-{n:03d}" for n in range(1, 6)
)
DOMAIN_BINDING_IDS = tuple(
    f"l9.domain-consumer-binding/{n}@1"
    for n in (
        "gar",
        "strategic-planner",
        "cursor",
        "coding-agent",
        "simple-plan",
        "claude-code",
        # Manus host admission (owner decision 2026-11-21): the Manus host has
        # exactly one canonical surface, manus-cloud, and no SessionStart hook.
        "manus",
    )
) + (
    # Successor of claude-code@1 (owner decision 2026-11-20): the claude-code
    # host has exactly the surfaces claude-code-cli and claude-code-web. The
    # admitted @1 stays unedited (bindings_are_versioned_and_immutable_once_admitted).
    "l9.domain-consumer-binding/claude-code@2",
    # Successor of strategic-planner@1 (FND-L3 candidate): the same consumer identity,
    # now carried by skills/l9-strategic-plan/SKILL.md in cursor-governance.
    "l9.domain-consumer-binding/strategic-planner@2",
    "l9.domain-consumer-binding/gar@2",
)
DOMAIN_BINDING_VERSION = re.compile(
    r"^(l9\.domain-consumer-binding/[a-z0-9-]+)@([1-9]\d*)$"
)
DOMAIN_COMPATIBILITY_CONTRACT = "l9.contract/domain-composition-compatibility@1"
DOMAIN_PROVENANCE_CONTRACT = "l9.contract/domain-composition-provenance@1"
DOMAIN_CONTRACT_TOKENS = {
    DOMAIN_COMPATIBILITY_CONTRACT: {
        "requires": {
            "every_member_names_an_exact_domain_profile_id_profile_digest_canonical_source_coordinates_source_digests_and_output_schema",
            "every_member_resolves_against_one_governing_revision_or_an_explicit_compatibility_declaration_between_its_revisions",
            "an_identity_bearing_record_selected_by_two_members_is_canonically_equivalent_and_has_one_owner",
            "every_required_member_and_its_required_semantic_dependencies_resolve_without_undeclared_substitution",
            "every_material_unresolved_input_of_any_member_remains_unresolved_in_the_result",
            "members_carrying_different_claim_classes_are_kept_distinct",
        },
        "guarantees": {
            "compatible_requires_every_required_check_to_be_satisfied",
            "an_established_authoritative_conflict_is_incompatible",
            "a_missing_required_rule_coordinate_or_evidence_is_unresolved_never_compatible",
            "the_compatibility_result_is_a_derived_noncanonical_artifact",
            "each_member_keeps_its_own_source_identity_and_digest",
        },
        "forbidden": {
            "silent_precedence_between_members",
            "reconciliation_of_conflicting_identity_bearing_records",
            "assumed_equivalence_of_different_revisions",
            "authority_expansion_through_composition",
            "promotion_of_a_composed_result_to_canonical_semantics",
            "equating_different_claim_classes",
            "treating_signal_evidence_as_strategic_value_evidence",
        },
        "outcomes": {
            "satisfied": "compatible",
            "violated": "incompatible",
            "unresolved": "unresolved",
        },
    },
    DOMAIN_PROVENANCE_CONTRACT: {
        "requires": {
            "source_repository_and_source_commit_are_recorded",
            "each_canonical_artifact_id_and_canonical_artifact_digest_is_recorded",
            "each_profile_id_and_profile_digest_is_recorded",
            "the_domain_consumer_binding_id_and_binding_digest_are_recorded",
            "each_governing_composition_contract_id_and_its_catalog_digest_are_recorded",
            "the_projection_and_composition_engine_identity_and_version_are_recorded",
            "digests_use_the_canonical_json_and_semantic_digest_conventions_of_l9_compiler_projection_engine_at_1",
        },
        "guarantees": {
            "the_content_digest_excludes_nondeterministic_metadata",
            "the_content_digest_and_the_evaluation_receipt_digest_are_distinct",
            "a_change_to_any_recorded_source_profile_binding_or_contract_digest_or_any_material_coordinate_requires_revalidation",
            "replay_from_the_recorded_coordinates_reproduces_the_content_digest",
            "material_unknowns_of_the_inputs_are_preserved",
        },
        "forbidden": {
            "a_second_digest_subject_or_output_form_for_a_projection_artifact_or_its_receipt",
            "timestamps_in_a_deterministic_content_identity",
            "ambiguous_serialization",
            "undeclared_transformation",
            "presenting_a_stale_composition_as_current",
            "provenance_as_proof_of_correctness",
        },
        "outcomes": {
            "satisfied": "provenance_complete_and_current",
            "violated": "provenance_incomplete_or_falsified",
            "unresolved": "required_coordinate_unavailable",
        },
    },
}
# DOMAIN-010: canonical-JSON sha256 of every projection profile that is not class
# domain, and of every composition profile that composes no domain profile, as they
# stood on main at b6db83d. Adding domain profiles changes neither list.
DOMAIN_PREDECESSOR_PROJECTION_DIGEST = (
    "d8d411de90476a7ffc82f741292fc53f3415d500c89fa20c689ffb48c0018984"
)
DOMAIN_PREDECESSOR_COMPOSITION_DIGEST = (
    "592d42c1e1ebf405fe938183ba5879a2332bda0c81caff72741ca8d1dba75c96"
)
# Non-domain profiles registered after b6db83d, each by an admitted successor release. They
# are named one by one, so the predecessor digests above stay exact: adding a profile is an
# explicit edit here, and changing, removing or reordering a predecessor still fails.
DOMAIN_010_LATER_PROFILES = frozenset(
    {
        "l9.projection/technical-coordination@1",  # v3.39.0
        "l9.projection/auditor-execution@1",  # v3.46.0 (ADR-043)
        "l9.projection/stage-provider-bindings@2",  # v3.47.0 candidate (successor of @1)
        "l9.projection/auditor-execution@2",  # v3.49.0 candidate (RC-038)
        "l9.projection/strategic-planner-value@2",  # v3.49.0 candidate (RC-038)
        "l9.projection/technical-coordination@2",  # v3.56.0 (ADR-047)
        "l9.projection/cursor-governance-operating-plane@3",  # v3.56.0 (ADR-047)
        "l9.projection/autonomy@1",  # v3.59.0 candidate (M-ASN-FND-170)
        "l9.projection/technical-coordination@3",  # v3.59.0 candidate (M-ASN-FND-170)
    }
)
DOMAIN_010_LATER_COMPOSITIONS = frozenset(
    {
        "l9.compose/technical-coordination@1",  # v3.39.0
        "l9.compose/strategic-planner-value@2",  # v3.49.0 candidate (RC-038)
        "l9.compose/technical-coordination@2",  # v3.56.0 (ADR-047)
        "l9.compose/autonomy@1",  # v3.59.0 candidate (M-ASN-FND-170)
        "l9.compose/technical-coordination@3",  # v3.59.0 candidate (M-ASN-FND-170)
    }
)
# Admitted predecessors of declared domain successors (ADR-043, D6 and D12): the
# canonical-JSON sha256 of each entry as v3.45.0 admitted it. An admitted profile never
# changes in place (PROJECTION-013); DOMAIN-010 above leaves domain profiles out.
DOMAIN_SUCCESSOR_PREDECESSOR_DIGESTS = {
    (PROFILES_PATH, "projection_profiles", "l9.projection/contracts-conformance@1"): (
        "b94e40e8e76cc9b7db97d5a1c15e9e64d090d9ba7869638796a85cd954a5d312"
    ),
    (COMPOSITION_PROFILES_PATH, "profiles", "l9.compose/contracts-conformance@1"): (
        "2335519ed06fb37316baad61e7b57b80c38728c983711a1cafc48f6dd4a17056"
    ),
}
DOMAIN_FORBIDDEN_CRITERIA = frozenset({"payload_excludes", "source_authority"})
DOMAIN_SELECTOR_FILTER = re.compile(
    r'^\$\.(?P<coll>[A-Za-z0-9_-]+)\[\?\(@\.(?P<field>[A-Za-z0-9_-]+)\s*(?P<op>==|contains)\s*"(?P<value>[^"]*)"\)\](?P<rest>(\.[A-Za-z0-9_-]+(\[\*\])?)*)$'
)
DOMAIN_SELECTOR_SEGMENT = re.compile(r"^(?P<key>[A-Za-z0-9_-]+)(?P<all>\[\*\])?$")
DOMAIN_ID_FILTER = re.compile(
    r'^\$\.(?P<coll>[A-Za-z0-9_-]+)\[\?\(@\.id=="(?P<value>[^"]+)"\)\]$'
)
DOMAIN_SECTION = re.compile(r"^\$\.[A-Za-z0-9_-]+$")
DOMAIN_TERM = re.compile(r"^\$\.terms\.[A-Za-z0-9_-]+$")


def _rc034_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-034", path, field, value, message)


RC034_UNHASHABLE = "unhashable: "


def _rc034_digest(value: object) -> str:
    """Canonical-JSON sha256 of *value*; never raises.

    A value canonical JSON cannot encode (mixed-type keys, non-JSON scalars) yields
    an ``unhashable: <reason>`` marker. It equals no digest, so every comparison
    fails closed, and the validator reports it instead of aborting.
    """
    try:
        encoded = json.dumps(
            value, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode("utf-8")
    except (TypeError, ValueError) as exc:
        shown = repr(value)
        if len(shown) > 200:
            shown = shown[:200] + "..."
        return f"{RC034_UNHASHABLE}{exc}; value={shown}"
    return hashlib.sha256(encoded).hexdigest()


def _rc034_nodes(document: object, selector: str) -> list[tuple[tuple, object]] | None:
    """Resolve an l9.selector/v1 selector to (path, value) nodes; None when outside the grammar."""
    if not isinstance(selector, str):
        return None
    if selector == "$":
        return [((), document)]
    steps: list[tuple] = []
    match = DOMAIN_SELECTOR_FILTER.match(selector)
    if match:
        steps = [
            ("field", match["coll"]),
            ("filter", match["field"], match["op"], match["value"]),
        ]
        rest = match["rest"]
        tokens = rest[1:].split(".") if rest else []
    elif selector.startswith("$."):
        tokens = selector[2:].split(".")
    else:
        return None
    for token in tokens:
        seg = DOMAIN_SELECTOR_SEGMENT.match(token)
        if not seg:
            return None
        steps.append(("field", seg["key"]))
        if seg["all"]:
            steps.append(("all",))
    nodes: list[tuple[tuple, object]] = [((), document)]
    for step in steps:
        nxt: list[tuple[tuple, object]] = []
        for path, value in nodes:
            if step[0] == "field":
                if isinstance(value, dict) and step[1] in value:
                    nxt.append((path + (step[1],), value[step[1]]))
            elif isinstance(value, list):
                for index, item in enumerate(value):
                    if step[0] == "all":
                        nxt.append((path + (index,), item))
                    elif isinstance(item, dict):
                        actual = item.get(step[1])
                        hit = (
                            actual == step[3]
                            if step[2] == "=="
                            else isinstance(actual, (list, str)) and step[3] in actual
                        )
                        if hit:
                            nxt.append((path + (index,), item))
        nodes = nxt
    return nodes


def _rc034_source_docs(docs: dict[str, dict]) -> dict[str, dict]:
    catalog = _mapping(docs.get(PROFILES_PATH))
    out: dict[str, dict] = {}
    for name, entry in _mapping(catalog.get("source_classes")).items():
        artifact = _mapping(entry).get("canonical_artifact")
        if isinstance(artifact, str) and f"semantics/{artifact}" in docs:
            out[name] = docs[f"semantics/{artifact}"]
    return out


def _rc034_registered_projectable(docs: dict[str, dict]) -> set[str]:
    registry = _mapping(docs.get(DOMAIN_CANONICAL_SOURCES_PATH))
    return {
        str(s.get("path")).removeprefix("semantics/")
        for s in registry.get("sources") or []
        if isinstance(s, dict)
        and s.get("canonical") is True
        and s.get("projection_allowed") is True
    }


def _rc034_schemas(docs: dict[str, dict]) -> dict[str, list[tuple[str, dict]]]:
    manifest = _mapping(docs.get(DOMAIN_COMPILER_MANIFEST_PATH))
    out: dict[str, list[tuple[str, dict]]] = {}
    for name in _mapping(manifest.get("requires")).get("artifact_schemas") or []:
        doc = docs.get(f"semantics/{name}")
        if isinstance(doc, dict) and isinstance(doc.get("schema_id"), str):
            out.setdefault(doc["schema_id"], []).append((str(name), doc))
    return out


def _rc034_model(docs: dict[str, dict], report: Report) -> dict[str, dict]:
    path = DOMAIN_MODEL_PATH
    model = _mapping(docs.get(path))
    if not model:
        _rc034_fail(
            path, "document", None, "domain projection model is missing", report
        )
        return {}
    if model.get("profile_class") != "domain":
        _rc034_fail(
            path, "profile_class", model.get("profile_class"), "must be domain", report
        )
    if model.get("consumer_prefix") != DOMAIN_CONSUMER_PREFIX:
        _rc034_fail(
            path,
            "consumer_prefix",
            model.get("consumer_prefix"),
            f"must be {DOMAIN_CONSUMER_PREFIX}",
            report,
        )
    if tuple(model.get("common_invariant_closure") or ()) != DOMAIN_COMMON_CLOSURE:
        _rc034_fail(
            path,
            "common_invariant_closure",
            model.get("common_invariant_closure"),
            "must be the v1 common closure",
            report,
        )
    rules = [
        r.get("id") for r in model.get("validation_rules") or [] if isinstance(r, dict)
    ]
    if tuple(rules) != DOMAIN_MODEL_RULES:
        _rc034_fail(
            path,
            "validation_rules",
            rules,
            "must declare DOMAIN-001..DOMAIN-010 in order",
            report,
        )
    for key in (
        "domain_set_is_closed_for_v1",
        "domain_projection_creates_no_semantic_authority",
        "a_domain_profile_carries_its_complete_invariant_closure",
        "validation_of_a_domain_profile_is_not_its_admission",
    ):
        if _mapping(model.get("global_rules")).get(key) is not True:
            _rc034_fail(
                path,
                f"global_rules.{key}",
                _mapping(model.get("global_rules")).get(key),
                "must be true",
                report,
            )
    invariants = {
        i.get("id"): i
        for i in _mapping(docs.get(INVARIANTS_PATH)).get("invariants") or []
        if isinstance(i, dict)
    }
    records: dict[str, dict] = {}
    domains = model.get("domains") or []
    expected_ids = {f"l9.domain/{n}@1" for n in DOMAIN_NAMES}
    seen_ids = [d.get("id") for d in domains if isinstance(d, dict)]
    if sorted(map(str, seen_ids)) != sorted(expected_ids) or len(seen_ids) != len(
        domains
    ):
        _rc034_fail(
            path,
            "domains",
            seen_ids,
            "must declare exactly the eight v1 domains once each",
            report,
        )
    for index, record in enumerate(domains):
        if not isinstance(record, dict):
            continue
        rid = str(record.get("id"))
        name = rid.removeprefix("l9.domain/").removesuffix("@1")
        field = f"domains[{rid}]"
        if name not in DOMAIN_NAMES:
            continue
        if set(record) != DOMAIN_RECORD_FIELDS:
            _rc034_fail(
                path,
                field,
                sorted(record),
                "domain record fields must be exactly the v1 record shape",
                report,
            )
        if record.get("consumer") != DOMAIN_CONSUMER_PREFIX + name.replace("-", "_"):
            _rc034_fail(
                path,
                f"{field}.consumer",
                record.get("consumer"),
                "must name the semantic domain",
                report,
            )
        if record.get("projection_profile") != f"l9.projection/{name}@1":
            _rc034_fail(
                path,
                f"{field}.projection_profile",
                record.get("projection_profile"),
                "must be the domain profile",
                report,
            )
        if record.get("composition_profile") != f"l9.compose/{name}@1":
            _rc034_fail(
                path,
                f"{field}.composition_profile",
                record.get("composition_profile"),
                "must be the domain composition",
                report,
            )
        for text in ("owned_question", "irreducible_boundary", "negative_witness"):
            if not isinstance(record.get(text), str) or not record[text].strip():
                _rc034_fail(
                    path,
                    f"{field}.{text}",
                    record.get(text),
                    "must be a non-empty statement",
                    report,
                )
        for key in ("primary_anchors", "mandatory_closure"):
            values = record.get(key)
            if not isinstance(values, list) or (
                key == "primary_anchors" and not values
            ):
                _rc034_fail(
                    path,
                    f"{field}.{key}",
                    values,
                    "must be a list of declared invariants",
                    report,
                )
                continue
            for inv in values:
                if _mapping(invariants.get(inv)).get("scope") != "global":
                    _rc034_fail(
                        path,
                        f"{field}.{key}",
                        inv,
                        "must name a declared global invariant",
                        report,
                    )
        refs = record.get("cross_domain_references")
        if (
            not isinstance(refs, list)
            or rid in refs
            or any(r not in expected_ids for r in refs)
        ):
            _rc034_fail(
                path,
                f"{field}.cross_domain_references",
                refs,
                "must name other declared domains only",
                report,
            )
        if (
            set(record.get("forbidden_interpretations") or ())
            != DOMAIN_FORBIDDEN_INTERPRETATIONS[name]
        ):
            _rc034_fail(
                path,
                f"{field}.forbidden_interpretations",
                record.get("forbidden_interpretations"),
                "must be exactly the v1 interpretive prohibitions of this domain",
                report,
            )
        records[name] = record
    return records


def _rc034_profile_key(ref: object) -> tuple[str, str] | None:
    """(key in the _rc034_profiles map, domain name) for a domain profile reference.

    The version comes from the reference a binding declares, parsed with
    DOMAIN_PROFILE_ID, so a binding selecting a declared successor resolves to
    that successor's registered profile and an @1 binding to its v1 profile.
    Whether the key resolves is decided by the profiles actually registered,
    never by a version literal here. None when the reference is not a domain
    profile id at all.
    """
    parsed = DOMAIN_PROFILE_ID.fullmatch(ref) if isinstance(ref, str) else None
    if parsed is None:
        return None
    name, version = parsed["name"], int(parsed["version"])
    return (name if version == 1 else f"{name}@{version}"), name


def _rc034_profiles(
    docs: dict[str, dict], records: dict[str, dict], report: Report
) -> dict[str, dict]:
    path = PROFILES_PATH
    catalog = _mapping(docs.get(path))
    profiles = [
        p for p in catalog.get("projection_profiles") or [] if isinstance(p, dict)
    ]
    if "domain" not in _mapping(catalog.get("profile_classes")):
        _rc034_fail(
            path,
            "profile_classes.domain",
            None,
            "the domain profile class must be declared",
            report,
        )
    domain_profiles = [p for p in profiles if p.get("class") == "domain"]
    ids = [str(p.get("id")) for p in domain_profiles]
    expected = [f"l9.projection/{n}@1" for n in DOMAIN_NAMES] + [
        f"l9.projection/{n}@{v}"
        for n, versions in DOMAIN_SUCCESSORS.items()
        for v in versions
    ]
    if sorted(ids) != sorted(expected):
        _rc034_fail(
            path,
            "projection_profiles[class=domain]",
            ids,
            "DOMAIN-001 exactly the eight v1 domain profiles and their declared successors, once each",
            report,
        )
    consumers = [p.get("consumer") for p in profiles]
    sources = _rc034_source_docs(docs)
    projectable = _rc034_registered_projectable(docs)
    source_classes = _mapping(catalog.get("source_classes"))
    definitions = _mapping(
        _mapping(catalog.get("forbidden_constraints")).get("definitions")
    )
    contracts = {
        c.get("id"): c
        for c in _mapping(docs.get(CONTRACTS_PATH)).get("contracts") or []
        if isinstance(c, dict)
    }
    invariant_order = [
        i.get("id")
        for i in _mapping(docs.get(INVARIANTS_PATH)).get("invariants") or []
        if isinstance(i, dict)
    ]
    actors = {
        a.get("id")
        for a in _mapping(docs.get("semantics/actor_registry.yaml")).get("actors") or []
        if isinstance(a, dict) and isinstance(a.get("id"), str)
    }
    surfaces = {
        s.get("id")
        for s in _mapping(docs.get("semantics/surface_registry.yaml")).get("surfaces")
        or []
        if isinstance(s, dict) and isinstance(s.get("id"), str)
    }
    out: dict[str, dict] = {}
    for profile in domain_profiles:
        pid = str(profile.get("id"))
        parsed = DOMAIN_PROFILE_ID.fullmatch(pid)
        name = parsed["name"] if parsed else pid
        version = int(parsed["version"]) if parsed else 0
        field = f"projection_profiles[{pid}]"
        if name not in DOMAIN_NAMES or (
            version != 1 and version not in DOMAIN_SUCCESSORS.get(name, ())
        ):
            _rc034_fail(
                path,
                field,
                pid,
                "DOMAIN-001 is not a v1 domain profile or a declared successor",
                report,
            )
            continue
        out[name if version == 1 else f"{name}@{version}"] = profile
        record = records.get(name, {})
        expected_fields = DOMAIN_PROFILE_FIELDS
        if version != 1:
            expected_fields = DOMAIN_PROFILE_FIELDS | {"successor_of"}
            predecessor_id = f"l9.projection/{name}@{version - 1}"
            if profile.get("successor_of") != predecessor_id:
                _rc034_fail(
                    path,
                    f"{field}.successor_of",
                    profile.get("successor_of"),
                    "a domain successor names its exact predecessor version",
                    report,
                )
            predecessor, _count = _unique_entry(profiles, "id", predecessor_id)
            mine = profile.get("forbidden")
            theirs = (predecessor or {}).get("forbidden")
            if (
                not isinstance(mine, list)
                or not isinstance(theirs, list)
                or not all(isinstance(t, str) for t in mine)
                or sorted(map(str, mine)) != sorted(map(str, theirs))
                or len(mine) != len(set(map(str, mine)))
            ):
                _rc034_fail(
                    path,
                    f"{field}.forbidden",
                    mine,
                    "a domain successor keeps exactly its predecessor's forbidden list",
                    report,
                )
            # ADR-043 D6: a successor keeps its predecessor's source classes and every
            # selector; it may only add exact-id invariant selectors.
            theirs_sources = _mapping((predecessor or {}).get("sources"))
            mine_sources = _mapping(profile.get("sources"))
            narrowed = sorted(set(theirs_sources) ^ set(mine_sources))
            for source_class in sorted(set(theirs_sources) & set(mine_sources)):
                before = [
                    str(x)
                    for x in _list(
                        _mapping(theirs_sources[source_class]).get("selectors")
                    )
                ]
                after = [
                    str(x)
                    for x in _list(
                        _mapping(mine_sources[source_class]).get("selectors")
                    )
                ]
                added = [x for x in after if x not in before]
                if [x for x in after if x in before] != before or (
                    added
                    and (
                        source_class != "invariants"
                        or not all(
                            (m := ID_EQUALITY_SELECTOR.fullmatch(x)) is not None
                            and m["collection"] == "invariants"
                            for x in added
                        )
                    )
                ):
                    narrowed.append(source_class)
            if predecessor is None or narrowed:
                _rc034_fail(
                    path,
                    f"{field}.sources",
                    narrowed,
                    "a domain successor keeps its predecessor's source classes and selectors "
                    "and only adds exact-id invariant selectors (ADR-043 D6)",
                    report,
                )
        # DOMAIN-001 / DOMAIN-002
        if consumers.count(profile.get("consumer")) != 1 + len(
            DOMAIN_SUCCESSORS.get(name, ())
        ) or profile.get("consumer") != record.get("consumer"):
            _rc034_fail(
                path,
                f"{field}.consumer",
                profile.get("consumer"),
                "DOMAIN-001 must be the domain's unique semantic_domain consumer",
                report,
            )
        if set(profile) != expected_fields:
            _rc034_fail(
                path,
                f"{field}.fields",
                sorted(profile),
                "DOMAIN-002 a domain profile carries exactly the v1 fields (and successor_of for a successor)",
                report,
            )
        purpose = str(profile.get("purpose") or "").lower()
        words = set(re.findall(r"[a-z0-9-]+", purpose))
        named = sorted((actors | surfaces | {"skill", "skills"}) & words)
        if not purpose.strip() or named:
            _rc034_fail(
                path,
                f"{field}.purpose",
                named or purpose,
                "DOMAIN-002 must state the concern without naming a skill, host or actor",
                report,
            )
        if profile.get("payload_validation") != DOMAIN_PAYLOAD_VALIDATION:
            _rc034_fail(
                path,
                f"{field}.payload_validation",
                profile.get("payload_validation"),
                "must declare source-class dispatch",
                report,
            )
        selected: dict[str, list[tuple[tuple, object]]] = {}
        selected_contracts: list[str] = []
        selected_invariants: list[str] = []
        for source_class, spec in _mapping(profile.get("sources")).items():
            sfield = f"{field}.sources.{source_class}"
            artifact = _mapping(source_classes.get(source_class)).get(
                "canonical_artifact"
            )
            if (
                not isinstance(artifact, str)
                or artifact not in projectable
                or source_class not in sources
            ):
                _rc034_fail(
                    path,
                    sfield,
                    artifact,
                    "DOMAIN-003 must be a registered canonical projectable source class",
                    report,
                )
                continue
            document = sources[source_class]
            for selector in _mapping(spec).get("selectors") or []:
                nodes = _rc034_nodes(document, selector)
                if nodes is None or not nodes:
                    _rc034_fail(
                        path,
                        sfield,
                        selector,
                        "DOMAIN-004 selector must parse and resolve at this revision",
                        report,
                    )
                    continue
                idf = DOMAIN_ID_FILTER.match(str(selector))
                whole = DOMAIN_SECTION.match(str(selector)) or (
                    source_class == "vocabulary" and DOMAIN_TERM.match(str(selector))
                )
                if not (whole or idf) or (idf and len(nodes) != 1):
                    _rc034_fail(
                        path,
                        sfield,
                        selector,
                        "DOMAIN-005 must select a whole section, term, or exactly one record by id",
                        report,
                    )
                selected.setdefault(source_class, []).extend(nodes)
                if source_class == "invariants" and idf:
                    selected_invariants.append(idf["value"])
                if source_class == "contracts":
                    if idf:
                        selected_contracts.append(idf["value"])
                    elif selector == "$.contracts":
                        # An admitted v1 profile is checked against the catalog
                        # it was admitted with; a successor against the live one.
                        selected_contracts.extend(
                            c
                            for c in contracts
                            if version != 1 or c in DOMAIN_V1_CONTRACT_CATALOG
                        )
        # DOMAIN-006: exact computed invariant closure in ledger order
        wanted = (
            set(record.get("primary_anchors") or ())
            | set(DOMAIN_COMMON_CLOSURE)
            | set(record.get("mandatory_closure") or ())
        )
        for cid in selected_contracts:
            wanted |= set(_mapping(contracts.get(cid)).get("source_invariants") or ())
        ordered = [i for i in invariant_order if i in wanted]
        if selected_invariants != ordered:
            _rc034_fail(
                path,
                f"{field}.sources.invariants",
                sorted(set(selected_invariants) ^ set(ordered)) or "order",
                "DOMAIN-006 must select exactly primary anchors, common and mandatory closure and selected contracts' source invariants, in ledger order",
                report,
            )
        # DOMAIN-007
        forbidden = profile.get("forbidden")
        if not isinstance(forbidden, list) or not all(
            isinstance(t, str) for t in forbidden
        ):
            _rc034_fail(
                path,
                f"{field}.forbidden",
                forbidden,
                "DOMAIN-007 forbidden must be a list of category names",
                report,
            )
            forbidden = []
        for token in forbidden:
            definition = _mapping(definitions.get(token))
            if definition.get("criterion") not in DOMAIN_FORBIDDEN_CRITERIA:
                _rc034_fail(
                    path,
                    f"{field}.forbidden",
                    token,
                    "DOMAIN-007 every forbidden category needs a declared criterion",
                    report,
                )
                continue
            for exclusion in definition.get("excluded_selections") or []:
                ex_class = _mapping(exclusion).get("source_class")
                if ex_class not in selected:
                    continue
                excluded = (
                    _rc034_nodes(
                        sources.get(ex_class), _mapping(exclusion).get("selector")
                    )
                    or []
                )
                for ex_path, _ in excluded:
                    for sel_path, _ in selected[ex_class]:
                        short = min(len(ex_path), len(sel_path))
                        if ex_path[:short] == sel_path[:short]:
                            _rc034_fail(
                                path,
                                f"{field}.forbidden",
                                token,
                                f"DOMAIN-007 the profile selects what {token} excludes",
                                report,
                            )
                            break
                    else:
                        continue
                    break
        # DOMAIN-008
        if profile.get("output") != {
            "schema": f"l9.projection.domain.{name}/v{version}"
        }:
            _rc034_fail(
                path,
                f"{field}.output",
                profile.get("output"),
                "DOMAIN-008 output schema must be l9.projection.domain.<name>/v<version>",
                report,
            )
    return out


def _rc034_compositions(
    docs: dict[str, dict], profiles: dict[str, dict], report: Report
) -> None:
    path = COMPOSITION_PROFILES_PATH
    catalog = _mapping(docs.get(path))
    entries = [c for c in catalog.get("profiles") or [] if isinstance(c, dict)]
    schemas = _rc034_schemas(docs)
    members = [(name, 1) for name in DOMAIN_NAMES] + [
        (name, v) for name, versions in DOMAIN_SUCCESSORS.items() for v in versions
    ]
    for name, version in members:
        cid = f"l9.compose/{name}@{version}"
        key = name if version == 1 else f"{name}@{version}"
        matches = [c for c in entries if c.get("id") == cid]
        field = f"profiles[{cid}]"
        if len(matches) != 1:
            _rc034_fail(
                path,
                field,
                len(matches),
                "DOMAIN-008 each domain composition is declared exactly once",
                report,
            )
            continue
        entry = matches[0]
        if set(entry) != DOMAIN_COMPOSITION_FIELDS:
            _rc034_fail(
                path,
                f"{field}.fields",
                sorted(entry),
                "COMPOSE-005 a domain composition carries exactly the v1 fields and claims no canonicity",
                report,
            )
        if (
            entry.get("composes")
            != {"projection_profile": f"l9.projection/{name}@{version}"}
            or entry.get("merge_strategy") != NAMESPACE_STRATEGY
        ):
            _rc034_fail(
                path,
                f"{field}.merge_strategy",
                entry.get("merge_strategy"),
                "must namespace exactly its domain profile's sources",
                report,
            )
        if (
            entry.get("accepts") != ["projection_artifact"]
            or entry.get("conflict_result") != "invalid"
        ):
            _rc034_fail(
                path,
                f"{field}.conflict_result",
                entry.get("conflict_result"),
                "COMPOSE-003 conflicts fail closed",
                report,
            )
        if entry.get("payload_validation") != DOMAIN_PAYLOAD_VALIDATION:
            _rc034_fail(
                path,
                f"{field}.payload_validation",
                entry.get("payload_validation"),
                "must declare source-class dispatch",
                report,
            )
        if entry.get("output") != {
            "schema": f"l9.composed-projection.domain.{name}/v{version}"
        }:
            _rc034_fail(
                path,
                f"{field}.output",
                entry.get("output"),
                "DOMAIN-008 composition output schema must be l9.composed-projection.domain.<name>/v1",
                report,
            )
        profile = profiles.get(key)
        order = list(_mapping(profile.get("sources")).keys()) if profile else []
        for kind, schema_id, ref_key, ref in (
            (
                "projection_payload_schema",
                f"l9.projection.domain.{name}/v{version}",
                "projection_profile_ref",
                f"l9.projection/{name}@{version}",
            ),
            (
                "composition_payload_schema",
                f"l9.composed-projection.domain.{name}/v{version}",
                "composition_profile_ref",
                cid,
            ),
        ):
            found = schemas.get(schema_id, [])
            sfield = f"artifact_schemas[{schema_id}]"
            if len(found) != 1:
                _rc034_fail(
                    DOMAIN_COMPILER_MANIFEST_PATH,
                    sfield,
                    len(found),
                    "DOMAIN-008 exactly one registered schema declares this output",
                    report,
                )
                continue
            filename, doc = found[0]
            shapes = [
                s.get("source_class")
                for s in doc.get("source_shapes") or []
                if isinstance(s, dict)
            ]
            if (
                doc.get("schema") != "l9.source-class-payload-schema/v1"
                or doc.get("document_kind") != kind
                or _mapping(doc.get("governed_by")).get(ref_key) != ref
                or doc.get("payload_validation") != DOMAIN_PAYLOAD_VALIDATION
                or shapes != order
            ):
                _rc034_fail(
                    DOMAIN_COMPILER_MANIFEST_PATH,
                    sfield,
                    filename,
                    "DOMAIN-008 registered schema must govern this profile with one shape per source class in order",
                    report,
                )


def _rc034_predecessors(docs: dict[str, dict], report: Report) -> None:
    pinned = {pid for _, _, pid in DOMAIN_SUCCESSOR_PREDECESSOR_DIGESTS}
    for name, versions in DOMAIN_SUCCESSORS.items():
        for version in versions:
            for pid in (
                f"l9.projection/{name}@{version - 1}",
                f"l9.compose/{name}@{version - 1}",
            ):
                if pid not in pinned:
                    _rc034_fail(
                        VALIDATOR_PATH,
                        "DOMAIN_SUCCESSOR_PREDECESSOR_DIGESTS",
                        pid,
                        "DOMAIN-010 every admitted predecessor of a declared successor is pinned",
                        report,
                    )
    for (path, key, pid), expected in DOMAIN_SUCCESSOR_PREDECESSOR_DIGESTS.items():
        entry, count = _unique_entry(_mapping(docs.get(path)).get(key), "id", pid)
        try:
            observed = (
                _rc034_digest(entry) if count == 1 and entry is not None else None
            )
        except (TypeError, ValueError) as exc:
            observed = f"unhashable: {exc}"
        if observed != expected:
            _rc034_fail(
                path,
                f"{key}[{pid}]",
                observed if count == 1 else f"found {count}",
                "DOMAIN-010 an admitted predecessor of a declared successor changed in place "
                f"(expected digest {expected})",
                report,
            )
    profiles = [
        p
        for p in _mapping(docs.get(PROFILES_PATH)).get("projection_profiles") or []
        if isinstance(p, dict)
    ]
    if (
        _rc034_digest(
            [
                p
                for p in profiles
                if p.get("class") != "domain"
                and p.get("id") not in DOMAIN_010_LATER_PROFILES
            ]
        )
        != DOMAIN_PREDECESSOR_PROJECTION_DIGEST
    ):
        _rc034_fail(
            PROFILES_PATH,
            "projection_profiles[class!=domain]",
            "digest",
            "DOMAIN-010 an existing profile version was modified, removed or reordered",
            report,
        )
    domain_compositions = {f"l9.compose/{n}@1" for n in DOMAIN_NAMES} | {
        f"l9.compose/{n}@{v}"
        for n, versions in DOMAIN_SUCCESSORS.items()
        for v in versions
    }
    compositions = [
        c
        for c in _mapping(docs.get(COMPOSITION_PROFILES_PATH)).get("profiles") or []
        if isinstance(c, dict)
    ]
    if (
        _rc034_digest(
            [
                c
                for c in compositions
                if c.get("id") not in domain_compositions
                and c.get("id") not in DOMAIN_010_LATER_COMPOSITIONS
            ]
        )
        != DOMAIN_PREDECESSOR_COMPOSITION_DIGEST
    ):
        _rc034_fail(
            COMPOSITION_PROFILES_PATH,
            "profiles[non-domain]",
            "digest",
            "DOMAIN-010 an existing composition version was modified, removed or reordered",
            report,
        )


def _rc034_contracts(docs: dict[str, dict], report: Report) -> None:
    contracts = {
        c.get("id"): c
        for c in _mapping(docs.get(CONTRACTS_PATH)).get("contracts") or []
        if isinstance(c, dict)
    }
    rule = {
        DOMAIN_COMPATIBILITY_CONTRACT: "COMPOSE-001",
        DOMAIN_PROVENANCE_CONTRACT: "COMPOSE-004",
    }
    for cid, tokens in DOMAIN_CONTRACT_TOKENS.items():
        contract = _mapping(contracts.get(cid))
        for key, expected in tokens.items():
            observed = contract.get(key)
            observed = set(observed) if isinstance(observed, list) else observed
            if observed != expected:
                _rc034_fail(
                    CONTRACTS_PATH,
                    f"contracts[{cid}].{key}",
                    "drift",
                    f"{rule[cid]} must state exactly the v1 obligations",
                    report,
                )


def _rc034_bindings(
    docs: dict[str, dict],
    profiles: dict[str, dict],
    records: dict[str, dict],
    report: Report,
) -> dict[str, int]:
    path = DOMAIN_BINDINGS_PATH
    catalog = _mapping(docs.get(path))
    summary = {"bindings": 0, "activation_blocked": 0, "migration_blocked": 0}
    if not catalog:
        _rc034_fail(
            path, "document", None, "domain consumer binding catalog is missing", report
        )
        return summary
    rules = [
        r.get("id")
        for r in catalog.get("validation_rules") or []
        if isinstance(r, dict)
    ]
    if tuple(rules) != DOMAIN_BINDING_RULES:
        _rc034_fail(
            path,
            "validation_rules",
            rules,
            "must declare BINDING-001..004 and COMPOSE-001..005 in order",
            report,
        )
    composition = _mapping(catalog.get("composition"))
    if composition != {
        "compatibility_contract": DOMAIN_COMPATIBILITY_CONTRACT,
        "provenance_contract": DOMAIN_PROVENANCE_CONTRACT,
    }:
        _rc034_fail(
            path,
            "composition",
            composition,
            "COMPOSE-003 must name the two domain composition contracts",
            report,
        )
    global_rules = _mapping(catalog.get("global_rules"))
    for key in (
        "a_binding_grants_no_permission_or_action_authority",
        "a_binding_creates_no_semantics",
        "host_and_hosted_skill_identities_remain_distinct",
        "an_unresolved_consumer_coordinate_stays_explicit_and_blocks_activation",
        "a_binding_switches_no_existing_consumer_profile",
        "a_successor_binding_names_its_predecessor_version_of_the_same_consumer",
        "a_host_binding_without_a_successor_names_only_current_surfaces",
    ):
        if global_rules.get(key) is not True:
            _rc034_fail(
                path,
                f"global_rules.{key}",
                global_rules.get(key),
                "must be true",
                report,
            )
    kinds = _mapping(catalog.get("consumer_kinds"))
    activations = set(_mapping(catalog.get("activation_conditions")))
    blocks = set(_mapping(catalog.get("unresolved_blocks")))
    actors = {
        a.get("id")
        for a in _mapping(docs.get("semantics/actor_registry.yaml")).get("actors") or []
        if isinstance(a, dict) and isinstance(a.get("id"), str)
    }
    surfaces = {
        s.get("id")
        for s in _mapping(docs.get("semantics/surface_registry.yaml")).get("surfaces")
        or []
        if isinstance(s, dict) and isinstance(s.get("id"), str)
    }
    current_surfaces = {
        s.get("id")
        for s in _mapping(docs.get("semantics/surface_registry.yaml")).get("surfaces")
        or []
        if isinstance(s, dict)
        and isinstance(s.get("id"), str)
        and s.get("status") == "current"
    }
    repos = {
        r.get("id")
        for r in _mapping(docs.get("semantics/repository_registry.yaml")).get(
            "repositories"
        )
        or []
        if isinstance(r, dict)
    }
    sources = _rc034_source_docs(docs)
    bindings = [b for b in catalog.get("bindings") or [] if isinstance(b, dict)]
    ids = [b.get("id") for b in bindings]
    if sorted(map(str, ids)) != sorted(DOMAIN_BINDING_IDS) or len(ids) != len(set(ids)):
        _rc034_fail(
            path,
            "bindings",
            ids,
            "must declare exactly the seven v1 bindings and the claude-code@2, strategic-planner@2 and gar@2 successors once each",
            report,
        )
    by_id = {str(b.get("id")): b for b in bindings}
    succeeded = {
        str(b.get("successor_of"))
        for b in bindings
        if b.get("successor_of") is not None
    }
    for binding in bindings:
        bid = str(binding.get("id"))
        field = f"bindings[{bid}]"
        summary["bindings"] += 1
        # Versioning: an admitted binding is immutable, so a change is @N+1
        # naming exactly its @N predecessor of the same consumer; @1 has none.
        version = DOMAIN_BINDING_VERSION.match(bid)
        successor_of = binding.get("successor_of")
        if version is None:
            _rc034_fail(
                path,
                f"{field}.id",
                bid,
                "binding id must be l9.domain-consumer-binding/<name>@<N>",
                report,
            )
        elif version.group(2) == "1":
            if successor_of is not None:
                _rc034_fail(
                    path,
                    f"{field}.successor_of",
                    successor_of,
                    "a first binding version names no predecessor",
                    report,
                )
        else:
            expected = f"{version.group(1)}@{int(version.group(2)) - 1}"
            predecessor = _mapping(by_id.get(str(successor_of)))
            if (
                successor_of != expected
                or not predecessor
                or _mapping(predecessor.get("consumer")).get("kind")
                != _mapping(binding.get("consumer")).get("kind")
                or _mapping(predecessor.get("consumer")).get("identity")
                != _mapping(binding.get("consumer")).get("identity")
            ):
                _rc034_fail(
                    path,
                    f"{field}.successor_of",
                    successor_of,
                    f"a successor binding names its declared predecessor {expected} of the same consumer",
                    report,
                )
        requires = binding.get("requires") or []
        conditional = [
            c.get("profile")
            for c in binding.get("conditional") or []
            if isinstance(c, dict)
        ]
        # BINDING-001: the version is the one the binding declares, and it must be
        # a registered domain profile (v1 or a declared successor).
        for ref in list(requires) + conditional:
            resolved = _rc034_profile_key(ref)
            if resolved is None or resolved[0] not in profiles:
                _rc034_fail(
                    path,
                    f"{field}.profiles",
                    ref,
                    "BINDING-001 must resolve to exactly one domain profile",
                    report,
                )

        # BINDING-002 counts domains, not profile ids: two versions of one domain
        # (e.g. contracts-conformance@1 required, @2 conditional) are one domain twice.
        def domain_of(ref: object) -> str:
            resolved = _rc034_profile_key(ref)
            return resolved[1] if resolved is not None else str(ref)

        required_domains = [domain_of(r) for r in requires]
        conditional_domains = [domain_of(r) for r in conditional]
        if len(set(required_domains) | set(conditional_domains)) != len(
            required_domains
        ) + len(conditional_domains):
            _rc034_fail(
                path,
                f"{field}.conditional",
                sorted(set(required_domains) & set(conditional_domains)) or "duplicate",
                "BINDING-002 a domain is required or conditional, once",
                report,
            )
        for entry in binding.get("conditional") or []:
            if _mapping(entry).get("activation") not in activations:
                _rc034_fail(
                    path,
                    f"{field}.conditional",
                    entry,
                    "BINDING-002 must name a declared activation condition",
                    report,
                )
        # BINDING-003
        consumer = _mapping(binding.get("consumer"))
        kind = consumer.get("kind")
        unresolved = [u for u in binding.get("unresolved") or [] if isinstance(u, dict)]
        unresolved_coords = {u.get("coordinate") for u in unresolved}
        for u in unresolved:
            if (
                set(u) != {"coordinate", "reason", "blocks"}
                or u.get("blocks") not in blocks
                or not str(u.get("reason") or "").strip()
            ):
                _rc034_fail(
                    path,
                    f"{field}.unresolved",
                    u,
                    "COMPOSE-003 an unresolved coordinate states its reason and what it blocks",
                    report,
                )
        spec = _mapping(kinds.get(kind))
        if not spec:
            _rc034_fail(
                path,
                f"{field}.consumer",
                kind,
                "BINDING-003 consumer kind must be declared",
                report,
            )
        for required in spec.get("requires") or []:
            if required not in consumer:
                _rc034_fail(
                    path,
                    f"{field}.consumer",
                    required,
                    "BINDING-003 consumer lacks a field its kind requires",
                    report,
                )
        for forbidden in spec.get("forbids") or []:
            if forbidden in consumer:
                _rc034_fail(
                    path,
                    f"{field}.consumer",
                    forbidden,
                    "BINDING-003 host and skill identities must not be mixed",
                    report,
                )
        if kind == "host":
            actor = str(consumer.get("actor_ref") or "")
            if (
                not actor.startswith("l9.actor-registry/global@1#")
                or actor.split("#", 1)[1] not in actors
                or consumer.get("identity") != actor.split("#", 1)[-1]
            ):
                _rc034_fail(
                    path,
                    f"{field}.consumer.actor_ref",
                    actor,
                    "BINDING-003 a host names a canonical ActorIdentity, never a surface",
                    report,
                )
            refs = consumer.get("surface_refs") or []
            if not refs or any(
                not str(r).startswith("l9.surface-registry/global@1#")
                or str(r).split("#", 1)[1] not in surfaces
                for r in refs
            ):
                _rc034_fail(
                    path,
                    f"{field}.consumer.surface_refs",
                    refs,
                    "BINDING-003 a host names canonical SurfaceIdentities",
                    report,
                )
            elif bid not in succeeded and any(
                str(r).split("#", 1)[1] not in current_surfaces for r in refs
            ):
                _rc034_fail(
                    path,
                    f"{field}.consumer.surface_refs",
                    refs,
                    "BINDING-003 a host binding without a successor names only current SurfaceIdentities",
                    report,
                )
        if kind == "skill":
            if consumer.get("identity") in actors | surfaces:
                _rc034_fail(
                    path,
                    f"{field}.consumer.identity",
                    consumer.get("identity"),
                    "BINDING-003 a skill identity is not an actor or surface",
                    report,
                )
            repo = consumer.get("repository_ref")
            if repo == "unresolved":
                if "repository_ref" not in unresolved_coords:
                    _rc034_fail(
                        path,
                        f"{field}.consumer.repository_ref",
                        repo,
                        "COMPOSE-003 an unresolved repository must be declared unresolved",
                        report,
                    )
            elif (
                not str(repo).startswith("l9.repository-registry/global@1#")
                or str(repo).split("#", 1)[1] not in repos
            ):
                _rc034_fail(
                    path,
                    f"{field}.consumer.repository_ref",
                    repo,
                    "BINDING-003 must name a registered repository",
                    report,
                )
            entrypoint = consumer.get("entrypoint")
            if entrypoint == "unresolved":
                if "entrypoint" not in unresolved_coords:
                    _rc034_fail(
                        path,
                        f"{field}.consumer.entrypoint",
                        entrypoint,
                        "COMPOSE-003 an unresolved entrypoint must be declared unresolved",
                        report,
                    )
            elif set(_mapping(entrypoint)) != {
                "path",
                "skill_name",
                "skill_version",
            } or not all(
                isinstance(v, str) and v for v in _mapping(entrypoint).values()
            ):
                _rc034_fail(
                    path,
                    f"{field}.consumer.entrypoint",
                    entrypoint,
                    "BINDING-003 entrypoint is an exact path, skill name and version",
                    report,
                )
        # BINDING-004
        if binding.get("authority") != {
            "binding_grants_permissions": False,
            "action_authority": "externally_resolved",
        }:
            _rc034_fail(
                path,
                f"{field}.authority",
                binding.get("authority"),
                "BINDING-004 a binding grants no permission",
                report,
            )
        # COMPOSE-002: every bound domain's cross-domain references are bound too
        # Domain records are versionless (a successor shares its predecessor's
        # l9.domain/<name>@1 record, ADR-043), so cross-domain references are
        # checked by domain name; COMPOSE-001 reads each bound profile by its key.
        resolved_refs = [
            resolved
            for resolved in map(_rc034_profile_key, list(requires) + conditional)
            if resolved is not None
        ]
        bound = {key for key, _ in resolved_refs}
        bound_domains = {name for _, name in resolved_refs}
        for ref in requires:
            resolved = _rc034_profile_key(ref)
            if resolved is None:
                continue
            name = resolved[1]
            for other in (
                _mapping(records.get(name)).get("cross_domain_references") or []
            ):
                other_name = str(other).removeprefix("l9.domain/").removesuffix("@1")
                if other_name not in bound_domains:
                    _rc034_fail(
                        path,
                        f"{field}.requires",
                        ref,
                        f"COMPOSE-002 {other} is referenced but not bound",
                        report,
                    )
        # COMPOSE-001: identity-bearing records shared by bound domains are equivalent
        seen: dict[tuple, str] = {}
        for name in sorted(bound):
            profile = profiles.get(name)
            for source_class, spec in _mapping(
                _mapping(profile).get("sources")
            ).items():
                for selector in _mapping(spec).get("selectors") or []:
                    for node_path, value in (
                        _rc034_nodes(sources.get(source_class), selector) or []
                    ):
                        if isinstance(value, dict) and isinstance(value.get("id"), str):
                            key = (source_class, value["id"])
                            digest = _rc034_digest(value)
                            if digest.startswith(RC034_UNHASHABLE):
                                # Two unencodable records must never compare equal.
                                _rc034_fail(
                                    path,
                                    f"{field}.composition",
                                    digest,
                                    "COMPOSE-001 a shared identity-bearing record has no "
                                    "canonical-JSON digest",
                                    report,
                                )
                                continue
                            if seen.setdefault(key, digest) != digest:
                                _rc034_fail(
                                    path,
                                    f"{field}.composition",
                                    value["id"],
                                    "COMPOSE-001 shared identity-bearing records differ",
                                    report,
                                )
        if any(u.get("blocks") == "binding_activation" for u in unresolved):
            summary["activation_blocked"] += 1
        if any(u.get("blocks") == "consumer_migration" for u in unresolved):
            summary["migration_blocked"] += 1
    return summary


def _evaluate_rc034(docs: dict[str, dict], report: Report) -> dict[str, object]:
    records = _rc034_model(docs, report)
    profiles = _rc034_profiles(docs, records, report)
    _rc034_compositions(docs, profiles, report)
    _rc034_predecessors(docs, report)
    _rc034_contracts(docs, report)
    summary = _rc034_bindings(docs, profiles, records, report)
    composed = _mapping(
        _mapping(docs.get(PROFILES_PATH)).get("composed_projection_rules")
    )
    if composed.get("canonical") is not False:
        _rc034_fail(
            PROFILES_PATH,
            "composed_projection_rules.canonical",
            composed.get("canonical"),
            "COMPOSE-005 composed projections are noncanonical",
            report,
        )
    summary["digests"] = {
        name: _rc034_digest(profiles[name]) for name in sorted(profiles)
    }
    for name, digest in summary["digests"].items():
        if digest.startswith(RC034_UNHASHABLE):
            _rc034_fail(
                PROFILES_PATH,
                f"projection_profiles[{_mapping(profiles[name]).get('id')}]",
                digest,
                "DOMAIN-009 a domain profile must have a canonical-JSON digest",
                report,
            )
    return summary


def _rc034_negative_cases() -> list[tuple[str, str, str, object]]:
    """(label, ledger path, failing field prefix, mutation) for the v1 adversarial suite."""

    def profile(d: dict, name: str) -> dict:
        return next(
            p
            for p in d[PROFILES_PATH]["projection_profiles"]
            if p.get("id") == f"l9.projection/{name}@1"
        )

    def binding(d: dict, name: str) -> dict:
        return next(
            b
            for b in d[DOMAIN_BINDINGS_PATH]["bindings"]
            if b.get("id") == f"l9.domain-consumer-binding/{name}@1"
        )

    def binding_version(d: dict, name: str, version: int) -> dict:
        return next(
            b
            for b in d[DOMAIN_BINDINGS_PATH]["bindings"]
            if b.get("id") == f"l9.domain-consumer-binding/{name}@{version}"
        )

    def domain(d: dict, name: str) -> dict:
        return next(
            r
            for r in d[DOMAIN_MODEL_PATH]["domains"]
            if r.get("id") == f"l9.domain/{name}@1"
        )

    def selectors(d: dict, name: str, source: str) -> list:
        return profile(d, name)["sources"][source]["selectors"]

    def successor(d: dict) -> dict:
        return next(
            p
            for p in d[PROFILES_PATH]["projection_profiles"]
            if p.get("id") == "l9.projection/contracts-conformance@2"
        )

    P, B, M, C = PROFILES_PATH, DOMAIN_BINDINGS_PATH, DOMAIN_MODEL_PATH, CONTRACTS_PATH
    arch = "projection_profiles[l9.projection/architecture@1]"
    cc2 = "projection_profiles[l9.projection/contracts-conformance@2]"
    # D30/D31 target the current claude-code host binding: the highest registered
    # version in DOMAIN_BINDING_IDS, so registering a successor moves them with it.
    host_version = max(
        int(m[2])
        for m in map(DOMAIN_BINDING_VERSION.fullmatch, DOMAIN_BINDING_IDS)
        if m is not None and m[1] == "l9.domain-consumer-binding/claude-code"
    )
    host = f"bindings[l9.domain-consumer-binding/claude-code@{host_version}]"
    return [
        (
            "D01 duplicate domain profile id",
            P,
            "projection_profiles[class=domain]",
            lambda d: d[P]["projection_profiles"].append(
                copy.deepcopy(profile(d, "signals"))
            ),
        ),
        (
            "D02 unknown canonical source class",
            P,
            f"{arch}.sources.unregistered",
            lambda d: profile(d, "architecture")["sources"].update(
                unregistered={"selectors": ["$.x"]}
            ),
        ),
        (
            "D03 required selector returns no match",
            P,
            "projection_profiles[l9.projection/governance@1].sources.lifecycle",
            lambda d: selectors(d, "governance", "lifecycle").append(
                "$.no_such_section"
            ),
        ),
        (
            "D04 selects an id but drops its meaning",
            P,
            "projection_profiles[l9.projection/signals@1].sources.invariants",
            lambda d: selectors(d, "signals", "invariants").__setitem__(
                0, "$.invariants[*].id"
            ),
        ),
        (
            "D05 unauthorized new semantics in a domain profile",
            P,
            "projection_profiles[l9.projection/governance@1].fields",
            lambda d: profile(d, "governance").update(
                invariants=[{"id": "L9-NEW-001"}]
            ),
        ),
        (
            "D06 existing profile version mutated",
            P,
            "projection_profiles[class!=domain]",
            lambda d: d[P]["projection_profiles"][0].update(purpose="edited in place"),
        ),
        (
            "D07 assumed-admitted Signal term missing",
            P,
            "projection_profiles[l9.projection/signals@1].sources.vocabulary",
            lambda d: d["semantics/vocabulary.yaml"]["terms"].pop("signal"),
        ),
        (
            "D08 qualitative SV claim promotable to numeric",
            M,
            "domains[l9.domain/strategic-value@1].forbidden_interpretations",
            lambda d: domain(d, "strategic-value")["forbidden_interpretations"].remove(
                "qualitative_claim_as_numeric_measurement"
            ),
        ),
        (
            "D09 signal propagation treated as realized value",
            M,
            "domains[l9.domain/signals@1].forbidden_interpretations",
            lambda d: domain(d, "signals")["forbidden_interpretations"].remove(
                "signal_propagation_as_proof_of_value"
            ),
        ),
        (
            "D10 different revisions composed without compatibility",
            C,
            f"contracts[{DOMAIN_COMPATIBILITY_CONTRACT}].requires",
            lambda d: next(
                c for c in d[C]["contracts"] if c["id"] == DOMAIN_COMPATIBILITY_CONTRACT
            )["requires"].pop(1),
        ),
        (
            "D11 historical receipt reused as current",
            C,
            f"contracts[{DOMAIN_PROVENANCE_CONTRACT}].forbidden",
            lambda d: next(
                c for c in d[C]["contracts"] if c["id"] == DOMAIN_PROVENANCE_CONTRACT
            )["forbidden"].remove("presenting_a_stale_composition_as_current"),
        ),
        (
            "D12 ActorIdentity inferred from a Claude Code surface",
            B,
            "bindings[l9.domain-consumer-binding/claude-code@1].consumer.actor_ref",
            lambda d: binding(d, "claude-code")["consumer"].update(
                actor_ref="l9.actor-registry/global@1#claude-code-cli"
            ),
        ),
        (
            "D13 coding agent inherits undeclared host authority",
            B,
            "bindings[l9.domain-consumer-binding/coding-agent@1].authority",
            lambda d: binding(d, "coding-agent")["authority"].update(
                binding_grants_permissions=True
            ),
        ),
        (
            "D13b skill binding carries a host surface",
            B,
            "bindings[l9.domain-consumer-binding/coding-agent@1].consumer",
            lambda d: binding(d, "coding-agent")["consumer"].update(
                surface_refs=["l9.surface-registry/global@1#claude-code-cli"]
            ),
        ),
        (
            "D14 declared capability treated as invocable",
            P,
            "projection_profiles[l9.projection/capabilities-dependencies@1].sources.invariants",
            lambda d: selectors(d, "capabilities-dependencies", "invariants").remove(
                '$.invariants[?(@.id=="L9-CAPABILITY-001")]'
            ),
        ),
        (
            "D15 conformance PASS treated as admission",
            M,
            "domains[l9.domain/governance@1].forbidden_interpretations",
            lambda d: domain(d, "governance")["forbidden_interpretations"].remove(
                "validation_as_admission"
            ),
        ),
        (
            "D16 composition contract loses deterministic content identity",
            C,
            f"contracts[{DOMAIN_PROVENANCE_CONTRACT}].guarantees",
            lambda d: next(
                c for c in d[C]["contracts"] if c["id"] == DOMAIN_PROVENANCE_CONTRACT
            )["guarantees"].remove(
                "the_content_digest_excludes_nondeterministic_metadata"
            ),
        ),
        (
            "D17 unknown requirement silently omitted",
            B,
            "bindings[l9.domain-consumer-binding/strategic-planner@1].consumer.entrypoint",
            lambda d: binding(d, "strategic-planner").update(
                unresolved=[
                    u
                    for u in binding(d, "strategic-planner")["unresolved"]
                    if u["coordinate"] != "entrypoint"
                ]
            ),
        ),
        (
            "D18 composition claims canonicity",
            COMPOSITION_PROFILES_PATH,
            "profiles[l9.compose/signals@1].fields",
            lambda d: next(
                c
                for c in d[COMPOSITION_PROFILES_PATH]["profiles"]
                if c["id"] == "l9.compose/signals@1"
            ).update(canonical=True),
        ),
        (
            "D19 binding references a nonexistent profile version",
            B,
            "bindings[l9.domain-consumer-binding/gar@1].profiles",
            lambda d: binding(d, "gar")["requires"].__setitem__(
                0, "l9.projection/architecture@2"
            ),
        ),
        (
            "D20 consumer-specific selection in a domain profile",
            P,
            f"{arch}.consumer",
            lambda d: profile(d, "architecture").update(consumer="l9-global-architect"),
        ),
        (
            "D21 forbidden category without a criterion",
            P,
            "projection_profiles[l9.projection/signals@1].forbidden",
            lambda d: profile(d, "signals")["forbidden"].append(
                "signal_consumption_as_action_authority"
            ),
        ),
        (
            "D22 forbidden exclusion overlaps a selection",
            P,
            "projection_profiles[l9.projection/capabilities-dependencies@1].forbidden",
            lambda d: profile(d, "capabilities-dependencies")["forbidden"].append(
                "skill_command_or_routing_semantics"
            ),
        ),
        (
            "D23 domain both required and conditional",
            B,
            "bindings[l9.domain-consumer-binding/cursor@1].conditional",
            lambda d: binding(d, "cursor")["conditional"].append(
                {
                    "profile": "l9.projection/governance@1",
                    "activation": "explicit_task_requirement",
                }
            ),
        ),
        (
            "D24 cross-domain dependency left unbound",
            B,
            "bindings[l9.domain-consumer-binding/gar@1].requires",
            lambda d: binding(d, "gar").update(
                conditional=[
                    c
                    for c in binding(d, "gar")["conditional"]
                    if c["profile"] != "l9.projection/identity-attribution@1"
                ]
            ),
        ),
        (
            "D25 domain output schema unregistered",
            DOMAIN_COMPILER_MANIFEST_PATH,
            "artifact_schemas[l9.projection.domain.signals/v1]",
            lambda d: d[DOMAIN_COMPILER_MANIFEST_PATH]["requires"][
                "artifact_schemas"
            ].remove("domain_signals_projection.schema.yaml"),
        ),
        (
            "D26 domain profile names a skill",
            P,
            "projection_profiles[l9.projection/governance@1].purpose",
            lambda d: profile(d, "governance").update(
                purpose="Governance for the coding skill."
            ),
        ),
        (
            "D27 SVQ anchor dropped from Strategic Value",
            P,
            "projection_profiles[l9.projection/strategic-value@1].sources.invariants",
            lambda d: selectors(d, "strategic-value", "invariants").remove(
                '$.invariants[?(@.id=="L9-SVQ-001")]'
            ),
        ),
        (
            "D28 successor binding drops its predecessor",
            B,
            "bindings[l9.domain-consumer-binding/claude-code@2].successor_of",
            lambda d: binding_version(d, "claude-code", 2).pop("successor_of"),
        ),
        (
            "D29 successor binding names another consumer's binding",
            B,
            "bindings[l9.domain-consumer-binding/claude-code@2].successor_of",
            lambda d: binding_version(d, "claude-code", 2).update(
                successor_of="l9.domain-consumer-binding/cursor@1"
            ),
        ),
        (
            "D30 current host binding names a retired surface",
            B,
            f"{host}.consumer.surface_refs",
            lambda d: binding_version(d, "claude-code", host_version)["consumer"][
                "surface_refs"
            ].append("l9.surface-registry/global@1#claude-code-desktop"),
        ),
        (
            "D31 current host binding names a superseded surface",
            B,
            f"{host}.consumer.surface_refs",
            lambda d: binding_version(d, "claude-code", host_version)["consumer"][
                "surface_refs"
            ].append("l9.surface-registry/global@1#claude-code-mobile"),
        ),
        (
            "D32 first binding version claims a predecessor",
            B,
            "bindings[l9.domain-consumer-binding/cursor@1].successor_of",
            lambda d: binding(d, "cursor").update(
                successor_of="l9.domain-consumer-binding/cursor@0"
            ),
        ),
        # Domain successors (ADR-043, D6).
        (
            "D33 domain successor drops successor_of",
            P,
            f"{cc2}.fields",
            lambda d: successor(d).pop("successor_of"),
        ),
        (
            "D34 domain successor names the wrong predecessor",
            P,
            f"{cc2}.successor_of",
            lambda d: successor(d).update(successor_of="l9.projection/governance@1"),
        ),
        (
            "D35 domain successor drops an invariant its live catalog requires",
            P,
            f"{cc2}.sources.invariants",
            lambda d: successor(d)["sources"]["invariants"]["selectors"].remove(
                '$.invariants[?(@.id=="L9-AUDIT-001")]'
            ),
        ),
        (
            "D36 admitted predecessor amended in place with a later invariant",
            P,
            "projection_profiles[l9.projection/contracts-conformance@1].sources.invariants",
            lambda d: selectors(d, "contracts-conformance", "invariants").append(
                '$.invariants[?(@.id=="L9-AUDIT-001")]'
            ),
        ),
        (
            "D37 domain successor reuses the predecessor output schema",
            P,
            f"{cc2}.output",
            lambda d: successor(d).update(
                output={"schema": "l9.projection.domain.contracts-conformance/v1"}
            ),
        ),
        (
            "D38 undeclared domain successor version",
            P,
            "projection_profiles[class=domain]",
            lambda d: d[P]["projection_profiles"].append(
                dict(
                    copy.deepcopy(successor(d)),
                    id="l9.projection/contracts-conformance@3",
                    successor_of="l9.projection/contracts-conformance@2",
                )
            ),
        ),
        (
            "D40 domain successor empties its forbidden list",
            P,
            f"{cc2}.forbidden",
            lambda d: successor(d).update(forbidden={}),
        ),
        (
            "D41 domain successor drops a predecessor forbidden category",
            P,
            f"{cc2}.forbidden",
            lambda d: successor(d)["forbidden"].remove(
                "execution_publication_or_merge_authority_grant"
            ),
        ),
        (
            "D42 domain successor forbidden is not a list",
            P,
            f"{cc2}.forbidden",
            lambda d: successor(d).update(forbidden=1),
        ),
        (
            "D43 domain successor forbidden holds a mapping",
            P,
            f"{cc2}.forbidden",
            lambda d: successor(d)["forbidden"].append({"category": "x"}),
        ),
        (
            "D44 admitted predecessor profile changed in place",
            P,
            "projection_profiles[l9.projection/contracts-conformance@1]",
            lambda d: profile(d, "contracts-conformance").update(
                purpose="Expose the global contract catalog"
            ),
        ),
        (
            "D45 admitted predecessor composition changed in place",
            COMPOSITION_PROFILES_PATH,
            "profiles[l9.compose/contracts-conformance@1]",
            lambda d: next(
                c
                for c in d[COMPOSITION_PROFILES_PATH]["profiles"]
                if c.get("id") == "l9.compose/contracts-conformance@1"
            ).update(canonical=True),
        ),
        (
            "D46 domain successor narrows a predecessor selector",
            P,
            f"{cc2}.sources",
            lambda d: successor(d)["sources"]["contracts"].update(
                selectors=[
                    '$.contracts[?(@.id=="l9.contract/validation-and-correctness@1")]'
                ]
            ),
        ),
        (
            "D47 binding selects an undeclared domain successor version",
            B,
            "bindings[l9.domain-consumer-binding/gar@1].profiles",
            lambda d: binding(d, "gar")["requires"].__setitem__(
                binding(d, "gar")["requires"].index(
                    "l9.projection/contracts-conformance@1"
                ),
                "l9.projection/contracts-conformance@3",
            ),
        ),
        (
            "D48 binding selects a domain successor without its cross-domain references",
            B,
            "bindings[l9.domain-consumer-binding/gar@1].requires",
            lambda d: binding(d, "gar").update(
                requires=[
                    "l9.projection/contracts-conformance@2"
                    if r == "l9.projection/contracts-conformance@1"
                    else r
                    for r in binding(d, "gar")["requires"]
                    if r != "l9.projection/evidence-provenance@1"
                ]
            ),
        ),
        (
            "D49 binding requires a domain and conditionally selects its successor",
            B,
            "bindings[l9.domain-consumer-binding/manus@1].conditional",
            lambda d: (
                binding(d, "manus")
                .setdefault("conditional", [])
                .append(
                    {
                        "profile": "l9.projection/contracts-conformance@2",
                        "activation": "explicit_task_requirement",
                    }
                )
            ),
        ),
        (
            "D39 successor composition composes the predecessor",
            COMPOSITION_PROFILES_PATH,
            "profiles[l9.compose/contracts-conformance@2].merge_strategy",
            lambda d: next(
                c
                for c in d[COMPOSITION_PROFILES_PATH]["profiles"]
                if c.get("id") == "l9.compose/contracts-conformance@2"
            ).update(
                composes={"projection_profile": "l9.projection/contracts-conformance@1"}
            ),
        ),
    ]


def _check_rc034_negative_cases(docs: dict[str, dict], report: Report) -> int | None:
    cases = _rc034_negative_cases()
    unbuilt = 0
    for label, path, field, mutate in cases:
        candidate = copy.deepcopy(docs)
        try:
            mutate(candidate)
        except (KeyError, StopIteration, ValueError, IndexError) as exc:
            report.fail(
                "RC-034",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"mutation could not be applied: {exc!r}",
            )
            unbuilt += 1
            continue
        candidate_report = Report()
        _evaluate_rc034(candidate, candidate_report)
        prefix = f"FAIL RC-034 {path} {field}="
        if not any(f.startswith(prefix) for f in candidate_report.failures):
            report.fail(
                "RC-034",
                VALIDATOR_PATH,
                "negative_case",
                label,
                f"negative case did not fail closed at {path} {field}",
            )

    # Successor-selection witness: BINDING-001 and COMPOSE-002 take the version a
    # binding declares, so a binding that selects each declared successor in
    # place of its v1 profile (cross-domain references kept) is accepted, while
    # D47 and D48 above fail closed. Every unmutated @1 binding is the baseline.
    for name, versions in DOMAIN_SUCCESSORS.items():
        v1_ref = f"l9.projection/{name}@1"
        for version in versions:
            witness = copy.deepcopy(docs)
            selecting = [
                b
                for b in _mapping(witness.get(DOMAIN_BINDINGS_PATH)).get("bindings")
                or []
                if isinstance(b, dict) and v1_ref in (b.get("requires") or [])
            ]
            if not selecting:
                report.fail(
                    "RC-034",
                    VALIDATOR_PATH,
                    "successor_witness",
                    v1_ref,
                    "no binding requires the predecessor, so successor selection is unwitnessed",
                )
                continue
            for binding_doc in selecting:
                binding_doc["requires"] = [
                    f"l9.projection/{name}@{version}" if r == v1_ref else r
                    for r in binding_doc["requires"]
                ]
            witness_report = Report()
            _evaluate_rc034(witness, witness_report)
            bindings_prefix = f"FAIL RC-034 {DOMAIN_BINDINGS_PATH} "
            rejected = [
                f for f in witness_report.failures if f.startswith(bindings_prefix)
            ]
            if rejected:
                report.fail(
                    "RC-034",
                    VALIDATOR_PATH,
                    "successor_witness",
                    f"l9.projection/{name}@{version}",
                    f"a binding selecting a declared successor was rejected: {rejected[0]}",
                )

    # D16 determinism: re-keying every mapping leaves each domain profile digest unchanged.
    def rekey(value: object) -> object:
        if isinstance(value, dict):
            return {k: rekey(value[k]) for k in reversed(list(value))}
        if isinstance(value, list):
            return [rekey(v) for v in value]
        return value

    baseline = _evaluate_rc034(copy.deepcopy(docs), Report())["digests"]
    permuted = _evaluate_rc034(rekey(copy.deepcopy(docs)), Report())["digests"]
    expected_digests = len(DOMAIN_NAMES) + sum(map(len, DOMAIN_SUCCESSORS.values()))
    if baseline != permuted or len(baseline) != expected_digests:
        report.fail(
            "RC-034",
            VALIDATOR_PATH,
            "determinism",
            "digests",
            "DOMAIN-009 mapping order changed a domain profile digest",
        )
    if not any(f.startswith(f"FAIL RC-034 {VALIDATOR_PATH}") for f in report.failures):
        report.ok(
            "RC-034-NEG",
            f"{len(cases)} domain projection negative cases fail closed at their intended field, and mapping order "
            f"leaves all {expected_digests} domain profile digests unchanged",
        )
    # A fixture that could not be built never reached the evaluator: no count to report.
    return None if unbuilt else len(cases)


def check_rc034(docs: dict[str, dict], report: Report) -> int | None:
    """Validate the domain projection profiles and run the RC-034-NEG suite.

    Args:
        docs: Parsed canonical sources keyed by repository path.
        report: Receives RC-034 failures, then one RC-034 and one RC-034-NEG pass
            line when the baseline holds.

    Returns:
        The number of RC-034-NEG cases that reached the evaluator, or None when the
        baseline failed (the suite did not run) or a fixture could not be built.
    """
    before = len(report.failures)
    summary = _evaluate_rc034(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-034",
            f"8 domain projection profiles (class domain), {sum(map(len, DOMAIN_SUCCESSORS.values()))} declared domain "
            "successor(s), and their source-namespaced compositions exist once, each "
            "selecting whole records and sections from registered projectable ledgers with its exact computed invariant "
            "closure, criterion-backed forbidden categories that exclude nothing it selects, and one registered "
            f"source-class payload schema per output; {summary['bindings']} domain consumer bindings resolve to those "
            "profiles with distinct host and skill identities and no permission grant, every bound domain's "
            "cross-domain references bound, and shared records equivalent; "
            f"{summary['activation_blocked']} binding(s) blocked for activation and {summary['migration_blocked']} for "
            "migration by declared unresolved coordinates; both composition contracts state their v1 obligations; "
            "no pre-existing projection or composition profile changed",
        )
        return _check_rc034_negative_cases(docs, report)
    return None


# --------------------------------------------------------------------------
# RC-035 Fixture-IR and Conformance-IR structural contracts (R5-F1 candidate).
# Both schemas are profile-less IR schemas (ADR-027 shape): their const is an
# ir_catalog IR id, they are governed by defined contracts, and their
# enforcement names the registered solver of the stage that produces them.
# The suite in scripts/fixture_conformance_ir.py checks every
# document-decidable semantic rule against positive witnesses and one or more
# falsifying fixtures per rule under ops/fixtures/fixture-conformance-ir/.
RC035_SCHEMAS = {
    "semantics/fixture_ir.schema.yaml": (
        "l9.schema/fixture-ir@1",
        "l9.fixture-ir/v1",
        "fixture-derivation-validator/v1",
        "fixtures",
    ),
    # Successor with the invocation-context idempotency_key (Quantum-L9/.github#304);
    # same route, same producing solver.
    "semantics/fixture_ir_v2.schema.yaml": (
        "l9.schema/fixture-ir@2",
        "l9.fixture-ir/v2",
        "fixture-derivation-validator/v1",
        "fixtures",
    ),
    "semantics/conformance_ir.schema.yaml": (
        "l9.schema/conformance-ir@1",
        "l9.conformance-ir/v1",
        "reference-conformance/v1",
        "conformance",
    ),
    # Product-authored input consumed by stage 8; registered through the same
    # IR-schema route (its const is an ir_catalog id) and enforced by the
    # solver of the stage that consumes it.
    "semantics/harness_surface.schema.yaml": (
        "l9.schema/harness-surface@1",
        "l9.harness-surface/v1",
        "fixture-derivation-validator/v1",
        "fixtures",
    ),
    # Successor with data_files (Quantum-L9/.github#306, decision OWN-1 (b));
    # same route, same consuming solver. RC-041 proves it is v1 plus data_files.
    "semantics/harness_surface_v2.schema.yaml": (
        "l9.schema/harness-surface@2",
        "l9.harness-surface/v2",
        "fixture-derivation-validator/v1",
        "fixtures",
    ),
}
RC035_FIXTURES = "ops/fixtures/fixture-conformance-ir"
# sha256 of json.dumps(<pytest/v1 entry>, sort_keys=True, separators=(",", ":"))
# at the v3.36.0 admission commit, unchanged through v3.39.0. pytest/v1 is admitted and changes
# only by successor.
RC035_PYTEST_V1_DIGEST = (
    "cbff6899d43531e4ed4c2a0e094a01a6665c66cf6a9c7a475f5ba51d0bbb34d1"
)
RC035_PYTEST_V2_MAPS = {
    "fixture_case",
    "given",
    "given.steps.harness_control",
    "when.operation",
    "when.steps.sequence",
    "when.steps.parallel",
    "context",
    "expect",
    "expect.observations.interface_action",
    "expect.observations.harness_observation",
    "disposition.unresolved",
    "expect.observations.context",
    "expect.group.count_where",
    "expect.presence",
}
RC035_STAGE8_INPUTS = ("product_fixture_cases", "product_harness_surface")
RC035_REFUSALS = {
    "product_file_ref_unresolved",
    "product_file_ref_ambiguous",
    "product_file_path_escapes_repository",
    "product_file_digest_mismatch",
}


def _rc035_registration(docs: dict[str, dict], report: Report) -> None:
    manifest = _mapping(
        _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get("requires")
    )
    listed = _list(manifest.get("artifact_schemas"))
    ir_ids = {
        _mapping(e).get("id")
        for e in _list(_mapping(docs.get("semantics/ir_catalog.yaml")).get("irs"))
    }
    contracts = {
        _mapping(e).get("id")
        for e in _list(_mapping(docs.get("semantics/contracts.yaml")).get("contracts"))
    }
    solvers = {
        _mapping(e).get("id"): _mapping(e)
        for e in _list(
            _mapping(docs.get("semantics/solver_catalog.yaml")).get("solvers")
        )
    }
    for path, (artifact_id, ir_id, solver, stage) in RC035_SCHEMAS.items():
        schema = _mapping(docs.get(path))
        name = path.removeprefix("semantics/")
        if listed.count(name) != 1:
            report.fail(
                "RC-035", path, "artifact_schemas", name, "not listed exactly once"
            )
        if schema.get("schema") != "l9.schema-definition/v1":
            report.fail(
                "RC-035",
                path,
                "schema",
                schema.get("schema"),
                "not l9.schema-definition/v1",
            )
        if schema.get("artifact_id") != artifact_id:
            report.fail(
                "RC-035",
                path,
                "artifact_id",
                schema.get("artifact_id"),
                f"expected {artifact_id}",
            )
        const = _mapping(
            _mapping(_mapping(schema.get("properties")).get("schema"))
        ).get("const")
        if const != ir_id or ir_id not in ir_ids:
            report.fail(
                "RC-035",
                path,
                "properties.schema.const",
                const,
                f"expected ir_catalog id {ir_id}",
            )
        governed = _mapping(schema.get("governed_by"))
        refs = _list(governed.get("contracts"))
        if not refs or any(r not in contracts for r in refs):
            report.fail(
                "RC-035",
                path,
                "governed_by.contracts",
                refs,
                "missing or undefined contract",
            )
        if (
            "projection_profile_ref" in governed
            or "composition_profile_ref" in governed
        ):
            report.fail(
                "RC-035",
                path,
                "governed_by",
                governed,
                "an IR schema names no governing profile",
            )
        enforcement = str(
            _mapping(schema.get("enforcement")).get("semantic_rules") or ""
        )
        entry = solvers.get(solver)
        if (
            not enforcement.startswith(solver)
            or entry is None
            or entry.get("stage") != stage
        ):
            report.fail(
                "RC-035",
                path,
                "enforcement.semantic_rules",
                enforcement[:60],
                f"must name {solver} (stage {stage})",
            )


# RC-035 successor clause (scu-2026-12 lane F5, decisions F5-D1..D4, release
# v3.49.0 candidate). l9.port-obligation-ir/v1 is its own IR (D1), produced by
# l9.derivation/pattern-to-port-obligations@1 and registered with its two
# transitions (D2). Its schema joins the IR-schema route, but no compilation
# stage produces or consumes it yet, so its semantic-rule solver is an explicit
# UNKNOWN (D4). This clause proves registration and the phase-2 structural
# contract only. It never claims a stage consumes the IR: if a stage profile,
# vocabulary term or solver ever names it while enforcement is still UNKNOWN,
# the clause fails, because consumption must arrive with a qualified solver.
RC035_UNSOLVED_SCHEMAS = {
    "semantics/port_obligation_ir.schema.yaml": (
        "l9.schema/port-obligation-ir@1",
        "l9.port-obligation-ir/v1",
        "port_obligation_ir",
        "l9.derivation/pattern-to-port-obligations@1",
    ),
}
RC035_PORT_OBLIGATION_TRANSITIONS = (
    {
        "from": "l9.architecture-ir/v1",
        "to": "l9.port-obligation-ir/v1",
        "operations": ["derivation"],
        "requires_additional_inputs": True,
    },
    {
        "from": "l9.port-obligation-ir/v1",
        "to": "l9.port-ir/v1",
        "operations": ["projection", "synthesis"],
        "requires_additional_inputs": ["l9.architecture-ir/v1"],
    },
)
RC035_STAGE_LEDGERS = (
    "semantics/compilation_profiles.yaml",
    "semantics/solver_catalog.yaml",
    "semantics/vocabulary.yaml",
    PROFILES_PATH,
)


def _rc035_unsolved(docs: dict[str, dict], report: Report) -> None:
    def fail(path: str, field: str, value: object, message: str) -> None:
        report.fail("RC-035", path, field, value, message)

    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("artifact_schemas")
    )
    catalog = _mapping(docs.get("semantics/ir_catalog.yaml"))
    irs = [_mapping(e) for e in _list(catalog.get("irs"))]
    transitions = _list(catalog.get("allowed_transitions"))
    contracts = {
        _mapping(e).get("id")
        for e in _list(_mapping(docs.get(CONTRACTS_PATH)).get("contracts"))
    }
    derivations = {
        _mapping(e).get("id"): _mapping(e)
        for e in _list(
            _mapping(docs.get("semantics/derivation_profiles.yaml")).get("profiles")
        )
    }
    for path, (
        artifact_id,
        ir_id,
        semantic_class,
        producer,
    ) in RC035_UNSOLVED_SCHEMAS.items():
        schema = _mapping(docs.get(path))
        name = path.removeprefix("semantics/")
        if listed.count(name) != 1:
            fail(path, "artifact_schemas", name, "not listed exactly once")
        if (
            schema.get("schema") != "l9.schema-definition/v1"
            or schema.get("artifact_id") != artifact_id
        ):
            fail(
                path,
                "artifact_id",
                schema.get("artifact_id"),
                f"expected l9.schema-definition/v1 {artifact_id}",
            )
        props = _mapping(schema.get("properties"))
        if _mapping(props.get("schema")).get("const") != ir_id:
            fail(
                path,
                "properties.schema.const",
                _mapping(props.get("schema")).get("const"),
                f"expected {ir_id}",
            )
        records = [r for r in irs if r.get("id") == ir_id]
        if len(records) != 1 or records[0].get("semantic_class") != semantic_class:
            fail(
                "semantics/ir_catalog.yaml",
                "irs",
                ir_id,
                f"must be one record with semantic_class {semantic_class}",
            )
        profile = derivations.get(producer)
        if profile is None or semantic_class not in _list(profile.get("produces")):
            fail(
                "semantics/derivation_profiles.yaml",
                "produces",
                producer,
                f"must produce {semantic_class}",
            )
        else:
            operators = list(_list(profile.get("allowed_operators")))
            ref = _mapping(
                _mapping(_mapping(props.get("derivation")).get("properties")).get(
                    "profile_ref"
                )
            )
            if ref.get("const") != producer:
                fail(
                    path,
                    "properties.derivation.properties.profile_ref.const",
                    ref.get("const"),
                    f"expected {producer}",
                )
            for member in ("obligations", "unresolved"):
                enum = _mapping(
                    _mapping(
                        _mapping(_mapping(props.get(member)).get("items")).get(
                            "properties"
                        )
                    ).get("operator")
                ).get("enum")
                if enum != operators:
                    fail(
                        path,
                        f"properties.{member}.items.properties.operator.enum",
                        enum,
                        f"must equal {producer} allowed_operators {operators}",
                    )
        refs = _list(_mapping(schema.get("governed_by")).get("contracts"))
        if not refs or any(r not in contracts for r in refs):
            fail(path, "governed_by.contracts", refs, "missing or undefined contract")
        governed = _mapping(schema.get("governed_by"))
        if (
            "projection_profile_ref" in governed
            or "composition_profile_ref" in governed
        ):
            fail(
                path,
                "governed_by",
                sorted(governed),
                "an IR schema names no governing profile",
            )
        enforcement = str(
            _mapping(schema.get("enforcement")).get("semantic_rules") or ""
        )
        if not enforcement.startswith("UNKNOWN"):
            fail(
                path,
                "enforcement.semantic_rules",
                enforcement[:60],
                "no qualified stage solver exists; the solver must stay an explicit UNKNOWN (F5-D4)",
            )
        for ledger in RC035_STAGE_LEDGERS:
            text = json.dumps(docs.get(ledger), sort_keys=True)
            for token in (ir_id, semantic_class):
                if token in text:
                    fail(
                        ledger,
                        "consumption",
                        token,
                        "a stage names the IR while its solver is UNKNOWN; consumption needs a qualified solver",
                    )
    for expected in RC035_PORT_OBLIGATION_TRANSITIONS:
        if transitions.count(expected) != 1:
            fail(
                "semantics/ir_catalog.yaml",
                "allowed_transitions",
                f"{expected['from']}->{expected['to']}",
                "transition must appear exactly once",
            )
    kept = {
        "from": "l9.architecture-ir/v1",
        "to": "l9.port-ir/v1",
    }
    if (
        sum(1 for t in transitions if {k: _mapping(t).get(k) for k in kept} == kept)
        != 1
    ):
        fail(
            "semantics/ir_catalog.yaml",
            "allowed_transitions",
            "l9.architecture-ir/v1->l9.port-ir/v1",
            "the existing architecture -> port edge must stay exactly once",
        )


RC035_PORT_OBLIGATION_WITNESS = {
    "schema": "l9.port-obligation-ir/v1",
    "subject": {"product_ref": "l9.product/witness@1"},
    "derivation": {"profile_ref": "l9.derivation/pattern-to-port-obligations@1"},
    "selection": {"selected_pattern_refs": ["l9.pattern/witness@1"]},
    "obligations": [
        {
            "obligation_id": "o1",
            "pattern_ref": "l9.pattern/witness@1",
            "operator": "structural_requirement",
            "source_field": "structure",
            "item": "witness",
        }
    ],
    "unresolved": [],
    "provenance": {
        "authority_revision": "0" * 40,
        "pattern_catalog_digest": "sha256:" + "0" * 64,
        "derivation_profile_digest": "sha256:" + "0" * 64,
    },
}


def _rc035_unsolved_structure(
    fci: object, docs: dict[str, dict], report: Report
) -> int:
    """Phase-2 structural witnesses for each unsolved IR schema; semantic rules are not evaluated."""
    path = "semantics/port_obligation_ir.schema.yaml"
    schema = _mapping(docs.get(path))
    found = fci.schema_violations(RC035_PORT_OBLIGATION_WITNESS, schema)
    if found:
        report.fail(
            "RC-035", path, "positive witness", found[0], "structural witness rejected"
        )
    negatives = []
    case = copy.deepcopy(RC035_PORT_OBLIGATION_WITNESS)
    del case["selection"]
    negatives.append(("selection absent", case))
    case = copy.deepcopy(RC035_PORT_OBLIGATION_WITNESS)
    case["obligations"][0]["operator"] = "provider_choice"
    negatives.append(("operator outside the derivation profile", case))
    case = copy.deepcopy(RC035_PORT_OBLIGATION_WITNESS)
    case["schema"] = "l9.port-ir/v1"
    negatives.append(("Port IR const", case))
    case = copy.deepcopy(RC035_PORT_OBLIGATION_WITNESS)
    del case["obligations"][0]["source_field"]
    negatives.append(("obligation without source field", case))
    case = copy.deepcopy(RC035_PORT_OBLIGATION_WITNESS)
    del case["unresolved"]
    negatives.append(("unresolved list absent", case))
    for label, doc in negatives:
        if not fci.schema_violations(doc, schema):
            report.fail(
                "RC-035", path, "structural negative", label, "mutation was accepted"
            )
    return len(negatives)


def _canonical_digest(value: object) -> str:
    return hashlib.sha256(
        json.dumps(value, sort_keys=True, separators=(",", ":")).encode("utf-8")
    ).hexdigest()


def _rc035_successor_surfaces(docs: dict[str, dict], report: Report) -> None:
    """pytest/v1 unchanged, pytest/v2 registered, topology fields optional, stage 8 input."""
    path = "semantics/binding_catalog.yaml"
    bindings = [_mapping(b) for b in _list(_mapping(docs.get(path)).get("bindings"))]
    v1 = [b for b in bindings if b.get("id") == "pytest/v1"]
    v2 = [b for b in bindings if b.get("id") == "pytest/v2"]
    if len(v1) != 1 or _canonical_digest(v1[0]) != RC035_PYTEST_V1_DIGEST:
        report.fail(
            "RC-035",
            path,
            "pytest/v1",
            len(v1),
            "admitted pytest/v1 changed in place or not unique",
        )
    if len(v2) != 1:
        report.fail(
            "RC-035",
            path,
            "pytest/v2",
            len(v2),
            "pytest/v2 not registered exactly once",
        )
    else:
        entry = v2[0]
        missing = RC035_PYTEST_V2_MAPS - set(_mapping(entry.get("maps")))
        if (
            entry.get("successor_of") != "pytest/v1"
            or entry.get("source_ir") != "fixture_ir"
            or missing
        ):
            report.fail(
                "RC-035",
                path,
                "pytest/v2",
                sorted(missing),
                "pytest/v2 must succeed pytest/v1 over fixture_ir and map every fixture-IR form",
            )
    topo_path = "semantics/product_topology.schema.yaml"
    conformance = _mapping(
        _mapping(_mapping(docs.get(topo_path)).get("properties")).get("conformance")
    )
    fields = _mapping(conformance.get("fields"))
    if _list(conformance.get("required")) != ["profile_refs"]:
        report.fail(
            "RC-035",
            topo_path,
            "properties.conformance.required",
            conformance.get("required"),
            "new conformance fields must stay optional",
        )
    case_refs = _mapping(fields.get("fixture_case_refs"))
    items = _mapping(case_refs.get("items"))
    harness_ref = _mapping(fields.get("harness_surface_ref"))
    if (
        case_refs.get("type") != "array"
        or sorted(_list(items.get("required"))) != ["digest", "ref"]
        or harness_ref.get("type") != "object"
        or sorted(_list(harness_ref.get("required"))) != ["digest", "ref"]
    ):
        report.fail(
            "RC-035",
            topo_path,
            "properties.conformance.fields",
            sorted(fields),
            "fixture_case_refs [{ref, digest}] and harness_surface_ref {ref, digest} must be declared",
        )
    resolution = _mapping(_mapping(docs.get(topo_path)).get("product_file_resolution"))
    if set(_mapping(resolution.get("refusals"))) != RC035_REFUSALS:
        report.fail(
            "RC-035",
            topo_path,
            "product_file_resolution.refusals",
            sorted(_mapping(resolution.get("refusals"))),
            f"typed refusals must be exactly {sorted(RC035_REFUSALS)}",
        )
    manifest_path = "semantics/product_manifest.schema.yaml"
    manifest = _mapping(docs.get(manifest_path))
    excluded = _list(
        _mapping(manifest.get("closure_digest_definition")).get("excluded")
    )
    m_props = _mapping(manifest.get("properties"))
    if (
        sorted(excluded)
        != ["closure_digest", "conformance.compilation", "manifest_digest"]
        or _mapping(m_props.get("closure_digest")).get("type") != "semantic_digest"
        or "closure_digest" in _list(manifest.get("required"))
    ):
        report.fail(
            "RC-035",
            manifest_path,
            "closure_digest_definition",
            sorted(excluded),
            "closure_digest must be an optional semantic_digest excluding exactly manifest_digest, closure_digest and conformance.compilation",
        )
    profiles = _list(_mapping(docs.get(COMPILATION_PROFILES_PATH)).get("profiles"))
    build = [
        _mapping(p)
        for p in profiles
        if _mapping(p).get("id") == "l9.compilation/product-build@1"
    ]
    stage = (
        [
            _mapping(st)
            for st in _list(build[0].get("stages"))
            if _mapping(st).get("id") == "fixtures"
        ]
        if build
        else []
    )
    if not stage or any(
        name not in _list(stage[0].get("consumes")) for name in RC035_STAGE8_INPUTS
    ):
        report.fail(
            "RC-035",
            COMPILATION_PROFILES_PATH,
            "product-build@1.fixtures.consumes",
            "-",
            f"stage 8 must consume {', '.join(RC035_STAGE8_INPUTS)}",
        )


def _rc035_negative_cases(docs: dict[str, dict]) -> list[tuple[str, str, object]]:
    """(label, dotted path inside the fixture-IR schema or a ledger, replacement)."""
    f = "semantics/fixture_ir.schema.yaml"
    return [
        ("const_not_an_ir_id", f"{f}#properties.schema.const", "l9.fixture-ir/v9"),
        ("artifact_id_drift", f"{f}#artifact_id", "l9.schema/fixture-ir@2"),
        ("undefined_contract", f"{f}#governed_by.contracts", ["l9.contract/missing@1"]),
        ("empty_contracts", f"{f}#governed_by.contracts", []),
        (
            "profile_governed",
            f"{f}#governed_by.projection_profile_ref",
            "l9.projection/x@1",
        ),
        (
            "wrong_solver",
            f"{f}#enforcement.semantic_rules",
            "reference-conformance/v1 (stage conformance)",
        ),
        (
            "unlisted_schema",
            "semantics/generic_compiler_manifest.yaml#requires.artifact_schemas",
            ["implementation_ir.schema.yaml"],
        ),
    ] + _rc035_successor_negative_cases(docs)


def _rc035_successor_negative_cases(
    docs: dict[str, dict],
) -> list[tuple[str, str, object]]:
    bindings = _list(
        _mapping(docs.get("semantics/binding_catalog.yaml")).get("bindings")
    )
    ids = [_mapping(b).get("id") for b in bindings]
    v1 = ids.index("pytest/v1") if "pytest/v1" in ids else 0
    v2 = ids.index("pytest/v2") if "pytest/v2" in ids else 0
    profiles = _list(_mapping(docs.get(COMPILATION_PROFILES_PATH)).get("profiles"))
    build = next(
        (
            i
            for i, p in enumerate(profiles)
            if _mapping(p).get("id") == "l9.compilation/product-build@1"
        ),
        0,
    )
    stages = _list(_mapping(profiles[build] if profiles else {}).get("stages"))
    fixtures = next(
        (i for i, st in enumerate(stages) if _mapping(st).get("id") == "fixtures"), 0
    )
    b = "semantics/binding_catalog.yaml#bindings"
    t = "semantics/product_topology.schema.yaml#properties.conformance"
    return [
        ("pytest_v1_edited_in_place", f"{b}.{v1}.maps.when.steps", "x"),
        ("pytest_v2_without_successor_of", f"{b}.{v2}.successor_of", "pytest/v0"),
        (
            "pytest_v2_missing_harness_map",
            f"{b}.{v2}.maps",
            {"fixture_case": "pytest_test_function"},
        ),
        (
            "topology_new_field_required",
            f"{t}.required",
            ["profile_refs", "fixture_case_refs"],
        ),
        ("topology_harness_field_dropped", f"{t}.fields.harness_surface_ref", None),
        (
            "topology_harness_field_back_to_a_plain_ref",
            f"{t}.fields.harness_surface_ref",
            "semantic_ref",
        ),
        (
            "topology_refusal_code_dropped",
            "semantics/product_topology.schema.yaml#product_file_resolution.refusals",
            {"product_file_ref_unresolved": "x"},
        ),
        (
            "stage_8_drops_product_fixture_cases",
            f"{COMPILATION_PROFILES_PATH}#profiles.{build}.stages.{fixtures}.consumes",
            ["semantic_law_ir", "law_provenance", "product_harness_surface"],
        ),
        (
            "stage_8_drops_product_harness_surface",
            f"{COMPILATION_PROFILES_PATH}#profiles.{build}.stages.{fixtures}.consumes",
            ["semantic_law_ir", "law_provenance", "product_fixture_cases"],
        ),
        (
            "closure_digest_covers_compilation",
            "semantics/product_manifest.schema.yaml#closure_digest_definition.excluded",
            ["manifest_digest", "closure_digest"],
        ),
        (
            "closure_digest_made_required",
            "semantics/product_manifest.schema.yaml#required",
            ["schema", "closure_digest"],
        ),
        (
            "harness_surface_const_not_an_ir_id",
            "semantics/harness_surface.schema.yaml#properties.schema.const",
            "l9.harness-surface/v9",
        ),
        (
            "harness_surface_unlisted",
            "semantics/generic_compiler_manifest.yaml#requires.artifact_schemas",
            ["fixture_ir.schema.yaml", "conformance_ir.schema.yaml"],
        ),
        (
            "port_obligation_solver_claimed",
            "semantics/port_obligation_ir.schema.yaml#enforcement.semantic_rules",
            "reference-conformance/v1 (stage conformance)",
        ),
        (
            "port_obligation_const_is_port_ir",
            "semantics/port_obligation_ir.schema.yaml#properties.schema.const",
            "l9.port-ir/v1",
        ),
        (
            "port_obligation_operator_widened",
            "semantics/port_obligation_ir.schema.yaml#properties.obligations.items.properties.operator.enum",
            [
                "structural_requirement",
                "capability_requirement",
                "forbidden_surface",
                "provider_choice",
            ],
        ),
        (
            "port_obligation_transitions_dropped",
            "semantics/ir_catalog.yaml#allowed_transitions",
            [],
        ),
        (
            "port_obligation_consumed_by_stage",
            "semantics/solver_catalog.yaml#claimed_consumer",
            "l9.port-obligation-ir/v1",
        ),
    ]


def _check_rc035_negative_cases(docs: dict[str, dict], report: Report) -> None:
    rejected = 0
    cases = _rc035_negative_cases(docs)
    for label, target, value in cases:
        path, dotted = target.split("#")
        mutated = copy.deepcopy(docs)
        node = mutated[path]
        *parents, last = dotted.split(".")
        for key in parents:
            node = (
                node[int(key)] if isinstance(node, list) else node.setdefault(key, {})
            )
        if isinstance(node, list):
            node[int(last)] = value
        else:
            node[last] = value
        probe = Report()
        _rc035_registration(mutated, probe)
        _rc035_successor_surfaces(mutated, probe)
        _rc035_unsolved(mutated, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-035",
                "scripts/validate-semantics.py",
                "negative_case",
                label,
                "mutation was accepted",
            )
    if rejected == len(cases):
        report.ok(
            "RC-035-NEG",
            f"{rejected} registration and successor-surface mutations (IR and harness-surface schemas, pytest/v1 pin, pytest/v2, optional topology fields and typed refusals, manifest closure digest, stage-8 inputs) fail closed",
        )


def check_rc035(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _rc035_registration(docs, report)
    _rc035_successor_surfaces(docs, report)
    _rc035_unsolved(docs, report)
    if len(report.failures) != before:
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import fixture_conformance_ir as fci
    finally:
        sys.path.pop(0)
    try:
        passes, failures = fci.run_suite(root / RC035_FIXTURES, root / "semantics")
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        report.fail(
            "RC-035",
            RC035_FIXTURES,
            "suite",
            type(exc).__name__,
            f"suite could not run: {exc}",
        )
        return
    for line in failures:
        report.fail("RC-035", RC035_FIXTURES, "suite", line[:80], line)
    structural = _rc035_unsolved_structure(fci, docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-035",
            "l9.schema/port-obligation-ir@1 (successor clause, F5-D1..D4) is a registered profile-less schema whose "
            "const is the ir_catalog id produced by l9.derivation/pattern-to-port-obligations@1, with both declared "
            "transitions, operators equal to the profile's allowed_operators, a structural witness that validates "
            f"and {structural} structural mutations rejected; its semantic-rule solver is an explicit UNKNOWN and no "
            "stage profile, solver or vocabulary term claims to consume it",
        )
    if not failures:
        negatives = sum(1 for line in passes if line.startswith("negative "))
        report.ok(
            "RC-035",
            "l9.schema/fixture-ir@1 and @2, l9.schema/conformance-ir@1, l9.schema/harness-surface@1 and @2 are registered "
            "profile-less schemas whose const is an ir_catalog id, governed by defined contracts and enforced by the "
            "registered solver of the stage that produces or consumes them; every positive witness validates and "
            f"{negatives} falsifying fixtures are each rejected under the semantic rule they name, every "
            "document-decidable, evaluated and cross-document rule is falsified at least once, and the rule lists "
            "match the schemas; pytest/v1 is unchanged by digest and pytest/v2 succeeds it with every fixture-IR "
            "form mapped; product-topology conformance fixture_case_refs and harness_surface_ref {ref, digest} are "
            "optional with typed product-file refusals; the manifest closure digest is defined; stage 8 consumes "
            "product_fixture_cases and product_harness_surface",
        )
        _check_rc035_negative_cases(docs, report)


# RC-036 Datastore capability semantics and provider bindings (v3.41.0,
# ADR-038). technology_capabilities.yaml#capability_definitions defines every
# datastore capability token a covered technology asserts; binding_rules
# .provider_compatibility_tiers decides RequiredCapabilities ⊆
# ProviderCapabilities in two tiers (semantically_compatible needs admitted
# definitions and admitted vendor-cited facts; runtime_qualified also needs a
# passing live receipt); class provider bindings in binding_catalog.yaml carry
# vendor-cited facts whose runtime qualification is a separate, unexecuted
# obligation. The unknown-capability result is one term in both ledgers.
RC036_TECH = "semantics/technology_capabilities.yaml"
RC036_BIND = "semantics/binding_catalog.yaml"
RC036_FIXTURES = "ops/fixtures/datastore-capability-compatibility"
RC036_ORDER = [
    "incompatible",
    "incompatible_until_resolved",
    "semantically_compatible",
    "runtime_qualified",
]
RC036_RULES = {f"D2-EVAL-{n:02d}" for n in range(1, 11)}
RC036_ENTRY = ("scope", "guarantee", "not_implied", "failure_signal", "runtime_probe")
RC036_STATUS = {"provided", "not_provided", "unknown"}
RC036_BASIS = {"vendor_statement", "inference_from_vendor_statements", "none"}
RC036_FORBIDDEN_TEXT = ("://", "password", "secret=", "apikey", "api_key")
RC036_RECEIPT_COORDINATES = {
    "provider_binding_id",
    "provider_binding_digest_sha256",
    "token",
    "probe_id",
    "deployment_profile",
    "provider_server_version",
    "verdict",
    "executed_at",
    "executor_identity",
}
RC036_TIER_FLAGS = (
    "runtime_qualification_is_not_an_admission_precondition",
    "admitted_definition_does_not_imply_runtime_qualification",
    "provider_name_never_implies_a_token",
)


def _rc036_static(docs: dict[str, dict], report: Report) -> None:
    tech = _mapping(docs.get(RC036_TECH))
    bind = _mapping(docs.get(RC036_BIND))
    block = _mapping(tech.get("capability_definitions"))
    tokens = _mapping(block.get("tokens"))
    if not tokens:
        report.fail(
            "RC-036",
            RC036_TECH,
            "capability_definitions.tokens",
            None,
            "no capability definitions",
        )
        return
    probes: dict[str, str] = {}
    for token, entry in tokens.items():
        entry = _mapping(entry)
        for key in RC036_ENTRY:
            if not entry.get(key):
                report.fail(
                    "RC-036",
                    RC036_TECH,
                    f"capability_definitions.tokens.{token}.{key}",
                    None,
                    "required definition field missing or empty",
                )
        probe = _mapping(entry.get("runtime_probe"))
        probe_id = probe.get("probe_id")
        if not (
            isinstance(probe_id, str) and probe_id.startswith("l9.probe/datastore/")
        ) or not probe.get("description"):
            report.fail(
                "RC-036",
                RC036_TECH,
                f"capability_definitions.tokens.{token}.runtime_probe",
                probe_id,
                "probe needs an l9.probe/datastore/ id and a description",
            )
        elif probe_id in probes.values():
            report.fail(
                "RC-036",
                RC036_TECH,
                f"capability_definitions.tokens.{token}.runtime_probe.probe_id",
                probe_id,
                "probe id shared by two tokens",
            )
        else:
            probes[token] = probe_id
        text = json.dumps(entry).lower()
        for needle in RC036_FORBIDDEN_TEXT:
            if needle in text:
                report.fail(
                    "RC-036",
                    RC036_TECH,
                    f"capability_definitions.tokens.{token}",
                    needle,
                    "definition carries connection or credential material",
                )
    aliases = _mapping(block.get("aliases"))
    for alias, target in aliases.items():
        if target not in tokens or alias in tokens:
            report.fail(
                "RC-036",
                RC036_TECH,
                f"capability_definitions.aliases.{alias}",
                target,
                "alias must name a defined token and must not itself be a token",
            )

    def resolves(token: object) -> bool:
        return token in tokens or aliases.get(token) in tokens

    registered = {
        _mapping(t).get("id"): _mapping(t) for t in _list(tech.get("technologies"))
    }
    covered = _list(_mapping(block.get("coverage")).get("technologies"))
    if not covered:
        report.fail(
            "RC-036",
            RC036_TECH,
            "capability_definitions.coverage.technologies",
            None,
            "coverage list empty",
        )
    for tid in covered:
        if tid not in registered:
            report.fail(
                "RC-036",
                RC036_TECH,
                "capability_definitions.coverage.technologies",
                tid,
                "covered technology is not registered",
            )
            continue
        for token in _list(registered[tid].get("provides")):
            if not resolves(token):
                report.fail(
                    "RC-036",
                    RC036_TECH,
                    f"technologies[{tid}].provides",
                    token,
                    "asserted token has no definition or alias",
                )
    profiles = set(_list(block.get("deployment_profiles")))
    receipt_family = _mapping(block.get("runtime_receipt")).get("family")
    families = {
        _mapping(r).get("family_id")
        for r in _mapping(
            _mapping(docs.get("semantics/receipt_catalog.yaml")).get("receipts")
        ).values()
    }
    if receipt_family not in families:
        report.fail(
            "RC-036",
            RC036_TECH,
            "capability_definitions.runtime_receipt.family",
            receipt_family,
            "runtime receipt family not in receipt_catalog.yaml",
        )
    bound = set(
        _list(
            _mapping(block.get("runtime_receipt")).get("additional_bound_coordinates")
        )
    )
    if not RC036_RECEIPT_COORDINATES <= bound:
        report.fail(
            "RC-036",
            RC036_TECH,
            "capability_definitions.runtime_receipt.additional_bound_coordinates",
            sorted(RC036_RECEIPT_COORDINATES - bound),
            "runtime receipt must bind binding id and digest, token, probe, deployment, server version, verdict, time and executor",
        )
    rules = _mapping(tech.get("binding_rules"))
    tiers = _mapping(rules.get("provider_compatibility_tiers"))
    if tiers.get("order") != RC036_ORDER:
        report.fail(
            "RC-036",
            RC036_TECH,
            "binding_rules.provider_compatibility_tiers.order",
            tiers.get("order"),
            "tier order changed",
        )
    ids = [_mapping(r).get("id") for r in _list(tiers.get("token_rules"))]
    if len(ids) != len(set(ids)) or set(ids) != RC036_RULES:
        report.fail(
            "RC-036",
            RC036_TECH,
            "binding_rules.provider_compatibility_tiers.token_rules",
            sorted(map(str, ids)),
            "token rules must be exactly D2-EVAL-01..10",
        )
    if set(_list(tiers.get("rule_order"))) != RC036_RULES - {"D2-EVAL-09"}:
        report.fail(
            "RC-036",
            RC036_TECH,
            "binding_rules.provider_compatibility_tiers.rule_order",
            tiers.get("rule_order"),
            "rule order must place every result rule once",
        )
    if tiers.get("empty_required_capabilities") != "incompatible_until_resolved":
        report.fail(
            "RC-036",
            RC036_TECH,
            "binding_rules.provider_compatibility_tiers.empty_required_capabilities",
            tiers.get("empty_required_capabilities"),
            "an empty requirement set is not vacuously compatible",
        )
    contract = next(
        (
            c
            for c in _list(
                _mapping(docs.get("semantics/contracts.yaml")).get("contracts")
            )
            if _mapping(c).get("id") == "l9.contract/technology-binding@1"
        ),
        {},
    )
    outcomes = set(_mapping(_mapping(contract).get("outcomes")))
    mapping = _mapping(tiers.get("technology_binding_outcomes"))
    if set(mapping) != set(RC036_ORDER) or not set(mapping.values()) <= outcomes:
        report.fail(
            "RC-036",
            RC036_TECH,
            "binding_rules.provider_compatibility_tiers.technology_binding_outcomes",
            mapping,
            "every tier must map to a technology-binding@1 outcome",
        )
    for flag in RC036_TIER_FLAGS:
        if tiers.get(flag) is not True:
            report.fail(
                "RC-036",
                RC036_TECH,
                f"binding_rules.provider_compatibility_tiers.{flag}",
                tiers.get(flag),
                "must be true",
            )
    unknown_tech = _mapping(rules.get("unknown_capability")).get("result")
    unknown_bind = _mapping(bind.get("compatibility")).get("unknown_capability")
    if unknown_tech != unknown_bind or unknown_tech != "incompatible_until_resolved":
        report.fail(
            "RC-036",
            RC036_BIND,
            "compatibility.unknown_capability",
            unknown_bind,
            f"must equal technology_capabilities.yaml binding_rules.unknown_capability.result ({unknown_tech!r}) and be incompatible_until_resolved",
        )
    providers = [
        _mapping(b)
        for b in _list(bind.get("bindings"))
        if _mapping(b).get("class") == "provider"
    ]
    if not providers:
        report.fail(
            "RC-036",
            RC036_BIND,
            "bindings[class=provider]",
            0,
            "no provider binding registered",
        )
    for b in providers:
        bid = b.get("id")
        where = f"bindings[{bid}]"
        technology = _mapping(b.get("provider")).get("technology")
        if _mapping(registered.get(technology)).get("class") != "datastore":
            report.fail(
                "RC-036",
                RC036_BIND,
                f"{where}.provider.technology",
                technology,
                "provider technology must be a registered datastore",
            )
        if not _mapping(b.get("fact_source")).get("documentation"):
            report.fail(
                "RC-036",
                RC036_BIND,
                f"{where}.fact_source",
                None,
                "vendor documentation source missing",
            )
        rng = _mapping(b.get("server_version_range"))
        try:
            low = tuple(int(x) for x in str(rng.get("min_inclusive")).split("."))
            high = tuple(int(x) for x in str(rng.get("max_exclusive")).split("."))
            ordered = low < high
        except ValueError:
            ordered = False
        if not ordered:
            report.fail(
                "RC-036",
                RC036_BIND,
                f"{where}.server_version_range",
                rng,
                "server version range must be min_inclusive < max_exclusive",
            )
        facts = _mapping(b.get("facts"))
        for token in _list(_mapping(registered.get(technology)).get("provides")):
            if aliases.get(token, token) not in facts:
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    f"{where}.facts",
                    token,
                    "token the technology asserts has no fact (record unknown instead)",
                )
        for token, fact in facts.items():
            fact = _mapping(fact)
            at = f"{where}.facts.{token}"
            if token not in tokens:
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    at,
                    token,
                    "fact must name a defined token, not an alias or an undefined token",
                )
                continue
            status, basis = fact.get("status"), fact.get("fact_basis")
            if status not in RC036_STATUS or basis not in RC036_BASIS:
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    at,
                    (status, basis),
                    "status or fact_basis outside the closed domain",
                )
            if status in ("provided", "not_provided"):
                if basis == "none":
                    report.fail(
                        "RC-036",
                        RC036_BIND,
                        f"{at}.fact_basis",
                        basis,
                        "a decided fact needs a vendor basis",
                    )
                cites = _list(fact.get("citations"))
                if not cites or any(
                    not str(_mapping(c).get("url", "")).startswith("https://")
                    or not _mapping(c).get("quote")
                    for c in cites
                ):
                    report.fail(
                        "RC-036",
                        RC036_BIND,
                        f"{at}.citations",
                        len(cites),
                        "a decided fact cites vendor documentation with an https url and a verbatim quote",
                    )
            if basis == "inference_from_vendor_statements" and not fact.get(
                "inference"
            ):
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    f"{at}.inference",
                    None,
                    "an inferred fact states its inference",
                )
            if not set(_list(fact.get("requires_deployment"))) <= profiles:
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    f"{at}.requires_deployment",
                    fact.get("requires_deployment"),
                    "deployment profile not declared",
                )
            obligation = _mapping(fact.get("runtime_qualification_obligation"))
            if (
                obligation.get("probe_id") != probes.get(token)
                or obligation.get("status") != "not_executed"
            ):
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    f"{at}.runtime_qualification_obligation",
                    obligation.get("status"),
                    "obligation must name the token's probe and stay not_executed; the ledger never records runtime qualification",
                )
            if "receipt" in fact or "verdict" in fact:
                report.fail(
                    "RC-036",
                    RC036_BIND,
                    at,
                    "receipt",
                    "a fact never carries a live receipt",
                )


def _rc036_negative_cases() -> list[tuple[str, object]]:
    T, B = RC036_TECH, RC036_BIND

    def tok(d: dict, name: str) -> dict:
        return d[T]["capability_definitions"]["tokens"][name]

    def tiers(d: dict) -> dict:
        return d[T]["binding_rules"]["provider_compatibility_tiers"]

    def mongo(d: dict) -> dict:
        return next(
            b
            for b in d[B]["bindings"]
            if b.get("id") == "l9.binding/provider/mongodb@1"
        )

    def fact(d: dict, name: str) -> dict:
        return mongo(d)["facts"][name]

    def tech(d: dict, tid: str) -> dict:
        return next(t for t in d[T]["technologies"] if t.get("id") == tid)

    return [
        (
            "definition_without_guarantee",
            lambda d: tok(d, "transactions").pop("guarantee"),
        ),
        (
            "probe_with_connection_string",
            lambda d: tok(d, "transactions")["runtime_probe"].__setitem__(
                "description", "connect to mongodb://u:p@h"
            ),
        ),
        (
            "probe_id_shared",
            lambda d: tok(d, "json_storage")["runtime_probe"].__setitem__(
                "probe_id", "l9.probe/datastore/transactions@1"
            ),
        ),
        (
            "alias_to_undefined_token",
            lambda d: d[T]["capability_definitions"]["aliases"].__setitem__(
                "unique_indexes", "unique_thing"
            ),
        ),
        (
            "covered_technology_token_undefined",
            lambda d: tech(d, "postgresql")["provides"].append("graph_search"),
        ),
        (
            "coverage_list_emptied",
            lambda d: d[T]["capability_definitions"]["coverage"].__setitem__(
                "technologies", []
            ),
        ),
        (
            "receipt_server_version_unbound",
            lambda d: d[T]["capability_definitions"]["runtime_receipt"][
                "additional_bound_coordinates"
            ].remove("provider_server_version"),
        ),
        (
            "receipt_family_unregistered",
            lambda d: d[T]["capability_definitions"]["runtime_receipt"].__setitem__(
                "family", "l9.receipt/datastore@1"
            ),
        ),
        ("tier_order_changed", lambda d: tiers(d)["order"].reverse()),
        ("tier_rule_dropped", lambda d: tiers(d)["token_rules"].pop()),
        (
            "tier_outcome_unmapped",
            lambda d: tiers(d)["technology_binding_outcomes"].__setitem__(
                "semantically_compatible", "qualified"
            ),
        ),
        (
            "runtime_qualification_made_admission_precondition",
            lambda d: tiers(d).__setitem__(
                "runtime_qualification_is_not_an_admission_precondition", False
            ),
        ),
        (
            "empty_requirements_vacuously_compatible",
            lambda d: tiers(d).__setitem__(
                "empty_required_capabilities", "semantically_compatible"
            ),
        ),
        (
            "unknown_capability_term_diverges",
            lambda d: d[B]["compatibility"].__setitem__(
                "unknown_capability", "unsupported_until_resolved"
            ),
        ),
        (
            "provider_technology_unregistered",
            lambda d: mongo(d)["provider"].__setitem__("technology", "couchdb"),
        ),
        (
            "server_version_range_inverted",
            lambda d: mongo(d)["server_version_range"].__setitem__(
                "min_inclusive", "9.2"
            ),
        ),
        (
            "asserted_token_without_fact",
            lambda d: mongo(d)["facts"].pop("document_storage"),
        ),
        (
            "fact_names_alias",
            lambda d: mongo(d)["facts"].__setitem__(
                "unique_indexes", mongo(d)["facts"].pop("unique_key")
            ),
        ),
        (
            "provided_fact_uncited",
            lambda d: fact(d, "transactions").__setitem__("citations", []),
        ),
        (
            "provided_fact_without_basis",
            lambda d: fact(d, "transactions").__setitem__("fact_basis", "none"),
        ),
        (
            "inference_unlabelled",
            lambda d: fact(d, "snapshot_isolation").pop("inference"),
        ),
        (
            "unknown_promoted_without_citation",
            lambda d: fact(d, "server_authoritative_time_in_query_filters").__setitem__(
                "status", "provided"
            ),
        ),
        (
            "undeclared_deployment_profile",
            lambda d: fact(d, "transactions")["requires_deployment"].append(
                "serverless"
            ),
        ),
        (
            "runtime_qualification_claimed",
            lambda d: fact(d, "transactions")[
                "runtime_qualification_obligation"
            ].__setitem__("status", "passed"),
        ),
        (
            "obligation_probe_mismatch",
            lambda d: fact(d, "transactions")[
                "runtime_qualification_obligation"
            ].__setitem__("probe_id", "l9.probe/datastore/unique-key@1"),
        ),
        (
            "fact_carries_receipt",
            lambda d: fact(d, "unique_key").__setitem__("receipt", {"verdict": "pass"}),
        ),
    ]


def check_rc036(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _rc036_static(docs, report)
    if len(report.failures) != before:
        return
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import datastore_capability_compatibility as dcc
    finally:
        sys.path.pop(0)
    try:
        passes, failures, falsified = dcc.run_suite(root)
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        report.fail(
            "RC-036",
            RC036_FIXTURES,
            "suite",
            type(exc).__name__,
            f"suite could not run: {exc}",
        )
        return
    for line in failures:
        report.fail("RC-036", RC036_FIXTURES, "suite", line[:80], line)
    missing = sorted(RC036_RULES - falsified)
    if missing:
        report.fail(
            "RC-036",
            RC036_FIXTURES,
            "falsifies",
            missing,
            "every token rule needs at least one fixture",
        )
    negatives = sum(1 for line in passes if line.startswith("negative "))
    positives = len(passes) - negatives
    if failures or missing or not negatives or not positives:
        return
    tokens = _mapping(
        _mapping(docs[RC036_TECH].get("capability_definitions")).get("tokens")
    )
    report.ok(
        "RC-036",
        f"{len(tokens)} datastore capability tokens are defined (scope, guarantee, not_implied, failure signal, "
        "runtime probe) and every token a covered technology asserts resolves directly or by alias; the two-tier "
        "provider compatibility rule maps onto technology-binding@1 outcomes; the unknown-capability result is "
        "incompatible_until_resolved in both ledgers; every class provider binding fact names a defined token, "
        "cites vendor documentation when decided, labels inference, and carries an unexecuted runtime obligation; "
        f"{positives} positive and {negatives} negative compatibility fixtures hold and every token rule is falsified",
    )
    rejected = 0
    cases = _rc036_negative_cases()
    for label, mutate in cases:
        mutated = copy.deepcopy(docs)
        mutate(mutated)
        probe = Report()
        _rc036_static(mutated, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-036",
                "scripts/validate-semantics.py",
                "negative_case",
                label,
                "mutation was accepted",
            )
    # Evaluator mutant: receipt qualification without the server-version check
    # must be caught by the fixtures (n21, n22).
    _, mutant_failures, _ = dcc.run_suite(root, check_server_version=False)
    if not mutant_failures:
        report.fail(
            "RC-036",
            RC036_FIXTURES,
            "evaluator_mutant",
            "check_server_version=False",
            "a version-blind receipt check was accepted by every fixture",
        )
    elif rejected == len(cases):
        report.ok(
            "RC-036-NEG",
            f"{rejected} datastore capability, tier, reconciliation and provider-binding mutations fail closed, "
            f"and the version-blind evaluator mutant is rejected by {len(mutant_failures)} fixtures",
        )


# RC-053 (ADR-056): the provider inputs and pattern role refs of a ProductTopology.
# product_topology.schema.yaml is revised in place, additively, under its unchanged
# artifact id (the v3.21.0, v3.29.0 and v3.40.0 precedent): no property type moves, no
# prior field, requirement or resolution rule of an entry shape is dropped, and no new
# field is required. provider_input_resolution decides nothing itself: it names the
# admitted token definitions, provider bindings and tier evaluation (RC-036).
# pattern_role_resolution names obligations by the l9.port-obligation-ir/v1 fields. The
# reference checker scripts/topology_provider_inputs.py reports exactly the declared
# codes, and its fixtures falsify each of them. TOPOLOGY_REVISIONS pins both the content
# before the revision and what the revision adds.
RC053_TOPOLOGY = "semantics/product_topology.schema.yaml"
RC053_FIXTURES = "ops/fixtures/topology-provider-inputs"
RC053_BINDING_FIELDS = {
    "product_bindings": "binding_requirement_list",
    "protocol_bindings": "binding_requirement_list",
    "provider_bindings": "binding_requirement_list",
}
# entry shape -> (required, prior fields, prior resolution rule count, new fields)
RC053_SHAPES = {
    "port_binding_list": (
        ["port_ref", "contract_refs"],
        {"port_ref", "contract_refs", "capability_ref", "implementation_ref"},
        [
            "port_ref_is_explicit_unique_across_inbound_outbound_and_extension_and_not_forbidden",
            "contract_refs_are_non_empty_and_resolve_through_the_product_declared_contract_authority",
            "capability_ref_when_present_names_a_declared_capability",
        ],
        {
            "required_capabilities": "capability_token_list",
            "optional_capabilities": "capability_token_list",
            "pattern_role_refs": "pattern_obligation_coordinate_list",
        },
    ),
    "adapter_requirement_list": (
        ["adapter_ref"],
        {
            "adapter_ref",
            "port_ref",
            "realizes_port",
            "capability_ref",
            "contract_refs",
            "provider",
            "provider_ref",
            "transport",
            "implementation_ref",
        },
        [
            "adapter_ref_is_explicit_unique_across_all_adapter_groups_and_not_forbidden",
            "every_declared_port_link_names_a_resolved_port_and_at_least_one_is_declared",
            "capability_ref_contract_refs_and_provider_coordinates_when_present_resolve_through_their_owners",
            "declared_transport_stays_unresolved_until_a_transport_binding_authority_is_admitted",
        ],
        {"pattern_role_refs": "pattern_obligation_coordinate_list"},
    ),
}
RC053_PROVIDER_FIELDS = {
    "adapter_ref",
    "provider_binding_ref",
    "deployment_profile",
    "server_version",
    "technology_ref",
}
# The ledgers the refusals read: tokens and deployment profiles, binding classes and
# provider names, pattern items.
RC053_LEDGERS = {"technology_capabilities", "binding_catalog", "architecture_patterns"}
RC053_COORDINATE = ["pattern_ref", "source_field", "item"]
RC053_SOURCE_FIELDS = {
    "structure.nodes": "structural_requirement",
    "guarantees": "capability_requirement",
    "architecture_obligations": "capability_requirement",
}


# What each in-place additive revision of the schema adds (mapping members by name, list
# items by value) and the prior text of what it rewords. Undone newest first, they must
# leave exactly the content of TOPOLOGY_PREDECESSOR, so a retyped prior field, a new
# requirement or a changed prior rule fails. "digest" pins what the revision itself adds.
# A later in-place revision appends its own entry; without one, RC-053 fails.
TOPOLOGY_PREDECESSOR = (
    "0dd59467ce6a22d6eb18b9be5386bc34b2ade305a24a94d5da088016b0175a82"
)
TOPOLOGY_REVISIONS: tuple[dict[str, Any], ...] = (
    {
        "release": "v3.66.0",
        "digest": "0b635ea11075b7509bff3ac6a8123ada74f9d224136739c35ba01e6a52ffd61f",
        "reworded": {
            "entry_shapes.purpose": (
                "Item shapes of the port and adapter entry lists named under properties.ports and "
                "properties.adapters. Fields not listed here are descriptive; they are permitted and "
                "can never make a port or adapter resolve."
            )
        },
        "added": {
            "": ["provider_input_resolution", "pattern_role_resolution"],
            "semantic_rules": [
                "provider_binding_entries_follow_entry_shapes_and_provider_input_resolution",
                "pattern_role_refs_place_a_selected_pattern_obligation_on_a_port_or_adapter_and_never_prove_it_satisfied",
                "absent_provider_inputs_and_pattern_role_refs_change_no_existing_topology_obligation_digest_or_outcome",
            ],
            "entry_shapes": [
                "binding_requirement_list",
                "capability_token_list",
                "pattern_obligation_coordinate_list",
                "server_version_line",
            ],
            "entry_shapes.port_binding_list.fields": [
                "required_capabilities",
                "optional_capabilities",
                "pattern_role_refs",
            ],
            "entry_shapes.port_binding_list.resolution": [
                "required_and_optional_capabilities_when_present_follow_provider_input_resolution",
                "pattern_role_refs_when_present_follow_pattern_role_resolution",
            ],
            "entry_shapes.adapter_requirement_list.fields": ["pattern_role_refs"],
            "entry_shapes.adapter_requirement_list.resolution": [
                "pattern_role_refs_when_present_follow_pattern_role_resolution"
            ],
        },
    },
)
# Mutations that only the two content pins reject; every other one has its own check.
RC053_PINNED_CASES = {
    "prior port field retyped",
    "prior adapter field retyped",
    "optional sections made required",
    "unknown input read as compatible",
    "version line shape removed",
}


def _topology_without_revisions(schema: dict) -> tuple[dict, dict[str, str]]:
    """*schema* with every declared revision undone, and the digest of what each one added."""
    base = copy.deepcopy(schema)
    added: dict[str, str] = {}
    for revision in reversed(TOPOLOGY_REVISIONS):
        content: dict[str, object] = {}
        for path, prior in revision["reworded"].items():
            parent, _, name = path.rpartition(".")
            holder = _rc040_dotted(base, parent)
            if isinstance(holder, dict):
                content[path] = holder.get(name)
                holder[name] = prior
        for path, members in revision["added"].items():
            holder = _rc040_dotted(base, path) if path else base
            taken: list[object] = []
            for member in members:
                if isinstance(holder, dict):
                    taken.append([member, holder.pop(member, None)])
                elif isinstance(holder, list) and member in holder:
                    holder.remove(member)
                    taken.append(member)
            content[f"{path}[]"] = taken
        added[revision["release"]] = _rc034_digest(content)
    return base, added


def _rc053_pin_problems(schema: dict) -> list[tuple[str, object, str]]:
    base, added = _topology_without_revisions(schema)
    out: list[tuple[str, object, str]] = []
    if _rc034_digest(base) != TOPOLOGY_PREDECESSOR:
        out.append(
            (
                "content before the declared revisions",
                _rc034_digest(base),
                "a change beyond what TOPOLOGY_REVISIONS declares: the revision is not additive as declared",
            )
        )
    for revision in TOPOLOGY_REVISIONS:
        if added[revision["release"]] != revision["digest"]:
            out.append(
                (
                    f"content added by {revision['release']}",
                    added[revision["release"]],
                    "the text this revision adds changed",
                )
            )
    return out


def _rc053_problems(
    docs: dict[str, dict], codes: dict[str, set[str]]
) -> list[tuple[str, object, str]]:
    schema = _mapping(docs.get(RC053_TOPOLOGY))
    out: list[tuple[str, object, str]] = []

    def need(ok: bool, field: str, value: object, why: str) -> None:
        if not ok:
            out.append((field, value, why))

    need(
        schema.get("artifact_id") == "l9.schema/product-topology@1"
        and _mapping(_mapping(schema.get("properties")).get("schema")).get("const")
        == "l9.product-topology/v1",
        "artifact_id",
        schema.get("artifact_id"),
        "the in-place additive revision keeps the artifact id and the document id",
    )
    fields = _mapping(
        _mapping(_mapping(schema.get("properties")).get("bindings")).get("fields")
    )
    need(
        fields == RC053_BINDING_FIELDS,
        "properties.bindings.fields",
        fields,
        "no property type moves",
    )
    shapes = _mapping(schema.get("entry_shapes"))
    for name, (required, prior, rules, new) in RC053_SHAPES.items():
        shape = _mapping(shapes.get(name))
        got = _mapping(shape.get("fields"))
        need(
            _list(shape.get("required")) == required,
            f"entry_shapes.{name}.required",
            shape.get("required"),
            "a new field is optional and a prior requirement stays",
        )
        need(
            prior <= set(got),
            f"entry_shapes.{name}.fields",
            sorted(prior - set(got)),
            "a prior field was dropped",
        )
        need(
            _list(shape.get("resolution"))[: len(rules)] == rules,
            f"entry_shapes.{name}.resolution",
            _list(shape.get("resolution"))[: len(rules)],
            "a prior resolution rule changed",
        )
        need(
            all(got.get(k) == v and v in shapes for k, v in new.items()),
            f"entry_shapes.{name}.fields",
            {k: got.get(k) for k in new},
            "the new fields name declared entry shapes",
        )
    provider = _mapping(shapes.get("binding_requirement_list"))
    need(
        provider.get("applies_to") == ["properties.bindings.fields.provider_bindings"]
        and bool(provider.get("applies_when")),
        "entry_shapes.binding_requirement_list.applies_to",
        provider.get("applies_to"),
        "the shape governs provider_bindings only, and only judged entries",
    )
    need(
        provider.get("required") == ["adapter_ref"]
        and set(_mapping(provider.get("fields"))) == RC053_PROVIDER_FIELDS,
        "entry_shapes.binding_requirement_list.fields",
        sorted(_mapping(provider.get("fields"))),
        "adapter_ref is the only required field; there is no selection or failover field",
    )
    inputs = _mapping(schema.get("provider_input_resolution"))
    for key in ("capability_source", "evaluation"):
        need(
            bool(_mapping(_resolve_ref(docs, str(inputs.get(key) or "")))),
            f"provider_input_resolution.{key}",
            inputs.get(key),
            "does not resolve in the named ledger",
        )
    need(
        inputs.get("evaluation")
        == "technology_capabilities.yaml#binding_rules.provider_compatibility_tiers"
        and inputs.get("provider_binding_source")
        == "binding_catalog.yaml#bindings[class=provider]",
        "provider_input_resolution.evaluation",
        inputs.get("evaluation"),
        "compatibility is decided by the admitted tiers over class provider bindings only",
    )
    roles = _mapping(schema.get("pattern_role_resolution"))
    for block, member in (
        (inputs, "provider_input_resolution.unresolved"),
        (inputs, "provider_input_resolution.refusals"),
        (roles, "pattern_role_resolution.refusals"),
    ):
        declared = set(_mapping(block.get(member.rsplit(".", 1)[1])))
        need(
            declared == codes.get(member),
            member,
            sorted(declared ^ codes.get(member, set())),
            "declared codes and the reference checker's differ",
        )
    ir_item = _mapping(
        _mapping(
            _mapping(
                _mapping(docs.get("semantics/port_obligation_ir.schema.yaml")).get(
                    "properties"
                )
            ).get("obligations")
        ).get("items")
    )
    coordinate = _mapping(shapes.get("pattern_obligation_coordinate_list"))
    need(
        coordinate.get("required") == RC053_COORDINATE
        and sorted(_mapping(coordinate.get("fields"))) == sorted(RC053_COORDINATE)
        and set(RC053_COORDINATE) <= set(_list(ir_item.get("required"))),
        "entry_shapes.pattern_obligation_coordinate_list",
        coordinate.get("required"),
        "a coordinate is exactly the port-obligation-ir fields pattern_ref, source_field and item",
    )
    operators = _list(
        _mapping(_mapping(ir_item.get("properties")).get("operator")).get("enum")
    )
    source_fields = _mapping(roles.get("source_fields"))
    need(
        source_fields == RC053_SOURCE_FIELDS
        and set(source_fields.values()) <= set(operators),
        "pattern_role_resolution.source_fields",
        source_fields,
        "each source field has one admitted operator, and a forbidden use has none",
    )
    listed = _list(
        _mapping(
            _mapping(
                _mapping(docs.get(DEPENDENCY_MODEL_PATH)).get("dependency_rules")
            ).get("product_topology")
        ).get("depends_on")
    )
    need(
        RC053_LEDGERS <= set(listed) and len(listed) == len(set(listed)),
        "semantic_dependency_model.product_topology.depends_on",
        sorted(RC053_LEDGERS - set(listed)),
        "a ledger whose content can refuse a topology is listed once, so its change makes the topology stale",
    )
    reporter = _mapping(roles.get("unplaced_obligation"))
    need(
        reporter.get("reported_in")
        == "port_obligation_ir.schema.yaml#properties.unresolved"
        and bool(_mapping(_resolve_ref(docs, str(reporter.get("reported_in")))))
        and "port-obligation deriver" in str(reporter.get("reported_by"))
        and "reported" not in str(roles.get("rule")),
        "pattern_role_resolution.unplaced_obligation",
        reporter,
        "an unplaced obligation is reported by the port-obligation deriver, never by this check",
    )
    for pattern in _list(
        _mapping(docs.get("semantics/architecture_patterns.yaml")).get("patterns")
    ):
        for path in RC053_SOURCE_FIELDS:
            node: object = pattern
            for part in path.split("."):
                node = _mapping(node).get(part)
            items = _list(node)
            need(
                node is None
                or (
                    len(items) == len({str(i) for i in items})
                    and bool(items)
                    and all(isinstance(i, str) for i in items)
                ),
                f"patterns[{_mapping(pattern).get('id')}].{path}",
                items,
                "a coordinate names one item: the list holds unique strings",
            )
    return out


def _rc053_catalog_witness(
    tpi: object, ledgers: dict[str, dict]
) -> tuple[int, list[str]]:
    """Every registered provider binding, bound by a neutral topology with all its provided facts."""
    problems: list[str] = []
    providers = [
        b
        for b in _list(ledgers["bindings"].get("bindings"))
        if _mapping(b).get("class") == "provider"
    ]
    for binding in providers:
        provided = {
            token: set(_list(_mapping(fact).get("requires_deployment")))
            for token, fact in _mapping(binding.get("facts")).items()
            if _mapping(fact).get("status") == "provided"
        }
        profile = next(
            (
                p
                for p in _list(binding.get("deployment_profiles"))
                if all(not need or p in need for need in provided.values())
            ),
            None,
        )
        technology = _mapping(binding.get("provider")).get("technology")
        entry = {
            "adapter_ref": "urn:fixture:adapter:Bound:1.0",
            "provider_binding_ref": binding.get("id"),
            "deployment_profile": profile,
            "server_version": _mapping(binding.get("server_version_range")).get(
                "min_inclusive"
            ),
        }
        topology = {
            "ports": {
                "outbound": [
                    {
                        "port_ref": "urn:fixture:port:Bound:1.0",
                        "required_capabilities": sorted(provided),
                    }
                ]
            },
            "adapters": {
                "provider": [
                    {
                        "adapter_ref": "urn:fixture:adapter:Bound:1.0",
                        "realizes_port": "urn:fixture:port:Bound:1.0",
                        "provider": technology,
                    }
                ]
            },
            "bindings": {"provider_bindings": [entry]},
            "providers": {"allowed": [{"provider": technology}]},
        }
        for dropped, want in (
            (None, "semantically_compatible"),
            ("server_version", "incompatible_until_resolved"),
            ("provider_binding_ref", "incompatible_until_resolved"),
        ):
            probe = copy.deepcopy(topology)
            probe["bindings"]["provider_bindings"][0].pop(dropped, None)
            got = tpi.check(probe, ledgers)
            if got["refusals"] or [e["result"] for e in got["entries"]] != [want]:
                problems.append(
                    f"{binding.get('id')} without {dropped}: {got['entries']} {got['refusals']}"
                )
    return len(providers), problems


def _rc053_negative_cases() -> dict[str, Any]:
    def s(d: dict) -> dict:
        return d[RC053_TOPOLOGY]

    def shape(d: dict, name: str) -> dict:
        return s(d)["entry_shapes"][name]

    ports, adapters = "port_binding_list", "adapter_requirement_list"
    provider = "binding_requirement_list"
    return {
        "artifact id moved": lambda d: s(d).update(
            artifact_id="l9.schema/product-topology@2"
        ),
        "document id moved": lambda d: s(d)["properties"]["schema"].update(
            const="l9.product-topology/v2"
        ),
        "provider_bindings retyped": lambda d: s(d)["properties"]["bindings"][
            "fields"
        ].update(provider_bindings="provider_binding_list"),
        "new port field required": lambda d: shape(d, ports)["required"].append(
            "required_capabilities"
        ),
        "prior port field dropped": lambda d: shape(d, ports)["fields"].pop(
            "implementation_ref"
        ),
        "prior port rule rewritten": lambda d: shape(d, ports)[
            "resolution"
        ].__setitem__(1, "contract_refs_are_optional"),
        "prior adapter rule dropped": lambda d: shape(d, adapters)["resolution"].pop(3),
        "prior port field retyped": lambda d: shape(d, ports)["fields"].update(
            contract_refs="string"
        ),
        "prior adapter field retyped": lambda d: shape(d, adapters)["fields"].update(
            realizes_port="integer"
        ),
        "optional sections made required": lambda d: s(d)["required"].extend(
            ["bindings", "providers"]
        ),
        "unknown input read as compatible": lambda d: shape(d, provider)[
            "resolution"
        ].__setitem__(-1, "a_missing_or_unknown_field_leaves_the_entry_compatible"),
        "version line shape removed": lambda d: s(d)["entry_shapes"].pop(
            "server_version_line"
        ),
        "undeclared token list shape": lambda d: s(d)["entry_shapes"].pop(
            "capability_token_list"
        ),
        "shape widened to product_bindings": lambda d: shape(d, provider)[
            "applies_to"
        ].append("properties.bindings.fields.product_bindings"),
        "shape applied to descriptive entries": lambda d: shape(d, provider).pop(
            "applies_when"
        ),
        "failover field added": lambda d: shape(d, provider)["fields"].update(
            failover_order="integer"
        ),
        "server_version made required": lambda d: shape(d, provider)["required"].append(
            "server_version"
        ),
        "own evaluation declared": lambda d: s(d)["provider_input_resolution"].update(
            evaluation="technology_capabilities.yaml#binding_rules.unknown_capability"
        ),
        "any binding class accepted": lambda d: s(d)[
            "provider_input_resolution"
        ].update(provider_binding_source="binding_catalog.yaml#bindings"),
        "unresolved code dropped": lambda d: s(d)["provider_input_resolution"][
            "unresolved"
        ].pop("port_capabilities_unjudged"),
        "refusal code dropped": lambda d: s(d)["provider_input_resolution"][
            "refusals"
        ].pop("provider_name_contradicted"),
        "refusal code invented": lambda d: s(d)["pattern_role_resolution"][
            "refusals"
        ].update(pattern_role_satisfied="x"),
        "obligation_id authored": lambda d: shape(
            d, "pattern_obligation_coordinate_list"
        )["fields"].update(obligation_id="string"),
        "forbidden use placeable": lambda d: s(d)["pattern_role_resolution"][
            "source_fields"
        ].update(forbidden="forbidden_surface"),
        "ledger missing from the dependency model": lambda d: d[DEPENDENCY_MODEL_PATH][
            "dependency_rules"
        ]["product_topology"]["depends_on"].remove("binding_catalog"),
        "unplaced obligation without a reporter": lambda d: s(d)[
            "pattern_role_resolution"
        ].pop("unplaced_obligation"),
        "topology check named as the reporter": lambda d: s(d)[
            "pattern_role_resolution"
        ]["unplaced_obligation"].update(reported_by="The check of this block."),
        "role under a foreign operator": lambda d: s(d)["pattern_role_resolution"][
            "source_fields"
        ].update(guarantees="provider_choice"),
        "ambiguous pattern item": lambda d: d["semantics/architecture_patterns.yaml"][
            "patterns"
        ][0]["structure"]["nodes"].append("semantic_core"),
    }


def check_rc053(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import topology_provider_inputs as tpi
    finally:
        sys.path.pop(0)
    schema = _mapping(docs.get(RC053_TOPOLOGY))
    for field, value, why in _rc053_problems(docs, tpi.CODES) + _rc053_pin_problems(
        schema
    ):
        report.fail("RC-053", RC053_TOPOLOGY, field, value, why)
    if len(report.failures) != before:
        return
    ledgers = {name: _mapping(docs.get(path)) for name, path in tpi.LEDGERS.items()}
    try:
        passes, failures, falsified = tpi.run_suite(root / RC053_FIXTURES, ledgers)
        bound, unbound = _rc053_catalog_witness(tpi, ledgers)
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        report.fail(
            "RC-053",
            RC053_FIXTURES,
            "suite",
            type(exc).__name__,
            f"suite could not run: {exc}",
        )
        return
    for line in failures + unbound:
        report.fail("RC-053", RC053_FIXTURES, "suite", line[:80], line)
    missing = sorted(set().union(*tpi.CODES.values()) - falsified)
    if missing or not passes or not bound:
        report.fail(
            "RC-053",
            RC053_FIXTURES,
            "falsifies",
            missing,
            "every declared code needs a falsifying fixture, and the suite a provider binding",
        )
    rejected = 0
    for label, mutate in _rc053_negative_cases().items():
        mutated = {
            path: copy.deepcopy(docs[path])
            for path in (
                RC053_TOPOLOGY,
                "semantics/architecture_patterns.yaml",
                "semantics/port_obligation_ir.schema.yaml",
                "semantics/technology_capabilities.yaml",
                DEPENDENCY_MODEL_PATH,
            )
        }
        mutate(mutated)
        if (
            _rc053_pin_problems(mutated[RC053_TOPOLOGY])
            if label in RC053_PINNED_CASES
            else _rc053_problems(mutated, tpi.CODES)
        ):
            rejected += 1
        else:
            report.fail(
                "RC-053",
                RC053_TOPOLOGY,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        negatives = sum(1 for line in passes if line.startswith("negative "))
        report.ok(
            "RC-053",
            "product-topology@1 gains optional provider inputs and pattern role refs; less the declared additions it "
            f"is its predecessor {TOPOLOGY_PREDECESSOR[:12]}, field types and requirements included; compatibility is the admitted tier evaluation over class provider "
            f"bindings; {len(passes) - negatives} positive and {negatives} negative topology cases hold, every "
            f"declared code is falsified, {bound} registered provider binding(s) resolve through the new fields, "
            f"and {rejected} schema mutations are rejected",
        )


# RC-038 Bounded selector reference closure (l9.selector-model/global@2,
# semantics/selector_model_v2.yaml; campaign scu-2026-12 lane F1, decisions
# F1-D1..D4). Version 2 of the selector language admits exactly one reference
# triple: contracts.source_invariants -> invariants.id, one hop. A profile opts
# in by listing REFERENCE_CLOSURE_SELECTOR among its invariants selectors. The
# check is a phase-2 (lawful compilation) check: every fact it needs is
# admitted meaning, so it demands no realization evidence. For every profile
# that opts in it proves:
#   1. the closure selector appears only as the exact opt-in string, only in
#      the invariants source, and only beside a contracts source (bounded
#      grammar; no other `in $sources` form exists);
#   2. roots are the contract records the profile's own contracts source
#      selects, in any l9.selector/v1 form; an unresolvable root selector fails;
#   3. every source_invariants entry of a root is a string naming one declared
#      invariant whose scope is global and owner Quantum-L9/.github; anything
#      else fails closed under L9-UNKNOWN-001, never dropped (F1-8);
#   4. explicit invariant selectors stay inside the v1 grammar and keep only
#      roots the closure does not derive (F1-D2);
#   5. the profile is a declared successor: its predecessor is byte-identical
#      to its pinned admitted digest, every source other than invariants and
#      every forbidden entry is identical to the predecessor, and the evaluated
#      selection equals the predecessor's evaluated selection plus exactly the
#      declared delta (auditor-execution@2: none; strategic-planner-value@2:
#      L9-DERIVED-001). That is the selection-equivalence proof, computed from
#      the predecessor's explicit selectors, independently of the closure.
# RC-028 and RC-037 are unchanged and keep guarding their @1 profiles (F1-D4).
REFERENCE_CLOSURE_SELECTOR = (
    "$.invariants[?(@.id in $sources.contracts[*].source_invariants)]"
)
REFERENCE_CLOSURE_MODEL_PATH = "semantics/selector_model_v2.yaml"
REFERENCE_CLOSURE_MODEL_ID = "l9.selector-model/global@2"
REFERENCE_CLOSURE_OWNER = "Quantum-L9/.github"
# Successor -> (predecessor, predecessor canonical-JSON digest, declared delta).
# Digests are _rc034_digest of the admitted @1 entries (v3.47.0); the
# auditor-execution@1 value equals AUDITOR_PROFILE_DIGEST.
REFERENCE_CLOSURE_SUCCESSORS = {
    "l9.projection/auditor-execution@2": (
        "l9.projection/auditor-execution@1",
        "67dc9b094ae69554c40349213122739777dc9b78391a2b4708d880e52b854937",
        frozenset(),
    ),
    "l9.projection/strategic-planner-value@2": (
        "l9.projection/strategic-planner-value@1",
        "0ccf2184b5b01f3bb892bf956f5e3d810b1f30073127a0d25b3e6c29f71014a5",
        frozenset({"L9-DERIVED-001"}),
    ),
}
# Composition successors of a closure profile: same fields as the predecessor
# except id, composes.projection_profile and output.schema.
REFERENCE_CLOSURE_COMPOSITIONS = {
    "l9.compose/strategic-planner-value@2": (
        "l9.compose/strategic-planner-value@1",
        "d2227cf302c5c12fc2ba360d5fb4f1304eb9bf35d6312986c50736b06b00fd14",
    ),
}


def _rc038_fail(
    path: str, field: str, value: object, message: str, report: Report
) -> None:
    report.fail("RC-038", path, field, value, message)


def _rc038_selection(
    profile: dict, docs: dict[str, dict], label: str, report: Report
) -> set[str] | None:
    """Evaluate a profile's invariant selection; None when it cannot be decided."""
    sources = _mapping(profile.get("sources"))
    inv_sel = _mapping(sources.get("invariants")).get("selectors")
    if not isinstance(inv_sel, list):
        _rc038_fail(
            PROFILES_PATH,
            f"{label}.sources.invariants",
            inv_sel,
            "no invariants selectors",
            report,
        )
        return None
    invariants = _mapping(docs.get(INVARIANTS_PATH))
    contracts_doc = _mapping(docs.get(CONTRACTS_PATH))
    declared = {
        i.get("id"): i
        for i in invariants.get("invariants") or []
        if isinstance(i, dict) and isinstance(i.get("id"), str)
    }
    ok = True
    explicit: set[str] = set()
    uses_closure = False
    for selector in inv_sel:
        if selector == REFERENCE_CLOSURE_SELECTOR:
            uses_closure = True
            continue
        nodes = _rc034_nodes(invariants, selector)
        if nodes is None:
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.sources.invariants.selectors",
                selector,
                "selector is outside the l9.selector grammar (version 2 admits one reference triple)",
                report,
            )
            ok = False
            continue
        for _, node in nodes:
            items = node if isinstance(node, list) else [node]
            for item in items:
                if isinstance(item, dict) and isinstance(item.get("id"), str):
                    explicit.add(item["id"])
    for name, source in sources.items():
        if name == "invariants":
            continue
        for selector in _mapping(source).get("selectors") or []:
            if isinstance(selector, str) and " in $sources" in selector:
                _rc038_fail(
                    PROFILES_PATH,
                    f"{label}.sources.{name}.selectors",
                    selector,
                    "reference closure is admitted only in the invariants source",
                    report,
                )
                ok = False
    if not uses_closure:
        return explicit if ok else None
    if "contracts" not in sources:
        _rc038_fail(
            PROFILES_PATH,
            f"{label}.sources",
            sorted(sources),
            "a profile using reference_closure must declare a contracts source",
            report,
        )
        return None
    roots: dict[str, dict] = {}
    for selector in _mapping(sources.get("contracts")).get("selectors") or []:
        nodes = _rc034_nodes(contracts_doc, selector)
        if nodes is None:
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.sources.contracts.selectors",
                selector,
                "root selector cannot be resolved; closure fails closed under L9-UNKNOWN-001",
                report,
            )
            ok = False
            continue
        records = contracts_doc.get("contracts") or []
        for path, node in nodes:
            if (
                path[:1] == ("contracts",)
                and len(path) >= 2
                and isinstance(path[1], int)
            ):
                hits = [records[path[1]]]
            elif path == ("contracts",) and isinstance(node, list):
                hits = node
            else:
                hits = []
            for record in hits:
                if isinstance(record, dict) and isinstance(record.get("id"), str):
                    roots[record["id"]] = record
    derived: set[str] = set()
    for cid, record in roots.items():
        cited = record.get("source_invariants")
        if not isinstance(cited, list):
            _rc038_fail(
                CONTRACTS_PATH,
                f"{cid}.source_invariants",
                cited,
                f"root of {label} has no source_invariants list; closure fails closed under L9-UNKNOWN-001",
                report,
            )
            ok = False
            continue
        for entry in cited:
            target = declared.get(entry) if isinstance(entry, str) else None
            if target is None:
                _rc038_fail(
                    CONTRACTS_PATH,
                    f"{cid}.source_invariants",
                    entry,
                    f"root of {label} cites no declared invariant; closure fails closed under L9-UNKNOWN-001",
                    report,
                )
                ok = False
            elif (
                target.get("scope") != "global"
                or target.get("owner") != REFERENCE_CLOSURE_OWNER
            ):
                _rc038_fail(
                    INVARIANTS_PATH,
                    entry,
                    (target.get("scope"), target.get("owner")),
                    f"closure of {label} reaches an invariant outside global scope or owner "
                    f"{REFERENCE_CLOSURE_OWNER}; fails closed under L9-UNKNOWN-001",
                    report,
                )
                ok = False
            else:
                derived.add(entry)
    redundant = sorted(explicit & derived)
    if redundant:
        _rc038_fail(
            PROFILES_PATH,
            f"{label}.sources.invariants.selectors",
            redundant,
            "explicit roots must be only those the closure does not derive (F1-D2)",
            report,
        )
        ok = False
    return (explicit | derived) if ok else None


def _rc038_profiles(docs: dict[str, dict], report: Report) -> int:
    profiles = _mapping(docs.get(PROFILES_PATH)).get("projection_profiles") or []
    users = [
        p
        for p in profiles
        if isinstance(p, dict)
        and REFERENCE_CLOSURE_SELECTOR
        in (
            _mapping(_mapping(p.get("sources")).get("invariants")).get("selectors")
            or []
        )
    ]
    for p in profiles:
        if not isinstance(p, dict):
            continue
        for name, source in _mapping(p.get("sources")).items():
            for selector in _mapping(source).get("selectors") or []:
                if (
                    isinstance(selector, str)
                    and " in $sources" in selector
                    and selector != REFERENCE_CLOSURE_SELECTOR
                ):
                    _rc038_fail(
                        PROFILES_PATH,
                        f"projection_profiles[{p.get('id')}].sources.{name}.selectors",
                        selector,
                        "only the exact reference_closure opt-in string is in the grammar",
                        report,
                    )
    used = {p.get("id") for p in users}
    for missing in sorted(used - set(REFERENCE_CLOSURE_SUCCESSORS)):
        _rc038_fail(
            VALIDATOR_PATH,
            "REFERENCE_CLOSURE_SUCCESSORS",
            missing,
            "a profile using reference_closure must be a declared successor with a pinned delta",
            report,
        )
    for sid, (pid, digest, delta) in REFERENCE_CLOSURE_SUCCESSORS.items():
        label = f"projection_profiles[{sid}]"
        succ, count = _unique_entry(profiles, "id", sid)
        pred, pcount = _unique_entry(profiles, "id", pid)
        if succ is None or count != 1:
            _rc038_fail(
                PROFILES_PATH,
                "projection_profiles",
                sid,
                f"declared successor found {count} times",
                report,
            )
            continue
        if pred is None or pcount != 1 or _rc034_digest(pred) != digest:
            _rc038_fail(
                PROFILES_PATH,
                f"projection_profiles[{pid}]",
                _rc034_digest(pred) if pred else f"found {pcount}",
                f"admitted predecessor changed in place (expected digest {digest})",
                report,
            )
            continue
        if sid not in used:
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.sources.invariants.selectors",
                None,
                "declared closure successor does not use reference_closure",
                report,
            )
            continue
        if succ.get("successor_of") != pid:
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.successor_of",
                succ.get("successor_of"),
                f"must be {pid}",
                report,
            )
        for key in ("class", "consumer", "forbidden"):
            if succ.get(key) != pred.get(key):
                _rc038_fail(
                    PROFILES_PATH,
                    f"{label}.{key}",
                    succ.get(key),
                    f"must equal {pid}",
                    report,
                )
        s_src, p_src = _mapping(succ.get("sources")), _mapping(pred.get("sources"))
        if set(s_src) != set(p_src):
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.sources",
                sorted(s_src),
                f"source set must equal {pid}",
                report,
            )
        for name in sorted(set(s_src) & set(p_src) - {"invariants"}):
            if s_src[name] != p_src[name]:
                _rc038_fail(
                    PROFILES_PATH,
                    f"{label}.sources.{name}",
                    "changed",
                    f"only the invariants source may differ from {pid}",
                    report,
                )
        new = _rc038_selection(succ, docs, label, report)
        old = _rc038_selection(pred, docs, f"projection_profiles[{pid}]", report)
        if new is None or old is None:
            continue
        if not old <= new or new - old != set(delta):
            _rc038_fail(
                PROFILES_PATH,
                f"{label}.sources.invariants",
                sorted(new ^ old),
                f"selection must equal {pid}'s selection plus exactly the declared delta {sorted(delta)}",
                report,
            )
    return len(users)


def _rc038_compositions(docs: dict[str, dict], report: Report) -> None:
    comps = _mapping(docs.get(COMPOSITION_PROFILES_PATH)).get("profiles") or []
    for cid, (pid, digest) in REFERENCE_CLOSURE_COMPOSITIONS.items():
        succ, count = _unique_entry(comps, "id", cid)
        pred, pcount = _unique_entry(comps, "id", pid)
        if succ is None or count != 1:
            _rc038_fail(
                COMPOSITION_PROFILES_PATH,
                "profiles",
                cid,
                f"found {count} times",
                report,
            )
            continue
        if pred is None or pcount != 1 or _rc034_digest(pred) != digest:
            _rc038_fail(
                COMPOSITION_PROFILES_PATH,
                f"profiles[{pid}]",
                _rc034_digest(pred) if pred else f"found {pcount}",
                f"admitted predecessor changed in place (expected digest {digest})",
                report,
            )
            continue
        target = _mapping(succ.get("composes")).get("projection_profile")
        if target not in REFERENCE_CLOSURE_SUCCESSORS:
            _rc038_fail(
                COMPOSITION_PROFILES_PATH,
                f"profiles[{cid}].composes",
                target,
                "must compose a declared reference-closure successor",
                report,
            )
        free = ("id", "purpose", "composes", "output", "payload_validation")
        rest = {k: v for k, v in succ.items() if k not in free}
        prest = {k: v for k, v in pred.items() if k not in free}
        if rest != prest:
            _rc038_fail(
                COMPOSITION_PROFILES_PATH,
                f"profiles[{cid}]",
                sorted(set(rest) ^ set(prest)) or "changed",
                f"only id, purpose, composes, output and payload_validation may differ from {pid}",
                report,
            )
        if succ.get("payload_validation") != {
            "protocol": "l9.payload-validation/source-class-dispatch@1"
        }:
            _rc038_fail(
                COMPOSITION_PROFILES_PATH,
                f"profiles[{cid}].payload_validation",
                succ.get("payload_validation"),
                "a /v2 composition validates by l9.payload-validation/source-class-dispatch@1",
                report,
            )


def _rc038_model(docs: dict[str, dict], report: Report) -> None:
    model = _mapping(docs.get(REFERENCE_CLOSURE_MODEL_PATH))
    old = _mapping(docs.get("semantics/selector_model.yaml"))
    if model.get("artifact_id") != REFERENCE_CLOSURE_MODEL_ID or model.get(
        "successor_of"
    ) != old.get("artifact_id"):
        _rc038_fail(
            REFERENCE_CLOSURE_MODEL_PATH,
            "artifact_id",
            model.get("artifact_id"),
            f"must be {REFERENCE_CLOSURE_MODEL_ID}, successor of the v1 model",
            report,
        )
    ops, old_ops = _mapping(model.get("operations")), _mapping(old.get("operations"))
    if {k: v for k, v in ops.items() if k != "reference_closure"} != old_ops or set(
        ops
    ) - set(old_ops) != {"reference_closure"}:
        _rc038_fail(
            REFERENCE_CLOSURE_MODEL_PATH,
            "operations",
            sorted(ops),
            "v2 must carry the v1 operations verbatim plus exactly reference_closure",
            report,
        )
    rules, old_rules = _mapping(model.get("rules")), _mapping(old.get("rules"))
    if any(rules.get(k) != v for k, v in old_rules.items()):
        _rc038_fail(
            REFERENCE_CLOSURE_MODEL_PATH,
            "rules",
            sorted(rules),
            "v2 must carry the v1 rules verbatim",
            report,
        )
    for key in (
        "unresolvable_reference_closure_reference_fails_closed_under_l9_unknown_001",
        "reference_closure_target_outside_global_scope_or_owner_fails_closed_under_l9_unknown_001",
        "reference_closure_follows_exactly_one_hop_and_never_a_transitive_or_governed_by_reference",
    ):
        if rules.get(key) is not True:
            _rc038_fail(
                REFERENCE_CLOSURE_MODEL_PATH,
                f"rules.{key}",
                rules.get(key),
                "required rule must be true",
                report,
            )


def _evaluate_rc038(docs: dict[str, dict], report: Report) -> int:
    _rc038_model(docs, report)
    users = _rc038_profiles(docs, report)
    _rc038_compositions(docs, report)
    return users


def _rc038_negative_cases(docs: dict[str, dict], report: Report) -> int:
    def mutated(sid: str) -> tuple[dict, dict]:
        case = copy.deepcopy(docs)
        entry, _ = _unique_entry(case[PROFILES_PATH]["projection_profiles"], "id", sid)
        return case, entry

    aud, spv = (
        "l9.projection/auditor-execution@2",
        "l9.projection/strategic-planner-value@2",
    )
    cases = []
    case, p = mutated(spv)
    contract, _ = _unique_entry(
        case[CONTRACTS_PATH]["contracts"], "id", "l9.contract/projection@1"
    )
    contract["source_invariants"].append("L9-NOPE-001")
    cases.append(("undeclared cited invariant", case))
    case, p = mutated(spv)
    contract, _ = _unique_entry(
        case[CONTRACTS_PATH]["contracts"], "id", "l9.contract/projection@1"
    )
    contract["source_invariants"].append(7)
    cases.append(("non-string cited invariant", case))
    case, p = mutated(spv)
    contract, _ = _unique_entry(
        case[CONTRACTS_PATH]["contracts"], "id", "l9.contract/projection@1"
    )
    contract["source_invariants"].append("INV-VALIDATION-MONOTONICITY")
    cases.append(("closure reaches non-global invariant", case))
    case, p = mutated(spv)
    del p["sources"]["contracts"]
    cases.append(("closure without contracts source", case))
    case, p = mutated(aud)
    p["sources"]["invariants"]["selectors"].insert(
        0, '$.invariants[?(@.id=="L9-AUTH-001")]'
    )
    cases.append(("derived root kept explicit", case))
    case, p = mutated(aud)
    p["sources"]["invariants"]["selectors"].remove(
        '$.invariants[?(@.id=="L9-SCOPE-001")]'
    )
    cases.append(("explicit root dropped (selection not equivalent)", case))
    case, p = mutated(spv)
    p["sources"]["contracts"]["selectors"].pop()
    cases.append(("contracts source changed", case))
    case, p = mutated(aud)
    p["sources"]["contracts"]["selectors"].append(
        "$.contracts[?(@.id in $sources.invariants[*].governed_by)]"
    )
    cases.append(("second reference triple", case))
    case, p = mutated(aud)
    p["sources"]["invariants"]["selectors"][-1] += " "
    cases.append(("opt-in string altered", case))
    case, p = mutated(aud)
    pred, _ = _unique_entry(
        case[PROFILES_PATH]["projection_profiles"],
        "id",
        "l9.projection/auditor-execution@1",
    )
    pred["purpose"] += " Changed."
    cases.append(("predecessor edited in place", case))
    case, _ = mutated(aud)
    case[REFERENCE_CLOSURE_MODEL_PATH]["operations"]["equality_filter"] = {
        "syntax": "$"
    }
    cases.append(("v1 operation altered in v2", case))
    case, _ = mutated(aud)
    comp, _ = _unique_entry(
        case[COMPOSITION_PROFILES_PATH]["profiles"],
        "id",
        "l9.compose/strategic-planner-value@2",
    )
    comp["required_provenance"] = comp["required_provenance"][:1]
    cases.append(("composition provenance dropped", case))
    for name, case in cases:
        probe = Report()
        _evaluate_rc038(case, probe)
        if not any(f.startswith("FAIL RC-038") for f in probe.failures):
            _rc038_fail(
                VALIDATOR_PATH,
                "negative case",
                name,
                "mutation was not rejected",
                report,
            )
    return len(cases)


def check_rc038(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    users = _evaluate_rc038(docs, report)
    if len(report.failures) != before:
        return
    cases = _rc038_negative_cases(docs, report)
    if len(report.failures) == before:
        report.ok(
            "RC-038",
            f"{REFERENCE_CLOSURE_MODEL_ID} carries the v1 operations plus reference_closure; "
            f"{users} profile(s) close one hop over their selected contracts' source_invariants inside "
            f"global scope and owner {REFERENCE_CLOSURE_OWNER}; each equals its byte-pinned @1 selection "
            f"plus exactly its declared delta; {len(REFERENCE_CLOSURE_COMPOSITIONS)} composition successor(s) "
            f"match their @1; {cases} negative cases rejected",
        )


# RC-039 Architecture-pattern identity and revision lineage (scu-2026-12 lane
# F6, decisions F6-D1/D2/D4/D5). Enforces two rules the admitted ledger
# already declares and no check implemented: ARCH-PATTERN-001
# every_pattern_has_unique_id (architecture_patterns.yaml validation_rules),
# over full revisioned ids, and the lifecycle meaning of successor_of
# (lifecycle.yaml) for patterns: a successor names exactly one existing
# pattern of the same name at the previous revision and keeps its class, an @1
# has no predecessor, and a revision has at most one successor. It is a phase-2
# structural check over admitted meaning: it needs no realization evidence and
# says nothing about which revision a whole-ledger consumer treats as current.
PATTERNS_PATH = "semantics/architecture_patterns.yaml"
PATTERN_ID = re.compile(
    r"^l9\.pattern/(?P<name>[a-z0-9][a-z0-9-]*)@(?P<rev>[1-9][0-9]*)$"
)


def _evaluate_rc039(docs: dict[str, dict], report: Report) -> int:
    def fail(field: str, value: object, message: str) -> None:
        report.fail("RC-039", PATTERNS_PATH, field, value, message)

    ledger = _mapping(docs.get(PATTERNS_PATH))
    rules = {
        _mapping(r).get("id"): _mapping(r).get("rule")
        for r in _list(ledger.get("validation_rules"))
    }
    if rules.get("ARCH-PATTERN-001") != "every_pattern_has_unique_id":
        fail(
            "validation_rules[ARCH-PATTERN-001]",
            rules.get("ARCH-PATTERN-001"),
            "the declared uniqueness rule this check implements is missing or renamed",
        )
    patterns = _list(ledger.get("patterns"))
    by_id: dict[str, dict] = {}
    for index, pattern in enumerate(patterns):
        pid = _mapping(pattern).get("id")
        if not isinstance(pid, str) or not PATTERN_ID.match(pid):
            fail(
                f"patterns[{index}].id",
                pid,
                "ARCH-PATTERN-001 id must be l9.pattern/<name>@<N>",
            )
            continue
        if pid in by_id:
            fail(
                f"patterns[{index}].id",
                pid,
                "ARCH-PATTERN-001 duplicate pattern id; resolution would be by position",
            )
            continue
        by_id[pid] = _mapping(pattern)
    successors: dict[str, list[str]] = {}
    for pid, pattern in by_id.items():
        m = PATTERN_ID.match(pid)
        prior = pattern.get("successor_of")
        rev = int(m["rev"])
        if prior is None:
            if rev != 1:
                fail(
                    f"patterns[{pid}].successor_of",
                    None,
                    "a revision above @1 must name its predecessor",
                )
            continue
        expected = f"l9.pattern/{m['name']}@{rev - 1}"
        if prior != expected:
            fail(f"patterns[{pid}].successor_of", prior, f"must name {expected}")
            continue
        if prior not in by_id:
            fail(
                f"patterns[{pid}].successor_of",
                prior,
                "predecessor is not a pattern in the ledger",
            )
            continue
        if by_id[prior].get("class") != pattern.get("class"):
            fail(
                f"patterns[{pid}].class",
                pattern.get("class"),
                f"must keep the class of {prior}",
            )
        successors.setdefault(prior, []).append(pid)
    for prior, nexts in successors.items():
        if len(nexts) > 1:
            fail(
                f"patterns[{prior}]",
                sorted(nexts),
                "a pattern revision has at most one successor",
            )
    return len(by_id)


def check_rc039(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    count = _evaluate_rc039(docs, report)
    if len(report.failures) != before:
        return
    base = _list(_mapping(docs.get(PATTERNS_PATH)).get("patterns"))
    first = copy.deepcopy(_mapping(base[0])) if base else {}
    name = PATTERN_ID.match(str(first.get("id", ""))) if first else None
    cases = []
    if name:
        succ = dict(first, id=f"l9.pattern/{name['name']}@2", successor_of=first["id"])
        cases = [
            ("duplicate id", [first, first]),
            ("malformed id", [dict(first, id="pattern-x")]),
            ("@2 without predecessor", [first, dict(succ, successor_of=None)]),
            ("dangling successor_of", [dict(succ)]),
            (
                "skipped revision",
                [first, dict(succ, id=f"l9.pattern/{name['name']}@3")],
            ),
            (
                "cross-name successor",
                [first, dict(succ, successor_of="l9.pattern/other@1")],
            ),
            ("class changed", [first, dict(succ, **{"class": "changed_class"})]),
            ("forked lineage", [first, succ, dict(succ)]),
        ]
        cases[2][1][1].pop("successor_of")
    rejected = 0
    for label, patterns in cases:
        mutated = copy.deepcopy(docs)
        mutated[PATTERNS_PATH]["patterns"] = copy.deepcopy(patterns)
        probe = Report()
        _evaluate_rc039(mutated, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-039",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before and cases:
        report.ok(
            "RC-039",
            f"{count} architecture patterns carry unique l9.pattern/<name>@<N> ids (ARCH-PATTERN-001); every "
            "successor_of names the same pattern at the previous revision, keeps its class and is the only "
            f"successor of it; {rejected} negative cases rejected",
        )


# RC-040 (scu-2026-12, Quantum-L9/.github#305, decision 305-Q1 = (a); lifecycle
# phase 2, compilation contract). l9.schema/implementation-ir@2 is the
# implementation-ir@1 contract plus the optional
# interfaces.public_programmatic_surfaces, whose item shape is taken only from
# the Cog W2 witness {id, capability_ref, contract_ref}, plus one exact-
# preservation lowering rule. @1 stays byte-pinned. The dependency target
# binding l9.binding/python-dependency-package@1 consumes v2 only, applies only
# to the dependency product kind and refuses Gate realization. This proves the
# declared contract and its registration; it claims no compiler realization
# (phase 3 needs a producer run).
IMPL_IR_V1 = "semantics/implementation_ir.schema.yaml"
IMPL_IR_V2 = "semantics/implementation_ir_v2.schema.yaml"
# Canonical-JSON sha256 of implementation_ir.schema.yaml as admitted (v3.28.0
# lineage), unchanged through v3.49.0.
IMPL_IR_V1_DIGEST = "3acfaf8a068a91d37513e6c2de30fb63b491c759c5e975ac0908ec5e3b953da2"
IMPL_IR_PPS_ITEM = ["id", "capability_ref", "contract_ref"]
IMPL_IR_PRESERVATION_RULE = (
    "public_programmatic_surfaces_are_exactly_the_manifest_interfaces_public_programmatic_surfaces_"
    "preserved_entry_for_entry_in_order_and_present_exactly_when_the_manifest_declares_them"
)
IMPL_IR_V2_TRANSITIONS = (
    (
        "l9.provider-binding-ir/v1",
        "l9.implementation-ir/v2",
        ["projection", "synthesis", "lowering"],
        ["l9.port-ir/v1"],
    ),
    (
        "l9.product-manifest-ir/v1",
        "l9.implementation-ir/v2",
        ["projection", "synthesis", "lowering"],
        None,
    ),
    (
        "l9.implementation-ir/v2",
        "l9.target-ir/v1",
        ["binding_selection", "lowering"],
        None,
    ),
)
IMPL_IR_PPS_KEYSET_RULE = (
    "a_manifest_public_programmatic_surface_entry_lacking_id_capability_ref_or_contract_ref_"
    "or_carrying_any_other_key_is_an_unresolved_realization_and_is_never_lowered_truncated_or_completed"
)
DEPENDENCY_BINDING = "l9.binding/python-dependency-package@1"
PYPROJECT_BINDING = "l9.binding/repository-operations-pyproject@1"
PYTHON_TECHNOLOGY_REF = "technology_capabilities.yaml#technologies[python]"
# Cog W2 ProductTopology, relayed byte-exact by the Foundation CTO (316-WITNESS-1) from
# Quantum-L9/l9-semantic-compiler-engine@fea45a69
# docs/evidence/cog-rebirth-01/W2/run1/product/product-topology.yaml. A witness relay,
# not admitted meaning.
RC040_W2 = "ops/fixtures/python-dependency-package/w2-product-topology.yaml"
RC040_W2_SHA256 = "ad01c86c32abc52767d72e96e6b05eefd7d42de01bea55f06b707379c328531d"
# Composition-root consumer_owned disposition (Quantum-L9/.github#305, master
# ruling option A, FND-L6 v3.58.0 candidate): a declared revision of
# implementation-ir@2 adding one composition-root disposition, valid only when
# the selected target binding declares that the consumer owns the process
# lifecycle, and carrying a non-empty reason or an owner_ref. Port, adapter and
# action dispositions are unchanged.
IMPL_IR_CONSUMER_OWNED = "consumer_owned"
IMPL_IR_DISPOSITION_RULE_V1 = (
    "no_disposition_named_or_implied_other_than_generable_bound_or_unresolved"
)
IMPL_IR_DISPOSITION_RULE = (
    "no_disposition_named_or_implied_other_than_generable_bound_or_unresolved_"
    "except_consumer_owned_on_the_composition_root"
)
RC040_LIFECYCLE_RULE = (
    "emits_no_composition_root_process_entrypoint_or_lifecycle_control_"
    "because_the_consumer_owns_the_process_lifecycle"
)
IMPL_IR_CO_LIFECYCLE_RULE = (
    "composition_root_consumer_owned_is_valid_only_when_the_selected_target_binding_rules_declare_"
    + RC040_LIFECYCLE_RULE
)
IMPL_IR_CO_REASON_RULE = "a_consumer_owned_composition_root_carries_a_non_empty_reason_or_an_owner_ref_and_emits_no_composition_root"
IMPL_IR_CO_PLACEMENT_RULE = "reason_and_owner_ref_appear_on_the_composition_root_only_when_its_disposition_is_consumer_owned"
IMPL_IR_CO_RULES = (
    IMPL_IR_CO_LIFECYCLE_RULE,
    IMPL_IR_CO_REASON_RULE,
    IMPL_IR_CO_PLACEMENT_RULE,
)
RC040_CR_FIXTURES = "ops/fixtures/python-dependency-package/composition-root"


def _rc040_expected_v2(v1: dict) -> dict:
    """The v2 contract implied by v1, minus the free text (purpose, witness)."""
    exp = copy.deepcopy(v1)
    exp["artifact_id"] = "l9.schema/implementation-ir@2"
    exp["successor_of"] = "l9.schema/implementation-ir@1"
    _mapping(exp.get("canonical_source"))["artifact"] = (
        "implementation_ir_v2.schema.yaml"
    )
    props = _mapping(exp.get("properties"))
    _mapping(props.get("schema"))["const"] = "l9.implementation-ir/v2"
    _mapping(_mapping(props.get("interfaces")).get("properties"))[
        "public_programmatic_surfaces"
    ] = {
        "type": "array",
        "items": {
            "type": "object",
            "required": list(IMPL_IR_PPS_ITEM),
            "properties": {
                "id": {"type": "string"},
                "capability_ref": {"type": "semantic_ref"},
                "contract_ref": {"type": "semantic_ref"},
            },
        },
    }
    rules = list(_list(exp.get("semantic_rules")))
    anchor = next(
        (
            i
            for i, r in enumerate(rules)
            if str(r).startswith("forbidden_actions_are_exactly")
        ),
        len(rules) - 1,
    )
    rules.insert(anchor + 1, IMPL_IR_PRESERVATION_RULE)
    rules.insert(anchor + 2, IMPL_IR_PPS_KEYSET_RULE)
    at = rules.index(IMPL_IR_DISPOSITION_RULE_V1)
    rules[at : at + 1] = [IMPL_IR_DISPOSITION_RULE, *IMPL_IR_CO_RULES]
    exp["semantic_rules"] = rules
    root = _mapping(
        _mapping(_mapping(props.get("composition")).get("properties")).get("root")
    )
    root_props = _mapping(root.get("properties"))
    _list(_mapping(root_props.get("disposition")).get("enum")).append(
        IMPL_IR_CONSUMER_OWNED
    )
    root_props["reason"] = {"type": "string"}
    root_props["owner_ref"] = {"type": "semantic_ref"}
    exp.pop("purpose", None)
    return exp


# The declared selection form of python-dependency-package@1, pinned the way
# _rc040_expected_v2 pins v2: every structural key and value, with the free-text
# explanations (RC040_SELECTION_PROSE) required as non-empty strings instead.
# Owners are declared as topology paths or as the Foundation itself; nothing
# product-specific is pinned (operator D18=B).
RC040_SELECTION_PROSE = {
    (): ("rule",),
    ("kind_exception",): ("protected_requirements_remain",),
    ("gate_exposure",): ("protected_requirements_remain",),
    ("python_ecosystem",): ("not_resolved_by_reason",),
    ("distribution_form",): ("reason",),
}
RC040_SELECTION_FORM = {
    "phase": "selection",
    "product_kind": {
        "path": "product.kind",
        "selected_when": "equals dependency",
        "otherwise": "refused",
    },
    "kind_exception": {
        "path": "product.kind_exception_ref",
        "selected_when": "absent",
        "otherwise": "not_selected",
    },
    "gate_exposure": {
        "grounded_in": "product_kinds.yaml#kinds.dependency.forbidden",
        "forbidden": "implicit_gate_registration",
        "selection_path": "none",
        "carried_as": "unresolved_realization",
    },
    "python_ecosystem": {
        "resolved_when_any": [
            {
                "path": "technology.language_constraints",
                "contains": PYTHON_TECHNOLOGY_REF,
            },
            {"path": "build.target_binding_refs", "contains": DEPENDENCY_BINDING},
        ],
        "incompatible_when_any": [
            {
                "path": "technology.language_constraints",
                "contains_a_technology_ref_other_than": PYTHON_TECHNOLOGY_REF,
            },
            {
                "path": "build.target_binding_refs",
                "contains_a_binding_other_than_this_one_whose_source_ir_is": "implementation_ir",
            },
        ],
        "incompatible_result": "incompatible_until_resolved",
        "otherwise": "unknown",
        "unknown_code": "python_ecosystem_unresolved",
        "unknown_owner": "identity.semantic_owner",
        "not_resolved_by": [
            "deployment.artifact_forms",
            "deployment.deployment_unit",
            "distribution.artifact_forms",
            "consumption.public_entry_modes",
        ],
    },
    "distribution_form": {
        "status": "unknown",
        "unknown_code": "artifact_form_vocabulary_unadmitted",
        "unknown_owner": "Quantum-L9/.github",
    },
}
# Selection clauses gated by a single declared path, evaluated in this order.
RC040_PATH_CLAUSES = ("product_kind", "kind_exception")
# Every selection key the evaluator reads; any other clause must be a carried one.
RC040_SELECTION_VOCABULARY = (
    "phase",
    "rule",
    *RC040_PATH_CLAUSES,
    "python_ecosystem",
    "distribution_form",
)
# A binding map key and the kind-exception protected requirement it realizes.
RC040_MAP_REQUIREMENT = {
    "installable_artifact": "installable_artifact",
    "public_programmatic_surface": "public_programmatic_contract",
}
TECHNOLOGY_REF_PREFIX = "technology_capabilities.yaml#"
# ProductTopology field types with no admitted vocabulary: evidence, never a predicate.
RC040_FREE_STRING_TYPES = ("string", "string_list")


def _rc040_dotted(doc: dict, path: str) -> Any:
    node: Any = doc
    for part in path.split("."):
        if not isinstance(node, dict) or part not in node:
            return None
        node = node[part]
    return node


def _rc040_binding(docs: dict[str, dict], binding_id: str) -> dict:
    return next(
        (
            _mapping(b)
            for b in _list(
                _mapping(docs.get("semantics/binding_catalog.yaml")).get("bindings")
            )
            if _mapping(b).get("id") == binding_id
        ),
        {},
    )


def _rc040_selection_form_violations(sel: dict) -> list[str]:
    """Where the declared selection departs from RC040_SELECTION_FORM."""
    got = copy.deepcopy(sel)
    bad = []
    for where, keys in RC040_SELECTION_PROSE.items():
        node = got
        for part in where:
            node = _mapping(node.get(part)) if isinstance(node, dict) else {}
        for key in keys:
            text = node.pop(key, None) if isinstance(node, dict) else None
            if not isinstance(text, str) or not text.strip():
                bad.append(".".join((*where, key)))
    for key in sorted(set(got) | set(RC040_SELECTION_FORM)):
        if got.get(key) != RC040_SELECTION_FORM.get(key):
            bad.append(key)
    return bad


def _rc040_condition(value: Any, condition: Any) -> bool | None:
    """Closed vocabulary of a declared selected_when; None when undeclared."""
    if condition == "absent":
        return value is None
    if condition == "absent_or_empty":
        return value is None or value in ([], {}, "")
    if isinstance(condition, str) and condition.startswith("equals "):
        return value == condition[len("equals ") :]
    return None


def _rc040_predicate(
    topology: dict, pred: dict, bindings: dict[str, dict]
) -> bool | None:
    """Closed vocabulary of a declared ecosystem predicate; None when undeclared."""
    keys = set(pred) - {"path"}
    if not isinstance(pred.get("path"), str) or len(keys) != 1:
        return None
    (op,) = keys
    arg = pred[op]
    items = [
        x for x in _list(_rc040_dotted(topology, pred["path"])) if isinstance(x, str)
    ]
    if op == "contains":
        return arg in items
    if op == "contains_a_technology_ref_other_than":
        return any(x.startswith(TECHNOLOGY_REF_PREFIX) and x != arg for x in items)
    if op == "contains_a_binding_other_than_this_one_whose_source_ir_is":
        return any(
            x != DEPENDENCY_BINDING
            and _mapping(bindings.get(x)).get("source_ir") == arg
            for x in items
        )
    return None


def _rc040_resolve_ref(docs: dict[str, dict], ref: Any) -> Any:
    """Resolve an admitted 'file.yaml#dotted.path' reference; None when it does not."""
    if not isinstance(ref, str) or ref.count("#") != 1:
        return None
    file, path = ref.split("#")
    doc = docs.get(f"semantics/{file}")
    return _rc040_dotted(doc, path) if isinstance(doc, dict) and path else None


def _rc040_carried(
    docs: dict[str, dict], binding: dict
) -> tuple[list[str], str | None]:
    """Requirements the declaration carries as unresolved realizations, never predicates.

    Each carried clause must be grounded: its grounded_in resolves to an admitted list
    of the binding's own product kind that contains its forbidden entry, it reads no
    selection path, and it says why the requirement remains. Returns the carried
    requirements and the first ungrounded clause, if any.
    """
    sel = _mapping(binding.get("selection"))
    kind = _mapping(binding.get("applies_to")).get("product_kind")
    carried = []
    for name, clause in sel.items():
        clause = _mapping(clause)
        if "carried_as" not in clause:
            continue
        forbidden = clause.get("forbidden")
        grounded = _rc040_resolve_ref(docs, clause.get("grounded_in"))
        if (
            clause.get("carried_as") != "unresolved_realization"
            or clause.get("selection_path") != "none"
            or "path" in clause
            or "selected_when" in clause
            or clause.get("grounded_in") != f"product_kinds.yaml#kinds.{kind}.forbidden"
            or not isinstance(grounded, list)
            or forbidden not in grounded
            or not str(clause.get("protected_requirements_remain") or "").strip()
        ):
            return carried, name
        carried.append(f"forbidden:{forbidden}")
    return carried, None


def _rc040_field_type(docs: dict[str, dict], path: Any) -> Any:
    """The admitted ProductTopology field type of a dotted path; None if undeclared."""
    if not isinstance(path, str) or path.count(".") != 1:
        return None
    section, field = path.split(".")
    props = _mapping(
        _mapping(docs.get("semantics/product_topology.schema.yaml")).get("properties")
    )
    return _mapping(_mapping(props.get(section)).get("fields")).get(field)


def _rc040_ungrounded_path(sel: dict, docs: dict[str, dict]) -> str | None:
    """First declared path not grounded in the admitted ProductTopology, if any.

    Every path a selection clause or ecosystem predicate reads must be a declared
    field that is not a free string; the ecosystem unknown owner must be a declared
    semantic_ref field; the non-resolving evidence must be declared, non-empty and
    consist only of free-string fields.
    """
    eco = _mapping(sel.get("python_ecosystem"))
    reads = [_mapping(sel.get(n)).get("path") for n in RC040_PATH_CLAUSES if n in sel]
    reads += [
        _mapping(p).get("path")
        for key in ("resolved_when_any", "incompatible_when_any")
        for p in _list(eco.get(key))
    ]
    for path in reads:
        if _rc040_field_type(docs, path) in (None, *RC040_FREE_STRING_TYPES):
            return str(path)
    if _rc040_field_type(docs, eco.get("unknown_owner")) != "semantic_ref":
        return "python_ecosystem.unknown_owner"
    banned = _list(eco.get("not_resolved_by"))
    if not banned or any(
        _rc040_field_type(docs, p) not in RC040_FREE_STRING_TYPES for p in banned
    ):
        return "python_ecosystem.not_resolved_by"
    return None


def _rc040_select(topology: dict, docs: dict[str, dict]) -> dict[str, Any]:
    """Selection result plus the declaration's carried unresolved realizations.

    Fails closed (result None) unless the declaration is a phase-1 selection whose
    clauses are all in the evaluator's vocabulary and whose paths are grounded in
    the admitted ProductTopology. A carried requirement is added to every outcome
    that is not refused; an ungrounded carried clause fails closed.
    """
    binding = _rc040_binding(docs, DEPENDENCY_BINDING)
    sel = _mapping(binding.get("selection"))
    if sel.get("phase") != "selection":
        return {
            "result": None,
            "code": "selection_phase_not_declared",
            "unresolved": [],
        }
    ungrounded_path = _rc040_ungrounded_path(sel, docs)
    if ungrounded_path:
        return {
            "result": None,
            "code": f"selection_path_ungrounded:{ungrounded_path}",
            "unresolved": [],
        }
    for name, clause in sel.items():
        if name not in RC040_SELECTION_VOCABULARY and "carried_as" not in _mapping(
            clause
        ):
            return {
                "result": None,
                "code": f"selection_clause_undeclared:{name}",
                "unresolved": [],
            }
    got = _rc040_select_clauses(topology, docs)
    carried, ungrounded = _rc040_carried(docs, binding)
    if ungrounded:
        return {"result": None, "code": f"{ungrounded}_ungrounded", "unresolved": []}
    if got.get("result") not in (None, "refused"):
        got["unresolved"] = list(got.get("unresolved") or []) + carried
    return got


def _rc040_select_clauses(topology: dict, docs: dict[str, dict]) -> dict[str, Any]:
    """Evaluate python-dependency-package@1 selection (phase 1) from its declaration.

    Every path, condition, result, code and owner is read from the binding's declared
    selection block in its closed vocabulary; nothing is decided here that the
    declaration does not say. An undeclared condition or a predicate reading a path
    the declaration calls non-resolving yields result None (fail closed). Claims no
    realization.
    """
    binding = _rc040_binding(docs, DEPENDENCY_BINDING)
    bindings = {
        _mapping(b).get("id"): _mapping(b)
        for b in _list(
            _mapping(docs.get("semantics/binding_catalog.yaml")).get("bindings")
        )
    }
    kinds = _mapping(docs.get("semantics/product_kinds.yaml"))
    protected = set(
        _list(_mapping(kinds.get("kind_exception_model")).get("protected_requirements"))
    )
    maps = _mapping(binding.get("maps"))
    mapped = sorted({RC040_MAP_REQUIREMENT.get(k) for k in maps} & protected)
    sel = _mapping(binding.get("selection"))
    out: dict[str, Any] = {"result": None, "code": None, "unresolved": []}
    for name in RC040_PATH_CLAUSES:
        if name not in sel:
            continue
        clause = _mapping(sel[name])
        held = _rc040_condition(
            _rc040_dotted(topology, str(clause.get("path"))),
            clause.get("selected_when"),
        )
        if held is None:
            return {**out, "code": f"{name}_condition_undeclared"}
        if not held:
            remain = (
                mapped
                if str(clause.get("protected_requirements_remain") or "").strip()
                else []
            )
            return {
                **out,
                "result": clause.get("otherwise"),
                "code": name,
                "unresolved": remain,
            }
    eco = _mapping(sel.get("python_ecosystem"))
    banned = set(_list(eco.get("not_resolved_by")))
    resolving = [_mapping(p) for p in _list(eco.get("resolved_when_any"))]
    incompatible = [_mapping(p) for p in _list(eco.get("incompatible_when_any"))]
    if any(p.get("path") in banned for p in resolving + incompatible):
        return {**out, "code": "python_ecosystem_reads_a_non_resolving_path"}
    verdicts = [_rc040_predicate(topology, p, bindings) for p in incompatible]
    if None in verdicts:
        return {**out, "code": "python_ecosystem_predicate_undeclared"}
    if any(verdicts):
        return {
            **out,
            "result": eco.get("incompatible_result"),
            "code": "python_ecosystem_incompatible",
        }
    verdicts = [_rc040_predicate(topology, p, bindings) for p in resolving]
    if None in verdicts:
        return {**out, "code": "python_ecosystem_predicate_undeclared"}
    if not any(verdicts):
        owner_path = eco.get("unknown_owner")
        owner = (
            _rc040_dotted(topology, owner_path) if isinstance(owner_path, str) else None
        )
        if not (isinstance(owner, str) and owner.strip()):
            # A typed unknown has an owner; without one the evaluator fails closed
            # rather than emit an ownerless UNKNOWN (audit F04-1).
            return {**out, "code": "python_ecosystem_unknown_owner_unresolved"}
        return {
            **out,
            "result": eco.get("otherwise"),
            "code": eco.get("unknown_code"),
            "owner": owner,
            "unresolved": mapped,
        }
    unresolved = []
    surfaces = _rc040_dotted(topology, "interfaces.public_programmatic_surfaces")
    lowered = []
    if not surfaces:
        unresolved.append("public_programmatic_contract")
    for entry in _list(surfaces):
        e = _mapping(entry)
        if set(e) != set(IMPL_IR_PPS_ITEM) or not all(
            isinstance(e[k], str) and e[k] for k in IMPL_IR_PPS_ITEM
        ):
            unresolved.append(f"public_programmatic_surface:{e.get('id')}")
        else:
            lowered.append(e)
    installable = maps.get("installable_artifact")
    pyproject_rules = _list(_mapping(bindings.get(PYPROJECT_BINDING)).get("rules"))
    if (
        installable != PYPROJECT_BINDING
        or "applies_only_when_python_ecosystem_is_resolved" not in pyproject_rules
    ):
        unresolved.append("installable_artifact")
    dist = _mapping(sel.get("distribution_form"))
    return {
        **out,
        "result": "selected",
        "public_api_surface": lowered,
        "installable_artifact": installable
        if "installable_artifact" not in unresolved
        else None,
        "distribution_form": {
            "status": dist.get("status"),
            "code": dist.get("unknown_code"),
            "owner": dist.get("unknown_owner"),
        }
        if dist
        else None,
        "unresolved": unresolved,
    }


def _rc040_selection_mutations(w2: dict) -> list[tuple[str, Any]]:
    """Declaration weakenings RC-040 must reject (Quantum-L9/.github#316 audit)."""

    def sel(d):
        return _rc040_binding(d, DEPENDENCY_BINDING)["selection"]

    def gate(d):
        return sel(d)["gate_exposure"]

    return [
        ("phase changed", lambda d: sel(d).update(phase="realization")),
        ("product_kind clause removed", lambda d: sel(d).pop("product_kind")),
        (
            "product_kind selected for service",
            lambda d: sel(d)["product_kind"].update(selected_when="equals service"),
        ),
        (
            "product_kind otherwise selected",
            lambda d: sel(d)["product_kind"].update(otherwise="selected"),
        ),
        ("kind_exception clause removed", lambda d: sel(d).pop("kind_exception")),
        (
            "kind_exception otherwise selected",
            lambda d: sel(d)["kind_exception"].update(otherwise="selected"),
        ),
        (
            "protected requirements no longer kept",
            lambda d: sel(d)["kind_exception"].pop("protected_requirements_remain"),
        ),
        ("gate_exposure clause removed", lambda d: sel(d).pop("gate_exposure")),
        (
            "gate_exposure made a predicate on interfaces.actions",
            lambda d: gate(d).update(selection_path="interfaces.actions"),
        ),
        (
            "ungrounded gate_actions predicate reinstated",
            lambda d: sel(d).update(
                gate_actions={
                    "path": "interfaces.actions",
                    "selected_when": "absent_or_empty",
                    "otherwise": "refused",
                }
            ),
        ),
        (
            "gate_exposure grounded outside the dependency kind's forbidden list",
            lambda d: gate(d).update(
                grounded_in="product_kinds.yaml#kind_exception_model.protected_prohibitions"
            ),
        ),
        (
            "gate_exposure names an entry the forbidden list lacks",
            lambda d: gate(d).update(forbidden="gate_registration"),
        ),
        (
            "gate_exposure no longer carried as unresolved",
            lambda d: gate(d).update(carried_as="satisfied"),
        ),
        (
            "gate_exposure protected requirement no longer kept",
            lambda d: gate(d).pop("protected_requirements_remain"),
        ),
        (
            "ecosystem resolved from a free string",
            lambda d: sel(d)["python_ecosystem"]["resolved_when_any"].append(
                {"path": "deployment.artifact_forms", "contains": "python_package"}
            ),
        ),
        (
            "ecosystem resolution clause removed",
            lambda d: sel(d)["python_ecosystem"].pop("resolved_when_any"),
        ),
        (
            "incompatibility clause removed",
            lambda d: sel(d)["python_ecosystem"].pop("incompatible_when_any"),
        ),
        (
            "incompatible result weakened to selected",
            lambda d: sel(d)["python_ecosystem"].update(incompatible_result="selected"),
        ),
        (
            "unknown ecosystem selected otherwise",
            lambda d: sel(d)["python_ecosystem"].update(otherwise="selected"),
        ),
        (
            "unknown code changed",
            lambda d: sel(d)["python_ecosystem"].update(unknown_code="unknown"),
        ),
        (
            "unknown owner a literal repository, not a declared path",
            lambda d: sel(d)["python_ecosystem"].update(
                unknown_owner=_rc040_dotted(w2, "identity.semantic_owner")
            ),
        ),
        (
            "free strings no longer declared non-resolving",
            lambda d: sel(d)["python_ecosystem"].pop("not_resolved_by"),
        ),
        (
            "distribution_form unknown removed",
            lambda d: sel(d).pop("distribution_form"),
        ),
        (
            "distribution_form owner changed",
            lambda d: sel(d)["distribution_form"].update(
                unknown_owner=_rc040_dotted(w2, "identity.semantic_owner")
            ),
        ),
    ]


# Ruling E-1: the dependency kind forbids implicit_gate_registration
# (product_kinds.yaml:103); no admitted path makes declared interfaces.actions a refusal.
RC040_GATE_RULE = "the_dependency_kinds_forbidden_implicit_gate_registration_stays_an_unresolved_realization_requirement_on_every_outcome_that_is_not_refused"
RC040_UNGROUNDED_GATE_RULE = (
    "a_manifest_declaring_inbound_gate_interface_actions_is_refused_and_never_lowered"
)


def _evaluate_rc040_selection(
    w2: dict,
    docs: dict[str, dict],
    report: Report,
    *,
    pin: bool = True,
    evaluate: bool = True,
) -> int:
    """Declared-form pin and witnesses evaluated from the declaration; returns witnesses.

    pin and evaluate are independent: each negative case must be rejected by each.
    """
    binding = _rc040_binding(docs, DEPENDENCY_BINDING)
    sel = _mapping(binding.get("selection"))
    for where in _rc040_selection_form_violations(sel) if pin else []:
        report.fail(
            "RC-040",
            "semantics/binding_catalog.yaml",
            f"selection.{where}",
            None,
            "declared selection departs from its pinned form",
        )
    for rule in (
        "installable_artifact_is_realized_only_through_exactly_l9_binding_repository_operations_pyproject_at_1_and_only_when_this_bindings_python_ecosystem_predicate_resolves_otherwise_it_is_an_unresolved_realization",
        "selection_is_not_realization_and_no_operational_realization_is_claimed_before_independent_conformance",
    ):
        if rule not in _list(binding.get("rules")):
            report.fail(
                "RC-040",
                "semantics/binding_catalog.yaml",
                DEPENDENCY_BINDING,
                rule[:60],
                "rule missing",
            )

    def w(fn=None):
        d = copy.deepcopy(w2)
        if fn:
            fn(d)
        return d

    py = PYTHON_TECHNOLOGY_REF

    def lang(*refs):
        return lambda d: d.setdefault("technology", {}).update(
            language_constraints=list(refs)
        )

    def both(*fns):
        def go(d):
            for f in fns:
                f(d)

        return go

    def surface(**kv):
        return lambda d: d["interfaces"]["public_programmatic_surfaces"][0].update(kv)

    if not evaluate:
        return 0
    witness_entry = w2["interfaces"]["public_programmatic_surfaces"][0]
    w2_owner = _rc040_dotted(w2, "identity.semantic_owner")
    cases = [
        (
            "W2 as relayed: ecosystem unresolved",
            w(),
            {
                "result": "unknown",
                "code": "python_ecosystem_unresolved",
                "owner": w2_owner,
                "unresolved": [
                    "installable_artifact",
                    "public_programmatic_contract",
                    "forbidden:implicit_gate_registration",
                ],
            },
        ),
        (
            "W2 as relayed, semantic owner changed: the owner follows the declared path",
            w(
                lambda d: d["identity"].update(
                    semantic_owner="Quantum-L9/witness-owner"
                )
            ),
            {"result": "unknown", "owner": "Quantum-L9/witness-owner"},
        ),
        (
            "W2 + free-string python evidence only: still unknown",
            w(
                lambda d: d.setdefault("deployment", {}).update(
                    artifact_forms=["python_package"]
                )
            ),
            {"result": "unknown", "code": "python_ecosystem_unresolved"},
        ),
        (
            "W2 + python language constraint",
            w(lang(py)),
            {
                "result": "selected",
                "public_api_surface": [witness_entry],
                "installable_artifact": PYPROJECT_BINDING,
                "distribution_form": {
                    "status": "unknown",
                    "code": "artifact_form_vocabulary_unadmitted",
                    "owner": "Quantum-L9/.github",
                },
                "unresolved": ["forbidden:implicit_gate_registration"],
            },
        ),
        (
            "W2 + explicit target binding",
            w(lambda d: d["build"].update(target_binding_refs=[DEPENDENCY_BINDING])),
            {
                "result": "selected",
                "unresolved": ["forbidden:implicit_gate_registration"],
            },
        ),
        (
            "non-Python language constraint",
            w(lang("technology_capabilities.yaml#technologies[typescript]")),
            {
                "result": "incompatible_until_resolved",
                "unresolved": ["forbidden:implicit_gate_registration"],
            },
        ),
        (
            "other implementation target binding",
            w(
                both(
                    lang(py),
                    lambda d: d["build"].update(
                        target_binding_refs=["l9.binding/python-gate-node@1"]
                    ),
                )
            ),
            {"result": "incompatible_until_resolved"},
        ),
        (
            "interface actions declared: not a Gate predicate, gate prohibition carried",
            w(
                both(
                    lang(py),
                    lambda d: d["interfaces"].update(
                        actions=[{"action_ref": "l9.cognitive-runtime.action/x"}]
                    ),
                )
            ),
            {
                "result": "selected",
                "code": None,
                "unresolved": ["forbidden:implicit_gate_registration"],
            },
        ),
        (
            "hosted-Memory exception keeps its requirements",
            w(
                both(
                    lang(py),
                    lambda d: d["product"].update(
                        kind_exception_ref="l9.product-kind-exception/memory-hosted-service@1"
                    ),
                )
            ),
            {
                "result": "not_selected",
                "code": "kind_exception",
                "unresolved": [
                    "installable_artifact",
                    "public_programmatic_contract",
                    "forbidden:implicit_gate_registration",
                ],
            },
        ),
        (
            "unresolved public API: contract_ref missing",
            w(
                both(
                    lang(py),
                    lambda d: d["interfaces"]["public_programmatic_surfaces"][0].pop(
                        "contract_ref"
                    ),
                )
            ),
            {
                "result": "selected",
                "public_api_surface": [],
                "unresolved": [
                    "public_programmatic_surface:mission_demand",
                    "forbidden:implicit_gate_registration",
                ],
            },
        ),
        (
            "unresolved public API: undeclared key",
            w(both(lang(py), surface(implementation_ref="src/x.py"))),
            {
                "result": "selected",
                "public_api_surface": [],
                "unresolved": [
                    "public_programmatic_surface:mission_demand",
                    "forbidden:implicit_gate_registration",
                ],
            },
        ),
        (
            "no public API declared",
            w(
                both(
                    lang(py),
                    lambda d: d["interfaces"].pop("public_programmatic_surfaces"),
                )
            ),
            {
                "result": "selected",
                "unresolved": [
                    "public_programmatic_contract",
                    "forbidden:implicit_gate_registration",
                ],
            },
        ),
        (
            "node kind refused",
            w(both(lang(py), lambda d: d["product"].update(kind="node"))),
            {"result": "refused", "code": "product_kind", "unresolved": []},
        ),
        (
            "service kind refused",
            w(both(lang(py), lambda d: d["product"].update(kind="service"))),
            {"result": "refused", "code": "product_kind", "unresolved": []},
        ),
    ]
    for label, topo, want in cases:
        got = _rc040_select(topo, docs)
        bad = {k: (got.get(k), v) for k, v in want.items() if got.get(k) != v}
        if bad:
            report.fail(
                "RC-040", RC040_W2, "selection witness", label, f"got/expected {bad}"
            )
    # installable_artifact must not resolve without the pyproject ecosystem rule
    probe = copy.deepcopy(docs)
    for b in _list(
        _mapping(probe.get("semantics/binding_catalog.yaml")).get("bindings")
    ):
        if _mapping(b).get("id") == PYPROJECT_BINDING and (
            "applies_only_when_python_ecosystem_is_resolved" in _list(b.get("rules"))
        ):
            b["rules"].remove("applies_only_when_python_ecosystem_is_resolved")
    if "installable_artifact" not in _rc040_select(w(lang(py)), probe)["unresolved"]:
        report.fail(
            "RC-040",
            "semantics/binding_catalog.yaml",
            PYPROJECT_BINDING,
            "ecosystem rule",
            "installable_artifact resolved without the pyproject ecosystem rule",
        )
    return len(cases)


def check_rc040_selection(root: Path, docs: dict[str, dict], report: Report) -> None:
    """RC-040 selection clause: the declared selection, evaluated over the W2 relay."""
    before = len(report.failures)
    path = root / RC040_W2
    if not path.is_file() or sha256_file(path) != RC040_W2_SHA256:
        report.fail(
            "RC-040",
            RC040_W2,
            "sha256",
            None,
            "W2 witness relay missing or not byte-exact",
        )
        return
    w2 = yaml.safe_load(path.read_text(encoding="utf-8"))
    witnesses = _evaluate_rc040_selection(w2, docs, report)
    if len(report.failures) != before:
        return
    rejected = 0
    for label, fn in _rc040_selection_mutations(w2):
        d = copy.deepcopy(docs)
        fn(d)
        missed = []
        for mode, flags in (
            ("pinned form", {"evaluate": False}),
            ("evaluation", {"pin": False}),
        ):
            probe = Report()
            _evaluate_rc040_selection(w2, d, probe, **flags)
            if not probe.failures:
                missed.append(mode)
        if missed:
            report.fail(
                "RC-040",
                VALIDATOR_PATH,
                "selection negative case",
                label,
                f"mutation was accepted by the {' and the '.join(missed)}",
            )
        else:
            rejected += 1
    if len(report.failures) == before:
        report.ok(
            "RC-040",
            f"{DEPENDENCY_BINDING} selection (phase 1) is evaluated from its declared selection block (paths, "
            "conditions, results, codes and owners, in a closed vocabulary; a predicate over a declared "
            "non-resolving path fails closed) and the declaration is pinned to its expected form; over the "
            f"byte-exact Cog W2 witness relay ({RC040_W2_SHA256[:12]}): W2 as relayed is a typed unknown "
            "python_ecosystem_unresolved owned by its declared semantic owner (its python_package/python_api "
            "strings are not admitted vocabulary); with a declared python language constraint or explicit target "
            "binding it is selected, its public surface lowers exactly and installable_artifact resolves only "
            f"through {PYPROJECT_BINDING}; Gate exposure is not a selection predicate: the dependency kind's forbidden "
            "implicit_gate_registration is carried as an unresolved realization on every outcome not refused; "
            f"{witnesses} witnesses hold; {rejected} selection-declaration negative "
            "cases rejected, each by the pinned form and by the evaluation independently; no realization claimed",
        )


def _evaluate_rc040(docs: dict[str, dict], report: Report) -> None:
    v1 = _mapping(docs.get(IMPL_IR_V1))
    v2 = _mapping(docs.get(IMPL_IR_V2))
    if _rc034_digest(v1) != IMPL_IR_V1_DIGEST:
        report.fail(
            "RC-040",
            IMPL_IR_V1,
            "digest",
            _rc034_digest(v1)[:16],
            "implementation-ir@1 changed in place",
        )
    if not v2:
        report.fail(
            "RC-040",
            IMPL_IR_V2,
            "file",
            None,
            "implementation-ir@2 missing or unparsable",
        )
        return
    got = copy.deepcopy(v2)
    got.pop("purpose", None)
    co_prose = _mapping(got.get("dispositions")).pop(IMPL_IR_CONSUMER_OWNED, None)
    if not str(co_prose or "").strip():
        report.fail(
            "RC-040",
            IMPL_IR_V2,
            f"dispositions.{IMPL_IR_CONSUMER_OWNED}",
            None,
            "consumer_owned disposition is not defined",
        )
    witness = _mapping(got.pop("witness", None))
    for key in ("representation_loss", "source", "item_shape"):
        if not str(witness.get(key) or "").strip():
            report.fail(
                "RC-040",
                IMPL_IR_V2,
                f"witness.{key}",
                None,
                "representation-loss witness incomplete",
            )
    expected = _rc040_expected_v2(v1)
    if _rc034_digest(got) != _rc034_digest(expected):
        diff = sorted(
            k for k in set(got) | set(expected) if got.get(k) != expected.get(k)
        )
        report.fail(
            "RC-040",
            IMPL_IR_V2,
            "contract",
            diff,
            "v2 must be v1 plus only the witness-derived public_programmatic_surfaces and its preservation rule",
        )
    required = _list(
        _mapping(_mapping(v2.get("properties")).get("interfaces")).get("required")
    )
    if "public_programmatic_surfaces" in required:
        report.fail(
            "RC-040",
            IMPL_IR_V2,
            "interfaces.required",
            required,
            "public_programmatic_surfaces is optional",
        )
    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("artifact_schemas")
    )
    if listed.count("implementation_ir_v2.schema.yaml") != 1:
        report.fail(
            "RC-040", IMPL_IR_V2, "artifact_schemas", None, "not listed exactly once"
        )
    catalog = _mapping(docs.get("semantics/ir_catalog.yaml"))
    irs = [_mapping(e) for e in _list(catalog.get("irs"))]
    rec = [e for e in irs if e.get("id") == "l9.implementation-ir/v2"]
    if len(rec) != 1 or rec[0].get("semantic_class") != "implementation_ir":
        report.fail(
            "RC-040",
            "semantics/ir_catalog.yaml",
            "irs",
            "l9.implementation-ir/v2",
            "exactly one implementation_ir record required",
        )
    transitions = [_mapping(t) for t in _list(catalog.get("allowed_transitions"))]
    for src, dst, ops, extra in IMPL_IR_V2_TRANSITIONS:
        hits = [
            t
            for t in transitions
            if t.get("from") == src
            and t.get("to") == dst
            and t.get("operations") == ops
            and t.get("requires_additional_inputs") == extra
        ]
        if len(hits) != 1:
            report.fail(
                "RC-040",
                "semantics/ir_catalog.yaml",
                "allowed_transitions",
                f"{src} -> {dst}",
                "transition missing or not exact",
            )
    v2_edges = [
        t
        for t in transitions
        if "l9.implementation-ir/v2" in (t.get("from"), t.get("to"))
    ]
    if len(v2_edges) != len(IMPL_IR_V2_TRANSITIONS):
        report.fail(
            "RC-040",
            "semantics/ir_catalog.yaml",
            "allowed_transitions",
            len(v2_edges),
            "unexpected implementation-ir/v2 transition",
        )
    bindings = [
        _mapping(b)
        for b in _list(
            _mapping(docs.get("semantics/binding_catalog.yaml")).get("bindings")
        )
    ]
    found = [b for b in bindings if b.get("id") == DEPENDENCY_BINDING]
    path = "semantics/binding_catalog.yaml"
    if len(found) != 1:
        report.fail(
            "RC-040",
            path,
            "bindings",
            DEPENDENCY_BINDING,
            "exactly one record required",
        )
        return
    b = found[0]
    kinds = _list(
        _mapping(
            _mapping(docs.get("semantics/product_kinds.yaml")).get("catalog_status")
        ).get("admitted_kinds")
    )
    target = _mapping(b.get("target"))
    maps = _mapping(b.get("maps"))
    rules = [str(r) for r in _list(b.get("rules"))]
    checks = [
        (
            b.get("class") == "target"
            and b.get("source_ir") == "implementation_ir"
            and b.get("target_ir") == "target_ir",
            "class/source_ir/target_ir",
        ),
        (
            b.get("applies_to") == {"product_kind": "dependency"},
            "applies_to must be exactly product_kind dependency",
        ),
        ("dependency" in kinds, "dependency is not an admitted product kind"),
        (
            target.get("technology") == "python"
            and "transport_technology" not in target,
            "python target with no transport technology",
        ),
        (
            rules[:1]
            == [
                "consumes_only_l9_implementation_ir_v2_lowered_from_a_manifest_satisfying_the_resolved_manifest_gate"
            ],
            "first rule must bind v2",
        ),
        (
            maps.get("public_programmatic_surface") == "package_public_api_surface",
            "public surface map",
        ),
        (
            not {
                "composition_root",
                "inbound_interface_action",
                "consequential_operation",
            }
            & set(maps),
            "no Gate or composition-root map",
        ),
        (
            any(x.get("id") == maps.get("installable_artifact") for x in bindings),
            "installable_artifact names no binding",
        ),
        (
            RC040_GATE_RULE in rules,
            "implicit_gate_registration kept as an unresolved realization requirement",
        ),
        (
            RC040_UNGROUNDED_GATE_RULE not in rules,
            (
                "ungrounded inbound-gate-actions refusal (ruling E-1: product_kinds.yaml:103 "
                "forbids implicit_gate_registration, not declaring interfaces.actions)"
            ),
        ),
        (
            "emits_no_gate_sdk_transport_gate_registration_or_constellation_runtime_identity"
            in rules,
            "no Gate SDK emission",
        ),
        (
            "unresolved_contract_port_adapter_or_implementation_ref_fails_closed"
            in rules,
            "fail-closed rule",
        ),
        (
            RC040_LIFECYCLE_RULE in rules,
            "consumer-owned process lifecycle declaration (grounds composition-root consumer_owned)",
        ),
    ]
    for ok, what in checks:
        if not ok:
            report.fail(
                "RC-040",
                path,
                DEPENDENCY_BINDING,
                what,
                "dependency target binding contract violated",
            )


def check_rc040(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc040(docs, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        fn(d)
        return d

    def pps(d):
        return d[IMPL_IR_V2]["properties"]["interfaces"]["properties"][
            "public_programmatic_surfaces"
        ]["items"]

    def binding(d):
        return next(
            b
            for b in d["semantics/binding_catalog.yaml"]["bindings"]
            if b.get("id") == DEPENDENCY_BINDING
        )

    def root(d):
        return d[IMPL_IR_V2]["properties"]["composition"]["properties"]["root"][
            "properties"
        ]

    cases = [
        ("@1 edited in place", lambda d: d[IMPL_IR_V1]["semantic_rules"].append("x")),
        (
            "invented implementation_ref",
            lambda d: pps(d)["properties"].update(
                implementation_ref={"type": "string"}
            ),
        ),
        ("item field dropped", lambda d: pps(d)["required"].remove("contract_ref")),
        (
            "made required",
            lambda d: d[IMPL_IR_V2]["properties"]["interfaces"]["required"].append(
                "public_programmatic_surfaces"
            ),
        ),
        (
            "preservation rule removed",
            lambda d: d[IMPL_IR_V2]["semantic_rules"].remove(IMPL_IR_PRESERVATION_RULE),
        ),
        (
            "v1 field changed in v2",
            lambda d: d[IMPL_IR_V2]["required"].remove("adapters"),
        ),
        ("witness missing", lambda d: d[IMPL_IR_V2].pop("witness")),
        (
            "wrong const",
            lambda d: d[IMPL_IR_V2]["properties"]["schema"].update(
                const="l9.implementation-ir/v1"
            ),
        ),
        (
            "unlisted schema",
            lambda d: d["semantics/generic_compiler_manifest.yaml"]["requires"][
                "artifact_schemas"
            ].remove("implementation_ir_v2.schema.yaml"),
        ),
        (
            "transition dropped",
            lambda d: d["semantics/ir_catalog.yaml"]["allowed_transitions"].pop(),
        ),
        (
            "grounded gate rule dropped",
            lambda d: binding(d)["rules"].remove(RC040_GATE_RULE),
        ),
        (
            "ungrounded inbound-gate-actions rule reinstated",
            lambda d: binding(d)["rules"].append(RC040_UNGROUNDED_GATE_RULE),
        ),
        (
            "binding applies to node",
            lambda d: binding(d).update(applies_to={"product_kind": "node"}),
        ),
        (
            "binding gains gate transport",
            lambda d: binding(d)["target"].update(transport_technology="gate-sdk"),
        ),
        (
            "binding composition root",
            lambda d: binding(d)["maps"].update(composition_root="x"),
        ),
        ("binding consumes v1", lambda d: binding(d)["rules"].pop(0)),
        (
            "dependency kind unadmitted",
            lambda d: d["semantics/product_kinds.yaml"]["catalog_status"][
                "admitted_kinds"
            ].remove("dependency"),
        ),
        (
            "consumer_owned removed from the composition root",
            lambda d: root(d)["disposition"]["enum"].remove(IMPL_IR_CONSUMER_OWNED),
        ),
        (
            "consumer_owned added to a port disposition",
            lambda d: d[IMPL_IR_V2]["properties"]["ports"]["items"]["properties"][
                "disposition"
            ]["enum"].append(IMPL_IR_CONSUMER_OWNED),
        ),
        ("composition root reason dropped", lambda d: root(d).pop("reason")),
        ("composition root owner_ref dropped", lambda d: root(d).pop("owner_ref")),
        (
            "consumer_owned disposition undefined",
            lambda d: d[IMPL_IR_V2]["dispositions"].pop(IMPL_IR_CONSUMER_OWNED),
        ),
        (
            "lifecycle condition removed",
            lambda d: d[IMPL_IR_V2]["semantic_rules"].remove(IMPL_IR_CO_LIFECYCLE_RULE),
        ),
        (
            "reason requirement removed",
            lambda d: d[IMPL_IR_V2]["semantic_rules"].remove(IMPL_IR_CO_REASON_RULE),
        ),
        (
            "closed disposition rule reverted",
            lambda d: d[IMPL_IR_V2]["semantic_rules"].remove(IMPL_IR_DISPOSITION_RULE),
        ),
        (
            "binding drops the consumer-owned lifecycle",
            lambda d: binding(d)["rules"].remove(RC040_LIFECYCLE_RULE),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc040(m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-040",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-040",
            "implementation-ir@2 is @1 (byte-pinned) plus the witness-derived optional "
            "interfaces.public_programmatic_surfaces {id, capability_ref, contract_ref} and its exact-preservation "
            "rule, plus the composition-root disposition consumer_owned with its optional reason/owner_ref and three "
            f"rules (declared revision, #305 option A); {DEPENDENCY_BINDING} consumes v2 for product kind dependency only and refuses Gate realization "
            f"(phase 2; no realization claimed); {rejected} negative cases rejected",
        )


def composition_root_violations(
    ir: dict, docs: dict[str, dict]
) -> list[tuple[str, str]]:
    """The implementation-ir@2 composition-root rules decidable from one document.

    Reads only target.binding_ref, composition.root and every other
    disposition. Each violation is (exact semantic_rules string, message).
    """
    out: list[tuple[str, str]] = []
    root = _mapping(_mapping(ir.get("composition")).get("root"))
    disp = root.get("disposition")
    node: object = docs.get(IMPL_IR_V2)
    for key in (
        "properties",
        "composition",
        "properties",
        "root",
        "properties",
        "disposition",
    ):
        node = _mapping(node).get(key)
    allowed = _list(_mapping(node).get("enum"))
    if disp not in allowed:
        out.append((IMPL_IR_DISPOSITION_RULE, f"composition root disposition {disp!r}"))

    def walk(node: object, at: str) -> None:
        if isinstance(node, dict):
            for k, v in node.items():
                here = f"{at}.{k}" if at else str(k)
                if (
                    k == "disposition"
                    and v == IMPL_IR_CONSUMER_OWNED
                    and here != "composition.root.disposition"
                ):
                    out.append(
                        (
                            IMPL_IR_DISPOSITION_RULE,
                            f"{here} is consumer_owned outside the composition root",
                        )
                    )
                walk(v, here)
        elif isinstance(node, list):
            for i, v in enumerate(node):
                walk(v, f"{at}[{i}]")

    walk(ir, "")
    has_reason = isinstance(root.get("reason"), str) and bool(root["reason"].strip())
    has_owner = isinstance(root.get("owner_ref"), str) and bool(
        root["owner_ref"].strip()
    )
    if disp == IMPL_IR_CONSUMER_OWNED:
        ref = _mapping(ir.get("target")).get("binding_ref")
        hits = [
            _mapping(b)
            for b in _list(
                _mapping(docs.get("semantics/binding_catalog.yaml")).get("bindings")
            )
            if _mapping(b).get("id") == ref
        ]
        if len(hits) != 1 or RC040_LIFECYCLE_RULE not in [
            str(r) for r in _list(hits[0].get("rules"))
        ]:
            out.append(
                (
                    IMPL_IR_CO_LIFECYCLE_RULE,
                    f"target binding {ref!r} declares no consumer-owned process lifecycle",
                )
            )
        if not (has_reason or has_owner):
            out.append((IMPL_IR_CO_REASON_RULE, "no non-empty reason and no owner_ref"))
        for key in ("reason", "owner_ref"):
            if key in root and not isinstance(root[key], str):
                out.append((IMPL_IR_CO_REASON_RULE, f"{key} is not a string"))
    elif "reason" in root or "owner_ref" in root:
        out.append(
            (
                IMPL_IR_CO_PLACEMENT_RULE,
                f"reason or owner_ref on a {disp!r} composition root",
            )
        )
    return out


def check_rc040_composition_root(
    root: Path, docs: dict[str, dict], report: Report
) -> None:
    """RC-040 composition-root clause: positive and negative fragments."""
    before = len(report.failures)
    base = root / RC040_CR_FIXTURES
    files = sorted(base.glob("*.yaml")) if base.is_dir() else []
    if not files:
        report.fail(
            "RC-040",
            RC040_CR_FIXTURES,
            "fixtures",
            None,
            "no composition-root fixtures",
        )
        return
    accepted = refused = 0
    for f in files:
        rel = f.relative_to(root).as_posix()
        doc = _mapping(yaml.safe_load(f.read_text(encoding="utf-8")))
        expect = doc.get("expect")
        got = composition_root_violations(_mapping(doc.get("implementation_ir")), docs)
        rules = sorted({r for r, _ in got})
        if expect == "accept":
            if got:
                report.fail(
                    "RC-040", rel, "positive fixture", rules, "valid fragment refused"
                )
            else:
                accepted += 1
        elif expect in (
            IMPL_IR_DISPOSITION_RULE,
            *IMPL_IR_CO_RULES,
        ):
            if rules == [expect]:
                refused += 1
            else:
                report.fail(
                    "RC-040",
                    rel,
                    "negative fixture",
                    rules,
                    f"expected refusal by exactly {expect}",
                )
        else:
            report.fail(
                "RC-040", rel, "expect", expect, "not accept or a governing rule"
            )
    covered = {
        _mapping(yaml.safe_load(f.read_text(encoding="utf-8"))).get("expect")
        for f in files
    }
    for rule in (IMPL_IR_DISPOSITION_RULE, *IMPL_IR_CO_RULES, "accept"):
        if rule not in covered:
            report.fail(
                "RC-040", RC040_CR_FIXTURES, "coverage", rule, "no fixture exercises it"
            )
    if len(report.failures) == before:
        report.ok(
            "RC-040",
            f"composition-root consumer_owned (#305 option A): {accepted} positive fragments accepted and "
            f"{refused} negative fragments each refused by exactly the rule it names, under {RC040_CR_FIXTURES}; "
            "consumer_owned is refused under a target binding that declares no consumer-owned process lifecycle, "
            "without a non-empty reason or owner_ref, and on any disposition other than the composition root",
        )


# RC-041 (scu-2026-12, Quantum-L9/.github#306, decision OWN-1 (b); lifecycle
# phase 1 declaration, phase 2 contract). l9.schema/harness-surface@2 is @1 plus
# the optional data_files (product-relative paths the harness reads) and three
# rules: one document-decidable path rule (RC-035 fixtures falsify it) and two
# realization rules owned by the runner (existence, no symlink, outside the
# harness root, raw-bytes sha256: phase 3) and the compiler (emit only declared
# files: phase 2). No digest is declared, so the declaration never stands in for
# phase-3 proof. @1 stays byte-pinned.
HARNESS_V1 = "semantics/harness_surface.schema.yaml"
HARNESS_V2 = "semantics/harness_surface_v2.schema.yaml"
# Canonical-JSON sha256 of harness_surface.schema.yaml as admitted.
HARNESS_V1_DIGEST = "a0c6ed8922cb845962e799835c824c5068d7b8c2a25b927a9e4668c453d5ce09"
HARNESS_V2_RULES = (
    "data_files_are_unique_repository_relative_posix_paths_that_name_a_file_and_never_escape_the_repository",
    "every_data_file_names_an_existing_regular_product_file_that_is_not_a_symlink_lies_outside_the_harness_root_and_is_bound_by_the_sha256_of_its_raw_bytes_at_realization",
    "only_declared_data_files_are_emitted_and_no_data_file_is_inferred",
)
HARNESS_V2_FREE_TEXT = ("purpose", "witness", "entries", "enforcement")


def _rc041_expected(v1: dict) -> dict:
    exp = copy.deepcopy(v1)
    exp["artifact_id"] = "l9.schema/harness-surface@2"
    exp["successor_of"] = "l9.schema/harness-surface@1"
    _mapping(exp.get("canonical_source"))["artifact"] = "harness_surface_v2.schema.yaml"
    props = _mapping(exp.get("properties"))
    _mapping(props.get("schema"))["const"] = "l9.harness-surface/v2"
    props["data_files"] = {"type": "array", "items": {"type": "string"}}
    exp["semantic_rules"] = list(_list(exp.get("semantic_rules"))) + list(
        HARNESS_V2_RULES
    )
    for key in HARNESS_V2_FREE_TEXT:
        exp.pop(key, None)
    return exp


def _evaluate_rc041(docs: dict[str, dict], report: Report) -> None:
    v1 = _mapping(docs.get(HARNESS_V1))
    v2 = _mapping(docs.get(HARNESS_V2))
    if _rc034_digest(v1) != HARNESS_V1_DIGEST:
        report.fail(
            "RC-041",
            HARNESS_V1,
            "digest",
            _rc034_digest(v1)[:16],
            "harness-surface@1 changed in place",
        )
    if not v2:
        report.fail(
            "RC-041",
            HARNESS_V2,
            "file",
            None,
            "harness-surface@2 missing or unparsable",
        )
        return
    witness = _mapping(v2.get("witness"))
    for key in ("representation_loss", "source", "phases"):
        if not str(witness.get(key) or "").strip():
            report.fail(
                "RC-041",
                HARNESS_V2,
                f"witness.{key}",
                None,
                "representation-loss witness incomplete",
            )
    if not str(_mapping(v2.get("entries")).get("data_files") or "").strip():
        report.fail(
            "RC-041",
            HARNESS_V2,
            "entries.data_files",
            None,
            "data_files entry undocumented",
        )
    got = copy.deepcopy(v2)
    for key in HARNESS_V2_FREE_TEXT:
        got.pop(key, None)
    exp = _rc041_expected(v1)
    if _rc034_digest(got) != _rc034_digest(exp):
        diff = sorted(k for k in set(got) | set(exp) if got.get(k) != exp.get(k))
        report.fail(
            "RC-041",
            HARNESS_V2,
            "contract",
            diff,
            "v2 must be v1 plus only the optional data_files and its three rules",
        )
    if _mapping(v1.get("entries")) != {
        k: v for k, v in _mapping(v2.get("entries")).items() if k != "data_files"
    }:
        report.fail(
            "RC-041", HARNESS_V2, "entries", None, "v1 entry documentation changed"
        )
    if "data_files" in _list(v2.get("required")):
        report.fail("RC-041", HARNESS_V2, "required", None, "data_files is optional")
    rec = [
        _mapping(e)
        for e in _list(_mapping(docs.get("semantics/ir_catalog.yaml")).get("irs"))
        if _mapping(e).get("id") == "l9.harness-surface/v2"
    ]
    if len(rec) != 1 or rec[0].get("semantic_class") != "harness_surface":
        report.fail(
            "RC-041",
            "semantics/ir_catalog.yaml",
            "irs",
            "l9.harness-surface/v2",
            "exactly one harness_surface record required",
        )


def check_rc041(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc041(docs, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        fn(d)
        return d

    cases = [
        ("@1 edited in place", lambda d: d[HARNESS_V1]["semantic_rules"].append("x")),
        (
            "digest declared",
            lambda d: d[HARNESS_V2]["properties"]["data_files"].update(
                items={"type": "object", "required": ["path", "sha256"]}
            ),
        ),
        ("made required", lambda d: d[HARNESS_V2]["required"].append("data_files")),
        (
            "realization rule dropped",
            lambda d: d[HARNESS_V2]["semantic_rules"].remove(HARNESS_V2_RULES[1]),
        ),
        (
            "inference allowed",
            lambda d: d[HARNESS_V2]["semantic_rules"].remove(HARNESS_V2_RULES[2]),
        ),
        (
            "v1 field changed",
            lambda d: d[HARNESS_V2]["properties"]["harness_controls"]["items"][
                "required"
            ].remove("implementation_ref"),
        ),
        ("witness missing", lambda d: d[HARNESS_V2].pop("witness")),
        (
            "wrong const",
            lambda d: d[HARNESS_V2]["properties"]["schema"].update(
                const="l9.harness-surface/v1"
            ),
        ),
        (
            "ir record missing",
            lambda d: d["semantics/ir_catalog.yaml"]["irs"].__setitem__(
                slice(None),
                [
                    e
                    for e in d["semantics/ir_catalog.yaml"]["irs"]
                    if e.get("id") != "l9.harness-surface/v2"
                ],
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc041(m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-041",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-041",
            "harness-surface@2 is @1 (byte-pinned) plus the optional data_files paths and three rules: the path rule "
            "(RC-035 fixtures), runner-owned existence/symlink/harness-root/raw-bytes-digest binding (phase 3) and "
            f"compiler-owned emission of only declared files (phase 2); no digest is declared; {rejected} negative "
            "cases rejected",
        )


# RC-048 (Quantum-L9/.github#304, operator decision CNV-18 option A, 2026-12-10;
# lifecycle phase 1 input contract). l9.schema/fixture-ir@2 is @1 plus exactly one
# optional property, idempotency_key {type: string}, in each of the four Gate
# invocation-context descriptors (given step, when, when.steps[], expect.observations[]).
# No rule, requirement or enforcement changes, no default is declared, and @1 stays
# byte-pinned. Free text that may differ: purpose, witness, harness.context and
# interim_law_input.follow_up; every other harness and interim_law_input entry is
# compared exactly.
FIXTURE_V1 = "semantics/fixture_ir.schema.yaml"
FIXTURE_V2 = "semantics/fixture_ir_v2.schema.yaml"
# Canonical-JSON sha256 of fixture_ir.schema.yaml as admitted (v3.44.0, ADR-041).
FIXTURE_V1_DIGEST = "60ca32af6efd5aa8f4cf55d25da60d2c9f1dc5d70822868fc69d61cf8ea77cee"
FIXTURE_V1_CONTEXT_TERMS = (
    "tenant_ref",
    "principal_ref",
    "authorization_ref",
    "budget_ms",
)
FIXTURE_V2_CONTEXT_TERM = "idempotency_key"
FIXTURE_CONTEXT_DESCRIPTORS = 4


def _rc048_context_descriptors(node: object, out: list) -> None:
    """Collect every ``context`` object descriptor, in document order."""
    if isinstance(node, dict):
        for key, value in node.items():
            if (
                key == "context"
                and isinstance(value, dict)
                and value.get("type") == "object"
                and isinstance(value.get("properties"), dict)
            ):
                out.append(value)
            _rc048_context_descriptors(value, out)
    elif isinstance(node, list):
        for item in node:
            _rc048_context_descriptors(item, out)


def _rc048_strip(doc: dict) -> dict:
    got = copy.deepcopy(doc)
    for key in ("purpose", "witness"):
        got.pop(key, None)
    _mapping(got.get("harness")).pop("context", None)
    _mapping(got.get("interim_law_input")).pop("follow_up", None)
    return got


def _rc048_expected(v1: dict) -> dict:
    exp = copy.deepcopy(v1)
    exp["artifact_id"] = "l9.schema/fixture-ir@2"
    exp["successor_of"] = "l9.schema/fixture-ir@1"
    _mapping(exp.get("canonical_source"))["artifact"] = "fixture_ir_v2.schema.yaml"
    _mapping(_mapping(exp.get("properties")).get("schema"))["const"] = (
        "l9.fixture-ir/v2"
    )
    found: list = []
    _rc048_context_descriptors(exp.get("properties"), found)
    for descriptor in found:
        descriptor["properties"][FIXTURE_V2_CONTEXT_TERM] = {"type": "string"}
    return _rc048_strip(exp)


def _evaluate_rc048(docs: dict[str, dict], report: Report) -> None:
    v1 = _mapping(docs.get(FIXTURE_V1))
    v2 = _mapping(docs.get(FIXTURE_V2))
    if _rc034_digest(v1) != FIXTURE_V1_DIGEST:
        report.fail(
            "RC-048",
            FIXTURE_V1,
            "digest",
            _rc034_digest(v1)[:16],
            "fixture-ir@1 changed in place",
        )
    v1_contexts: list = []
    _rc048_context_descriptors(v1.get("properties"), v1_contexts)
    if len(v1_contexts) != FIXTURE_CONTEXT_DESCRIPTORS or any(
        tuple(c["properties"]) != FIXTURE_V1_CONTEXT_TERMS for c in v1_contexts
    ):
        report.fail(
            "RC-048",
            FIXTURE_V1,
            "context",
            len(v1_contexts),
            "expected four v1 Gate invocation-context descriptors",
        )
    if not v2:
        report.fail(
            "RC-048", FIXTURE_V2, "file", None, "fixture-ir@2 missing or unparsable"
        )
        return
    witness = _mapping(v2.get("witness"))
    for key in ("representation_loss", "source", "phases"):
        if not str(witness.get(key) or "").strip():
            report.fail(
                "RC-048",
                FIXTURE_V2,
                f"witness.{key}",
                None,
                "representation-loss witness incomplete",
            )
    if FIXTURE_V2_CONTEXT_TERM not in str(
        _mapping(v2.get("harness")).get("context") or ""
    ):
        report.fail(
            "RC-048",
            FIXTURE_V2,
            "harness.context",
            None,
            "idempotency_key meaning undocumented",
        )
    v2_contexts: list = []
    _rc048_context_descriptors(v2.get("properties"), v2_contexts)
    for descriptor in v2_contexts:
        if FIXTURE_V2_CONTEXT_TERM in _list(descriptor.get("required")):
            report.fail(
                "RC-048",
                FIXTURE_V2,
                "context.required",
                FIXTURE_V2_CONTEXT_TERM,
                "idempotency_key is optional",
            )
    got = _rc048_strip(v2)
    exp = _rc048_expected(v1)
    if _rc034_digest(got) != _rc034_digest(exp):
        diff = sorted(k for k in set(got) | set(exp) if got.get(k) != exp.get(k))
        report.fail(
            "RC-048",
            FIXTURE_V2,
            "contract",
            diff,
            "v2 must be v1 plus only the optional context idempotency_key",
        )
    rec = [
        _mapping(e)
        for e in _list(_mapping(docs.get("semantics/ir_catalog.yaml")).get("irs"))
        if _mapping(e).get("id") == "l9.fixture-ir/v2"
    ]
    if len(rec) != 1 or rec[0].get("semantic_class") != "fixture_ir":
        report.fail(
            "RC-048",
            "semantics/ir_catalog.yaml",
            "irs",
            "l9.fixture-ir/v2",
            "exactly one fixture_ir record required",
        )


def check_rc048(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc048(docs, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        fn(d)
        return d

    def v2_contexts(d: dict) -> list:
        out: list = []
        _rc048_context_descriptors(d[FIXTURE_V2]["properties"], out)
        return out

    cases = [
        ("@1 edited in place", lambda d: d[FIXTURE_V1]["semantic_rules"].append("x")),
        (
            "made required",
            lambda d: v2_contexts(d)[0]["required"].append(FIXTURE_V2_CONTEXT_TERM),
        ),
        (
            "missing from one descriptor",
            lambda d: v2_contexts(d)[3]["properties"].pop(FIXTURE_V2_CONTEXT_TERM),
        ),
        (
            "typed as a reference",
            lambda d: v2_contexts(d)[1]["properties"].update(
                {FIXTURE_V2_CONTEXT_TERM: {"type": "semantic_ref"}}
            ),
        ),
        (
            "second term added",
            lambda d: v2_contexts(d)[2]["properties"].update(
                transport_trace={"type": "string"}
            ),
        ),
        ("new rule", lambda d: d[FIXTURE_V2]["semantic_rules"].append("x")),
        (
            "v1 field changed",
            lambda d: d[FIXTURE_V2]["required"].remove("provenance"),
        ),
        (
            "harness entry changed",
            lambda d: d[FIXTURE_V2]["harness"].update(observations="x"),
        ),
        ("witness missing", lambda d: d[FIXTURE_V2].pop("witness")),
        (
            "wrong const",
            lambda d: d[FIXTURE_V2]["properties"]["schema"].update(
                const="l9.fixture-ir/v1"
            ),
        ),
        (
            "ir record missing",
            lambda d: d["semantics/ir_catalog.yaml"]["irs"].__setitem__(
                slice(None),
                [
                    e
                    for e in d["semantics/ir_catalog.yaml"]["irs"]
                    if e.get("id") != "l9.fixture-ir/v2"
                ],
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc048(m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-048",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-048",
            "fixture-ir@2 is @1 (byte-pinned) plus only the optional string idempotency_key in each of the four Gate "
            "invocation-context descriptors; no rule, requirement, default or enforcement change; "
            f"{rejected} negative cases rejected",
        )


# RC-049 (cg-drain-12-16 lane LAW-IR-ADMIT; Founder answers MC-A-MI-D1 = 1 and
# MC-A-MI-D2 = 1; candidate Quantum-L9/.github#418). l9.schema/law-ir@1 completes the
# declared l9.law-ir/v1 (ir_catalog.yaml). It is a canonical profile-less IR schema
# listed once under requires.artifact_schemas, whose const is that IR id and whose
# semantic rules are enforced by logic-sat/v1, the Stage 7 (laws) solver. That solver
# is realized only through one validation binding of family LocalSATBinding, and no
# required capability of it may claim a value without a recorded fact basis, so the
# binding stays incompatible_until_resolved until cited and qualified. The reference
# suite scripts/law_ir.py runs over ops/fixtures/law-ir/ and every case must pass.
RC049_SCHEMA = "semantics/law_ir.schema.yaml"
RC049_ARTIFACT = "l9.schema/law-ir@1"
RC049_IR = "l9.law-ir/v1"
RC049_SOLVER = "logic-sat/v1"
RC049_STAGE = "laws"
RC049_FAMILY = "LocalSATBinding"
RC049_FIXTURES = "ops/fixtures/law-ir"
RC049_NARROWABLE = ("PASS", "FAIL")
RC049_GUARD_RULE = "the_binding_may_only_narrow_a_law_ir_result_to_unknown_and_never_reinterprets_sat_unsat_or_a_verdict"
# Keys through which a binding would restate the meaning law_ir.schema.yaml fixes.
RC049_REINTERPRETING_KEYS = frozenset(
    {
        "sat_means",
        "unsat_means",
        "verdicts",
        "query_kinds",
        "law_result",
        "result_overrides",
    }
)


def _rc049_reinterpretations(node: object, where: str, out: list[str]) -> None:
    """Collect every location where a binding restates SAT, UNSAT or verdict meaning."""
    if isinstance(node, dict):
        for key, value in node.items():
            here = f"{where}.{key}"
            if key in RC049_REINTERPRETING_KEYS:
                out.append(here)
            _rc049_reinterpretations(value, here, out)
    elif isinstance(node, list):
        for i, item in enumerate(node):
            _rc049_reinterpretations(item, f"{where}[{i}]", out)


def _rc049_problems(docs: dict[str, dict]) -> list[tuple[str, str, object, str]]:
    """Registration problems as (path, field, value, message); empty when closed."""
    out: list[tuple[str, str, object, str]] = []
    schema = _mapping(docs.get(RC049_SCHEMA))
    if not schema:
        return [(RC049_SCHEMA, "file", None, "law-IR schema missing or unparsable")]
    for field, want in (
        ("schema", "l9.schema-definition/v1"),
        ("canonical", True),
        ("artifact_id", RC049_ARTIFACT),
    ):
        if schema.get(field) != want:
            out.append((RC049_SCHEMA, field, schema.get(field), f"expected {want!r}"))
    if _mapping(schema.get("authority")).get("authority_class") != "canonical":
        out.append(
            (
                RC049_SCHEMA,
                "authority.authority_class",
                _mapping(schema.get("authority")).get("authority_class"),
                "expected 'canonical'",
            )
        )
    if "candidate" in schema:
        out.append(
            (
                RC049_SCHEMA,
                "candidate",
                "present",
                "an admitted schema carries no candidate block",
            )
        )
    const = _mapping(_mapping(_mapping(schema.get("properties")).get("schema"))).get(
        "const"
    )
    if const != RC049_IR:
        out.append(
            (RC049_SCHEMA, "properties.schema.const", const, f"expected {RC049_IR}")
        )
    governed = _mapping(schema.get("governed_by"))
    if "projection_profile_ref" in governed or "composition_profile_ref" in governed:
        out.append(
            (
                RC049_SCHEMA,
                "governed_by",
                governed,
                "an IR schema names no governing profile",
            )
        )
    contracts = {
        _mapping(e).get("id")
        for e in _list(_mapping(docs.get("semantics/contracts.yaml")).get("contracts"))
    }
    refs = _list(governed.get("contracts"))
    if not refs or any(r not in contracts for r in refs):
        out.append(
            (
                RC049_SCHEMA,
                "governed_by.contracts",
                refs,
                "missing or undefined contract",
            )
        )
    enforcement = str(_mapping(schema.get("enforcement")).get("semantic_rules") or "")
    if not enforcement.startswith(RC049_SOLVER):
        out.append(
            (
                RC049_SCHEMA,
                "enforcement.semantic_rules",
                enforcement[:60],
                f"must name {RC049_SOLVER}",
            )
        )

    irs = [
        _mapping(e)
        for e in _list(_mapping(docs.get("semantics/ir_catalog.yaml")).get("irs"))
        if _mapping(e).get("id") == RC049_IR
    ]
    if (
        len(irs) != 1
        or irs[0].get("schema") != RC049_ARTIFACT
        or irs[0].get("semantic_class") != "law_ir"
    ):
        out.append(
            (
                "semantics/ir_catalog.yaml",
                "irs[l9.law-ir/v1].schema",
                [e.get("schema") for e in irs],
                f"exactly one {RC049_IR} entry with semantic_class law_ir and schema {RC049_ARTIFACT}",
            )
        )

    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("artifact_schemas")
    )
    if listed.count("law_ir.schema.yaml") != 1:
        out.append(
            (
                "semantics/generic_compiler_manifest.yaml",
                "requires.artifact_schemas",
                listed.count("law_ir.schema.yaml"),
                "law_ir.schema.yaml not listed exactly once",
            )
        )

    solvers = [
        _mapping(e)
        for e in _list(
            _mapping(docs.get("semantics/solver_catalog.yaml")).get("solvers")
        )
        if _mapping(e).get("id") == RC049_SOLVER
    ]
    if (
        len(solvers) != 1
        or solvers[0].get("stage") != RC049_STAGE
        or "law_ir" not in _list(solvers[0].get("handles"))
    ):
        out.append(
            (
                "semantics/solver_catalog.yaml",
                "solvers[logic-sat/v1]",
                len(solvers),
                f"exactly one {RC049_SOLVER} at stage {RC049_STAGE} handling law_ir",
            )
        )

    catalog = _mapping(docs.get("semantics/binding_catalog.yaml"))
    if RC049_FAMILY not in _list(catalog.get("validation_binding_families")):
        out.append(
            (
                "semantics/binding_catalog.yaml",
                "validation_binding_families",
                RC049_FAMILY,
                "family not declared",
            )
        )
    if (
        _mapping(catalog.get("compatibility")).get("unknown_capability")
        != "incompatible_until_resolved"
    ):
        out.append(
            (
                "semantics/binding_catalog.yaml",
                "compatibility.unknown_capability",
                _mapping(catalog.get("compatibility")).get("unknown_capability"),
                "expected incompatible_until_resolved",
            )
        )
    sat = [
        _mapping(b)
        for b in _list(catalog.get("bindings"))
        if _mapping(b).get("solver_ref") == RC049_SOLVER
    ]
    path = "semantics/binding_catalog.yaml#bindings"
    if len(sat) != 1:
        out.append(
            (
                path,
                "solver_ref",
                len(sat),
                f"exactly one binding realizes {RC049_SOLVER}",
            )
        )
        return out
    b = sat[0]
    for field, want in (
        ("class", "validation"),
        ("family", RC049_FAMILY),
        ("stage", RC049_STAGE),
        ("source_ir", "law_ir"),
        ("schema_ref", RC049_ARTIFACT),
    ):
        if b.get(field) != want:
            out.append(
                (path, f"{b.get('id')}.{field}", b.get(field), f"expected {want!r}")
            )
    if (
        _mapping(_mapping(b.get("provider")).get("semantic_ownership")).get("implied")
        is not False
    ):
        out.append(
            (
                path,
                f"{b.get('id')}.provider.semantic_ownership.implied",
                None,
                "must be false",
            )
        )
    # Q4 guard (law_ir.schema.yaml result_mapping.binding_guard): the binding takes the
    # result mapping by reference and may only narrow a result to UNKNOWN.
    encoding = _mapping(b.get("encoding"))
    if not str(encoding.get("result_mapping") or "").startswith(
        "law_ir.schema.yaml#result_mapping"
    ):
        out.append(
            (
                path,
                f"{b.get('id')}.encoding.result_mapping",
                encoding.get("result_mapping"),
                "must take law_ir.schema.yaml#result_mapping by reference",
            )
        )
    narrowing = encoding.get("result_narrowing", [])
    if not isinstance(narrowing, list):
        out.append(
            (path, f"{b.get('id')}.encoding.result_narrowing", narrowing, "not a list")
        )
        narrowing = []
    for entry in narrowing:
        entry = _mapping(entry)
        if entry.get("to") != "UNKNOWN" or entry.get("from") not in RC049_NARROWABLE:
            out.append(
                (
                    path,
                    f"{b.get('id')}.encoding.result_narrowing",
                    entry,
                    (
                        "a binding may only narrow PASS or FAIL to UNKNOWN; it never upgrades "
                        "UNKNOWN or flips a verdict"
                    ),
                )
            )
    found: list[str] = []
    _rc049_reinterpretations(b, "", found)
    for where in found:
        out.append(
            (
                path,
                f"{b.get('id')}{where}",
                where.rsplit(".", 1)[-1],
                "a binding never states its own SAT, UNSAT or verdict meanings",
            )
        )
    if RC049_GUARD_RULE not in _list(b.get("rules")):
        out.append((path, f"{b.get('id')}.rules", None, f"{RC049_GUARD_RULE} missing"))
    caps = _mapping(b.get("required_capabilities"))
    if not caps:
        out.append(
            (
                path,
                f"{b.get('id')}.required_capabilities",
                None,
                "no required capability declared",
            )
        )
    for name, cap in caps.items():
        cap = _mapping(cap)
        if cap.get("status") != "unknown" and cap.get("fact_basis") in (None, "none"):
            out.append(
                (
                    path,
                    f"{b.get('id')}.required_capabilities.{name}",
                    cap.get("status"),
                    "a capability value needs a recorded fact basis; uncited it stays unknown",
                )
            )
    if "provider_does_not_become_semantic_owner" not in _list(b.get("rules")):
        out.append(
            (
                path,
                f"{b.get('id')}.rules",
                None,
                "provider_does_not_become_semantic_owner missing",
            )
        )

    stage = [
        _mapping(s)
        for p in _list(
            _mapping(docs.get("semantics/compilation_profiles.yaml")).get("profiles")
        )
        if _mapping(p).get("id") == "l9.compilation/product-build@1"
        for s in _list(_mapping(p).get("stages"))
        if _mapping(s).get("id") == RC049_STAGE
    ]
    if (
        len(stage) != 1
        or _mapping(stage[0].get("validation")).get("solver_ref") != RC049_SOLVER
    ):
        out.append(
            (
                "semantics/compilation_profiles.yaml",
                "l9.compilation/product-build@1.stages[laws].validation.solver_ref",
                len(stage),
                f"Stage 7 must declare {RC049_SOLVER}",
            )
        )
    return out


def check_rc049(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    for path, field, value, message in _rc049_problems(docs):
        report.fail("RC-049", path, field, value, message)
    if len(report.failures) != before:
        return

    # Negative controls: each mutation of an otherwise closed registration must be rejected.
    def first_sat_binding(d: dict) -> dict:
        return next(
            b
            for b in d["semantics/binding_catalog.yaml"]["bindings"]
            if b.get("solver_ref") == RC049_SOLVER
        )

    mutations = {
        "schema not canonical": lambda d: d[RC049_SCHEMA].__setitem__(
            "canonical", False
        ),
        "candidate authority class": lambda d: d[RC049_SCHEMA]["authority"].__setitem__(
            "authority_class", "candidate"
        ),
        "ir_catalog schema dropped": lambda d: next(
            e for e in d["semantics/ir_catalog.yaml"]["irs"] if e.get("id") == RC049_IR
        ).pop("schema"),
        "manifest omits schema": lambda d: d[
            "semantics/generic_compiler_manifest.yaml"
        ]["requires"]["artifact_schemas"].remove("law_ir.schema.yaml"),
        "uncited capability claimed": lambda d: first_sat_binding(d)[
            "required_capabilities"
        ]["decides_qf_lia_bounded"].__setitem__("status", "supported"),
        "binding class target": lambda d: first_sat_binding(d).__setitem__(
            "class", "target"
        ),
        "provider owns semantics": lambda d: first_sat_binding(d)["provider"][
            "semantic_ownership"
        ].__setitem__("implied", True),
        # Q4 guard (F-418-7): a binding that upgrades UNKNOWN or flips a verdict is refused.
        "binding upgrades UNKNOWN to PASS": lambda d: first_sat_binding(d)[
            "encoding"
        ].__setitem__("result_narrowing", [{"from": "UNKNOWN", "to": "PASS"}]),
        "binding flips FAIL to PASS": lambda d: first_sat_binding(d)[
            "encoding"
        ].__setitem__("result_narrowing", [{"from": "FAIL", "to": "PASS"}]),
        "binding flips PASS to FAIL": lambda d: first_sat_binding(d)[
            "encoding"
        ].__setitem__("result_narrowing", [{"from": "PASS", "to": "FAIL"}]),
        "binding restates UNSAT meaning": lambda d: first_sat_binding(d)[
            "encoding"
        ].__setitem__("unsat_means", "UNSAT is PASS for bounded_reachability"),
        "binding replaces the result mapping": lambda d: first_sat_binding(d)[
            "encoding"
        ].__setitem__("result_mapping", "SAT is PASS for every query kind"),
        "binding drops the guard rule": lambda d: first_sat_binding(d)["rules"].remove(
            RC049_GUARD_RULE
        ),
    }
    rejected = 0
    for label, mutate in mutations.items():
        d = copy.deepcopy(docs)
        try:
            mutate(d)
        except (KeyError, StopIteration, ValueError) as exc:
            report.fail(
                "RC-049",
                RC049_SCHEMA,
                "negative case",
                label,
                f"mutation could not apply: {exc}",
            )
            continue
        if _rc049_problems(d):
            rejected += 1
        else:
            report.fail(
                "RC-049", RC049_SCHEMA, "negative case", label, "mutation was accepted"
            )
    # Positive control: narrowing PASS or FAIL to UNKNOWN is the one permitted change.
    d = copy.deepcopy(docs)
    first_sat_binding(d)["encoding"]["result_narrowing"] = [
        {"from": "PASS", "to": "UNKNOWN"},
        {"from": "FAIL", "to": "UNKNOWN"},
    ]
    if _rc049_problems(d):
        report.fail(
            "RC-049",
            RC049_SCHEMA,
            "positive case",
            "narrow to UNKNOWN",
            "a narrowing to UNKNOWN was refused",
        )

    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import law_ir
    finally:
        sys.path.pop(0)
    try:
        passes, failures = law_ir.run_suite(root / RC049_FIXTURES, root / RC049_SCHEMA)
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        report.fail(
            "RC-049",
            RC049_FIXTURES,
            "suite",
            type(exc).__name__,
            f"suite could not run: {exc}",
        )
        return
    for line in failures:
        report.fail("RC-049", RC049_FIXTURES, "suite", line[:80], line)
    if not passes:
        report.fail("RC-049", RC049_FIXTURES, "suite", 0, "suite reported no case")
    if len(report.failures) == before:
        report.ok(
            "RC-049",
            f"{RC049_ARTIFACT} is a canonical profile-less IR schema for {RC049_IR}, listed once under "
            f"artifact_schemas and named by ir_catalog; {RC049_SOLVER} (stage {RC049_STAGE}) is realized only "
            f"through one validation binding of family {RC049_FAMILY} whose capabilities claim nothing uncited; "
            f"{rejected} negative registration cases rejected; law-IR suite {len(passes)} passed, 0 failed",
        )


# RC-052 (ADR-055). l9.schema/structural-requirements-ir@1 completes the declared
# l9.structural-requirements-ir/v1 with a closed constraint grammar, and
# l9.binding/json-schema-2020-12@2 maps every construct of that grammar, and nothing
# else, to an enforcing JSON Schema 2020-12 keyword. @1 of the binding keeps its bytes.
# The grammar tables of the schema, the reference validator and the binding are compared
# as sets, so a construct added to one of them alone fails. The one format pattern is
# decided against the calendar and the clock. Most of @2 and of the schema is prose that no
# relation can judge, so both are pinned by digest beside @1: a pin moves only with a reviewed
# change of the text. The reference suite scripts/structural_requirements_ir.py
# runs over ops/fixtures/structural-requirements-ir/ and every case must pass.
RC052_SCHEMA = "semantics/structural_requirements_ir.schema.yaml"
RC052_ARTIFACT = "l9.schema/structural-requirements-ir@1"
RC052_IR = "l9.structural-requirements-ir/v1"
RC052_CLASS = "structural_requirements_ir"
RC052_FIXTURES = "ops/fixtures/structural-requirements-ir"
RC052_BINDINGS = "semantics/binding_catalog.yaml"
RC052_BINDING_V1 = "l9.binding/json-schema-2020-12@1"
RC052_BINDING_V2 = "l9.binding/json-schema-2020-12@2"
# Canonical-JSON sha256 of the @1 binding entry as admitted.
RC052_BINDING_V1_DIGEST = (
    "a0279a5809793228c8ee571cc4feadc55e70f642e3854b8705d0f628ef6769de"
)
# The same of the @2 entry and of the whole schema artifact, moved only with their text.
RC052_BINDING_V2_DIGEST = (
    "d2ce371b9a0bbcf9fa3a30728cf88a0f976bfce093a7a498d6021819ac031bf1"
)
RC052_SCHEMA_DIGEST = "e6192b891229aad836fcec887f9d0af4a7fe4d00f777eb30b6669703159c6690"
# The statements each prose block of @2 makes; a missing one leaves a question open.
RC052_STATEMENTS = {
    "value_rendering": {
        "source_form",
        "shape",
        "definition",
        "pattern",
        "literal_and_bound",
    },
    "document": {"root", "$schema", "$id", "$comment", "order"},
    "observation": {
        "input",
        "absent_keyword",
        "ignored",
        "identity",
        "unmapped",
        "result",
    },
}
RC052_MAPS = {
    "min_length": "minLength",
    "max_length": "maxLength",
    "pattern": "pattern",
    "format": "pattern",
    "minimum": "minimum",
    "maximum": "maximum",
    "exclusive_minimum": "exclusiveMinimum",
    "exclusive_maximum": "exclusiveMaximum",
    "properties": "properties",
    "required": "required",
    "additional_properties": "additionalProperties",
    "property_names": "propertyNames",
    "min_properties": "minProperties",
    "max_properties": "maxProperties",
    "items": "items",
    "min_items": "minItems",
    "max_items": "maxItems",
    "unique_items": "uniqueItems",
    "const": "const",
    "enum": "enum",
    "definition": "$ref",
    "definitions": "$defs",
    "all_of": "allOf",
    "any_of": "anyOf",
    "one_of": "oneOf",
    "not": "not",
    "when": "if",
    "then": "then",
    "else": "else",
}
RC052_END_OF_INPUT = r"(?![\s\S])"
RC052_IGNORABLE = frozenset(
    {
        "$comment",
        "title",
        "description",
        "default",
        "examples",
        "deprecated",
        "readOnly",
        "writeOnly",
    }
)
RC052_RULES = frozenset(
    {
        "required_contract_field_maps_to_required_json_schema_field",
        "enum_maps_to_enum",
        "unknown_semantic_type_fails_closed",
        "binding_does_not_invent_field_type",
        "every_constraint_of_the_source_is_emitted_as_an_enforcing_keyword",
        "no_source_construct_is_preserved_only_as_metadata",
        "no_emitted_keyword_adds_a_constraint_the_source_does_not_state",
        "format_is_never_emitted_because_2020_12_defines_it_as_an_annotation_unless_the_format_assertion_vocabulary_is_active",
        "a_format_outside_format_map_is_refused_as_format_not_exactly_enforceable",
        "provenance_is_a_digest_reference_and_never_an_equivalence_input",
        "an_observed_schema_is_judged_only_by_its_enforcing_keywords",
        "a_source_with_unresolved_entries_is_refused_and_never_rendered_because_its_schema_would_be_weaker_than_its_contract",
        "one_source_has_exactly_one_rendering",
    }
)


def _rc052_date_time_errors(text: str) -> list[str]:
    """Strings the date-time pattern decides differently from the calendar and the clock."""
    # The pattern ends in the one end-of-input anchor its rendering replaces.
    if not text.endswith("$"):
        return ["pattern does not end at the end of input"]
    rendered = re.compile(text[:-1] + RC052_END_OF_INPUT)

    def leap(year: int) -> bool:
        return year % 4 == 0 and (year % 100 != 0 or year % 400 == 0)

    want: dict[str, bool] = {}
    for year in (0, 1, 4, 1900, 1999, 2000, 2023, 2024, 2100, 2400, 9999):
        lengths = [31, 29 if leap(year) else 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
        for month in range(14):
            for day in range(33):
                real = 1 <= month <= 12 and 1 <= day <= lengths[month - 1]
                want[f"{year:04}-{month:02}-{day:02}T00:00:00Z"] = real
    for year in range(10000):
        want[f"{year:04}-02-29T00:00:00Z"] = leap(year)
    for hour in range(26):
        for minute in range(70):
            real = hour < 24 and minute < 60
            want[f"2024-02-29T{hour:02}:{minute:02}:00Z"] = real
            for sign in "+-":
                offset = f"{sign}{hour:02}:{minute:02}"
                want[f"2024-02-29T00:00:00{offset}"] = real
    for minute in range(60):
        for second in range(70):
            want[f"2024-02-29T12:{minute:02}:{second:02}Z"] = second < 60
    good = "2024-02-29T23:59:59"
    for tail in ("Z", "z", ".0Z", ".123456789012Z", "-00:00"):
        want[good + tail] = True
    want[good.replace("T", "t") + "Z"] = True
    for tail in ("", ".Z", "Z\n", "ZZ", "+0000", "+00", " Z", ",5Z"):
        want[good + tail] = False
    want.update(
        dict.fromkeys(
            (
                "2016-12-31T23:59:60Z",
                "2024-02-29 23:59:59Z",
                " 2024-02-29T23:59:59Z",
                "24-02-29T23:59:59Z",
                "\u0662024-02-29T23:59:59Z",
            ),
            False,
        )
    )
    return [s for s, ok in want.items() if bool(rendered.search(s)) is not ok]


def _rc052_problems(
    docs: dict[str, dict], reference: Any
) -> list[tuple[str, str, object, str]]:
    """Every relation RC-052 states, without the pins."""
    schema = _mapping(docs.get(RC052_SCHEMA))
    if not schema:
        return [(RC052_SCHEMA, "file", None, "schema missing or unparsable")]
    out: list[tuple[str, str, object, str]] = []

    def need(ok: bool, path: str, field: str, value: object, why: str) -> None:
        if not ok:
            out.append((path, field, value, why))

    for field, want in (
        ("schema", "l9.schema-definition/v1"),
        ("canonical", True),
        ("artifact_id", RC052_ARTIFACT),
    ):
        got = schema.get(field)
        need(got == want, RC052_SCHEMA, field, got, f"expected {want!r}")
    const = _mapping(_mapping(schema.get("properties")).get("schema")).get("const")
    need(const == RC052_IR, RC052_SCHEMA, "properties.schema.const", const, RC052_IR)
    governed = _mapping(schema.get("governed_by"))
    known = {
        _mapping(c).get("id")
        for c in _list(_mapping(docs.get("semantics/contracts.yaml")).get("contracts"))
    }
    refs = _list(governed.get("contracts"))
    need(
        set(governed) == {"contracts"} and bool(refs) and set(refs) <= known,
        RC052_SCHEMA,
        "governed_by",
        governed,
        "an IR schema names defined contracts and no profile",
    )
    manifest = _mapping(docs.get("semantics/generic_compiler_manifest.yaml"))
    listed = _list(_mapping(manifest.get("requires")).get("artifact_schemas"))
    count = listed.count(Path(RC052_SCHEMA).name)
    need(
        count == 1,
        "semantics/generic_compiler_manifest.yaml",
        "requires.artifact_schemas",
        count,
        "schema not listed exactly once",
    )
    catalog = _mapping(docs.get("semantics/ir_catalog.yaml"))
    irs = [_mapping(e) for e in _list(catalog.get("irs"))]
    entry = [
        (e.get("semantic_class"), e.get("schema"))
        for e in irs
        if e.get("id") == RC052_IR
    ]
    need(
        entry == [(RC052_CLASS, RC052_ARTIFACT)],
        "semantics/ir_catalog.yaml",
        f"irs[{RC052_IR}]",
        entry,
        "exactly one entry that names this schema",
    )
    moves = [_mapping(t) for t in _list(catalog.get("allowed_transitions"))]
    need(
        {
            "from": "l9.contract-ir/v1",
            "to": RC052_IR,
            "operations": ["derivation"],
        }
        in moves,
        "semantics/ir_catalog.yaml",
        "allowed_transitions",
        RC052_IR,
        "the transition every document's provenance names is not admitted",
    )
    # enforcement.semantic_rules is UNKNOWN because no stage consumes this IR.
    consumed = RC052_CLASS in json.dumps(
        docs.get("semantics/compilation_profiles.yaml"), default=str
    )
    enforcement = str(_mapping(schema.get("enforcement")).get("semantic_rules") or "")
    need(
        enforcement.startswith("UNKNOWN") is not consumed,
        RC052_SCHEMA,
        "enforcement.semantic_rules",
        enforcement[:40],
        "a stage consumes this IR iff its solver is named",
    )

    # The grammar, stated three times: schema text, reference validator, binding.
    grammar = _mapping(schema.get("grammar"))
    types = _mapping(grammar.get("semantic_types"))
    stated = {
        str(name): tuple(_list(_mapping(t).get("constraints")))
        for name, t in types.items()
    }
    for field, got, want in (
        ("grammar.semantic_types", stated, reference.TYPE_CONSTRAINTS),
        (
            "grammar.semantic_types.always_stated",
            {
                n: tuple(_list(_mapping(t).get("always_stated")))
                for n, t in types.items()
                if _mapping(t).get("always_stated")
            },
            reference.ALWAYS_STATED,
        ),
        (
            "grammar.node_kinds",
            set(_mapping(grammar.get("node_kinds"))),
            set(reference.NODE_KINDS),
        ),
        (
            "grammar.constraints",
            set(_mapping(grammar.get("constraints"))),
            {c for names in reference.TYPE_CONSTRAINTS.values() for c in names},
        ),
        (
            "grammar.formats",
            set(_mapping(grammar.get("formats"))),
            set(reference.FORMATS),
        ),
        (
            "unresolved_reasons",
            set(_mapping(schema.get("unresolved_reasons"))),
            set(reference.UNRESOLVED_REASONS),
        ),
    ):
        need(
            got == want,
            RC052_SCHEMA,
            field,
            str(got)[:80],
            "differs from the reference validator",
        )

    bindings = [
        _mapping(b) for b in _list(_mapping(docs.get(RC052_BINDINGS)).get("bindings"))
    ]
    v1 = [b for b in bindings if b.get("id") == RC052_BINDING_V1]
    v2 = [b for b in bindings if b.get("id") == RC052_BINDING_V2]
    successors = [b for b in bindings if b.get("successor_of") == RC052_BINDING_V1]
    need(
        len(v1) == len(v2) == len(successors) == 1 and successors == v2,
        RC052_BINDINGS,
        "bindings",
        [len(v1), len(v2), len(successors)],
        "exactly one @1 and one @2, its only successor",
    )
    if out:
        return out
    old, new = v1[0], v2[0]

    def bind(ok: bool, field: str, value: object, why: str) -> None:
        need(ok, RC052_BINDINGS, f"{RC052_BINDING_V2}.{field}", value, why)

    for field in ("class", "source_ir", "target_ir", "target", "schema_uri"):
        bind(new.get(field) == old.get(field), field, new.get(field), "differs from @1")
    bind(
        new.get("schema_ref") == RC052_ARTIFACT,
        "schema_ref",
        new.get("schema_ref"),
        RC052_ARTIFACT,
    )
    type_map = _mapping(new.get("semantic_type_map"))
    bind(
        type_map
        == {**_mapping(old.get("semantic_type_map")), "null": {"type": "null"}},
        "semantic_type_map",
        sorted(map(str, type_map)),
        "must be the @1 map plus null",
    )
    bind(set(type_map) == set(types), "semantic_type_map", None, "must map every type")
    maps = _mapping(new.get("maps"))
    bind(
        set(maps) == reference.grammar_constructs(),
        "maps",
        sorted(set(maps) ^ reference.grammar_constructs()),
        "must map every construct of the grammar and nothing else",
    )
    bind(
        maps == RC052_MAPS,
        "maps",
        sorted(k for k in maps if maps[k] != RC052_MAPS.get(k)),
        "maps a construct to a keyword that does not enforce it",
    )
    formats = _mapping(new.get("format_map"))
    bind(
        set(formats) == set(reference.FORMATS),
        "format_map",
        sorted(formats),
        "must map every format",
    )
    for name, text in formats.items():
        why = reference.pattern_problem(text) if isinstance(text, str) else "not text"
        errors = [why] if why else _rc052_date_time_errors(text)
        bind(not errors, f"format_map.{name}", errors[:3], "is not the format exactly")
    rendering = str(_mapping(new.get("value_rendering")).get("pattern") or "")
    bind(
        RC052_END_OF_INPUT in rendering,
        "value_rendering.pattern",
        rendering[:40],
        "must state how the end of input is rendered",
    )
    for block, statements in RC052_STATEMENTS.items():
        made = {k for k, v in _mapping(new.get(block)).items() if v}
        bind(made == statements, block, sorted(made ^ statements), "statements differ")
    ignored = _list(_mapping(new.get("observation")).get("ignored"))
    bind(
        set(ignored) <= RC052_IGNORABLE,
        "observation.ignored",
        sorted(set(ignored) - RC052_IGNORABLE),
        "ignores a keyword that can enforce",
    )
    bind(
        frozenset(_list(new.get("rules"))) == RC052_RULES,
        "rules",
        sorted(set(_list(new.get("rules"))) ^ RC052_RULES),
        "rule set differs",
    )
    return out


def _rc052_unpinned(docs: dict[str, dict]) -> list[tuple[str, str, object, str]]:
    """The pinned texts that are not the ones pinned."""
    entries = {
        _mapping(entry).get("id"): entry
        for entry in _list(_mapping(docs.get(RC052_BINDINGS)).get("bindings"))
    }
    return [
        (path, field, got[:16], "is not the pinned text")
        for path, field, text, pin in (
            (
                RC052_BINDINGS,
                RC052_BINDING_V1,
                entries.get(RC052_BINDING_V1),
                RC052_BINDING_V1_DIGEST,
            ),
            (
                RC052_BINDINGS,
                RC052_BINDING_V2,
                entries.get(RC052_BINDING_V2),
                RC052_BINDING_V2_DIGEST,
            ),
            (RC052_SCHEMA, "digest", docs.get(RC052_SCHEMA), RC052_SCHEMA_DIGEST),
        )
        if (got := _rc034_digest(text)) != pin
    ]


def check_rc052(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import structural_requirements_ir as reference
    finally:
        sys.path.pop(0)
    for path, field, value, why in _rc052_problems(docs, reference):
        report.fail("RC-052", path, field, value, why)
    for path, field, value, why in _rc052_unpinned(docs):
        report.fail("RC-052", path, field, value, why)
    if len(report.failures) != before:
        return

    # Negative controls run on the relations alone, so none is rejected by a pin.
    def binding(d: dict) -> dict:
        return next(
            b for b in d[RC052_BINDINGS]["bindings"] if b["id"] == RC052_BINDING_V2
        )

    def ir(d: dict) -> dict:
        irs = d["semantics/ir_catalog.yaml"]["irs"]
        return next(e for e in irs if e["id"] == RC052_IR)

    def date_time(d: dict, old: str, new: str) -> None:
        formats = binding(d)["format_map"]
        name = next(iter(formats))
        if old not in formats[name]:
            raise ValueError(old)
        formats[name] = formats[name].replace(old, new)

    mutations = {
        "IR names no schema": lambda d: ir(d).pop("schema"),
        "manifest omits the schema": lambda d: d[
            "semantics/generic_compiler_manifest.yaml"
        ]["requires"]["artifact_schemas"].remove(Path(RC052_SCHEMA).name),
        "schema governs a profile": lambda d: d[RC052_SCHEMA]["governed_by"].update(
            projection_profile_ref="l9.projection/x@1"
        ),
        "solver claimed though no stage consumes the IR": lambda d: d[RC052_SCHEMA][
            "enforcement"
        ].update(semantic_rules="contract-semantic/v1"),
        "construct added to the schema alone": lambda d: d[RC052_SCHEMA]["grammar"][
            "constraints"
        ].update(multiple_of="Integer literal."),
        "type loses a constraint": lambda d: d[RC052_SCHEMA]["grammar"][
            "semantic_types"
        ]["string"]["constraints"].remove("pattern"),
        "openness gains a default": lambda d: d[RC052_SCHEMA]["grammar"][
            "semantic_types"
        ]["object"]["always_stated"].remove("additional_properties"),
        "construct left unmapped": lambda d: binding(d)["maps"].pop(
            "additional_properties"
        ),
        "construct kept only as metadata": lambda d: binding(d)["maps"].update(
            unique_items="$comment"
        ),
        "construct mapped to a weaker keyword": lambda d: binding(d)["maps"].update(
            one_of="anyOf"
        ),
        "keyword mapped from nothing": lambda d: binding(d)["maps"].update(
            multiple_of="multipleOf"
        ),
        "format emitted as an annotation": lambda d: binding(d)["maps"].update(
            format="format"
        ),
        "type map weakened": lambda d: binding(d)["semantic_type_map"]["reference"].pop(
            "minLength"
        ),
        "format without a pattern": lambda d: binding(d)["format_map"].update(
            date="full-date"
        ),
        "date-time accepts a leap second": lambda d: date_time(
            d, ":[0-5][0-9](?:\\.", ":(?:[0-5][0-9]|60)(?:\\."
        ),
        "date-time accepts seconds 61 to 69": lambda d: date_time(
            d, ":[0-5][0-9](?:\\.", ":(?:[0-5][0-9]|6[1-9])(?:\\."
        ),
        "date-time knows two minutes and two seconds": lambda d: date_time(
            d, ":[0-5][0-9]:[0-5][0-9]", ":(?:00|59):(?:00|59)"
        ),
        "date-time accepts 30 February": lambda d: date_time(d, "2[0-8]", "2[0-9]|30"),
        "date-time forgets the century rule": lambda d: date_time(
            d, "[02468][048]|[13579][26]", "[0-9]{2}"
        ),
        "date-time is not anchored": lambda d: date_time(d, "^", ""),
        "end of input rendered as $": lambda d: binding(d)["value_rendering"].update(
            pattern="The dialect text, unchanged."
        ),
        "observation is not stated": lambda d: binding(d).pop("observation"),
        "document is not stated": lambda d: binding(d).pop("document"),
        "the rendered form is not stated": lambda d: binding(d)["value_rendering"].pop(
            "source_form"
        ),
        "observation ignores a constraint": lambda d: binding(d)["observation"][
            "ignored"
        ].append("minLength"),
        "observation ignores format": lambda d: binding(d)["observation"][
            "ignored"
        ].append("format"),
        "source copy judged as equivalence": lambda d: binding(d)["rules"].remove(
            "provenance_is_a_digest_reference_and_never_an_equivalence_input"
        ),
        "wrong predecessor": lambda d: binding(d).update(successor_of="pytest/v1"),
        "binding names another schema": lambda d: binding(d).update(
            schema_ref="l9.schema/law-ir@1"
        ),
    }

    # Every name and every relation stays; only what a sentence means changes.
    def reword(section: dict, name: str, old: str, new: str) -> None:
        if old not in section[name]:
            raise ValueError(old)
        section[name] = section[name].replace(old, new)

    rewordings = {
        "an unmapped keyword is ignored": lambda d: reword(
            binding(d)["observation"], "unmapped", "is a divergence", "is ignored"
        ),
        "definitions stand at another pointer": lambda d: reword(
            binding(d)["value_rendering"], "definition", "#/$defs/", "#/definitions/"
        ),
        "the declared form is rendered": lambda d: reword(
            binding(d)["value_rendering"], "source_form", "never", "or"
        ),
        "const is inverted": lambda d: reword(
            d[RC052_SCHEMA]["grammar"]["node_kinds"], "const", "equals", "is not"
        ),
        "the depth limit is another": lambda d: reword(
            d[RC052_SCHEMA]["enforcement"], "max_depth", "256", "4"
        ),
        "a property is retyped": lambda d: d[RC052_SCHEMA]["properties"]["root"].update(
            type="string"
        ),
        "a required field is dropped": lambda d: d[RC052_SCHEMA]["required"].remove(
            "unresolved"
        ),
        "a required field is added": lambda d: d[RC052_SCHEMA]["required"].append(
            "title"
        ),
        "a semantic rule is dropped": lambda d: d[RC052_SCHEMA]["semantic_rules"].pop(),
        "a semantic rule is inverted": lambda d: d[RC052_SCHEMA][
            "semantic_rules"
        ].__setitem__(-1, "provenance_names_no_ir_transition_and_no_operations"),
        "pattern_dialect is removed": lambda d: d[RC052_SCHEMA].pop("pattern_dialect"),
        "completeness is removed": lambda d: d[RC052_SCHEMA].pop("completeness"),
        "source_digest is removed": lambda d: d[RC052_SCHEMA].pop("source_digest"),
        "@1 is reworded in place": lambda d: next(
            b for b in d[RC052_BINDINGS]["bindings"] if b["id"] == RC052_BINDING_V1
        )["rules"].pop(),
    }
    touched = (
        RC052_SCHEMA,
        RC052_BINDINGS,
        "semantics/ir_catalog.yaml",
        "semantics/generic_compiler_manifest.yaml",
    )
    rejected = 0
    controls = [
        *((label, mutate, False) for label, mutate in mutations.items()),
        *((label, mutate, True) for label, mutate in rewordings.items()),
    ]
    for label, mutate, by_pin in controls:
        d = {**docs, **{path: copy.deepcopy(docs[path]) for path in touched}}
        mutate(d)
        if _rc052_unpinned(d) if by_pin else _rc052_problems(d, reference):
            rejected += 1
        else:
            report.fail(
                "RC-052", RC052_SCHEMA, "negative case", label, "mutation was accepted"
            )
    try:
        passes, failures = reference.run_suite(
            root / RC052_FIXTURES, root / RC052_SCHEMA
        )
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        passes, failures = [], [f"suite could not run: {type(exc).__name__}: {exc}"]
    for line in failures or ([] if passes else ["suite reported no case"]):
        report.fail("RC-052", RC052_FIXTURES, "suite", line[:80], line)
    if len(report.failures) == before:
        report.ok(
            "RC-052",
            f"{RC052_ARTIFACT} is the schema {RC052_IR} names, listed once under artifact_schemas; its grammar "
            f"equals the reference validator's and {RC052_BINDING_V2} maps each of its {len(RC052_MAPS)} constructs "
            f"and {len(reference.TYPE_CONSTRAINTS)} types to an enforcing keyword and no other; the date-time "
            f"pattern agrees with the calendar and the clock; both bindings and the schema are the pinned texts; {rejected} negative "
            f"cases rejected; suite {len(passes)} passed, 0 failed",
        )


# RC-042 (scu-2026-12, Quantum-L9/.github#307, decision OWN-1 #307 (a); lifecycle
# phase 2 input contract). l9.schema/repository-spec@1 defines the RepositorySpec
# seed (payload id l9.repository-semantics/v1) by the owner-governed grammar alone:
# the compiler's validate_seed, which checks the payload id and six top-level keys and
# nothing below them. The schema declares exactly those seven, all required, and
# nothing nested: a requirement or type inferred from witness occurrence is forbidden
# (operator audit SF-PR-AUDIT-2026-12-06-R2 F03, ruling A). The nested grammar is a
# typed open item owned by the semantic owner. Two byte-pinned engine witnesses and
# the vendored Quantum-L9/l9-state@354a177e specimen must be accepted. The schema
# demands no realization evidence, and a valid seed is never proof of realized
# projections.
REPO_SPEC = "semantics/repository_spec.schema.yaml"
REPO_SPEC_SOURCE = "l9.source/repository-spec-schema@1"
REPO_SPEC_WITNESS_DIR = "ops/fixtures/repository-spec/witnesses"
# sha256 of the raw bytes at Quantum-L9/l9-semantic-compiler-engine@fea45a69824713bb61d6c542436146b21f283752.
REPO_SPEC_WITNESSES = {
    "l9-semantic-compiler-engine.repository-spec.yaml": "7719302e833a5ce28220bbb4692802292d056900fc967f48698f1ad116227463",
    "cog-rebirth-01-w2.repository-spec.yaml": "23a408eb203f3f2d1df125ec5cdb6f5e50c1838499d2f87419dbb75efcef2833",
}
# validate.py:375-384 (validate_seed, l9.repository-semantics/v1 branch), in order.
REPO_SPEC_SEED_KEYS = [
    "repository",
    "product_binding",
    "ownership",
    "authority_order",
    "repository_structure",
    "projection_compilation",
]
REPO_SPEC_SPECIMEN_DIR = "ops/fixtures/repository-spec/specimens"
# Quantum-L9/l9-state@354a177e repository-spec.yaml, vendored byte-exact: the F03
# counterexample (its mission carries no statement) and a product-owned extension.
REPO_SPEC_SPECIMENS = {
    "l9-state-354a177e.repository-spec.yaml": "fbadf64dd7f0d0377e94722944a426d40926a812150318f7374f42064e5bcc4d",
}
REPO_SPEC_NESTED_GRAMMAR = {
    "status": "undeclared",
    "value_types": "undeclared",
    "code": "repository_semantics_nested_grammar_undeclared",
    "product_owned_extensions": "open",
}
# U-01 (Foundation CTO A38 Q1 (b)): product_ref's target is a typed open item, never a
# constraint, because its only candidate citation (product_kinds.yaml:163) is scoped to
# one kind exception and admits no general rule.
REPO_SPEC_PRODUCT_REF_ITEM = {
    "status": "open_item",
    "constraint": "none",
    "code": "repository_semantics_product_ref_target_undeclared",
    "item": "product_ref = bound topology product id; nested grammar undeclared; owner "
    "l9-semantic-compiler-engine; candidate citation product_kinds.yaml:163 is "
    "exception-scoped and not admitting",
    "owner": "Quantum-L9/l9-semantic-compiler-engine",
}
REPO_SPEC_PRODUCT_REF_RULE = "product_ref_equals_bound_topology_product_id"


def _evaluate_rc042(
    docs: dict[str, dict], raw: dict[str, bytes], report: Report
) -> None:
    def fail(field, why, value=None, path=REPO_SPEC):
        report.fail("RC-042", path, field, value, why)

    schema = _mapping(docs.get(REPO_SPEC))
    if not schema:
        fail("file", "repository-spec@1 missing or unparsable")
        return
    if schema.get("schema") != "l9.schema-definition/v1":
        fail("schema", "not l9.schema-definition/v1", schema.get("schema"))
    if schema.get("artifact_id") != "l9.schema/repository-spec@1":
        fail(
            "artifact_id",
            "expected l9.schema/repository-spec@1",
            schema.get("artifact_id"),
        )
    const = _mapping(_mapping(schema.get("properties")).get("schema")).get("const")
    if const != "l9.repository-semantics/v1":
        fail(
            "properties.schema.const",
            "payload id must stay l9.repository-semantics/v1",
            const,
        )
    if _list(schema.get("required")) != ["schema"] + REPO_SPEC_SEED_KEYS:
        fail(
            "required",
            "top level must require exactly schema plus the six keys validate_seed checks",
            _list(schema.get("required")),
        )
    sources = [
        _mapping(e)
        for e in _list(
            _mapping(docs.get("semantics/canonical_sources.yaml")).get("sources")
        )
        if _mapping(e).get("id") == REPO_SPEC_SOURCE
    ]
    if len(sources) != 1 or sources[0].get("path") != REPO_SPEC:
        fail(
            "sources",
            "registered exactly once as " + REPO_SPEC_SOURCE,
            len(sources),
            "semantics/canonical_sources.yaml",
        )
    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("semantic_catalogs")
    )
    if listed.count("repository_spec.schema.yaml") != 1:
        fail(
            "requires.semantic_catalogs",
            "listed exactly once",
            None,
            "semantics/generic_compiler_manifest.yaml",
        )
    witness = _mapping(schema.get("witness"))
    for key in ("representation_loss", "source", "field_rule", "open_shapes", "phases"):
        if not str(witness.get(key) or "").strip():
            fail(f"witness.{key}", "witness incomplete")
    if "UNKNOWN" not in str(
        _mapping(schema.get("enforcement")).get("semantic_rules") or ""
    ):
        fail(
            "enforcement.semantic_rules",
            "no admitted solver: must stay an explicit UNKNOWN with an owner",
        )
    open_item = _mapping(witness.get("nested_grammar"))
    for key, want in REPO_SPEC_NESTED_GRAMMAR.items():
        if open_item.get(key) != want:
            fail(
                f"witness.nested_grammar.{key}",
                "the nested grammar is a typed open item: undeclared, value types "
                "undeclared, product-owned extensions open",
                open_item.get(key),
            )
    if "compiler-engine" not in str(open_item.get("owner") or ""):
        fail(
            "witness.nested_grammar.owner",
            "the open item is owned by the l9.repository-semantics/v1 semantic owner "
            "(Quantum-L9/l9-semantic-compiler-engine)",
            open_item.get("owner"),
        )
    product_ref = _mapping(witness.get("product_ref"))
    for key, want in REPO_SPEC_PRODUCT_REF_ITEM.items():
        if product_ref.get(key) != want:
            fail(
                f"witness.product_ref.{key}",
                "U-01 is a typed open item (A38 Q1 (b)), not a constraint",
                product_ref.get(key),
            )
    if any(
        REPO_SPEC_PRODUCT_REF_RULE in str(r)
        for r in _list(schema.get("semantic_rules"))
    ):
        fail(
            "semantic_rules",
            "the product_ref target has no admitted citation and is never a semantic rule",
            REPO_SPEC_PRODUCT_REF_RULE,
        )
    props = _mapping(schema.get("properties"))
    if sorted(props) != sorted(["schema", *REPO_SPEC_SEED_KEYS]):
        fail(
            "properties",
            "declares exactly schema plus the six keys validate_seed checks; any other "
            "field has no owner grammar and stays open",
            sorted(props),
        )
    for key in REPO_SPEC_SEED_KEYS:
        desc = _mapping(props.get(key))
        if desc:
            fail(
                f"properties.{key}",
                "a seed key carries no type and no nested constraint: validate_seed "
                "checks its presence only (F03, ruling A as corrected)",
                desc,
            )
    specimens = []
    for root_dir, pinned in (
        (REPO_SPEC_WITNESS_DIR, REPO_SPEC_WITNESSES),
        (REPO_SPEC_SPECIMEN_DIR, REPO_SPEC_SPECIMENS),
    ):
        for name, digest in pinned.items():
            path = f"{root_dir}/{name}"
            data = raw.get(name)
            if data is None or hashlib.sha256(data).hexdigest() != digest:
                fail("sha256", "specimen bytes differ from the pinned blob", name, path)
                continue
            doc = yaml.safe_load(data.decode("utf-8"))
            specimens.append(doc)
            for msg in _rc042_shape(doc, schema):
                fail("structure", f"specimen rejected: {msg}", name, path)
    if len(specimens) != len(REPO_SPEC_WITNESSES) + len(REPO_SPEC_SPECIMENS):
        return
    # Behaviour: dropping any key validate_seed checks is rejected in every specimen;
    # a mission without statement (l9-state@354a177e) and an undeclared extension are
    # accepted.
    for doc in specimens:
        for key in REPO_SPEC_SEED_KEYS:
            probe = copy.deepcopy(doc)
            probe.pop(key)
            if not _rc042_shape(probe, schema):
                fail("required", f"a seed without {key} was accepted")
    state = specimens[-1]
    if "statement" in _mapping(state.get("mission")):
        fail(
            "mission.statement",
            "the l9-state specimen is the F03 counterexample: its mission carries no "
            "statement",
        )
    probe = copy.deepcopy(specimens[1])
    probe["authority_order"] = {"not": "a list"}
    probe["repository"] = ["not", "a", "mapping"]
    if _rc042_shape(probe, schema):
        fail(
            "value_types",
            "a seed key of another JSON type was rejected; the owner constrains "
            "presence only",
        )
    probe = copy.deepcopy(specimens[1])
    probe["node_runtime"] = {"engine": "any"}
    probe.setdefault("mission", {}).pop("statement", None)
    if _rc042_shape(probe, schema):
        fail(
            "open",
            "an undeclared extension or a mission without statement was rejected",
        )


def _rc042_shape(doc, schema: dict) -> list[str]:
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    try:
        import fixture_conformance_ir as fci
    finally:
        sys.path.pop(0)
    return [msg for _, _, msg in fci._shape(doc, schema)]


def check_rc042(root: Path, docs: dict[str, dict], report: Report) -> None:
    raw = {}
    for root_dir, pinned in (
        (REPO_SPEC_WITNESS_DIR, REPO_SPEC_WITNESSES),
        (REPO_SPEC_SPECIMEN_DIR, REPO_SPEC_SPECIMENS),
    ):
        for name in pinned:
            try:
                raw[name] = (root / root_dir / name).read_bytes()
            except OSError:
                pass
    before = len(report.failures)
    _evaluate_rc042(docs, raw, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        r = dict(raw)
        fn(d, r)
        return d, r

    s = lambda d: d[REPO_SPEC]
    p = lambda d: d[REPO_SPEC]["properties"]
    cases = [
        (
            "payload id renamed",
            lambda d, r: p(d)["schema"].update(const="l9.repository-spec/v1"),
        ),
        (
            "beyond the compiler at top level",
            lambda d, r: s(d)["required"].append("identity"),
        ),
        ("a compiler key optional", lambda d, r: s(d)["required"].remove("ownership")),
        (
            "invented field",
            lambda d, r: p(d).__setitem__("deployment", {"type": "object"}),
        ),
        (
            "F03: mission declared at the top level",
            lambda d, r: p(d).__setitem__("mission", {"type": "object"}),
        ),
        (
            "F03: a nested field declared",
            lambda d, r: p(d)["repository"].__setitem__(
                "properties", {"id": {"type": "string"}}
            ),
        ),
        (
            "F03: a nested field typed",
            lambda d, r: p(d)["product_binding"].__setitem__(
                "properties", {"topology": {"type": "object"}}
            ),
        ),
        (
            "F03: repository.id required (both witnesses carry it)",
            lambda d, r: p(d)["repository"].setdefault("required", []).append("id"),
        ),
        (
            "F03: a nested items shape declared",
            lambda d, r: p(d)["authority_order"].__setitem__(
                "items", {"type": "string"}
            ),
        ),
        (
            "a seed key undeclared",
            lambda d, r: p(d).pop("ownership"),
        ),
        (
            "authority_order typed object",
            lambda d, r: p(d)["authority_order"].update(type="object"),
        ),
        (
            "authority_order typed array",
            lambda d, r: p(d)["authority_order"].update(type="array"),
        ),
        (
            "repository typed object",
            lambda d, r: p(d)["repository"].update(type="object"),
        ),
        (
            "value types claimed declared",
            lambda d, r: s(d)["witness"]["nested_grammar"].update(
                value_types="declared"
            ),
        ),
        (
            "nested grammar claimed declared",
            lambda d, r: s(d)["witness"]["nested_grammar"].update(status="declared"),
        ),
        (
            "nested grammar ownerless",
            lambda d, r: s(d)["witness"]["nested_grammar"].pop("owner"),
        ),
        (
            "state specimen bytes altered",
            lambda d, r: r.__setitem__(
                next(iter(REPO_SPEC_SPECIMENS)),
                r[next(iter(REPO_SPEC_SPECIMENS))] + b"\n",
            ),
        ),
        (
            "witness bytes altered",
            lambda d, r: r.__setitem__(
                next(iter(REPO_SPEC_WITNESSES)),
                r[next(iter(REPO_SPEC_WITNESSES))] + b"\n",
            ),
        ),
        (
            "source unregistered",
            lambda d, r: d["semantics/canonical_sources.yaml"]["sources"].__setitem__(
                slice(None),
                [
                    e
                    for e in d["semantics/canonical_sources.yaml"]["sources"]
                    if e.get("id") != REPO_SPEC_SOURCE
                ],
            ),
        ),
        (
            "not in the manifest",
            lambda d, r: d["semantics/generic_compiler_manifest.yaml"]["requires"][
                "semantic_catalogs"
            ].remove("repository_spec.schema.yaml"),
        ),
        (
            "solver claimed",
            lambda d, r: s(d)["enforcement"].update(
                semantic_rules="repository-spec-validator/v1"
            ),
        ),
        ("witness missing", lambda d, r: s(d).pop("witness")),
        (
            "product_ref open item missing",
            lambda d, r: s(d)["witness"].pop("product_ref"),
        ),
        (
            "product_ref promoted to a constraint",
            lambda d, r: s(d)["witness"]["product_ref"].update(constraint="required"),
        ),
        (
            "product_ref open item ownerless",
            lambda d, r: s(d)["witness"]["product_ref"].pop("owner"),
        ),
        (
            "product_ref citation claimed admitting",
            lambda d, r: s(d)["witness"]["product_ref"].update(
                item="product_ref = bound topology product id; admitted by "
                "product_kinds.yaml:163"
            ),
        ),
        (
            "product_ref stated as a semantic rule",
            lambda d, r: s(d)["semantic_rules"].append(REPO_SPEC_PRODUCT_REF_RULE),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc042(*m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-042",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-042",
            "repository-spec@1 (payload l9.repository-semantics/v1) is the owner grammar and nothing else: "
            "exactly schema plus the six top-level keys validate_seed checks, all required, presence only (no seed "
            "key carries a type or a nested constraint; a value of any JSON type is accepted, F03 ruling A as "
            "corrected); the nested grammar and the value types are a typed open item owned by the compiler engine; both byte-pinned engine witnesses and the "
            "l9-state@354a177e specimen (mission without statement) are accepted and reject the loss of any seed "
            "key; its three semantic rules stay UNKNOWN with the compiler as owner (phase 2 input "
            f"contract, no realization claimed); {rejected} negative cases rejected",
        )


# RC-043 (scu-2026-12, F1-closure-1; lifecycle phase 2 input contract).
# l9.projection/auditor-execution@2 declares output l9.projection.auditor-execution/v2
# and payload_validation source-class-dispatch@1, and auditor-execution has no
# composition, so no pair render can declare that schema (candidate-only compiler
# run CAND-A: UNRESOLVED_REFERENCE). A dispatch profile resolves its output through
# a registered l9.source-class-payload-schema/v1 document whose top-level schema_id
# equals output.schema (CAND-A2: an l9.schema-definition/v1 document cannot be
# resolved that way). So l9.schema/auditor-execution-projection@2 is that document,
# with one shape per profile source class in order, each bound to the class's
# registered source, and each descriptor the mechanical translation of exactly
# @1's constraints for that class's sections: no field, type or bound @1 lacks,
# every object explicitly open. Its shape is @1's because @2's evaluated selection
# equals @1's (RC-038). @1 stays pinned and keeps its own grammar. The document
# carries no successor_of: the compiler refuses it on a registered dispatch
# document (CAND-A3, registered_schema_fields_unsupported), and ADR-032's @2 pairs
# (identity_assurance_projection_v2.schema.yaml among them) carry succession on the
# profile's successor_of only, which RC-043 pins.
AUDITOR_V2_SCHEMA_PATH = "semantics/auditor_execution_projection_v2.schema.yaml"
AUDITOR_V2_PROFILE_ID = "l9.projection/auditor-execution@2"
AUDITOR_V2_OUTPUT = "l9.projection.auditor-execution/v2"
SOURCE_CLASS_PAYLOAD_SCHEMA = "l9.source-class-payload-schema/v1"
SOURCE_CLASS_DISPATCH_PROTOCOL = {
    "protocol": "l9.payload-validation/source-class-dispatch@1"
}
CANDIDATE_V2_DIALECT = "l9.schema-dialect/candidate-v2@1"
# Canonical-JSON digest of auditor_execution_projection.schema.yaml as admitted (v3.47.0).
AUDITOR_V1_SCHEMA_DIGEST = (
    "6cdefc71e5df66437f76585ec9d0ea4bee1a72f443c1796e7651a6cd9752010e"
)
# candidate-v2 needs a typed `fields` entry for every key of an object
# (CAND-A3: object_fields_not_mapping; schema_candidate_v2.py:45-46, :251-253,
# :266-272 @ compiler 40a60d0). @1 declares no type for its required keys, so a
# type is taken only from an ADMITTED declaration of the SAME records: the
# invariants and contracts source shapes of
# domain_contracts_conformance_projection_v2.schema.yaml (ADR-032 precedent;
# lines of each `type:` at origin/main aa10386 below). The validator reads the
# type from that document, never from this table. The authority_model keys
# with no admitted same-record type are typed by operator decision D22W below.
RC043_TYPE_PRECEDENT = (
    "semantics/domain_contracts_conformance_projection_v2.schema.yaml"
)
RC043_PRECEDENT_TYPED_KEYS = {
    "invariants": {"id": 228, "owner": 230, "scope": 232, "statement": 236},
    "contracts": {
        "id": 274,
        "purpose": 348,
        "scope": 352,
        "guarantees": 272,
        "forbidden": 270,
    },
}


# Operator decision D22W (2026-12-07, relayed by the Foundation CTO): the one
# field grammar of authority_model's sections, declared once here and reused by
# every candidate-v2 consumer (RC-043 auditor-execution@2, RC-044
# strategic-planner-value@2). candidate-v2 (vocabulary.yaml
# strict_descriptor_dialect) has no keyword that references a shared declaration,
# so each consumer repeats it and the validator proves the repetitions identical.
# A typed key is never made required; @1 requiredness, cardinality, consts and
# openness are preserved; every entry must match the exact values of
# authority_model.yaml (D22W_SOURCE_PATH).
D22W_SOURCE_PATH = "semantics/authority_model.yaml"
D22W_FIELD_TYPES = {
    "agent_authority": {"rules": "string_list"},
    "human_authority": {"rules": "string_list"},
    "escalation_rules": {
        "authority_missing": "string",
        "semantic_conflict": "string",
        "unknown": "string",
        "changed_candidate_after_decision": "string",
    },
    "admission_rules": {
        "global_requirements": "string_list",
        "candidate_generation_is_not_admission": "boolean",
        "self_admission_without_target_class_authority_forbidden": "boolean",
        "changed_material_subject_requires_new_decision_unless_compatibility_preserves_it": "boolean",
    },
}


def _d22w_value_has_type(value: object, kind: str) -> bool:
    if kind == "string_list":
        return isinstance(value, list) and all(isinstance(v, str) for v in value)
    if kind == "boolean":
        return isinstance(value, bool)
    if kind == "string":
        return isinstance(value, str)
    return False


def _d22w_source_gaps(docs: dict[str, dict]) -> list[str]:
    """D22W must type exactly the keys authority_model.yaml carries, as their values are."""
    source = _mapping(docs.get(D22W_SOURCE_PATH))
    gaps = []
    for section, fields in D22W_FIELD_TYPES.items():
        values = _mapping(source.get(section))
        if set(values) != set(fields):
            gaps.append(
                f"{section}: D22W keys {sorted(fields)} != source keys {sorted(values)}"
            )
        for key, kind in fields.items():
            if key in values and not _d22w_value_has_type(values[key], kind):
                gaps.append(f"{section}.{key}: source value is not {kind}")
    return gaps


def _d22w_normal_type(node: dict) -> object:
    """A descriptor's type grammar alone: requiredness, cardinality and consts dropped,
    an array of strings read as string_list."""
    node = _mapping(node)
    kind = node.get("type")
    if kind == "array" and _mapping(node.get("items")).get("type") == "string":
        return "string_list"
    if kind == "object":
        return {
            "object": {
                k: _d22w_normal_type(v) for k, v in _mapping(node.get("fields")).items()
            }
        }
    return kind


def _rc043_precedent_type(docs: dict[str, dict], section: str, key: str):
    """The type the admitted precedent declares for key of one record in section."""
    for shape in _list(_mapping(docs.get(RC043_TYPE_PRECEDENT)).get("source_shapes")):
        shape = _mapping(shape)
        if shape.get("source_class") == section:
            items = _mapping(
                _mapping(
                    _mapping(_mapping(shape.get("descriptor")).get("fields")).get(
                        section
                    )
                ).get("items")
            )
            return _mapping(_mapping(items.get("fields")).get(key)).get("type")
    return None


def _rc043_descriptor(node: dict) -> dict:
    """Translate one @1 (l9.schema-definition/v1) node into candidate-v2, adding nothing."""
    out: dict = {}
    if "type" in node:
        out["type"] = node["type"]
    if node.get("type") == "object":
        out["additional_properties"] = True
        if "required" in node:
            out["required"] = list(node["required"])
        props = _mapping(node.get("properties"))
        if props:
            out["fields"] = {
                k: _rc043_descriptor(_mapping(v)) for k, v in props.items()
            }
    if node.get("type") == "array" and "items" in node:
        out["items"] = _rc043_descriptor(_mapping(node["items"]))
    return out


def _rc043_profile(docs: dict[str, dict]) -> dict:
    profiles = _mapping(docs.get(PROFILES_PATH)).get("projection_profiles")
    profiles = (
        _list(_mapping(profiles).get("items"))
        if isinstance(profiles, dict)
        else _list(profiles)
    )
    found = [
        _mapping(p) for p in profiles if _mapping(p).get("id") == AUDITOR_V2_PROFILE_ID
    ]
    return found[0] if len(found) == 1 else {}


def _rc043_registered_source(docs: dict[str, dict], source_class: str) -> list:
    artifact = _mapping(
        _mapping(_mapping(docs.get(PROFILES_PATH)).get("source_classes")).get(
            source_class
        )
    ).get("canonical_artifact")
    return [
        _mapping(e).get("id")
        for e in _list(_mapping(docs.get(CANONICAL_SOURCES_PATH)).get("sources"))
        if _mapping(e).get("path") == f"semantics/{artifact}"
    ]


def _rc043_expected(v1: dict, profile: dict, docs: dict[str, dict]) -> dict:
    props = _mapping(v1.get("properties"))
    sections = {
        "invariants": ["invariants"],
        "contracts": ["contracts"],
        "authority_model": [
            "agent_authority",
            "human_authority",
            "escalation_rules",
            "admission_rules",
        ],
    }
    shapes = []
    for source_class in _mapping(profile.get("sources")):
        refs = _rc043_registered_source(docs, source_class)
        shapes.append(
            {
                "source_class": source_class,
                "source_ref": refs[0] if len(refs) == 1 else None,
                "descriptor": {
                    "type": "object",
                    "additional_properties": True,
                    "fields": {
                        name: _rc043_descriptor(_mapping(props.get(name)))
                        for name in sections.get(source_class, [])
                    },
                },
            }
        )
        if source_class == "authority_model":
            for name, node in shapes[-1]["descriptor"]["fields"].items():
                node["fields"] = {
                    key: {"type": kind}
                    for key, kind in D22W_FIELD_TYPES.get(name, {}).items()
                }
        typed = RC043_PRECEDENT_TYPED_KEYS.get(source_class, {})
        if typed:
            items = shapes[-1]["descriptor"]["fields"][source_class]["items"]
            items["fields"] = {
                key: {"type": _rc043_precedent_type(docs, source_class, key)}
                for key in items.get("required", [])
                if key in typed
            }
    return {
        "canonical": True,
        "schema": SOURCE_CLASS_PAYLOAD_SCHEMA,
        "artifact_id": "l9.schema/auditor-execution-projection@2",
        "authority": {"owner": "Quantum-L9/.github"},
        "schema_id": AUDITOR_V2_OUTPUT,
        "document_kind": "projection_payload_schema",
        "payload_validation": SOURCE_CLASS_DISPATCH_PROTOCOL,
        "descriptor_dialect": CANDIDATE_V2_DIALECT,
        "governed_by": {"projection_profile_ref": AUDITOR_V2_PROFILE_ID},
        "source_shapes": shapes,
    }


def _rc043_dispatch_resolution(docs: dict[str, dict], profile: dict) -> list[str]:
    """The @2 profile resolves its output schema through source-class dispatch."""
    gaps = []
    if _mapping(profile.get("output")).get("schema") != AUDITOR_V2_OUTPUT:
        gaps.append(f"{AUDITOR_V2_PROFILE_ID} must declare output {AUDITOR_V2_OUTPUT}")
    if profile.get("payload_validation") != SOURCE_CLASS_DISPATCH_PROTOCOL:
        gaps.append(f"{AUDITOR_V2_PROFILE_ID} must declare source-class dispatch")
    if profile.get("successor_of") != "l9.projection/auditor-execution@1":
        gaps.append(
            f"{AUDITOR_V2_PROFILE_ID} must carry succession as successor_of its @1 "
            "(ADR-032 places succession on the profile, not the dispatch document)"
        )
    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("artifact_schemas")
    )
    name = AUDITOR_V2_SCHEMA_PATH.removeprefix("semantics/")
    if listed.count(name) != 1:
        gaps.append(f"{name} not listed exactly once in requires.artifact_schemas")
    resolving = [
        f
        for f in listed
        if _mapping(docs.get(f"semantics/{f}")).get("schema")
        == SOURCE_CLASS_PAYLOAD_SCHEMA
        and _mapping(docs.get(f"semantics/{f}")).get("schema_id")
        == _mapping(profile.get("output")).get("schema")
    ]
    if resolving != [name]:
        gaps.append(
            f"output schema resolves through dispatch to {resolving}, not [{name}]"
        )
        return gaps
    doc = _mapping(docs.get(AUDITOR_V2_SCHEMA_PATH))
    if _mapping(doc.get("governed_by")) != {
        "projection_profile_ref": AUDITOR_V2_PROFILE_ID
    }:
        gaps.append("the resolved schema is not governed by exactly the @2 profile")
    if doc.get("payload_validation") != profile.get("payload_validation"):
        gaps.append("the resolved schema does not declare the profile's protocol")
    shapes = [_mapping(x) for x in _list(doc.get("source_shapes"))]
    if [x.get("source_class") for x in shapes] != list(
        _mapping(profile.get("sources"))
    ):
        gaps.append("source_shapes do not cover the profile's source classes in order")
    for x in shapes:
        if _rc043_registered_source(docs, str(x.get("source_class"))) != [
            x.get("source_ref")
        ]:
            gaps.append(
                f"source class {x.get('source_class')} is bound to {x.get('source_ref')}, "
                "not its registered source"
            )
    return gaps


def _evaluate_rc043(docs: dict[str, dict], report: Report) -> None:
    v1 = _mapping(docs.get(AUDITOR_SCHEMA_PATH))
    v2 = _mapping(docs.get(AUDITOR_V2_SCHEMA_PATH))
    if _rc034_digest(v1) != AUDITOR_V1_SCHEMA_DIGEST:
        report.fail(
            "RC-043",
            AUDITOR_SCHEMA_PATH,
            "digest",
            _rc034_digest(v1)[:16],
            "auditor-execution-projection@1 changed in place",
        )
    if not v2:
        report.fail(
            "RC-043",
            AUDITOR_V2_SCHEMA_PATH,
            "file",
            None,
            "auditor-execution-projection@2 missing or unparsable",
        )
        return
    profile = _rc043_profile(docs)
    if not profile:
        report.fail(
            "RC-043",
            PROFILES_PATH,
            AUDITOR_V2_PROFILE_ID,
            None,
            "not declared exactly once",
        )
        return
    got = copy.deepcopy(v2)
    purpose = str(got.pop("purpose", "") or "")
    if AUDITOR_V2_PROFILE_ID not in purpose:
        report.fail(
            "RC-043",
            AUDITOR_V2_SCHEMA_PATH,
            "purpose",
            None,
            "purpose must name the governing profile @2",
        )
    exp = _rc043_expected(v1, profile, docs)
    if _rc034_digest(got) != _rc034_digest(exp):
        diff = sorted(k for k in set(got) | set(exp) if got.get(k) != exp.get(k))
        report.fail(
            "RC-043",
            AUDITOR_V2_SCHEMA_PATH,
            "contract",
            diff,
            "@2 must be the source-class dispatch translation of exactly @1's constraints",
        )
    for gap in _rc043_dispatch_resolution(docs, profile):
        report.fail("RC-043", AUDITOR_V2_SCHEMA_PATH, "dispatch", None, gap)
    for gap in _d22w_source_gaps(docs):
        report.fail("RC-043", D22W_SOURCE_PATH, "D22W", None, gap)


def check_rc043(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc043(docs, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        fn(d)
        return d

    v2 = lambda d: d[AUDITOR_V2_SCHEMA_PATH]
    shape = lambda d, i: v2(d)["source_shapes"][i]
    prof = lambda d: next(
        p
        for p in d[PROFILES_PATH]["projection_profiles"]
        if p.get("id") == AUDITOR_V2_PROFILE_ID
    )
    am = lambda d, name: shape(d, 2)["descriptor"]["fields"][name]
    cases = [
        ("@1 edited in place", lambda d: d[AUDITOR_SCHEMA_PATH].update(purpose="x")),
        (
            "legacy l9.schema-definition/v1 form",
            lambda d: v2(d).update(schema="l9.schema-definition/v1"),
        ),
        ("no top-level schema_id", lambda d: v2(d).pop("schema_id")),
        (
            "schema_id names v1",
            lambda d: v2(d).update(schema_id="l9.projection.auditor-execution/v1"),
        ),
        ("protocol dropped", lambda d: v2(d).pop("payload_validation")),
        ("profile protocol dropped", lambda d: prof(d).pop("payload_validation")),
        (
            "a constraint @1 lacks",
            lambda d: shape(d, 0)["descriptor"]["fields"]["invariants"]["items"][
                "required"
            ].append("severity"),
        ),
        (
            "a constraint of @1 dropped",
            lambda d: shape(d, 1)["descriptor"]["fields"]["contracts"]["items"].pop(
                "required"
            ),
        ),
        ("source classes reordered", lambda d: v2(d)["source_shapes"].reverse()),
        (
            "wrong source_ref",
            lambda d: shape(d, 2).update(source_ref="l9.source/contracts@1"),
        ),
        (
            "governed by @1",
            lambda d: v2(d)["governed_by"].update(
                projection_profile_ref="l9.projection/auditor-execution@1"
            ),
        ),
        (
            "successor_of carried on the registered dispatch document",
            lambda d: v2(d).update(successor_of=AUDITOR_SCHEMA_ARTIFACT_ID),
        ),
        (
            "profile successor_of dropped",
            lambda d: prof(d).pop("successor_of"),
        ),
        (
            "purpose names @1 only",
            lambda d: v2(d).update(
                purpose="payload under l9.projection/auditor-execution@1"
            ),
        ),
        (
            "not in the manifest",
            lambda d: d["semantics/generic_compiler_manifest.yaml"]["requires"][
                "artifact_schemas"
            ].remove("auditor_execution_projection_v2.schema.yaml"),
        ),
        *[
            (
                f"precedent type of {section}.{key} replaced",
                lambda d, section=section, key=key, i=i: shape(d, i)["descriptor"][
                    "fields"
                ][section]["items"]["fields"][key].update(type="boolean"),
            )
            for i, section in enumerate(("invariants", "contracts"))
            for key in RC043_PRECEDENT_TYPED_KEYS[section]
        ],
        (
            "D22W string_list: agent_authority.rules typed string",
            lambda d: am(d, "agent_authority")["fields"]["rules"].update(type="string"),
        ),
        (
            "D22W string: escalation_rules.unknown typed boolean",
            lambda d: am(d, "escalation_rules")["fields"]["unknown"].update(
                type="boolean"
            ),
        ),
        (
            "D22W boolean: admission_rules.candidate_generation_is_not_admission typed string",
            lambda d: am(d, "admission_rules")["fields"][
                "candidate_generation_is_not_admission"
            ].update(type="string"),
        ),
        (
            "D22W field dropped (escalation_rules.semantic_conflict)",
            lambda d: am(d, "escalation_rules")["fields"].pop("semantic_conflict"),
        ),
        (
            "D22W rule object flattened (admission_rules as string_list)",
            lambda d: shape(d, 2)["descriptor"]["fields"].update(
                admission_rules={"type": "string_list"}
            ),
        ),
        (
            "a D22W-typed key made required (human_authority adds none; escalation_rules.unknown)",
            lambda d: am(d, "escalation_rules").update(required=["unknown"]),
        ),
        (
            "the source no longer carries a D22W key",
            lambda d: d[D22W_SOURCE_PATH]["escalation_rules"].pop("unknown"),
        ),
        (
            "the source value contradicts its D22W type",
            lambda d: d[D22W_SOURCE_PATH]["admission_rules"].update(
                candidate_generation_is_not_admission="yes"
            ),
        ),
        (
            "the precedent's declared type differs",
            lambda d: next(
                x
                for x in d[RC043_TYPE_PRECEDENT]["source_shapes"]
                if x["source_class"] == "contracts"
            )["descriptor"]["fields"]["contracts"]["items"]["fields"]["id"].update(
                type="integer"
            ),
        ),
        (
            "a second schema claims the output",
            lambda d: (
                d.__setitem__("semantics/zz_dup.schema.yaml", copy.deepcopy(v2(d))),
                d["semantics/generic_compiler_manifest.yaml"]["requires"][
                    "artifact_schemas"
                ].append("zz_dup.schema.yaml"),
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc043(m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-043",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-043",
            "auditor-execution-projection@2 is an l9.source-class-payload-schema/v1 document (schema_id "
            f"{AUDITOR_V2_OUTPUT}) that {AUDITOR_V2_PROFILE_ID} resolves through source-class dispatch: one "
            "shape per source class in order, each bound to its registered source, each descriptor exactly @1's "
            "constraints (pinned at its admitted digest) in candidate-v2, typed from the admitted precedent and, "
            "for authority_model, from operator decision D22W (matching authority_model.yaml's values, no key made "
            f"required); shape equal because @2's selection equals @1's (RC-038); {rejected} negative cases rejected",
        )


# RC-045 (scu-2026-12; surface-status lifecycle of identity-assurance, Foundation
# audit F-AUD-02). Both identity-assurance@1 payload schemas pin every surface's
# status to the const `current` (identity_assurance_projection.schema.yaml:695,
# identity_assurance_composition.schema.yaml:867), but the surface registry
# records claude-code-desktop and claude-code-ide as retired and
# claude-code-mobile as superseded, so an @1 payload of the admitted registry
# fails its own schema (ADR-041, ADR-045 finding; CAND-C bisect: passes at
# b28d272d, fails at 08b2d072 / #275, v3.44.0). Those two @1 schemas are subject
# items of the admitted v3.48.0 release (ADR-045, semantic tree
# 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3), so they are immutable: an in-place
# revision makes the v3.48.0 admission verifier's subject_untouched fail. The
# lifecycle is therefore expressed by the admitted successor pair (ADR-032):
# l9.projection/identity-assurance@2 (successor_of @1, output
# l9.projection.identity-assurance/v2) and l9.compose/identity-assurance@2,
# whose registered v2 schemas type surfaces[].status as an unrestricted string.
# Presence and the value set of a surface status are enforced where they are
# owned, at the canonical source, by RC-014 (status in surface_statuses).
# RC-045 pins: (1) the two @1 schemas are byte-identical to their v3.48.0
# approved bytes; (2) the @2 successor pair exists, names its predecessor, and
# its registered schemas admit every registered surface's status; (3) the
# l9-identity-assurance consumer resolves to exactly one unsuperseded profile,
# @2, and its composition to l9.compose/identity-assurance@2; (4) RC-014 rejects
# a registry surface with no status or an undeclared status.
IA_V1_APPROVED_SHA256 = {
    "semantics/identity_assurance_projection.schema.yaml": (
        "103c66ae5dc6fe25df51b40858a13b19ffcb1f6bea4a65f09339fff56c7e0aa8"
    ),
    "semantics/identity_assurance_composition.schema.yaml": (
        "6f884174173bd56e717c1d8b16228ebd046951bc1bb1b393b8b4ab94938ff530"
    ),
}
IA_V1_APPROVED_SUBJECT = (
    "v3.48.0 semantic tree 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3"
)
IA_CONSUMER = "l9-identity-assurance"
IA_PREDECESSOR = "l9.projection/identity-assurance@1"
IA_SUCCESSOR = "l9.projection/identity-assurance@2"
IA_SUCCESSOR_OUTPUT = "l9.projection.identity-assurance/v2"
IA_COMPOSE_SUCCESSOR = "l9.compose/identity-assurance@2"
IA_COMPOSE_OUTPUT = "l9.composed-projection.identity-assurance/v2"
IA_V2_SURFACE_SHAPES = (
    (
        "semantics/identity_assurance_projection_v2.schema.yaml",
        ("projection_profile_ref", IA_SUCCESSOR),
        IA_SUCCESSOR_OUTPUT,
    ),
    (
        "semantics/identity_assurance_composition_v2.schema.yaml",
        ("composition_profile_ref", IA_COMPOSE_SUCCESSOR),
        IA_COMPOSE_OUTPUT,
    ),
)


def _rc045_surface_status_descriptor(doc: dict) -> dict | None:
    for shape in _list(_mapping(doc).get("source_shapes")):
        if _mapping(shape).get("source_class") != "surface_registry":
            continue
        surfaces = _mapping(
            _mapping(_mapping(shape).get("descriptor")).get("fields")
        ).get("surfaces")
        items = _mapping(_mapping(surfaces).get("items"))
        return _mapping(_mapping(items.get("fields")).get("status"))
    return None


def _evaluate_rc045(
    docs: dict[str, dict], v1_sha256: dict[str, str | None], report: Report
) -> None:
    for path, approved in IA_V1_APPROVED_SHA256.items():
        actual = v1_sha256.get(path)
        if actual != approved:
            report.fail(
                "RC-045",
                path,
                "sha256",
                actual,
                f"an approved predecessor is immutable: must hash to {approved}, its bytes "
                f"in the {IA_V1_APPROVED_SUBJECT}",
            )
    profiles = [
        _mapping(p)
        for p in _list(_mapping(docs.get(PROFILES_PATH)).get("projection_profiles"))
    ]
    by_id: dict[object, list[dict]] = {}
    for profile in profiles:
        by_id.setdefault(profile.get("id"), []).append(profile)
    successor = (by_id.get(IA_SUCCESSOR) or [{}])[0]
    predecessor = (by_id.get(IA_PREDECESSOR) or [{}])[0]
    if (
        len(by_id.get(IA_SUCCESSOR, [])) != 1
        or len(by_id.get(IA_PREDECESSOR, [])) != 1
        or successor.get("successor_of") != IA_PREDECESSOR
        or successor.get("consumer") != IA_CONSUMER
        or predecessor.get("consumer") != IA_CONSUMER
        or _mapping(successor.get("output")).get("schema") != IA_SUCCESSOR_OUTPUT
    ):
        report.fail(
            "RC-045",
            PROFILES_PATH,
            f"projection_profiles[{IA_SUCCESSOR}]",
            {k: successor.get(k) for k in ("successor_of", "consumer", "output")},
            f"the successor must exist once, name {IA_PREDECESSOR} as successor_of, keep consumer "
            f"{IA_CONSUMER} and output {IA_SUCCESSOR_OUTPUT}",
        )
    superseded = {p.get("successor_of") for p in profiles if p.get("successor_of")}
    resolved = sorted(
        str(p.get("id"))
        for p in profiles
        if p.get("consumer") == IA_CONSUMER and p.get("id") not in superseded
    )
    if resolved != [IA_SUCCESSOR]:
        report.fail(
            "RC-045",
            PROFILES_PATH,
            "projection_profiles.consumer_resolution",
            {IA_CONSUMER: resolved},
            f"consumer {IA_CONSUMER} must resolve to exactly one unsuperseded profile, {IA_SUCCESSOR}",
        )
    compositions = [
        _mapping(c)
        for c in _list(_mapping(docs.get(COMPOSITION_PROFILES_PATH)).get("profiles"))
        if _mapping(_mapping(c).get("composes")).get("projection_profile") in resolved
    ]
    composition_ids = sorted(str(c.get("id")) for c in compositions)
    if (
        composition_ids != [IA_COMPOSE_SUCCESSOR]
        or _mapping(compositions[0].get("output")).get("schema") != IA_COMPOSE_OUTPUT
    ):
        report.fail(
            "RC-045",
            COMPOSITION_PROFILES_PATH,
            "profiles.consumer_resolution",
            composition_ids,
            f"the resolved profile must be composed by exactly {IA_COMPOSE_SUCCESSOR} with output "
            f"{IA_COMPOSE_OUTPUT}",
        )
    registry = _mapping(docs.get(SURFACE_REGISTRY_PATH))
    for path, (governing_key, governing_ref), schema_id in IA_V2_SURFACE_SHAPES:
        doc = _mapping(docs.get(path))
        if (
            _mapping(doc.get("governed_by")).get(governing_key) != governing_ref
            or doc.get("schema_id") != schema_id
        ):
            report.fail(
                "RC-045",
                path,
                "governed_by/schema_id",
                [doc.get("governed_by"), doc.get("schema_id")],
                f"must be the registered {schema_id} governed by {governing_ref}",
            )
        status = _rc045_surface_status_descriptor(doc)
        if status != {"type": "string"}:
            report.fail(
                "RC-045",
                path,
                "source_shapes[surface_registry].surfaces.items.fields.status",
                status,
                "the successor must type a surface status as an unrestricted string, so every status "
                "the registry declares is admitted",
            )
            continue
        for surface in _list(registry.get("surfaces")):
            value = _mapping(surface).get("status")
            if not isinstance(value, str):
                report.fail(
                    "RC-045",
                    path,
                    f"surface {_mapping(surface).get('id')}",
                    value,
                    "a registered surface's status fails the successor schema",
                )
    probe = Report()
    _check_identity_registry(
        "RC-014",
        SURFACE_REGISTRY_PATH,
        docs,
        probe,
        "surfaces",
        "surface_statuses",
        None,
        SURFACE_FORBIDDEN_ENTRY_FIELDS,
    )
    for failure in probe.failures:
        report.fail(
            "RC-045",
            SURFACE_REGISTRY_PATH,
            "surfaces",
            failure,
            "the canonical source must keep every surface status present and declared (RC-014)",
        )


def check_rc045(root: Path, docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    v1_sha256 = {
        path: (sha256_file(root / path) if (root / path).is_file() else None)
        for path in IA_V1_APPROVED_SHA256
    }
    _evaluate_rc045(docs, v1_sha256, report)
    if len(report.failures) != before:
        return
    paths = list(IA_V1_APPROVED_SHA256)

    def profile(d: dict, ref: str) -> dict:
        return next(
            p for p in d[PROFILES_PATH]["projection_profiles"] if p.get("id") == ref
        )

    def compose(d: dict, ref: str) -> dict:
        return next(
            p for p in d[COMPOSITION_PROFILES_PATH]["profiles"] if p.get("id") == ref
        )

    def status(d: dict, i: int) -> dict:
        found = _rc045_surface_status_descriptor(d[IA_V2_SURFACE_SHAPES[i][0]])
        if found is None:
            raise KeyError(IA_V2_SURFACE_SHAPES[i][0])
        return found

    def add_unsuperseded(d: dict) -> None:
        extra = copy.deepcopy(profile(d, IA_SUCCESSOR))
        extra["id"] = "l9.projection/identity-assurance@9"
        extra.pop("successor_of")
        d[PROFILES_PATH]["projection_profiles"].append(extra)

    def surface(d: dict) -> dict:
        return d[SURFACE_REGISTRY_PATH]["surfaces"][0]

    cases = [
        ("projection@1: bytes revised in place", {paths[0]: "0" * 64}, lambda d: None),
        ("composition@1: bytes revised in place", {paths[1]: "0" * 64}, lambda d: None),
        ("projection@1: file missing", {paths[0]: None}, lambda d: None),
        (
            "successor: successor_of dropped",
            {},
            lambda d: profile(d, IA_SUCCESSOR).pop("successor_of"),
        ),
        (
            "successor: output schema changed",
            {},
            lambda d: profile(d, IA_SUCCESSOR).update(
                output={"schema": "l9.projection.identity-assurance/v1"}
            ),
        ),
        ("consumer: a second unsuperseded profile", {}, add_unsuperseded),
        (
            "consumer: composition rebound to @1",
            {},
            lambda d: compose(d, IA_COMPOSE_SUCCESSOR)["composes"].update(
                projection_profile=IA_PREDECESSOR
            ),
        ),
        (
            "projection@2: status pinned to const current",
            {},
            lambda d: status(d, 0).update(const="current"),
        ),
        (
            "composition@2: status narrowed to an enum",
            {},
            lambda d: status(d, 1).update(enum=["current"]),
        ),
        ("registry: a surface with no status", {}, lambda d: surface(d).pop("status")),
        (
            "registry: a surface with an undeclared status",
            {},
            lambda d: surface(d).update(status="deprecated"),
        ),
    ]
    rejected = 0
    for label, sha_override, fn in cases:
        mutated = copy.deepcopy(docs)
        fn(mutated)
        probe = Report()
        _evaluate_rc045(mutated, {**v1_sha256, **sha_override}, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-045",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        count = len(_list(_mapping(docs.get(SURFACE_REGISTRY_PATH)).get("surfaces")))
        report.ok(
            "RC-045",
            f"identity-assurance@1 schemas keep their approved bytes ({IA_V1_APPROVED_SUBJECT}); "
            f"consumer {IA_CONSUMER} resolves to {IA_SUCCESSOR} composed by {IA_COMPOSE_SUCCESSOR}, "
            f"whose schemas admit all {count} registered surface statuses (retired and superseded "
            f"included; presence and value set held by RC-014); {rejected} negative cases rejected",
        )


# RC-044 (scu-2026-12, SPV2-DISPATCH-1 option (a); lifecycle phase 2 input
# contract). l9.projection/strategic-planner-value@2 and
# l9.compose/strategic-planner-value@2 (v3.49.0, RC-038) declare outputs
# .../strategic-planner-value/v2 and source-class dispatch, so each output
# resolves through a registered l9.source-class-payload-schema/v1 document whose
# top-level schema_id equals output.schema. Each document is the candidate-v2
# translation of exactly its @1 schema (pinned at its admitted digest), one shape
# per profile source class in order, each bound to its registered source:
# - projection: a class descriptor holds @1's properties for the sections the
#   class's selectors name; composition: @1's namespace object for the class;
# - @1 `properties` (and @1's own `fields` under terms, finding F-SPV-1) become
#   `fields`; every object is explicitly open; const, enum, min_items and
#   required are copied; no field, bound or required key is added;
# - Foundation CTO rulings: the one invariants[].id enum gains exactly RC-038's
#   declared delta (L9-DERIVED-001; min_items stays); a const/enum node @1 leaves
#   untyped takes the type its declared scalar values entail (F-SPV-3; compiler
#   schema_candidate_v2.py:251-253 @ 40a60d0 requires a type);
# - an open object @1 declares without properties (contracts[].outcomes) stays
#   without fields: UNKNOWN, operator question open (F-SPV-2).
# @1 stays pinned and keeps its own grammar.
SPV_PROJECTION_V1_PATH = "semantics/strategic_planner_value_projection.schema.yaml"
SPV_COMPOSITION_V1_PATH = "semantics/strategic_planner_value_composition.schema.yaml"
# Canonical-JSON digests of the admitted @1 schemas (v3.47.0).
SPV_V1_DIGESTS = {
    SPV_PROJECTION_V1_PATH: "cdcebfe47926d04389f15f5b03a6381cbe3c3cb75fd4564177861737c51f3d31",
    SPV_COMPOSITION_V1_PATH: "a29daade350debf2c60493cc75a68e3db880a4178e78c380e55578c5c6a9e676",
}
SPV_PROJECTION_PROFILE = "l9.projection/strategic-planner-value@2"
SPV_COMPOSITION_PROFILE = "l9.compose/strategic-planner-value@2"
# path -> (artifact_id, schema_id, document_kind, governed_by, @1 path)
SPV_V2_DOCUMENTS = {
    "semantics/strategic_planner_value_projection_v2.schema.yaml": (
        "l9.schema/strategic-planner-value-projection@2",
        "l9.projection.strategic-planner-value/v2",
        "projection_payload_schema",
        {"projection_profile_ref": SPV_PROJECTION_PROFILE},
        SPV_PROJECTION_V1_PATH,
    ),
    "semantics/strategic_planner_value_composition_v2.schema.yaml": (
        "l9.schema/strategic-planner-value-composition@2",
        "l9.composed-projection.strategic-planner-value/v2",
        "composition_payload_schema",
        {"composition_profile_ref": SPV_COMPOSITION_PROFILE},
        SPV_COMPOSITION_V1_PATH,
    ),
}


def _rc044_scalar_type(values: list) -> str | None:
    """The one candidate-v2 type the declared const/enum values entail, or None.

    Foundation CTO ruling (scu-2026-12): all strings -> string; all booleans ->
    boolean; the single value null -> null. Integer-valued numbers are ambiguous
    between integer and number, and a mixed set entails no one type: both are
    UNKNOWN and stay untyped.
    """
    if not values:
        return None
    if all(isinstance(v, str) for v in values):
        return "string"
    if all(isinstance(v, bool) for v in values):
        return "boolean"
    if values == [None]:
        return "null"
    return None


def _rc044_entailment_census(node: object, path: str, census: dict) -> None:
    """Count the untyped const/enum @1 nodes a descriptor translates, by entailed class; list the UNKNOWN ones."""
    if not isinstance(node, dict):
        return
    if node.get("type") is None and ("const" in node or "enum" in node):
        values = [node["const"]] if "const" in node else _list(node.get("enum"))
        kind = _rc044_scalar_type(values)
        if kind is None:
            census.setdefault("UNKNOWN", []).append(path)
        else:
            census[kind] = census.get(kind, 0) + 1
    for key in ("properties", "fields"):
        for name, child in _mapping(node.get(key)).items():
            _rc044_entailment_census(child, f"{path}.{name}", census)
    if "items" in node:
        _rc044_entailment_census(node["items"], f"{path}[]", census)


def _rc044_descriptor(node: dict) -> dict:
    """Translate one @1 node into candidate-v2, adding only an entailed scalar type."""
    out: dict = {}
    kind = node.get("type")
    if kind is None and ("const" in node or "enum" in node):
        kind = _rc044_scalar_type(
            [node["const"]] if "const" in node else _list(node.get("enum"))
        )
    if kind is not None:
        out["type"] = kind
    for key in ("const", "enum", "min_items"):
        if key in node:
            out[key] = copy.deepcopy(node[key])
    if kind == "object":
        out["additional_properties"] = True
        if "required" in node:
            out["required"] = list(node["required"])
        members = _mapping(node.get("properties")) or _mapping(node.get("fields"))
        if members:
            out["fields"] = {
                k: _rc044_descriptor(_mapping(v)) for k, v in members.items()
            }
    if kind == "array" and "items" in node:
        out["items"] = _rc044_descriptor(_mapping(node["items"]))
    return out


def _rc044_profile(docs: dict[str, dict], composition: bool) -> dict:
    if composition:
        entries = _list(_mapping(docs.get(COMPOSITION_PROFILES_PATH)).get("profiles"))
        wanted = SPV_COMPOSITION_PROFILE
    else:
        entries = _list(_mapping(docs.get(PROFILES_PATH)).get("projection_profiles"))
        wanted = SPV_PROJECTION_PROFILE
    found = [_mapping(p) for p in entries if _mapping(p).get("id") == wanted]
    return found[0] if len(found) == 1 else {}


def _rc044_sections(selectors: list) -> list[str]:
    out: list[str] = []
    for sel in selectors:
        match = re.match(r"\$\.([A-Za-z_][A-Za-z0-9_]*)", str(sel))
        if match and match.group(1) not in out:
            out.append(match.group(1))
    return out


def _rc044_apply_delta(descriptor: dict, section_path: list[str]) -> None:
    node = descriptor
    for key in section_path:
        node = _mapping(_mapping(node.get("fields")).get(key))
    ident = _mapping(_mapping(_mapping(node.get("items")).get("fields")).get("id"))
    delta = sorted(REFERENCE_CLOSURE_SUCCESSORS[SPV_PROJECTION_PROFILE][2])
    if isinstance(ident.get("enum"), list):
        ident["enum"].extend(x for x in delta if x not in ident["enum"])


# CAND-A4 (e519a3d3…): @1 requires authority_classes.global_governance and
# authority_classes.canonical.meaning but declares no descriptor for them. They are
# typed from the admitted same-record grammar: the authority_model source shape of
# l9.schema/domain-governance-projection@1 (admitted by ADR-033 at v3.36.0), read
# from that document, never copied.
SPV_SAME_RECORD_GRAMMAR = "semantics/domain_governance_projection.schema.yaml"


def _rc044_grammar_root(docs: dict[str, dict]) -> dict:
    for shape in _list(
        _mapping(docs.get(SPV_SAME_RECORD_GRAMMAR)).get("source_shapes")
    ):
        if _mapping(shape).get("source_class") == "authority_model":
            return _mapping(_mapping(shape).get("descriptor"))
    return {}


def _rc044_fill_required(node: dict, grammar: dict) -> None:
    fields = _mapping(node.get("fields"))
    gfields = _mapping(grammar.get("fields"))
    for key in _list(node.get("required")):
        if key not in fields and isinstance(gfields.get(key), dict):
            node.setdefault("fields", {})[key] = copy.deepcopy(gfields[key])
    for key, child in _mapping(node.get("fields")).items():
        if isinstance(child, dict) and isinstance(gfields.get(key), dict):
            _rc044_fill_required(child, gfields[key])


def _rc044_apply_same_record_grammar(descriptor: dict, docs: dict[str, dict]) -> None:
    node = _mapping(_mapping(descriptor.get("fields")).get("authority_classes"))
    grammar = _mapping(
        _mapping(_rc044_grammar_root(docs).get("fields")).get("authority_classes")
    )
    if node and grammar:
        _rc044_fill_required(node, grammar)


def _rc044_untyped_required(node: object, path: str, out: list[str]) -> None:
    """Required keys with no field descriptor (the compiler's required_field_missing_descriptor)."""
    if not isinstance(node, dict):
        return
    fields = _mapping(node.get("fields"))
    for key in _list(node.get("required")):
        if key not in fields:
            out.append(f"{path}.{key}")
    for key, child in fields.items():
        _rc044_untyped_required(child, f"{path}.{key}", out)
    if "items" in node:
        _rc044_untyped_required(node["items"], f"{path}[]", out)


# F-SPV-2 / D22W: contracts[].outcomes is a contract-local mapping from string keys
# to string values, never a global enum or shared key set. Typed additional_properties
# (a descriptor every key outside fields must satisfy) expresses exactly that.
SPV_OUTCOMES_VALUES = {"type": "string"}


def _rc044_apply_outcomes(descriptor: dict) -> None:
    node = descriptor
    if "contracts" in _mapping(node.get("fields")):
        node = _mapping(node["fields"]["contracts"])
    outcomes = _mapping(
        _mapping(_mapping(node.get("items")).get("fields")).get("outcomes")
    )
    if outcomes.get("type") == "object" and not outcomes.get("fields"):
        # exactly {type: object, fields: {}, additional_properties: {type: string}}
        outcomes["fields"] = {}
        outcomes["additional_properties"] = dict(SPV_OUTCOMES_VALUES)


def _rc044_apply_d22w(descriptor: dict) -> None:
    """Add the D22W-typed keys @1 leaves untyped; keep @1's own nodes (consts, cardinality)."""
    for name, node in _mapping(descriptor.get("fields")).items():
        if name in D22W_FIELD_TYPES and isinstance(node, dict):
            fields = node.setdefault("fields", {})
            for key, kind in D22W_FIELD_TYPES[name].items():
                fields.setdefault(key, {"type": kind})


def _rc044_d22w_identity_gaps(docs: dict[str, dict]) -> list[str]:
    """Each D22W section a consumer carries has exactly the D22W type grammar, so every
    consumer's repetition (auditor-execution@2, strategic-planner-value@2) is identical."""
    declared = {
        name: _rc034_digest(
            _d22w_normal_type(
                {"type": "object", "fields": {k: {"type": t} for k, t in keys.items()}}
            )
        )
        for name, keys in D22W_FIELD_TYPES.items()
    }
    gaps = []
    for path in (*SPV_V2_DOCUMENTS, AUDITOR_V2_SCHEMA_PATH):
        for shape in _list(_mapping(docs.get(path)).get("source_shapes")):
            if _mapping(shape).get("source_class") != "authority_model":
                continue
            fields = _mapping(_mapping(_mapping(shape).get("descriptor")).get("fields"))
            for name, node in fields.items():
                if name in declared and (
                    _rc034_digest(_d22w_normal_type(node)) != declared[name]
                ):
                    gaps.append(f"{path}: {name} differs from the D22W grammar")
    return gaps


def _rc044_expected(docs: dict[str, dict], path: str) -> dict:
    artifact_id, schema_id, kind, governed_by, v1_path = SPV_V2_DOCUMENTS[path]
    v1 = _mapping(_mapping(docs.get(v1_path)).get("properties"))
    projection = _rc044_profile(docs, composition=False)
    shapes = []
    for source_class, spec in _mapping(projection.get("sources")).items():
        refs = _rc043_registered_source(docs, source_class)
        if kind == "projection_payload_schema":
            descriptor = {
                "type": "object",
                "additional_properties": True,
                "fields": {
                    name: _rc044_descriptor(_mapping(v1.get(name)))
                    for name in _rc044_sections(_list(_mapping(spec).get("selectors")))
                },
            }
        else:
            descriptor = _rc044_descriptor(_mapping(v1.get(source_class)))
        if source_class == "invariants":
            _rc044_apply_delta(descriptor, ["invariants"])
        if source_class == "authority_model":
            _rc044_apply_d22w(descriptor)
            _rc044_apply_same_record_grammar(descriptor, docs)
        if source_class == "contracts":
            _rc044_apply_outcomes(descriptor)
        shapes.append(
            {
                "source_class": source_class,
                "source_ref": refs[0] if len(refs) == 1 else None,
                "descriptor": descriptor,
            }
        )
    return {
        "canonical": True,
        "schema": SOURCE_CLASS_PAYLOAD_SCHEMA,
        "artifact_id": artifact_id,
        "authority": {"owner": "Quantum-L9/.github"},
        "schema_id": schema_id,
        "document_kind": kind,
        "payload_validation": SOURCE_CLASS_DISPATCH_PROTOCOL,
        "descriptor_dialect": CANDIDATE_V2_DIALECT,
        "governed_by": governed_by,
        "source_shapes": shapes,
    }


def _rc044_dispatch(docs: dict[str, dict], path: str) -> list[str]:
    _, schema_id, kind, governed_by, _ = SPV_V2_DOCUMENTS[path]
    composition = kind == "composition_payload_schema"
    profile = _rc044_profile(docs, composition)
    pid = SPV_COMPOSITION_PROFILE if composition else SPV_PROJECTION_PROFILE
    gaps = []
    if not profile:
        return [f"{pid} not declared exactly once"]
    if _mapping(profile.get("output")).get("schema") != schema_id:
        gaps.append(f"{pid} must declare output {schema_id}")
    if profile.get("payload_validation") != SOURCE_CLASS_DISPATCH_PROTOCOL:
        gaps.append(f"{pid} must declare source-class dispatch")
    listed = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("artifact_schemas")
    )
    name = path.removeprefix("semantics/")
    if listed.count(name) != 1:
        gaps.append(f"{name} not listed exactly once in requires.artifact_schemas")
    resolving = [
        f
        for f in listed
        if _mapping(docs.get(f"semantics/{f}")).get("schema")
        == SOURCE_CLASS_PAYLOAD_SCHEMA
        and _mapping(docs.get(f"semantics/{f}")).get("schema_id") == schema_id
    ]
    if resolving != [name]:
        gaps.append(
            f"{schema_id} resolves through dispatch to {resolving}, not [{name}]"
        )
    doc = _mapping(docs.get(path))
    if _mapping(doc.get("governed_by")) != governed_by:
        gaps.append(f"{name} is not governed by exactly {pid}")
    return gaps


def _evaluate_rc044(docs: dict[str, dict], report: Report) -> None:
    for v1_path, digest in SPV_V1_DIGESTS.items():
        if _rc034_digest(_mapping(docs.get(v1_path))) != digest:
            report.fail("RC-044", v1_path, "digest", None, "@1 changed in place")
    if not _rc044_profile(docs, composition=False):
        report.fail(
            "RC-044", PROFILES_PATH, SPV_PROJECTION_PROFILE, None, "not declared once"
        )
        return
    for path in SPV_V2_DOCUMENTS:
        doc = _mapping(docs.get(path))
        if not doc:
            report.fail("RC-044", path, "file", None, "missing or unparsable")
            continue
        got = copy.deepcopy(doc)
        purpose = str(got.pop("purpose", "") or "")
        if next(iter(SPV_V2_DOCUMENTS[path][3].values())) not in purpose:
            report.fail(
                "RC-044", path, "purpose", None, "must name the governing @2 profile"
            )
        exp = _rc044_expected(docs, path)
        if _rc034_digest(got) != _rc034_digest(exp):
            diff = sorted(k for k in set(got) | set(exp) if got.get(k) != exp.get(k))
            report.fail(
                "RC-044",
                path,
                "contract",
                diff,
                "@2 must be the source-class dispatch translation of exactly @1 plus the rulings",
            )
        for gap in _rc044_dispatch(docs, path):
            report.fail("RC-044", path, "dispatch", None, gap)
        untyped: list[str] = []
        for shape in _list(doc.get("source_shapes")):
            _rc044_untyped_required(
                _mapping(_mapping(shape).get("descriptor")),
                str(_mapping(shape).get("source_class")),
                untyped,
            )
        if untyped:
            report.fail(
                "RC-044",
                path,
                "required_field_missing_descriptor",
                untyped,
                "a required key has no field descriptor; type it from admitted grammar or report UNKNOWN",
            )
    for gap in _rc044_d22w_identity_gaps(docs):
        report.fail("RC-044", D22W_SOURCE_PATH, "D22W identity", None, gap)


def check_rc044(docs: dict[str, dict], report: Report) -> None:
    before = len(report.failures)
    _evaluate_rc044(docs, report)
    if len(report.failures) != before:
        return
    proj, comp = list(SPV_V2_DOCUMENTS)

    def shape(d: dict, path: str, cls: str) -> dict:
        return next(x for x in d[path]["source_shapes"] if x["source_class"] == cls)

    def inv_id(d: dict, path: str) -> dict:
        desc = shape(d, path, "invariants")["descriptor"]
        return desc["fields"]["invariants"]["items"]["fields"]["id"]

    def d22w_admission(d: dict, path: str) -> dict:
        desc = shape(d, path, "authority_model")["descriptor"]
        return desc["fields"]["admission_rules"]

    def outcomes(d: dict, path: str) -> dict:
        desc = shape(d, path, "contracts")["descriptor"]
        return desc["fields"]["contracts"]["items"]["fields"]["outcomes"]

    def auth_classes(d: dict, path: str) -> dict:
        desc = shape(d, path, "authority_model")["descriptor"]
        return desc["fields"]["authority_classes"]

    def first_boolean(node: dict) -> dict:
        if node.get("type") == "boolean" and "const" in node:
            return node
        children = list(_mapping(node.get("fields")).values())
        if "items" in node:
            children.append(node["items"])
        for child in children:
            found = first_boolean(_mapping(child))
            if found:
                return found
        return {}

    cases = [
        (
            "global_governance descriptor dropped",
            lambda d: auth_classes(d, proj)["fields"].pop("global_governance"),
        ),
        (
            "canonical.meaning descriptor dropped",
            lambda d: auth_classes(d, comp)["fields"]["canonical"]["fields"].pop(
                "meaning"
            ),
        ),
        (
            "canonical.meaning typed otherwise than the same-record grammar",
            lambda d: auth_classes(d, proj)["fields"]["canonical"]["fields"].update(
                meaning={"type": "boolean"}
            ),
        ),
        (
            "same-record grammar edited (roles typed string)",
            lambda d: next(
                x
                for x in d[SPV_SAME_RECORD_GRAMMAR]["source_shapes"]
                if x["source_class"] == "authority_model"
            )["descriptor"]["fields"]["authority_classes"]["fields"][
                "global_governance"
            ]["fields"].update(roles={"type": "string"}),
        ),
        (
            "projection @1 edited",
            lambda d: d[SPV_PROJECTION_V1_PATH].update(purpose="x"),
        ),
        (
            "composition @1 edited",
            lambda d: d[SPV_COMPOSITION_V1_PATH].update(purpose="x"),
        ),
        (
            "projection: delta omitted",
            lambda d: inv_id(d, proj)["enum"].remove("L9-DERIVED-001"),
        ),
        (
            "composition: delta omitted",
            lambda d: inv_id(d, comp)["enum"].remove("L9-DERIVED-001"),
        ),
        (
            "projection: extra id added",
            lambda d: inv_id(d, proj)["enum"].append("L9-SCOPE-001"),
        ),
        (
            "composition: extra id added",
            lambda d: inv_id(d, comp)["enum"].append("L9-SCOPE-001"),
        ),
        (
            "projection: non-string id type",
            lambda d: inv_id(d, proj).update(type="integer"),
        ),
        ("composition: id type dropped", lambda d: inv_id(d, comp).pop("type")),
        (
            "projection: a boolean-entailed node typed string",
            lambda d: next(
                found
                for x in d[proj]["source_shapes"]
                if (found := first_boolean(x["descriptor"]))
            ).update(type="string"),
        ),
        (
            "projection: min_items raised to 13",
            lambda d: shape(d, proj, "invariants")["descriptor"]["fields"][
                "invariants"
            ].update(min_items=13),
        ),
        (
            "projection: outcomes turned into an enum (F-SPV-2)",
            lambda d: outcomes(d, proj).update(enum=["met", "not_met"]),
        ),
        (
            "composition: D22W boolean admission flag typed string",
            lambda d: d22w_admission(d, comp)["fields"][
                "changed_material_subject_requires_new_decision_unless_compatibility_preserves_it"
            ].update(type="string"),
        ),
        (
            "projection: D22W admission flag dropped",
            lambda d: d22w_admission(d, proj)["fields"].pop(
                "changed_material_subject_requires_new_decision_unless_compatibility_preserves_it"
            ),
        ),
        (
            "projection: D22W admission flag made required",
            lambda d: d22w_admission(d, proj)["required"].append(
                "changed_material_subject_requires_new_decision_unless_compatibility_preserves_it"
            ),
        ),
        (
            "D22W repetition differs in auditor-execution@2 (global_requirements typed string)",
            lambda d: next(
                x
                for x in d[AUDITOR_V2_SCHEMA_PATH]["source_shapes"]
                if x["source_class"] == "authority_model"
            )["descriptor"]["fields"]["admission_rules"]["fields"][
                "global_requirements"
            ].update(type="string"),
        ),
        (
            "projection: a type invented for outcomes (F-SPV-2)",
            lambda d: outcomes(d, proj).update(fields={"x": {"type": "string"}}),
        ),
        (
            "outcomes left an untyped open object",
            lambda d: outcomes(d, proj).update(additional_properties=True),
        ),
        (
            "outcomes values typed boolean",
            lambda d: outcomes(d, proj).update(
                additional_properties={"type": "boolean"}
            ),
        ),
        (
            "legacy schema-definition form",
            lambda d: d[proj].update(schema="l9.schema-definition/v1"),
        ),
        (
            "schema_id names v1",
            lambda d: d[comp].update(
                schema_id="l9.composed-projection.strategic-planner-value/v1"
            ),
        ),
        ("protocol dropped", lambda d: d[proj].pop("payload_validation")),
        (
            "successor_of on the dispatch document",
            lambda d: d[proj].update(
                successor_of="l9.schema/strategic-planner-value-projection@1"
            ),
        ),
        ("source classes reordered", lambda d: d[comp]["source_shapes"].reverse()),
        (
            "wrong source_ref",
            lambda d: shape(d, proj, "contracts").update(
                source_ref="l9.source/invariants@1"
            ),
        ),
        (
            "governed by @1",
            lambda d: d[comp]["governed_by"].update(
                composition_profile_ref="l9.compose/strategic-planner-value@1"
            ),
        ),
        (
            "not in the manifest",
            lambda d: d["semantics/generic_compiler_manifest.yaml"]["requires"][
                "artifact_schemas"
            ].remove(comp.removeprefix("semantics/")),
        ),
        (
            "a second schema claims the output",
            lambda d: (
                d.__setitem__("semantics/zz_dup.schema.yaml", copy.deepcopy(d[proj])),
                d["semantics/generic_compiler_manifest.yaml"]["requires"][
                    "artifact_schemas"
                ].append("zz_dup.schema.yaml"),
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        mutated = copy.deepcopy(docs)
        fn(mutated)
        probe = Report()
        _evaluate_rc044(mutated, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-044",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    # The ruling itself, one case per entailment class plus the ambiguous ones:
    # a descriptor claiming any other type than the one derived is refused.
    entailment = [
        ("string class typed integer", {"enum": ["a", "b"]}, "integer"),
        ("boolean class typed string", {"const": True}, "string"),
        ("null class typed string", {"const": None}, "string"),
        ("ambiguous integer values typed integer", {"enum": [1, 2]}, "integer"),
        ("ambiguous mixed values typed string", {"enum": ["a", True]}, "string"),
    ]
    for label, node, claimed in entailment:
        derived = _rc044_descriptor(node)
        if derived.get("type") != claimed:
            rejected += 1
        else:
            report.fail(
                "RC-044",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    census: dict = {}
    projection = _rc044_profile(docs, composition=False)
    for _, _, kind, _, v1_path in SPV_V2_DOCUMENTS.values():
        v1 = _mapping(_mapping(docs.get(v1_path)).get("properties"))
        for source_class, spec in _mapping(projection.get("sources")).items():
            names = (
                _rc044_sections(_list(_mapping(spec).get("selectors")))
                if kind == "projection_payload_schema"
                else [source_class]
            )
            for name in names:
                _rc044_entailment_census(v1.get(name), f"{v1_path}#$.{name}", census)
    unknown = census.pop("UNKNOWN", [])
    classes = ", ".join(f"{k} {census[k]}" for k in sorted(census)) or "none"
    if len(report.failures) == before:
        report.ok(
            "RC-044",
            "strategic-planner-value projection@2 and composition@2 are l9.source-class-payload-schema/v1 "
            "documents its @2 profiles resolve through source-class dispatch: each the candidate-v2 translation "
            "of exactly its @1 (pinned), plus RC-038's declared delta in the one invariant id enum and the scalar "
            f"type each untyped const/enum entails (entailed nodes over both documents: {classes}; UNKNOWN "
            f"ambiguous nodes: {len(unknown)}{': ' + ', '.join(unknown) if unknown else ''}); "
            f"admission_rules carries D22W's grammar identically to auditor-execution@2; contracts[].outcomes stays "
            f"open (candidate-v2 has no value descriptor); {rejected} negative cases rejected",
        )


# RC-046 (scu-2026-12, Quantum-L9/.github#307 WorkflowSpec authority, RG-07;
# lifecycle phase 2 input contract). The compiler already consumes
# l9.schema/workflow-spec@1 and l9.workflow-calculus/global@1 from its
# assumed_admitted_bundle (Quantum-L9/l9-semantic-compiler-engine@289ef236,
# authority/admitted/semantic-compiler-foundation/semantics/, assumption_basis
# explicit_user_instruction). Those bytes are a witness only, vendored
# byte-identical under ops/fixtures/workflow-spec/witnesses/. The candidate
# canonical sources adopt them verbatim, so the lock's assumed digests equal the
# candidate's and nothing the compiler consumes changes. RC-046 pins the witness,
# the adoption, the identities and registration, keeps the phase guards (a
# workflow definition, success or receipt is never execution authority or
# admission), and requires every stated rule to carry a recorded disposition:
# none has an admitted solver, so each stays UNKNOWN with the compiler as owner.
WORKFLOW_SPEC = "semantics/workflow_spec.schema.yaml"
WORKFLOW_CALCULUS = "semantics/workflow_calculus.yaml"
WORKFLOW_WITNESS_DIR = "ops/fixtures/workflow-spec/witnesses"
# sha256 of the raw bytes at l9-semantic-compiler-engine@289ef2366a7401459b5bb95fea433f3991310664.
WORKFLOW_WITNESSES = {
    WORKFLOW_CALCULUS: (
        "workflow_calculus.yaml",
        "a0094d1bb0242dc7b24ebe332bd18a813ba9953012e70890f618f9009690a0c6",
    ),
    WORKFLOW_SPEC: (
        "workflow_spec.schema.yaml",
        "547e6e3bc1438c46da6dc57848c8c6d111989148b83721f16fb9aa22f941b644",
    ),
}
WORKFLOW_IDENTITY = {
    WORKFLOW_CALCULUS: (
        "l9.source/workflow-calculus@1",
        "l9.workflow-calculus/v1",
        "l9.workflow-calculus/global@1",
    ),
    WORKFLOW_SPEC: (
        "l9.source/workflow-spec-schema@1",
        "l9.schema-definition/v1",
        "l9.schema/workflow-spec@1",
    ),
}
WORKFLOW_PAYLOAD = "l9.workflow-spec/v1"
# Positive instance witness: the engine's own WorkflowSpec (repository root
# workflow-spec.yaml at 289ef236), which the compiler's validate-seeds accepts.
WORKFLOW_INSTANCE = "l9-semantic-compiler-engine.workflow-spec.yaml"
WORKFLOW_INSTANCE_SHA256 = (
    "b3b95a0a8467be34752b847bfe09cdab51d5e709e0ff625463797beb25413f2b"
)
# Phase guards: declaration, success and receipts are never authority or admission.
WORKFLOW_PHASE_GUARDS = {
    WORKFLOW_CALCULUS: (
        ("rules",),
        [
            "workflow_definition_does_not_grant_execution_authority",
            "workflow_success_does_not_imply_semantic_admission",
            "step_implementation_does_not_define_step_correctness",
        ],
    ),
    WORKFLOW_SPEC: (
        ("semantic_rules",),
        [
            "workflow_spec_is_scoped_semantics_not_global_authority",
            "workflow_receipts_are_evidence_not_execution_authority",
        ],
    ),
}
# Every stated rule, with its disposition: no admitted solver evaluates any of
# them, so each is UNKNOWN, owner the compiler that consumes WorkflowSpecs.
WORKFLOW_RULE_DISPOSITIONS = {
    WORKFLOW_CALCULUS: {
        ("rules",): [
            "workflow_definition_does_not_grant_execution_authority",
            "workflow_success_does_not_imply_semantic_admission",
            "step_implementation_does_not_define_step_correctness",
            "missing_required_input_remains_blocking_or_unknown_per_workflow_contract",
            "workflow_specialization_may_narrow_but_not_weaken_applicable_global_semantics",
        ],
        ("recovery", "generic_rules"): [
            "interruption_does_not_rewrite_completed_history",
            "continuation_requires_current_predecessor_evidence_when_the_workflow_contract_requires_it",
            "stale_predecessor_evidence_must_not_be_consumed",
            "recovery_frontier_is_evidence_derived_not_authority_creating",
        ],
    },
    WORKFLOW_SPEC: {
        ("semantic_rules",): [
            "workflow_spec_is_scoped_semantics_not_global_authority",
            "calculus_ref_must_resolve",
            "material_unknowns_remain_explicit",
            "blank_or_omitted_values_must_not_be_silently_defaulted",
            "workflow_receipts_are_evidence_not_execution_authority",
            "workflow_specific_rules_must_not_be_globalized_implicitly",
        ],
    },
}
WORKFLOW_RULE_OWNER = "Quantum-L9/l9-semantic-compiler-engine"


def _rc046_at(doc: object, path: tuple) -> object:
    for seg in path:
        doc = _mapping(doc).get(seg)
    return doc


def _evaluate_rc046(
    docs: dict[str, dict], raw: dict[str, bytes], report: Report
) -> None:
    def fail(path, field, why, value=None):
        report.fail("RC-046", path, field, value, why)

    sources = _mapping(docs.get("semantics/canonical_sources.yaml")).get("sources")
    by_id = {e.get("id"): e for e in _list(sources) if isinstance(e, dict)}
    catalogs = _list(
        _mapping(
            _mapping(docs.get("semantics/generic_compiler_manifest.yaml")).get(
                "requires"
            )
        ).get("semantic_catalogs")
    )
    artifact_ids: dict[str, list[str]] = {}
    for p, d in docs.items():
        if p.startswith("semantics/") and isinstance(d, dict):
            aid = d.get("artifact_id")
            if isinstance(aid, str):
                artifact_ids.setdefault(aid, []).append(p)

    for path, (name, digest) in WORKFLOW_WITNESSES.items():
        witness = raw.get("witness:" + name)
        if witness is None:
            fail(f"{WORKFLOW_WITNESS_DIR}/{name}", "witness", "witness file missing")
            continue
        actual = hashlib.sha256(witness).hexdigest()
        if actual != digest:
            fail(
                f"{WORKFLOW_WITNESS_DIR}/{name}",
                "sha256",
                f"witness bytes differ from the engine's at 289ef236 ({digest})",
                actual,
            )
        if raw.get(path) != witness:
            fail(path, "bytes", "candidate source is not byte-identical to its witness")
        doc = _mapping(docs.get(path))
        source_id, schema, artifact_id = WORKFLOW_IDENTITY[path]
        if doc.get("schema") != schema:
            fail(path, "schema", f"expected {schema}", doc.get("schema"))
        if doc.get("artifact_id") != artifact_id:
            fail(path, "artifact_id", f"expected {artifact_id}", doc.get("artifact_id"))
        if artifact_ids.get(artifact_id, []) != [path]:
            fail(
                path,
                "artifact_id",
                "artifact id must be declared by exactly this source",
                artifact_ids.get(artifact_id),
            )
        if _mapping(doc.get("authority")).get("owner") != "Quantum-L9/.github":
            fail(path, "authority.owner", "owner must be Quantum-L9/.github")
        entry = _mapping(by_id.get(source_id))
        want = {
            "path": path,
            "format": "yaml",
            "canonical": True,
            "projection_allowed": True,
            "derivation_allowed": False,
        }
        got = {k: entry.get(k) for k in want}
        if got != want:
            fail(
                "semantics/canonical_sources.yaml",
                source_id,
                f"registration must be exactly {want}",
                got,
            )
        if catalogs.count(path.removeprefix("semantics/")) != 1:
            fail(
                "semantics/generic_compiler_manifest.yaml",
                "requires.semantic_catalogs",
                f"{path} must be listed exactly once",
            )
        guard_path, guards = WORKFLOW_PHASE_GUARDS[path]
        stated = _list(_rc046_at(doc, guard_path))
        for g in guards:
            if g not in stated:
                fail(path, ".".join(guard_path), f"phase guard {g} missing")
        for rule_path, recorded in WORKFLOW_RULE_DISPOSITIONS[path].items():
            stated = _list(_rc046_at(doc, rule_path))
            if stated != recorded:
                fail(
                    path,
                    ".".join(rule_path),
                    "stated rules differ from the recorded UNKNOWN dispositions "
                    f"(owner {WORKFLOW_RULE_OWNER}); record a disposition for each rule",
                    stated,
                )

    spec = _mapping(docs.get(WORKFLOW_SPEC))
    instance_path = f"{WORKFLOW_WITNESS_DIR}/{WORKFLOW_INSTANCE}"
    data = raw.get("witness:" + WORKFLOW_INSTANCE)
    if data is None or hashlib.sha256(data).hexdigest() != WORKFLOW_INSTANCE_SHA256:
        fail(
            instance_path,
            "sha256",
            "instance witness bytes differ from the engine's at 289ef236",
        )
    else:
        instance = yaml.safe_load(data.decode("utf-8"))
        for msg in _rc042_shape(instance, spec):
            fail(instance_path, "structure", f"instance witness rejected: {msg}")
        # calculus_ref_must_resolve, witnessed for this instance only; no general solver.
        ref = _mapping(_mapping(instance).get("workflow")).get("calculus_ref")
        if not artifact_ids.get(ref):
            fail(
                instance_path,
                "workflow.calculus_ref",
                "instance names a calculus no canonical source declares",
                ref,
            )
        for key in _list(spec.get("required")):
            probe = copy.deepcopy(instance)
            _mapping(probe).pop(key, None)
            if not _rc042_shape(probe, spec):
                fail(
                    WORKFLOW_SPEC, "required", f"an instance without {key} was accepted"
                )
    spec = _mapping(docs.get(WORKFLOW_SPEC))
    props = _mapping(spec.get("properties"))
    if _mapping(props.get("schema")).get("const") != WORKFLOW_PAYLOAD:
        fail(WORKFLOW_SPEC, "properties.schema.const", f"expected {WORKFLOW_PAYLOAD}")
    if "calculus_ref" not in _list(_mapping(props.get("workflow")).get("required")):
        fail(
            WORKFLOW_SPEC,
            "properties.workflow.required",
            "a WorkflowSpec must name its calculus (calculus_ref)",
        )


def check_rc046(root: Path, docs: dict[str, dict], report: Report) -> None:
    raw: dict[str, bytes] = {}
    try:
        raw["witness:" + WORKFLOW_INSTANCE] = (
            root / WORKFLOW_WITNESS_DIR / WORKFLOW_INSTANCE
        ).read_bytes()
    except OSError:
        pass
    for path, (name, _digest) in WORKFLOW_WITNESSES.items():
        for key, file in (
            ("witness:" + name, root / WORKFLOW_WITNESS_DIR / name),
            (path, root / path),
        ):
            try:
                raw[key] = file.read_bytes()
            except OSError:
                pass
    before = len(report.failures)
    _evaluate_rc046(docs, raw, report)
    if len(report.failures) != before:
        return

    def m(fn):
        d = copy.deepcopy(docs)
        r = dict(raw)
        fn(d, r)
        return d, r

    c = lambda d: d[WORKFLOW_CALCULUS]
    s = lambda d: d[WORKFLOW_SPEC]
    srcs = lambda d: d["semantics/canonical_sources.yaml"]["sources"]

    def unregister(source_id):
        return lambda d, r: srcs(d).__setitem__(
            slice(None), [e for e in srcs(d) if e.get("id") != source_id]
        )

    def reg(source_id, **kw):
        return lambda d, r: next(e for e in srcs(d) if e.get("id") == source_id).update(
            **kw
        )

    cases = [
        (
            "calculus witness bytes altered",
            lambda d, r: r.__setitem__(
                "witness:workflow_calculus.yaml",
                r["witness:workflow_calculus.yaml"] + b"\n",
            ),
        ),
        (
            "schema witness missing",
            lambda d, r: r.pop("witness:workflow_spec.schema.yaml"),
        ),
        (
            "candidate calculus diverges from witness",
            lambda d, r: r.__setitem__(
                WORKFLOW_CALCULUS, r[WORKFLOW_CALCULUS] + b"# x\n"
            ),
        ),
        (
            "candidate schema diverges from witness",
            lambda d, r: r.__setitem__(WORKFLOW_SPEC, r[WORKFLOW_SPEC] + b"# x\n"),
        ),
        (
            "instance witness bytes altered",
            lambda d, r: r.__setitem__(
                "witness:" + WORKFLOW_INSTANCE,
                r["witness:" + WORKFLOW_INSTANCE] + b"\n",
            ),
        ),
        (
            "instance witness missing",
            lambda d, r: r.pop("witness:" + WORKFLOW_INSTANCE),
        ),
        (
            "schema demands a field the instance lacks",
            lambda d, r: s(d)["properties"]["workflow"]["required"].append(
                "owner_team"
            ),
        ),
        (
            "schema types a field the instance carries otherwise",
            lambda d, r: s(d)["properties"]["passes"].update(type="object"),
        ),
        (
            "instance calculus unresolvable",
            lambda d, r: c(d).update(artifact_id="l9.workflow-calculus/other@1"),
        ),
        (
            "calculus artifact id renamed",
            lambda d, r: c(d).update(artifact_id="l9.workflow-calculus/global@2"),
        ),
        (
            "schema artifact id declared twice",
            lambda d, r: d.__setitem__(
                "semantics/x_dup.yaml", {"artifact_id": "l9.schema/workflow-spec@1"}
            ),
        ),
        (
            "payload id renamed",
            lambda d, r: s(d)["properties"]["schema"].update(
                const="l9.workflow-spec/v2"
            ),
        ),
        (
            "calculus_ref optional",
            lambda d, r: s(d)["properties"]["workflow"]["required"].remove(
                "calculus_ref"
            ),
        ),
        (
            "owner changed",
            lambda d, r: c(d)["authority"].update(
                owner="Quantum-L9/l9-semantic-compiler-engine"
            ),
        ),
        ("calculus unregistered", unregister("l9.source/workflow-calculus@1")),
        ("schema unregistered", unregister("l9.source/workflow-spec-schema@1")),
        (
            "schema derivation allowed",
            reg("l9.source/workflow-spec-schema@1", derivation_allowed=True),
        ),
        (
            "registered at another path",
            reg("l9.source/workflow-calculus@1", path="semantics/workflow.yaml"),
        ),
        (
            "not in the manifest",
            lambda d, r: d["semantics/generic_compiler_manifest.yaml"]["requires"][
                "semantic_catalogs"
            ].remove("workflow_calculus.yaml"),
        ),
        (
            "no-execution-authority guard dropped",
            lambda d, r: c(d)["rules"].remove(
                "workflow_definition_does_not_grant_execution_authority"
            ),
        ),
        (
            "success-is-not-admission guard dropped",
            lambda d, r: c(d)["rules"].remove(
                "workflow_success_does_not_imply_semantic_admission"
            ),
        ),
        (
            "receipts-are-evidence guard dropped",
            lambda d, r: s(d)["semantic_rules"].remove(
                "workflow_receipts_are_evidence_not_execution_authority"
            ),
        ),
        (
            "rule added without a disposition",
            lambda d, r: s(d)["semantic_rules"].append(
                "workflow_success_admits_outputs"
            ),
        ),
        (
            "recovery rule without a disposition",
            lambda d, r: c(d)["recovery"]["generic_rules"].append(
                "recovery_frontier_grants_continuation_authority"
            ),
        ),
    ]
    rejected = 0
    for label, fn in cases:
        probe = Report()
        _evaluate_rc046(*m(fn), probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-046",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-046",
            "workflow-spec@1 (payload l9.workflow-spec/v1) and workflow-calculus/global@1 are byte-identical "
            "to the compiler's byte-pinned assumed_admitted_bundle witness (engine 289ef236); the engine's own WorkflowSpec "
            "(byte-pinned instance witness) passes the schema and its calculus_ref resolves; registered once "
            "as canonical non-derivable sources owned by Quantum-L9/.github and listed in the compiler manifest; "
            "the phase guards stand (a definition, success or receipt is never execution authority or "
            "admission); every stated rule carries a recorded UNKNOWN disposition, owner the compiler "
            f"(phase 2 input contract, no realization claimed); {rejected} negative cases rejected",
        )


# RC-047 (scu-2026-12, RG-09; lifecycle phase 1/2 input contract, document-
# decidable). implementation_ir@1 and @2 carry unresolved[].result as an enum
# copied from resolution_model.yaml#result_domain minus `resolved` (semantic rule
# each_unresolved_entry_result_is_the_resolution_model_result_...). The compiler
# keeps a private copy of the same set (UNRESOLVED_RESULTS, implementation.py:47
# at engine 081c9739), read by the implementation-IR rule and provider
# compatibility. RC-047 binds both copies to the admitted domain: the expected
# set is read from resolution_model.yaml, never restated here. No admitted file
# is edited and no realization is claimed. Typed UNKNOWNs: requirement classes
# and hardness have no consumer yet; the admitted product-topology-ir/v1 ->
# requirement-ir/v1 transition (ir_catalog.yaml) has no execution witness
# (owner: the compiler).
RC047_RESOLUTION = "semantics/resolution_model.yaml"
RC047_RESOLVED = "resolved"
RC047_SCHEMAS = (
    "semantics/implementation_ir.schema.yaml",
    "semantics/implementation_ir_v2.schema.yaml",
)
RC047_WITNESS_DIR = "ops/fixtures/result-domain/witnesses"
RC047_WITNESS = "l9-semantic-compiler-engine.implementation.py-L42-50.txt"
# sha256 of implementation.py:42-50 at engine 081c9739 (file sha256 f978e565…,
# 59128 bytes, verified by the compiler lane; identical at 289ef236).
RC047_WITNESS_SHA256 = (
    "d3209e5b9365aeb94d255b6fbd3dab42199cbd918998cf2ca6471410a45b61fc"
)
RC047_WITNESS_NAME = "UNRESOLVED_RESULTS"


def _rc047_witness_tuple(data: bytes):
    import ast

    try:
        tree = ast.parse(data.decode("utf-8"))
    except (SyntaxError, UnicodeDecodeError):
        return None
    for node in tree.body:
        if (
            isinstance(node, ast.Assign)
            and len(node.targets) == 1
            and isinstance(node.targets[0], ast.Name)
            and node.targets[0].id == RC047_WITNESS_NAME
        ):
            try:
                value = ast.literal_eval(node.value)
            except ValueError:
                return None
            return list(value) if isinstance(value, tuple) else None
    return None


def _evaluate_rc047(docs: dict[str, dict], raw: bytes | None, report: Report) -> None:
    def fail(path, field, why, value=None):
        report.fail("RC-047", path, field, value, why)

    domain = list(_mapping(_mapping(docs.get(RC047_RESOLUTION)).get("result_domain")))
    if RC047_RESOLVED not in domain or len(domain) < 2:
        fail(
            RC047_RESOLUTION,
            "result_domain",
            "must declare `resolved` and at least one non-resolved result",
            domain,
        )
        return
    expected = [r for r in domain if r != RC047_RESOLVED]
    for path in RC047_SCHEMAS:
        entry = _mapping(
            _mapping(
                _mapping(
                    _mapping(_mapping(docs.get(path)).get("properties")).get(
                        "unresolved"
                    )
                ).get("items")
            ).get("properties")
        ).get("result")
        enum = _list(_mapping(entry).get("enum"))
        if enum != expected:
            fail(
                path,
                "properties.unresolved.items.properties.result.enum",
                "must equal resolution_model result_domain minus resolved, in order",
                enum,
            )
    if raw is None or hashlib.sha256(raw).hexdigest() != RC047_WITNESS_SHA256:
        fail(
            f"{RC047_WITNESS_DIR}/{RC047_WITNESS}",
            "sha256",
            "witness bytes differ from the relayed excerpt",
        )
        return
    _rc047_check_witness_tuple(docs, raw, report)


def _rc047_check_witness_tuple(
    docs: dict[str, dict], raw: bytes, report: Report
) -> None:
    """The compiler's private copy equals result_domain minus resolved, as a set."""
    domain = list(_mapping(_mapping(docs.get(RC047_RESOLUTION)).get("result_domain")))
    expected = {r for r in domain if r != RC047_RESOLVED}
    observed = _rc047_witness_tuple(raw)
    if observed is None or set(observed) != expected or len(observed) != len(expected):
        report.fail(
            "RC-047",
            f"{RC047_WITNESS_DIR}/{RC047_WITNESS}",
            RC047_WITNESS_NAME,
            observed,
            "compiler copy differs from result_domain minus resolved (a finding for the compiler lane)",
        )


def check_rc047(root: Path, docs: dict[str, dict], report: Report) -> None:
    try:
        raw = (root / RC047_WITNESS_DIR / RC047_WITNESS).read_bytes()
    except OSError:
        raw = None
    before = len(report.failures)
    _evaluate_rc047(docs, raw, report)
    if len(report.failures) != before:
        return

    def enum_of(d, path):
        return d[path]["properties"]["unresolved"]["items"]["properties"]["result"][
            "enum"
        ]

    v1, v2 = RC047_SCHEMAS
    rd = lambda d: d[RC047_RESOLUTION]["result_domain"]
    cases = [
        ("v1 enum loses a result", lambda d, r: (enum_of(d, v1).remove("unsat"), r)[1]),
        ("v2 enum loses a result", lambda d, r: (enum_of(d, v2).remove("unsat"), r)[1]),
        (
            "v1 enum gains an undeclared result",
            lambda d, r: (enum_of(d, v1).append("blocked"), r)[1],
        ),
        (
            "v2 enum gains an undeclared result",
            lambda d, r: (enum_of(d, v2).append("blocked"), r)[1],
        ),
        (
            "v1 enum admits resolved",
            lambda d, r: (enum_of(d, v1).append(RC047_RESOLVED), r)[1],
        ),
        (
            "v2 enum admits resolved",
            lambda d, r: (enum_of(d, v2).append(RC047_RESOLVED), r)[1],
        ),
        ("v1 enum reordered", lambda d, r: (enum_of(d, v1).reverse(), r)[1]),
        (
            "result_domain gains a result",
            lambda d, r: (rd(d).__setitem__("deferred", "x"), r)[1],
        ),
        (
            "result_domain loses a result",
            lambda d, r: (rd(d).pop("ambiguous"), r)[1],
        ),
        (
            "result_domain loses resolved",
            lambda d, r: (rd(d).pop(RC047_RESOLVED), r)[1],
        ),
        ("witness bytes altered", lambda d, r: r + b"\n"),
        ("witness missing", lambda d, r: None),
    ]
    rejected = 0
    for label, fn in cases:
        d = copy.deepcopy(docs)
        r = fn(d, raw)
        probe = Report()
        _evaluate_rc047(d, r, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-047",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    # The witness tuple drifting is checked on parsed bytes, so it is proven with
    # a substituted excerpt whose digest is recomputed for the probe only.
    for label, text in (
        ("witness copy loses a result", '"unresolved", "incompatible", "unsat"'),
        (
            "witness copy admits resolved",
            '"resolved", "unresolved", "incompatible", "unsat", "ambiguous"',
        ),
    ):
        old = '"unresolved", "incompatible", "unsat", "ambiguous"'
        drifted = raw.replace(old.encode(), text.encode(), 1)
        probe = Report()
        _rc047_check_witness_tuple(docs, drifted, probe)
        if probe.failures:
            rejected += 1
        else:
            report.fail(
                "RC-047",
                VALIDATOR_PATH,
                "negative case",
                label,
                "mutation was accepted",
            )
    if len(report.failures) == before:
        report.ok(
            "RC-047",
            "implementation_ir@1 and @2 unresolved[].result equal resolution_model result_domain minus resolved "
            "(read, not restated), and the compiler's relayed private copy (UNRESOLVED_RESULTS, implementation.py:47 "
            "at engine 081c9739, excerpt byte-pinned) equals it; requirement classes and hardness have no consumer "
            "(UNKNOWN); the product-topology-ir to requirement-ir transition is admitted but no witness shows the "
            f"compiler performing it (UNKNOWN, owner compiler); {rejected} negative cases rejected",
        )


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--root",
        type=Path,
        default=Path(__file__).resolve().parent.parent,
        help="repository root (default: parent of scripts/)",
    )
    parser.add_argument(
        "--release",
        default=None,
        help="release record version under docs/semantic-foundation/ (default: highest)",
    )
    args = parser.parse_args(argv)
    root = args.root.resolve()
    if not (root / "semantics").is_dir():
        print(f"FAIL SC-000 validator: {root} has no semantics/ directory")
        return 2
    report = Report()
    observed = candidate_snapshot(root)
    docs = check_sc001(root, report)
    check_sc002(root, docs, report)
    check_sc003(docs, report)
    check_sc004(root, docs, report)
    check_sc005(docs, report)
    check_sc006(docs, report)
    check_sc007(docs, report)
    release = _release_under_validation(root, args.release)
    check_sc008(root, release, report)
    check_derivation_sources(
        "RC-001", "semantics/capabilities.yaml", root, docs, report
    )
    check_derivation_sources("RC-002", "semantics/lifecycle.yaml", root, docs, report)
    check_derivation_sources(
        "RC-011", "semantics/receipt_catalog.yaml", root, docs, report
    )
    check_rc050(docs, report)
    check_rc003(docs, report)
    check_rc004(docs, report)
    check_rc005(docs, report)
    check_rc006(docs, report)
    check_rc009(docs, report)
    check_rc012(docs, report)
    check_rc013(docs, report)
    check_rc014(docs, report)
    check_rc015(docs, report)
    check_rc016(docs, report)
    check_rc017(docs, report)
    check_rc018(docs, report)
    check_rc019(docs, report)
    check_rc020(docs, report)
    check_rc021(docs, report)
    check_rc022(docs, report)
    check_rc023(docs, report)
    check_rc024(docs, report)
    check_rc025(docs, report)
    check_rc026(docs, report)
    check_rc027(docs, report)
    check_rc028(docs, report)
    check_rc029(root, docs, report)
    check_rc030(docs, report)
    check_rc032(docs, report)
    check_rc033(docs, report)
    rc034_cases = check_rc034(docs, report)
    check_rc035(root, docs, report)
    check_rc036(root, docs, report)
    check_rc053(root, docs, report)
    check_rc045(root, docs, report)
    rc037_cases = check_rc037(docs, report)
    check_rc038(docs, report)
    check_rc039(docs, report)
    check_rc040_selection(root, docs, report)
    check_rc040(docs, report)
    check_rc040_composition_root(root, docs, report)
    check_rc041(docs, report)
    check_rc048(docs, report)
    check_rc049(root, docs, report)
    check_rc052(root, docs, report)
    check_rc042(root, docs, report)
    check_rc043(docs, report)
    check_rc044(docs, report)
    check_rc046(root, docs, report)
    check_rc047(root, docs, report)
    check_rc037_release_record(root, release, rc037_cases, rc034_cases, report)
    check_sc009(observed, root, report)
    for line in report.passes:
        print(line)
    for line in report.failures:
        print(line)
    _publish_ci_result(report)
    if report.failures:
        print(
            f"FAIL semantic-foundation closure: {len(report.failures)} unresolved (SC-010 fail-closed)"
        )
        return 1
    print("PASS SC-010 no unresolved references")
    print("PASS semantic-foundation closure")
    return 0


_FAIL_LINE = re.compile(r"^FAIL (\S+) (\S+) (.*)$")
_SUMMARY_FAIL_CAP = 50


def _publish_ci_result(report: Report) -> None:
    """On GitHub Actions, surface the result beyond the raw log (L9-SIGNAL-001).

    Each FAIL becomes an ::error annotation on its path, and the job summary
    gets the pass/fail counts and every FAIL line (capped, with the remainder
    counted). Writes only the runner's summary file, never the repository, so
    SC-009 stays observational. A no-op outside Actions.
    """
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    for line in report.failures:
        match = _FAIL_LINE.match(line)
        if match:
            check, path, rest = match.groups()
            print(f"::error file={path},title=semantic closure {check}::{rest}")
        else:
            print(f"::error title=semantic closure::{line}")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if not summary:
        return
    verdict = "FAIL" if report.failures else "PASS"
    lines = [
        "### Semantic-foundation closure (scripts/validate-semantics.py)",
        "",
        f"**{verdict}**: {len(report.passes)} checks passed, {len(report.failures)} failed.",
    ]
    if report.failures:
        shown = report.failures[:_SUMMARY_FAIL_CAP]
        lines += ["", "~~~~", *shown, "~~~~"]
        if len(report.failures) > len(shown):
            lines.append(f"+{len(report.failures) - len(shown)} more in the job log")
    with open(summary, "a", encoding="utf-8") as stream:
        stream.write("\n".join(lines) + "\n\n")


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
