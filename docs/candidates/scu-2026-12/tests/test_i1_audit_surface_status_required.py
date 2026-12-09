"""Auditor check (Quantum-L9/.github#324, identity-assurance surface-status lifecycle, RC-045).

The two identity-assurance @1 payload schemas are subject items of the admitted v3.48.0
release (ADR-045, semantic tree 13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3), so the
surface-status lifecycle may not be expressed by revising them in place (Foundation audit
F-AUD-02). It is carried by the admitted successor pair identity-assurance@2 (ADR-032),
whose schemas type surfaces[].status as a string; presence and the value set of a status
stay owned by the canonical source (RC-014). This test pins three things with the
repository's own validator, not a hand-rolled one:

1. both @1 schemas hash to their approved bytes, read from the git object store when the
   approved subject tree is present;
2. the consumer resolves to @2 and every registered surface passes the @2 descriptor;
3. dropping a surface status at the source is still rejected, so the successor's open
   string does not make a status optional.

Fails closed: the validator missing is an error, not a skip.
"""

import copy
import hashlib
import importlib.util
import subprocess
import sys
import unittest
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[4]
APPROVED_TREE = "13fc1cf1ac2d386bf567c9322fe45efa6f9c9db3"


def _load(name, path):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def _docs():
    return {
        f"semantics/{p.name}": yaml.safe_load(p.read_text())
        for p in sorted((ROOT / "semantics").glob("*.yaml"))
    }


def _v1_sha256(vs):
    return {path: vs.sha256_file(ROOT / path) for path in vs.IA_V1_APPROVED_SHA256}


class IdentityAssuranceLifecycleUsesTheSuccessor(unittest.TestCase):
    def test_predecessor_bytes_are_the_approved_bytes(self):
        vs = _load("validate_semantics_i1a", "scripts/validate-semantics.py")
        self.assertEqual(_v1_sha256(vs), vs.IA_V1_APPROVED_SHA256)
        for path, pinned in vs.IA_V1_APPROVED_SHA256.items():
            name = path.split("/", 1)[1]
            blob = subprocess.run(
                ["git", "-C", str(ROOT), "cat-file", "blob", f"{APPROVED_TREE}:{name}"],
                capture_output=True,
                check=False,
            )
            if blob.returncode != 0:
                # A shallow clone without the approved tree cannot cross-check the pin;
                # the pin itself is still enforced above.
                continue
            with self.subTest(path=path):
                self.assertEqual(hashlib.sha256(blob.stdout).hexdigest(), pinned)

    def test_rc045_baseline_passes_and_binds_the_successor(self):
        vs = _load("validate_semantics_i1b", "scripts/validate-semantics.py")
        docs = _docs()
        report = vs.Report()
        vs._evaluate_rc045(copy.deepcopy(docs), _v1_sha256(vs), report)
        self.assertEqual(report.failures, [], "RC-045 baseline must pass")
        surfaces = docs[vs.SURFACE_REGISTRY_PATH]["surfaces"]
        self.assertTrue(
            {"retired", "superseded"} <= {s.get("status") for s in surfaces},
            "the positive witness must include retired and superseded surfaces",
        )

    def test_rc045_rejects_a_surface_without_status(self):
        vs = _load("validate_semantics_i1c", "scripts/validate-semantics.py")
        docs = _docs()
        d = copy.deepcopy(docs)
        d[vs.SURFACE_REGISTRY_PATH]["surfaces"][0].pop("status")
        probe = vs.Report()
        vs._evaluate_rc045(d, _v1_sha256(vs), probe)
        self.assertTrue(probe.failures, "RC-045 accepted a surface with no status")

    def test_rc045_rejects_an_in_place_predecessor_revision(self):
        vs = _load("validate_semantics_i1d", "scripts/validate-semantics.py")
        docs = _docs()
        for path in vs.IA_V1_APPROVED_SHA256:
            with self.subTest(path=path):
                probe = vs.Report()
                vs._evaluate_rc045(
                    copy.deepcopy(docs), {**_v1_sha256(vs), path: "0" * 64}, probe
                )
                self.assertTrue(probe.failures, f"RC-045 accepted a revised {path}")


if __name__ == "__main__":
    unittest.main()
