"""One reading of a YAML document: what only its text shows is decided on the text.

A parsed document no longer shows that a key stood twice, that a plain ``no`` is text to one YAML
version and false to another, or that a tag chose the value. A document that depends on such a choice
is refused here, before anything is built from it. The rules are those a behavior contract states for
its text; ``read`` never raises on any bytes.
"""

from __future__ import annotations

import math
import re
from typing import Any, NamedTuple

import yaml

UNREADABLE = "unreadable"
TOO_DEEP = "too_deep"
TWO_READINGS = "two_readings"

# Line breaks to YAML 1.1 alone: next line, line separator, paragraph separator.
_YAML_1_1_BREAKS = re.compile("[\u0085\u2028\u2029]")


class TextProblem(NamedTuple):
    kind: str
    where: str
    what: str


class _RepeatedKey(ValueError):
    """One mapping states one key twice."""


class _Reader(yaml.SafeLoader):
    """The pure Python SafeLoader, refusing a mapping that states one key twice."""


def _unique_mapping(loader: _Reader, node: yaml.MappingNode) -> dict:
    out: dict = {}
    for key_node, value_node in node.value:
        key = loader.construct_object(key_node, deep=True)
        if key in out:
            line = key_node.start_mark.line + 1
            raise _RepeatedKey(f"line {line}", f"key {key!r} is stated twice")
        out[key] = loader.construct_object(value_node, deep=True)
    return out


_Reader.add_constructor(yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping)

# The YAML 1.2 core schema (section 10.3.2); a plain scalar none of these match is text.
_CORE_SCALARS: tuple[tuple[re.Pattern[str], Any], ...] = (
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
    for pattern, value in _CORE_SCALARS:
        if pattern.fullmatch(text):
            return value(text)
    return text


def _one_reading(text: str) -> bool:
    """Whether YAML 1.1 (PyYAML) and the YAML 1.2 core schema give plain ``text`` one value."""
    reader = yaml.SafeLoader("")
    tag = reader.resolve(yaml.ScalarNode, text, (True, False))
    try:
        value = reader.construct_object(yaml.ScalarNode(tag, text))
        # repr tells 1 from 1.0 and True, and calls nan equal to nan.
        return repr(value) == repr(_core_value(text))
    except Exception:  # noqa: BLE001 - a scalar PyYAML cannot build has no common value
        return False


def _text_problem(text: str, max_depth: int) -> TextProblem | None:
    found = _YAML_1_1_BREAKS.search(text)
    if found:  # such a character can also make the text unparsable
        line = text.count("\n", 0, found.start()) + 1
        return TextProblem(TWO_READINGS, f"line {line}", f"raw U+{ord(found[0]):04X}")
    depth = 0
    judged: dict[str, bool] = {}
    for event in yaml.parse(text, Loader=_Reader):
        where = f"line {event.start_mark.line + 1}"
        if isinstance(event, yaml.CollectionStartEvent):
            depth += 1
            if depth > max_depth:
                return TextProblem(TOO_DEEP, where, f"deeper than {max_depth} levels")
        elif isinstance(event, yaml.CollectionEndEvent):
            depth -= 1
        if getattr(event, "tag", None) is not None:
            return TextProblem(TWO_READINGS, where, f"explicit tag {event.tag}")
        if isinstance(event, yaml.ScalarEvent) and event.implicit[0]:
            if event.value not in judged:
                judged[event.value] = _one_reading(event.value)
            if not judged[event.value]:
                shown = event.value[:40]
                return TextProblem(TWO_READINGS, where, f"plain scalar {shown!r}")
    return None


def read(raw: bytes, *, max_depth: int) -> tuple[Any, TextProblem | None]:
    """The document of ``raw``, or the first thing that keeps the text from having one reading.

    Aliases stay shared, so reading costs what the text costs. The caller bounds the document, an
    alias counted at each use, before it walks or digests it.
    """
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        return None, TextProblem(UNREADABLE, "$", "not UTF-8")
    if text.startswith("\ufeff"):
        return None, TextProblem(UNREADABLE, "$", "byte order mark")
    try:
        problem = _text_problem(text, max_depth)
        if problem:
            return None, problem
        return yaml.load(text, Loader=_Reader), None  # a SafeLoader subclass
    except _RepeatedKey as exc:
        return None, TextProblem(TWO_READINGS, *exc.args)
    except Exception as exc:  # noqa: BLE001 - a text the reader refuses is no document
        return None, TextProblem(UNREADABLE, "$", type(exc).__name__)
