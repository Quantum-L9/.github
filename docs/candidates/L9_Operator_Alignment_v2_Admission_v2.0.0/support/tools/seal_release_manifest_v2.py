#!/usr/bin/env python3
"""Seal (or with --check, verify) the v2 candidate's OPERATOR_RELEASE_MANIFEST.json.

The manifest is the immutable submission identity: per-file sha256 of the six subject files (the @2 source
contract at its own path, beside the unchanged admitted @1 contract) and
a subject_digest computed exactly as v1 computes it (sha256 of the canonical JSON of the manifest
without its subject_digest). Sealing records identity only; it admits nothing.
"""

import argparse
import copy
import hashlib
import json
import sys
from pathlib import Path

import yaml

CANDIDATE = Path(__file__).resolve().parents[2]
OVERLAY = CANDIDATE / "repo-overlay"
MANIFEST = OVERLAY / "strategy" / "OPERATOR_RELEASE_MANIFEST.json"
V1_MANIFEST = (
    CANDIDATE
    / "support"
    / "evidence"
    / "v1"
    / "strategy"
    / "OPERATOR_RELEASE_MANIFEST.json"
)
SUBJECT_FILES = (
    "strategy/OPERATOR_DOCTRINE.yaml",
    "strategy/operator_strategic_intent.yaml",
    "strategy/alignment/operator_alignment.profile.yaml",
    "strategy/alignment/agent_views.yaml",
    "strategy/alignment/consumer_bindings.yaml",
    "strategy/operator_source_contract_v2.yaml",
)
# The admitted @1 contract keeps its path and bytes; the @2 successor is added beside it.
V1_CONTRACT_REL = "strategy/operator_source_contract.yaml"
V1_CONTRACT = V1_MANIFEST.parent / "operator_source_contract.yaml"


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def subject_digest(manifest):
    body = copy.deepcopy(manifest)
    body.pop("subject_digest", None)
    canonical = json.dumps(
        body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
    )
    return "sha256:" + sha256(canonical.encode())


def build():
    v1 = json.loads(V1_MANIFEST.read_text(encoding="utf-8"))

    def doc(rel):
        return yaml.safe_load((OVERLAY / rel).read_text(encoding="utf-8"))

    intent = doc("strategy/operator_strategic_intent.yaml")
    manifest = {
        "package": "L9 Operator Alignment v2 (Doctrine, Intent v2 and five role views)",
        "version": "2.0.0",
        "admission_target": "operator-owned private strategy/ instances in Quantum-L9/.github",
        "not_global_semantic_law": True,
        "decision_status": "CANDIDATE_PENDING_OWNER_EXACT_SUBJECT_DECISION",
        "approval_basis": (
            "Founder direction of 2026-12-15 (Cursor-Governance session_013kCcgNrGzvoMvaKPqXJoLQ): "
            "make the Operator Alignment v2 candidate a formal candidate ready for admission. "
            "Preparation is not approval; the owner decides this exact subject_digest."
        ),
        "admission_effect": "requires the owner's exact-subject decision and an authorized merge; packaging alone changes no authority",
        "runtime_activation": "NOT_PERFORMED",
        "predecessor": {
            "version": v1["version"],
            "subject_digest": v1["subject_digest"],
            "manifest_sha256": sha256(V1_MANIFEST.read_bytes()),
        },
        "candidate_source": {
            "repository": "Quantum-L9/l9-wip",
            "pull_request": 45,
            "path": "strategy/candidates/L9_Operator_Alignment_v2_candidate",
            "revised_here": [
                "strategy/alignment/agent_views.yaml: meta_planner global_profiles add strategic-planning-context@2; meta_planner host_mode_basis",
                "strategy/alignment/consumer_bindings.yaml: meta_planner entrypoint /meta-planner",
            ],
        },
        "files": {rel: sha256((OVERLAY / rel).read_bytes()) for rel in SUBJECT_FILES},
        "source_revisions": {
            "doctrine": doc("strategy/OPERATOR_DOCTRINE.yaml")["revision"],
            "intent": intent["revision"],
            "selection_profile": doc(
                "strategy/alignment/operator_alignment.profile.yaml"
            )["pack_revision"],
            "views": doc("strategy/alignment/agent_views.yaml")["version"],
            "consumer_bindings": doc("strategy/alignment/consumer_bindings.yaml")[
                "revision"
            ],
            "operator_source_contract": doc(
                "strategy/operator_source_contract_v2.yaml"
            )["artifact_id"],
        },
        "retained_predecessor_contract": {
            "path": V1_CONTRACT_REL,
            "artifact_id": yaml.safe_load(V1_CONTRACT.read_text(encoding="utf-8"))[
                "artifact_id"
            ],
            "sha256": sha256(V1_CONTRACT.read_bytes()),
            "disposition": "unchanged_outside_subject_successor_added_beside_never_in_place",
        },
        "why_rationale_reference": {
            k: intent["why_rationale_reference"][k]
            for k in ("repository", "revision", "path", "sha256")
        },
        "why_selected_into_any_view": False,
        "unadopted_doctrine_values": v1["unadopted_doctrine_values"],
    }
    manifest["subject_digest"] = subject_digest(manifest)
    return json.dumps(manifest, indent=2, ensure_ascii=False) + "\n"


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check", action="store_true", help="verify the stored manifest bytes"
    )
    args = parser.parse_args()
    text = build()
    if args.check:
        if not MANIFEST.is_file() or MANIFEST.read_text(encoding="utf-8") != text:
            print(
                "release manifest is not sealed to the current subject bytes",
                file=sys.stderr,
            )
            return 1
        print("Checked v2 release manifest " + json.loads(text)["subject_digest"])
        return 0
    MANIFEST.write_text(text, encoding="utf-8")
    print("Sealed v2 release manifest " + json.loads(text)["subject_digest"])
    return 0


if __name__ == "__main__":
    sys.exit(main())
