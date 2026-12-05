"""Independent audit checks for lane F0 (campaign scu-2026-12): Foundation census.

Contributed by the auditor of Quantum-L9/.github#310 (L9-AUDIT-001). These are
verification criteria for docs/candidates/scu-2026-12/F0-foundation-census.md,
never product implementation. The producer resolves a failure only by
correcting the census until the check passes; the checks must not be weakened,
skipped or deleted.

Ground truth is recomputed from the canonical ledgers at the census's own
declared authority revision (read with ``git show <sha>:<path>``), so the
criteria do not derive from the census. Run:

    python3 -m unittest discover -s docs/candidates/scu-2026-12/tests -v
"""

import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
CENSUS = ROOT / "docs/candidates/scu-2026-12/F0-foundation-census.md"
COLLECTIONS = ("invariants", "contracts")


def census_text():
    return CENSUS.read_text(encoding="utf-8")


def authority_sha(text):
    m = re.search(r"\*\*Authority revision:\*\*.*?`([0-9a-f]{40})`", text, re.DOTALL)
    if not m:
        raise AssertionError("census declares no 40-hex authority revision")
    return m.group(1)


def at_rev(sha, rel):
    try:
        out = subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{sha}:{rel}"],
            check=True,
            capture_output=True,
            text=True,
        )
    except (OSError, subprocess.CalledProcessError) as exc:  # fail closed
        raise AssertionError(f"cannot read {rel} at {sha}: {exc}") from exc
    return out.stdout


def ls_at_rev(sha, pattern):
    out = subprocess.run(
        ["git", "-C", str(ROOT), "ls-tree", "--name-only", sha, "semantics/"],
        check=True,
        capture_output=True,
        text=True,
    ).stdout.split()
    return sorted(p for p in out if re.fullmatch(pattern, p))


class Ledgers:
    def __init__(self, sha):
        self.sha = sha
        self.profiles = yaml.safe_load(
            at_rev(sha, "semantics/projection_profiles.yaml")
        )["projection_profiles"]
        self.contracts = yaml.safe_load(at_rev(sha, "semantics/contracts.yaml"))[
            "contracts"
        ]
        self.invariants = yaml.safe_load(at_rev(sha, "semantics/invariants.yaml"))[
            "invariants"
        ]
        self.ids = {r["id"] for r in self.contracts} | {
            r["id"] for r in self.invariants
        }

    def _records(self, coll):
        return self.contracts if coll == "contracts" else self.invariants

    def selected(self, profile, coll):
        """(selected ids, whether whole records / source_invariants reach the payload)."""
        sels = (profile.get("sources", {}).get(coll) or {}).get("selectors") or []
        recs = self._records(coll)
        out, carries = set(), False
        for s in sels:
            m = re.fullmatch(r'\$\.%s\[\?\(@\.id=="([^"]+)"\)\]' % coll, s)
            if m:
                out.add(m.group(1))
                carries = True
                continue
            if s in (f"$.{coll}", f"$.{coll}[*]"):
                out |= {r["id"] for r in recs}
                carries = True
                continue
            m = re.fullmatch(r'\$\.%s\[\?\(@\.scope=="([^"]+)"\)\]' % coll, s)
            if m:
                out |= {r["id"] for r in recs if r.get("scope") == m.group(1)}
                carries = True
                continue
            m = re.fullmatch(r"\$\.%s\[\*\]\.(\w+)" % coll, s)
            if m:
                out |= {r["id"] for r in recs}
                carries = carries or m.group(1) == "source_invariants"
        return out, carries

    def closure_relation(self):
        """profile id -> (relation, missing invariants) for every profile whose
        payload carries contract source_invariants."""
        cmap = {c["id"]: c for c in self.contracts}
        rel = {}
        for p in self.profiles:
            cs, carries = self.selected(p, "contracts")
            if not cs or not carries:
                continue
            inv, _ = self.selected(p, "invariants")
            clos = set().union(*(set(cmap[c].get("source_invariants", [])) for c in cs))
            if not inv:
                rel[p["id"]] = ("no_invariants", set())
            elif not clos <= inv:
                rel[p["id"]] = ("not_closed", clos - inv)
            elif inv == clos:
                rel[p["id"]] = ("equal", set())
            else:
                rel[p["id"]] = ("superset", set())
        return rel


