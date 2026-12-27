#!/usr/bin/env python3
"""Reference check of adapter composition, decided guards, stage results and the
authentication boundary of the HTTP service binding (RC-056, ADR-061).

Implements, over documents only:
  product_topology.schema.yaml#adapter_composition_resolution   ``compose``
  workflow_calculus.yaml#decided_guard                          ``decided_guards``, ``advance``
  compilation_profiles.yaml#validation_result_semantics         ``stage_result``
  binding_catalog.yaml python-http-service@1 authentication_boundary   ``boundary_problems``

Behavior documents are read and typed by scripts/behavior_contract.py (RC-054), unchanged.
Read-only: it calls no behavior, resolves no package by name and generates nothing.

Usage:
  compositional_realization.py suite [--root DIR]
Exit status is 0 only when every fixture gives what it expects.
"""

from __future__ import annotations

import argparse
import copy
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import behavior_contract as bc
from fixture_conformance_ir import semantic_digest

FIXTURES = "ops/fixtures/compositional-realization"
SCHEMA = "semantics/behavior_contract.schema.yaml"
RESULTS = ("invalid", "unsat", "fail", "unknown", "not_applicable", "pass")
OPAQUE = "opaque"

COMPOSITION_REFUSALS = {
    "composition_shape_invalid",
    "composition_not_outbound",
    "composition_implementation_conflict",
    "composition_product_undeclared",
    "composition_package_mismatch",
    "composition_operation_ambiguous",
    "composition_operation_unmapped",
    "composition_operation_unknown",
    "composition_operation_not_read",
    "composition_surface_not_composable",
    "composition_request_incompatible",
    "composition_outcome_unmapped",
    "composition_outcome_ambiguous",
    "composition_outcome_unknown",
    "composition_outcome_promoted",
    "composition_field_incompatible",
}
COMPOSITION_UNRESOLVED = {
    "composition_package_unresolved",
    "composition_surface_unresolved",
}
GUARD_REFUSALS = {
    "decided_by_invalid",
    "decided_outcome_undeclared",
    "decided_outcome_not_success",
    "decided_transition_ambiguous",
    "decided_event_ambiguous",
}
GUARD_UNRESOLVED = {"decided_behavior_unresolved"}


def _map(value: Any) -> dict:
    return value if isinstance(value, dict) else {}


def _seq(value: Any) -> list:
    return value if isinstance(value, list) else []


