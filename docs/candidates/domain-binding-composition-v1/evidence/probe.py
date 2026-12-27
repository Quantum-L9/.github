"""Probe for the domain binding composition candidate pack. Evidence, not a validator.

Run from the repository root with an interpreter that has PyYAML:

    python docs/candidates/domain-binding-composition-v1/evidence/probe.py [OLD_SCHEMA_FILE]

It feeds hostile result documents to result_schema.candidate.yaml through the repository's own
l9.schema-definition/v1 interpreter (scripts/fixture_conformance_ir.py schema_violations), checks
the document-decidable `rules` on documents the shape accepts, replays member selection for every
binding, and looks up the composition profile of every bound profile. OLD_SCHEMA_FILE is an
earlier copy of the schema to compare against. Exit status 1 when a case is not refused.
"""

import copy
import sys
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(root / "scripts"))
from fixture_conformance_ir import schema_violations

PACK = root / "docs/candidates/domain-binding-composition-v1"
new = yaml.safe_load((PACK / "result_schema.candidate.yaml").read_text())
old = yaml.safe_load(Path(sys.argv[1]).read_text()) if len(sys.argv) > 1 else None


def desc(s):
    return {k: s[k] for k in ("type", "required", "properties") if k in s}


def D(c):
    return "sha256:" + c * 64


REV = {"repository": "Quantum-L9/.github", "commit": "a" * 40}
REQS = list(new["properties"]["criteria"]["required"])
BIND = "l9.domain-consumer-binding/gar@2"


def member(profile, activation="required"):
    dom = profile.split("/")[1]
    return {
        "profile_ref": profile,
        "profile_digest": D("1"),
        "composition_profile_ref": "l9.compose/" + dom,
        "composition_profile_digest": D("2"),
        "composition_digest": D("3"),
        "output_schema": "l9.composed-projection.domain." + dom,
        "revision": dict(REV),
        "sources": [{"source_ref": "l9.source/x@1", "source_digest": D("4")}],
        "activation": activation,
        "engines": {
            "projection": [{"compiler": "c", "version": "1"}],
            "composition": {"compiler": "c", "version": "1"},
        },
    }


def base():
    return {
        "schema": "l9.domain-composition-result/v1",
        "binding": {"ref": BIND, "digest": D("5")},
        "governing_revision": dict(REV),
        "revision_compatibility": [],
        "members": [
            member("l9.projection/architecture@1"),
            member("l9.projection/governance@1"),
        ],
        "not_activated": [
            {
                "profile_ref": "l9.projection/signals@1",
                "activation_condition": "explicit_task_requirement",
            }
        ],
        "contracts": [
            {
                "ref": "l9.contract/domain-composition-compatibility@1",
                "catalog_digest": D("6"),
            },
            {
                "ref": "l9.contract/domain-composition-provenance@1",
                "catalog_digest": D("6"),
            },
        ],
        "criteria": {r: {"result": "satisfied", "evidence": ["read"]} for r in REQS},
        "outcome": "compatible",
        "unresolved": [],
        "generated_by": {
            "engine_contract": "l9.compiler/composition-engine@2",
            "compiler": "c",
            "version": "1",
        },
        "result_digest": D("7"),
    }


def old_form(doc):
    """The same document in the shape of the schema old schema (criteria as a list)."""
    d = copy.deepcopy(doc)
    if isinstance(d.get("criteria"), dict):
        d["criteria"] = [
            dict(requirement=k, **v) if isinstance(v, dict) else v
            for k, v in d["criteria"].items()
        ]
    return d


def mut(fn):
    d = base()
    fn(d)
    return d


CLAIM = "members_carrying_different_claim_classes_are_kept_distinct"
shape_cases = {
    "S01 compatible, claim-class criterion left out": mut(
        lambda d: d["criteria"].pop(CLAIM)
    ),
    "S02 compatible, one criterion of six": mut(
        lambda d: d.update(criteria={REQS[0]: d["criteria"][REQS[0]]})
    ),
    "S03 a null member": mut(lambda d: d["members"].append(None)),
    "S04 a member without composition_digest": mut(
        lambda d: d["members"][0].pop("composition_digest")
    ),
    "S05 a criterion with no result": mut(
        lambda d: d["criteria"][REQS[2]].pop("result")
    ),
    "S06 a criterion with result maybe": mut(
        lambda d: d["criteria"][REQS[2]].update(result="maybe")
    ),
    "S07 binding digest is latest": mut(lambda d: d["binding"].update(digest="latest")),
    "S08 a member profile_digest that is not a digest": mut(
        lambda d: d["members"][1].update(profile_digest="abc")
    ),
    "S09 a null not_activated entry": mut(lambda d: d["not_activated"].append(None)),
    "S10 a contract without catalog_digest": mut(
        lambda d: d["contracts"][0].pop("catalog_digest")
    ),
    "S11 a null unresolved entry": mut(lambda d: d["unresolved"].append(None)),
    "S12 a member without revision": mut(lambda d: d["members"][0].pop("revision")),
    "S13 no generated_by": mut(lambda d: d.pop("generated_by")),
    "S14 a criterion with empty evidence": mut(
        lambda d: d["criteria"][REQS[0]].update(evidence=[])
    ),
    "S15 a member source without source_digest": mut(
        lambda d: d["members"][0]["sources"][0].pop("source_digest")
    ),
    "S16 outcome is fine (bad enum)": mut(lambda d: d.update(outcome="fine")),
    "S17 no members": mut(lambda d: d.update(members=[])),
    "S18 malformed result_digest": mut(lambda d: d.update(result_digest="sha256:xyz")),
}


