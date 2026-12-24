#!/usr/bin/env python3
"""Reference check of l9.behavior-contract/v1 (schema l9.schema/behavior-contract@1).

Read-only and deterministic. ``problems`` decides every semantic rule of
``semantics/behavior_contract.schema.yaml`` from the document alone and returns
``Problem(rule, path, value)``, where ``rule`` is the exact ``semantic_rules``
string (or ``structural``). Shape is checked with the repository's own
l9.schema-definition/v1 interpreter, reused unchanged.

It evaluates no document, calls no port and computes no example. The conditions
of ``content_admission`` that need a topology or a file are not decided here.

Usage:
  behavior_contract.py check  <document.yaml> [--generable]
  behavior_contract.py digest <document.yaml>
  behavior_contract.py suite  [--pack docs/candidates/sce-br01-fs3]

Exit status is 0 only when nothing was refused.
"""

from __future__ import annotations

import argparse
import copy
import datetime
import hashlib
import json
import math
import random
import re
import sys
from collections.abc import Iterable, Mapping
from pathlib import Path
from typing import Any, NamedTuple

import yaml

REPO_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from behavior_contract_cases import encoded, materialized
from fixture_conformance_ir import schema_violations, semantic_digest

SCHEMA_PATH = REPO_ROOT / "semantics" / "behavior_contract.schema.yaml"
PACK_PATH = REPO_ROOT / "docs" / "candidates" / "sce-br01-fs3"
STRUCTURAL = "structural"

# --- rule strings (behavior_contract.schema.yaml#semantic_rules) --------------
R_FIELDS = "every_object_carries_only_the_fields_this_schema_names_and_an_unknown_field_is_invalid"
R_LIMITS = "the_document_nests_and_grows_within_the_limits_enforcement_states"
R_ONE_READING = (
    "the_text_reads_the_same_under_yaml_1_1_and_under_the_yaml_1_2_core_schema"
)
R_STEP = "every_step_is_exactly_one_of_derive_read_or_guard_and_every_target_is_exactly_one_of_outcome_or_effect"
R_NAMES = "every_name_has_the_declared_form_and_is_declared_exactly_once_before_it_is_read_and_reserved_names_are_not_declared"
R_SORT = "every_sort_is_built_in_or_a_declared_enum_with_unique_values"
R_EXPR = "every_expression_is_well_sorted_under_the_reused_operators_predicates_and_digest_and_no_other_operator_exists"
R_PROOF = "an_optional_or_nullable_variable_is_read_or_passed_only_where_absence_and_null_are_accepted_or_disproven"
R_VALUE = (
    "a_constructed_record_or_list_is_a_value_only_and_is_never_read_by_an_operator"
)
R_DIGEST = "a_digest_is_the_whole_value_of_a_derive_step_and_states_its_canonicalization_and_encoding"
R_UNDIGESTIBLE = "undigestible_is_stated_exactly_when_an_rfc8785_digest_covers_an_opaque_value_or_an_integer_that_is_not_a_constant"
R_CALL = "every_called_operation_is_declared_under_its_port_and_receives_exactly_its_parameters"
R_USED = "every_declared_port_operation_effect_and_outcome_is_used"
R_BOUNDARY = "a_read_step_calls_only_a_read_operation_and_an_effect_calls_only_an_operation_of_its_boundary"
R_CLASSES = "every_operation_declares_only_outcome_classes_of_its_class_and_at_least_one_of_each_required_class"
R_MAPPED = "every_operation_outcome_is_mapped_exactly_once_at_each_call"
R_CONTINUE = "a_read_maps_exactly_one_returned_outcome_to_continue"
R_WRITES = "a_commit_declares_at_least_one_write_and_receives_exactly_its_declared_writes_and_no_other_class_declares_writes"
R_CONDITION = "a_condition_parameter_is_only_for_a_commit_and_names_what_it_compares_and_no_other_role_does"
R_IDENTITY = "an_operation_has_at_most_one_identity_parameter_an_external_operation_has_exactly_one_and_a_read_has_none"
R_IDENTITY_SET = "an_identity_parameter_is_neither_optional_nor_nullable"
R_ALREADY = (
    "already_applied_and_already_performed_exist_only_with_an_identity_parameter"
)
R_ONE_BOUNDARY = "a_document_never_declares_both_an_atomic_and_an_external_effect"
R_EXTERNAL = "an_external_effect_names_prepared_by_and_settled_by_and_an_atomic_effect_names_neither"
R_SETTLED = "settled_by_of_an_external_effect_names_another_operation_than_the_one_the_document_states"
R_PREPARED = "prepared_by_names_a_read_before_every_site_that_selects_the_effect_and_a_guard_between_them_reads_its_fields"
R_PREPARED_IDENTITY = "the_identity_argument_of_an_external_effect_is_a_bare_field_of_the_read_prepared_by_names"
R_UNKNOWN = "an_unknown_class_operation_outcome_maps_only_to_an_unknown_class_outcome_and_a_step_reaches_one_only_after_a_read"
R_CONSISTENT = "outcome_classes_follow_outcomes_consistency"
R_REASON = "every_outcome_of_class_refusal_unavailable_or_unknown_carries_a_reason_code_and_no_other_does"
R_REPLAY = "only_a_replay_returns_an_opaque_variable_as_its_entire_result"
R_DEFINED = (
    "every_variable_an_outcome_or_effect_reads_is_defined_at_every_site_that_selects_it"
)
R_IDEMPOTENCY = "idempotency_is_none_exactly_for_a_document_with_no_effect_and_gate_runtime_is_only_for_an_interface_action"
R_OPERATION_IDENTITY = (
    "operation_identity_requires_an_identity_parameter_on_the_operation_of_every_effect"
)
R_CONTEXT = "an_input_from_context_is_only_for_an_interface_action_and_names_a_fixture_ir_v2_context_field_of_its_sort"
R_GENERABLE = (
    "a_document_with_unresolved_entries_or_status_candidate_never_supports_generable"
)
R_AUTHORITY = "a_document_adds_no_authority_and_grants_no_admission_routing_credential_or_execution_right"

MAX_DEPTH = 256
MAX_NODES = 50_000
MAX_INT = 2**64 - 1  # of a constant and of an integer read (schema sorts.int)
# (containers inside each other, values) of an opaque value, by where it is read
REQUEST_LIMITS = (128, 1_000_000)
ANSWER_LIMITS = (1024, 16_000_000)
CONTROL = re.compile("[\x00-\x1f\x7f]")  # never in a semantic_ref
SURROGATE = re.compile("[\ud800-\udfff]")  # never in any text of a document
BYTE_ORDER_MARK = "\ufeff"
YAML_1_1_BREAKS = re.compile("[\u0085\u2028\u2029]")
NAME = re.compile(r"[a-z][a-z0-9_]*")
COMPARES = re.compile(rf"{NAME.pattern}\.{NAME.pattern}")
BUILT_IN_SORTS = frozenset({"bool", "int", "string", "digest", "opaque"})
RESERVED_STEP_NAMES = frozenset({"input", "effect"})
RESERVED_PARAMETER_NAMES = frozenset({"writes", "self"})
RESERVED_FIELDS = frozenset(
    {
        "authority",
        "admission",
        "approval",
        "routing",
        "credentials",
        "permissions",
        "execution_right",
    }
)
CONTEXT_FIELDS = {
    "tenant_ref": "string",
    "principal_ref": "string",
    "authorization_ref": "string",
    "budget_ms": "int",
    "idempotency_key": "string",
}
BOOL_OPERATORS = frozenset({"and", "or"})
SAME_SORT_OPERATORS = frozenset({"eq", "ne"})
ORDER_OPERATORS = frozenset({"lt", "le", "gt", "ge"})
OPERATORS = (
    BOOL_OPERATORS
    | SAME_SORT_OPERATORS
    | ORDER_OPERATORS
    | {"not", "add", "sub", "ite"}
)
PREDICATES = frozenset({"is_present", "is_null"})
CANONICALIZATIONS = frozenset({"projection_engine_canonical_json", "rfc8785"})
ENCODINGS = frozenset({"prefixed", "bare"})
RFC8785_MAX_INT = 2**53 - 1
OUTCOME_CLASSES = {
    "read": ("returned", "unavailable"),
    "commit": ("committed", "already_applied", "not_committed", "unknown"),
    "external": ("performed", "already_performed", "not_performed", "unknown"),
}
REQUIRED_CLASSES = {
    "read": ("returned", "unavailable"),
    "commit": ("committed", "not_committed", "unknown"),
    "external": ("performed", "not_performed", "unknown"),
}
UNANSWERED = {"read": "unavailable", "commit": "unknown", "external": "unknown"}
BOUNDARY_CLASS = {"atomic": "commit", "external": "external"}
REASONED = frozenset({"refusal", "unavailable", "unknown"})
STEP_KINDS = ("derive", "read", "guard")