def _text(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


# --- values and slots ---------------------------------------------------------------
class Value:
    """What is known about one value: its sort, the values an enum may take, absence and null."""

    def __init__(
        self,
        sort: str | None,
        values: Iterable[str] | None = None,
        optional: bool = False,
        nullable: bool = False,
    ) -> None:
        self.sort = sort
        self.values = None if values is None else frozenset(values)
        self.optional = optional
        self.nullable = nullable

    def key(self) -> tuple:
        return (self.sort, self.values, self.optional, self.nullable)


NULL = Value("null", nullable=True)


def _slot(item: Mapping[str, Any], enums: Mapping[str, list[str]]) -> Value:
    values = enums.get(item["sort"])
    return Value(
        "enum" if values is not None else item["sort"],
        values,
        item["optional"],
        item["nullable"],
    )


def _literal(value: Any) -> Value | None:
    if value is None:
        return NULL
    for sort in ("bool", "int", "string"):
        if bc.of_sort(value, sort, {}):
            return Value(sort, [value] if sort == "string" else None)
    return None


def _fits(value: Value | None, slot: Value) -> bool:
    """adapter_composition_resolution.fit"""
    if value is None or value.sort is None:
        return False
    if value.optional and not slot.optional or value.nullable and not slot.nullable:
        return False
    if value.sort == "null" or slot.sort == OPAQUE:
        return True
    if value.sort in ("record", "list"):
        return False
    if slot.sort == "enum":
        # a string with known values is a literal, or an enum of the other document
        return value.values is not None and value.values <= (slot.values or frozenset())
    if slot.sort == "string":
        return value.sort in ("string", "enum", "digest")
    return value.sort == slot.sort


# --- the documents ------------------------------------------------------------------
def _enums(document: Mapping[str, Any]) -> dict[str, list[str]]:
    return {e["id"]: e["values"] for e in document["enums"]}


def port_operations(
    document: Mapping[str, Any], port_ref: str
) -> dict[str, dict[str, Any]]:
    """The operations *document* declares under *port_ref*, enum sorts replaced by their values."""
    enums = _enums(document)
    return {
        op["operation"]: {
            "class": op["class"],
            "parameters": {p["name"]: _slot(p, enums) for p in op["parameters"]},
            "outcomes": {
                o["outcome"]: (
                    o["class"],
                    {f["name"]: _slot(f, enums) for f in o["fields"]},
                )
                for o in op["outcomes"]
            },
        }
        for port in document["ports"]
        if port["port_ref"] == port_ref
        for op in port["operations"]
    }


def _alike(one: dict, two: dict) -> bool:
    def plain(op: dict) -> tuple:
        return (
            op["class"],
            {k: v.key() for k, v in op["parameters"].items()},
            {
                k: (c, {n: v.key() for n, v in fields.items()})
                for k, (c, fields) in op["outcomes"].items()
            },
        )

    return plain(one) == plain(two)


def _typed_results(document: Mapping[str, Any]) -> bc._Checker:
    checker = bc._Checker(document)
    if checker.run():
        raise ValueError(
            "a document its own reference check refuses reached composition"
        )
    return checker


def _member(
    checker: bc._Checker, node: Any, path: list[str], site: bc.Site
) -> Value | None | str:
    """The member *path* of a result at one site: a Value, "absent", or None when it has no known sort."""
    for name in path:
        if not isinstance(node, dict) or set(node) != {"record"}:
            return None
        if name not in node["record"]:
            return "absent"
        node = node["record"][name]
    if set(node) in ({"record"}, {"list"}):
        return Value(next(iter(node)))
    if set(node) == {"const"}:
        return _literal(node["const"])
    if set(node) == {"sym", "sort"}:
        return Value("enum", [node["sym"]])
    if set(node) == {"var"}:
        var, name = site.variables[node["var"]], node["var"]
        values = checker.enums.get(var.sort or "")
        return Value(
            "enum" if values is not None else var.sort,
            values,
            var.optional and ("present", name) not in site.facts,
            var.nullable and ("not_null", name) not in site.facts,
        )
    sort = checker.expression(node, site, "", bc.R_DEFINED)
    values = checker.enums.get(sort or "")
    return Value("enum" if values is not None else sort, values)


# --- adapter_composition_resolution ---------------------------------------------------
def _shape_ok(composition: Any) -> bool:
    if set(_map(composition)) != {"product_ref", "operations"}:
        return False
    if not _text(composition["product_ref"]) or not _seq(composition["operations"]):
        return False
    for op in composition["operations"]:
        if set(_map(op)) != {"operation", "surface", "request", "outcomes"}:
            return False
        if not _text(op["operation"]) or not _text(op["surface"]):
            return False
        if not _value_ok(op["request"], request=True) or not _seq(op["outcomes"]):
            return False
        for entry in op["outcomes"]:
            if not set(_map(entry)) >= {"provider_outcomes", "outcome"} or not set(
                entry
            ) <= {"provider_outcomes", "outcome", "fields"}:
                return False
            ids = _seq(entry["provider_outcomes"])
            if not ids or not all(map(_text, ids)) or not _text(entry["outcome"]):
                return False
            fields = entry.get("fields", {})
            if not isinstance(fields, dict) or not all(
                _text(k) and _value_ok(v, request=False) for k, v in fields.items()
            ):
                return False
    return True


def _value_ok(value: Any, *, request: bool) -> bool:
    if not isinstance(value, dict) or len(value) != 1:
        return False
    ((kind, body),) = value.items()
    if kind == "const":
        return _literal(body) is not None
    if request and kind == "parameter":
        return _text(body)
    if request and kind == "record":
        return isinstance(body, dict) and all(
            _text(k) and _value_ok(v, request=True) for k, v in body.items()
        )
    return (
        not request and kind == "member" and bool(_seq(body)) and all(map(_text, body))
    )


def _parameters_named(value: dict) -> set[str]:
    ((kind, body),) = value.items()
    if kind == "record":
        return (
            set().union(*(_parameters_named(v) for v in body.values()))
            if body
            else set()
        )
    return {body} if kind == "parameter" else set()


def _request_problem(
    request: dict, parameters: dict[str, Value], document: Mapping[str, Any]
) -> str | None:
    named = _parameters_named(request)
    if named != set(parameters):
        return f"parameters {sorted(named ^ set(parameters))}"
    if set(request) == {"parameter"}:
        whole = parameters[request["parameter"]]
        fits = whole.sort == OPAQUE and not whole.optional and not whole.nullable
        return None if fits else "the whole request is not one opaque value"
    if set(request) != {"record"}:
        return "the request is not a record"
    enums = _enums(document)
    inputs = {tuple(i["path"]): _slot(i, enums) for i in document["inputs"]}
    given: set[tuple] = set()

    def leaves(value: dict, path: tuple, read: bool = False) -> str | None:
        """*read*: an input reads a record that holds this member."""
        ((kind, body),) = value.items()
        read = read or path in inputs
        if kind == "record":
            for name, item in body.items():
                problem = leaves(item, (*path, name), read)
                if problem:
                    return problem
        if path not in inputs:
            if read or not path or (kind == "record" and body):
                return None
            return f"no input reads {'.'.join(path)}"
        given.add(path)
        if kind == "parameter" and parameters[body].sort == OPAQUE:
            # the provider checks the members of an opaque value when it is called
            given.update(p for p in inputs if p[: len(path)] == path)
        got = (
            Value("record")
            if kind == "record"
            else parameters[body]
            if kind == "parameter"
            else _literal(body)
        )
        return None if _fits(got, inputs[path]) else f"{'.'.join(path)} does not fit"

    problem = leaves(request, ())
    if problem:
        return problem
    missing = [
        ".".join(p) for p, s in inputs.items() if not s.optional and p not in given
    ]
    return f"no value for {missing}" if missing else None


def attested_surfaces(manifest: Mapping[str, Any]) -> dict[str, dict]:
    """What a compiled package's manifest attests of each surface with generated behavior."""
    entries = _seq(_map(manifest.get("emission")).get("generated_behavior"))
    return {e["surface"]: e for e in map(_map, entries) if _text(e.get("surface"))}


def compose(
    adapter: Mapping[str, Any],
    *,
    group: str,
    outbound_ports: Iterable[str],
    products: Iterable[Mapping[str, Any]],
    pins: Mapping[str, str],
    consumers: Iterable[Mapping[str, Any]],
    packages: Iterable[Mapping[str, Any]],
) -> dict[str, Any]:
    """The codes of one adapter's composition and, without any, what an ImplementationIR v4 records.

    *products* are the entries of relationships.products and *pins* is the distribution version the consumer
    pins for a product. A package is {product_ref, version, manifest, manifest_digest, documents}:
    manifest_digest is the digest recorded for the manifest and documents holds the behavior documents by ref.
    """
    refusals: list[dict] = []
    unresolved: list[dict] = []

    def refuse(code: str, at: Any) -> None:
        if {"code": code, "at": at} not in refusals:
            refusals.append({"code": code, "at": at})

    def answer(composed: dict | None = None) -> dict[str, Any]:
        clean = not refusals and not unresolved
        return {
            "refusals": refusals,
            "unresolved": unresolved,
            "composition": composed if clean else None,
        }

    declared = adapter.get("composition")
    if not _shape_ok(declared):
        refuse("composition_shape_invalid", adapter.get("adapter_ref"))
        return answer()
    port_ref = adapter.get("realizes_port") or adapter.get("port_ref")
    if group != "outbound" or port_ref not in set(outbound_ports):
        refuse("composition_not_outbound", port_ref)
    if "implementation_ref" in adapter:
        refuse("composition_implementation_conflict", adapter["implementation_ref"])
    product = declared["product_ref"]
    if not any(
        p.get("product_ref") == product and p.get("relation") != "invoke"
        for p in map(_map, products)
    ):
        refuse("composition_product_undeclared", product)

    # what the consumer's behaviors call
    wanted: dict[str, dict] = {}
    for document in consumers:
        for name, operation in port_operations(document, str(port_ref)).items():
            if name in wanted and not _alike(wanted[name], operation):
                refuse("composition_operation_ambiguous", name)
            wanted.setdefault(name, operation)
    names = [op["operation"] for op in declared["operations"]]
    for name in sorted(set(names)):
        if names.count(name) > 1:
            refuse("composition_operation_ambiguous", name)
        if name not in wanted:
            refuse("composition_operation_unknown", name)
    for name in sorted(set(wanted) - set(names)):
        refuse("composition_operation_unmapped", name)

    # the one package
    given = [p for p in packages if p["product_ref"] == product]
    if len(given) != 1:
        unresolved.append({"code": "composition_package_unresolved", "at": product})
        return answer()
    package = given[0]
    manifest = _map(package["manifest"])
    if (
        manifest.get("product_ref") != product
        or package["version"] != pins.get(product)
        or semantic_digest(manifest) != package["manifest_digest"]
    ):
        refuse("composition_package_mismatch", product)
        return answer()

    operations = []
    for op in declared["operations"]:
        surface = attested_surfaces(manifest).get(op["surface"], {})
        document = _map(package["documents"]).get(surface.get("behavior_contract_ref"))
        if document is None:
            unresolved.append(
                {"code": "composition_surface_unresolved", "at": op["surface"]}
            )
            continue
        if bc.document_digest(document) != surface["behavior_contract_digest"]:
            refuse("composition_package_mismatch", op["surface"])
            continue
        operations.append(
            {
                "operation": op["operation"],
                "surface": op["surface"],
                "behavior_contract_ref": surface["behavior_contract_ref"],
                "behavior_contract_digest": surface["behavior_contract_digest"],
                "request": copy.deepcopy(op["request"]),
                "outcomes": copy.deepcopy(op["outcomes"]),
            }
        )
        if op["operation"] in wanted:
            _operation(op, wanted[op["operation"]], document, refuse)
    return answer(
        {
            "product_ref": product,
            "package_manifest_digest": package["manifest_digest"],
            "operations": operations,
        }
    )


def _operation(op: dict, port: dict, document: Mapping[str, Any], refuse: Any) -> None:
    name = op["operation"]
    if port["class"] != "read":
        refuse("composition_operation_not_read", name)
    if (
        document["ports"]
        or document["effects"]
        or any(i["from"] == "context" for i in document["inputs"])
    ):
        refuse("composition_surface_not_composable", op["surface"])
        return
    problem = _request_problem(op["request"], port["parameters"], document)
    if problem:
        refuse("composition_request_incompatible", f"{name}: {problem}")
    checker = _typed_results(document)
    covered = [o for entry in op["outcomes"] for o in entry["provider_outcomes"]]
    for outcome in checker.outcomes:
        if outcome not in covered:
            refuse("composition_outcome_unmapped", f"{name}: {outcome}")
        elif covered.count(outcome) > 1:
            refuse("composition_outcome_ambiguous", f"{name}: {outcome}")
    for entry in op["outcomes"]:
        if entry["outcome"] not in port["outcomes"]:
            refuse("composition_outcome_unknown", f"{name}: {entry['outcome']}")
            continue
        kind, slots = port["outcomes"][entry["outcome"]]
        fields = entry.get("fields", {})
        found: set[str] = set()
        for extra in sorted(set(fields) - set(slots)):
            refuse("composition_field_incompatible", f"{name}: {extra} is not a field")
        for provided in entry["provider_outcomes"]:
            outcome = checker.outcomes.get(provided)
            if outcome is None:
                refuse("composition_outcome_unknown", f"{name}: {provided}")
                continue
            if outcome["class"] in ("unavailable", "unknown") and kind != "unavailable":
                refuse("composition_outcome_promoted", f"{name}: {provided}")
            for site in checker.outcome_sites[provided]:
                for field, slot in slots.items():
                    value = fields.get(field)
                    if value is None:
                        got: Any = "absent"
                    elif "const" in value:
                        got = _literal(value["const"])
                    else:
                        got = _member(checker, outcome["result"], value["member"], site)
                        if got != "absent":
                            found.add(field)
                    if (not slot.optional) if got == "absent" else not _fits(got, slot):
                        refuse(
                            "composition_field_incompatible",
                            f"{name}: {provided} -> {field}",
                        )
        for field, value in fields.items():
            if "member" in value and field in slots and field not in found:
                refuse(
                    "composition_field_incompatible",
                    f"{name}: no outcome of the entry has {'.'.join(value['member'])}",
                )


# --- workflow_calculus decided_guard ---------------------------------------------------
def decided_guards(
    transitions: Mapping[str, Any],
    documents: Iterable[Mapping[str, Any]],
    attested: Iterable[Mapping[str, Mapping[str, Any]]] = (),
) -> dict[str, Any]:
    """Which declared guards a behavior decides, and the codes of the ones it does not.

    *documents* are the product's own behaviors, *attested* the behaviors of each consumed package by ref.
    """
    own = {d["contract"]["ref"]: d for d in documents}
    packages = [dict(p) for p in attested]
    refusals: list[dict] = []
    unresolved: list[dict] = []
    discharged: list[str] = []
    residual: list[str] = []
    groups: dict[tuple, dict[tuple, set]] = {}
    for name, entry in transitions.items():
        event = (entry["from"], entry["guard"])
        decided = entry.get("decided_by")
        if "decided_by" not in entry:
            residual.append(name)
            groups.setdefault(event, {}).setdefault((None, None), set()).add(
                entry["to"]
            )
            continue
        if set(_map(decided)) != {"behavior", "outcome"} or not all(
            map(_text, decided.values())
        ):
            refusals.append({"code": "decided_by_invalid", "at": name})
            continue
        ref, outcome = decided["behavior"], decided["outcome"]
        groups.setdefault(event, {}).setdefault((ref, outcome), set()).add(entry["to"])
        found = [own[ref]] if ref in own else [p[ref] for p in packages if ref in p]
        if len(found) != 1:
            unresolved.append({"code": "decided_behavior_unresolved", "at": name})
            residual.append(name)
            continue
        classes = {o["id"]: o["class"] for o in found[0]["outcomes"]}
        if outcome not in classes:
            refusals.append({"code": "decided_outcome_undeclared", "at": name})
        elif classes[outcome] != "success":
            refusals.append({"code": "decided_outcome_not_success", "at": name})
        else:
            discharged.append(name)
    for (source, guard), decisions in groups.items():
        at = f"{source}/{guard}"
        if any(ref and len(to) > 1 for (ref, _), to in decisions.items()):
            refusals.append({"code": "decided_transition_ambiguous", "at": at})
        if len({ref for ref, _ in decisions}) > 1:
            refusals.append({"code": "decided_event_ambiguous", "at": at})
    return {
        "refusals": refusals,
        "unresolved": unresolved,
        "discharged": discharged,
        "residual": residual,
    }


def advance(
    transitions: Mapping[str, Any],
    state: str,
    guard: str,
    evaluation: Mapping[str, Any] | None,
    entry: Any = None,
) -> str:
    """The state after one event. Only a current success the workflow names moves it.

    *evaluation* is {behavior, state, guard, entry, outcome, outcome_class}, or None when the call returned
    nothing. *entry* tells this stay in the state from an earlier one.
    """
    if evaluation is None or evaluation["outcome_class"] != "success":
        return state
    if (evaluation["state"], evaluation["guard"], evaluation.get("entry")) != (
        state,
        guard,
        entry,
    ):
        return state  # obtained for another event or before this state was entered
    for move in transitions.values():
        if (move["from"], move["guard"]) == (state, guard) and move.get(
            "decided_by"
        ) == {"behavior": evaluation["behavior"], "outcome": evaluation["outcome"]}:
            return str(move["to"])
    return state


# --- compilation_profiles validation_result_semantics --------------------------------
def stage_result(evidence: Mapping[str, Any]) -> str:
    """The result of one stage from {refused, unsatisfiable, search_complete, obligations}.

    Each obligation is {applicability, outcome}; outcome is read only when it applies.
    """
    listed = evidence.get("obligations")
    obligations = [_map(o) for o in _seq(listed)]
    applicable = [o for o in obligations if o.get("applicability") == "applicable"]
    undecided = (
        evidence.get("search_complete") is not True
        or not isinstance(listed, list)
        or any(
            o.get("applicability") not in ("applicable", "not_applicable")
            for o in obligations
        )
    )
    if evidence.get("refused"):
        return "invalid"
    if evidence.get("unsatisfiable"):
        return "unsat"
    if any(o.get("outcome") == "violated" for o in applicable):
        return "fail"
    if undecided or any(o.get("outcome") != "satisfied" for o in applicable):
        return "unknown"
    return "pass" if applicable else "not_applicable"


# --- python-http-service@1 authentication_boundary ------------------------------------
BOUNDARY_CODES = {
    "authentication_contract_missing",
    "authentication_read_missing",
    "authentication_bypassed",
    "authentication_credential_missing",
    "authentication_verdict_unchecked",
    "context_input_unsupported",
}


def _requires_field(require: Any, read: str) -> bool:
    """*require* is one field of *read*, or an and that has it as a member."""
    require = _map(require)
    if set(require) == {"var"}:
        return str(require["var"]).startswith(f"{read}.")
    return require.get("op") == "and" and any(
        _requires_field(a, read) for a in _seq(require.get("args"))
    )


def _from_request(value: Any) -> bool:
    return set(_map(value)) == {"var"} and str(value["var"]).startswith("input.")


def boundary_problems(
    document: Mapping[str, Any],
    port_contracts: Mapping[str, list[str]],
    authentication_refs: list[str],
) -> list[str]:
    """Why the surface of *document* may not be routed; empty when its boundary is closed."""
    found = set()
    if not authentication_refs:
        found.add("authentication_contract_missing")
    if any(i["from"] == "context" for i in document["inputs"]):
        found.add("context_input_unsupported")
    classes = {o["id"]: o["class"] for o in document["outcomes"]}

    def lets_in(target: Any) -> bool:
        return "effect" in _map(target) or classes.get(_map(target).get("outcome")) in (
            "success",
            "replay",
        )

    before: list[Any] = [{"outcome": document["invalid_input"]}]
    read: Mapping[str, Any] | None = None
    checked = False
    for step in document["steps"]:
        ((kind, body),) = step.items()
        if kind == "guard":
            before.append(body["otherwise"])
            if read is not None and _requires_field(body["require"], read["name"]):
                checked = True
                break
        elif kind == "derive":
            before.append(body.get("undigestible"))
        elif read is not None:
            break
        else:
            read = body
            before += [t for t in body["outcome_map"].values() if t != "continue"]
    if read is None or not set(port_contracts.get(read["port_ref"], [])) & set(
        authentication_refs
    ):
        found.add("authentication_read_missing")
    else:
        if not any(map(_from_request, read["arguments"].values())):
            found.add("authentication_credential_missing")
        if not checked:
            found.add("authentication_verdict_unchecked")
    if any(map(lets_in, before)):
        found.add("authentication_bypassed")
    return sorted(found)


# --- fixture suite -----------------------------------------------------------------------
CODES = (
    COMPOSITION_REFUSALS | COMPOSITION_UNRESOLVED | GUARD_REFUSALS | GUARD_UNRESOLVED
)


def _set(document: Any, path: str, value: Any) -> None:
    *parents, last = path.split("|")
    for key in parents:
        document = document[int(key) if isinstance(document, list) else key]
    key: Any = int(last) if isinstance(document, list) else last
    if value == "@delete":
        del document[key]
    elif value == "@duplicate":
        document.append(copy.deepcopy(document[key]))
    else:
        document[key] = copy.deepcopy(value)


def _sealed(package: dict) -> dict:
    """*package* with the digests its manifest would attest, computed from its documents."""
    manifest = package["manifest"]
    for surface in manifest["emission"]["generated_behavior"]:
        surface["behavior_contract_digest"] = bc.document_digest(
            package["documents"][surface["behavior_contract_ref"]]
        )
    package["manifest_digest"] = semantic_digest(manifest)
    return package


def _codes(result: Mapping[str, Any]) -> list[str]:
    return sorted({r["code"] for r in result["refusals"] + result["unresolved"]})


def _run_case(doc: dict, case: dict, schema: Mapping[str, Any]) -> tuple[Any, Any]:
    """(expected, got) of one case; ``set`` edits come before the digests, ``tamper`` after."""
    base = copy.deepcopy(doc["base"])
    for path, value in _map(case.get("set")).items():
        _set(base, path, value)
    for document in [
        *_seq(base.get("consumers")),
        *_seq(base.get("documents")),
        *(d for p in _seq(base.get("packages")) for d in p["documents"].values()),
    ]:
        found = bc.problems(document, schema, generable=True)
        if found:
            return "a valid behavior document", found[0]
    for package in _seq(base.get("packages")):
        _sealed(package)
    for path, value in _map(case.get("tamper")).items():
        _set(base, path, value)
    suite = doc["suite"]
    if suite == "composition":
        result = compose(
            base["adapter"],
            **{
                k: base[k]
                for k in (
                    "group",
                    "outbound_ports",
                    "products",
                    "pins",
                    "consumers",
                    "packages",
                )
            },
        )
        codes = _codes(result)
        if (result["composition"] is None) != bool(codes):
            return "a composition exactly when no code is reported", codes
        return case.get("codes", []), codes
    if suite == "decided_guard":
        result = decided_guards(
            base["transitions"],
            base["documents"],
            [p["documents"] for p in _seq(base.get("packages"))],
        )
        got: dict[str, Any] = {
            "codes": _codes(result),
            "residual": sorted(result["residual"]),
        }
        want: dict[str, Any] = {
            "codes": case.get("codes", []),
            "residual": case.get("residual", []),
        }
        if "event" in case:
            got["to"] = advance(base["transitions"], **case["event"])
            want["to"] = case["to"]
        return want, got
    if suite == "stage_result":
        return case["result"], stage_result(base)
    if suite == "authentication_boundary":
        return case.get("codes", []), boundary_problems(
            base["documents"][0], base["port_contracts"], base["authentication_refs"]
        )
    raise ValueError(f"unknown suite {suite}")


def run_suite(
    fixtures: Path, schema: Mapping[str, Any]
) -> tuple[list[str], list[str], set[str]]:
    """(passes, failures, everything a negative case reported)."""
    passes: list[str] = []
    failures: list[str] = []
    reported: set[str] = set()
    for path in sorted(fixtures.glob("*.yaml")):
        doc = yaml.safe_load(path.read_text(encoding="utf-8"))
        for polarity in ("positive", "negative"):
            for case in doc[polarity]:
                line = f"{polarity} {path.stem}/{case['id']}"
                want, got = _run_case(doc, case, schema)
                if want != got:
                    failures.append(f"{line}: expected {want!r}, got {got!r}")
                    continue
                passes.append(line)
                if polarity == "negative":
                    reported |= set(case.get("codes", []))
                    reported |= {case["result"]} if "result" in case else set()
    return passes, failures, reported


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("command", choices=("suite",))
    parser.add_argument("--root", type=Path, default=REPO_ROOT)
    args = parser.parse_args(argv)
    passes, failures, _ = run_suite(
        args.root / FIXTURES, bc.load_schema(args.root / SCHEMA)
    )
    for line in passes:
        print(f"PASS {line}")
    for line in failures:
        print(f"FAIL {line}")
    print(f"{len(passes)} passed, {len(failures)} failed")
    return 0 if passes and not failures else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