def rule_violations(d):
    out = []
    crit = d["criteria"]
    res = [c["result"] for c in crit.values()]
    blocking = [u for u in d["unresolved"] if u.get("blocks") == "binding_activation"]
    if set(crit) != set(REQS):
        out.append(
            "criteria_has_exactly_the_six_requires_items_of_the_compatibility_contract_as_keys_and_no_other_key"
        )
    if d["outcome"] == "compatible" and any(r != "satisfied" for r in res):
        out.append("compatible_requires_every_criterion_to_be_satisfied")
    if "violated" in res and d["outcome"] != "incompatible":
        out.append("any_violated_criterion_makes_the_outcome_incompatible")
    if "unresolved" in res and "violated" not in res and d["outcome"] != "unresolved":
        out.append(
            "any_unresolved_criterion_without_a_violated_one_makes_the_outcome_unresolved"
        )
    if blocking and "violated" not in res and d["outcome"] != "unresolved":
        out.append(
            "an_unresolved_entry_that_blocks_binding_activation_makes_the_outcome_unresolved_unless_a_criterion_is_violated"
        )
    refs = [m["profile_ref"] for m in d["members"]]
    if len(refs) != len(set(refs)) or set(refs) & {
        n["profile_ref"] for n in d["not_activated"]
    }:
        out.append(
            "a_profile_is_a_member_at_most_once_and_is_never_both_a_member_and_not_activated"
        )
    declared = [
        tuple(sorted(r.items()))
        for dec in d["revision_compatibility"]
        for r in dec["revisions"]
    ]
    gov = tuple(sorted(d["governing_revision"].items()))
    differs = [m for m in d["members"] if tuple(sorted(m["revision"].items())) != gov]
    uncovered = [
        m
        for m in differs
        if tuple(sorted(m["revision"].items())) not in declared or gov not in declared
    ]
    if uncovered and crit[REQS[1]]["result"] == "satisfied":
        out.append(
            "a_member_revision_that_differs_from_governing_revision_is_named_by_a_recorded_compatibility_declaration_or_the_revision_criterion_is_not_satisfied"
        )
    want = [
        "l9.contract/domain-composition-compatibility@1",
        "l9.contract/domain-composition-provenance@1",
    ]
    if sorted(c["ref"] for c in d["contracts"]) != want:
        out.append(
            "contracts_names_each_of_the_two_governing_composition_contracts_exactly_once"
        )
    return out


rule_cases = {
    "R01 a seventh criterion key": mut(
        lambda d: d["criteria"].update(extra={"result": "satisfied", "evidence": ["x"]})
    ),
    "R02 compatible with the claim-class criterion unresolved": mut(
        lambda d: d["criteria"][CLAIM].update(result="unresolved")
    ),
    "R03 unresolved outcome with a violated criterion": mut(
        lambda d: (
            d["criteria"][REQS[2]].update(result="violated"),
            d.update(outcome="unresolved"),
        )
    ),
    "R04 incompatible outcome, one criterion unresolved, none violated": mut(
        lambda d: (
            d["criteria"][CLAIM].update(result="unresolved"),
            d.update(outcome="incompatible"),
        )
    ),
    "R05 compatible with a coordinate that blocks binding_activation": mut(
        lambda d: d["unresolved"].append(
            {
                "origin": BIND,
                "coordinate": "repository_ref",
                "reason": "none known",
                "blocks": "binding_activation",
            }
        )
    ),
    "R06 one profile both a member and not activated": mut(
        lambda d: d["members"].append(
            member("l9.projection/signals@1", "explicit_task_requirement")
        )
    ),
    "R07 a member at another revision, no declaration, revision criterion satisfied": mut(
        lambda d: d["members"][1]["revision"].update(commit="b" * 40)
    ),
    "R08 the compatibility contract recorded twice, provenance not at all": mut(
        lambda d: d["contracts"][1].update(
            ref="l9.contract/domain-composition-compatibility@1"
        )
    ),
}