class Problem(NamedTuple):
    """One refused rule: the exact rule string, where, and the value at fault."""

    rule: str
    path: str
    value: str


class Variable(NamedTuple):
    sort: str | None
    optional: bool = False
    nullable: bool = False


class Site(NamedTuple):
    """One place a path selects an outcome or an effect, with what holds there."""

    path: str
    variables: Mapping[str, Variable]
    facts: frozenset[tuple[str, str]]
    step: int  # index of the selecting step; len(steps) for finish; -1 before the first
    kind: str  # invalid_input, step, unavailable_read or effect
    reads: frozenset[str] = frozenset()  # read steps up to and including this one


# --- document text -------------------------------------------------------------
class DuplicateKey(ValueError):
    pass


class Reader(yaml.SafeLoader):
    """The pure Python SafeLoader (schema enforcement.reader), which the C loader does not
    replace, refusing a mapping that states one key twice."""


def _unique_mapping(loader: Reader, node: yaml.MappingNode) -> dict:
    loader.flatten_mapping(node)
    out: dict = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in out:
            raise DuplicateKey(str(key))
        out[key] = loader.construct_object(value_node, deep=True)
    return out


Reader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)


# The YAML 1.2 core schema (section 10.3.2); a plain scalar it does not match is text.
CORE_SCALARS: tuple[tuple[re.Pattern[str], Any], ...] = (
    (re.compile(r"null|Null|NULL|~|"), lambda _: None),
    (re.compile(r"true|True|TRUE"), lambda _: True),
    (re.compile(r"false|False|FALSE"), lambda _: False),
    (re.compile(r"[-+]?[0-9]+"), int),
    (re.compile(r"0o[0-7]+|0x[0-9a-fA-F]+"), lambda v: int(v, 0)),
    (re.compile(r"[-+]?(\.[0-9]+|[0-9]+(\.[0-9]*)?)([eE][-+]?[0-9]+)?"), float),
    (re.compile(r"[-+]?(\.inf|\.Inf|\.INF)"), lambda v: float(v.replace(".", ""))),
    (re.compile(r"\.nan|\.NaN|\.NAN"), lambda _: math.nan),
)


def _core_value(text: str) -> Any:
    for pattern, value in CORE_SCALARS:
        if pattern.fullmatch(text):
            return value(text)
    return text


def _one_reading(text: str) -> bool:
    """Whether YAML 1.1 (PyYAML) and the YAML 1.2 core schema give plain *text* one value."""
    reader = yaml.SafeLoader("")
    tag = reader.resolve(yaml.ScalarNode, text, (True, False))
    try:
        value = reader.construct_object(yaml.ScalarNode(tag, text))
        # repr tells 1 from 1.0 and True, and calls nan equal to nan
        return repr(value) == repr(_core_value(text))
    except Exception:  # noqa: BLE001 - a scalar PyYAML cannot build has no common value
        return False


def _text_problems(text: str) -> list[Problem]:
    """What YAML 1.1 (PyYAML) and the YAML 1.2 core schema read apart, and nesting past
    the limit, which is refused before anything is built from it."""
    out = [
        Problem(
            R_ONE_READING,
            f"line {text.count(chr(10), 0, found.start()) + 1}",
            f"U+{ord(found.group()):04X}",
        )
        for found in YAML_1_1_BREAKS.finditer(text)
    ]
    if out:  # such a character can also make the text unparsable
        return out
    depth = 0
    judged: dict[str, bool] = {}
    for event in yaml.parse(text, Loader=Reader):
        if isinstance(event, yaml.CollectionStartEvent):
            depth += 1
            if depth > MAX_DEPTH:
                return [Problem(R_LIMITS, "$", f"deeper than {MAX_DEPTH} levels")]
        elif isinstance(event, yaml.CollectionEndEvent):
            depth -= 1
        line = f"line {event.start_mark.line + 1}"
        if getattr(event, "tag", None) is not None:
            out.append(Problem(R_ONE_READING, line, f"tag {event.tag}"))
        elif isinstance(event, yaml.ScalarEvent) and event.implicit[0]:
            if event.value not in judged:
                judged[event.value] = _one_reading(event.value)
            if not judged[event.value]:
                out.append(Problem(R_ONE_READING, line, event.value))
    return out


def read_document(text: str) -> tuple[Any, list[Problem]]:
    """Parse *text*. What only the text shows is decided here: an ambiguous plain scalar,
    a repeated key or unparsable text is a problem, not an exception."""
    if text.startswith(BYTE_ORDER_MARK):
        return None, [Problem(STRUCTURAL, "$", "byte order mark")]
    try:
        found = _text_problems(text)
        return (
            (None, found)
            if found
            else (
                yaml.load(text, Loader=Reader),
                [],
            )
        )
    except DuplicateKey as exc:
        return None, [Problem(R_NAMES, "$", f"key stated twice: {exc}")]
    except Exception as exc:  # noqa: BLE001 - a text the reader refuses is invalid
        return None, [Problem(STRUCTURAL, "$", f"unparsable: {type(exc).__name__}")]


def read_bytes(raw: bytes) -> tuple[Any, list[Problem]]:
    """``read_document`` for the bytes of a file, its encoding included."""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, [Problem(STRUCTURAL, "$", "not UTF-8")]
    return read_document(text)


def document_digest(document: Any) -> str:
    """The semantic digest of the whole parsed document (schema normalization.digest)."""
    return semantic_digest(document)


def file_digest(raw: bytes) -> str:
    """The digest a topology contracts.behavior entry records."""
    return "sha256:" + hashlib.sha256(raw).hexdigest()


def _limits(document: Any) -> list[Problem]:
    count, stack = 0, [(document, 0)]
    while stack:
        node, depth = stack.pop()
        count += 1
        if count > MAX_NODES:
            return [Problem(R_LIMITS, "$", f"more than {MAX_NODES} nodes")]
        children: Iterable[Any] = ()
        if isinstance(node, dict):
            children = node.values()
        elif isinstance(node, list):
            children = node
        else:
            continue
        if depth + 1 > MAX_DEPTH:
            return [Problem(R_LIMITS, "$", f"deeper than {MAX_DEPTH} levels")]
        stack.extend((c, depth + 1) for c in children)
    return []


def _lone_surrogates(document: Any) -> list[Problem]:
    """Every key or value that is not Unicode text; where it stands is spelled on a hit."""
    out: list[Problem] = []
    stack: list[tuple[Any, Any]] = [(document, ())]
    while stack:
        node, place = stack.pop()
        if isinstance(node, dict):
            for key, value in node.items():
                stack.append((key, (place, key)))
                stack.append((value, (place, key)))
        elif isinstance(node, list):
            stack.extend((item, (place, i)) for i, item in enumerate(node))
        elif isinstance(node, str) and SURROGATE.search(node):
            path = ""
            while place:
                place, key = place
                step = f"[{key}]" if isinstance(key, int) else f".{key!a}"
                path = step.replace("'", "") + path
            out.append(Problem(STRUCTURAL, f"${path}", "lone surrogate"))
    return out


