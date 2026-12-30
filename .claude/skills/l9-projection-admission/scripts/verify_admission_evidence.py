"""Admission evidence and producer evidence for Quantum-L9/.github semantics.

Two independent verifications, both read-only and fail-closed:

1. Admission evidence (`release_admission`, `decision_scope`). An admitted status line and an
   ADR that says `Accepted` only nominate a release. Admission is established when, at the
   commit that first flipped the release to ADMITTED:
     - the release record is unedited since, and its full SC-008 inventory verifies there;
     - an ADR accepting exactly that version already existed, is listed in the ADR index,
       is hashed by the release at its bytes, and is unedited since on main;
     - the ADR's subject table binds the approved `semantics/` tree, and that tree is the
       admission commit's `semantics/` tree, or else the tree of the newest candidate commit
       the ADR names that carries it and precedes the admission commit; then the release
       inventory is verified against that candidate's `semantics/`, every later `semantics/`
       change is hashed by an unadmitted successor release, and nothing the subject covers
       changed; it names the release and the target class (canonical global semantics); it
       carries a decision reference;
     - every identity that release introduced (absent or different at the prior admitted
       release) and that the subject contains is named in the ADR.
   Parsing a record cannot prove that its author held authority. The evidence binds the
   decision record to the exact subject; the decision itself stays the owner's.

2. Producer evidence (`verify_outputs`, `compare_runs`). The compiler's own `result: pass`
   is not taken on trust: every emitted projection, composition and receipt is re-read from
   its bytes and checked for digests, provenance, exact source coverage, exact id-record
   selection, payload schema (the compiler's native interpreter plus strict Boolean typing)
   and receipt binding; negative controls prove the checks reject corrupted artifacts; two
   runs must be byte-identical.

Usage (admission evidence for one subject):
  python3 verify_admission_evidence.py --checkout REPO --subject SUBJECT.json
      --release vX.Y.Z [--main-ref origin/main]

Exit codes: 0 established, 1 not established, 2 UNRESOLVED.
"""

from __future__ import annotations

import argparse
import copy
import difflib
import hashlib
import json
import os
import re
import subprocess
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import check_admission_closure as cac
from legacy import status_grammar

EVIDENCE_SCHEMA = "l9.projection-admission-evidence/v1"
TARGET_AUTHORITY_CLASS = "canonical global semantics"
PROJECTION_ENVELOPE = "l9.projection-artifact/v1"
COMPOSITION_ENVELOPE = "l9.composed-projection/v1"
PASSING_CRITERIA = {"pass", "not_applicable"}
# A decision reference names where the decision was given: a governed session, or a pull
# request or issue. An arbitrary URL is not one.
DECISION_REF = re.compile(
    r"(session_[A-Za-z0-9]{8,}|Quantum-L9/[\w.-]+#\d+"
    r"|https://github\.com/[\w.-]+/[\w.-]+/(?:pull|issues)/\d+)"
)
SHA40 = re.compile(r"\b[0-9a-f]{40}\b")


# --------------------------------------------------------------------------- ADR reading


def _cell(text: str, label: str) -> str | None:
    """The value cell of a two-column Markdown table row whose label matches."""
    pattern = re.compile(rf"^\|\s*{label}\s*\|(?P<value>.*)\|\s*$", re.IGNORECASE)
    for line in text.splitlines():
        match = pattern.match(line)
        if match:
            return match["value"]
    return None


def _status_paragraph(text: str) -> str:
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.startswith("**Status:**"):
            block = []
            for follow in lines[index:]:
                if not follow.strip() or follow.startswith("#"):
                    break
                block.append(follow)
            return " ".join(block)
    return ""


def _name_at(text: str, name: str) -> int | None:
    """Where `name` first occurs as a whole identifier: not inside a longer id, path or
    file name. None when it does not."""
    inner = r"A-Za-z0-9_@/"
    pattern = rf"(?<![{inner}.-]){re.escape(name)}(?![{inner}-])(?!\.[A-Za-z0-9])"
    found = re.search(pattern, text)
    return found.start() if found else None


def _names(text: str, name: str) -> bool:
    """`name` occurs as a whole identifier: not inside a longer id, path or file name."""
    return _name_at(text, name) is not None


def _admitted_block(text: str) -> str:
    """The ADR's "Admitted definitions" block, up to the next heading.

    Naming an identity anywhere else (evidence, limitations, exclusions) is not admitting it.
    """
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if re.match(r"^(#+\s*)?Admitted definitions\b", line.strip(), re.IGNORECASE):
            block = []
            for follow in lines[index + 1 :]:
                if follow.startswith("#"):
                    break
                block.append(follow)
            return "\n".join(block)
    return ""


def _decision_g_bullets(text: str) -> str:
    """The owner-decision bullets of the G<n> layout (ADR-030, ADR-031).

    Those ADRs carry no "Admitted definitions" list: each owner decision is a numbered
    bullet labelled `**G<n> — …**` under the `## Decision` heading, and names its subject
    by exact id there. Only such bullets count; an unlabelled bullet ("Not in this
    release") and a G-labelled bullet in any other section do not.
    """
    bullets: list[str] = []
    in_decision = False
    current: list[str] | None = None
    for line in text.splitlines():
        if line.startswith("#"):
            in_decision = re.match(r"^##\s+Decision\b", line) is not None
            current = None
            continue
        if not in_decision:
            continue
        if re.match(r"^\d+\.\s", line):
            current = [] if re.match(r"^\d+\.\s+\*\*G\d+\b", line) else None
            if current is not None:
                bullets.append("")
        if current is not None:
            bullets[-1] += line + "\n"
    return "".join(bullets)


_NUMBER_WORDS = {
    word: value
    for value, word in enumerate(
        [
            "zero",
            "one",
            "two",
            "three",
            "four",
            "five",
            "six",
            "seven",
            "eight",
            "nine",
            "ten",
            "eleven",
            "twelve",
            "thirteen",
            "fourteen",
            "fifteen",
            "sixteen",
            "seventeen",
            "eighteen",
            "nineteen",
            "twenty",
        ]
    )
}
_COUNTED_TERMS = re.compile(
    r"^\s*[-*]\s+(?P<count>\w+)\s+vocabulary terms in `semantics/vocabulary\.yaml`",
    re.IGNORECASE | re.MULTILINE,
)


_G_COUNTED_TERMS = re.compile(
    r"(?<![\w-])(?P<count>\w+)\s+vocabulary terms\b", re.IGNORECASE
)
_SCHEMA_MENTION = re.compile(
    r"(?P<before>(?:[\w-]+\s+){0,4})payload schema(?P<plural>s)?\b", re.IGNORECASE
)
_NEGATION = re.compile(
    r"\b(?:no|not|neither|nor|none|except|exclude[sd]?|excluding|without)\b|n't\b",
    re.IGNORECASE,
)
# The members of _NEGATION that exclude rather than negate (F-336-Q3-2a, A56a).
_EXCLUSION = frozenset(
    {"except", "exclude", "excludes", "excluded", "excluding", "without"}
)
# The forms of "exclude", which refuse an identity wherever they stand in its clause
# (F-336-Q3-2b).
_EXCLUDE_FORMS = frozenset({"exclude", "excludes", "excluded"})
_ADMITTING = re.compile(r"\badmit(?:s|ted|ting)?\b", re.IGNORECASE)
# The admission family a negation refuses with in the Admitted-definitions block
# (F-336-Q3-2b): an admitting verb, admission, release, include and part of.
_ADMISSION_FAMILY = re.compile(
    rf"{_ADMITTING.pattern}|\badmission\b|\brelease\b|\binclud(?:e|es|ed)\b|\bpart of\b",
    re.IGNORECASE,
)
# A sentence ends at . ! ? ; (optionally closing a **bold** span) before whitespace, or
# at a line break: "**G1 — `X` (KEEP).** No admitted ..." is two sentences.
_SENTENCE_END = re.compile(r"(?<=[.!?;])(?:\*\*)?\s+|\n")
_CODE_SPAN = re.compile(r"`[^`\n]*`")


def _sentences(text: str) -> list[str]:
    return [s for s in _SENTENCE_END.split(text) if s.strip()]


def _negates(sentence: str) -> bool:
    """The sentence carries a negation or exclusion (F-336-Q3-1, F-336-Q3-2).

    Code spans are names, not prose: `l9.no-op/none@1` negates nothing.
    """
    return _NEGATION.search(_CODE_SPAN.sub(" ", sentence)) is not None


def _refuses(clause: str, at: int, explicit: bool) -> bool:
    """The clause naming an identity at offset `at` refuses it.

    explicit=False (a G<n> bullet, which must itself admit): any negation or exclusion
    in the clause refuses. explicit=True (the Admitted-definitions block, admitting by
    its heading): only an explicit refusal does: an exclusion word before the identity
    ("All admitted except `X`"); a form of "exclude" anywhere after it ("`X` (excluded)");
    or a negation together with a word of the admission family ("`X` is not admitted",
    "`X` is not part of this release"). A negation about another property of the change
    ("retired with no successor") or "without" after the identity refuses nothing
    (F-336-Q3-2a, F-336-Q3-2b).

    Code spans are names, not prose: `l9.no-op/none@1` negates nothing.
    """
    prose = _CODE_SPAN.sub(lambda m: " " * len(m.group()), clause)
    words = list(_NEGATION.finditer(prose))
    if not explicit:
        return bool(words)
    for word in words:
        token = word.group().lower()
        if token in _EXCLUSION:
            if word.start() < at or token in _EXCLUDE_FORMS:
                return True
        elif _ADMISSION_FAMILY.search(prose):
            return True
    return False


def _naming(readers: list[tuple[str, bool]], names: set[str]) -> tuple[str | None, str]:
    """How the decision names an identity through any of `names`, clause by clause.

    `readers` pairs each decision block with its refusal rule (`_refuses`). Returns
    ("covered", "") when it is named and no naming clause refuses it; ("negated",
    clause) when any does: unresolved, never covered; (None, "") when it is not named.
    """
    named = False
    for block, explicit in readers:
        for clause in _sentences(block):
            found = [a for a in (_name_at(clause, n) for n in names) if a is not None]
            if not found:
                continue
            if _refuses(clause, min(found), explicit):
                return "negated", " ".join(clause.split())
            named = True
    return ("covered", "") if named else (None, "")


def _schema_description(g_bullets: str, changed: int) -> tuple[str | None, str]:
    """How the G<n> bullets describe payload schemas: ("cover", ""), ("unresolved",
    reason) or (None, "") when no sentence admits payload schemas by description.

    Read sentence by sentence (F-336-Q3-1). A description covers only on an affirmative
    admitting statement ("... payload schemas ... are the admitted descriptors"). Any
    sentence that mentions payload schemas together with a negation or exclusion (no,
    not, neither, nor, none, except, excluding, without) makes it unresolved. A stated
    number of schemas must equal the changed-schema delta; the singular states one.
    """
    reasons: list[str] = []
    admitting = False
    for sentence in _sentences(g_bullets):
        mentions = list(_SCHEMA_MENTION.finditer(sentence))
        if not mentions:
            continue
        text = " ".join(sentence.split())
        if _negates(sentence):
            reasons.append(
                f"the decision negates or excludes payload schemas: {text!r}"
            )
            continue
        if not _ADMITTING.search(sentence):
            continue
        admitting = True
        for mention in mentions:
            stated = 1 if not mention.group("plural") else None
            for word in mention.group("before").split():
                value = _count_value(word)
                if value is not None:
                    stated = value
            if stated is not None and stated != changed:
                reasons.append(
                    f"the decision describes {stated} payload schema(s), but the "
                    f"approved tree changes {changed}"
                )
    if reasons:
        return "unresolved", "; ".join(reasons)
    return ("cover", "") if admitting else (None, "")


_IDENTIFIER_KEY = re.compile(r"[_\-/.@]")


def _count_value(word: str) -> int | None:
    word = word.lower()
    return int(word) if word.isdigit() else _NUMBER_WORDS.get(word)


def _changed_terms(prior: cac.Tree | None, at: cac.Tree) -> set[str]:
    """Vocabulary terms new or different in `at` against `prior`."""
    now = at.yaml_or_empty("semantics/vocabulary.yaml").get("terms") or {}
    before = (
        prior.yaml_or_empty("semantics/vocabulary.yaml").get("terms") or {}
        if prior is not None
        else {}
    )
    return {t for t, v in now.items() if cac.digest(before.get(t)) != cac.digest(v)}


def _changed_schemas(prior: cac.Tree | None, at: cac.Tree) -> set[str]:
    """Payload schema files under `semantics/` whose bytes are new or different."""
    return {
        name
        for name in at.listdir("semantics")
        if name.endswith(".schema.yaml")
        and (prior.read(f"semantics/{name}") if prior is not None else None)
        != at.read(f"semantics/{name}")
    }


def _changed_entries(before: Any, after: Any) -> list[str] | None:
    """The identifiers of every entry `after` adds or changes against `before`.

    A list of mappings is keyed by `id`; a mapping recurses into changed values and names
    an added key. None when a change cannot be attributed to a named entry: an entry or
    key removed, a scalar changed, a list without ids changed, or an added key that is
    not identifier-like (it contains none of `_ - / . @`).
    """
    if cac.digest(before) == cac.digest(after):
        return []
    if isinstance(before, dict) and isinstance(after, dict):
        found: list[str] = []
        if set(before) - set(after):
            return None
        for key, value in after.items():
            if key not in before:
                if not isinstance(key, str) or not _IDENTIFIER_KEY.search(key):
                    return None
                found.append(key)
                continue
            inner = _changed_entries(before[key], value)
            if inner is None:
                return None
            found += inner
        return found
    if isinstance(before, list) and isinstance(after, list):

        def by_id(items: list[Any]) -> dict[str, Any] | None:
            keyed = {i.get("id"): i for i in items if isinstance(i, dict)}
            if len(keyed) != len(items) or not all(isinstance(k, str) for k in keyed):
                return None
            return keyed

        old, new = by_id(before), by_id(after)
        if old is None or new is None or set(old) - set(new):
            return None
        return [k for k, v in new.items() if cac.digest(old.get(k)) != cac.digest(v)]
    return None


