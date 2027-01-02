from __future__ import annotations

import copy
import importlib.util
import sys
import tempfile
import unittest
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent
VALIDATOR_PATH = ROOT / "validate_org_policy.py"

SPEC = importlib.util.spec_from_file_location("validate_org_policy", VALIDATOR_PATH)
assert SPEC is not None
assert SPEC.loader is not None
validator = importlib.util.module_from_spec(SPEC)
# Register before exec_module so dataclasses can resolve the module for
# annotations evaluated under `from __future__ import annotations`.
sys.modules[SPEC.name] = validator
SPEC.loader.exec_module(validator)


class PolicyValidationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.policy = validator.load_yaml(ROOT / "ORG_INVARIANTS.yaml")
        cls.assertions = validator.load_yaml(ROOT / "ASSERTION_TYPES.yaml")
        cls.registered = validator.assertion_versions(cls.assertions, [])

    def validate(self, policy: Any) -> list[Any]:
        findings: list[Any] = []
        validator.validate_policy(policy, self.registered, findings)
        return findings

    def codes(self, findings: list[Any]) -> set[str]:
        return {finding.code for finding in findings}

    def test_repository_policy_passes(self) -> None:
        findings = validator.run_validation(ROOT)
        self.assertEqual([], findings)

    def test_the_only_standing_bypass_is_the_recorded_one(self) -> None:
        bypass = self.policy["bypass_policy"]
        self.assertEqual("denied", bypass["default"])
        self.assertEqual("PT4H", bypass["maximum_duration"])
        self.assertIn("agent_actor", bypass["invalid_conditions"])
        entries = [
            (e["ruleset_id"], e["actor_type"], e["bypass_mode"], e["agent_use"])
            for e in bypass["standing_entries"]
        ]
        self.assertEqual(
            [(21895545, "OrganizationAdmin", "always", "forbidden")], entries
        )
        for entry in bypass["standing_entries"]:
            self.assertNotIn("agent_actor", entry["waived_break_glass_conditions"])
            # The entry is for the operator alone, and says who it excludes.
            self.assertTrue(entry["permitted_human"].startswith("The operator only"))
            self.assertIn(
                "any other organization administrator", entry["does_not_permit"]
            )
            self.assertIn("any agent, App or automation", entry["does_not_permit"])

    def test_duplicate_invariant_id_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["invariants"].append(copy.deepcopy(policy["invariants"][0]))
        findings = self.validate(policy)
        self.assertIn("INVARIANT_ID_DUPLICATE", self.codes(findings))

    def test_unknown_assertion_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        target = policy["invariants"][0]
        target["assertion"] = {
            "type": "unregistered_assertion",
            "version": 1,
        }
        findings = self.validate(policy)
        self.assertIn("ASSERTION_REFERENCE_UNRESOLVED", self.codes(findings))

    def test_unsupported_assertion_version_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        target = policy["invariants"][0]
        existing = target.get("assertion")
        if not isinstance(existing, dict):
            existing = {
                "type": "repository_owner",
                "version": 1,
            }
            target["assertion"] = existing
        existing["version"] = 999
        findings = self.validate(policy)
        self.assertIn("ASSERTION_REFERENCE_UNRESOLVED", self.codes(findings))

    def test_invalid_policy_state_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["invariants"][0]["policy_state"] = "finished"
        findings = self.validate(policy)
        self.assertIn("INVARIANT_POLICY_STATE_INVALID", self.codes(findings))

    def test_invalid_enforcement_state_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["invariants"][0]["assurance"] = {
            "effective_enforcement_state": "magical"
        }
        findings = self.validate(policy)
        self.assertIn("ASSURANCE_ENFORCEMENT_STATE_INVALID", self.codes(findings))

    def test_critical_invariant_requires_violation(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["invariants"][0]["severity"] = "critical"
        policy["invariants"][0].pop("violation", None)
        findings = self.validate(policy)
        self.assertIn("CRITICAL_VIOLATION_MISSING", self.codes(findings))

    def test_blocking_control_without_evidence_fails(self) -> None:
        policy = copy.deepcopy(self.policy)
        policy["control_registry"] = [
            {
                "id": "L9-CTRL-999",
                "title": "Invalid blocking claim",
                "implementation_state": "implemented",
                "enforcement_state": "blocking",
                "covers": [policy["invariants"][0]["id"]],
                "evidence": [],
            }
        ]
        findings = self.validate(policy)
        codes = self.codes(findings)
        self.assertIn("FALSE_BLOCKING_CLAIM", codes)
        self.assertIn("FALSE_BLOCKING_IMPLEMENTATION_STATE", codes)

    def test_duplicate_yaml_key_is_rejected(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "duplicate.yaml"
            path.write_text("a: 1\na: 2\n", encoding="utf-8")
            with self.assertRaises(ValueError):
                validator.load_yaml(path)

    def test_release_schema_requires_full_commit(self) -> None:
        schema = validator.load_yaml(ROOT / "POLICY_RELEASE.schema.yaml")
        findings: list[Any] = []
        validator.validate_release_schema(schema, findings)
        self.assertEqual([], findings)

    def test_release_schema_rejects_optional_signature(self) -> None:
        schema = validator.load_yaml(ROOT / "POLICY_RELEASE.schema.yaml")
        weakened = copy.deepcopy(schema)
        weakened["required"] = [
            item for item in weakened["required"] if item != "signing_or_attestation"
        ]
        findings: list[Any] = []
        validator.validate_release_schema(weakened, findings)
        self.assertIn("RELEASE_SIGNATURE_OPTIONAL", self.codes(findings))

    def test_signature_reference_is_not_a_verified_release(self) -> None:
        status = validator.release_proof_status(
            {
                "signing_or_attestation": {
                    "signature_required": True,
                    "attestation_required": True,
                    "signature_reference": "cosign:example",
                    "attestation_reference": "in-toto:example",
                }
            }
        )
        self.assertEqual("unverified", status)
        self.assertEqual("absent", validator.release_proof_status({}))


if __name__ == "__main__":
    unittest.main()