def _closed(value: Any, descriptor: Any, path: str, out: list[Problem]) -> None:
    """Refuse undeclared fields, claims of authority, optional fields stated null and
    control characters in a coordinate."""
    if descriptor.get("type") == "semantic_ref" and isinstance(value, str):
        out.extend(
            Problem(STRUCTURAL, path, f"control character U+{ord(found.group()):04X}")
            for found in CONTROL.finditer(value)
        )
    if isinstance(value, dict) and "properties" in descriptor:
        props = descriptor["properties"]
        for key in value:
            if key not in props:
                rule = R_AUTHORITY if key in RESERVED_FIELDS else R_FIELDS
                out.append(Problem(rule, path, str(key)))
            elif value[key] is None:
                out.append(Problem(STRUCTURAL, f"{path}.{key}", "null"))
        for key, child in props.items():
            if value.get(key) is not None:
                _closed(value[key], child, f"{path}.{key}", out)
    elif isinstance(value, list) and isinstance(descriptor.get("items"), dict):
        for index, item in enumerate(value):
            _closed(item, descriptor["items"], f"{path}[{index}]", out)


# --- what an expression proves (schema variables.proof) -------------------------
Facts = frozenset[tuple[str, str]]
NOTHING: Facts = frozenset()


def proven(node: Any, truth: bool) -> Facts:
    """The facts that hold when boolean expression *node* evaluates to *truth*."""
    if not isinstance(node, dict):
        return NOTHING
    op = node.get("op")
    if op == "is_present":
        return frozenset({("present", str(node.get("var")))}) if truth else NOTHING
    if op == "is_null":
        return frozenset({("present" if truth else "not_null", str(node.get("var")))})
    args = node.get("args")
    if not isinstance(op, str) or not isinstance(args, list):
        return NOTHING
    if op == "not" and len(args) == 1:
        return proven(args[0], not truth)
    if op in BOOL_OPERATORS and args:
        sides = [proven(a, truth) for a in args]
        every = (op == "and") == truth
        return (
            frozenset().union(*sides)
            if every
            else frozenset.intersection(*[frozenset(s) for s in sides])
        )
    return NOTHING


def variables_read(node: Any) -> set[str]:
    """Every variable name *node* reads, predicates included."""
    found: set[str] = set()
    stack = [node]
    while stack:
        item = stack.pop()
        if isinstance(item, dict):
            if isinstance(item.get("var"), str):
                found.add(item["var"])
            stack.extend(item.values())
        elif isinstance(item, list):
            stack.extend(item)
    return found