def _decision_coverage(
    text: str,
    keys: list[str],
    at: cac.Tree,
    prior: cac.Tree | None,
    subject: dict[str, list[str]],
    verified: bool,
) -> tuple[set[str], dict[str, str]]:
    """(covered, unresolved) for the `keys` a release introduced, read from its ADR.

    `at` is the release's approved subject tree, `prior` the state it is measured from.
    A key is covered when the admitted-definitions block or a G<n> decision bullet names
    it, or a name covering it (`_covering_names`). Operator Q3 (13:50Z) adds naming the
    decision determines unambiguously, recognised only when the approved tree is
    verified (`verified`) and only from G<n> decision bullets:

    - a count: "<N> vocabulary terms" covers the terms changed in the approved tree
      delta when N equals their number. The admitted-definitions count (ADR-029) is
      read as before, without the gate. More than one count statement, or a count
      that differs from the delta, leaves the uncovered terms unresolved;
    - a description (`_schema_description`): an affirmative admitting sentence about
      "payload schemas" covers every payload schema changed in the delta; the
      singular covers the one changed schema. A negation or exclusion, or a stated
      number that differs from the delta, is unresolved;
    - a ledger file: its `source_file:` key is covered when every entry the delta adds
      or changes in it is named; a removal or unattributable change covers nothing.

    Every name is read clause by clause (`_naming`): an identity a clause refuses is
    unresolved, in either reader (F-336-Q3-2). A G<n> bullet refuses on any negation or
    exclusion; the Admitted-definitions block only on an explicit refusal (F-336-Q3-2a).
    Ambiguity is unresolved, never covered.
    """
    admitted = _admitted_block(text)
    g_bullets = _decision_g_bullets(text)
    readers = [(admitted, True), (g_bullets, False)]
    covered: set[str] = set()
    unresolved: dict[str, str] = {}
    pending: list[str] = []
    negated: dict[str, str] = {}
    for key in keys:
        status, sentence = _naming(readers, _covering_names(key, at, prior, subject))
        if status == "covered":
            covered.add(key)
        elif status == "negated":
            negated[key] = f"the decision refuses it: {sentence!r}"
        else:
            pending.append(key)

    statements = list(_COUNTED_TERMS.findall(admitted))
    if verified:
        statements += _G_COUNTED_TERMS.findall(g_bullets)
    terms = [k for k in pending if k.startswith("term:")]
    if statements and terms:
        changed = _changed_terms(prior, at)
        count = _count_value(statements[0]) if len(statements) == 1 else None
        if len(statements) != 1:
            reason = f"the decision states {len(statements)} vocabulary-term counts"
        elif count is None:
            reason = f"the decision's term count {statements[0]!r} cannot be read"
        elif count != len(changed):
            reason = (
                f"the decision counts {count} vocabulary terms, but the approved tree "
                f"changes {len(changed)}"
            )
        else:
            reason = ""
        for key in terms:
            if reason:
                unresolved[key] = reason
            elif key.partition(":")[2] in changed:
                covered.add(key)

    if verified:
        schemas = [k for k in pending if k.startswith("schema:")]
        changed_schemas = _changed_schemas(prior, at) if schemas else set()
        verdict, reason = (
            _schema_description(g_bullets, len(changed_schemas))
            if schemas
            else (None, "")
        )
        for key in schemas:
            if key.partition(":")[2] not in changed_schemas:
                continue
            if verdict == "cover":
                covered.add(key)
            elif verdict == "unresolved":
                unresolved[key] = reason

        reg = cac.Registration(at, subject)
        for key in pending:
            if not key.startswith("source_file:") or key in covered:
                continue
            path = (reg.sources.get(key.partition(":")[2]) or {}).get("path")
            if not isinstance(path, str) or prior is None:
                continue
            old, new = prior.read(path), at.read(path)
            if old is None or new is None:
                continue
            try:
                entries = _changed_entries(cac.load_yaml(old), cac.load_yaml(new))
            except Exception:  # noqa: BLE001 - an unreadable ledger covers nothing
                entries = None
            if not entries:
                continue
            naming = [_naming(readers, {e}) for e in entries]
            refused = [sentence for status, sentence in naming if status == "negated"]
            if refused:
                unresolved[key] = f"the decision refuses a change in it: {refused[0]!r}"
            elif all(status == "covered" for status, _ in naming):
                covered.add(key)
    unresolved = {k: v for k, v in unresolved.items() if k not in covered}
    return covered - set(negated), {**unresolved, **negated}


def _later_commits(repo: Path, commit: str, main: str, path: str) -> list[str]:
    """Mainline commits after `commit` that touch `path` (see `cac.admission_commit`)."""
    return cac.git_out(
        repo, "log", "--first-parent", "--format=%H", f"{commit}..{main}", "--", path
    ).split()


# --------------------------------------------------------------------------- admission


class _SubjectTree(cac.Tree):
    """The admission commit, with `semantics/` read from the candidate carrying the subject.

    When a successor candidate landed on main before the admission did, the admission commit's
    `semantics/` holds that successor's unadmitted meaning too. The release record admitted is
    still the one at the admission commit; the semantics it inventories are the approved tree.
    `successor_adrs` are the ADR paths such a successor changed (`_successor_adrs`): they too
    are read from the candidate.
    """

    def __init__(
        self,
        repo: Path,
        commit: str,
        subject_commit: str,
        successor_adrs: frozenset[str] = frozenset(),
    ) -> None:
        super().__init__(repo, commit)
        self.subject = cac.Tree(repo, subject_commit)
        self.successor_adrs = successor_adrs

    def read(self, rel: str) -> bytes | None:
        if rel.startswith("semantics/") or rel in self.successor_adrs:
            return self.subject.read(rel)
        return super().read(rel)

    def listdir(self, rel: str) -> list[str]:
        if rel == "semantics" or rel.startswith("semantics/"):
            return self.subject.listdir(rel)
        names = super().listdir(rel)
        if rel == "docs/adr" and self.successor_adrs:
            before = set(self.subject.listdir(rel))
            names = [
                n
                for n in names
                if f"{rel}/{n}" not in self.successor_adrs or n in before
            ]
        return names


def _is_ancestor(repo: Path, older: str, newer: str) -> bool:
    return (
        cac.run_git(repo, "merge-base", "--is-ancestor", older, newer).returncode == 0
    )


def _newest(repo: Path, commits: list[str]) -> str | None:
    """The named candidate every other one precedes; None when there is none or no order."""
    for candidate in commits:
        if all(_is_ancestor(repo, other, candidate) for other in commits):
            return candidate
    return None


def _changed_paths(
    repo: Path, older: str, newer: str, under: str
) -> list[tuple[str, str]]:
    out = cac.git_out(
        repo, "diff", "--name-status", "--no-renames", older, newer, "--", under
    )
    return [
        (line.split("\t", 1)[0], line.split("\t", 1)[1])
        for line in out.splitlines()
        if "\t" in line
    ]


def _changed_semantics(repo: Path, older: str, newer: str) -> list[tuple[str, str]]:
    return _changed_paths(repo, older, newer, "semantics")


def _chain_break(
    repo: Path, at: cac.Tree, path: str, value: str, named: dict[str, str]
) -> str | None:
    """Why successors hashing `path` at different bytes are not an ordered chain."""
    order = sorted(named, key=cac.version_key)
    if named[order[-1]] != value:
        return f"the highest, {order[-1]}, does not hash its current bytes"
    for v in order[:-1]:
        own = cac.git_out(
            repo,
            "log",
            "-1",
            "--format=%H",
            at.ref or "HEAD",
            "--",
            f"{cac.RELEASES}/{v}/HASHES.sha256",
        )
        data = cac.Tree(repo, own).read(path) if own else None
        if data is None or cac.sha_bytes(data) != named[v]:
            where = own[:12] if own else "none"
            return f"{v} does not hash the bytes at its own candidate commit {where}"
    return None


def _successor_records(
    at: cac.Tree, version: str
) -> tuple[dict[str, dict[str, str]], list[str]]:
    """The hashes of each unadmitted successor above `version`, and why others count for none."""
    recorded: dict[str, dict[str, str]] = {}
    refused: list[str] = []
    for v in cac.release_versions(at):
        if cac.version_key(v) <= cac.version_key(version):
            continue
        status = cac.release_status(at, v)
        if status == "ADMITTED":
            continue
        if status != "CANDIDATE":
            refused.append(
                f"successor release {v} is {status} at the admission commit, not a "
                "candidate; it accounts for no change"
            )
            continue
        raw = at.read(f"{cac.RELEASES}/{v}/HASHES.sha256")
        if raw is None:
            refused.append(
                f"successor release {v} has no HASHES.sha256 at the admission commit; "
                "it accounts for no change"
            )
            continue
        hashes, malformed = cac._hash_lines(raw, v)
        if malformed:
            refused.append(
                f"successor release {v} has an unreadable HASHES.sha256 ({malformed[0]}); "
                "it accounts for no change"
            )
            continue
        recorded[v] = hashes
    return recorded, refused


def _successor_adrs(
    repo: Path, at: cac.Tree, version: str, subject_commit: str
) -> frozenset[str]:
    """ADR paths changed after the candidate that belong to an unadmitted successor.

    v3.65.0 was admitted after v3.66.0's ADR-061 had landed, so the ADRs at its admission
    commit are not the ones its record counts. A path belongs to a successor only when the
    release's own record does not hash its admission-commit bytes and a successor's does, by
    the accounting of `_successor_accounted`. Every other path is read at the admission
    commit, where the inventory judges it: this release's own ADR that landed after its
    candidate (v3.48.0) counts, and an ADR no record accounts for is still a gap.
    """
    raw = at.read(f"{cac.RELEASES}/{version}/HASHES.sha256")
    own, malformed = cac._hash_lines(raw or b"", version)
    recorded, refused = _successor_records(at, version)
    if raw is None or malformed or refused:
        return frozenset()
    found = set()
    for status, path in _changed_paths(
        repo, subject_commit, at.ref or "HEAD", "docs/adr"
    ):
        data = at.read(path) if status in {"A", "M"} else None
        if data is None:
            continue
        value, entry = cac.sha_bytes(data), f"./{path}"
        named = {v: h[entry] for v, h in recorded.items() if entry in h}
        if own.get(entry) == value or value not in named.values():
            continue
        if len(set(named.values())) > 1 and _chain_break(repo, at, path, value, named):
            continue
        found.add(path)
    return frozenset(found)


def _successor_accounted(
    repo: Path, at: cac.Tree, version: str, subject_commit: str
) -> list[str]:
    """Every semantics/ change after the candidate belongs to an unadmitted successor.

    A change is accounted for only when a successor candidate above `version`, recorded at
    the admission commit, hashes the changed file at its admission-commit bytes. Anything
    the verifier cannot read unambiguously is a gap, never an accounting:
      - a successor whose status is not CANDIDATE (missing README, not admitted, or any
        other form) accounts for nothing;
      - a successor whose HASHES.sha256 is missing or malformed accounts for nothing;
      - a change hashed by more than one successor at different bytes is accounted for
        only as an ordered chain (F-AUD-01d): the highest-versioned of them hashes the
        current bytes, and each lower one hashes the bytes at its own candidate commit
        (the last commit up to the admission commit writing its HASHES.sha256);
        otherwise it is ambiguous;
      - a deleted file, or a change that is not an addition or modification (type change,
        unmerged), is never accounted for: no successor record can hash it.
    """
    recorded, refused = _successor_records(at, version)
    changes = _changed_semantics(repo, subject_commit, at.ref or "HEAD")
    if not changes:
        return []
    # A successor that cannot be read is never silently dropped: it might have been the
    # record that hashed a change, or one that contradicts the record that did.
    gaps: list[str] = list(refused)
    for status, path in changes:
        if status == "D":
            gaps.append(
                f"{path} was removed after candidate {subject_commit[:12]}; no "
                "unadmitted successor release can account for it"
            )
            continue
        data = at.read(path)
        if status not in {"A", "M"} or data is None:
            gaps.append(
                f"{path} changed after candidate {subject_commit[:12]} in an unsupported "
                f"way ({status}); no unadmitted successor release can account for it"
            )
            continue
        value = cac.sha_bytes(data)
        named = {
            v: recorded[v][f"./{path}"] for v in recorded if f"./{path}" in recorded[v]
        }
        if len(set(named.values())) > 1:
            broken = _chain_break(repo, at, path, value, named)
            if broken:
                gaps.append(
                    f"{path} changed after candidate {subject_commit[:12]} and successor "
                    f"releases {sorted(named, key=cac.version_key)} hash it at different "
                    f"bytes without forming an ordered chain ({broken}); the accounting "
                    "is ambiguous"
                )
        elif value not in named.values():
            gaps.append(
                f"{path} changed after candidate {subject_commit[:12]} and no unadmitted "
                f"successor release above {version} hashes it at the admission commit"
            )
    return gaps


