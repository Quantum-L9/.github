"""The downstream verifier evaluates an l9.selector/v2 reference_closure profile.

ADR-046 ("Prerequisites for activation"): the admission gate's downstream verifier must learn
`reference_closure` and the closure root-source input; until then its downstream rung reports
`fail` for `l9.projection/auditor-execution@2` even after admission. These tests run the
verifier's own projection checks against the real registry at the checkout, with an artifact
and receipt inputs built the way the producer builds them (one hop from the contracts the same
profile selects, explicit selectors kept, the roots source recorded as a second receipt
input), and require both to verify, and every corruption of the closure to be rejected.
"""

from __future__ import annotations

import copy
import hashlib
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))

import check_admission_closure as cac
import verify_admission_evidence as vae

REPO_ROOT = Path(__file__).resolve().parents[4]
PROFILE = "l9.projection/auditor-execution@2"
# ADR-046: the auditor-execution@2 closure reaches 23 invariants.
ADR_046_MEMBERS = 23
COMPILER_SRC = REPO_ROOT / "__no_compiler__"


def _canonical(doc):
    return json.dumps(doc, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _seal(doc, field):
    body = {k: v for k, v in doc.items() if k != field}
    digest = hashlib.sha256(_canonical(body).encode()).hexdigest()
    return {**body, field: "sha256:" + digest}


def _profile(tree):
    doc = tree.yaml_or_empty("semantics/projection_profiles.yaml")
    found = [
        p
        for p in doc.get("projection_profiles") or doc.get("profiles") or []
        if isinstance(p, dict) and p.get("id") == PROFILE
    ]
    return found[0] if len(found) == 1 else None


def _expected_members(tree, profile):
    """One hop, written out independently of the verifier, in ledger order."""
    contracts = tree.yaml_or_empty("semantics/contracts.yaml")["contracts"]
    invariants = tree.yaml_or_empty("semantics/invariants.yaml")["invariants"]
    roots = {s.split('"')[1] for s in profile["sources"]["contracts"]["selectors"]}
    wanted = {
        s.split('"')[1]
        for s in profile["sources"]["invariants"]["selectors"]
        if s != cac.REFERENCE_CLOSURE_SELECTOR
    }
    for contract in contracts:
        if contract["id"] in roots:
            wanted |= set(contract["source_invariants"])
    return [i for i in invariants if i["id"] in wanted]


class DownstreamReferenceClosure(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = cac.Tree(REPO_ROOT)
        cls.profile = _profile(cls.tree)
        assert cls.profile is not None, f"{PROFILE} is not registered once"
        cls.ctx = vae.ProjectionContext(cls.tree, "WORKTREE", cls.profile)
        cls.source = next(
            (k, v) for k, v in cls.ctx.by_source.items() if v["class"] == "invariants"
        )
        cls.roots = next(
            (k, v) for k, v in cls.ctx.by_source.items() if v["class"] == "contracts"
        )

    def artifact(self, payload=None, ctx=None):
        ctx = ctx or self.ctx
        sid = next(k for k, v in ctx.by_source.items() if v["class"] == "invariants")
        members = _expected_members(self.tree, self.profile)
        doc = {
            "schema": vae.PROJECTION_ENVELOPE,
            "projection_profile_ref": PROFILE,
            "projection_profile_digest": ctx.profile_digest,
            "source_ref": sid,
            "source_digest": ctx.by_source[sid]["digest"],
            "payload": payload if payload is not None else {"invariants": members},
        }
        return _seal(doc, "projection_digest")

    def selection_gaps(self, doc, ctx=None):
        # Selection and the closure are under test. The payload-schema interpreter needs the
        # producer checkout, so the schema is withheld here and only its own gap is dropped;
        # the producer run (--require downstream) exercises the schema with the real compiler.
        ctx = copy.copy(ctx or self.ctx)
        ctx.schema = None
        ref = f"{PROFILE}#{doc['source_ref']}"
        gaps = vae.check_projection(doc, ctx, ref, COMPILER_SRC)
        return [g for g in gaps if "output schema does not resolve" not in g]

    def test_closure_payload_is_the_declared_selection(self):
        doc = self.artifact()
        self.assertEqual(len(doc["payload"]["invariants"]), ADR_046_MEMBERS)
        self.assertEqual(self.selection_gaps(doc), [])

    def test_effective_selectors_are_explicit_then_exact_ids(self):
        _, source = self.source
        explicit = [
            s
            for s in self.profile["sources"]["invariants"]["selectors"]
            if s != cac.REFERENCE_CLOSURE_SELECTOR
        ]
        self.assertEqual(source["selectors"][: len(explicit)], explicit)
        self.assertNotIn(cac.REFERENCE_CLOSURE_SELECTOR, source["selectors"])
        self.assertEqual(len(source["selectors"]), ADR_046_MEMBERS)

    def test_dropped_member_is_rejected(self):
        members = _expected_members(self.tree, self.profile)[1:]
        gaps = self.selection_gaps(self.artifact({"invariants": members}))
        self.assertTrue(any("declared selection" in g for g in gaps), gaps)

    def test_extra_member_is_rejected(self):
        invariants = self.tree.yaml_or_empty("semantics/invariants.yaml")["invariants"]
        wanted = {m["id"] for m in _expected_members(self.tree, self.profile)}
        extra = next(i for i in invariants if i["id"] not in wanted)
        members = [i for i in invariants if i["id"] in wanted | {extra["id"]}]
        gaps = self.selection_gaps(self.artifact({"invariants": members}))
        self.assertTrue(any("declared selection" in g for g in gaps), gaps)

    def test_receipt_inputs_name_the_closure_root_source(self):
        sid, source = self.source
        rid, roots = self.roots

        def one(ref, src):
            return {
                "ref": ref,
                "digest": src["digest"],
                "revision": "WORKTREE",
                "path": src["path"],
            }

        self.assertEqual(
            vae.projection_receipt_inputs(self.ctx, sid, "WORKTREE"),
            [one(sid, source), one(rid, roots)],
        )
        self.assertEqual(
            vae.projection_receipt_inputs(self.ctx, rid, "WORKTREE"), [one(rid, roots)]
        )

    def test_unresolvable_closure_fails_closed(self):
        broken = copy.deepcopy(self.profile)
        broken["sources"].pop("contracts")
        ctx = vae.ProjectionContext(self.tree, "WORKTREE", broken)
        gaps = self.selection_gaps(self.artifact(ctx=ctx), ctx)
        self.assertTrue(any("reference_closure" in g for g in gaps), gaps)


if __name__ == "__main__":
    unittest.main()