class _Checker:
    def __init__(self, document: Mapping[str, Any]):
        self.doc = document
        self.out: list[Problem] = []
        self.enums: dict[str, list[str]] = {}
        self.operations: dict[tuple[str, str], dict] = {}
        self.outcomes: dict[str, dict] = {}
        self.effects: dict[str, dict] = {}
        self.outcome_sites: dict[str, list[Site]] = {}
        self.effect_sites: dict[str, list[Site]] = {}
        self.called: set[tuple[str, str]] = set()
        self.read_index: dict[str, int] = {}
        self.guard_reads: list[tuple[int, set[str]]] = []

    def refuse(self, rule: str, path: str, value: Any) -> None:
        problem = Problem(rule, path, str(value))
        if problem not in self.out:
            self.out.append(problem)

    # --- declarations ---------------------------------------------------------
    def declare(
        self,
        items: list[dict],
        key: str,
        path: str,
        reserved: frozenset[str] = frozenset(),
        formed: bool = True,
    ) -> dict[str, dict]:
        seen: dict[str, dict] = {}
        for index, item in enumerate(items):
            name = item[key]
            here = f"{path}[{index}].{key}"
            malformed = formed and not NAME.fullmatch(name)
            if malformed or name in seen or name in reserved:
                self.refuse(R_NAMES, here, name)
            else:
                seen[name] = item
        return seen

    def sort(self, value: str, path: str) -> str | None:
        if value in BUILT_IN_SORTS or value in self.enums:
            return value
        self.refuse(R_SORT, path, value)
        return None

    def slot(self, item: Mapping[str, Any], path: str) -> Variable:
        return Variable(
            self.sort(item["sort"], f"{path}.sort"), item["optional"], item["nullable"]
        )

    def slots(self, items: list[dict], path: str) -> dict[str, Variable]:
        self.declare(items, "name", path)
        return {i["name"]: self.slot(i, f"{path}[{n}]") for n, i in enumerate(items)}

    def declarations(self) -> dict[str, Variable]:
        doc = self.doc
        for index, enum in enumerate(doc["enums"]):
            if len(set(enum["values"])) != len(enum["values"]):
                self.refuse(R_SORT, f"$.enums[{index}].values", enum["id"])
        self.enums = {
            k: v["values"]
            for k, v in self.declare(
                doc["enums"], "id", "$.enums", BUILT_IN_SORTS
            ).items()
        }
        self.declare(doc["inputs"], "name", "$.inputs")
        variables: dict[str, Variable] = {}
        action = doc["operation"]["kind"] == "interface_action"
        for index, item in enumerate(doc["inputs"]):
            path = f"$.inputs[{index}]"
            variables[f"input.{item['name']}"] = self.slot(item, path)
            if item["from"] == "context" and (
                not action
                or len(item["path"]) != 1
                or CONTEXT_FIELDS.get(item["path"][0]) != item["sort"]
            ):
                self.refuse(R_CONTEXT, path, ".".join(item["path"]))
        self.declare(doc["ports"], "port_ref", "$.ports", formed=False)
        for p, port in enumerate(doc["ports"]):
            at = f"$.ports[{p}].operations"
            self.declare(port["operations"], "operation", at)
            for o, operation in enumerate(port["operations"]):
                self.operation(port["port_ref"], operation, f"{at}[{o}]")
        self.effects = self.declare(doc["effects"], "id", "$.effects")
        self.outcomes = self.declare(doc["outcomes"], "id", "$.outcomes")
        return variables

    def operation(self, port_ref: str, op: dict, path: str) -> None:
        kind = op["class"]
        self.declare(
            op["parameters"], "name", f"{path}.parameters", RESERVED_PARAMETER_NAMES
        )
        parameters: dict[str, Variable] = {}
        identities = []
        for index, parameter in enumerate(op["parameters"]):
            here = f"{path}.parameters[{index}]"
            parameters[parameter["name"]] = self.slot(parameter, here)
            condition = parameter["role"] == "condition"
            stated = "compares" in parameter
            if (
                condition != stated
                or (condition and kind != "commit")
                or (stated and not COMPARES.fullmatch(parameter["compares"]))
            ):
                self.refuse(R_CONDITION, here, parameter["name"])
            if parameter["role"] == "identity":
                identities.append(parameter["name"])
                if parameter["optional"] or parameter["nullable"]:
                    self.refuse(R_IDENTITY_SET, here, parameter["name"])
        allowed = {"read": (0,), "commit": (0, 1), "external": (1,)}[kind]
        if len(identities) not in allowed:
            self.refuse(R_IDENTITY, f"{path}.parameters", len(identities))
        writes: dict[str, dict[str, Variable]] = {}
        if (kind == "commit") != ("writes" in op):
            self.refuse(R_WRITES, path, op["operation"])
        elif kind == "commit":
            self.declare(op["writes"], "record", f"{path}.writes")
            writes = {
                w["record"]: self.slots(w["fields"], f"{path}.writes[{i}].fields")
                for i, w in enumerate(op["writes"])
            }
        self.declare(op["outcomes"], "outcome", f"{path}.outcomes")
        outcomes: dict[str, tuple[str, dict[str, Variable]]] = {}
        for index, outcome in enumerate(op["outcomes"]):
            here = f"{path}.outcomes[{index}]"
            if outcome["class"] not in OUTCOME_CLASSES[kind]:
                self.refuse(R_CLASSES, f"{here}.class", outcome["class"])
            elif outcome["class"].startswith("already_") and not identities:
                self.refuse(R_ALREADY, here, outcome["outcome"])
            outcomes[outcome["outcome"]] = (
                outcome["class"],
                self.slots(outcome["fields"], f"{here}.fields"),
            )
        present = {c for c, _ in outcomes.values()}
        for required in REQUIRED_CLASSES[kind]:
            if required not in present:
                self.refuse(R_CLASSES, f"{path}.outcomes", f"no {required}")
        self.operations[(port_ref, op["operation"])] = {
            "class": kind,
            "parameters": parameters,
            "optional": {k for k, v in parameters.items() if v.optional},
            "identity": identities[0] if identities else None,
            "writes": writes,
            "outcomes": outcomes,
        }

    # --- expressions and values -------------------------------------------------
    def variable(self, name: Any, site: Site, path: str, undefined: str) -> Variable:
        if isinstance(name, str) and name in site.variables:
            return site.variables[name]
        self.refuse(undefined, path, name)
        return Variable(None)

    def disproven(self, name: str, var: Variable, facts: Facts) -> bool:
        return (not var.optional or ("present", name) in facts) and (
            not var.nullable or ("not_null", name) in facts
        )

    def expression(
        self, node: Any, site: Site, path: str, undefined: str
    ) -> str | None:
        """The sort of *node* read as an operand or condition; None once refused."""
        if not isinstance(node, dict):
            self.refuse(R_EXPR, path, node)
            return None
        keys = set(node)
        if keys in ({"record"}, {"list"}):
            self.refuse(R_VALUE, path, next(iter(keys)))
            return None
        if keys == {"const"}:
            value = node["const"]
            if value is None:
                self.refuse(R_PROOF, path, "null")
                return None
            for sort in ("bool", "int", "string"):
                if of_sort(value, sort, {}):
                    return sort
            self.refuse(R_EXPR, path, value)
            return None
        if keys == {"sym", "sort"}:
            sort_id = node["sort"] if isinstance(node["sort"], str) else ""
            if node["sym"] in self.enums.get(sort_id, []):
                return sort_id
            self.refuse(R_EXPR, path, f"{node['sym']} of {node['sort']}")
            return None
        if keys == {"var"}:
            var = self.variable(node["var"], site, path, undefined)
            if var.sort is not None and not self.disproven(
                node["var"], var, site.facts
            ):
                self.refuse(R_PROOF, path, node["var"])
            return var.sort
        op = node.get("op")
        if not isinstance(op, str):
            self.refuse(R_EXPR, path, op if "op" in node else sorted(map(str, keys)))
            return None
        if op in PREDICATES and keys == {"op", "var"}:
            var = self.variable(node["var"], site, path, undefined)
            if var.sort is not None and not (
                var.optional if op == "is_present" else var.nullable
            ):
                self.refuse(R_EXPR, path, f"{op} {node['var']}")
            return "bool"
        if op == "digest":
            self.refuse(R_DIGEST, path, "digest outside a derive step")
            return None
        if (
            op not in OPERATORS
            or keys != {"op", "args"}
            or not isinstance(node["args"], list)
        ):
            self.refuse(R_EXPR, path, op)
            return None
        return self.operator(op, node["args"], site, path, undefined)

    def operator(
        self, op: str, args: list, site: Site, path: str, undefined: str
    ) -> str | None:
        sorts: list[str | None] = []
        for index, arg in enumerate(args):
            facts = site.facts
            if op in BOOL_OPERATORS:
                for earlier in args[:index]:
                    facts |= proven(earlier, op == "and")
            elif op == "ite" and index and args:
                facts |= proven(args[0], index == 1)
            sorts.append(
                self.expression(
                    arg,
                    site._replace(facts=facts),
                    f"{path}.args[{index}]",
                    undefined,
                )
            )
        if None in sorts:
            return None
        if op in BOOL_OPERATORS:
            ok, result = len(sorts) >= 2 and set(sorts) == {"bool"}, "bool"
        elif op == "not":
            ok, result = sorts == ["bool"], "bool"
        elif op in SAME_SORT_OPERATORS:
            ok, result = (
                len(sorts) == 2 and sorts[0] == sorts[1] and sorts[0] != "opaque",
                "bool",
            )
        elif op in ORDER_OPERATORS:
            ok, result = sorts == ["int", "int"], "bool"
        elif op == "add":
            ok, result = len(sorts) >= 2 and set(sorts) == {"int"}, "int"
        elif op == "sub":
            ok, result = sorts == ["int", "int"], "int"
        else:  # ite
            ok = (
                len(sorts) == 3
                and sorts[0] == "bool"
                and sorts[1] == sorts[2]
                and sorts[1] != "opaque"
            )
            result = str(sorts[1]) if ok else ""
        if not ok:
            self.refuse(R_EXPR, path, f"{op} {sorts}")
            return None
        return result

    def member(
        self, node: Any, site: Site, path: str, undefined: str, *, absent: bool
    ) -> None:
        """A record member (absence accepted) or a list element or digested value."""
        if isinstance(node, dict) and node == {"const": None}:
            return
        if isinstance(node, dict) and set(node) in ({"record"}, {"list"}):
            self.constructed(node, site, path, undefined)
        elif isinstance(node, dict) and set(node) == {"var"}:
            var = self.variable(node["var"], site, path, undefined)
            if (
                not absent
                and var.optional
                and ("present", node["var"]) not in site.facts
            ):
                self.refuse(R_PROOF, path, node["var"])
        else:
            self.expression(node, site, path, undefined)

    def constructed(self, node: dict, site: Site, path: str, undefined: str) -> None:
        if "record" in node:
            members = node["record"]
            if not isinstance(members, dict):
                self.refuse(R_EXPR, path, members)
                return
            for key, value in members.items():
                if not key or not of_sort(key, "string", {}):
                    self.refuse(R_EXPR, f"{path}.record", key)
                self.member(value, site, f"{path}.record.{key}", undefined, absent=True)
        else:
            if not isinstance(node["list"], list):
                self.refuse(R_EXPR, path, node["list"])
                return
            for index, value in enumerate(node["list"]):
                self.member(
                    value, site, f"{path}.list[{index}]", undefined, absent=False
                )

    def fits(
        self,
        node: Any,
        slot: Variable,
        site: Site,
        path: str,
        undefined: str,
        rule: str,
    ) -> None:
        """*node* as the whole value of a parameter or write field declared as *slot*."""
        if slot.sort is None:
            return
        if isinstance(node, dict) and set(node) in ({"record"}, {"list"}):
            if slot.sort != "opaque":
                self.refuse(rule, path, f"{next(iter(node))} for {slot.sort}")
            self.constructed(node, site, path, undefined)
            return
        if isinstance(node, dict) and node == {"const": None}:
            if not slot.nullable:
                self.refuse(R_PROOF, path, "null")
            return
        if isinstance(node, dict) and set(node) == {"var"}:
            var = self.variable(node["var"], site, path, undefined)
            if var.sort is None:
                return
            name = node["var"]
            if (
                var.optional
                and not slot.optional
                and ("present", name) not in site.facts
            ) or (
                var.nullable
                and not slot.nullable
                and ("not_null", name) not in site.facts
            ):
                self.refuse(R_PROOF, path, name)
            sort: str | None = var.sort
        else:
            sort = self.expression(node, site, path, undefined)
        if sort is not None and sort != slot.sort:
            self.refuse(rule, path, f"{sort} for {slot.sort}")

    # --- digests ----------------------------------------------------------------
    def digested_constants(self, node: Any) -> Iterable[int]:
        """Every integer constant that can become part of the digested value *node*."""
        if not isinstance(node, dict):
            return
        value, args = node.get("const"), node.get("args")
        if isinstance(value, int) and not isinstance(value, bool):
            yield value
        parts: list[Any] = []
        if isinstance(node.get("record"), dict):
            parts = list(node["record"].values())
        elif isinstance(node.get("list"), list):
            parts = node["list"]
        elif isinstance(args, list) and node.get("op") in ("add", "sub"):
            parts = args
        elif isinstance(args, list) and node.get("op") == "ite":
            parts = args[1:]
        for part in parts:
            yield from self.digested_constants(part)

    def leaves(self, node: Any, site: Site) -> Iterable[tuple[str | None, bool]]:
        """(sort, is constant) of every leaf of an already checked value."""
        if isinstance(node, dict) and isinstance(node.get("record"), dict):
            for value in node["record"].values():
                yield from self.leaves(value, site)
        elif isinstance(node, dict) and isinstance(node.get("list"), list):
            for value in node["list"]:
                yield from self.leaves(value, site)
        elif isinstance(node, dict) and set(node) == {"const"}:
            yield None, True
        else:
            quiet = _Checker(self.doc)
            quiet.enums = self.enums
            yield quiet.expression(node, site, "$", R_NAMES), False

    def digest(self, step: dict, site: Site, path: str) -> None:
        node = step["value"]
        here = f"{path}.value"
        if (
            set(node) != {"op", "canonicalization", "encoding", "of"}
            or node["canonicalization"] not in list(CANONICALIZATIONS)
            or node["encoding"] not in list(ENCODINGS)
        ):
            self.refuse(
                R_DIGEST,
                here,
                [node.get("canonicalization"), node.get("encoding")],
            )
            return
        if step["sort"] != "digest":
            self.refuse(R_EXPR, here, f"digest for {step['sort']}")
        self.member(node["of"], site, f"{here}.of", R_NAMES, absent=False)
        refusable = False
        if node["canonicalization"] == "rfc8785":
            for value in self.digested_constants(node["of"]):
                if abs(value) > RFC8785_MAX_INT:
                    self.refuse(R_DIGEST, f"{here}.of", value)
            refusable = any(
                not constant and sort in ("int", "opaque")
                for sort, constant in self.leaves(node["of"], site)
            )
        if refusable != ("undigestible" in step):
            self.refuse(
                R_UNDIGESTIBLE, path, "missing" if refusable else "not refusable"
            )

    # --- calls ------------------------------------------------------------------
    def lookup(self, call: dict, path: str, wanted: str) -> dict | None:
        key = (call["port_ref"], call["operation"])
        operation = self.operations.get(key)
        if operation is None:
            self.refuse(R_CALL, path, "/".join(key))
            return None
        self.called.add(key)
        if operation["class"] != wanted:
            self.refuse(R_BOUNDARY, path, f"{key[1]} is {operation['class']}")
            return None
        return operation

    def arguments(
        self, call: dict, operation: dict, site: Site, path: str, undefined: str
    ) -> None:
        given, declared = call["arguments"], operation["parameters"]
        for name in given:
            if name not in declared:
                self.refuse(R_CALL, f"{path}.arguments", name)
        for name, slot in declared.items():
            if name in given:
                self.fits(
                    given[name],
                    slot,
                    site,
                    f"{path}.arguments.{name}",
                    undefined,
                    R_CALL,
                )
            elif not slot.optional:
                self.refuse(R_CALL, f"{path}.arguments", f"no {name}")

    def covered(self, call: dict, operation: dict, path: str) -> list[tuple[str, Any]]:
        """The declared outcomes the call maps; any difference is refused."""
        given = call["outcome_map"]
        for name in given:
            if name not in operation["outcomes"]:
                self.refuse(R_MAPPED, f"{path}.outcome_map", name)
        for name in operation["outcomes"]:
            if name not in given:
                self.refuse(R_MAPPED, f"{path}.outcome_map", f"no {name}")
        return [(n, given[n]) for n in operation["outcomes"] if n in given]

    def select(self, target: Any, site: Site) -> None:
        """Record that *site* reaches *target*."""
        keys = set(target) if isinstance(target, dict) else set()
        if keys not in ({"outcome"}, {"effect"}):
            self.refuse(R_STEP, site.path, target)
            return
        (kind,) = keys
        name = target[kind]
        declared, sites = (
            (self.outcomes, self.outcome_sites)
            if kind == "outcome"
            else (self.effects, self.effect_sites)
        )
        if not isinstance(name, str) or name not in declared:
            self.refuse(R_NAMES, f"{site.path}.{kind}", name)
            return
        if kind == "effect" and site.kind == "unavailable_read":
            self.refuse(R_CONSISTENT, site.path, name)
            return
        sites.setdefault(name, []).append(site)

    # --- the program --------------------------------------------------------------
    def walk(self, variables: dict[str, Variable]) -> None:
        steps = self.doc["steps"]
        named: set[str] = set()
        reads: set[str] = set()
        facts: Facts = NOTHING
        self.select(
            {"outcome": self.doc["invalid_input"]},
            Site("$.invalid_input", {}, NOTHING, -1, "invalid_input"),
        )

        def site(path: str, step: int, kind: str = "step", extra: Facts = NOTHING):
            return Site(
                path, dict(variables), facts | extra, step, kind, frozenset(reads)
            )

        def bind(name: str, path: str) -> bool:
            if not NAME.fullmatch(name) or name in named or name in RESERVED_STEP_NAMES:
                self.refuse(R_NAMES, path, name)
                return False
            named.add(name)
            return True

        for index, step in enumerate(steps):
            path = f"$.steps[{index}]"
            kinds = [k for k in STEP_KINDS if k in step]
            if len(kinds) != 1:
                self.refuse(R_STEP, path, kinds)
                continue
            (kind,) = kinds
            body, path = step[kind], f"{path}.{kind}"
            here = site(path, index)
            if kind == "derive":
                self.derive(body, here, path)
                if bind(body["name"], f"{path}.name"):
                    variables[body["name"]] = Variable(
                        self.sort(body["sort"], f"{path}.sort")
                    )
            elif kind == "guard":
                sort = self.expression(
                    body["require"], here, f"{path}.require", R_NAMES
                )
                if sort not in (None, "bool"):
                    self.refuse(R_EXPR, f"{path}.require", sort)
                self.guard_reads.append((index, variables_read(body["require"])))
                self.select(
                    body["otherwise"],
                    site(
                        f"{path}.otherwise",
                        index,
                        extra=proven(body["require"], False),
                    ),
                )
                facts |= proven(body["require"], True)
            else:
                bound = bind(body["name"], f"{path}.name")
                operation = self.lookup(body, path, "read")
                if operation is None:
                    continue
                self.arguments(body, operation, here, path, R_NAMES)
                if bound:
                    reads.add(body["name"])
                    self.read_index[body["name"]] = index
                fields = self.read_outcomes(body, operation, path, index, site)
                if bound:
                    for name, slot in fields.items():
                        variables[f"{body['name']}.{name}"] = slot
        self.select(self.doc["finish"], site("$.finish", len(steps)))

    def derive(self, body: dict, site: Site, path: str) -> None:
        value = body["value"]
        if value.get("op") == "digest":
            self.digest(body, site, path)
        elif set(value) in ({"record"}, {"list"}):
            self.refuse(R_VALUE, f"{path}.value", next(iter(value)))
        else:
            sort = self.expression(value, site, f"{path}.value", R_NAMES)
            if sort is not None and (sort != body["sort"] or sort == "opaque"):
                self.refuse(R_EXPR, f"{path}.value", f"{sort} for {body['sort']}")
            if "undigestible" in body:
                self.refuse(R_UNDIGESTIBLE, path, "not a digest")
        if "undigestible" in body:
            self.select(
                body["undigestible"], site._replace(path=f"{path}.undigestible")
            )

    def read_outcomes(
        self, body: dict, operation: dict, path: str, index: int, site: Any
    ) -> dict[str, Variable]:
        continued = []
        for name, target in self.covered(body, operation, path):
            outcome_class = operation["outcomes"][name][0]
            here = f"{path}.outcome_map.{name}"
            if target == "continue":
                if outcome_class != "returned":
                    self.refuse(R_CONTINUE, here, outcome_class)
                continued.append(name)
                continue
            kind = "unavailable_read" if outcome_class == "unavailable" else "step"
            self.select(target, site(here, index, kind))
        if len(continued) != 1:
            self.refuse(R_CONTINUE, f"{path}.outcome_map", continued)
        # A refused map still binds what it names, so one defect is reported once.
        return {
            field: slot
            for name in continued or operation["outcomes"]
            for field, slot in operation["outcomes"][name][1].items()
        }

    # --- effects ------------------------------------------------------------------
    def check_effects(self) -> None:
        boundaries = {e["boundary"] for e in self.doc["effects"]}
        if len(boundaries) > 1:
            self.refuse(R_ONE_BOUNDARY, "$.effects", sorted(boundaries))
        for index, effect in enumerate(self.doc["effects"]):
            path = f"$.effects[{index}]"
            external = effect["boundary"] == "external"
            if [k in effect for k in ("prepared_by", "settled_by")] != [external] * 2:
                self.refuse(R_EXTERNAL, path, effect["id"])
            elif external and effect["settled_by"] == self.doc["operation"]["ref"]:
                self.refuse(R_SETTLED, f"{path}.settled_by", effect["settled_by"])
            operation = self.lookup(effect, path, BOUNDARY_CLASS[effect["boundary"]])
            if operation is None:
                continue
            if (
                self.doc["idempotency"]["mode"] == "operation_identity"
                and operation["identity"] is None
            ):
                self.refuse(R_OPERATION_IDENTITY, path, effect["operation"])
            self.effect_mapping(effect, operation, path)
            for site in self.effect_sites.get(effect["id"], []):
                self.arguments(effect, operation, site, path, R_DEFINED)
                self.effect_writes(effect, operation, site, path)
                for name, target in self.covered(effect, operation, path):
                    if isinstance(target, str) and target in self.outcomes:
                        fields = {
                            f"effect.{f}": slot
                            for f, slot in operation["outcomes"][name][1].items()
                        }
                        self.outcome_sites.setdefault(target, []).append(
                            site._replace(
                                path=f"{path}.outcome_map.{name}",
                                variables={**site.variables, **fields},
                                kind="effect",
                            )
                        )
            if external and "prepared_by" in effect:
                self.prepared(effect, operation, path)

    def effect_mapping(self, effect: dict, operation: dict, path: str) -> None:
        landed: dict[str, list[tuple[str, str]]] = {}
        for name, target in self.covered(effect, operation, path):
            here = f"{path}.outcome_map.{name}"
            outcome = self.outcomes.get(target) if isinstance(target, str) else None
            if outcome is None:
                self.refuse(R_NAMES, here, target)
                continue
            landed.setdefault(operation["outcomes"][name][0], []).append(
                (here, outcome["class"])
            )
        done = {c for k in ("committed", "performed") for _, c in landed.get(k, [])}
        allowed = {
            "committed": {"success", "refusal"},
            "performed": {"success"},
            "already_applied": {"replay"} | done,
            "already_performed": {"replay"} | done,
            "not_committed": {"refusal", "unavailable"},
            "not_performed": {"refusal", "unavailable"},
            "unknown": {"unknown"},
        }
        for source, reached in landed.items():
            for here, target_class in reached:
                if target_class not in allowed.get(source, {target_class}):
                    self.refuse(
                        R_UNKNOWN if source == "unknown" else R_CONSISTENT,
                        here,
                        f"{source} to {target_class}",
                    )
        if len(done) > 1:
            self.refuse(R_CONSISTENT, f"{path}.outcome_map", sorted(done))

    def effect_writes(
        self, effect: dict, operation: dict, site: Site, path: str
    ) -> None:
        given = effect.get("writes", [])
        if [w["record"] for w in given] != list(operation["writes"]):
            self.refuse(R_WRITES, f"{path}.writes", [w["record"] for w in given])
            return
        for index, write in enumerate(given):
            here = f"{path}.writes[{index}].fields"
            declared = operation["writes"][write["record"]]
            for name in write["fields"]:
                if name not in declared:
                    self.refuse(R_WRITES, here, name)
            for name, slot in declared.items():
                if name in write["fields"]:
                    self.fits(
                        write["fields"][name],
                        slot,
                        site,
                        f"{here}.{name}",
                        R_DEFINED,
                        R_WRITES,
                    )
                elif not slot.optional:
                    self.refuse(R_WRITES, here, f"no {name}")

    def prepared(self, effect: dict, operation: dict, path: str) -> None:
        name = effect["prepared_by"]
        start = self.read_index.get(name)
        for site in self.effect_sites.get(effect["id"], []):
            between = any(
                start is not None
                and start < at < site.step
                and any(v.startswith(f"{name}.") for v in read)
                for at, read in self.guard_reads
            )
            if not between:
                self.refuse(R_PREPARED, f"{path}.prepared_by", name)
        argument = effect["arguments"].get(operation["identity"])
        if argument is not None and not (
            isinstance(argument, dict)
            and set(argument) == {"var"}
            and str(argument["var"]).startswith(f"{name}.")
        ):
            self.refuse(
                R_PREPARED_IDENTITY, f"{path}.arguments.{operation['identity']}", name
            )

    # --- outcomes -------------------------------------------------------------------
    def check_outcomes(self) -> None:
        for index, outcome in enumerate(self.doc["outcomes"]):
            path = f"$.outcomes[{index}]"
            kind, result = outcome["class"], outcome["result"]
            if (kind in REASONED) != ("reason_code" in outcome):
                self.refuse(R_REASON, path, outcome["id"])
            if (
                outcome["contract"] == "problem"
                and "problem_contract_ref" not in self.doc["operation"]
            ):
                self.refuse(R_CONSISTENT, f"{path}.contract", "problem")
            for site in self.outcome_sites.get(outcome["id"], []):
                self.selected(outcome, site)
                self.result(result, kind, site, f"{path}.result")

    def selected(self, outcome: dict, site: Site) -> None:
        kind = outcome["class"]
        if site.kind == "invalid_input" and kind != "refusal":
            self.refuse(R_CONSISTENT, site.path, kind)
        if site.kind == "unavailable_read" and kind not in ("unavailable", "refusal"):
            self.refuse(R_CONSISTENT, site.path, kind)
        if site.kind == "step" and kind == "unknown" and not site.reads:
            self.refuse(R_UNKNOWN, site.path, outcome["id"])

    def result(self, node: dict, kind: str, site: Site, path: str) -> None:
        if kind == "unknown":
            site = site._replace(
                variables={
                    k: v
                    for k, v in site.variables.items()
                    if not k.startswith("effect.")
                }
            )
        bare = set(node) == {"var"}
        opaque = (
            bare
            and isinstance(node["var"], str)
            and node["var"] in site.variables
            and site.variables[node["var"]].sort == "opaque"
        )
        if set(node) in ({"record"}, {"list"}):
            self.constructed(node, site, path, R_DEFINED)
        else:
            before = len(self.out)
            self.expression(node, site, path, R_DEFINED)
            if len(self.out) > before:
                return
        if opaque != (kind == "replay"):
            self.refuse(R_REPLAY, path, kind)

    # --- the whole document ----------------------------------------------------------
    def usage(self) -> None:
        for port_ref, operation in self.operations:
            if (port_ref, operation) not in self.called:
                self.refuse(R_USED, "$.ports", f"{port_ref}/{operation}")
        for name in self.effects:
            if name not in self.effect_sites:
                self.refuse(R_USED, "$.effects", name)
        for name in self.outcomes:
            if name not in self.outcome_sites:
                self.refuse(R_USED, "$.outcomes", name)

    def idempotency(self) -> None:
        mode = self.doc["idempotency"]["mode"]
        action = self.doc["operation"]["kind"] == "interface_action"
        if (mode == "none") != (not self.doc["effects"]) or (
            mode == "gate_runtime" and not action
        ):
            self.refuse(R_IDEMPOTENCY, "$.idempotency.mode", mode)

    def run(self) -> list[Problem]:
        variables = self.declarations()
        self.walk(variables)
        self.check_effects()
        self.check_outcomes()
        # Unused declarations of a document already refused elsewhere are a consequence.
        if not self.out:
            self.usage()
        self.idempotency()
        return self.out