def id_pins(text):
    """Every enum/const whose values are all invariant/contract ids, with its key path."""
    found = []

    def walk(node, path):
        if isinstance(node, yaml.MappingNode):
            for k, v in node.value:
                if k.value in ("enum", "const"):
                    vals = (
                        [x.value for x in v.value]
                        if isinstance(v, yaml.SequenceNode)
                        else [v.value]
                    )
                    found.append((k.start_mark.line + 1, vals, tuple(path)))
                walk(v, path + [k.value])
        elif isinstance(node, yaml.SequenceNode):
            for x in node.value:
                walk(x, path)

    walk(yaml.compose(text), [])
    return found


def short(pid):
    return pid.split("/", 1)[1]


def expand_refs(fragment):
    """`name@1/@2` -> {name@1, name@2}; plain `name@1` -> {name@1}."""
    out = set()
    for m in re.finditer(r"`([a-z0-9-]+)@(\d+)((?:/@\d+)*)`", fragment):
        out.add(f"{m.group(1)}@{m.group(2)}")
        for v in re.findall(r"@(\d+)", m.group(3)):
            out.add(f"{m.group(1)}@{v}")
    return out


def table_row(text, label_regex):
    for line in text.splitlines():
        if line.startswith("|") and re.search(label_regex, line.split("|")[1]):
            return line
    raise AssertionError(f"census has no closure-table row matching {label_regex!r}")


def section(text, start_regex, end_regex):
    m = re.search(start_regex + r"(.*?)(?=" + end_regex + ")", text, re.DOTALL)
    if not m:
        raise AssertionError(f"census section {start_regex!r} not found")
    return m.group(1)


