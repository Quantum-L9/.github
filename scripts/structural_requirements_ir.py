#!/usr/bin/env python3
"""Reference validator for l9.structural-requirements-ir/v1 (schema l9.schema/structural-requirements-ir@1).

Read-only and deterministic. Shape is checked with the repository's own
l9.schema-definition/v1 interpreter, and every semantic rule of
``semantics/structural_requirements_ir.schema.yaml`` is checked here and reported as
``(rule, location, message)``, where ``rule`` is the exact ``semantic_rules`` string, so
a negative fixture names the rule it falsifies.

It reads a document from its bytes (``read_document``), because a key stated twice and a scalar with
two readings are gone once it is parsed. It checks documents. It never decides whether a JSON value satisfies a shape and never
renders a target: those belong to a target binding (binding_catalog.yaml) and its compiler.

Usage:
  structural_requirements_ir.py suite  --fixtures <dir> --schema <schema.yaml>
  structural_requirements_ir.py digest <document.yaml>   # print the normalized digest

Exit status: suite is 0 only when every case passes; digest is 1, printing INVALID, for a
document it cannot digest.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections.abc import Iterator
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
import document_text
from fixture_conformance_ir import schema_violations, semantic_digest
from law_ir import (
    MAX_DEPTH,
    MAX_NODES,
    _apply,
    _canon,
    _closed_keys,
    _load,
    document_depth,
    document_nodes,
)

STRUCTURAL = "structural"
Violation = tuple[str, str, str]

# --- rule strings (structural_requirements_ir.schema.yaml#semantic_rules) -----
R_TEXT = "the_text_states_no_key_twice_and_every_plain_scalar_has_one_reading"
R_DEPTH = "the_document_nests_at_most_max_depth_levels"
R_SIZE = "the_document_holds_at_most_max_nodes_nodes"
R_JSON = (
    "every_value_in_the_document_is_a_json_value_with_string_keys_and_encodable_text"
)
R_DIGEST = "structural_requirements_digest_is_the_semantic_digest_of_the_normalized_document_without_it"
R_SOURCE = "contract_source_names_artifact_locator_full_revision_and_semantic_digest"
R_KEYS = "every_mapping_carries_only_the_fields_this_schema_declares_for_it"
R_NODE = "every_shape_is_exactly_one_node_kind_with_exactly_the_fields_of_that_kind"
R_TYPE = "every_type_is_a_semantic_type_of_this_grammar_and_an_unknown_type_is_refused_never_defaulted"
R_CONSTRAINT = (
    "every_constraint_is_one_the_grammar_declares_for_the_type_it_stands_beside"
)
R_STATED = "every_object_states_properties_required_and_additional_properties_and_every_array_states_items"
R_REQUIRED = "every_required_name_is_unique_and_is_named_in_properties"
R_COUNT = "every_count_bound_is_an_integer_of_at_least_0"
R_NUMBER = "every_numeric_literal_is_an_integer_in_the_interoperable_range"
R_RANGE = "no_range_is_empty_by_its_own_bounds"
R_LITERAL = "every_literal_is_a_scalar_and_no_two_values_of_an_enum_are_equal"
R_PATTERN = "every_pattern_is_in_the_pattern_dialect"
R_FORMAT = "every_format_is_in_the_closed_format_set_and_stands_beside_no_pattern"
R_MEMBERS = (
    "every_composition_states_at_least_two_members_and_no_two_are_the_same_shape"
)
R_REF = "every_definition_reference_names_a_definition_of_the_same_document"
R_REACH = "every_definition_name_is_a_lower_snake_case_identifier_and_every_definition_is_reachable_from_root"
R_CYCLE = "every_cycle_of_definitions_descends_into_the_value"
R_UNRES = "every_unresolved_entry_has_a_unique_id_and_a_declared_reason"
R_PROV = "provenance_names_the_ir_transition_from_the_catalog_and_its_operations"

# --- grammar (structural_requirements_ir.schema.yaml#grammar); RC-052 compares both -----
_NUMERIC = ("minimum", "maximum", "exclusive_minimum", "exclusive_maximum")
TYPE_CONSTRAINTS: dict[str, tuple[str, ...]] = {
    "string": ("min_length", "max_length", "pattern", "format"),
    "integer": _NUMERIC,
    "number": _NUMERIC,
    "boolean": (),
    "null": (),
    "object": (
        "properties",
        "required",
        "additional_properties",
        "property_names",
        "min_properties",
        "max_properties",
    ),
    "array": ("items", "min_items", "max_items", "unique_items"),
    "semantic_digest": (),
    "reference": (),
    "any": (),
}
ALWAYS_STATED = {
    "object": ("properties", "required", "additional_properties"),
    "array": ("items",),
}
COMPOSITIONS = ("all_of", "any_of", "one_of")
# node kind -> (required fields, optional fields)
NODE_KINDS: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "type": (("type",), ()),
    "const": (("const",), ()),
    "enum": (("enum",), ()),
    "definition": (("definition",), ()),
    "all_of": (("all_of",), ()),
    "any_of": (("any_of",), ()),
    "one_of": (("one_of",), ()),
    "not": (("not",), ()),
    "when": (("when", "then"), ("else",)),
}
FORMATS = ("rfc3339_date_time_no_leap_second",)
UNRESOLVED_REASONS = (
    "outside_grammar",
    "pattern_outside_dialect",
    "format_not_exactly_enforceable",
    "lexical_form",
    "cross_field_relation",
    "contract_silent",
)
COUNT_RANGES = (
    ("min_length", "max_length"),
    ("min_items", "max_items"),
    ("min_properties", "max_properties"),
)
MAX_INTEROPERABLE = 2**53 - 1
IR_TRANSITION = {"from": "l9.contract-ir/v1", "to": "l9.structural-requirements-ir/v1"}
DEFINITION_NAME = re.compile(r"[a-z][a-z0-9_]*\Z")
# To the very end of the text: $ would also match before a final line feed.
REVISION = re.compile(r"[0-9a-f]{40}\Z")
SEMANTIC_DIGEST = re.compile(r"sha256:[0-9a-f]{64}\Z")


def grammar_constructs() -> set[str]:
    """Every construct a target binding must map, the semantic types excepted."""
    constraints = {c for names in TYPE_CONSTRAINTS.values() for c in names}
    fields = {f for req, opt in NODE_KINDS.values() for f in (*req, *opt)}
    return constraints | (fields - {"type"}) | {"definitions"}


# --- pattern dialect ----------------------------------------------------------
_SYNTAX = frozenset("^$\\.*+?()[]{}|")
_CONTROL = {"t": "\t", "n": "\n", "r": "\r", "f": "\f", "v": "\v"}
_HEX = re.compile(r"x([0-9A-Fa-f]{2})|u([0-9A-Fa-f]{4})")
_COUNTED = re.compile(r"\{([0-9]{1,5})(?:(,)([0-9]{1,5})?)?\}")
_SET_OPERATORS = ("--", "&&", "~~", "||")
MAX_REPEAT = 65535


class _Outside(ValueError):
    """The pattern leaves the dialect."""


def _escape(text: str, i: int, *, in_class: bool) -> tuple[str, int]:
    """The character an escape at ``i`` stands for, and the index after it."""
    follow = text[i + 1 : i + 2]
    if follow and (follow in _SYNTAX or follow == "/" or (in_class and follow == "-")):
        return follow, i + 2
    if follow in _CONTROL:
        return _CONTROL[follow], i + 2
    found = _HEX.match(text, i + 1)
    if found:
        code = int(found.group(1) or found.group(2), 16)
        if 0xD800 <= code <= 0xDFFF:
            raise _Outside("escape names a surrogate")
        return chr(code), found.end()
    raise _Outside(f"escape \\{follow} is not in the dialect")


def _class_member(text: str, i: int) -> tuple[str, int]:
    if text[i] == "\\":
        return _escape(text, i, in_class=True)
    if text[i] == "[":
        raise _Outside("unescaped [ in a class")
    return text[i], i + 1


def _class_end(text: str, i: int) -> int:
    """Index after the character class that opens at ``i``."""
    i += 2 if text.startswith("[^", i) else 1
    start = i
    while i < len(text) and text[i] != "]":
        low, i = _class_member(text, i)
        if text[i : i + 1] == "-" and text[i + 1 : i + 2] not in ("", "]"):
            high, i = _class_member(text, i + 1)
            if low > high:
                raise _Outside(f"class range {low!r} to {high!r} descends")
    if i >= len(text):
        raise _Outside("class does not end")
    if i == start:
        raise _Outside("empty class")
    for pair in _SET_OPERATORS:
        if pair in text[start:i]:
            raise _Outside(f"{pair} in a class")
    return i + 1


def _repeat_end(text: str, i: int) -> int:
    """Index after the quantifier that starts at ``i``, its lazy mark included."""
    if text[i] == "{":
        found = _COUNTED.match(text, i)
        if not found:
            raise _Outside("{ is neither escaped nor a counted quantifier")
        low = int(found.group(1))
        high = int(found.group(3)) if found.group(3) else low
        if max(low, high) > MAX_REPEAT or low > high:
            raise _Outside(f"quantifier {found.group()} is out of range")
        i = found.end()
    else:
        i += 1
    return i + 1 if text[i : i + 1] == "?" else i


def pattern_problem(text: str) -> str | None:
    """None when ``text`` is in pattern_dialect, else why not."""
    groups: list[bool] = []  # for each open group, whether it may be quantified
    repeatable = False
    i = 0
    try:
        while i < len(text):
            char = text[i]
            if char == "\\":
                _, i = _escape(text, i, in_class=False)
                repeatable = True
            elif char == "[":
                i = _class_end(text, i)
                repeatable = True
            elif char == "(":
                look = text.startswith(("(?=", "(?!"), i)
                if text.startswith("(?", i) and not look and text[i + 2 : i + 3] != ":":
                    raise _Outside("group form is not in the dialect")
                groups.append(not look)
                i += 3 if text.startswith("(?", i) else 1
                repeatable = False
            elif char == ")":
                if not groups:
                    raise _Outside("unbalanced )")
                repeatable = groups.pop()
                i += 1
            elif char in "|^$":
                repeatable = False
                i += 1
            elif char in "*+?{":
                if not repeatable:
                    raise _Outside(f"{char} repeats nothing the dialect lets repeat")
                i = _repeat_end(text, i)
                repeatable = False
            elif char in _SYNTAX:
                raise _Outside(f"unescaped {char}")
            else:
                repeatable = True
                i += 1
        if groups:
            raise _Outside("group does not end")
        re.compile(text)
    except (_Outside, re.error, RecursionError, OverflowError) as exc:
        return str(exc) or type(exc).__name__
    return None


# --- normalization and digest -------------------------------------------------
def normalize_shape(node: Any) -> Any:
    """Normal form of one shape. A malformed node is kept as it is; the checks reject it."""
    if not isinstance(node, dict):
        return node
    out = dict(node)
    for key in ("then", "else", "items", "additional_properties", "property_names"):
        if key in out:
            out[key] = normalize_shape(out[key])
    for key in ("not", "when"):
        if key in out:
            out[key] = normalize_shape(out[key])
    if isinstance(out.get("properties"), dict):
        out["properties"] = {
            k: normalize_shape(v) for k, v in out["properties"].items()
        }
    for key in ("required", "enum"):
        if isinstance(out.get(key), list):
            out[key] = sorted(out[key], key=_canon)
    for key in COMPOSITIONS:
        if isinstance(out.get(key), list):
            members: list[Any] = []
            for member in map(normalize_shape, out[key]):
                nested = member.get(key) if isinstance(member, dict) else None
                flatten = key != "one_of" and isinstance(nested, list)
                members.extend(nested if flatten else [member])
            out[key] = sorted(members, key=_canon)
    return out


def normalize(doc: dict) -> dict:
    out = {k: v for k, v in doc.items() if k != "structural_requirements_digest"}
    out["root"] = normalize_shape(doc.get("root"))
    if isinstance(doc.get("definitions"), dict):
        out["definitions"] = {
            k: normalize_shape(v) for k, v in doc["definitions"].items()
        }
    if isinstance(doc.get("unresolved"), list):
        out["unresolved"] = sorted(doc["unresolved"], key=_canon_by_id)
    return out


def _canon_by_id(entry: Any) -> tuple[str, str]:
    return (
        str(entry.get("id", "")) if isinstance(entry, dict) else "",
        _canon(entry),
    )


def structural_requirements_digest(doc: dict) -> str:
    """Digest of a document whose size and values the guards have accepted."""
    return semantic_digest(normalize(doc))


# --- the text -----------------------------------------------------------------
_TEXT_RULES = {
    document_text.UNREADABLE: STRUCTURAL,
    document_text.TOO_DEEP: R_DEPTH,
    document_text.TWO_READINGS: R_TEXT,
}


def read_document(raw: bytes) -> tuple[Any, list[Violation]]:
    """The document of ``raw``, or why its text has not exactly one reading."""
    doc, problem = document_text.read(raw, max_depth=MAX_DEPTH)
    if problem is None:
        return doc, []
    return None, [(_TEXT_RULES[problem.kind], problem.where, problem.what)]


# --- checks -------------------------------------------------------------------
def _json_problems(value: Any, loc: str) -> Iterator[Violation]:
    if isinstance(value, dict):
        for key, child in value.items():
            if not isinstance(key, str):
                yield R_JSON, loc, f"key {key!r} is not a string"
                continue
            yield from _json_problems(key, f"{loc} key")
            yield from _json_problems(child, f"{loc}.{key}")
    elif isinstance(value, list):
        for i, child in enumerate(value):
            yield from _json_problems(child, f"{loc}[{i}]")
    elif isinstance(value, str):
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            yield R_JSON, ascii(loc), "text holds a surrogate and has no UTF-8 form"
    elif isinstance(value, float) and not math.isfinite(value):
        yield R_JSON, loc, "number is not finite"
    elif value is not None and not isinstance(value, (bool, int, float)):
        yield R_JSON, loc, f"{type(value).__name__} is not a JSON value"


def _is_integer(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool)


def _numeric_problem(value: Any, loc: str) -> list[Violation]:
    if _is_integer(value) and abs(value) <= MAX_INTEROPERABLE:
        return []
    return [(R_NUMBER, loc, f"{value!r} is not an integer in the interoperable range")]


def _literal_problems(value: Any, loc: str) -> list[Violation]:
    if value is None or isinstance(value, (str, bool)):
        return []
    if isinstance(value, (int, float)):
        return _numeric_problem(value, loc)
    return [(R_LITERAL, loc, f"{type(value).__name__} literal is not a scalar")]


def _numeric_range_empty(node: dict) -> bool:
    """True when no number, or for type integer no integer, lies within the bounds."""
    whole = node["type"] == "integer"
    lows = [(node["minimum"], False)] if "minimum" in node else []
    highs = [(node["maximum"], False)] if "maximum" in node else []
    if "exclusive_minimum" in node:
        value = node["exclusive_minimum"]
        lows.append((value + 1, False) if whole else (value, True))
    if "exclusive_maximum" in node:
        value = node["exclusive_maximum"]
        highs.append((value - 1, False) if whole else (value, True))
    return any(
        low > high or (low == high and (low_open or high_open))
        for low, low_open in lows
        for high, high_open in highs
    )


def children(node: dict) -> Iterator[tuple[Any, str, bool]]:
    """Every child shape of a node, its location, and whether it applies to a part of the value."""
    if isinstance(node.get("properties"), dict):
        for name, child in node["properties"].items():
            yield child, f".properties.{name}", True
    if "additional_properties" in node and not isinstance(
        node["additional_properties"], bool
    ):
        yield node["additional_properties"], ".additional_properties", True
    for key in ("property_names", "items"):
        if key in node:
            yield node[key], f".{key}", True
    for key in COMPOSITIONS:
        if isinstance(node.get(key), list):
            for i, child in enumerate(node[key]):
                yield child, f".{key}[{i}]", False
    for key in ("not", "when", "then", "else"):
        if key in node:
            yield node[key], f".{key}", False


def _type_problems(node: dict, loc: str) -> Iterator[Violation]:
    name = node["type"]
    if not isinstance(name, str) or name not in TYPE_CONSTRAINTS:
        yield R_TYPE, loc, f"{name!r} is not a semantic type"
        return
    foreign = sorted(set(node) - {"type"} - set(TYPE_CONSTRAINTS[name]))
    if foreign:
        yield R_CONSTRAINT, loc, f"type {name} declares no {foreign}"
        return
    missing = [k for k in ALWAYS_STATED.get(name, ()) if k not in node]
    if missing:
        yield R_STATED, loc, f"{missing} not stated"
        return
    found: list[Violation] = []
    for low, high in COUNT_RANGES:
        for key in (low, high):
            if key in node and not (_is_integer(node[key]) and node[key] >= 0):
                found.append((R_COUNT, f"{loc}.{key}", f"{node[key]!r}"))
            elif key in node:
                found.extend(_numeric_problem(node[key], f"{loc}.{key}"))
    for key in _NUMERIC:
        if key in node:
            found.extend(_numeric_problem(node[key], f"{loc}.{key}"))
    if not found:
        counts = any(
            low in node and high in node and node[low] > node[high]
            for low, high in COUNT_RANGES
        )
        if counts or (name in ("integer", "number") and _numeric_range_empty(node)):
            found.append((R_RANGE, loc, "the bounds admit no value"))
    yield from found
    if name == "object":
        named, required = node["properties"], node["required"]
        if not isinstance(named, dict):
            yield R_STATED, f"{loc}.properties", "not a mapping"
            return
        if (
            not isinstance(required, list)
            or not all(isinstance(r, str) for r in required)
            or len(set(required)) != len(required)
            or not set(required) <= set(named)
        ):
            yield R_REQUIRED, f"{loc}.required", f"{required!r}"
    if name == "array" and node.get("unique_items", True) is not True:
        yield R_CONSTRAINT, f"{loc}.unique_items", "true is the only value"
    if "pattern" in node:
        text = node["pattern"]
        why = pattern_problem(text) if isinstance(text, str) else "not text"
        if why:
            yield R_PATTERN, f"{loc}.pattern", why
    if "format" in node and (node["format"] not in FORMATS or "pattern" in node):
        yield R_FORMAT, f"{loc}.format", f"{node['format']!r}"


def shape_problems(node: Any, loc: str) -> Iterator[Violation]:
    """Every violation of the constraint grammar in one shape and the shapes inside it."""
    kinds = [k for k in NODE_KINDS if isinstance(node, dict) and k in node]
    if len(kinds) != 1:
        yield R_NODE, loc, f"shape states {kinds or 'no'} node kinds"
        return
    kind = kinds[0]
    required, optional = NODE_KINDS[kind]
    if kind == "type":
        yield from _type_problems(node, loc)
    elif not set(required) <= set(node) or set(node) - {*required, *optional}:
        yield R_NODE, loc, f"{kind} shape states {sorted(node)}"
        return
    if kind == "definition" and not isinstance(node["definition"], str):
        yield R_REF, loc, f"{node['definition']!r} is not a name"
    if kind == "const":
        yield from _literal_problems(node["const"], loc)
    if kind == "enum":
        values = node["enum"]
        if not isinstance(values, list) or not values:
            yield R_LITERAL, loc, "enum is not a non-empty list"
            return
        for i, value in enumerate(values):
            yield from _literal_problems(value, f"{loc}.enum[{i}]")
        if len({_canon(v) for v in values}) != len(values):
            yield R_LITERAL, loc, "enum repeats a value"
    if kind in COMPOSITIONS:
        members = normalize_shape(node)[kind]
        if (
            not isinstance(members, list)
            or len(node[kind]) < 2
            or len({_canon(m) for m in members}) != len(members)
        ):
            yield R_MEMBERS, loc, f"{kind} needs at least two distinct members"
    for child, where, _ in children(node):
        yield from shape_problems(child, f"{loc}{where}")


def references(node: Any, descends: bool = False) -> Iterator[tuple[str, bool]]:
    """Every definition a shape names, with whether the path to it descends into the value."""
    if not isinstance(node, dict):
        return
    if isinstance(node.get("definition"), str):
        yield node["definition"], descends
    for child, _, inner in children(node):
        yield from references(child, descends or inner)


def _reachable(starts: set[str], edges: dict[str, set[str]]) -> set[str]:
    seen: set[str] = set()
    stack = list(starts)
    while stack:
        name = stack.pop()
        if name not in seen:
            seen.add(name)
            stack.extend(edges.get(name, ()))
    return seen


def _definition_problems(doc: dict) -> Iterator[Violation]:
    definitions = doc["definitions"]
    named = {
        "$.root": doc["root"],
        **{f"$.definitions.{k}": v for k, v in definitions.items()},
    }
    for loc, shape in named.items():
        for name, _ in references(shape):
            if name not in definitions:
                yield R_REF, loc, f"{name!r} is not defined in this document"
    every = {k: {n for n, _ in references(v)} for k, v in definitions.items()}
    same_value = {
        k: {n for n, descends in references(v) if not descends}
        for k, v in definitions.items()
    }
    used = _reachable({n for n, _ in references(doc["root"])}, every)
    for name in definitions:
        if not DEFINITION_NAME.match(name):
            yield R_REACH, "$.definitions", f"{name!r} is not an identifier"
        if name not in used:
            yield R_REACH, "$.definitions", f"{name!r} is not reachable from root"
        if name in _reachable(same_value[name], same_value):
            yield R_CYCLE, f"$.definitions.{name}", "returns to the same value"


def _undigestible(doc: Any) -> list[Violation]:
    """Why ``doc`` has no digest. The bounds come first, so that nothing walks a document past them."""
    if document_depth(doc) > MAX_DEPTH:
        return [(R_DEPTH, "$", f"document nests deeper than {MAX_DEPTH} levels")]
    if document_nodes(doc) > MAX_NODES:
        return [(R_SIZE, "$", f"document holds more than {MAX_NODES} nodes")]
    return list(_json_problems(doc, "$"))


def digest_of(raw: bytes) -> tuple[str | None, list[Violation]]:
    """The normalized digest of a file, or why it has none; every guard of the validator applies."""
    doc, found = read_document(raw)
    found = found or _undigestible(doc)
    if not found and not isinstance(doc, dict):
        found = [(STRUCTURAL, "$", "not a mapping")]
    return (None, found) if found else (structural_requirements_digest(doc), [])


def structural_requirements_violations(doc: Any, schema: dict) -> list[Violation]:
    undigestible = _undigestible(doc)
    if undigestible:
        return undigestible
    descriptor = {
        k: schema[k] for k in ("type", "required", "properties") if k in schema
    }
    shape = [(STRUCTURAL, "$", m) for m in schema_violations(doc, descriptor)]
    if shape:
        return shape
    out: list[Violation] = []
    _closed_keys(doc, descriptor, "$", out)
    contract = doc["contract"]
    for i, source in enumerate(
        [contract["source"], *(contract.get("supporting") or [])]
    ):
        for field, form in (("revision", REVISION), ("digest", SEMANTIC_DIGEST)):
            if not form.match(source[field]):
                out.append(
                    (R_SOURCE, f"$.contract source {i}.{field}", f"{source[field]!r}")
                )
    out.extend(shape_problems(doc["root"], "$.root"))
    for name, definition in doc["definitions"].items():
        out.extend(shape_problems(definition, f"$.definitions.{name}"))
    out.extend(_definition_problems(doc))
    ids = [entry["id"] for entry in doc["unresolved"]]
    for entry in doc["unresolved"]:
        if ids.count(entry["id"]) != 1 or entry["reason"] not in UNRESOLVED_REASONS:
            out.append((R_UNRES, f"$.unresolved[{entry['id']}]", entry["reason"]))
    provenance = doc["provenance"]
    if provenance["ir_transition"] != IR_TRANSITION or provenance["operations"] != [
        "derivation"
    ]:
        out.append((R_PROV, "$.provenance", "not the ir_catalog transition"))
    if doc["structural_requirements_digest"] != structural_requirements_digest(doc):
        out.append((R_DIGEST, "$", "digest does not match the normal form"))
    return out


# --- suite --------------------------------------------------------------------
def _constructs_used(node: Any) -> Iterator[str]:
    if isinstance(node, dict):
        yield from (str(k) for k in node if k != "type")
        if isinstance(node.get("type"), str):
            yield f"type {node['type']}"
        for child, _, _ in children(node):
            yield from _constructs_used(child)


def _reversed_order(node: Any) -> Any:
    """The same document with every mapping, and every list order the normal form ignores, reversed."""
    if isinstance(node, dict):
        free = {"required", "enum", "unresolved", *COMPOSITIONS}
        return {
            k: (
                [_reversed_order(v) for v in reversed(node[k])]
                if k in free and isinstance(node[k], list)
                else _reversed_order(node[k])
            )
            for k in reversed(list(node))
        }
    return [_reversed_order(v) for v in node] if isinstance(node, list) else node


def _compositions(value: Any, names: tuple[str, ...]) -> list[tuple[str, int]]:
    """Every composition in a parsed document or schema, as its kind and number of members."""
    found, stack = [], [value]
    while stack:
        node = stack.pop()
        if isinstance(node, dict):
            for kind, name in zip(COMPOSITIONS, names, strict=True):
                if isinstance(node.get(name), list):
                    found.append((kind, len(node[name])))
            stack.extend(node.values())
        elif isinstance(node, list):
            stack.extend(node)
    return sorted(found)


def run_suite(fixtures: Path, schema_path: Path) -> tuple[list[str], list[str]]:
    schema = _load(schema_path)
    passes: list[str] = []
    failures: list[str] = []

    def judge(ok: bool, line: str, why: object = "") -> None:
        (passes if ok else failures).append(line if ok else f"{line}: {why}")

    contracts = {c["id"]: c for c in _load(fixtures / "contracts.yaml")["contracts"]}
    positives: dict[str, dict] = {}
    used: set[str] = {"definitions"}
    for path in sorted((fixtures / "positive").glob("*.yaml")):
        doc, found = read_document(path.read_bytes())
        found = found or structural_requirements_violations(doc, schema)
        judge(not found, f"positive {path.name}", found)
        if found:
            continue
        positives[path.stem] = doc
        same = structural_requirements_digest(_reversed_order(doc))
        judge(
            same == doc.get("structural_requirements_digest"),
            f"digest-order-independence {path.name}",
            same,
        )
        judge(
            normalize(normalize(doc)) == normalize(doc),
            f"the normal form is its own normal form {path.name}",
        )
        record = contracts.get(doc["contract"]["source"]["locator"])
        judge(
            record is not None
            and semantic_digest(record) == doc["contract"]["source"]["digest"],
            f"contract source digest {path.name}",
            doc["contract"]["source"],
        )
        for shape in (doc["root"], *doc["definitions"].values()):
            used.update(_constructs_used(shape))
    unused = sorted(
        (grammar_constructs() | {f"type {t}" for t in TYPE_CONSTRAINTS}) - used
    )
    judge(not unused, "every construct is used by a positive specimen", unused)
    judge(len(positives) >= 2, "at least two specimens", len(positives))

    # A rendering is data here: this script renders nothing and only holds the file to the normal
    # form. A compiler of the binding must produce exactly this JSON value.
    nested = 0
    for path in sorted((fixtures / "rendering").glob("*.schema.json")):
        schema_document = json.loads(path.read_text(encoding="utf-8"))
        doc = positives[path.name.removesuffix(".schema.json")]
        shapes = [normalize(doc)["root"], normalize(doc)["definitions"]]
        stated = _compositions([doc["root"], doc["definitions"]], COMPOSITIONS)
        want = _compositions(shapes, COMPOSITIONS)
        judge(
            _compositions(schema_document, ("allOf", "anyOf", "oneOf")) == want,
            f"rendering of the normal form {path.name}",
            want,
        )
        judge(
            str(schema_document.get("$comment")).split(" ")[-1]
            == doc["structural_requirements_digest"],
            f"rendering cites its source {path.name}",
        )
        nested += {k for k, _ in set(stated) - set(want)} >= {"all_of", "any_of"}
    judge(nested >= 1, "a rendered specimen nests an all_of and an any_of", nested)

    # The digest command must refuse, in bounded time, what the validator refuses to walk.
    for name, rule, text in (
        ("one level too deep", R_DEPTH, "{a: " * MAX_DEPTH + "[]" + "}" * MAX_DEPTH),
        ("one node too many", R_SIZE, "[" + "0, " * MAX_NODES + "]"),
        (
            "an alias fan-out of a few hundred bytes",
            R_SIZE,
            "a0: &a0 [1]\n"
            + "".join(f"a{n}: &a{n} [{f'*a{n - 1}, ' * 10}]\n" for n in range(1, 13)),
        ),
    ):
        digest, found = digest_of(text.encode("utf-8"))
        judge([v[0] for v in found] == [rule], f"no digest for {name}", found or digest)
    inner = MAX_DEPTH - 1
    for name, text in (
        ("the depth limit", "{a: " * inner + "[]" + "}" * inner),
        ("the node limit", "{a: [" + "0, " * (MAX_NODES - 2) + "]}"),
    ):
        digest, found = digest_of(text.encode("utf-8"))
        judge(digest is not None, f"a digest at {name}", found)

    declared = set(schema.get("semantic_rules") or [])
    code_rules = {v for k, v in globals().items() if k.startswith("R_")}
    judge(declared == code_rules, "rule-catalog parity", sorted(declared ^ code_rules))
    covered: set[str] = set()
    for path in sorted((fixtures / "negative").glob("*.yaml")):
        group = _load(path)
        for spec in group["cases"]:
            name = f"negative {path.name}#{spec['id']}"
            rule = spec["violates"]
            covered.add(rule)
            if "text" in spec:
                source = fixtures / "positive" / f"{group['document']}.yaml"
                text = source.read_text(encoding="utf-8")
                old, new = spec["text"]["replace"], spec["text"]["by"]
                _, found = read_document(text.replace(old, new).encode("utf-8"))
                judge(
                    text.count(old) == 1
                    and [v[0] for v in found] == [rule]
                    and spec["names"] in f"{found[0][1]} {found[0][2]}",
                    f"{name} rejected under {rule}",
                    found,
                )
                continue
            doc = _apply(
                positives[spec.get("document", group["document"])], spec["mutation"]
            )
            if spec.get("redigest", True) and not _undigestible(doc):
                doc["structural_requirements_digest"] = structural_requirements_digest(
                    doc
                )
            rules = {v[0] for v in structural_requirements_violations(doc, schema)}
            # Exactly the named rule: a case rejected for another reason proves nothing.
            judge(rules == {rule}, f"{name} rejected under {rule}", sorted(rules))
    uncovered = sorted(declared - covered)
    judge(not uncovered, "every semantic rule has a negative case", uncovered)
    return passes, failures


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suite")
    s.add_argument("--fixtures", type=Path, required=True)
    s.add_argument("--schema", type=Path, required=True)
    sub.add_parser("digest").add_argument("path", type=Path)
    args = parser.parse_args(argv)
    if args.cmd == "digest":
        digest, found = digest_of(args.path.read_bytes())
        print(digest or f"INVALID: {' '.join(found[0])}")
        return 0 if digest else 1
    passes, failures = run_suite(args.fixtures, args.schema)
    for line in passes:
        print("PASS", line)
    for line in failures:
        print("FAIL", line)
    print(f"{len(passes)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