def _without_blank_text(document: Any) -> Any:
    """*document* for the structural pass: that interpreter refuses text that is only
    white space, which an enum value and a segment of an input path may be."""
    if not isinstance(document, dict):
        return document
    view = dict(document)
    for block, field in (("enums", "values"), ("inputs", "path")):
        if isinstance(items := document.get(block), list):
            view[block] = [
                {**item, field: ["x" if _is_blank(t) else t for t in item[field]]}
                if isinstance(item, dict) and isinstance(item.get(field), list)
                else item
                for item in items
            ]
    return view


def _is_blank(value: Any) -> bool:
    return isinstance(value, str) and value != "" and not value.strip()


def problems(
    document: Any, schema: Mapping[str, Any], *, generable: bool = False
) -> list[Problem]:
    """Every problem of *document*; empty when the document is valid.

    With *generable* it also answers whether the document's own content may support
    a generable disposition (status and unresolved).
    """
    found = _limits(document) or _lone_surrogates(document)
    if found:
        return found
    descriptor = {k: schema[k] for k in ("type", "required", "properties")}
    shape = schema_violations(_without_blank_text(document), descriptor)
    if shape:
        path, _, value = shape[0].partition(": ")
        return [Problem(STRUCTURAL, path, value)]
    _closed(document, descriptor, "$", found)
    if found:
        return found
    found = _Checker(document).run()
    if generable:
        if document["contract"]["status"] != "authoritative":
            found.append(
                Problem(
                    R_GENERABLE, "$.contract.status", document["contract"]["status"]
                )
            )
        if document["unresolved"]:
            found.append(
                Problem(R_GENERABLE, "$.unresolved", str(len(document["unresolved"])))
            )
    return found


