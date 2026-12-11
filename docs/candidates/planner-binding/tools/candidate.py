#!/usr/bin/env python3
"""FND-L3: render and apply the strategic-planner@2 domain consumer binding candidate.

This tool writes only into the checkout it is given (a scratch tree). It never edits the
repository it lives in, never chooses a skill version, and never declares a migration
disposition resolved: those are owner decisions recorded in the candidate README.

  render  --variant A|B [--skill-md PATH | --structural-skill-version V] [--out FILE]
          Print the binding block. Variant A carries the predecessor's conditional
          l9.projection/contracts-conformance@1 unchanged; variant B selects its admitted
          successor @2 (ADR-043 D12). The entrypoint is resolved only when a skill version
          is supplied: --skill-md reads `metadata.version` from the actual SKILL.md
          frontmatter (the sanctioned pin route); --structural-skill-version is a labelled
          structural witness value that is never a pin. Without either, the entrypoint
          stays `unresolved` with its reason, as RC-034 COMPOSE-003 requires.
  apply   --checkout DIR --block FILE --variant A|B
          Insert the block after the last binding of semantics/domain_consumer_bindings.yaml,
          add the id to DOMAIN_BINDING_IDS in scripts/validate-semantics.py and, for variant
          B, apply the minimal successor-aware BINDING-001 resolution.

Exit codes: 0 done, 1 a precondition failed (nothing written), 2 usage.
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

BINDING_ID = "l9.domain-consumer-binding/strategic-planner@2"
PREDECESSOR_ID = "l9.domain-consumer-binding/strategic-planner@1"
SKILL_PATH = "skills/l9-strategic-plan/SKILL.md"
SKILL_NAME = "l9-strategic-plan"
REPOSITORY_REF = "l9.repository-registry/global@1#cursor-governance"
VERSION = re.compile(r"^\d+\.\d+\.\d+$")

UNRESOLVED_ENTRYPOINT = """  - coordinate: entrypoint
    reason: >-
      skills/l9-strategic-plan/SKILL.md in the registered cursor-governance repository declares no
      metadata.version, so the exact path, skill name and version cannot all be bound.
    blocks: binding_activation
"""
UNRESOLVED_MIGRATION = """  - coordinate: predecessor_migration_dispositions
    reason: >-
      The fourteen predecessor selections absent from the bound domains each have a candidate
      disposition by an admitted record (docs/candidates/planner-binding/evidence/migration_dispositions.json);
      the owner has not recorded acceptance of them.
    blocks: consumer_migration
"""


def _frontmatter_version(skill_md: Path) -> str | None:
    text = skill_md.read_text("utf-8")
    if not text.startswith("---\n"):
        return None
    end = text.find("\n---", 4)
    if end < 0:
        return None
    in_metadata = False
    for line in text[4:end].splitlines():
        if not line.startswith(" "):
            in_metadata = line.rstrip() == "metadata:"
            continue
        match = re.match(r"^\s+version:\s*['\"]?([^'\"\s]+)['\"]?\s*$", line)
        if in_metadata and match:
            return match.group(1)
    return None


def render(variant: str, skill_version: str | None) -> str:
    conformance = "1" if variant == "A" else "2"
    lines = [
        f"- id: {BINDING_ID}",
        f"  successor_of: {PREDECESSOR_ID}",
        "  consumer:",
        "    kind: skill",
        "    identity: strategic-planner",
        f"    repository_ref: {REPOSITORY_REF}",
    ]
    if skill_version:
        lines += [
            "    entrypoint:",
            f"      path: {SKILL_PATH}",
            f"      skill_name: {SKILL_NAME}",
            f"      skill_version: {skill_version}",
        ]
    else:
        lines.append("    entrypoint: unresolved")
    lines += [
        "  predecessor_profiles:",
        "  - l9.projection/strategic-planner-value@1",
        "  - l9.projection/strategic-planner-interaction@1",
        "  requires:",
        "  - l9.projection/strategic-value@1",
        "  - l9.projection/architecture@1",
        "  - l9.projection/signals@1",
        "  - l9.projection/governance@1",
        "  - l9.projection/evidence-provenance@1",
        "  - l9.projection/capabilities-dependencies@1",
        "  conditional:",
        f"  - profile: l9.projection/contracts-conformance@{conformance}",
        "    activation: explicit_task_requirement",
        "  - profile: l9.projection/identity-attribution@1",
        "    activation: explicit_task_requirement",
        "  authority:",
        "    binding_grants_permissions: false",
        "    action_authority: externally_resolved",
        "  unresolved:",
    ]
    out = "\n".join(lines) + "\n"
    if not skill_version:
        out += UNRESOLVED_ENTRYPOINT
    return out + UNRESOLVED_MIGRATION


BINDING_001_OLD = (
    '    domain_profile_ids = {f"l9.projection/{n}@1": n for n in DOMAIN_NAMES}\n'
)
BINDING_001_NEW = (
    '    domain_profile_ids = {f"l9.projection/{n}@1": n for n in DOMAIN_NAMES}\n'
    "    # A binding may select an admitted domain successor (ADR-043 D6/D12); it resolves\n"
    "    # to the same domain record, whose sources the successor keeps unchanged.\n"
    "    domain_profile_ids.update(\n"
    '        {f"l9.projection/{n}@{v}": n for n, vs in DOMAIN_SUCCESSORS.items() for v in vs}\n'
    "    )\n"
)
VARIANT_B_EDITS = (
    (BINDING_001_OLD, BINDING_001_NEW),
    (
        """                ref not in domain_profile_ids
                or ref.removeprefix("l9.projection/").removesuffix("@1") not in profiles
