#!/usr/bin/env python3
"""Reference checker for the provider inputs and pattern role refs of a ProductTopology (RC-053).

Implements product_topology.schema.yaml#provider_input_resolution and
#pattern_role_resolution over the port, adapter and provider binding entry shapes,
and runs the fixtures in ops/fixtures/topology-provider-inputs/. Every capability
decision is the admitted two-tier evaluation (scripts/datastore_capability_compatibility.py,
RC-036), reused unchanged; versions reach it padded to the precision of the provider's range.
Read-only: it selects no provider and writes nothing.

It reads only product_topology entries that carry the new inputs. It does not resolve
contracts, capabilities or ports: a degradation contract is checked for being named,
and its resolution through the product contract authority is the compiler's. It derives
no obligation, so an obligation nobody places is reported by the port-obligation deriver.

An entry with an invalid input is refused and not evaluated: its result is null and
"invalid" names the refusals (ADR-056, "Put to the owner", 3).

Usage:
  topology_provider_inputs.py check <product-topology.yaml> [--root DIR]
  topology_provider_inputs.py suite [--root DIR]
Exit codes: 0 valid (check) or every fixture as expected (suite), 1 otherwise, 2 unreadable input.
"""

from __future__ import annotations

import argparse
import copy
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import datastore_capability_compatibility as dcc

FIXTURES = "ops/fixtures/topology-provider-inputs"
LEDGERS = {
    "schema": "semantics/product_topology.schema.yaml",
    "technologies": "semantics/technology_capabilities.yaml",
    "bindings": "semantics/binding_catalog.yaml",
    "patterns": "semantics/architecture_patterns.yaml",
}
PORT_GROUPS = ("inbound", "outbound", "extension")
ADAPTER_GROUPS = ("inbound", "outbound", "provider", "integration")
CAPABILITY_LISTS = ("required_capabilities", "optional_capabilities")
PROVIDER_INPUTS = ("provider_binding_ref", "deployment_profile", "server_version")
UNKNOWN = "unknown"
UNTIL_RESOLVED = "incompatible_until_resolved"
COMPATIBLE = frozenset({"semantically_compatible", "runtime_qualified"})
VERSION = re.compile(r"[0-9]+(\.[0-9]+)*")