def check_text(
    text: str, schema: Mapping[str, Any], *, generable: bool = False
) -> list[Problem]:
    """``problems`` for document text, repeated keys included."""
    document, found = read_document(text)
    return found or problems(document, schema, generable=generable)


def check_bytes(
    raw: bytes, schema: Mapping[str, Any], *, generable: bool = False
) -> list[Problem]:
    """``check_text`` for the bytes of a file, its encoding included."""
    document, found = read_bytes(raw)
    return found or problems(document, schema, generable=generable)


def load_schema(path: Path = SCHEMA_PATH) -> dict[str, Any]:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


# --- the candidate pack: specimens, their examples and the falsifying cases ----------
DIGEST_TEXT = re.compile(r"(?:sha256:)?[0-9a-f]{64}")
EXPECTED_FIELDS = {"outcome", "outcome_class", "reason_code", "contract", "value"}


def of_sort(
    value: Any,
    sort: str,
    enums: Mapping[str, list[str]],
    limits: tuple[int, int] = REQUEST_LIMITS,
) -> bool:
    """Whether a JSON value is of *sort* (schema sorts); null is of none. *limits* are
    those of the place an opaque value is read from."""
    if sort == "bool":
        return isinstance(value, bool)
    if sort == "int":
        return (
            isinstance(value, int)
            and not isinstance(value, bool)
            and abs(value) <= MAX_INT
        )
    if sort == "opaque":
        return value is not None and _is_json(value, limits)
    if not isinstance(value, str) or SURROGATE.search(value):
        return False
    if sort == "digest":
        return DIGEST_TEXT.fullmatch(value) is not None
    return sort == "string" or value in enums[sort]