class F0AuditCensus(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.text = census_text()
        cls.sha = authority_sha(cls.text)
        cls.led = Ledgers(cls.sha)
        cls.rel = cls.led.closure_relation()

    # ---- F0-1 ---------------------------------------------------------------

    def _pin_counts(self):
        membership = record = 0
        for f in ls_at_rev(self.sha, r"semantics/.*\.schema\.yaml"):
            for _line, vals, path in id_pins(at_rev(self.sha, f)):
                if not vals or not all(
                    isinstance(v, str) and v in self.led.ids for v in vals
                ):
                    continue
                if (
                    len(path) >= 4
                    and path[-4] in COLLECTIONS
                    and path[-3:] == ("items", "properties", "id")
                ):
                    membership += 1
                else:
                    record += 1
        return membership, record

    def test_f0_1_record_content_pin_count_is_the_true_count(self):
        """Every count the census gives for record-content id pins equals the
        number of id-valued enum/const pins that are not collection-membership
        pins at the authority revision."""
        membership, record = self._pin_counts()
        self.assertEqual(membership, 48, "precondition: 48 membership pins")
        stated = [
            int(n) for n in re.findall(r"Record-content id pins \((\d+)\)", self.text)
        ]
        stated += [
            int(n) for n in re.findall(r"A further (\d+) `enum`/`const`", self.text)
        ]
        stated += [
            int(n)
            for n in re.findall(r"The (\d+) UNKNOWN record-content pins", self.text)
        ]
        self.assertTrue(stated, "census states no record-content pin count")
        for n in stated:
            self.assertEqual(
                n,
                record,
                f"census states {n} record-content pins; {self.sha[:7]} has {record}",
            )

    def test_f0_1_identity_assurance_v2_occurrence_claim(self):
        """The census's count of enum/const/min_items keys in the
        identity-assurance _v2 schema equals the real key count."""
        words = {"no": 0, "zero": 0, "one": 1, "two": 2, "three": 3}
        body = at_rev(
            self.sha, "semantics/identity_assurance_projection_v2.schema.yaml"
        )
        real = len(
            re.findall(r"^\s*(?:-\s*)?(?:enum|const|min_items)\s*:", body, re.MULTILINE)
        )
        for m in re.finditer(
            r"The whole file has (\w+) `enum`/`const`/`min_items` occurrence", self.text
        ):
            claimed = words.get(m.group(1).lower(), m.group(1))
            self.assertEqual(
                claimed, real, f"census claims {m.group(1)!r}; the file has {real}"
            )

    # ---- F0-3 ---------------------------------------------------------------

    def test_f0_3_every_not_closed_profile_is_reported(self):
        """Every profile whose payload carries contract source_invariants it does
        not select (any selector form, not only exact ids) is named, with its
        missing invariants, in the closure table's not-closed row, in the
        Summary F0-3 cell and in F0-6 item 1."""
        not_closed = {p: miss for p, (r, miss) in self.rel.items() if r == "not_closed"}
        self.assertIn("l9.projection/contracts-conformance@1", not_closed)  # F114-1
        row = table_row(self.text, r"not closed")
        summary = table_row(self.text, r"^\s*F0-3\s*$")
        item1 = section(
            self.text, r"1\. \*\*Bounded reference-closure operation\*\*", r"\n2\. "
        )
        for pid, missing in sorted(not_closed.items()):
            for where, frag in (
                ("not-closed row", row),
                ("Summary F0-3", summary),
                ("F0-6 item 1", item1),
            ):
                self.assertIn(
                    f"`{short(pid)}`", frag, f"{short(pid)} missing from {where}"
                )
            for inv in sorted(missing):
                self.assertIn(
                    inv, row, f"{short(pid)} missing invariant {inv} not named"
                )

    def test_f0_3_closure_table_rows_classify_correctly(self):
        """No profile is listed in a closure-table row whose relation it does
        not have at the authority revision."""
        rows = {
            "equal": table_row(self.text, r"selection \*\*=\*\* closure"),
            "superset": table_row(self.text, r"selection \*\*⊋\*\* closure"),
            "not_closed": table_row(self.text, r"not closed"),
            "no_invariants": table_row(
                self.text, r"selects contracts but no invariants"
            ),
        }
        by_short = {short(p): r for p, (r, _m) in self.rel.items()}
        for relation, row in rows.items():
            for name in expand_refs(row.split("|")[2]):
                self.assertIn(name, by_short, f"{name} carries no contract closure")
                self.assertEqual(
                    by_short[name],
                    relation,
                    f"{name} listed as {relation}, is {by_short[name]}",
                )

    def test_f0_3_explicit_root_profile_count_matches_its_row(self):
        """The stated number of profiles carrying explicit invariant roots
        equals the number of profiles the ⊋ row lists."""
        row = table_row(self.text, r"selection \*\*⊋\*\* closure")
        listed = expand_refs(row.split("|")[2])
        m = re.search(
            r"explicit\s+invariant roots are real, since (\d+) profiles carry them",
            self.text,
        )
        if m:
            self.assertEqual(
                int(m.group(1)), len(listed), f"row lists {sorted(listed)}"
            )

    # ---- F0-5 ---------------------------------------------------------------

    def test_f0_5_view_name_search_claim_is_true(self):
        """The census may say a search of semantics/ for each inline view name
        finds no reference outside the ledger only if that is literally true.
        Only distinctive identifiers (names containing an underscore) are
        searched, so an ordinary English word such as `conformance` is not
        counted against the claim."""
        claim = "finds no reference outside the ledger"
        if claim not in self.text:
            return
        views = yaml.safe_load(
            at_rev(self.sha, "semantics/architecture_patterns.yaml")
        )["projection_profiles"]
        hits = {}
        for f in ls_at_rev(self.sha, r"semantics/.*\.ya?ml"):
            if f == "semantics/architecture_patterns.yaml":
                continue
            body = at_rev(self.sha, f)
            for v in views:
                if "_" in v and re.search(r"\b%s\b" % re.escape(v), body):
                    hits.setdefault(v, []).append(f)
        self.assertFalse(
            hits, f"census says {claim!r}, but view names occur elsewhere: {hits}"
        )


if __name__ == "__main__":
    unittest.main()