""",
        """                ref not in domain_profile_ids
                or domain_profile_ids[ref] not in profiles
""",
    ),
    (
        """        bound = {
            r.removeprefix("l9.projection/").removesuffix("@1")
            for r in list(requires) + conditional
            if isinstance(r, str)
        }
        for ref in requires:
            name = str(ref).removeprefix("l9.projection/").removesuffix("@1")
""",
        """        bound = {
            domain_profile_ids.get(r, r.removeprefix("l9.projection/").removesuffix("@1"))
            for r in list(requires) + conditional
            if isinstance(r, str)
        }
        for ref in requires:
            name = domain_profile_ids.get(
                str(ref), str(ref).removeprefix("l9.projection/").removesuffix("@1")
            )
""",
    ),
)
INVENTORY_OLD = '    "l9.domain-consumer-binding/claude-code@2",\n)\n'
INVENTORY_NEW = (
    '    "l9.domain-consumer-binding/claude-code@2",\n'
    "    # Successor of strategic-planner@1 (FND-L3 candidate): the same consumer identity,\n"
    "    # now carried by skills/l9-strategic-plan/SKILL.md in cursor-governance.\n"
    f'    "{BINDING_ID}",\n)\n'
)
INVENTORY_MESSAGE = (
    '"must declare exactly the seven v1 bindings and the claude-code@2 successor once each"',
    '"must declare exactly the seven v1 bindings and the claude-code@2 and strategic-planner@2 successors once each"',
)


def _replace_once(text: str, old: str, new: str, label: str) -> str:
    if text.count(old) != 1:
        raise SystemExit(
            f"FAIL: {label}: expected exactly one anchor, found {text.count(old)}"
        )
    return text.replace(old, new, 1)


def apply(checkout: Path, block: str, variant: str) -> None:
    bindings = checkout / "semantics/domain_consumer_bindings.yaml"
    validator = checkout / "scripts/validate-semantics.py"
    catalog = bindings.read_text("utf-8")
    if BINDING_ID in catalog:
        raise SystemExit(f"FAIL: {BINDING_ID} already present in {bindings}")
    catalog = _replace_once(
        catalog,
        "\nvalidation_rules:\n",
        "\n" + block + "validation_rules:\n",
        "catalog anchor",
    )
    code = validator.read_text("utf-8")
    code = _replace_once(code, INVENTORY_OLD, INVENTORY_NEW, "DOMAIN_BINDING_IDS")
    code = _replace_once(code, *INVENTORY_MESSAGE, "inventory message")
    if variant == "B":
        for old, new in VARIANT_B_EDITS:
            code = _replace_once(code, old, new, "BINDING-001 successor resolution")
    bindings.write_text(catalog, "utf-8")
    validator.write_text(code, "utf-8")


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    r = sub.add_parser("render")
    r.add_argument("--variant", choices=("A", "B"), required=True)
    source = r.add_mutually_exclusive_group()
    source.add_argument("--skill-md", type=Path)
    source.add_argument("--structural-skill-version")
    r.add_argument("--out", type=Path)
    a = sub.add_parser("apply")
    a.add_argument("--checkout", type=Path, required=True)
    a.add_argument("--block", type=Path, required=True)
    a.add_argument("--variant", choices=("A", "B"), required=True)
    args = parser.parse_args(argv)
    if args.command == "render":
        version = None
        if args.skill_md:
            version = _frontmatter_version(args.skill_md)
            if version is None:
                print(
                    f"UNRESOLVED: {args.skill_md} declares no metadata.version",
                    file=sys.stderr,
                )
        elif args.structural_skill_version:
            version = args.structural_skill_version
        if version is not None and not VERSION.match(version):
            print(
                f"FAIL: skill version {version!r} is not MAJOR.MINOR.PATCH",
                file=sys.stderr,
            )
            return 1
        block = render(args.variant, version)
        if args.out:
            args.out.write_text(block, "utf-8")
        else:
            sys.stdout.write(block)
        return 0
    apply(args.checkout, args.block.read_text("utf-8"), args.variant)
    print(f"applied {BINDING_ID} (variant {args.variant}) to {args.checkout}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