def _is_json(value: Any, limits: tuple[int, int]) -> bool:
    """Whether *value* is an opaque value or null within *limits*. They also end the walk
    of a container that holds itself."""
    max_depth, max_values = limits
    count, stack = 0, [(value, 0)]
    while stack:
        item, inside = stack.pop()
        count += 1
        if count > max_values:
            return False
        if isinstance(item, dict | list):
            if inside >= max_depth:
                return False
            if isinstance(item, dict):
                if not all(of_sort(k, "string", {}) for k in item):
                    return False
                item = list(item.values())
            stack.extend((child, inside + 1) for child in item)
        elif isinstance(item, float):
            if not math.isfinite(item):
                return False
        elif not (
            item is None
            or isinstance(item, bool)
            or of_sort(item, "int", {})
            or of_sort(item, "string", {})
        ):
            return False
    return True


def _filled(
    values: Any, slots: list[dict], enums: Mapping[str, list[str]], *, closed: bool
) -> bool:
    """Whether a mapping of names to values satisfies the declared *slots*."""
    if not isinstance(values, dict):
        return False
    if closed and set(values) - {s["name"] for s in slots}:
        return False
    for slot in slots:
        if slot["name"] not in values:
            if not slot["optional"]:
                return False
        elif values[slot["name"]] is None:
            if not slot["nullable"]:
                return False
        elif not of_sort(values[slot["name"]], slot["sort"], enums, ANSWER_LIMITS):
            return False
    return True


def answered(call: Mapping[str, Any], operation: dict, enums: Mapping) -> bool:
    """Whether a scripted answer is one the operation declares (schema unanswered)."""
    answer = call.get("answer")
    if "raises" in call or not isinstance(answer, dict):
        return False
    declared = {o["outcome"]: o["fields"] for o in operation["outcomes"]}
    return answer.get("outcome") in declared and _filled(
        answer.get("fields"), declared[answer["outcome"]], enums, closed=False
    )


def example_problems(document: dict, pack: dict) -> list[str]:
    """Whether hand-written examples fit *document*. Computes no expected result."""
    out: list[str] = []
    enums = {e["id"]: e["values"] for e in document["enums"]}
    operations = {
        (p["port_ref"], o["operation"]): o
        for p in document["ports"]
        for o in p["operations"]
    }
    outcomes = {o["id"]: o for o in document["outcomes"]}
    effects = {e["id"]: e for e in document["effects"]}
    for entry in pack["digests"]:
        for part in (entry, entry.get("if_canonicalizations_are_swapped")):
            if part and (
                hashlib.sha256(part["canonical_text"].encode("utf-8")).hexdigest()
                != part["sha256"]
            ):
                out.append(f"digest {entry['name']}: not the sha256 of its text")
    ids = [e["id"] for e in pack["examples"]]
    if len(ids) != len(set(ids)):
        out.append("example ids repeat")
    for example in pack["examples"]:
        at = f"example {example['id']}"
        expect = example["expect"]
        outcome = outcomes.get(expect.get("outcome"))
        if set(expect) != EXPECTED_FIELDS or outcome is None:
            out.append(f"{at}: expect names no outcome or lacks a field")
            continue
        stated = (expect["outcome_class"], expect["reason_code"], expect["contract"])
        if stated != (
            outcome["class"],
            outcome.get("reason_code"),
            outcome["contract"],
        ):
            out.append(f"{at}: class, reason code or contract differ from the document")
        written = example.get("value_json")
        if written is not None and json.loads(written) != expect["value"]:
            out.append(f"{at}: value_json is not the expected value")
        unanswered = False
        for index, call in enumerate(example["calls"]):
            operation = operations.get((call["port_ref"], call["operation"]))
            if operation is None:
                out.append(f"{at}: call {index} is undeclared")
                continue
            if not _filled(
                call["arguments"], operation["parameters"], enums, closed=True
            ):
                out.append(f"{at}: call {index} arguments do not fit")
            declared = operation.get("writes", [])
            writes = call.get("writes", [])
            if [w["record"] for w in writes] != [w["record"] for w in declared] or any(
                not _filled(w["fields"], d["fields"], enums, closed=True)
                for w, d in zip(writes, declared, strict=False)
            ):
                out.append(f"{at}: call {index} writes do not fit")
            unanswered = not answered(call, operation, enums)
            if unanswered and index + 1 != len(example["calls"]):
                out.append(f"{at}: a call follows an unanswered one")
        effect = effects.get(example.get("unanswered_effect"))
        if "unanswered_effect" in example:
            last = example["calls"][-1] if example["calls"] else {}
            if (
                effect is None
                or not unanswered
                or (last.get("port_ref"), last.get("operation"))
                != (effect["port_ref"], effect["operation"])
                or outcome["class"] != "unknown"
            ):
                out.append(f"{at}: shows no unanswered call of its effect")
    shown = {e["expect"].get("outcome") for e in pack["examples"]}
    out.extend(f"outcome {o} has no example" for o in outcomes if o not in shown)
    unanswered_shown = {e.get("unanswered_effect") for e in pack["examples"]}
    out.extend(
        f"effect {e} has no unanswered example"
        for e in effects
        if e not in unanswered_shown
    )
    return out


def case_failure(rule: str, found: list[Problem]) -> str:
    """Empty when *found* names exactly *rule*; an accepted document is a failure."""
    got = sorted({p.rule for p in found})
    return "" if got == [rule] else f"got {got or 'no problem'}"