def subject_untouched(
    repo: Path, proof: dict[str, Any], subject: dict[str, list[str]]
) -> list[str]:
    """Nothing the subject covers changed between its candidate and the admission commit."""
    subject_commit = proof.get("subject_commit")
    commit = proof.get("admission_commit")
    if not subject_commit or not commit or subject_commit == commit:
        return []
    before = cac.Tree(repo, subject_commit)
    after = cac.Tree(repo, commit)
    files = set(cac.subject_files(before, subject)) | set(
        cac.subject_files(after, subject)
    )
    shared = {f"semantics/{ledger}" for ledger in cac.KIND_LEDGER.values()}
    changed = {path for _, path in _changed_semantics(repo, subject_commit, commit)}
    gaps = [
        f"{path}: a file the subject covers changed after candidate {subject_commit[:12]}"
        for path in sorted((files - shared) & changed)
    ]
    reg_before = cac.registration(before, subject)
    reg_after = cac.registration(after, subject)
    if reg_before["status"] != "pass":
        gaps.append(f"the subject is not registered at candidate {subject_commit[:12]}")
    elif reg_after["status"] != "pass":
        gaps.append(f"the subject is not registered at admission commit {commit[:12]}")
    else:
        gaps += [
            f"{key}: subject record changed after candidate {subject_commit[:12]}"
            for key in cac._drift(reg_before["records"], reg_after["records"])
        ]
    return gaps


ADMISSION_CORRECTION_HEADING = "## Admission correction"
# FND-D8: the only sentence a correction may relocate is a candidate-provenance
# pointer, exactly this grammar. It names the candidate pull request and its head and
# nothing else, so moving it cannot change what the record decides. Any other sentence
# (a denial, withdrawal, non-acceptance or acceptance clause) is substantive and stays.
RELOCATABLE_PROVENANCE = re.compile(
    r"^The candidate is Quantum-L9/\.github#[1-9][0-9]*, head `[0-9a-f]{40}`\.$"
)
# Named only to report why a refused sentence is substantive; the grammar above is the
# sole acceptance criterion.
_NON_ACCEPTANCE = re.compile(
    r"\b(?:not|no|never|pending|proposed|withdrawn|withdraw|rejected|reject|"
    r"superseded|supersede|draft|candidate)\b|does not admit",
    re.IGNORECASE,
)
_ACCEPTANCE = re.compile(
    r"\b(?:accept\w*|admi(?:t|ts|tted|ssion)|confirm\w*)\b", re.IGNORECASE
)
# FND-L3 F-D8-1: what the admitted status line may NOT say once the pointer is removed.
# The correction exists only to lift a provenance pointer out of an otherwise pure
# acceptance statement, so any denial, revocation or invalidity left behind fails closed.
# Every NOT_ACCEPTED class (check_admission_closure.py) plus the words it lacks.
_STATUS_DENIAL = re.compile(
    r"\bcandidate\b|\bdoes not admit\b|\bnot admitted\b|\bnot accepted\b|\bpending\b|"
    r"\bwithdraw\w*|\bsupersed\w*|\brescind\w*|\brevok\w*|\brevocation\b|"
    r"\breject\w*|\bvoid\w*|\bannul\w*|\bretract\w*|\bcancel\w*|"
    r"\bnot in force\b|\bno longer\b|\binvalid\w*|\bnull\w*|\bden(?:y|ie[ds]|ial)\w*",
    re.IGNORECASE,
)
# The same denials inside a placeholder value (an id), where no word boundary or space
# separates them: `session_01REVOKEDbyOWNER...` carries "revok".
_VALUE_DENIAL = re.compile(
    _STATUS_DENIAL.pattern.replace(r"\b", "").replace(" ", " ?"), re.IGNORECASE
)
# FND-A115 (founder: "VERIFIED NON-SUBSTANTIVE provenance relocation"): the decision is a
# POSITIVE allow-grammar. Once the pointer is lifted, every sentence of the admitted
# status line must fully match one of these closed forms (the ones ADR-047 uses), typed
# placeholders only; anything else fails closed whatever its words. _STATUS_DENIAL above
# stays as defence in depth.
_SEMVER = r"v(?P<version>\d+\.\d+\.\d+)"
# FND-A122: the real session-id format, nothing looser. ADR-047's two ids
# (session_01X2K62Gh7V5LnmLoJUTdmBV, session_01X2K62JEPCnCdPGWqxz7JPJ) are "01" and 22
# alphanumerics.
_SESSION = "session_01[A-Za-z0-9]{22}"
_RESIDUAL_FORMS = (
    re.compile(rf"^\*\*Status:\*\* Accepted for semantic-foundation {_SEMVER}\.$"),
    re.compile(
        r"^On (?P<date>\d{4}-\d\d-\d\d) the repository owner confirmed admission for "
        rf"the exact subject `ADMIT-SUBJECT {_SEMVER} (?P<tree>[0-9a-f]{{40}}) "
        r"sha256:(?P<digest>[0-9a-f]{64}) verify=PASS`\.$"
    ),
    re.compile(
        r"^The decision was relayed verbatim from the operator by the Master CTO "
        rf"session `(?P<master>{_SESSION})` at "
        r"(?P<timestamp>\d{4}-\d\d-\d\dT\d\d:\d\dZ), and by the Foundation CTO "
        rf"session `(?P<foundation>{_SESSION})` \(`\[(?P<relay>FND-A\d+)\]`\) to the "
        r"session that wrote this record\.$"
    ),
    re.compile(
        r"^As the decision states, it takes effect upon the operator-approved merge of "
        r"(?P<adr>ADR-\d{3}) following successful final qualification\.$"
    ),
    re.compile(
        r"^This record is in force only from the `main` commit that merges the "
        r"finalization pull request adding it\.$"
    ),
    re.compile(
        r"^It is the explicit decision record that "
        r"`semantics/authority_model\.yaml#admission_rules` requires\.$"
    ),
    re.compile(r"^The owner wrote:$"),
)
# FND-A128 (FND-L4): ASCII only, so fullwidth or Arabic-Indic digits never match \d.
_RESIDUAL_FORMS = tuple(re.compile(f.pattern, re.ASCII) for f in _RESIDUAL_FORMS)
# FND-A128 (FND-L3 option (a)): the same vocabulary over the admitted ADR's body and
# owner-quoted lines. "candidate" alone is left out there: a decision record's subject
# table names its "Candidate pull request" and its RELEASED_CANDIDATE evidence (ADR-047
# does), so that noun is denial only on the status line, where the grammar and
# _STATUS_DENIAL still refuse it.
_ADMITTED_DENIAL = tuple(
    re.compile(
        p.pattern.replace(r"\bcandidate\b|", "").replace("candidate|", ""), p.flags
    )
    for p in (_STATUS_DENIAL, _VALUE_DENIAL)
)
# FND-A128 PINNED TARGETS: the only decision records a correction may apply to. Each
# entry is a founder-reviewed change to this repository and binds the ADR path, its
# admission commit, the sha256 of the ADR bytes admitted there and the sha256 of the one
# relocated sentence; any other record is refused ("correction target not pinned").
PINNED_CORRECTIONS: tuple[dict[str, str], ...] = (
    {
        "adr_path": (
            "docs/adr/ADR-047-autonomy-activation-successors-technical-coordination-"
            "v2-and-operating-plane-v3.md"
        ),
        "admission_commit": "8dfbd788cd76d92ee2861ddd891815f8237baaea",
        "admitted_blob_sha256": (
            "1186cb163f53918affb80ac8afe818b871c3cb4b80f478c6716ea3c981049644"
        ),
        # "The candidate is Quantum-L9/.github#358, head `5bf26f00…`."
        "relocated_sentence_sha256": (
            "9e72fc63c36ac61f797ac4ead7980f48c88f52308e4b64f050e5e771e4d7c8f3"
        ),
    },
)


def _residual_grammar_gaps(residual: str, version: str, adr: str) -> list[str]:
    """Gaps when the status line minus the pointer is not pure, closed-form acceptance."""
    sentences = re.split(r"(?<=[.:]) (?=\S)", residual.strip())
    gaps: list[str] = []
    first = _RESIDUAL_FORMS[0].match(sentences[0]) if sentences else None
    if first is None or sum(1 for s in sentences if _RESIDUAL_FORMS[0].match(s)) != 1:
        gaps.append(
            "the accepting sentence (form 1) is not present exactly once, first"
        )
    previous = -1
    for sentence in sentences:
        matched = [form.match(sentence) for form in _RESIDUAL_FORMS]
        hit = next((m for m in matched if m), None)
        if hit is None:
            gaps.append(
                f"residual sentence outside the provenance allow-grammar: {sentence!r}"
            )
            continue
        index = matched.index(hit)
        # FND-A122: forms appear in canonical order 1..7, each at most once.
        if index <= previous:
            gaps.append(
                f"residual sentence (form {index + 1}) is repeated or out of the "
                f"canonical form order 1..7: {sentence!r}"
            )
        previous = max(previous, index)
        values = hit.groupdict()
        if "version" in values and values["version"] != version.lstrip("v"):
            gaps.append(
                f"residual sentence names version v{values['version']}, not "
                f"{version}: {sentence!r}"
            )
        if "adr" in values and not adr.startswith(values["adr"] + "-"):
            gaps.append(
                f"residual sentence names {values['adr']}, not this record ({adr}): "
                f"{sentence!r}"
            )
        for key, fmt in (("date", "%Y-%m-%d"), ("timestamp", "%Y-%m-%dT%H:%MZ")):
            if key in values:
                try:
                    datetime.strptime(values[key], fmt).replace(tzinfo=UTC)
                except ValueError:
                    gaps.append(
                        f"residual sentence {key} {values[key]!r} is not a real "
                        f"calendar value: {sentence!r}"
                    )
        # FND-A122: a placeholder value never smuggles a denial (no word boundaries).
        for key, value in values.items():
            found = _VALUE_DENIAL.findall(value or "")
            if found:
                gaps.append(
                    f"residual sentence {key} value {value!r} carries non-acceptance "
                    f"semantics: {sorted({w.lower() for w in found})}"
                )
    return gaps


# Record paths a correction may touch, relative to which nothing else may change.
_RECORD_ROOTS = ("semantics", "docs/adr", cac.RELEASES)


def _correction_section(text: str) -> str | None:
    """The `## Admission correction` section of an ADR, up to the next `## ` heading."""
    lines = text.splitlines()
    for index, line in enumerate(lines):
        if line.strip() == ADMISSION_CORRECTION_HEADING:
            body = []
            for follow in lines[index + 1 :]:
                if follow.startswith("## "):
                    break
                body.append(follow)
            return "\n".join(body)
    return None


def _owner_quote(text: str) -> list[str]:
    """Every blockquote line of an ADR: the owner's words, quoted verbatim."""
    return [line for line in text.splitlines() if line.startswith(">")]


def _correction_shape_gaps(
    before: str, after: str, corrected: str, version: str, adr: str
) -> list[str]:
    """How the corrected ADR differs from its admission bytes beyond the declared shape.

    Allowed, and nothing else: each sentence quoted ("...") in the record's "Corrected
    lines" cell is a WHOLE sentence of the admitted status line (it follows ". " and
    ends with "." at a space or the line end; never the first, accepting sentence); it
    is removed together with one adjoining space, and the remaining status line is the
    admitted one minus exactly those sentences. Each appears verbatim, once, as its own
    paragraph in the body (a blank line before and after), so never inside a table row
    or a blockquote. The `## Admission correction` section (its record table only) is
    appended as the last section. Lines are compared with their line endings, so a
    re-encoding (CRLF) is a change. What remains of the admitted status line must be
    built only from the closed `_RESIDUAL_FORMS`, naming `version` and `adr` itself.
    """
    gaps: list[str] = []
    moved = [s.strip() for s in re.findall(r'"([^"\n]+)"', corrected) if s.strip()]
    if not moved:
        return ['"Corrected lines" quotes no relocated sentence']
    for sentence in moved:
        if RELOCATABLE_PROVENANCE.match(sentence):
            continue
        if _NON_ACCEPTANCE.search(
            sentence.replace("The candidate is Quantum-L9/.github#", "", 1)
            if sentence.startswith("The candidate is ")
            else sentence
        ):
            kind = "carries non-acceptance semantics (denial, withdrawal or disclaimer)"
        elif _ACCEPTANCE.search(sentence):
            kind = "carries acceptance or admission semantics"
        else:
            kind = "is not a candidate-provenance pointer"
        gaps.append(
            f"{sentence!r} {kind}; only 'The candidate is Quantum-L9/.github#<n>, "
            "head `<40-hex>`.' may be relocated"
        )
    if gaps:
        return gaps
    marker = "\n" + ADMISSION_CORRECTION_HEADING + "\n"
    head, sep, tail = after.rpartition(marker)
    if not sep or any(line.startswith("## ") for line in tail.splitlines()):
        return ["the correction section is not the appended last section"]
    if any(line.strip() and not line.startswith("|") for line in tail.splitlines()):
        return ["the correction section holds more than its record table"]
    # split("\n") keeps any "\r": a line-ending change is a changed line.
    old_lines, new_lines = (
        before.rstrip("\n").split("\n"),
        head.rstrip("\n").split("\n"),
    )
    status = [i for i, line in enumerate(old_lines) if line.startswith("**Status:**")]
    if len(status) != 1:
        return ["the admitted ADR has no single status line"]
    expected = old_lines[status[0]]
    for sentence in moved:
        at = expected.find(sentence)
        end = at + len(sentence)
        whole = (
            at >= 2
            and expected[at - 2 : at] == ". "
            and sentence.endswith(".")
            and (end == len(expected) or expected[end] == " ")
        )
        if at < 0 or not whole:
            gaps.append(
                f"{sentence!r} is not a whole sentence of the admitted status line"
            )
            continue
        if end < len(expected):
            expected = expected[:at] + expected[end + 1 :]
        else:
            expected = expected[: at - 1]
    # The admitted acceptance, without the pointer, must be pure acceptance. The decision
    # is the closed allow-grammar (FND-A115); the deny-list, with quoted owner words and
    # code spans set aside exactly as `accepted_adr` does, is defence in depth only.
    gaps += _residual_grammar_gaps(expected, version, adr)
    denial = _STATUS_DENIAL.findall(status_grammar.QUOTED.sub("", expected))
    if denial:
        gaps.append(
            "the admitted status line still carries non-acceptance semantics once the "
            f"pointer is removed: {sorted({w.lower() for w in denial})}"
        )
    if gaps:
        return gaps
    new_status = [
        i for i, line in enumerate(new_lines) if line.startswith("**Status:**")
    ]
    if len(new_status) != 1 or new_lines[new_status[0]] != expected:
        gaps.append(
            "the status line changed beyond removing the sentences the record names"
        )
        return gaps
    restored = list(new_lines)
    restored[new_status[0]] = old_lines[status[0]]
    inserted: list[int] = []
    matcher = difflib.SequenceMatcher(a=old_lines, b=restored, autojunk=False)
    for op, a0, a1, b0, b1 in matcher.get_opcodes():
        if op == "equal":
            continue
        if op != "insert":
            gaps.append(f"admitted lines {a0 + 1}-{a1} changed or removed")
            continue
        inserted += range(b0, b1)
    stray = [restored[j] for j in inserted if restored[j] and restored[j] not in moved]
    if stray:
        gaps.append(f"lines added beyond the relocated sentences: {stray[:3]}")
    for sentence in moved:
        placed = [j for j in inserted if restored[j] == sentence]
        if len(placed) != 1:
            gaps.append(f"{sentence!r} is not placed verbatim once in the body")
            continue
        j = placed[0]
        own_paragraph = (
            j > 0
            and restored[j - 1] == ""
            and (j + 1 == len(restored) or restored[j + 1] == "")
        )
        if not own_paragraph:
            gaps.append(
                f"{sentence!r} is not its own paragraph (inside a table, quote or "
                "other block)"
            )
    return gaps


