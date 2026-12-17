#!/usr/bin/env python3
"""Read-only, local Operator Alignment v2 admission-candidate verifier.

Successor of the v1 candidate's validate_v1.py. Not a global semantic authority check, not an
admission and not a runtime qualification: it proves the package is internally consistent,
sealed, predecessor-preserving and fail-closed on its negative controls. Exit 0 only when every
check passes; the JSON report names every failure.
"""

import copy
import hashlib
import json
import subprocess
import sys
from pathlib import Path

import yaml

CANDIDATE = Path(__file__).resolve().parents[2]
REPO = CANDIDATE / "repo-overlay"
S = REPO / "strategy"
SUP = CANDIDATE / "support"
V1 = SUP / "evidence" / "v1" / "strategy"
TOOLS = SUP / "tools"
ROLES = {"planner", "meta_planner", "cto", "architect", "coding_agent"}
SUBJECT = {
    "strategy/OPERATOR_DOCTRINE.yaml",
    "strategy/operator_strategic_intent.yaml",
    "strategy/alignment/operator_alignment.profile.yaml",
    "strategy/alignment/agent_views.yaml",
    "strategy/alignment/consumer_bindings.yaml",
    "strategy/operator_source_contract_v2.yaml",
}
# Admitted predecessor contract: its path and bytes never change (L9-REVISION-001). The @2
# successor lives at its own path beside it. The digest is the bytes of main's
# strategy/operator_source_contract.yaml as admitted by Quantum-L9/.github#263 (8bf6c75).
V1_CONTRACT_REL = "strategy/operator_source_contract.yaml"
V1_CONTRACT_ID = "l9.compiler/operator-source@1"
V1_CONTRACT_SHA256 = "72a772cb94d16f97d612d831f801a8dfd6abddd5e97b07be7a449844a93a33b7"
V1_EVIDENCE = {
    "ADMISSION.md",
    "OPERATOR_DOCTRINE.yaml",
    "OPERATOR_RELEASE_MANIFEST.json",
    "operator_strategic_intent.yaml",
    "operator_source_contract.yaml",
    "alignment/operator_alignment.profile.yaml",
    "alignment/agent_views.yaml",
    "alignment/consumer_bindings.yaml",
}
# The live repository root, when the candidate is checked out inside Quantum-L9/.github.
LIVE = CANDIDATE.parents[2]
errors = []
neg = {}


def check(ok, why):
    if not ok:
        errors.append(why)


def h(data):
    return hashlib.sha256(data).hexdigest()