def _map(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _seq(value: Any) -> list:
    return value if isinstance(value, list) else []


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


def _entries(container: Any, groups: tuple[str, ...]) -> list[dict]:
    return [
        e for g in groups for e in _seq(_map(container).get(g)) if isinstance(e, dict)
    ]


def _fold(value: Any) -> Any:
    return value.strip().casefold() if isinstance(value, str) else value


def _padded(version: Any, binding: dict) -> Any:
    """*version* with the trailing zero components the binding's range writes out.

    `3` and `3.0` are one server_version_line, but the admitted evaluator compares
    components one by one, so both reach it in the range's precision.
    """
    if not (isinstance(version, str) and VERSION.fullmatch(version)):
        return version
    bounds = _map(binding.get("server_version_range")).values()
    width = max((len(str(b).split(".")) for b in bounds), default=0)
    return version + ".0" * (width - len(version.split(".")))


class Checker:
    """One topology against one set of parsed ledgers; ``result`` is the whole answer."""

    def __init__(
        self,
        topology: dict,
        ledgers: dict[str, dict],
        receipts: list[dict] | None = None,
    ) -> None:
        self.topology = topology
        self.receipts = receipts or []
        block = _map(ledgers["technologies"].get("capability_definitions"))
        self.definitions = {
            token: {
                "admission": "admitted",
                "probe_id": _map(_map(entry).get("runtime_probe")).get("probe_id"),
            }
            for token, entry in _map(block.get("tokens")).items()
        }
        self.aliases = _map(block.get("aliases"))
        self.profiles = _seq(block.get("deployment_profiles"))
        self.bindings = {
            b["id"]: b
            for b in _seq(ledgers["bindings"].get("bindings"))
            if isinstance(b, dict) and _text(b.get("id"))
        }
        self.known_providers = {
            _fold(t.get("id"))
            for t in _seq(ledgers["technologies"].get("technologies"))
            if isinstance(t, dict)
        } | {_fold(i) for i, b in self.bindings.items() if b.get("class") == "provider"}
        self.patterns = {
            p["id"]: p
            for p in _seq(ledgers["patterns"].get("patterns"))
            if isinstance(p, dict) and _text(p.get("id"))
        }
        roles = _map(ledgers["schema"].get("pattern_role_resolution"))
        self.source_fields = _map(roles.get("source_fields"))
        self.coordinate = set(
            _seq(
                _map(
                    _map(ledgers["schema"].get("entry_shapes")).get(
                        "pattern_obligation_coordinate_list"
                    )
                ).get("required")
            )
        )
        self.ports = {
            p["port_ref"]: p
            for p in _entries(topology.get("ports"), PORT_GROUPS)
            if _text(p.get("port_ref"))
        }
        self.adapters = [
            a
            for a in _entries(topology.get("adapters"), ADAPTER_GROUPS)
            if _text(a.get("adapter_ref"))
        ]
        self.refusals: list[dict] = []
        self.invalid_ports: set[str] = set()
        self.prohibited: set[Any] = set()
        self.entries: list[dict] = []
        self.not_applicable: list[dict] = []
        self.unjudged: list[str] = []
        self.placements: list[dict] = []

    # -- helpers -----------------------------------------------------------------

    def refuse(self, code: str, at: Any) -> None:
        refusal = {"code": code, "at": at}
        if refusal not in self.refusals:
            self.refusals.append(refusal)

    def realized_ports(self, adapter: dict) -> list[str]:
        links = [adapter.get(k) for k in ("port_ref", "realizes_port")]
        return sorted({link for link in links if _text(link) and link in self.ports})

    def check_identities(self) -> None:
        """A port or adapter that declares a new field without its ref is refused by place."""
        for section, groups, ref in (
            ("ports", PORT_GROUPS, "port_ref"),
            ("adapters", ADAPTER_GROUPS, "adapter_ref"),
        ):
            for group in groups:
                holders = _seq(_map(self.topology.get(section)).get(group))
                for index, entry in enumerate(holders):
                    if not isinstance(entry, dict) or _text(entry.get(ref)):
                        continue
                    at = f"{section}.{group}.{index}"
                    if section == "ports" and any(k in entry for k in CAPABILITY_LISTS):
                        self.refuse("capability_port_unidentified", at)
                    if "pattern_role_refs" in entry:
                        self.refuse("pattern_role_holder_unidentified", at)

    def declares_capabilities(self, port_ref: str) -> bool:
        return any(k in self.ports[port_ref] for k in CAPABILITY_LISTS)

    def capabilities(self, port_ref: str, key: str) -> list[str]:
        return [t for t in _seq(self.ports[port_ref].get(key)) if _text(t)]

    def evaluate(
        self, tokens: list[str], binding: dict | None, entry: dict
    ) -> tuple[str, dict[str, str]]:
        """The admitted evaluation; without a binding nothing is known about any token."""
        if binding is None:
            return UNTIL_RESOLVED, dict.fromkeys(tokens, UNTIL_RESOLVED)
        got = dcc.evaluate(
            {
                "required_capabilities": tokens,
                "token_definitions": self.definitions,
                "provider_binding": binding,
                "fact_admission": "admitted",
                "deployment_profile": entry.get("deployment_profile", UNKNOWN),
                "server_version": _padded(
                    entry.get("server_version", UNKNOWN), binding
                ),
                "receipts": [
                    {
                        **r,
                        "provider_server_version": _padded(
                            r.get("provider_server_version"), binding
                        ),
                    }
                    for r in self.receipts
                ],
            },
            self.aliases,
        )
        return got["overall"], {t: r["result"] for t, r in got["tokens"].items()}

    # -- provider_input_resolution -------------------------------------------------

    def check_capability_lists(self) -> None:
        for port_ref, port in self.ports.items():
            seen: list[str] = []
            for key in CAPABILITY_LISTS:
                if key not in port:
                    continue
                if not isinstance(port[key], list) or not all(map(_text, port[key])):
                    self.invalid_ports.add(port_ref)
                seen += [
                    self.aliases.get(t, t) for t in self.capabilities(port_ref, key)
                ]
            if len(seen) != len(set(seen)):
                self.invalid_ports.add(port_ref)
            if port_ref in self.invalid_ports:
                self.refuse("capability_list_invalid", port_ref)

    def judged_entries(self) -> list[tuple[dict, dict]]:
        """(entry, adapter) of every entry the shape applies to and whose adapter resolves."""
        bindings = _map(self.topology.get("bindings"))
        declared = [
            e for e in _seq(bindings.get("provider_bindings")) if isinstance(e, dict)
        ]
        forbidden = _seq(_map(self.topology.get("adapters")).get("forbidden"))
        named = [e.get("adapter_ref") for e in declared]
        judged = []
        for entry in declared:
            ref = entry.get("adapter_ref")
            matches = [a for a in self.adapters if a["adapter_ref"] == ref]
            realized = [p for a in matches for p in self.realized_ports(a)]
            if not any(k in entry for k in PROVIDER_INPUTS) and not any(
                self.declares_capabilities(p) for p in realized
            ):
                continue  # descriptive entry: no rule of the shape applies
            if len(matches) != 1 or not realized or ref in forbidden:
                self.refuse("provider_binding_adapter_invalid", ref)
            elif named.count(ref) > 1:
                self.refuse("provider_binding_ambiguous", ref)
            else:
                judged.append((entry, matches[0]))
        return judged

    def named_providers(self, key: str) -> set[Any]:
        """The names of providers.allowed or providers.prohibited, compared without case."""
        return {
            _fold(name)
            for e in _seq(_map(self.topology.get("providers")).get(key))
            if _text(name := e.get("provider") if isinstance(e, dict) else e)
        }

    def check_prohibited(self) -> None:
        """No adapter or entry, descriptive or not, may name a prohibited provider."""
        same = [
            {_fold(ref), _fold(technology)}
            for ref, binding in self.bindings.items()
            if _text(
                technology := _map(_map(binding).get("provider")).get("technology")
            )
        ]

        def known_as(names: set[Any]) -> set[Any]:
            return names.union(*(pair for pair in same if pair & names))

        prohibited = known_as(self.named_providers("prohibited"))
        holders = [
            (e, ("provider", "provider_ref"))
            for e in _entries(self.topology.get("adapters"), ADAPTER_GROUPS)
        ] + [
            (e, ("technology_ref", "provider_binding_ref"))
            for e in _entries(self.topology.get("bindings"), ("provider_bindings",))
        ]
        for holder, keys in holders:
            names = {_fold(holder.get(k)) for k in keys if _text(holder.get(k))}
            if known_as(names) & prohibited:
                at = holder.get("adapter_ref") or holder.get("id")
                self.refuse("provider_prohibited", at)
                self.prohibited.add(at)

    def resolve_binding(
        self, entry: dict, adapter: dict
    ) -> tuple[dict | None, list[str], list[str]]:
        """The named provider binding, the unresolved codes that qualify it, the invalid inputs."""
        invalid: list[str] = []

        def refuse(code: str, at: Any) -> None:
            self.refuse(code, at)
            invalid.append(code)

        ref = entry.get("provider_binding_ref", UNKNOWN)
        codes: list[str] = []
        binding = self.bindings.get(ref) if isinstance(ref, str) else None
        if ref == UNKNOWN:
            codes.append("provider_binding_undeclared")
        elif binding is None:
            codes.append("provider_binding_unresolved")
        elif binding.get("class") != "provider":
            refuse("provider_binding_class_invalid", ref)
            binding = None
        profile = entry.get("deployment_profile", UNKNOWN)
        if profile != UNKNOWN and profile not in self.profiles:
            refuse("deployment_profile_undefined", adapter["adapter_ref"])
        version = entry.get("server_version", UNKNOWN)
        if version != UNKNOWN and not (
            isinstance(version, str) and VERSION.fullmatch(version)
        ):
            refuse("server_version_invalid", adapter["adapter_ref"])
        if binding is None:
            return None, codes, invalid
        identity = {
            _fold(binding["id"]),
            _fold(_map(binding.get("provider")).get("technology")),
        }
        names = [adapter[k] for k in ("provider", "provider_ref") if k in adapter]
        names += [entry[k] for k in ("technology_ref",) if k in entry]
        for name in names:
            if _fold(name) in identity:
                continue
            if isinstance(name, str) and _fold(name) in self.known_providers:
                refuse("provider_name_contradicted", adapter["adapter_ref"])
            else:
                codes.append("provider_name_unconfirmed")
        if not identity & self.named_providers("allowed"):
            codes.append("provider_not_permitted")
        if profile in self.profiles and profile not in _seq(
            binding.get("deployment_profiles")
        ):
            codes.append("deployment_profile_not_covered")
        return binding, codes, invalid

    def add_entry(
        self, where: dict[str, str], answer: dict[str, Any], invalid: list[str]
    ) -> None:
        """One entry of the answer; with an invalid input it has no result to report."""
        codes = set(invalid)
        if where["adapter_ref"] in self.prohibited:
            codes.add("provider_prohibited")
        if where["port_ref"] in self.invalid_ports:
            codes.add("capability_list_invalid")
        if codes:
            answer = {"result": None, "unresolved": [], "required": {}, "optional": {}}
        self.entries.append({**where, **answer, "invalid": sorted(codes)})

    def judge(self, entry: dict, adapter: dict) -> None:
        binding, qualifiers, invalid = self.resolve_binding(entry, adapter)
        contracts = _map(self.topology.get("runtime")).get("degradation_contract_refs")
        for port_ref in self.realized_ports(adapter):
            codes = list(qualifiers)
            overall, tokens = self.evaluate(
                self.capabilities(port_ref, "required_capabilities"), binding, entry
            )
            optional: dict[str, str] = {}
            for token in self.capabilities(port_ref, "optional_capabilities"):
                result, _ = self.evaluate([token], binding, entry)
                if result in COMPATIBLE:
                    optional[token] = "provided"
                elif result == UNTIL_RESOLVED:
                    optional[token] = "unresolved"
                    codes.append("optional_capability_unresolved")
                elif any(map(_text, _seq(contracts))):
                    optional[token] = "degraded"
                else:
                    optional[token] = "unresolved"
                    codes.append(
                        "optional_capability_missing_without_degradation_contract"
                    )
            if codes and overall != "incompatible":
                overall = UNTIL_RESOLVED
            self.add_entry(
                {"adapter_ref": adapter["adapter_ref"], "port_ref": port_ref},
                {
                    "result": overall,
                    "unresolved": sorted(set(codes)),
                    "required": tokens,
                    "optional": optional,
                },
                invalid,
            )

    def check_providers(self) -> None:
        self.check_capability_lists()
        self.check_prohibited()
        judged = self.judged_entries()
        for entry, adapter in judged:
            self.judge(entry, adapter)
        named = [
            _map(e).get("adapter_ref")
            for e in _seq(_map(self.topology.get("bindings")).get("provider_bindings"))
        ]
        for adapter in self.adapters:
            if adapter["adapter_ref"] in named:
                continue
            claims = any(k in adapter for k in ("provider", "provider_ref"))
            for port_ref in self.realized_ports(adapter):
                if not self.declares_capabilities(port_ref):
                    continue
                where = {"adapter_ref": adapter["adapter_ref"], "port_ref": port_ref}
                if claims:
                    self.add_entry(
                        where,
                        {
                            "result": UNTIL_RESOLVED,
                            "unresolved": ["provider_binding_undeclared"],
                            "required": {},
                            "optional": {},
                        },
                        [],
                    )
                else:
                    self.not_applicable.append(where)
        answered = {p for _, a in judged for p in self.realized_ports(a)}
        self.unjudged = sorted(
            p for p in self.ports if self.declares_capabilities(p) and p not in answered
        )

    def substitutable(self) -> list[list[str]]:
        contracts = _map(self.topology.get("providers")).get(
            "substitution_contract_refs"
        )
        if not any(map(_text, _seq(contracts))):
            return []
        by_port: dict[str, list[str]] = {}
        for e in self.entries:
            if e["result"] in COMPATIBLE:
                by_port.setdefault(e["port_ref"], []).append(e["adapter_ref"])
        return sorted(sorted(refs) for refs in by_port.values() if len(refs) > 1)

    # -- pattern_role_resolution ---------------------------------------------------

    def check_pattern_roles(self) -> None:
        architecture = _map(self.topology.get("architecture"))
        selected = _seq(architecture.get("required_pattern_refs"))
        placed: dict[tuple[str, str, str], list[str]] = {}
        holders = [(ref, port) for ref, port in self.ports.items()]
        holders += [(a["adapter_ref"], a) for a in self.adapters]
        for holder, entry in holders:
            if "pattern_role_refs" not in entry:
                continue
            refs = entry["pattern_role_refs"]
            if not isinstance(refs, list):
                self.refuse("pattern_role_ref_invalid", holder)
                continue
            seen = set()
            for ref in refs:
                if (
                    not isinstance(ref, dict)
                    or set(ref) != self.coordinate
                    or not all(map(_text, ref.values()))
                ):
                    self.refuse("pattern_role_ref_invalid", holder)
                    continue
                key = (ref["pattern_ref"], ref["source_field"], ref["item"])
                if key in seen:
                    self.refuse("pattern_role_ref_invalid", holder)
                    continue
                seen.add(key)
                code = self.placement_problem(key, selected)
                if code:
                    self.refuse(code, holder)
                else:
                    placed.setdefault(key, []).append(holder)
        self.placements = [
            {
                "pattern_ref": key[0],
                "source_field": key[1],
                "item": key[2],
                "operator": self.source_fields[key[1]],
                "applies_to": sorted(applies_to),
            }
            for key, applies_to in sorted(placed.items())
        ]

    def placement_problem(
        self, key: tuple[str, str, str], selected: list
    ) -> str | None:
        pattern_ref, source_field, item = key
        if pattern_ref not in selected:
            return "pattern_not_selected"
        if pattern_ref not in self.patterns:
            return "pattern_not_admitted"
        if source_field not in self.source_fields:
            return "pattern_source_field_invalid"
        node: Any = self.patterns[pattern_ref]
        for part in source_field.split("."):
            node = _map(node).get(part)
        return None if item in _seq(node) else "pattern_item_unknown"

    # -- answer --------------------------------------------------------------------

    def result(self) -> dict[str, Any]:
        self.check_identities()
        self.check_providers()
        self.check_pattern_roles()
        return {
            "refusals": sorted(self.refusals, key=lambda r: (r["code"], str(r["at"]))),
            "entries": self.entries,
            "not_applicable": self.not_applicable,
            "port_capabilities_unjudged": self.unjudged,
            "substitutable": self.substitutable(),
            "placements": self.placements,
        }


# Every code this checker can report, by the schema block that declares it.
CODES = {
    "provider_input_resolution.unresolved": {
        "provider_binding_undeclared",
        "provider_binding_unresolved",
        "provider_name_unconfirmed",
        "provider_not_permitted",
        "deployment_profile_not_covered",
        "port_capabilities_unjudged",
        "optional_capability_missing_without_degradation_contract",
        "optional_capability_unresolved",
    },
    "provider_input_resolution.refusals": {
        "capability_port_unidentified",
        "capability_list_invalid",
        "provider_binding_adapter_invalid",
        "provider_binding_ambiguous",
        "provider_binding_class_invalid",
        "provider_name_contradicted",
        "provider_prohibited",
        "deployment_profile_undefined",
        "server_version_invalid",
    },
    "pattern_role_resolution.refusals": {
        "pattern_role_holder_unidentified",
        "pattern_role_ref_invalid",
        "pattern_not_selected",
        "pattern_not_admitted",
        "pattern_source_field_invalid",
        "pattern_item_unknown",
    },
}
NO_INPUTS = {
    "refusals": [],
    "entries": [],
    "not_applicable": [],
    "port_capabilities_unjudged": [],
    "substitutable": [],
    "placements": [],
}


def check(
    topology: dict, ledgers: dict[str, dict], receipts: list[dict] | None = None
) -> dict[str, Any]:
    return Checker(topology, ledgers, receipts).result()


def reported_codes(result: dict[str, Any]) -> set[str]:
    codes = {r["code"] for r in result["refusals"]}
    codes |= {c for e in result["entries"] for c in e["unresolved"]}
    if result["port_capabilities_unjudged"]:
        codes.add("port_capabilities_unjudged")
    return codes


# --- fixture suite ------------------------------------------------------------------


def load_ledgers(root: Path) -> dict[str, dict]:
    return {
        name: yaml.safe_load((root / path).read_text(encoding="utf-8"))
        for name, path in LEDGERS.items()
    }


def _set(document: Any, path: str, value: Any) -> None:
    *parents, last = path.split(".")
    for key in parents:
        document = document[int(key) if isinstance(document, list) else key]
    key = int(last) if isinstance(document, list) else last
    if value == "@delete":
        del document[key]
    else:
        document[key] = copy.deepcopy(value)


def _mismatch(expect: dict, result: dict) -> list[str]:
    """Expected members of ``result`` that differ; an entry is matched by its listed keys only."""
    problems = []
    for name, want in expect.items():
        got = result[name]
        if name == "entries":
            ok = len(want) == len(got) and all(
                all(g.get(k) == v for k, v in w.items())
                for w, g in zip(want, got, strict=True)
            )
        elif name == "refusals":
            ok = sorted(want) == sorted(r["code"] for r in got)
        else:
            ok = want == got
        if not ok:
            problems.append(f"{name}: expected {want!r}, got {got!r}")
    return problems


def run_suite(
    fixtures: Path, ledgers: dict[str, dict]
) -> tuple[list[str], list[str], set[str]]:
    """(passes, failures, codes some fixture falsifies). Each file is one positive base topology."""
    passes: list[str] = []
    failures: list[str] = []
    falsified: set[str] = set()
    for path in sorted(fixtures.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        extended = copy.deepcopy(ledgers)
        overlay = _map(doc.get("synthetic_providers"))
        extended["technologies"]["technologies"] += _seq(overlay.get("technologies"))
        extended["bindings"]["bindings"] += _seq(overlay.get("bindings"))
        cases = [("positive", {"id": "base", "expect": doc["expect"]})]
        cases += [("positive", c) for c in _seq(doc.get("positive"))]
        cases += [("negative", c) for c in _seq(doc.get("negative"))]
        for polarity, case in cases:
            topology = copy.deepcopy(doc["topology"])
            for target, value in _map(case.get("set")).items():
                _set(topology, target, value)
            before = copy.deepcopy(topology)
            result = check(topology, extended, _seq(case.get("receipts")))
            problems = _mismatch(case["expect"], result)
            if topology != before:
                problems.append("the checker changed the topology")
            codes = reported_codes(result)
            if polarity == "negative":
                wanted = set(_seq(case.get("falsifies")))
                falsified |= wanted & codes
                if wanted != codes:
                    problems.append(
                        f"codes: expected {sorted(wanted)}, got {sorted(codes)}"
                    )
                if any(e["result"] in COMPATIBLE for e in result["entries"]) and not (
                    case.get("others_stay_compatible")
                    or result["port_capabilities_unjudged"]
                ):
                    problems.append("a falsifying case left an entry compatible")
            elif codes:
                problems.append(f"codes in a positive case: {sorted(codes)}")
            line = f"{polarity} {path.stem}/{case['id']}"
            if problems:
                failures.append(f"{line}: {'; '.join(problems)}")
            else:
                passes.append(line)
    return passes, failures, falsified


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("check", "suite"))
    parser.add_argument("topology", nargs="?", type=Path)
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    try:
        ledgers = load_ledgers(args.root)
        if args.command == "suite":
            passes, failures, _ = run_suite(args.root / FIXTURES, ledgers)
            for line in passes:
                print(f"PASS {line}")
            for line in failures:
                print(f"FAIL {line}")
            print(f"{len(passes)} passed, {len(failures)} failed")
            return 0 if passes and not failures else 1
        if args.topology is None:
            parser.error("check needs a topology file")
        topology = yaml.safe_load(args.topology.read_text(encoding="utf-8"))
        if not isinstance(topology, dict):
            raise TypeError("the topology is not a mapping")
        result = check(topology, ledgers)
    except (OSError, KeyError, TypeError, ValueError, yaml.YAMLError) as exc:
        print(f"UNRESOLVED {type(exc).__name__}: {exc}")
        return 2
    print(json.dumps(result, indent=2, sort_keys=True))
    return 1 if result["refusals"] else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