def _relocated_sentences(corrected: str) -> list[str]:
    """The sentences a correction record quotes under "Corrected lines"."""
    return [s.strip() for s in re.findall(r'"([^"\n]+)"', corrected) if s.strip()]


def _pin_gaps(adr_path: str, commit: str, before: bytes, corrected: str) -> list[str]:
    """Gaps unless the correction is exactly one entry of PINNED_CORRECTIONS (FND-A128).

    The entry binds the ADR path, the admission commit, the sha256 of the ADR bytes
    admitted at that commit and the sha256 of the one relocated sentence. There is no
    other way in: a record not on the committed list is refused.
    """
    blob = hashlib.sha256(before).hexdigest()
    moved = _relocated_sentences(corrected)
    entries = [
        pin
        for pin in PINNED_CORRECTIONS
        if pin["adr_path"] == adr_path and pin["admission_commit"] == commit
    ]
    if len(entries) != 1:
        where = "on more than one" if entries else "on no"
        return [
            (
                f"correction target not pinned: {adr_path} admitted at {commit[:12]} "
                f"is {where} entry of PINNED_CORRECTIONS"
            )
        ]
    pin = entries[0]
    gaps = []
    if blob != pin["admitted_blob_sha256"]:
        gaps.append(
            f"correction target not pinned: the admitted bytes of {adr_path} hash to "
            f"sha256:{blob}, not the pinned sha256:{pin['admitted_blob_sha256']}"
        )
    digests = [hashlib.sha256(s.encode("utf-8")).hexdigest() for s in moved]
    if digests != [pin["relocated_sentence_sha256"]]:
        gaps.append(
            "correction target not pinned: the relocated sentences are not exactly the "
            f"pinned sentence sha256:{pin['relocated_sentence_sha256']}"
        )
    return gaps


def _admitted_denial_gaps(before: str, corrected: str) -> list[str]:
    """FND-L3 option (a), defence in depth: the admitted ADR, minus the relocated
    sentences and code, must carry no denial anywhere, owner-quoted lines included."""
    text = before
    for sentence in _relocated_sentences(corrected):
        text = text.replace(sentence, "")
    text = re.sub(r"```.*?```", "", text, flags=re.DOTALL)
    text = re.sub(r"`[^`\n]*`", "", text)
    found = {w.lower() for pattern in _ADMITTED_DENIAL for w in pattern.findall(text)}
    if not found:
        return []
    return [
        (
            "the admitted ADR carries non-acceptance semantics outside the relocated "
            f"sentence (body or owner quote): {sorted(found)}"
        )
    ]


def _admission_correction(
    repo: Path, main: cac.Tree, commit: str, version: str
) -> dict[str, Any] | None:
    """A declared correction of the decision record admitted at `commit`, or None.

    An accepted ADR whose acceptance check fails at its admission commit (for example a
    status line the fail-closed `accepted_adr` reads as a disclaimer) may be corrected
    only through an explicit `## Admission correction` section on main naming the
    original admission commit, the corrected lines and the reason. The correction is
    keyed on that declared record, never on a release or ADR name, and is accepted only
    when all of these hold; any other shape fails closed with its gaps:

    (a) every owner-quoted line (the `>` blockquote, which carries ADMIT-SUBJECT) is
        byte-identical at the admission commit and at the correction commit;
    (b) the `semantics/` tree is unchanged between the two commits;
    (c) between the two commits no record path (`semantics/`, `docs/adr/`, the release
        records) changed except that ADR and the release's HASHES.sha256, whose only
        changed entry is that ADR's, now hashing the corrected bytes;
    (d) at the correction commit (the newest mainline commit touching the ADR) the ADR
        passes `accepted_adr` exactly as written;
    (e) the ADR itself differs from its admission bytes only in shape
        (`_correction_shape_gaps`): the sentences the record quotes under "Corrected
        lines" leave the status line and reappear verbatim, each as its own body line,
        and the correction section is appended at the end. Nothing else may change, so
        every decision field (status-paragraph decision references, subject table,
        approved tree, candidates, target class, admitted definitions) is the admitted
        text; `release_admission` reads those fields from the admission bytes.

    The admission commit itself never moves, and the evidence reports both commits.
    """
    declared = []
    for name in main.listdir("docs/adr"):
        if not name.startswith("ADR-"):
            continue
        text = (main.read(f"docs/adr/{name}") or b"").decode("utf-8", "replace")
        section = _correction_section(text)
        if section is None:
            continue
        original = _cell(section, r"Original admission commit") or ""
        if commit in SHA40.findall(original):
            declared.append((name, section))
    if not declared:
        return None
    who = f"{version}: admission correction"
    result: dict[str, Any] = {
        "adr": None,
        "original_admission_commit": commit,
        "correction_commit": None,
        "corrected_lines": None,
        "reason": None,
        "gaps": [],
    }
    gaps: list[str] = result["gaps"]
    if len(declared) != 1:
        gaps.append(
            f"{who}: {len(declared)} ADRs declare a correction of {commit[:12]}, "
            "not exactly one"
        )
        return result
    name, section = declared[0]
    adr_path = f"docs/adr/{name}"
    result["adr"] = name
    corrected = (_cell(section, r"Corrected lines") or "").strip()
    reason = (_cell(section, r"Reason") or "").strip()
    result["corrected_lines"], result["reason"] = corrected, reason
    if not corrected:
        gaps.append(f"{who} in {name} names no corrected lines")
    if not reason:
        gaps.append(f"{who} in {name} states no reason")
    if not _later_commits(repo, commit, main.ref, adr_path):
        gaps.append(f"{who}: {name} is not changed on main after {commit[:12]}")
        return result
    # The correction commit is the newest mainline commit touching the ADR or the
    # release HASHES: the state main carries now. Everything up to it is judged
    # cumulatively against the admission commit.
    fix = cac.git_out(
        repo,
        "log",
        "--first-parent",
        "-1",
        "--format=%H",
        f"{commit}..{main.ref}",
        "--",
        adr_path,
        f"{cac.RELEASES}/{version}/HASHES.sha256",
    ).strip()
    result["correction_commit"] = fix
    at_fix = cac.Tree(repo, fix)
    before = cac.Tree(repo, commit).read(adr_path)
    after = at_fix.read(adr_path)
    if before is None or after is None:
        gaps.append(f"{who}: {name} is absent at the admission or correction commit")
        return result
    gaps += [f"{who}: {g}" for g in _pin_gaps(adr_path, commit, before, corrected)]
    gaps += [
        f"{who} in {name}: {g}"
        for g in _admitted_denial_gaps(before.decode("utf-8", "replace"), corrected)
    ]
    if cac.accepted_adr(at_fix, version) != name:
        gaps.append(
            f"{who}: {name} does not accept exactly {version} at the correction "
            f"commit {fix[:12]}"
        )
    gaps += [
        f"{who} in {name}: {g}"
        for g in _correction_shape_gaps(
            before.decode("utf-8", "replace"),
            after.decode("utf-8", "replace"),
            corrected,
            version,
            name,
        )
    ]
    quoted = _owner_quote(before.decode("utf-8", "replace"))
    if (
        not quoted
        or not any("ADMIT-SUBJECT" in line for line in quoted)
        or quoted != _owner_quote(after.decode("utf-8", "replace"))
    ):
        gaps.append(
            f"{who}: the owner's quoted ADMIT-SUBJECT block is absent or changed in {name}"
        )
    tree_before = cac.git_out(repo, "rev-parse", f"{commit}:semantics")
    if cac.git_out(repo, "rev-parse", f"{fix}:semantics") != tree_before:
        gaps.append(
            f"{who}: the semantics/ tree changed between admission and correction"
        )
    hashes_path = f"{cac.RELEASES}/{version}/HASHES.sha256"
    changed = cac.git_out(
        repo, "diff", "--name-only", commit, fix, "--", *_RECORD_ROOTS
    ).split()
    extra = sorted(set(changed) - {adr_path, hashes_path})
    if extra:
        gaps.append(
            f"{who}: records other than {name} and {hashes_path} changed since "
            f"admission: {extra[:10]}"
        )
    h_before, _ = cac._hash_lines(
        cac.Tree(repo, commit).read(hashes_path) or b"", version
    )
    h_after, _ = cac._hash_lines(at_fix.read(hashes_path) or b"", version)
    key = f"./{adr_path}"
    if (
        set(h_before) != set(h_after)
        or any(h_before[k] != h_after[k] for k in h_before if k != key)
        or h_after.get(key) != cac.sha_bytes(after)
    ):
        gaps.append(
            f"{who}: {hashes_path} changes more than the {name} entry, or that entry "
            "does not hash the corrected bytes"
        )
    return result


def _successor_admission(repo: Path, main: cac.Tree, version: str) -> dict[str, Any]:
    """Admission evidence for a release above the cutover, from the packet runtime only.

    The decision is the release's AdmissionDecisionPacket, the owner record bound to its
    digest and the evidenced merge (``admission_runtime.evaluate_release``). No ADR or
    README prose is read. The admission commit is the admission pull request's merge
    commit. Its ``semantics/`` is normally the approved tree, and it is then also the subject
    commit. For a candidate-first release (``admission_runtime.binding_problems``) main had
    already moved past the approved tree when the decision merged: the subject commit is
    then the candidate commit the owner approved, and the release record is inventoried
    against that subject (``_SubjectTree``: ``semantics/`` of the subject commit, everything
    else of the admission commit), as for an ADR-era release whose approved tree is not its
    admission commit's.
    """
    verdict = cac.successor_verdict(main, version)
    gaps = [f"{version}: {reason}" for reason in verdict.reasons]
    commit = verdict.merge_commit if verdict.status == "ADMITTED" else None
    proof: dict[str, Any] = {
        "schema": EVIDENCE_SCHEMA,
        "admission_release": version,
        "decision_basis": "AdmissionDecisionPacket",
        "decision_packet": verdict.packet,
        "decision_verdict": verdict.status,
        "verifier_base": verdict.verifier_base,
        "target_authority_class": (
            "canonical_global_semantics" if commit is not None else None
        ),
        "authorized_decision_ref": (
            [verdict.authority_ref] if verdict.authority_ref is not None else []
        ),
        "admission_commit": commit,
        "admitted_semantics_tree": verdict.approved_tree,
        "candidate_revision": (
            [{"commit": verdict.subject_commit, "resolved": True}]
            if verdict.subject_commit
            else []
        ),
        "candidate_commit": verdict.subject_commit,
        "subject_commit": commit,
        "adr": None,
    }
    if commit is not None:
        if main.ref is not None:
            later = _later_commits(repo, commit, main.ref, f"{cac.RELEASES}/{version}")
            if later:
                gaps.append(
                    f"{version}: release record edited after admission: {later}"
                )
        at: cac.Tree = cac.Tree(repo, commit)
        where = "at admission commit"
        merged_tree = cac.git_out(repo, "rev-parse", f"{commit}:semantics")
        if verdict.subject_commit and verdict.approved_tree != merged_tree:
            # Candidate-first: the runtime bound the approved subject, not the merge's tree.
            proof["subject_commit"] = verdict.subject_commit
            at = _SubjectTree(
                repo,
                commit,
                verdict.subject_commit,
                _successor_adrs(repo, at, version, verdict.subject_commit),
            )
            where = (
                f"at admission commit with semantics/ of {verdict.subject_commit[:12]}"
            )
        inventory = cac.release_inventory(at, version)
        gaps += [f"{where}: {g}" for g in inventory["gaps"][:10]]
    elif not gaps:
        gaps.append(f"{version}: the packet runtime did not admit this release")
    proof["status"] = "pass" if not gaps else "fail"
    proof["gaps"] = gaps
    return proof