FUZZ_SEED = 57
FUZZ_EDITS = 4000
FUZZ_TEXTS = 400
# Text that a reader of YAML can stumble over.
FUZZ_SNIPPETS = (
    '!!bool "maybe" ',
    '!!int "" ',
    "!!timestamp x ",
    "! ",
    "0001-01-01 00:00:00+23:00",
    "2030-13-45",
    "1e3",
    "<<: ",
    "&a ",
    "*a",
    "\t",
    "?",
    "\x00",
    "\u2028",
    '"\\ud800"',
    '"',
    "'",
    "{",
    "]",
    ": ",
    "\n",
    "%TAG ! x\n---\n",
    "",
)
# Values of every kind a YAML document can hold where another kind is expected.
FUZZ_VALUES: tuple[Any, ...] = (
    None,
    True,
    0,
    2**64,
    1.5,
    math.nan,
    "",
    "x",
    "continue",
    "\ud800",
    b"x",
    datetime.date(2030, 1, 1),
    {1},
    [],
    {},
    [1],
    {1: 2},
    {"\ud800": 1},
    {None: []},
    {"op": ["eq"], "args": []},
    {"op": {}, "var": {}},
    {"op": "eq", "args": {"a": 1}},
    {"op": "digest", "canonicalization": [], "encoding": {}, "of": 1},
    {"var": ["x"]},
    {"sym": [], "sort": {}},
    {"const": []},
    {"record": 1},
    {"list": {}},
    {"outcome": []},
    {"effect": {}},
)


def _places(node: Any) -> Iterable[tuple[Any, Any]]:
    """Every (container, key or index) of a document."""
    keys = node if isinstance(node, dict) else range(len(node))
    for key in keys:
        yield node, key
        if isinstance(node[key], dict | list):
            yield from _places(node[key])


def _sound(document: Any, found: list[Problem], schema: Mapping[str, Any]) -> str:
    """Empty when every problem is text and an accepted document has a digest; it raises
    what the check or the digest raises."""
    found = found or problems(document, schema, generable=True)
    if not all(isinstance(part, str) for p in found for part in p):
        return "a problem holds no text"
    if all(p.rule == R_GENERABLE for p in found):  # the document itself is valid
        document_digest(document)
    return ""


def fuzz(documents: list[dict], schema: Mapping[str, Any]) -> list[str]:
    """Single random edits, the same ones on every run; returns those that are unsound."""
    chance = random.Random(FUZZ_SEED)
    raised: list[str] = []
    for number in range(FUZZ_EDITS):
        document = copy.deepcopy(chance.choice(documents))
        node, key = chance.choice(list(_places(document)))
        kind = chance.choice(("set", "set", "set", "delete", "repeat"))
        value = copy.deepcopy(chance.choice(FUZZ_VALUES))
        if kind == "delete":
            del node[key]
        elif kind == "set":
            node[key] = value
        elif isinstance(node, list):
            node.insert(key, copy.deepcopy(node[key]))
        else:
            node[chance.choice(("extra", 7))] = value
        try:
            if wrong := _sound(document, [], schema):
                raised.append(f"edit {number}: {wrong}")
        except Exception as exc:  # noqa: BLE001 - any exception is the defect
            raised.append(f"edit {number} ({kind} {key!r}): {exc!r}")
    return raised


def fuzz_text(text: str, schema: Mapping[str, Any]) -> list[str]:
    """Single random edits of document text, the same on every run; the unsound ones."""
    chance = random.Random(FUZZ_SEED)
    raised: list[str] = []
    scalars = [
        (event.start_mark.index, event.end_mark.index)
        for event in yaml.parse(text, Loader=Reader)
        if isinstance(event, yaml.ScalarEvent)
    ]
    for number in range(FUZZ_TEXTS):
        snippet = chance.choice(FUZZ_SNIPPETS)
        if number % 2:  # in place of one scalar, or anywhere
            at, end = chance.choice(scalars)
        else:
            at = chance.randrange(len(text))
            end = at + chance.choice((0, 0, 1, 8))
        edited = text[:at] + snippet + text[end:]
        try:
            if wrong := _sound(*read_document(edited), schema):
                raised.append(f"text edit {number}: {wrong}")
        except Exception as exc:  # noqa: BLE001 - any exception is the defect
            raised.append(f"text edit {number} ({snippet!r} at {at}): {exc!r}")
    return raised


def run_pack(
    pack: Path = PACK_PATH, schema_path: Path = SCHEMA_PATH
) -> tuple[list[str], list[str]]:
    """(passed, failed) over every specimen, its examples and every falsifying case."""
    schema = load_schema(schema_path)
    passed: list[str] = []
    failed: list[str] = []

    def record(label: str, wrong: Any) -> None:
        (failed if wrong else passed).append(
            f"{label}" + (f": {wrong}" if wrong else "")
        )

    rules = {v for k, v in globals().items() if k.startswith("R_")}
    record("rule parity with the schema", sorted(rules ^ set(schema["semantic_rules"])))
    specimens = pack / "specimens"
    index = yaml.safe_load((specimens / "index.yaml").read_text(encoding="utf-8"))
    for entry in index["specimens"]:
        raw = (specimens / entry["document"]).read_bytes()
        document, found = read_bytes(raw)
        found = found or problems(document, schema, generable=True)
        record(f"specimen {entry['document']}", [tuple(p) for p in found])
        if found:
            continue
        digests = (document_digest(document), file_digest(raw))
        record(
            f"digests of {entry['document']}",
            digests
            if digests != (entry["semantic_digest"], entry["file_digest"])
            else (),
        )
        text = (specimens / entry["examples"]).read_text(encoding="utf-8")
        examples, found = read_document(text)
        record(
            f"examples {entry['examples']}",
            found or example_problems(document, examples),
        )
    listed = {e[k] for e in index["specimens"] for k in ("document", "examples")}
    present = {p.name for p in specimens.glob("*.yaml")} - {"index.yaml"}
    record("every specimen file is listed", sorted(listed ^ present))
    falsifying = pack / "falsifying"
    bases = {p.name for p in falsifying.glob("base.*.yaml")}
    for name in sorted(bases):
        text = (falsifying / name).read_text(encoding="utf-8")
        found = check_text(text, schema, generable=True)
        record(f"base {name}", [tuple(p) for p in found])
    covered: set[str] = set()
    ids: list[str] = []
    for case, text in materialized(falsifying):
        found = check_bytes(
            encoded(case, text), schema, generable=case.get("generable", False)
        )
        record(
            f"case {case['id']} refused by {case['rule']}",
            case_failure(case["rule"], found),
        )
        covered.add(case["rule"])
        ids.append(case["id"])
    accepted = list(materialized(pack / "accepted"))
    for case, text in accepted:
        found = check_bytes(encoded(case, text), schema, generable=True)
        record(f"case {case['id']} accepted", [tuple(p) for p in found])
        ids.append(case["id"])
    record("an accepted case exists", () if accepted else "none")
    record("case ids are unique", len(ids) - len(set(ids)))
    documents = [
        read_document(path.read_text(encoding="utf-8"))[0]
        for path in [
            *sorted(falsifying.glob("base.*.yaml")),
            *(specimens / e["document"] for e in index["specimens"]),
        ]
    ]
    record(f"fuzz: {FUZZ_EDITS} single edits are sound", fuzz(documents, schema))
    text = (falsifying / "base.pure.yaml").read_text(encoding="utf-8")
    record(f"fuzz: {FUZZ_TEXTS} text edits are sound", fuzz_text(text, schema))
    record("every rule has a falsifying case", sorted(rules - covered))
    return passed, failed


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="command", required=True)
    check = sub.add_parser("check")
    check.add_argument("document", type=Path)
    check.add_argument("--generable", action="store_true")
    digest = sub.add_parser("digest")
    digest.add_argument("document", type=Path)
    suite = sub.add_parser("suite")
    suite.add_argument("--pack", type=Path, default=PACK_PATH)
    args = parser.parse_args(argv)
    if args.command == "suite":
        passed, failed = run_pack(args.pack)
        for line in passed:
            print("PASS", line)
        for line in failed:
            print("FAIL", line)
        print(f"{len(passed)} passed, {len(failed)} failed")
        return 1 if failed else 0
    document, found = read_bytes(args.document.read_bytes())
    if args.command == "digest" and not found:
        print(document_digest(document))
        return 0
    found = found or problems(
        document, load_schema(), generable=getattr(args, "generable", False)
    )
    for problem in found:
        print("\t".join(problem))
    return 1 if found else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