print("== base document ==")
print(
    "new shape:",
    schema_violations(base(), desc(new)) or "ACCEPTED",
    "| rules:",
    rule_violations(base()) or "none violated",
)
print("\n== shape cases (schema_violations) ==")
fails = 0
for name, doc in shape_cases.items():
    got = schema_violations(doc, desc(new))
    before = (
        ("REFUSED" if schema_violations(old_form(doc), desc(old)) else "ACCEPTED")
        if old
        else "n/a"
    )
    fails += not got
    print(
        f"{name}\n    old schema: {before}\n    now: {'REFUSED ' + got[0] if got else 'ACCEPTED'}"
    )
print("\n== rule cases (shape accepts, a rule refuses) ==")
for name, doc in rule_cases.items():
    shape = schema_violations(doc, desc(new))
    rules = rule_violations(doc) if not shape else []
    fails += bool(shape) or not rules
    print(
        f"{name}\n    shape: {'REFUSED ' + shape[0] if shape else 'ACCEPTED'}\n    rules: {rules or 'NONE VIOLATED'}"
    )

print("\n== member selection over every binding on this tree ==")
cat = yaml.safe_load((root / "semantics/domain_consumer_bindings.yaml").read_text())


def select(binding, pairs):
    cond = [(c["profile"], c["activation"]) for c in binding.get("conditional") or []]
    bad = [p for p in pairs if p not in cond]
    if bad:
        return None, None
    return list(binding["requires"]) + [p for p, a in cond if (p, a) in pairs], [
        p for p, a in cond if (p, a) not in pairs
    ]


def select_by_condition(binding, conditions):  # the rule old schema
    return list(binding["requires"]) + [
        c["profile"]
        for c in binding.get("conditional") or []
        if c["activation"] in conditions
    ]


checked = 0
for b in cat["bindings"]:
    for c in b.get("conditional") or []:
        m, n = select(b, [(c["profile"], c["activation"])])
        ok = (
            m == list(b["requires"]) + [c["profile"]]
            and len(n) == len(b["conditional"]) - 1
        )
        checked += 1
        fails += not ok
gar2 = next(b for b in cat["bindings"] if b["id"] == BIND)
m, n = select(gar2, [("l9.projection/signals@1", "explicit_task_requirement")])
print("bindings:", len(cat["bindings"]), "| single-pair requests checked:", checked)
print("gar@2 + signals@1, pair rule    :", m, "| not_activated:", n)
print(
    "gar@2 + signals@1, condition rule:",
    select_by_condition(gar2, {"explicit_task_requirement"}),
)
print(
    "gar@2, undeclared pair (signals@1, hosted_skill_requirement):",
    select(gar2, [("l9.projection/signals@1", "hosted_skill_requirement")])[0]
    or "REFUSED",
)
shared = {
    b["id"].split("/")[1]: sum(
        1
        for c in b.get("conditional") or []
        if c["activation"] == "explicit_task_requirement"
    )
    for b in cat["bindings"]
}
print("conditional domains on explicit_task_requirement, per binding:", shared)
print(
    "required domains per binding, minimum:",
    min(len(b["requires"]) for b in cat["bindings"]),
)

print("\n== composition profile of every bound profile ==")
comp = yaml.safe_load((root / "semantics/composition_profiles.yaml").read_text())[
    "profiles"
]
by_proj = {}
for p in comp:
    pp = (p.get("composes") or {}).get("projection_profile")
    if pp:
        by_proj.setdefault(pp, []).append(p["id"])
bound = sorted(
    {
        x
        for b in cat["bindings"]
        for x in list(b["requires"])
        + [c["profile"] for c in b.get("conditional") or []]
    }
)
for pp in bound:
    ids = by_proj.get(pp, [])
    dom = pp.split("/")[1].split("@")[0]
    fails += len(ids) != 1
    print(
        f"{pp} -> {ids}"
        + ("   <- not l9.compose/<domain>@1" if ids != [f"l9.compose/{dom}@1"] else "")
    )
model = yaml.safe_load((root / "semantics/domain_projection_model.yaml").read_text())
print(
    "profiles the domain model maps:",
    sorted(d["projection_profile"] for d in model["domains"])
    == sorted(p for p in bound if p.endswith("@1")),
    "(it lists",
    len(model["domains"]),
    "domains, all version 1)",
)

print("\n== O1: admitted schemas with an untyped items block ==")
cp = yaml.safe_load((root / "semantics/composed_projection.schema.yaml").read_text())
doc = {
    "schema": "l9.composed-projection/v1",
    "composition_profile": {"ref": "x", "digest": "y"},
    "components": [None, {}],
    "payload": {},
    "composition_digest": D("8"),
}
print(
    "composed_projection, components [null, {}]:",
    schema_violations(doc, desc(cp)) or "ACCEPTED",
)
rc = yaml.safe_load((root / "semantics/compiler_receipt.schema.yaml").read_text())
print(
    "compiler_receipt inputs.items declares type:",
    "type" in rc["properties"]["inputs"]["items"],
)
print("\nPROBE", "FAILED" if fails else "PASSED", f"({fails} unexpected)")
sys.exit(1 if fails else 0)