def release_admission(repo: Path, main: cac.Tree, version: str) -> dict[str, Any]:
    """Subject-independent admission evidence for one release on main.

    Above the cutover this is the packet runtime's evidence (``_successor_admission``); the
    ADR grammar below reads only releases at or below it.
    """
    if cac.successor(version):
        return _successor_admission(repo, main, version)
    gaps: list[str] = []
    proof: dict[str, Any] = {
        "schema": EVIDENCE_SCHEMA,
        "admission_release": version,
        "target_authority_class": None,
        "authorized_decision_ref": [],
        "admission_commit": None,
        "admitted_semantics_tree": None,
        "candidate_revision": [],
        "adr": None,
    }

    def done() -> dict[str, Any]:
        proof["status"] = "pass" if not gaps else "fail"
        proof["gaps"] = gaps
        return proof

    commit = cac.admission_commit(repo, main.ref, version)
    if commit is None:
        gaps.append(f"{version}: no commit on main flips this release to ADMITTED")
        return done()
    proof["admission_commit"] = commit
    later = _later_commits(repo, commit, main.ref, f"{cac.RELEASES}/{version}")
    at = cac.Tree(repo, commit)
    adr = cac.accepted_adr(at, version)
    # The commit whose ADR bytes are the decision record: the admission commit, or a
    # declared admission correction (`_admission_correction`). Nothing else moves.
    record_commit = commit
    if adr is None:
        correction = _admission_correction(repo, main, commit, version)
        if correction is not None and not correction["gaps"]:
            adr = correction["adr"]
            record_commit = correction["correction_commit"]
            proof["admission_correction"] = {
                k: correction[k]
                for k in (
                    "original_admission_commit",
                    "correction_commit",
                    "corrected_lines",
                    "reason",
                )
            }
            # The release record up to the correction is proven (c); only later
            # edits count against it.
            later = _later_commits(
                repo, record_commit, main.ref, f"{cac.RELEASES}/{version}"
            )
        else:
            if later:
                gaps.append(
                    f"{version}: release record edited after admission: {later}"
                )
            inventory = cac.release_inventory(at, version)
            if inventory["status"] != "pass":
                gaps += [f"at admission commit: {g}" for g in inventory["gaps"][:10]]
            if correction is not None:
                gaps += correction["gaps"]
            gaps.append(
                f"{version}: no ADR accepting exactly this version existed at the "
                f"admission commit {commit[:12]}"
            )
            return done()
    if later:
        gaps.append(f"{version}: release record edited after admission: {later}")
    proof["adr"] = adr
    adr_path = f"docs/adr/{adr}"
    record = cac.Tree(repo, record_commit)
    raw = record.read(adr_path)
    if raw is None:
        raise cac.InputError(
            f"{adr_path} listed at {record_commit[:12]} but unreadable"
        )
    # Every decision field is read from the admitted bytes. A correction is proven to
    # change only its declared shape (`_correction_shape_gaps`), so the admitted text
    # is the decision record; the corrected bytes are only hashed and compared.
    admitted_raw = at.read(adr_path) if record_commit != commit else raw
    text = (admitted_raw or b"").decode("utf-8", "replace")
    if main.read(adr_path) != raw or _later_commits(
        repo, record_commit, main.ref, adr_path
    ):
        gaps.append(
            f"{adr}: edited or removed on main after the "
            + (
                "admission correction"
                if record_commit != commit
                else "admission commit"
            )
        )
    hashes_raw = record.read(f"{cac.RELEASES}/{version}/HASHES.sha256") or b""
    hashes, _ = cac._hash_lines(hashes_raw, version)
    if hashes.get(f"./{adr_path}") != cac.sha_bytes(raw):
        gaps.append(f"{adr}: not hashed by {version} at its admission bytes")
    number = re.match(r"(ADR-\d+)", adr)
    index = (at.read("docs/adr/README.md") or b"").decode("utf-8", "replace")
    if number is None or not re.search(rf"^- {number.group(1)}:", index, re.MULTILINE):
        gaps.append(f"{adr}: not listed in docs/adr/README.md at the admission commit")
    tree_cell = _cell(text, r"Approved semantic tree")
    actual_tree = cac.git_out(repo, "rev-parse", f"{commit}:semantics")
    subject_commit: str | None = commit
    if tree_cell is None or not SHA40.search(tree_cell):
        gaps.append(f"{adr}: the subject table binds no approved semantics/ tree")
    else:
        hashes_named = SHA40.findall(tree_cell)
        approved = hashes_named[0]
        proof["admitted_semantics_tree"] = approved
        carriers: list[str] = []
        for named in hashes_named[1:]:
            if (
                cac.run_git(repo, "cat-file", "-e", f"{named}^{{commit}}").returncode
                != 0
            ):
                proof["candidate_revision"].append({"commit": named, "resolved": False})
                continue
            carries = cac.git_out(repo, "rev-parse", f"{named}:semantics") == approved
            ancestor = _is_ancestor(repo, named, commit)
            proof["candidate_revision"].append(
                {
                    "commit": named,
                    "resolved": True,
                    "carries_approved_tree": carries,
                    "ancestor_of_admission_commit": ancestor,
                }
            )
            if not carries:
                gaps.append(
                    f"{adr}: names candidate {named[:12]}, which does not carry the "
                    "approved semantics/ tree"
                )
            elif ancestor:
                carriers.append(named)
        if approved != actual_tree:
            subject_commit = _newest(repo, carriers)
            if subject_commit is None:
                gaps.append(
                    f"{adr}: approved semantics/ tree {approved[:12]} is not the admission "
                    f"commit's tree {actual_tree[:12]}, and no named candidate that is an "
                    "ancestor of the admission commit carries it"
                )
            else:
                gaps += [
                    f"{adr}: {g}"
                    for g in _successor_accounted(repo, at, version, subject_commit)
                ]
    proof["subject_commit"] = subject_commit
    if subject_commit is None or subject_commit == commit:
        inventory = cac.release_inventory(at, version)
        where = "at admission commit"
    else:
        inventory = cac.release_inventory(
            _SubjectTree(repo, commit, subject_commit), version
        )
        where = f"at admission commit with semantics/ of {subject_commit[:12]}"
    if inventory["status"] != "pass":
        gaps += [f"{where}: {g}" for g in inventory["gaps"][:10]]
    release_cell = _cell(text, r"Release")
    if release_cell is None or not _names(release_cell, version):
        gaps.append(f"{adr}: the subject table does not name release {version}")
    target_cell = _cell(text, r"Target class(?: and authority)?")
    target = re.sub(r"[*_`]", "", target_cell or "").strip().lower()
    if not target.startswith(TARGET_AUTHORITY_CLASS):
        gaps.append(
            f"{adr}: the subject table does not name the target authority class"
        )
    else:
        proof["target_authority_class"] = "canonical_global_semantics"
    refs = sorted(
        set(DECISION_REF.findall(_status_paragraph(text) + "\n" + (target_cell or "")))
    )
    proof["authorized_decision_ref"] = refs
    if not refs:
        gaps.append(f"{adr}: the decision record carries no decision reference")
    return done()


_PROOFS: dict[tuple[str, str, str], dict[str, Any]] = {}


def _admission_proof(repo: Path, main: cac.Tree, version: str) -> dict[str, Any]:
    """`release_admission` of an earlier release, memoised per repository and main commit."""
    if main.ref is None:
        return release_admission(repo, main, version)
    key = (str(repo), main.ref, version)
    if key not in _PROOFS:
        _PROOFS[key] = release_admission(repo, main, version)
    return _PROOFS[key]


def _predecessor_subject(
    repo: Path, main: cac.Tree, prior: str
) -> tuple[cac.Tree | None, str | None, str | None, list[str]]:
    """The verified approved semantic subject of an admitted predecessor.

    Returns (tree, admission commit, refusal, findings). The tree reads `semantics/` from
    the predecessor's approved subject commit and everything else from its admission
    commit. The physical admission commit's `semantics/` is never the subject when a
    successor candidate landed before the predecessor was admitted: it would carry that
    successor's unadmitted meaning as if the predecessor had admitted it.

    The predecessor is refused (F-AUD-01b) only when
      (i) its approved subject does not resolve uniquely to one commit and tree: its ADR
          binds no approved `semantics/` tree, no commit carrying that tree resolves (the
          admission commit, or the newest named candidate preceding it), or, when that is
          a candidate, a later `semantics/` change at the admission commit is not
          accounted for by a successor candidate; or
      (ii) its release inventory fails at that subject tree: the record does not cover the
          tree its ADR binds (an ADR binding the physical tree of a commit that also
          carries a successor's meaning is caught here).
    Every other gap in the predecessor's own evidence (a named candidate that does not
    carry the approved tree while the approved tree is the admission tree, a missing
    target class or decision reference) is returned as a finding and reported, never
    refused: it does not change the state the successor is measured from.
    """
    proof = _admission_proof(repo, main, prior)
    commit = proof.get("admission_commit")
    approved = proof.get("admitted_semantics_tree")
    subject_commit = proof.get("subject_commit")
    findings = [f"predecessor {prior}: {gap}" for gap in proof.get("gaps", [])]

    def refuse(reason: str) -> tuple[None, str | None, str, list[str]]:
        return None, commit, f"predecessor {prior}: {reason}", findings

    if not commit:
        return refuse("no admission commit on main")
    if not approved:
        return refuse("its decision record binds no approved semantics/ tree")
    if not subject_commit:
        return refuse(
            f"no commit carrying its approved semantics/ tree {approved[:12]} resolves"
        )
    carried = cac.run_git(repo, "rev-parse", f"{subject_commit}:semantics")
    if carried.returncode != 0 or carried.stdout.strip() != approved:
        return refuse(
            f"subject commit {subject_commit[:12]} does not carry its approved "
            f"semantics/ tree {approved[:12]}"
        )
    tree: cac.Tree
    if subject_commit == commit:
        tree = cac.Tree(repo, commit)
    else:
        unaccounted = _successor_accounted(
            repo, cac.Tree(repo, commit), prior, subject_commit
        )
        if unaccounted:
            return refuse(
                "its approved subject is not separable from its admission commit: "
                f"{unaccounted[0]}"
            )
        tree = _SubjectTree(
            repo,
            commit,
            subject_commit,
            _successor_adrs(repo, cac.Tree(repo, commit), prior, subject_commit),
        )
    inventory = cac.release_inventory(tree, prior)
    if inventory["status"] != "pass":
        return refuse(
            "its release inventory fails at its approved subject tree "
            f"{approved[:12]}: {inventory['gaps'][0] if inventory['gaps'] else 'fail'}"
        )
    return tree, commit, None, findings


def _predecessor_state(
    repo: Path, main: cac.Tree, version: str, commit: str
) -> tuple[str | None, str | None, cac.Tree | None, str | None, list[str]]:
    """The state this release's delta is measured from.

    Returns (predecessor release, its admission commit, the state tree, refusal,
    findings). The state is the verified approved semantic subject of the highest
    *admitted* release below `version` (`_predecessor_subject`), so neither an unadmitted
    candidate in between nor a successor that landed before the predecessor was admitted
    can stand in for admitted law. The admission commit is kept for decision metadata,
    ancestry and provenance only. A predecessor refused under F-AUD-01b yields a refusal,
    never a fallback; its other findings are reported.

    Only when no lower release was admitted (the first admission under this record shape,
    v3.28.0 here) is it the last commit, up to `commit`, that recorded the release directly
    below: there is no admitted subject to measure from.
    """
    older = [
        v
        for v in cac.release_versions(main)
        if cac.version_key(v) < cac.version_key(version)
    ]
    for prior in reversed(older):
        if cac.release_status(main, prior) == "ADMITTED":
            tree, prior_commit, refusal, findings = _predecessor_subject(
                repo, main, prior
            )
            return prior, prior_commit, tree, refusal, findings
    if not older:
        return None, None, None, None, []
    prior = older[-1]
    last = cac.git_out(
        repo, "log", "-1", "--format=%H", commit, "--", f"{cac.RELEASES}/{prior}"
    )
    return prior, last or None, cac.Tree(repo, last) if last else None, None, []


def _introduced(
    prior_tree: cac.Tree | None,
    subject: dict[str, list[str]],
    records: dict[str, Any],
) -> list[str]:
    """Subject record keys this release introduced: absent or different before it.

    Dependency records (`dep:`) are not identities of the subject; a changed dependency is
    a subject of its own and is caught by closure before admission.
    """
    prior_records: dict[str, Any] = {}
    if prior_tree is not None:
        prior_records = cac.registration(prior_tree, subject)["records"]
    return sorted(
        key
        for key, value in records.items()
        if not key.startswith("dep:")
        and cac.digest(prior_records.get(key)) != cac.digest(value)
    )


# F-AUD-01c (criterion iii) applies to admissions recorded after this main commit only
# (Q1 = R1): an admission at or before it keeps the status it was verified with.
CRITERION_III_AFTER = "0203266d336ec8a1b4fa89374f87d16fec74eecc"


def _criterion_iii_applies(repo: Path, commit: str) -> bool:
    known = cac.run_git(repo, "cat-file", "-e", f"{CRITERION_III_AFTER}^{{commit}}")
    return known.returncode != 0 or not _is_ancestor(repo, commit, CRITERION_III_AFTER)


def _admitted_states(
    repo: Path, main: cac.Tree, version: str
) -> list[tuple[str, cac.Tree | None, str | None]]:
    """(label, subject tree, refusal), ascending: the pre-record baseline, then the
    verified approved subject of each release admitted below `version`.

    The baseline is the state the first admitted release was measured from (the last
    commit recording the release directly below it: v3.27.0 for v3.28.0 here).
    """
    admitted = [
        v
        for v in cac.release_versions(main)
        if cac.version_key(v) < cac.version_key(version)
        and cac.release_status(main, v) == "ADMITTED"
    ]
    if not admitted:
        return []
    first = admitted[0]
    first_commit = cac.admission_commit(repo, main.ref or "HEAD", first)
    base_label, base_tree = None, None
    if first_commit:
        base_label, _, base_tree, _, _ = _predecessor_state(
            repo, main, first, first_commit
        )
    states: list[tuple[str, cac.Tree | None, str | None]] = [
        (f"baseline {base_label}" if base_label else "baseline", base_tree, None)
    ]
    for v in admitted:
        tree, _, refusal, _ = _predecessor_subject(repo, main, v)
        states.append((v, tree, refusal))
    return states