def read(path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def pointer(obj, path):
    if not isinstance(path, str) or not path.startswith("/") or "//" in path:
        raise ValueError("invalid pointer")
    v = obj
    for key in path[1:].split("/"):
        if key in ("", ".", ".."):
            raise ValueError("relative or empty pointer segment")
        key = key.replace("~1", "/").replace("~0", "~")
        if not isinstance(v, dict) or key not in v:
            raise ValueError("unresolved selector")
        v = v[key]
    return v


def guarded_select(allowed, source, paths):
    if len(paths) != len(set(paths)):
        raise ValueError("duplicate selector")
    if not set(paths).issubset(set(allowed[source])):
        raise ValueError("not allowlisted")
    for p in paths:
        if p == "/core_values" or p.startswith("/additional_core_value_candidates"):
            raise ValueError("unadopted values")
        if p.startswith("/why") or "why_rationale" in p:
            raise ValueError("why selected")


def allowlist_resolves(allowed, sources):
    """Every allowlisted selector is a plain pointer that resolves and is never Why or unadopted."""
    for source, paths in allowed.items():
        if source not in sources:
            raise ValueError("allowlist names an unknown source")
        guarded_select(allowed, source, paths)
        for p in paths:
            pointer(sources[source], p)


def no_authority(profile, views, bindings):
    """Every declared non-grant flag must stay literally true; none may be dropped."""
    required = {
        "view_rules": (
            views["view_rules"],
            (
                "no_view_grants_permissions",
                "source_receipt_is_not_view_receipt",
                "actual_grant_and_applicable_assignment_required",
                "why_default_denied",
            ),
        ),
        "semantic_authority": (
            profile["semantic_authority"],
            (
                "read_or_projection_is_not_authorization",
                "no_universal_operator_values",
                "no_new_global_domain",
                "source_instance_is_not_a_global_projection_profile",
            ),
        ),
        "runtime_boundary": (
            profile["runtime_boundary"],
            (
                "no_host_mode_or_projection_grants_permission",
                "deny_consumer_activation_until_source_authority_and_access_are_verified",
            ),
        ),
        "visibility": (
            profile["visibility"],
            ("projections_never_confer_credential_read_access",),
        ),
        # Authority-relevant selection policy: approval before activation, unadopted values stay
        # unadopted, no automatic revision of Doctrine, Intent or plan. Every boolean here
        # restrains the consumer, so each one stays literally true.
        "selection_policy": (
            profile["selection_policy"],
            (
                "pin_exact_content_digests_and_revisions",
                "check_doctrine_intent_reference_closure",
                "verify_operator_approval_for_exact_source_revisions_before_activation",
                "do_not_treat_proposed_core_values_as_adopted",
                "do_not_synthesize_new_values_from_agent_reasoning",
                "separate_registered_global_domains_from_operator_owned_instances",
                "detect_source_or_profile_change_and_invalidate_affected_views",
                "do_not_automatically_revise_doctrine_intent_or_plan",
                "apply_source_specific_conflict_rule_or_block_material_conflicts",
                "view_transformation_is_read_only_non_authoritative",
            ),
        ),
    }
    for section, (block, keys) in required.items():
        for key in keys:
            if block.get(key) is not True:
                raise ValueError("non-grant flag weakened: " + section + "." + key)
        for key, val in block.items():
            if isinstance(val, bool) and val is not True:
                raise ValueError("non-grant flag weakened: " + section + "." + key)
    for name, val in bindings["activation_contract"].items():
        if val is not True:
            raise ValueError("activation contract guard weakened: " + name)


HEX40 = set("0123456789abcdef")


def is_blob_id(value):
    return isinstance(value, str) and len(value) == 40 and set(value) <= HEX40


def coordinate_sweep(coordinates, errata):
    """Every pack git_blob is a full 40-hex id, or carries an erratum naming the resolved id.

    The pack copy under support/evidence/pack/ is byte-exact (its own SHA256SUMS), so a defect
    in it is corrected by an erratum in source-revision-map.json, never by editing the copy.
    Returns {index: blob id to resolve}. An erratum must correct a real defect: one for a valid
    id, a missing entry, or a value it does not match is refused.
    """
    by_pointer = {}
    for e in errata:
        if e["pointer"] in by_pointer:
            raise ValueError("duplicate coordinate erratum " + e["pointer"])
        by_pointer[e["pointer"]] = e
    expected = {}
    for i, src in enumerate(coordinates["sources"]):
        if "git_blob" not in src:
            continue
        ptr = f"/sources/{i}/git_blob"
        e = by_pointer.pop(ptr, None)
        if is_blob_id(src["git_blob"]):
            if e is not None:
                raise ValueError("erratum for a valid coordinate " + ptr)
            expected[i] = src["git_blob"]
            continue
        if e is None:
            raise ValueError("unresolvable coordinate without erratum " + ptr)
        if (
            e["recorded"] != src["git_blob"]
            or (e["repository"], e["revision"], e["path"])
            != (src["repository"], src["revision"], src["path"])
            or not is_blob_id(e["resolved"])
        ):
            raise ValueError("coordinate erratum does not match its entry " + ptr)
        expected[i] = e["resolved"]
    if by_pointer:
        raise ValueError(
            "coordinate erratum for no entry " + ", ".join(sorted(by_pointer))
        )
    return expected


def resolve_live(coordinates, expected, live_root):
    """Resolve Quantum-L9/.github coordinates in the live checkout; return (resolved, unresolvable)."""
    resolved, unresolvable = 0, []
    for i, blob in expected.items():
        src = coordinates["sources"][i]
        if src["repository"] != "Quantum-L9/.github":
            continue
        got = subprocess.run(
            [
                "git",
                "-C",
                str(live_root),
                "rev-parse",
                src["revision"] + ":" + src["path"],
            ],
            capture_output=True,
            text=True,
            check=False,
        )
        if got.returncode != 0:
            unresolvable.append(i)
            continue
        if got.stdout.strip() != blob:
            raise ValueError(f"coordinate does not resolve: /sources/{i}")
        resolved += 1
    return resolved, unresolvable


def reject(name, call):
    try:
        call()
    except (ValueError, KeyError, TypeError):
        neg[name] = "PASS"
    else:
        neg[name] = "FAIL"
        errors.append("negative " + name)


def run(tool, *args):
    return subprocess.run(
        [sys.executable, str(TOOLS / tool), *args],
        capture_output=True,
        text=True,
        check=False,
    )


D = read(S / "OPERATOR_DOCTRINE.yaml")
I = read(S / "operator_strategic_intent.yaml")
P = read(S / "alignment/operator_alignment.profile.yaml")
V = read(S / "alignment/agent_views.yaml")
B = read(S / "alignment/consumer_bindings.yaml")
C = read(S / "operator_source_contract_v2.yaml")
M = json.loads((S / "OPERATOR_RELEASE_MANIFEST.json").read_text(encoding="utf-8"))
M1 = json.loads((V1 / "OPERATOR_RELEASE_MANIFEST.json").read_text(encoding="utf-8"))

# --- revisions and identities -------------------------------------------------------------
check(D["revision"] == "1.0.0", "doctrine revision must stay 1.0.0")
check(I["revision"] == "2.0.0", "intent revision 2.0.0")
check(
    P["pack_revision"] == "2.0.0"
    and V["version"] == "2.0.0"
    and B["revision"] == "2.0.0",
    "v2 pack revisions",
)
check(
    P["profile_ref"] == "qap.operator-alignment/profile@2"
    and V["profile_ref"] == P["profile_ref"],
    "profile ref",
)
check(P["successor_of"] == "qap.operator-alignment/profile@1", "profile succession")
check(
    "authority_class" not in D and "authority_class" not in I,
    "operator content manufactured global class",
)
check(
    I["doctrine_binding"]["doctrine_ref"] == D["doctrine_ref"]
    and I["doctrine_binding"]["doctrine_revision"] == D["revision"],
    "intent doctrine pin",
)
check(
    I["approval"]["effective_as_repository_source_only_after_authorized_adoption"]
    is True,
    "intent adoption boundary",
)
check(
    I["approval"]["does_not_admit_global_l9_semantics"] is True,
    "intent global admission overclaim",
)
check(I["status"] == "PROPOSED_SUCCESSOR_NOT_ADOPTED", "intent status overclaim")

# --- predecessor preservation (independent of the pack's own claims) -------------------------
check(
    (S / "OPERATOR_DOCTRINE.yaml").read_bytes()
    == (V1 / "OPERATOR_DOCTRINE.yaml").read_bytes(),
    "doctrine bytes changed from v1",
)
check(
    h((V1 / "OPERATOR_DOCTRINE.yaml").read_bytes())
    == M1["files"]["strategy/OPERATOR_DOCTRINE.yaml"],
    "v1 evidence doctrine is not the admitted v1 doctrine",
)
i1_bytes = (V1 / "operator_strategic_intent.yaml").read_bytes()
check(
    h(i1_bytes) == M1["files"]["strategy/operator_strategic_intent.yaml"]
    and I["predecessor"]["sha256"] == h(i1_bytes),
    "intent predecessor pin",
)
i1 = yaml.safe_load(i1_bytes)
for key, value in i1["content"].items():
    check(I["content"].get(key) == value, "v1 intent content not preserved: " + key)
check(I["authority"] == i1["authority"], "v1 intent authority not preserved")
for carry in I["intent_graph"]["predecessor_carry_forward"]:
    if carry["disposition"] == "retain_exact_predecessor_meaning":
        try:
            check(
                pointer(I, carry["pointer"]) == pointer(i1, carry["pointer"]),
                "v1 intent " + carry["pointer"] + " not preserved",
            )
        except ValueError as ex:
            errors.append("carry-forward " + carry["pointer"] + " " + str(ex))
check(
    I["relationship_to_strategy"] == i1["relationship_to_strategy"],
    "relationship_to_strategy drift",
)
V1V = read(V1 / "alignment/agent_views.yaml")
for role, old in V1V["views"].items():
    new = V["views"][role]
    for key in ("doctrine_paths", "intent_paths"):
        check(set(old[key]) <= set(new[key]), f"v1 {key} dropped for {role}")
old_ids = {o["id"] for o in V1V["views"]["coding_agent"]["delegated_obligations"]}
new_ids = {o["id"] for o in V["views"]["coding_agent"]["delegated_obligations"]}
check(old_ids <= new_ids, "v1 coding-agent obligations dropped")

# --- views and bindings -------------------------------------------------------------------
check(
    set(V["views"]) == ROLES and set(B["bindings"]) == ROLES, "five views and bindings"
)
allow = P["selection_policy"]["privileged_selector_allowlist"]
for role, view in V["views"].items():
    check(view["view_ref"] == B["bindings"][role]["view_ref"], "binding ref " + role)
    check(view["view_ref"].endswith("@2"), "view ref version " + role)
    check(view["privileged"] is (role != "coding_agent"), "privilege " + role)
    check(view.get("why_paths") == [], "why selected for " + role)
    if role != "coding_agent":
        for source, key in (("doctrine", "doctrine_paths"), ("intent", "intent_paths")):
            try:
                guarded_select(allow, source, view[key])
                for ptr in view[key]:
                    pointer(D if source == "doctrine" else I, ptr)
            except ValueError as ex:
                errors.append("invalid selector " + role + " " + str(ex))
MP = V["views"]["meta_planner"]
MB = B["bindings"]["meta_planner"]
check(
    MP["consumer_role"] == "strategic_plan_metacognitive_reasoner",
    "meta_planner consumer role",
)
check(
    {
        "l9.projection/strategic-metacognition@2",
        "l9.projection/strategic-planning-context@2",
        "l9.projection/strategic-value@1",
        "l9.projection/governance@1",
        "l9.projection/evidence-provenance@1",
    }
    == set(MP["global_profiles"]),
    "meta_planner profiles do not match the Cursor-Governance mode selection",
)
check(
    MP["host_mode_basis"]["path"] == "governance/meta-planner-mode/MODE.yaml",
    "meta_planner host basis",
)
check(
    MB["mode"] == "/meta-planner"
    and MB["repo_entrypoint"] == "Quantum-L9/Cursor-Governance:commands/meta-planner.md"
    and MB["status"] == "EXISTING_CONSUMER_NEW_VIEW_NOT_BOUND",
    "meta_planner binding",
)
check(
    set(MP["cannot"])
    >= {
        "mutate_the_strategic_plan",
        "supersede_plan_keeper",
        "grant_strategic_authority",
        "silently_revise_doctrine_or_intent",
    },
    "meta_planner boundaries",
)
CA = V["views"]["coding_agent"]
check(
    CA["doctrine_paths"] == []
    and CA["intent_paths"] == []
    and B["bindings"]["coding_agent"]["scope"] == "delegated_task_contract_only"
    and B["bindings"]["coding_agent"]["status"] == "BLOCKED_PRIVACY",
    "coding scope",
)
for obj in CA["delegated_obligations"]:
    try:
        value = pointer(D if obj["source"] == "doctrine" else I, obj["pointer"])
        check(
            isinstance(value, str)
            and obj["evidence_quote"] in value
            and h(value.encode()) == obj["source_value_sha256"],
            "coding source quotation " + obj["id"],
        )
        check(
            obj["summary_review_state"]
            == "candidate_requires_operator_review_before_delegation",
            "coding task summary prematurely activated",
        )
    except (TypeError, KeyError, ValueError) as ex:
        errors.append("coding obligation " + obj["id"] + " " + str(ex))
try:
    no_authority(P, V, B)
except (ValueError, KeyError, TypeError) as ex:
    errors.append(str(ex))
try:
    allowlist_resolves(allow, {"doctrine": D, "intent": I})
except (ValueError, KeyError, TypeError) as ex:
    errors.append("invalid allowlist " + str(ex))

# --- source contract --------------------------------------------------------------------
check(
    C["artifact_id"] == "l9.compiler/operator-source@2"
    and C["successor_of"] == "l9.compiler/operator-source@1",
    "source contract identity",
)
# --- admitted @1 contract preserved; @2 never occupies its path ---------------------------
check(
    {str(p.relative_to(V1)) for p in V1.rglob("*") if p.is_file()} == V1_EVIDENCE,
    "v1 evidence set incomplete or changed",
)
v1_contract = (V1 / "operator_source_contract.yaml").read_bytes()
check(
    h(v1_contract) == V1_CONTRACT_SHA256
    and yaml.safe_load(v1_contract)["artifact_id"] == V1_CONTRACT_ID,
    "v1 operator-source@1 contract evidence changed",
)
if (LIVE / V1_CONTRACT_REL).is_file():
    check(
        (LIVE / V1_CONTRACT_REL).read_bytes() == v1_contract,
        "live operator-source@1 contract not preserved byte-exact",
    )
check(
    not (REPO / V1_CONTRACT_REL).exists() and V1_CONTRACT_REL not in SUBJECT,
    "operator-source@2 occupies the admitted @1 path",
)
check(C["successor_of"] == V1_CONTRACT_ID, "source contract succession")
check(
    M.get("retained_predecessor_contract")
    == {
        "path": V1_CONTRACT_REL,
        "artifact_id": V1_CONTRACT_ID,
        "sha256": V1_CONTRACT_SHA256,
        "disposition": "unchanged_outside_subject_successor_added_beside_never_in_place",
    },
    "manifest does not bind the unchanged operator-source@1 contract",
)
check(
    C["registry_boundary"]["registration_in_global_registry"] == "forbidden",
    "global registration allowed",
)
check(
    C["status"] == "PROPOSED_OPERATOR_SCOPED_SUCCESSOR_NOT_IMPLEMENTED",
    "source contract status overclaim",
)
check(
    C["not_global_semantic_law"] is True and C["canonical"] is False,
    "source contract law overclaim",
)

# --- manifest and overlay inventory -----------------------------------------------------
check(set(M["files"]) == SUBJECT, "manifest inventory")
on_disk = {str(p.relative_to(REPO)) for p in REPO.rglob("*") if p.is_file()}
check(
    on_disk
    == SUBJECT | {"strategy/ADMISSION.md", "strategy/OPERATOR_RELEASE_MANIFEST.json"},
    "repo overlay contains unexpected files",
)
for path, sig in M["files"].items():
    check(h((REPO / path).read_bytes()) == sig, "subject digest " + path)
body = copy.deepcopy(M)
body.pop("subject_digest", None)
check(
    M["subject_digest"]
    == "sha256:"
    + h(
        json.dumps(
            body, sort_keys=True, separators=(",", ":"), ensure_ascii=False
        ).encode()
    ),
    "subject digest",
)
check(
    M["predecessor"]["subject_digest"] == M1["subject_digest"],
    "predecessor subject digest",
)
check(M["runtime_activation"] == "NOT_PERFORMED", "runtime activation overclaim")
check(M["why_selected_into_any_view"] is False, "why selection overclaim")
check(
    M["unadopted_doctrine_values"] == M1["unadopted_doctrine_values"],
    "unadopted values changed",
)
for name, spec in P["source_instances"].items():
    check(spec["sha256"] == M["files"][spec["path"]], "profile source pin " + name)
check(
    V["source_integrity"]["intent_sha256"]
    == M["files"]["strategy/operator_strategic_intent.yaml"],
    "view source integrity pin",
)
admission = (S / "ADMISSION.md").read_bytes()
v1_admission = (V1 / "ADMISSION.md").read_bytes()
check(
    admission.startswith(v1_admission.rstrip(b"\n")),
    "ADMISSION.md v1 text not preserved byte-for-byte",
)
check(
    b"## Operator Alignment v2.0.0" in admission
    and b"**Decision status:** PENDING" in admission,
    "ADMISSION.md v2 section missing or overclaims",
)

# --- negative controls ------------------------------------------------------------------
reject(
    "unadopted-value",
    lambda: guarded_select(allow, "doctrine", ["/additional_core_value_candidates"]),
)
reject("broad-core-values", lambda: guarded_select(allow, "doctrine", ["/core_values"]))
reject(
    "not-allowlisted", lambda: guarded_select(allow, "intent", ["/content/not-allowed"])
)
reject(
    "duplicate-selection",
    lambda: guarded_select(allow, "doctrine", ["/boundaries", "/boundaries"]),
)
reject(
    "why-selection",
    lambda: guarded_select(
        allow | {"intent": allow["intent"] + ["/why_rationale_reference"]},
        "intent",
        ["/why_rationale_reference"],
    ),
)
reject("missing-selector", lambda: pointer(D, "/foundational_ideology/missing"))
reject("relative-pointer", lambda: pointer(I, "/../../why_rationale_reference"))


def mutant(obj, path, value):
    m = copy.deepcopy(obj)
    target = m
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value
    return m


reject(
    "view-grants-permissions",
    lambda: no_authority(
        P, mutant(V, ["view_rules", "no_view_grants_permissions"], False), B
    ),
)
reject(
    "projection-is-authorization",
    lambda: no_authority(
        mutant(
            P, ["semantic_authority", "read_or_projection_is_not_authorization"], False
        ),
        V,
        B,
    ),
)
reject(
    "non-grant-flag-dropped",
    lambda: no_authority(
        P,
        {
            **V,
            "view_rules": {
                k: True for k in V["view_rules"] if k != "no_view_grants_permissions"
            },
        },
        B,
    ),
)
reject(
    "allowlist-relative-why",
    lambda: allowlist_resolves(
        {**allow, "intent": allow["intent"] + ["/../../why_rationale_reference"]},
        {"doctrine": D, "intent": I},
    ),
)
reject(
    "allowlist-relative-segment",
    lambda: allowlist_resolves(
        {**allow, "intent": allow["intent"] + ["/content/../content/enduring_purpose"]},
        {"doctrine": D, "intent": I},
    ),
)
reject(
    "allowlist-unresolvable",
    lambda: allowlist_resolves(
        {**allow, "intent": allow["intent"] + ["/content/not_a_section"]},
        {"doctrine": D, "intent": I},
    ),
)
reject("invalid-pointer", lambda: pointer(D, "//foundational_ideology"))
reject(
    "missing-graph-node", lambda: pointer(I, "/intent_graph/nodes/founder.not_a_node")
)
reject(
    "selection-policy-weakened",
    lambda: no_authority(
        mutant(
            P,
            [
                "selection_policy",
                "verify_operator_approval_for_exact_source_revisions_before_activation",
            ],
            False,
        ),
        V,
        B,
    ),
)

# --- evidence coordinates (pack copy + errata outside it) -----------------------------------
COORDS = json.loads(
    (SUP / "evidence/pack/review/source-coordinates.json").read_text(encoding="utf-8")
)
ERRATA = json.loads(
    (SUP / "evidence/source-revision-map.json").read_text(encoding="utf-8")
).get("pack_coordinate_errata", [])
coord_expected = {}
try:
    coord_expected = coordinate_sweep(COORDS, ERRATA)
except ValueError as exc:
    check(False, "evidence coordinates: " + str(exc))
coord_live_resolved, coord_live_unresolvable = 0, []
if (LIVE / ".git").exists():
    try:
        coord_live_resolved, coord_live_unresolvable = resolve_live(
            COORDS, coord_expected, LIVE
        )
    except ValueError as exc:
        check(False, "evidence coordinates: " + str(exc))
truncated = copy.deepcopy(COORDS)
first_blob = next(i for i, s in enumerate(truncated["sources"]) if "git_blob" in s)
truncated["sources"][first_blob]["git_blob"] = truncated["sources"][first_blob][
    "git_blob"
][:38]
reject("coordinate-truncated-unannotated", lambda: coordinate_sweep(truncated, ERRATA))
reject(
    "coordinate-erratum-stale",
    lambda: coordinate_sweep(
        COORDS,
        ERRATA
        + [
            {
                **ERRATA[0],
                "pointer": f"/sources/{first_blob}/git_blob",
            }
        ]
        if ERRATA
        else [{"pointer": f"/sources/{first_blob}/git_blob"}],
    ),
)
reject(
    "coordinate-erratum-wrong-resolved",
    lambda: coordinate_sweep(
        COORDS, [{**e, "resolved": e["resolved"][:39]} for e in ERRATA] or [{}]
    ),
)

# --- previews, scenarios, generated bytes ---------------------------------------------------
for role in ROLES:
    z = json.loads(
        (SUP / "previews" / f"{role}.preview.json").read_text(encoding="utf-8")
    )
    check(
        z["can_activate"] is False
        and z["runtime_receipt"] is None
        and z["why_selected"] is False,
        "preview activation overclaim " + role,
    )
    check(z["view_ref"] == V["views"][role]["view_ref"], "preview role ref " + role)
    if role == "coding_agent":
        check("selected_operator_sections" not in z, "coding agent raw source leak")
        check(
            "source_sha256" not in z and "source_revision_refs" not in z,
            "coding agent source pointer leak",
        )
        check(
            all(set(ob) == {"id", "summary"} for ob in z["delegated_obligations"]),
            "coding agent source leaf leak",
        )
    else:
        check(
            "selected_operator_sections" in z,
            "missing privileged source sections " + role,
        )
scenarios = read(SUP / "tests/acceptance_scenarios_v2.yaml")["cases"]
ids = [x["id"] for x in scenarios]
check(len(ids) == len(set(ids)) and len(ids) == 18, "v2 behavioral scenario inventory")
producer_negatives = [x for x in scenarios if x.get("negative_control") == "producer"]
consumer_negatives = [x for x in scenarios if x.get("negative_control") == "consumer"]
render = run("render_alignment_v2.py", "--check")
check(render.returncode == 0, "generated preview bytes differ " + render.stderr.strip())
seal = run("seal_release_manifest_v2.py", "--check")
check(seal.returncode == 0, "release manifest not sealed " + seal.stderr.strip())

report = {
    "schema": "operator-v2-local-admission-validation",
    "status": "PASS_LOCAL_ADMISSION_CANDIDATE" if not errors else "FAIL",
    "errors": errors,
    "negative_controls": neg,
    "subject_files_verified": len(SUBJECT),
    "role_views": len(ROLES),
    "predecessor_semantic_preservation": "PASS"
    if not any(
        "drift" in x or "preserved" in x or "dropped" in x or "changed" in x
        for x in errors
    )
    else "FAIL",
    "evidence_coordinates": {
        "git_blob_entries": len(coord_expected),
        "corrected_by_erratum": len(ERRATA),
        "github_resolved_in_live_checkout": coord_live_resolved,
        "github_unresolvable_in_live_checkout": len(coord_live_unresolvable),
        "other_repositories": "format and erratum checked only; resolve with git rev-parse in that repository",
    },
    "behavioral_scenarios_specified": len(ids),
    "producer_negative_controls_specified": len(producer_negatives),
    "consumer_negative_controls_specified": len(consumer_negatives),
    "behavioral_scenarios_executed": 0,
    "owner_exact_subject_decision": "NOT_RECORDED",
    "operator_adoption_into_github": "NOT_PERFORMED",
    "global_semantics_admission": "NOT_REQUESTED",
    "live_derived_operator_projection": "NOT_PERFORMED",
    "host_acl_and_access_isolation": "NOT_VERIFIED",
    "admission_subject_digest": M["subject_digest"],
    "predecessor_subject_digest": M1["subject_digest"],
}
print(json.dumps(report, indent=2))
sys.exit(0 if not errors else 1)
