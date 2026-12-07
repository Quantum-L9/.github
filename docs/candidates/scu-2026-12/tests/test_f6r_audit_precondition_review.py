"""Independent audit checks for the F6 precondition review (campaign
scu-2026-12, Quantum-L9/.github#314).

Contributed by the auditor of Quantum-L9/.github#314 (L9-AUDIT-001). These are
verification criteria for docs/candidates/scu-2026-12/F6-precondition-review.md
and the revised F6 candidate, never product implementation. The producer
resolves a failure only by correcting the candidate evidence until the check
passes; the checks must not be weakened, skipped or deleted.

Ground truth comes from files at the candidate's declared authority revision
(``git show``), never from the candidate's own claims.

    python3 -m unittest discover -s docs/candidates/scu-2026-12/tests -v
"""

import re
import subprocess
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
LANE = ROOT / "docs/candidates/scu-2026-12"
REVIEW = LANE / "F6-precondition-review.md"
CANDIDATE = LANE / "F6-architecture-patterns-successor.candidate.yaml"
DRAFT = "docs/candidates/scu-2026-12/F6-architecture-patterns-successor.candidate.yaml"
EXACT_ID = re.compile(r'^\$\.patterns\[\?\(@\.id=="[^"]+"\)\]$')


def authority_sha():
    sha = yaml.safe_load(CANDIDATE.read_text(encoding="utf-8"))["authority_revision"]
    if not re.fullmatch(r"[0-9a-f]{40}", str(sha)):
        raise AssertionError("revised F6 candidate declares no 40-hex authority_revision")
    return sha


def show(path):
    try:
        return subprocess.run(
            ["git", "-C", str(ROOT), "show", f"{authority_sha()}:{path}"],
            check=True, capture_output=True, text=True,
        ).stdout
    except (OSError, subprocess.CalledProcessError) as exc:  # fail closed
        raise AssertionError(f"git show {path} at the authority revision failed: {exc}") from exc


def flat(path):
    return re.sub(r"\s+", " ", path.read_text(encoding="utf-8"))


class F6PreconditionReview(unittest.TestCase):
    def test_wildcard_pattern_profile_count_claims_are_true(self):
        """Every stated number of projection profiles that select
        `$.patterns` / `$.patterns[*].<field>` (wildcard, not exact id) equals
        the count at the authority revision."""
        profiles = yaml.safe_load(show("semantics/projection_profiles.yaml"))["projection_profiles"]
        profiles = profiles["items"] if isinstance(profiles, dict) else profiles
        wildcard = {
            p["id"]
            for p in profiles
            for s in (p.get("sources", {}).get("architecture_patterns", {}) or {}).get("selectors", [])
            if str(s).startswith("$.patterns") and not EXACT_ID.match(str(s))
        }
        truth = len(wildcard)
        patterns = [
            re.compile(r"\b(\d+) wildcard profiles\b"),
            re.compile(r"\b(\d+) projection profiles select \$\.patterns\b"),
        ]
        for path in (REVIEW, CANDIDATE):
            text = flat(path)
            for pat in patterns:
                for m in pat.finditer(text):
                    with self.subTest(file=path.name, phrase=m.group(0)):
                        self.assertEqual(
                            int(m.group(1)), truth,
                            f"{path.name}: '{m.group(0)}' but {truth} profiles select patterns by wildcard: "
                            + ", ".join(sorted(wildcard)),
                        )

    def test_dropped_successor_forbidden_entries_were_draft_forbidden_entries(self):
        """Each entry the review lists as a wrong draft `forbidden` entry of a
        dropped successor must be a `forbidden` entry of that pattern in the
        first-draft candidate at the authority revision."""
        text = REVIEW.read_text(encoding="utf-8")
        m = re.search(r"Among the dropped successors, .*?forbidden entries.*?\n\n(.*?)\n\n", text, re.S)
        if m is None:
            return  # the claim is no longer made
        draft = yaml.safe_load(show(DRAFT))
        forbidden = {
            d["pattern"].removeprefix("l9.pattern/").rsplit("@", 1)[0]: {e["entry"] for e in d.get("forbidden", [])}
            for d in draft["derivations"]
        }
        bullets = re.findall(r"^- ([a-z0-9-]+): `([a-z0-9_]+)`", m.group(1), re.M)
        self.assertTrue(bullets, "the listed entries could not be parsed")
        for name, entry in bullets:
            with self.subTest(pattern=name, entry=entry):
                self.assertIn(
                    entry, forbidden.get(name, set()),
                    f"`{entry}` is not a draft forbidden entry of {name}",
                )


if __name__ == "__main__":
    unittest.main()