def _adr_admits(
    repo: Path,
    main: cac.Tree,
    release: str,
    key: str,
    at: cac.Tree,
    prior: cac.Tree | None,
    subject: dict[str, list[str]],
) -> bool:
    """The admitted ADR of `release`, which introduced `key`, names it.

    A release above the cutover admitted its whole approved tree by its packet: an
    identity it introduced is decided by that packet, and no ADR is read.
    """
    proof = _admission_proof(repo, main, release)
    if cac.successor(release):
        return proof.get("status") == "pass"
    commit, adr = proof.get("admission_commit"), proof.get("adr")
    if not commit or not adr:
        return False
    text = (cac.Tree(repo, commit).read(f"docs/adr/{adr}") or b"").decode(
        "utf-8", "replace"
    )
    verified = bool(
        proof.get("subject_commit") and proof.get("admitted_semantics_tree")
    )
    covered, _ = _decision_coverage(text, [key], at, prior, subject, verified)
    return key in covered


def _unadmitted_in_predecessor(
    repo: Path,
    main: cac.Tree,
    version: str,
    subject: dict[str, list[str]],
    records: dict[str, Any],
    introduced: list[str],
) -> tuple[list[str], list[str]]:
    """Criterion (iii): subject identities the predecessor carries but never admitted.

    An identity unchanged against the predecessor's subject counts as already admitted
    only when (a) its record value already existed at the pre-record baseline, or (b) the
    admitted release that introduced that value has an ADR naming it. Otherwise this
    release introduced it. Returns (identities, gaps); a gap is an identity whose
    introducing release cannot be attributed because a release on the way is refused.
    """
    states = _admitted_states(repo, main, version)
    if not states:
        return [], []
    held = [
        cac.registration(tree, subject)["records"] if tree is not None else {}
        for _, tree, _ in states
    ]
    found: list[str] = []
    gaps: list[str] = []
    for key in sorted(records):
        if key.startswith("dep:") or key in introduced:
            continue
        value = cac.digest(records[key])
        start = len(states)
        while start > 0 and cac.digest(held[start - 1].get(key)) == value:
            start -= 1
        if start == 0:
            continue  # (a) present at the baseline
        refused = [r for _, _, r in states[start - 1 :] if r]
        if refused or start == len(states):
            gaps.append(
                f"{version}: cannot attribute {key} to the admitted release that "
                f"introduced it: {refused[0] if refused else 'no admitted state'}"
            )
            continue
        label, tree, _ = states[start]
        assert tree is not None
        if not _adr_admits(repo, main, label, key, tree, states[start - 1][1], subject):
            found.append(key)
    return found, gaps


def _profiles(tree: cac.Tree | None) -> dict[str, Any]:
    if tree is None:
        return {}
    reg = cac.Registration(tree, {k: [] for k in (*cac.ITEM_KINDS, "revisions")})
    return {p.get("id"): p for p in reg.projections + reg.compositions}


def _covering_names(
    key: str, at: cac.Tree, prior_tree: cac.Tree | None, subject: dict[str, list[str]]
) -> set[str]:
    """Names whose presence in the admitted-definitions block covers one identity.

    Profiles admitted together as a pair cover each other: a composition is covered by the
    projection profile it composes only when that projection profile is new or changed in
    the same release, never by a mention of an already-admitted one. A payload schema is
    covered by its artifact id, its output schema id, or a name covering its profile. A
    ledger content change is covered by its source id or file.
    """
    kind, _, ident = key.partition(":")
    names = {ident}
    reg = cac.Registration(at, subject)
    now = _profiles(at)
    before = _profiles(prior_tree)

    def introduced(ref: str) -> bool:
        return ref in now and cac.digest(before.get(ref)) != cac.digest(now[ref])

    def profile_names(ref: str) -> set[str]:
        found = {ref}
        composes = ((now.get(ref) or {}).get("composes") or {}).get(
            "projection_profile"
        )
        if isinstance(composes, str) and introduced(composes):
            found.add(composes)
        return found

    if kind == "composition profile":
        names |= profile_names(ident)
    elif kind == "schema":
        doc = reg.schemas["docs"].get(ident) or {}
        const = cac.schema_identity(doc)
        names |= {doc.get("artifact_id"), const} - {None}
        for ref, profile in now.items():
            if (
                const is not None
                and (profile.get("output") or {}).get("schema") == const
            ):
                names |= profile_names(ref) if introduced(ref) else {ref}
    elif kind == "source_file":
        path = (reg.sources.get(ident) or {}).get("path")
        names |= {path, Path(path).name} if isinstance(path, str) else set()
    elif kind == "source_class_file":
        artifact = (reg.classes.get(ident) or {}).get("canonical_artifact")
        names |= (
            {artifact, f"semantics/{artifact}"} if isinstance(artifact, str) else set()
        )
    elif kind == "compiler_artifact":
        name = reg.compilers["files"].get(ident)
        names |= {name, f"semantics/{name}"} if isinstance(name, str) else set()
    return {n for n in names if isinstance(n, str)}


def decision_scope(
    repo: Path,
    main: cac.Tree,
    version: str,
    proof: dict[str, Any],
    subject: dict[str, list[str]],
    records: dict[str, Any],
) -> dict[str, Any]:
    """The ADR's admitted definitions name every subject identity the release introduced.

    Above the cutover the decision is the packet: the owner admitted the exact approved
    ``semantics/`` tree by its digest, and the admission commit carries that tree, so every
    identity the release introduced is decided by it. No ADR prose is read for coverage.
    """
    commit = proof["admission_commit"]
    prior, prior_commit, prior_tree, refusal, findings = _predecessor_state(
        repo, main, version, commit
    )
    if cac.successor(version):
        introduced = _introduced(prior_tree, subject, records)
        gaps = (
            [
                f"{version}: refused: {refusal}; what this release introduced cannot be measured"
            ]
            if refusal is not None
            else []
        )
        if proof.get("decision_basis") != "AdmissionDecisionPacket":
            gaps.append(f"{version}: no admitted decision packet decides this release")
        return {
            "status": "pass" if not gaps else "fail",
            "gaps": gaps,
            "decision_basis": "AdmissionDecisionPacket",
            "introduced": introduced,
            "predecessor_release": prior,
            "predecessor_admission_commit": prior_commit,
            "predecessor_findings": findings,
            "criterion_iii": "not_applicable",
            "unadmitted_in_predecessor": [],
            "decision_scope": sorted({k.partition(":")[2] for k in introduced}),
            "subject_digest": cac.digest(records),
        }
    at = cac.Tree(repo, commit)
    text = (at.read(f"docs/adr/{proof['adr']}") or b"").decode("utf-8", "replace")
    if refusal is not None:
        return {
            "status": "fail",
            "gaps": [
                (
                    f"{version}: refused: {refusal}; what this release introduced "
                    "cannot be measured"
                )
            ],
            "introduced": [],
            "predecessor_release": prior,
            "predecessor_admission_commit": prior_commit,
            "predecessor_findings": findings,
            "criterion_iii": "not_applicable",
            "unadmitted_in_predecessor": [],
            "decision_scope": [],
            "subject_digest": cac.digest(records),
        }
    introduced = _introduced(prior_tree, subject, records)
    unadmitted: list[str] = []
    attribution: list[str] = []
    criterion_iii = "not_applicable"
    if _criterion_iii_applies(repo, commit):
        criterion_iii = "applied"
        unadmitted, attribution = _unadmitted_in_predecessor(
            repo, main, version, subject, records, introduced
        )
        introduced = sorted({*introduced, *unadmitted})
    subject_commit = proof.get("subject_commit")
    verified = bool(subject_commit and proof.get("admitted_semantics_tree"))
    approved: cac.Tree = at
    if verified and subject_commit != commit:
        approved = _SubjectTree(repo, commit, subject_commit)
    covered, unresolved = _decision_coverage(
        text, introduced, approved, prior_tree, subject, verified
    )
    gaps = attribution + [
        (
            f"{proof['adr']}: {key}, which {version} introduced, is unresolved: "
            f"{unresolved[key]}"
            if key in unresolved
            else f"{proof['adr']}: its admitted definitions do not name {key}, which "
            f"{version} introduced; the decision does not cover it"
        )
        for key in introduced
        if key not in covered
    ]
    return {
        "status": "pass" if not gaps else "fail",
        "gaps": gaps,
        "introduced": introduced,
        "predecessor_release": prior,
        "predecessor_admission_commit": prior_commit,
        "predecessor_findings": findings,
        "criterion_iii": criterion_iii,
        "unadmitted_in_predecessor": unadmitted,
        "decision_scope": sorted({k.partition(":")[2] for k in introduced}),
        "subject_digest": cac.digest(records),
    }


# --------------------------------------------------------------------------- producer


_NATIVE = (
    "import json, sys\n"
    "from l9_semantic_compiler.passes.validate import schema_violations\n"
    "batch = json.load(sys.stdin)\n"
    "print(json.dumps([schema_violations(i['value'], i['schema']) for i in batch]))\n"
)


_NATIVE_STRICT = (
    "import json, sys\n"
    "from l9_semantic_compiler.engine.errors import SemanticCompilerError\n"
    "from l9_semantic_compiler.passes.schema_candidate_v2 import validate_descriptor_payload\n"
    "out = []\n"
    "for i in json.load(sys.stdin):\n"
    "    try:\n"
    "        validate_descriptor_payload(i['descriptor'], i['value'])\n"
    "        out.append([])\n"
    "    except SemanticCompilerError as exc:\n"
    "        out.append([f'{exc.code}: {exc} {exc.diagnostics}'])\n"
    "print(json.dumps(out))\n"
)


def native_strict_violations(
    compiler_src: Path, batch: list[tuple[Any, Any]]
) -> list[list[str]]:
    """The compiler's strict single-descriptor interpreter over (value, descriptor) pairs.

    A compiler that predates the source-class dispatch protocol has no such interpreter:
    the import fails and the run is unresolved, never a pass.
    """
    if not batch:
        return []
    done = subprocess.run(
        [sys.executable, "-c", _NATIVE_STRICT],
        input=json.dumps([{"value": v, "descriptor": d} for v, d in batch]),
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONPATH=str(compiler_src / "src")),
        check=False,
    )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        result = None
    if (
        done.returncode != 0
        or not isinstance(result, list)
        or len(result) != len(batch)
    ):
        raise cac.InputError(
            "the compiler's strict descriptor interpreter could not run: "
            + done.stderr.strip()[-300:]
        )
    return result


def source_class_schema_gaps(
    ref: str,
    payload: Any,
    schema: dict[str, Any],
    compiler_src: Path,
    *,
    source: tuple[Any, Any] | None,
) -> list[str]:
    """Dispatch by the verified source class (projection) or exact namespaces (composition).

    `source` is the (source class, source ref) the authority binds a projection's source
    to. For a composition it is None and every namespace is checked by its own shape.
    No field of the payload chooses the descriptor.
    """
    shapes = {
        s.get("source_class"): s
        for s in schema.get("source_shapes") or []
        if isinstance(s, dict)
    }
    if source is not None:
        cls, source_ref = source
        shape = shapes.get(cls)
        if shape is None or shape.get("source_ref") != source_ref:
            return [
                (
                    f"{ref}: source {source_ref} ({cls}) is not a source shape of its "
                    "registered output schema"
                )
            ]
        pairs = [(cls, payload, shape.get("descriptor"))]
    else:
        if not isinstance(payload, dict) or set(payload) != set(shapes):
            observed = sorted(payload) if isinstance(payload, dict) else None
            return [
                (
                    f"{ref}: payload namespaces {observed} are not exactly the "
                    f"schema's source classes {sorted(map(str, shapes))}"
                )
            ]
        pairs = [(cls, payload[cls], shapes[cls].get("descriptor")) for cls in shapes]
    results = native_strict_violations(compiler_src, [(v, d) for _, v, d in pairs])
    return [
        f"{ref}: payload schema (native strict, {cls}): {violation}"
        for (cls, _, _), found in zip(pairs, results, strict=True)
        for violation in found
    ]


def native_schema_violations(
    compiler_src: Path, batch: list[tuple[Any, Any]]
) -> list[list[str]]:
    """The compiler's own schema interpreter over (value, descriptor) pairs."""
    if not batch:
        return []
    done = subprocess.run(
        [sys.executable, "-c", _NATIVE],
        input=json.dumps([{"value": v, "schema": s} for v, s in batch]),
        capture_output=True,
        text=True,
        env=dict(os.environ, PYTHONPATH=str(compiler_src / "src")),
        check=False,
    )
    try:
        result = json.loads(done.stdout)
    except ValueError:
        result = None
    if (
        done.returncode != 0
        or not isinstance(result, list)
        or len(result) != len(batch)
    ):
        raise cac.InputError(
            "the compiler's native schema interpreter could not run: "
            + done.stderr.strip()[-300:]
        )
    return result


def strict_const_violations(value: Any, descriptor: Any, path: str = "$") -> list[str]:
    """Typed const/enum equality the native interpreter does not enforce.

    Python's `==` makes `1 == True` and `0 == False`, so a payload carrying 1 where a
    normative Boolean constant is declared passes `schema_violations`. Booleans and numbers
    are distinct here.
    """
    if not isinstance(descriptor, dict):
        return []

    def same(a: Any, b: Any) -> bool:
        return isinstance(a, bool) == isinstance(b, bool) and a == b

    found: list[str] = []
    if "const" in descriptor and not same(value, descriptor["const"]):
        found.append(f"{path}: not the typed const {descriptor['const']!r}")
    enum = descriptor.get("enum")
    if isinstance(enum, list) and not any(same(value, e) for e in enum):
        found.append(f"{path}: not a typed member of the declared enum")
    fields = descriptor.get("fields")
    if fields is None:
        fields = descriptor.get("properties")
    if isinstance(value, dict) and isinstance(fields, dict):
        for key, child in fields.items():
            if key in value and value[key] is not None:
                found += strict_const_violations(value[key], child, f"{path}.{key}")
    items = descriptor.get("items")
    if isinstance(value, list) and isinstance(items, dict):
        for index, item in enumerate(value):
            found += strict_const_violations(item, items, f"{path}[{index}]")
    return found


