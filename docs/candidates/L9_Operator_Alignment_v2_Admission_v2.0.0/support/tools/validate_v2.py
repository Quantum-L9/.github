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


# Declared non-grant inventory (L9-AUTH-001). Every key listed here restrains a consumer, so each
# one must be present and literally true; dropping or flipping any of them fails. The set is the
# full boolean inventory each block declares in v2 and is a superset of the v1 inventory (checked
# below against support/evidence/v1/strategy/), so no v1 restraint can disappear silently.
NON_GRANT_FLAGS = {
    "view_rules": (
        "select_only_declared_operator_source_paths",
        "global_semantics_remain_separately_projected_and_verified",
        "no_view_grants_permissions",
        "privileged_views_require_actual_authorized_credential_and_source_access",
        "coding_agent_receives_delegated_obligations_only",
        "source_content_must_not_leak_into_restricted_view",
        "missing_or_unadmitted_required_revision_blocks_runtime_activation",
        "profile_or_source_digest_change_invalidates_affected_views",
        "all_generated_previews_are_non_authoritative_and_not_runtime_bundles",
        "why_default_denied",
        "role_and_actor_resolution_separate",
        "actual_grant_and_applicable_assignment_required",
        "source_receipt_is_not_view_receipt",
        "unadmitted_foundation_ii_live_selection_forbidden",
        "mandatory_governing_constraints_preserved",
    ),
    "semantic_authority": (
        "read_or_projection_is_not_authorization",
        "no_universal_operator_values",
        "no_new_global_domain",
        "source_instance_is_not_a_global_projection_profile",
    ),
    "runtime_boundary": (
        "profile_is_not_executable_producer_configuration",
        "current_global_domain_set_is_closed_v1",
        "current_global_producer_accepts_registered_global_canonical_sources_only",
        "privileged_operator_view_renderer_is_a_proposed_owner_scoped_adapter_not_a_new_global_writer",
        "reuse_existing_verified_global_projection_bundles_unchanged",
        "compose_only_in_consumer_context_with_source_namespaces_and_provenance",
        "do_not_emulate_l9_projection_artifact_or_compiler_receipt",
        "deny_consumer_activation_until_source_authority_and_access_are_verified",
        "no_host_mode_or_projection_grants_permission",
    ),
    "visibility": (
        "projections_never_confer_credential_read_access",
        "path_scoped_or_secret_scoped_read_permission_must_be_enforced_by_host_or_storage",
        "private_repository_visibility_alone_is_not_role_scoped",
    ),
    # Authority-relevant selection policy: approval before activation, unadopted values stay
    # unadopted, no automatic revision of Doctrine, Intent or plan.
    "selection_policy": (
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
}
ACTIVATION_GUARDS = (
    "explicit_opt_in_and_identity_resolution",
    "operator_doctrine_intent_exact_revision_and_digest_required",
    "governing_global_semantic_bundle_valid_and_source_provenance_verified",
    "read_access_enforced_outside_prompt_and_outside_projection",
    "no_automatic_role_permission_change",
    "no_automatic_consumer_migration",
    "source_revision_change_causes_targeted_rebind_review",
    "source_not_admitted_blocks_live_activation",
    "missing_consumer_entrypoint_blocks_only_that_consumer",
    "exact_role_view_and_selection_digest_verified",
    "source_receipt_not_sufficient_for_view",
    "actual_entrustment_and_grant_resolved_externally",
    "activation_defaults_unchanged",
    "unadmitted_v4_live_use_forbidden",
    "activation_requires_independent_compatible_bundle_verification",
)
# operator-source@2 per-class flags: every source class stays non-canonical and effective only
# after owner adoption. The class set itself is pinned, so no class can be added or dropped.
SOURCE_CLASS_FLAGS = {
    "operator_doctrine": {
        "operator_artifact": "strategy/OPERATOR_DOCTRINE.yaml",
        "canonical": False,
        "projection_allowed": True,
        "effective_owner_adoption_required": True,
    },
    "operator_strategic_intent": {
        "operator_artifact": "strategy/operator_strategic_intent.yaml",
        "canonical": False,
        "projection_allowed": True,
        "effective_owner_adoption_required": True,
    },
}


def non_grant_blocks(profile, views):
    return {
        "view_rules": views["view_rules"],
        "semantic_authority": profile["semantic_authority"],
        "runtime_boundary": profile["runtime_boundary"],
        "visibility": profile["visibility"],
        "selection_policy": profile["selection_policy"],
    }


def no_authority(profile, views, bindings):
    """Every declared non-grant flag and activation guard stays literally true; none may be dropped."""
    for section, block in non_grant_blocks(profile, views).items():
        for key in NON_GRANT_FLAGS[section]:
            if block.get(key) is not True:
                raise ValueError(
                    "non-grant flag weakened or absent: " + section + "." + key
                )
        for key, val in block.items():
            if isinstance(val, bool) and key not in NON_GRANT_FLAGS[section]:
                raise ValueError(
                    "undeclared boolean in non-grant block: " + section + "." + key
                )
    act = bindings["activation_contract"]
    for name in ACTIVATION_GUARDS:
        if act.get(name) is not True:
            raise ValueError("activation contract guard weakened or absent: " + name)
    for name, val in act.items():
        if name not in ACTIVATION_GUARDS:
            raise ValueError("undeclared activation contract entry: " + name)


def source_contract_flags(contract):
    """The @2 contract stays non-canonical, not law, unregistered, and adoption-gated per class."""
    if (
        contract.get("canonical") is not False
        or contract.get("not_global_semantic_law") is not True
    ):
        raise ValueError("source contract law overclaim")
    classes = contract["source_classes"]
    if set(classes) != set(SOURCE_CLASS_FLAGS):
        raise ValueError("source contract class set altered")
    for name, want in SOURCE_CLASS_FLAGS.items():
        for key, val in want.items():
            got = classes[name].get(key, KeyError)
            same = got is val if isinstance(val, bool) else got == val
            if not same:
                raise ValueError(
                    "source class flag weakened or absent: " + name + "." + key
                )
        for key, val in classes[name].items():
            if isinstance(val, bool) and key not in want:
                raise ValueError("undeclared source class flag: " + name + "." + key)


def flag_mutants(profile, views, bindings, contract):
    """Yield (name, call) for a drop and a flip of every pinned flag; each call must refuse.

    A flip sets the flag to the negation of its pinned value (not of its current value), and a
    missing parent is created empty, so the mutants are well-formed whatever the input holds.
    """

    def edited(obj, path, op, expected=True):
        m = copy.deepcopy(obj)
        t = m
        for k in path[:-1]:
            t = t.setdefault(k, {})
        if op == "drop":
            t.pop(path[-1], None)
        else:
            t[path[-1]] = not expected
        return m

    owner = {"view_rules": "views"}
    for section, keys in NON_GRANT_FLAGS.items():
        for key in keys:
            for op in ("drop", "flip"):
                if owner.get(section) == "views":
                    v = edited(views, [section, key], op)
                    yield (
                        f"{op}:{section}.{key}",
                        lambda v=v: no_authority(profile, v, bindings),
                    )
                else:
                    p = edited(profile, [section, key], op)
                    yield (
                        f"{op}:{section}.{key}",
                        lambda p=p: no_authority(p, views, bindings),
                    )
    for key in ACTIVATION_GUARDS:
        for op in ("drop", "flip"):
            b = edited(bindings, ["activation_contract", key], op)
            yield (
                f"{op}:activation_contract.{key}",
                lambda b=b: no_authority(profile, views, b),
            )
    for name, want in SOURCE_CLASS_FLAGS.items():
        for key, val in want.items():
            ops = ("drop", "flip") if isinstance(val, bool) else ("drop",)
            for op in ops:
                c = edited(contract, ["source_classes", name, key], op, val)
                yield (
                    f"{op}:source_classes.{name}.{key}",
                    lambda c=c: source_contract_flags(c),
                )
    for key, val in (("canonical", False), ("not_global_semantic_law", True)):
        for op in ("drop", "flip"):
            c = edited(contract, [key], op, val)
            yield f"{op}:source_contract.{key}", lambda c=c: source_contract_flags(c)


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
    """Resolve every Quantum-L9/.github coordinate in the live checkout; return the count resolved.

    A coordinate that does not resolve (unknown revision or path) fails, exactly like one that
    resolves to a different blob: an unverifiable coordinate is not evidence.
    """
    resolved = 0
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
            raise ValueError(f"coordinate unresolvable in live checkout: /sources/{i}")
        if got.stdout.strip() != blob:
            raise ValueError(f"coordinate does not resolve: /sources/{i}")
        resolved += 1
    return resolved


def verify_pack_sums(pack, withheld, unlisted):
    """Verify the pack copy against its own SHA256SUMS.

    Every listed file present in the copy must match; the only absent entries allowed are the
    withheld private files, and their recorded digests must equal source-revision-map.json.
    A file in the copy that SHA256SUMS does not list is allowed only when source-revision-map.json
    records it, with its sha256, under unlisted_in_pack_sha256sums. Returns (verified, absent).
    """
    listed = {}
    for line in (pack / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        digest, rel = line.split(None, 1)
        listed[rel.lstrip("*")] = digest
    verified, absent = 0, []
    for rel, digest in listed.items():
        f = pack / rel
        if not f.is_file():
            if withheld.get(rel) != digest:
                raise ValueError("pack file missing and not withheld: " + rel)
            absent.append(rel)
            continue
        if h(f.read_bytes()) != digest:
            raise ValueError("pack checksum mismatch: " + rel)
        verified += 1
    if set(absent) != set(withheld):
        raise ValueError("withheld set does not match the absent pack entries")
    extra = {
        str(q.relative_to(pack))
        for q in pack.rglob("*")
        if q.is_file() and q.name != "SHA256SUMS"
    } - set(listed)
    if extra != set(unlisted):
        raise ValueError(
            "pack copy files outside SHA256SUMS not recorded: "
            + ", ".join(sorted(extra ^ set(unlisted)))
        )
    for rel, digest in unlisted.items():
        if h((pack / rel).read_bytes()) != digest:
            raise ValueError("unlisted pack file digest mismatch: " + rel)
    return verified, sorted(absent)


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
V1P = read(V1 / "alignment/operator_alignment.profile.yaml")
V1B = read(V1 / "alignment/consumer_bindings.yaml")
V1C = read(V1 / "operator_source_contract.yaml")
for section, block in non_grant_blocks(V1P, V1V).items():
    v1_flags = {k for k, val in block.items() if isinstance(val, bool)}
    check(
        v1_flags <= set(NON_GRANT_FLAGS[section]),
        "v1 non-grant flag missing from the pinned inventory: " + section,
    )
check(
    {k for k, val in V1B["activation_contract"].items() if isinstance(val, bool)}
    <= set(ACTIVATION_GUARDS),
    "v1 activation guard missing from the pinned inventory",
)
for name, spec in V1C["source_classes"].items():
    for key, val in spec.items():
        check(
            SOURCE_CLASS_FLAGS.get(name, {}).get(key, KeyError) == val,
            "v1 source class flag not carried: " + name + "." + key,
        )
flag_controls = {"total": 0, "failed": []}
for name, call in flag_mutants(P, V, B, C):
    flag_controls["total"] += 1
    try:
        call()
    except (ValueError, KeyError, TypeError):
        continue
    flag_controls["failed"].append(name)
    errors.append("flag mutant accepted " + name)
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
try:
    source_contract_flags(C)
except (ValueError, KeyError, TypeError) as ex:
    errors.append(str(ex))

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
coord_live_resolved, coord_live_check = 0, "NOT_EXECUTED"
if (LIVE / ".git").exists():
    try:
        coord_live_resolved = resolve_live(COORDS, coord_expected, LIVE)
        coord_live_check = "PASS"
    except ValueError as exc:
        coord_live_check = "FAIL"
        check(False, "evidence coordinates: " + str(exc))
    gh_first = next(
        i
        for i, src in enumerate(COORDS["sources"])
        if i in coord_expected and src["repository"] == "Quantum-L9/.github"
    )
    fabricated = copy.deepcopy(COORDS)
    fabricated["sources"][gh_first]["revision"] = "0" * 40
    reject(
        "coordinate-unresolvable-live",
        lambda: resolve_live(fabricated, coord_expected, LIVE),
    )
else:
    check(
        False,
        "live coordinate check NOT_EXECUTED: no Quantum-L9/.github checkout at "
        + str(LIVE),
    )
PACK_MAP = json.loads(
    (SUP / "evidence/source-revision-map.json").read_text(encoding="utf-8")
)["candidate_pack"]
pack_verified, pack_absent = 0, []
try:
    pack_verified, pack_absent = verify_pack_sums(
        SUP / "evidence/pack",
        PACK_MAP["withheld_private_material"],
        PACK_MAP.get("unlisted_in_pack_sha256sums", {}),
    )
except ValueError as exc:
    check(False, "pack SHA256SUMS: " + str(exc))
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
    "flag_mutation_controls": {
        "drop_and_flip_mutants": flag_controls["total"],
        "accepted": flag_controls["failed"],
    },
    "pack_sha256sums": {"verified": pack_verified, "withheld_absent": pack_absent},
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
        "github_live_check": coord_live_check,
        "github_resolved_in_live_checkout": coord_live_resolved,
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
