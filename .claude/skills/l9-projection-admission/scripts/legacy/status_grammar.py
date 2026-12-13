"""The decision-prose grammar (legacy; FND-L7 W4, delta §5).

Moved verbatim from check_admission_closure.py: release-README status lines and ADR
"Accepted for vX" status lines. Successor acceptance reads no prose: it is the
AdmissionDecisionPacket (admission_runtime.py). This grammar decides nothing above the cutover.
"""

from __future__ import annotations

import re
from typing import Any

from admission_errors import InputError

# A release README's status line. Both labels are in use on main:
#   "Status: **ADMITTED ADDITIVE SUCCESSOR** (ADR-025, 2026-11-08)."
#   "Release status: **admitted additive successor** (ADR-042, 2026-11-21). ..."
# and every candidate form ("**ADDITIVE SUCCESSOR CANDIDATE**", "**CORRECTIVE SUCCESSOR
# CANDIDATE**", "**REPLACEMENT CANDIDATE / RELEASE-READY**", ...) names "candidate".
STATUS_LINE = re.compile(r"^(?:release )?status:", re.IGNORECASE)
STATUS_LABEL = re.compile(
    r"^(?:release )?status:\s*\*\*(?P<label>[^*\n]+)\*\*", re.IGNORECASE
)
# The whole bold label, in any case: "admitted" alone, or "admitted <kind> successor" for a
# kind a candidate label names. Any other suffix ("admitted but revoked") is not recognised
# and fails closed, rather than reading as admitted.
ADMITTED_LABEL = re.compile(
    r"^admitted(?: (?:additive|corrective|registry-only|replacement) successor)?$",
    re.IGNORECASE,
)
# A bold label that opens with the word "admitted" claims admission; if it is not an
# ADMITTED_LABEL form it is contradicted or unknown, and fails closed.
ADMITTED_PREFIX = re.compile(r"^admitted\b", re.IGNORECASE)
# Words that make a release status line a recognised not-admitted form.
NOT_ADMITTED = re.compile(
    r"\bcandidate\b|\bnot (?:yet )?admitted\b|\bunadmitted\b|does not admit"
    r"|\bnot accepted\b|\bpending\b|\bawaiting\b|\bwithdrawn\b|\bsuperseded\b"
    r"|\bdraft\b",
    re.IGNORECASE,
)
# Words that turn an "Accepted for vX" status line into something other than acceptance.
NOT_ACCEPTED = re.compile(
    r"\bcandidate\b|does not admit|not admitted|not accepted|pending|withdrawn|superseded",
    re.IGNORECASE,
)
# Quoted words are the owner's, reported verbatim ("The GT candidate IS to be admitted"),
# and code spans are names; neither is the record's own disclaimer of acceptance.
QUOTED = re.compile(r'"[^"\n]*"|\u201c[^\u201d\n]*\u201d|`[^`\n]*`')


def classify_status_line(line: str, where: str = "status line") -> str:
    """ADMITTED, CANDIDATE or NOT_ADMITTED for a recognised form; InputError otherwise.

    Fails closed: a line that is neither a recognised admitted form nor a recognised
    not-admitted form, or an admitted label contradicted on the same line, is UNRESOLVED.
    A caller choosing an admitted base must never skip such a release and fall back to an
    older one, so this raises rather than returning a value a caller could pass over.
    """
    label = STATUS_LABEL.match(line)
    unquoted = QUOTED.sub("", line)
    marked = NOT_ADMITTED.search(unquoted)
    if label and ADMITTED_LABEL.match(label.group("label").strip()):
        if marked:
            raise InputError(
                f"UNRESOLVED release status: {where} labels the release admitted but "
                f"also says {marked.group(0)!r}: {line.strip()!r}"
            )
        return "ADMITTED"
    if label and ADMITTED_PREFIX.match(label.group("label").strip()):
        # A label that opens "admitted" but is not a recognised admitted form
        # ("admitted but withdrawn"): never read as NOT_ADMITTED, which would let a caller
        # skip the release and fall back to an older admitted base.
        raise InputError(
            f"UNRESOLVED release status: {where} opens its label with 'admitted' but is "
            f"not a recognised admitted form: {line.strip()!r}"
        )
    if marked:
        return (
            "CANDIDATE"
            if re.search(r"\bcandidate\b", unquoted, re.IGNORECASE)
            else "NOT_ADMITTED"
        )
    raise InputError(
        f"UNRESOLVED release status: {where} is neither a recognised admitted form nor a "
        f"recognised candidate or not-admitted form: {line.strip()!r}"
    )


def accepted_adr(tree: Any, version: str) -> str | None:
    """The ADR whose status accepts exactly this version, not a candidate of it."""
    pattern = re.compile(
        r"^\*\*Status:\*\*\s*Accepted for (?:semantic-foundation )?"
        + re.escape(version)
        + r"(?![\w-]|\.\w)(?!\s+candidate)"
    )
    for name in tree.listdir("docs/adr"):
        if not name.startswith("ADR-"):
            continue
        data = tree.read(f"docs/adr/{name}")
        if data is None:
            raise InputError(f"docs/adr/{name} listed but unreadable")
        for line in data.decode("utf-8", "replace").splitlines()[:8]:
            if pattern.match(line) and not NOT_ACCEPTED.search(QUOTED.sub("", line)):
                return name
    return None