def _read_json(
    path: Any, what: str, gaps: list[str]
) -> tuple[dict[str, Any] | None, bytes]:
    if not isinstance(path, str) or not Path(path).is_file():
        gaps.append(f"{what}: emitted file {path} does not exist")
        return None, b""
    raw = Path(path).read_bytes()
    try:
        doc = json.loads(raw)
    except ValueError:
        gaps.append(f"{what}: {path} is not JSON")
        return None, raw
    if not isinstance(doc, dict):
        gaps.append(f"{what}: {path} is not a JSON object")
        return None, raw
    return doc, raw


def _self_digest(doc: dict[str, Any], field: str) -> str:
    return cac.digest({k: v for k, v in doc.items() if k != field})


def check_receipt(
    receipt: dict[str, Any] | None,
    what: str,
    *,
    output: dict[str, Any],
    profile: dict[str, Any],
    inputs: list[dict[str, Any]],
    stated_digest: Any = None,
) -> list[str]:
    """A receipt that binds exactly this output, profile and inputs, complete and passing."""
    if receipt is None:
        return [f"{what}: no readable receipt"]
    gaps = []
    if receipt.get("receipt_digest") != _self_digest(receipt, "receipt_digest"):
        gaps.append(f"{what}: receipt_digest does not match the receipt's bytes")
    if stated_digest is not None and receipt.get("receipt_digest") != stated_digest:
        gaps.append(
            f"{what}: receipt digest differs from the one the compiler reported"
        )
    if receipt.get("result") != "pass":
        gaps.append(f"{what}: receipt result is {receipt.get('result')}")
    basis = receipt.get("verification_basis") or {}
    if basis.get("coverage") != "complete":
        gaps.append(
            f"{what}: receipt coverage is {basis.get('coverage')}, not complete"
        )
    if basis.get("unresolved_criteria") != []:
        gaps.append(
            f"{what}: receipt unresolved_criteria is {basis.get('unresolved_criteria')}"
        )
    criteria = basis.get("criteria")
    if not isinstance(criteria, dict) or not criteria:
        gaps.append(f"{what}: receipt states no criteria")
    else:
        bad = sorted(
            k
            for k, v in criteria.items()
            if not isinstance(v, dict) or v.get("status") not in PASSING_CRITERIA
        )
        if bad:
            gaps.append(f"{what}: receipt criteria not passing: {bad}")
    if receipt.get("output") != output:
        gaps.append(f"{what}: receipt output {receipt.get('output')} is not {output}")
    if receipt.get("profile") != profile:
        gaps.append(f"{what}: receipt profile is not {profile}")
    stated = sorted(json.dumps(i, sort_keys=True) for i in receipt.get("inputs") or [])
    if stated != sorted(json.dumps(i, sort_keys=True) for i in inputs):
        gaps.append(f"{what}: receipt inputs are not exactly {inputs}")
    return gaps


class ProjectionContext:
    """Everything a projection artifact must agree with, read from the authority tree."""

    def __init__(self, tree: cac.Tree, revision: str, profile: dict[str, Any]) -> None:
        self.revision = revision
        self.profile = profile
        self.profile_digest = cac.digest(profile)
        sources, _ = cac.source_registry(tree)
        classes = cac._class_artifacts(tree)
        self.by_source: dict[str, dict[str, Any]] = {}
        for cls, spec in (profile.get("sources") or {}).items():
            rel = classes.get(cls)
            owners = [e for e in sources.values() if e.get("path") == rel]
            data = tree.read(rel) if rel else None
            if len(owners) != 1 or data is None:
                raise cac.InputError(
                    f"source class {cls} does not resolve at {tree.label()}"
                )
            self.by_source[owners[0]["id"]] = {
                "class": cls,
                "path": rel,
                "digest": "sha256:" + cac.sha_bytes(data),
                "document": cac.parse_yaml_mapping(data, rel),
                "selectors": list((spec or {}).get("selectors") or []),
            }
        # l9.selector/v2 reference_closure: the closure target is checked against the
        # selectors the producer executes, and its receipt also names the roots source.
        self.closure_gaps: list[str] = []
        self.closure_roots: str | None = None
        if cac.uses_reference_closure(profile):
            self._close_membership(tree)
        schema_id = (profile.get("output") or {}).get("schema")
        names = cac.schema_registry(tree)["consts"].get(schema_id) or []
        self.schema = (
            cac.schema_registry(tree)["docs"][names[0]] if len(names) == 1 else None
        )

    def _close_membership(self, tree: cac.Tree) -> None:
        """Expand the one reference triple l9.selector/v2 admits, as the producer executes it.

        Whether the closure resolves is the registration model's own judgement
        (`cac.Registration._reference_closure`: model registered, a contracts source roots it,
        every citation a declared global invariant owned here); any gap fails closed
        (L9-UNKNOWN-001) and no selection is computed. Otherwise the executed invariants
        selectors are the explicit ones, then one exact-id selector per cited id not already
        selected, in root order: the roots are the contracts records the same profile's
        contracts selectors select, and the edge is read from the canonical root record.
        """
        by_class = {s["class"]: (ident, s) for ident, s in self.by_source.items()}
        target = by_class.get("invariants")
        roots = by_class.get("contracts")
        sources = self.profile.get("sources") or {}
        model = _ClosureModel(tree)
        cac.Registration._reference_closure(
            model,  # type: ignore[arg-type]
            f"projection profile {self.profile.get('id')}",
            "invariants",
            target[1]["document"] if target else {},
            sources,
        )
        if target is None or roots is None:
            model.gaps.append(
                f"projection profile {self.profile.get('id')}: reference_closure needs "
                "both its invariants target and its contracts roots source"
            )
        if model.gaps:
            self.closure_gaps = model.gaps
            return
        target_source, root_source = target[1], roots[1]
        explicit = [
            s for s in target_source["selectors"] if s != cac.REFERENCE_CLOSURE_SELECTOR
        ]
        try:
            selected = cac.select_payload(
                root_source["document"], root_source["selectors"]
            )
            have = (
                cac.select_payload(target_source["document"], explicit).get(
                    "invariants"
                )
                if explicit
                else []
            )
        except cac.SelectorError as exc:
            self.closure_gaps = [f"reference_closure does not resolve: {exc}"]
            return
        canonical = {
            c.get("id"): c
            for c in root_source["document"].get("contracts") or []
            if isinstance(c, dict)
        }
        selected_ids = {r.get("id") for r in have or [] if isinstance(r, dict)}
        added: list[str] = []
        for record in selected.get("contracts") or []:
            for ref in canonical[record["id"]]["source_invariants"]:
                if ref not in selected_ids and ref not in added:
                    added.append(ref)
        target_source["selectors"] = explicit + [
            f'$.invariants[?(@.id=="{ref}")]' for ref in added
        ]
        self.closure_roots = roots[0]


class _ClosureModel:
    """The state `cac.Registration._reference_closure` reads and writes: a tree and gaps."""

    def __init__(self, tree: cac.Tree) -> None:
        self.tree = tree
        self.gaps: list[str] = []


def projection_receipt_inputs(
    ctx: ProjectionContext, source_ref: Any, revision: str
) -> list[dict[str, Any]]:
    """The receipt inputs of one projection artifact: its source, and for a reference_closure
    target also the roots source it was closed over (the producer's receipt binds both)."""
    source = ctx.by_source.get(source_ref) or {}
    inputs = [
        {
            "ref": source_ref,
            "digest": source.get("digest"),
            "revision": revision,
            "path": source.get("path"),
        }
    ]
    if ctx.closure_roots is not None and source.get("class") == "invariants":
        roots = ctx.by_source[ctx.closure_roots]
        inputs.append(
            {
                "ref": ctx.closure_roots,
                "digest": roots["digest"],
                "revision": revision,
                "path": roots["path"],
            }
        )
    return inputs


def check_projection(
    doc: dict[str, Any] | None, ctx: ProjectionContext, ref: str, compiler_src: Path
) -> list[str]:
    """One projection artifact, from its own content, against the authority tree."""
    if doc is None:
        return [f"{ref}: no readable artifact"]
    gaps = []
    profile_ref = ctx.profile.get("id")
    if doc.get("schema") != PROJECTION_ENVELOPE:
        gaps.append(f"{ref}: envelope schema is {doc.get('schema')}")
    if doc.get("projection_digest") != _self_digest(doc, "projection_digest"):
        gaps.append(f"{ref}: projection_digest does not match the artifact's content")
    if doc.get("projection_profile_ref") != profile_ref:
        gaps.append(f"{ref}: projection_profile_ref is not {profile_ref}")
    if doc.get("projection_profile_digest") != ctx.profile_digest:
        gaps.append(f"{ref}: profile digest is not the digest of {profile_ref} at HEAD")
    source = ctx.by_source.get(doc.get("source_ref"))
    if source is None or ref != f"{profile_ref}#{doc.get('source_ref')}":
        gaps.append(
            f"{ref}: source {doc.get('source_ref')} is not one this profile selects"
        )
        return gaps
    if doc.get("source_digest") != source["digest"]:
        gaps.append(
            f"{ref}: source_digest is not the digest of {source['path']} at HEAD"
        )
    payload = doc.get("payload")
    if not isinstance(payload, dict):
        return [*gaps, f"{ref}: payload is not a mapping"]
    if ctx.closure_gaps and source["class"] == "invariants":
        return [*gaps, *(f"{ref}: {g}" for g in ctx.closure_gaps)]
    try:
        expected = cac.select_payload(source["document"], source["selectors"])
    except cac.SelectorError as exc:
        return [*gaps, f"{ref}: the declared selection does not resolve: {exc}"]
    if payload != expected:
        missing = sorted(k for k in expected if k not in payload)
        extra = sorted(k for k in payload if k not in expected)
        differing = sorted(
            k for k in expected if k in payload and payload[k] != expected[k]
        )
        gaps.append(
            f"{ref}: payload is not exactly the declared selection of {source['path']} "
            f"(missing {missing}, extra {extra}, differing {differing})"
        )
    gaps += _schema_gaps(
        ref,
        payload,
        ctx.schema,
        compiler_src,
        source=(source["class"], doc.get("source_ref")),
    )
    return gaps


def _schema_gaps(
    ref: str,
    payload: Any,
    schema: Any,
    compiler_src: Path,
    *,
    source: tuple[Any, Any] | None = None,
) -> list[str]:
    if schema is None:
        return [
            f"{ref}: the profile's output schema does not resolve to one registered schema"
        ]
    if isinstance(schema, dict) and schema.get("schema") == cac.SOURCE_CLASS_SCHEMA:
        return source_class_schema_gaps(
            ref, payload, schema, compiler_src, source=source
        )
    gaps = [
        f"{ref}: payload schema: {v}" for v in strict_const_violations(payload, schema)
    ]
    gaps += [
        f"{ref}: payload schema (native): {v}"
        for v in native_schema_violations(compiler_src, [(payload, schema)])[0]
    ]
    return gaps


def check_composition(
    doc: dict[str, Any] | None,
    record: dict[str, Any],
    ref: str,
    projections: dict[str, dict[str, Any]],
    schema: Any,
    compiler_src: Path,
    classes: dict[str, str],
) -> list[str]:
    """One composed artifact against its verified components and its profile.

    `classes` maps each verified projection ref to the source class its source is bound to
    in the registry, so a component cannot relabel its own namespace.
    """
    if doc is None:
        return [f"{ref}: no readable artifact"]
    gaps = []
    if doc.get("schema") != COMPOSITION_ENVELOPE:
        gaps.append(f"{ref}: envelope schema is {doc.get('schema')}")
    if doc.get("composition_digest") != _self_digest(doc, "composition_digest"):
        gaps.append(f"{ref}: composition_digest does not match the artifact's content")
    profile = {"ref": record.get("id"), "digest": cac.digest(record)}
    if doc.get("composition_profile") != profile:
        gaps.append(
            f"{ref}: composition_profile is not {profile['ref']} at its HEAD digest"
        )
    components = doc.get("components")
    if not isinstance(components, list) or not all(
        isinstance(c, dict) for c in components
    ):
        return [*gaps, f"{ref}: components is not a list of mappings"]
    proj_refs = [c.get("projection_ref") for c in components]
    if len(set(proj_refs)) != len(proj_refs):
        gaps.append(f"{ref}: a component appears more than once")
    if set(proj_refs) != set(projections):
        gaps.append(
            f"{ref}: components {sorted(map(str, proj_refs))} are not exactly the verified "
            f"projections {sorted(projections)}"
        )
    for component in components:
        source = projections.get(component.get("projection_ref"))
        if source is None:
            continue
        for field, value in (
            ("projection_digest", source.get("projection_digest")),
            ("source_ref", source.get("source_ref")),
            ("source_digest", source.get("source_digest")),
        ):
            if field in component and component[field] != value:
                gaps.append(
                    f"{ref}: component {component['projection_ref']} {field} differs"
                )
        if component.get("projection_digest") != source.get("projection_digest"):
            gaps.append(
                f"{ref}: component {component['projection_ref']} digest differs"
            )
    if record.get("merge_strategy") != cac.NAMESPACED_MERGE:
        # A deep-merge payload cannot be recomputed independently here: fail closed.
        return [
            *gaps,
            (
                f"{ref}: only a source-class-namespaced composition can be verified "
                "independently"
            ),
        ]
    labels = [c.get("source_class") for c in components]
    if len(set(labels)) != len(labels):
        gaps.append(f"{ref}: a source class namespace is filled twice")
    expected_payload = {}
    for component in components:
        proj = component.get("projection_ref")
        true_class = classes.get(proj)
        if proj in projections and component.get("source_class") != true_class:
            gaps.append(
                f"{ref}: component {proj} claims source class "
                f"{component.get('source_class')}, but its source is bound to {true_class}"
            )
        if proj in projections and true_class is not None:
            expected_payload[true_class] = projections[proj].get("payload")
    if doc.get("payload") != expected_payload:
        gaps.append(
            f"{ref}: payload is not exactly each verified component's payload under its "
            "registered source class"
        )
    gaps += _schema_gaps(ref, doc.get("payload"), schema, compiler_src)
    return gaps


