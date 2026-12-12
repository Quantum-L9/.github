"""The hand-written l9.selector/v1 mirror (legacy; FND-L7 W4, delta §5).

Moved verbatim from check_admission_closure.py. The compiler's selector semantics
(l9_semantic_compiler engine/selectors.py, reference_closure in passes/projection.py) are the
successor path; this mirror stays only for the closure gate's existing checks and history.
"""

from __future__ import annotations

import copy
import re
from typing import Any

from admission_errors import SelectorError

# --------------------------------------------------------------------------- selectors
#
# The l9.selector/v1 grammar (semantics/selector_model.yaml), with the compiler's semantics
# (l9_semantic_compiler/engine/selectors.py): every selector is required, a filter that
# matches nothing or a [*] over a non-empty list that reaches nothing is unresolved.

_FILTER = re.compile(
    r"^\$\.(?P<collection>[A-Za-z0-9_-]+)\[\?\(@\.(?P<field>[A-Za-z0-9_-]+)\s*"
    r'(?P<op>==|contains)\s*"(?P<value>[^"]*)"\)\]$'
)
# l9.selector/v2 (semantics/selector_model_v2.yaml) admits exactly one reference triple,
# contracts.source_invariants -> invariants.id, one hop, as this exact opt-in string. It is
# resolved in Registration._reference_closure because it reads a second source; anywhere
# else (including select_payload) it stays outside the grammar and fails closed.
REFERENCE_CLOSURE_SELECTOR = (
    "$.invariants[?(@.id in $sources.contracts[*].source_invariants)]"
)
REFERENCE_CLOSURE_MODEL = "semantics/selector_model_v2.yaml"
_SEGMENT = re.compile(r"^(?P<key>[A-Za-z0-9_-]+)(?P<all>\[\*\])?$")


def parse_selector(selector: Any) -> list[tuple[str, ...]]:
    if not isinstance(selector, str):
        raise SelectorError("selector is not a string")
    if selector == "$":
        return []
    match = _FILTER.match(selector)
    if match:
        return [
            ("field", match["collection"]),
            ("filter", match["field"], match["op"], match["value"]),
        ]
    if not selector.startswith("$."):
        raise SelectorError("selector is outside the l9.selector/v1 grammar")
    steps: list[tuple[str, ...]] = []
    for token in selector[2:].split("."):
        seg = _SEGMENT.match(token)
        if not seg:
            raise SelectorError("selector is outside the l9.selector/v1 grammar")
        steps.append(("field", seg["key"]))
        if seg["all"]:
            steps.append(("all",))
    return steps


def _matches(item: dict[str, Any], field: str, op: str, expected: str) -> bool:
    actual = item.get(field)
    if op == "==":
        return actual == expected
    return expected in actual if isinstance(actual, (list, str)) else False


def resolve_selector(document: Any, steps: list[tuple[str, ...]]) -> bool:
    """True when the selector selects something; raises SelectorError on a type mismatch."""
    if not steps:
        return True
    step, rest = steps[0], steps[1:]
    if step[0] == "field":
        if not isinstance(document, dict) or step[1] not in document:
            return False
        return resolve_selector(document[step[1]], rest)
    if not isinstance(document, list):
        raise SelectorError("selector expects a list")
    if step[0] == "all":
        reached = [resolve_selector(item, rest) for item in document]
        return not document or any(reached)
    _, field, op, expected = step
    return any(
        isinstance(item, dict) and _matches(item, field, op, expected)
        for item in document
    )


_WHOLE = True


def _mask(value: Any, steps: list[tuple[str, ...]]) -> Any:
    """The compiler's selection mask: _WHOLE, a {member: mask} dict, or None when absent."""
    if not steps:
        return _WHOLE
    step, rest = steps[0], steps[1:]
    if step[0] == "field":
        if not isinstance(value, dict) or step[1] not in value:
            return None
        child = _mask(value[step[1]], rest)
        return None if child is None else {step[1]: child}
    if not isinstance(value, list):
        raise SelectorError("selector expects a list")
    members: dict[Any, Any] = {}
    if step[0] == "all":
        for index, item in enumerate(value):
            child = _mask(item, rest)
            if child is not None:
                members[index] = child
        return None if value and not members else members
    _, field, op, expected = step
    for index, item in enumerate(value):
        if isinstance(item, dict) and _matches(item, field, op, expected):
            members[index] = _WHOLE
    return members or None


def _merge_mask(existing: Any, new: Any) -> Any:
    if existing is _WHOLE or new is _WHOLE:
        return _WHOLE
    if existing is None:
        return new
    for key, value in new.items():
        existing[key] = _merge_mask(existing.get(key), value)
    return existing


def _apply(value: Any, mask: Any) -> Any:
    if mask is _WHOLE:
        return copy.deepcopy(value)
    if isinstance(value, dict):
        return {key: _apply(value[key], sub) for key, sub in mask.items()}
    return [_apply(value[index], mask[index]) for index in sorted(mask)]


def select_payload(document: Any, selectors: list[str]) -> Any:
    """The exact record-preserving payload the selectors select from `document`.

    An independent re-implementation of the compiler's `select_records`: the union of every
    selected path, each collection item one record carrying exactly its selected fields, in
    source order. Raises SelectorError when a selector is unresolved.
    """
    mask: Any = None
    for selector in selectors:
        selected = _mask(document, parse_selector(selector))
        if selected is None:
            raise SelectorError(f"missing required selector result: {selector}")
        mask = _merge_mask(mask, selected)
    if mask is None:
        raise SelectorError("selection requires a non-empty selector list")
    return _apply(document, mask)