def verify_outputs(
    tree: cac.Tree,
    revision: str,
    compiler_src: Path,
    subject: dict[str, list[str]],
    run: dict[str, Any],
) -> dict[str, Any]:
    """Every artifact and receipt of one producer run, verified from its bytes."""
    gaps: list[str] = []
    reg = cac.Registration(tree, subject)
    projections_by_id = {p.get("id"): p for p in reg.projections}
    compositions_by_id = {p.get("id"): p for p in reg.compositions}
    verified: dict[str, dict[str, dict[str, Any]]] = {}
    contexts: dict[str, ProjectionContext] = {}
    for ref, outcome in run["projections"].items():
        profile = projections_by_id.get(ref)
        if profile is None or "artifacts" not in outcome:
            gaps.append(f"{ref}: no artifacts to verify")
            continue
        ctx = ProjectionContext(tree, revision, profile)
        contexts[ref] = ctx
        expected = {f"{ref}#{s}" for s in ctx.by_source}
        emitted = {a["ref"] for a in outcome["artifacts"]}
        if emitted != expected:
            gaps.append(
                f"{ref}: emitted {sorted(map(str, emitted))}, but the profile's registered "
                f"sources are {sorted(expected)}"
            )
        pinned = {
            s.get("ref"): s.get("digest")
            for s in (outcome.get("pins") or {}).get("sources", [])
        }
        verified[ref] = {}
        for art in outcome["artifacts"]:
            what = str(art["ref"])
            doc, raw = _read_json(art["path"], what, gaps)
            if (
                raw
                and "sha256:" + hashlib.sha256(raw).hexdigest() != art["content_digest"]
            ):
                gaps.append(
                    f"{what}: delivered bytes differ from the reported content_digest"
                )
            if doc is not None and doc.get("projection_digest") != art["digest"]:
                gaps.append(
                    f"{what}: reported digest is not the artifact's projection_digest"
                )
            gaps += check_projection(doc, ctx, what, compiler_src)
            if doc is None:
                continue
            source = ctx.by_source.get(doc.get("source_ref")) or {}
            if pinned.get(doc.get("source_ref")) != source.get("digest"):
                gaps.append(
                    f"{what}: compiler pinned a source digest that is not HEAD's"
                )
            receipt, _ = _read_json(art["receipt_path"], f"{what} receipt", gaps)
            gaps += check_receipt(
                receipt,
                f"{what} receipt",
                output={"ref": what, "digest": doc.get("projection_digest")},
                profile={"ref": ref, "digest": ctx.profile_digest},
                inputs=projection_receipt_inputs(ctx, doc.get("source_ref"), revision),
                stated_digest=art["receipt_digest"],
            )
            verified[ref][what] = doc
    composed: dict[str, dict[str, Any]] = {}
    for ref, outcome in run["compositions"].items():
        record = compositions_by_id.get(ref)
        if record is None or not outcome.get("artifacts"):
            gaps.append(f"{ref}: no artifacts to verify")
            continue
        components = verified.get(outcome.get("composes"), {})
        classes = _component_classes(components, contexts.get(outcome.get("composes")))
        schema_id = (record.get("output") or {}).get("schema")
        names = reg.schemas["consts"].get(schema_id) or []
        schema = reg.schemas["docs"][names[0]] if len(names) == 1 else None
        art = outcome["artifacts"][0]
        what = str(art["ref"])
        doc, raw = _read_json(art["path"], what, gaps)
        if raw and "sha256:" + hashlib.sha256(raw).hexdigest() != art["content_digest"]:
            gaps.append(
                f"{what}: delivered bytes differ from the reported content_digest"
            )
        if doc is not None and doc.get("composition_digest") != art["digest"]:
            gaps.append(
                f"{what}: reported digest is not the artifact's composition_digest"
            )
        gaps += check_composition(
            doc, record, what, components, schema, compiler_src, classes
        )
        if doc is None:
            continue
        receipt, _ = _read_json(art["receipt_path"], f"{what} receipt", gaps)
        gaps += check_receipt(
            receipt,
            f"{what} receipt",
            output={"ref": what, "digest": doc.get("composition_digest")},
            profile={"ref": ref, "digest": cac.digest(record)},
            inputs=[
                {"ref": c.get("projection_ref"), "digest": c.get("projection_digest")}
                for c in doc.get("components") or []
                if isinstance(c, dict)
            ],
            stated_digest=art["receipt_digest"],
        )
        composed[ref] = {
            "doc": doc,
            "record": record,
            "schema": schema,
            "what": what,
            "classes": classes,
        }
    controls = negative_controls(verified, contexts, composed, compiler_src)
    gaps += [
        f"negative control accepted: {name}" for name, ok in controls.items() if not ok
    ]
    return {
        "status": "pass" if not gaps else "fail",
        "gaps": gaps,
        "verified_projections": sum(len(v) for v in verified.values()),
        "verified_compositions": len(composed),
        "negative_controls": controls,
    }


def _component_classes(
    components: dict[str, dict[str, Any]], ctx: ProjectionContext | None
) -> dict[str, str]:
    """Each verified projection's source class, from the registry, not from the artifact."""
    if ctx is None:
        return {}
    return {
        ref: ctx.by_source[doc["source_ref"]]["class"]
        for ref, doc in components.items()
        if doc.get("source_ref") in ctx.by_source
    }


def _alter_first_scalar(value: Any) -> bool:
    """Change the first scalar leaf in place (depth first); False when there is none."""
    items = (
        list(value.items())
        if isinstance(value, dict)
        else list(enumerate(value))
        if isinstance(value, list)
        else []
    )
    for key, child in items:
        if isinstance(child, (dict, list)):
            if _alter_first_scalar(child):
                return True
        elif not isinstance(child, bool) and isinstance(child, (int, float)):
            value[key] = child + 1
            return True
        elif isinstance(child, str):
            value[key] = child + " (altered)"
            return True
        elif isinstance(child, bool):
            value[key] = not child
            return True
    return False


def _resealed(doc: dict[str, Any], field: str) -> dict[str, Any]:
    doc[field] = _self_digest(doc, field)
    return doc


def _drop_required_field(payload: dict[str, Any], schema: dict[str, Any]) -> bool:
    """Remove one schema-required, non-id field from the first record of a typed list."""
    for key, child in (schema.get("properties") or {}).items():
        items = child.get("items") if isinstance(child, dict) else None
        records = payload.get(key)
        if not isinstance(items, dict) or not isinstance(records, list) or not records:
            continue
        first = records[0]
        for field in items.get("required") or []:
            if field != "id" and isinstance(first, dict) and field in first:
                del first[field]
                return True
    return False


def _projection_controls(
    original: dict[str, Any], ctx: ProjectionContext
) -> list[tuple[str, dict[str, Any], str]]:
    """(name, corrupted artifact, the gap text that must reject it), one per mechanism."""
    zero = "sha256:" + "0" * 64
    controls = []
    doc = copy.deepcopy(original)
    doc["source_digest"] = zero
    controls.append(
        ("source digest", _resealed(doc, "projection_digest"), "source_digest")
    )
    doc = copy.deepcopy(original)
    doc["projection_profile_digest"] = zero
    controls.append(
        ("profile digest", _resealed(doc, "projection_digest"), "profile digest")
    )
    doc = copy.deepcopy(original)
    doc["payload"] = {**doc["payload"], "__forged__": 1}
    controls.append(("unsealed edit", doc, "projection_digest does not match"))
    root = next(
        (k for k, v in original["payload"].items() if isinstance(v, list) and v), None
    )
    if root is not None:
        doc = copy.deepcopy(original)
        doc["payload"][root] = doc["payload"][root][1:]
        controls.append(
            (
                "selected record dropped",
                _resealed(doc, "projection_digest"),
                "declared selection",
            )
        )
    doc = copy.deepcopy(original)
    if _alter_first_scalar(doc["payload"]):
        controls.append(
            (
                "selected value altered",
                _resealed(doc, "projection_digest"),
                "declared selection",
            )
        )
    if ctx.schema is not None:
        doc = copy.deepcopy(original)
        if _drop_required_field(doc["payload"], ctx.schema):
            controls.append(
                (
                    "schema required field",
                    _resealed(doc, "projection_digest"),
                    "payload schema",
                )
            )
    return controls


def _composition_controls(doc: dict[str, Any]) -> list[tuple[str, dict[str, Any], str]]:
    controls = []
    corrupted = copy.deepcopy(doc)
    corrupted["components"].append(copy.deepcopy(corrupted["components"][0]))
    controls.append(
        (
            "duplicate component",
            _resealed(corrupted, "composition_digest"),
            "more than once",
        )
    )
    if len(doc["components"]) > 1:
        corrupted = copy.deepcopy(doc)
        corrupted["components"].pop()
        controls.append(
            (
                "missing component",
                _resealed(corrupted, "composition_digest"),
                "not exactly",
            )
        )
    if len(doc["components"]) > 1:
        corrupted = copy.deepcopy(doc)
        first, second = corrupted["components"][0], corrupted["components"][1]
        first["source_class"], second["source_class"] = (
            second["source_class"],
            first["source_class"],
        )
        controls.append(
            (
                "namespace relabelled",
                _resealed(corrupted, "composition_digest"),
                "claims source class",
            )
        )
    corrupted = copy.deepcopy(doc)
    payload = corrupted.get("payload")
    if isinstance(payload, dict) and _alter_first_scalar(payload):
        controls.append(
            (
                "namespace payload altered",
                _resealed(corrupted, "composition_digest"),
                "payload is not exactly",
            )
        )
    corrupted = copy.deepcopy(doc)
    corrupted["components"][0]["projection_digest"] = "sha256:" + "0" * 64
    controls.append(
        (
            "component digest",
            _resealed(corrupted, "composition_digest"),
            "digest differs",
        )
    )
    return controls


def negative_controls(
    verified: dict[str, dict[str, dict[str, Any]]],
    contexts: dict[str, ProjectionContext],
    composed: dict[str, dict[str, Any]],
    compiler_src: Path,
) -> dict[str, bool]:
    """Corrupt one mechanism at a time, re-seal the digest, and require rejection by it.

    True means the verifier rejected the corrupted artifact through the targeted check. A
    control whose precondition is absent (no list-valued selection, one component, no
    required non-id field) is not run.
    """
    results: dict[str, bool] = {}
    for ref, docs in verified.items():
        if not docs:
            continue
        for what in sorted(docs):
            for name, corrupted, marker in _projection_controls(
                docs[what], contexts[ref]
            ):
                gaps = check_projection(corrupted, contexts[ref], what, compiler_src)
                results[f"{what}: {name}"] = any(marker in g for g in gaps)
    for ref, item in composed.items():
        composes = (item["record"].get("composes") or {}).get("projection_profile")
        components = verified.get(composes, {})
        for name, corrupted, marker in _composition_controls(item["doc"]):
            gaps = check_composition(
                corrupted,
                item["record"],
                item["what"],
                components,
                item["schema"],
                compiler_src,
                item["classes"],
            )
            results[f"{ref}: {name}"] = any(marker in g for g in gaps)
    return results


def compare_runs(first: Path, second: Path) -> dict[str, Any]:
    """Two producer runs must emit the same normative files with the same bytes.

    `requests/` is the gate's own input to each run (it names its output root), not output.
    """

    def files(root: Path) -> dict[str, str]:
        return {
            str(p.relative_to(root)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(root.rglob("*"))
            if p.is_file() and p.relative_to(root).parts[0] != "requests"
        }

    a, b = files(first), files(second)
    differing = sorted(k for k in set(a) & set(b) if a[k] != b[k])
    only_first = sorted(set(a) - set(b))
    only_second = sorted(set(b) - set(a))
    ok = bool(a) and not differing and not only_first and not only_second
    return {
        "status": "pass" if ok else "fail",
        "files": len(a),
        "differing": differing,
        "only_in_first": only_first,
        "only_in_second": only_second,
    }


# --------------------------------------------------------------------------- CLI


@cac.reuse_invocation
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--subject", type=Path, required=True)
    parser.add_argument("--release", required=True)
    parser.add_argument("--main-ref", default="origin/main")
    args = parser.parse_args(argv)
    try:
        repo = args.checkout.resolve()
        subject = cac.load_subject(args.subject)
        main_tree = cac.Tree(repo, args.main_ref)
        if args.release not in cac.release_versions(main_tree):
            raise cac.InputError(f"{args.release} is not a release on {args.main_ref}")
        proof = release_admission(repo, main_tree, args.release)
        if proof["status"] == "pass":
            at = cac.Tree(repo, proof["admission_commit"])
            reg = cac.registration(at, subject)
            if reg["status"] != "pass":
                proof["gaps"].append(
                    "the subject is not registered at the admission commit"
                )
            else:
                proof["gaps"] += subject_untouched(repo, proof, subject)
                scope = decision_scope(
                    repo, main_tree, args.release, proof, subject, reg["records"]
                )
                proof["decision_scope"] = scope
                proof["subject_digest"] = scope["subject_digest"]
                proof["gaps"] += scope["gaps"]
            proof["status"] = "pass" if not proof["gaps"] else "fail"
    except cac.InputError as exc:
        print(
            json.dumps(
                {"schema": EVIDENCE_SCHEMA, "status": "UNRESOLVED", "reason": str(exc)}
            )
        )
        return 2
    print(json.dumps(proof, indent=2, sort_keys=True))
    return 0 if proof["status"] == "pass" else 1


if __name__ == "__main__":
    sys.exit(main())
