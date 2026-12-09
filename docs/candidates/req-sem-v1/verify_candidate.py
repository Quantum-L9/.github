#!/usr/bin/env python3
"""Executable verification of the REQ-SEM requirement_model@2 candidate.

Candidate evidence, not product implementation and not an auditor test. It changes
no tracked file: every check reads the repository, and the promotion rehearsal runs
in a temporary copy.

Checks:
  P1  predecessor bytes: semantics/requirement_model.yaml equals the pinned sha256,
      both in the working tree and at the candidate's authority_revision.
  P2  verbatim inheritance: requirement_classes, the seven @1 global rules and the
      @1 closure rules other than :73 are carried unchanged.
  P3  reuse resolves: every governed_by contract and every *_source coordinate the
      successor names resolves to a record and outcome map that exist today.
  P4  no consumer migrates: no profile, source class, composition or consumer binding
      names the successor, its file or its source id.
  P5  promotion rehearsal: the successor plus its two registration lines, in a
      temporary copy with a rehearsal release record, passes
      scripts/validate-semantics.py with zero FAIL lines.
  P6  blast radius: the rehearsal changes exactly the declared files; every other
      @1 consumer, after the rehearsal, equals its committed blob at HEAD (read from
      git, not the rehearsal's own copy); and this branch, measured from its merge
      base with the integration base, changes nothing under semantics/, scripts/,
      generated/ or workflows.
      Historical provenance stays bound to authority_revision: P1 pins the
      predecessor's bytes there, and P6 fails if a requirement-model source the
      successor inherits (requirement_model.yaml, resolution_model.yaml) moved since.
      Other consumers that the integration base changed since authority_revision are
      listed as INFO, not attributed to this branch.

    python3 docs/candidates/req-sem-v1/verify_candidate.py [--base REF]

--base names the integration base (default origin/main). Without it resolvable the
branch's own diff is unknown and P6 fails closed.
"""

from __future__ import annotations

import argparse
import hashlib
import itertools
import re
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[3]
LANE = ROOT / "docs/candidates/req-sem-v1"
CANDIDATE = LANE / "requirement_model_v2.candidate.yaml"
V1 = "semantics/requirement_model.yaml"
REHEARSAL_RELEASE = "v99.0.0-rehearsal"
#: The requirement-model sources the successor inherits; they must not have moved since
#: authority_revision, whatever else the integration base changed.
INHERITED = ("requirement_model.yaml", "resolution_model.yaml")

failures: list[str] = []


def check(cond: bool, label: str, detail: str = "") -> None:
    print(("PASS " if cond else "FAIL ") + label + (f": {detail}" if detail else ""))
    if not cond:
        failures.append(label)


def load(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def git_show(rev: str, path: str) -> bytes:
    return subprocess.run(
        ["git", "-C", str(ROOT), "show", f"{rev}:{path}"],
        check=True,
        capture_output=True,
    ).stdout


def contract_outcomes(contracts: dict) -> dict[str, dict]:
    return {c["id"]: c.get("outcomes") or {} for c in contracts["contracts"]}


def git(*args: str) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(ROOT), *args], capture_output=True, text=True, check=False
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    parser.add_argument("--base", default="origin/main")
    args = parser.parse_args()
    cand = load(CANDIDATE)
    succ = cand["successor_document"]
    v1 = load(ROOT / V1)
    rev = cand["authority_revision"]

    # P1
    pin = cand["predecessor_sha256"]
    tree = hashlib.sha256((ROOT / V1).read_bytes()).hexdigest()
    at_rev = hashlib.sha256(git_show(rev, V1)).hexdigest()
    check(tree == pin, "P1 predecessor bytes in working tree", tree)
    check(at_rev == pin, "P1 predecessor bytes at authority_revision", at_rev)

    # P2
    # Ordered comparisons: YAML mapping order and list order are compared as
    # sequences, so a reordering is a finding, not an equality.
    check(
        list(succ["requirement_classes"].items())
        == list(v1["requirement_classes"].items()),
        "P2 requirement_classes verbatim and in order",
    )
    check(
        list(succ["global_rules"])[: len(v1["global_rules"])]
        == list(v1["global_rules"]),
        "P2 @1 global rules lead @2 in @1 order",
    )
    kept = [r for r in v1["closure_rules"] if r in succ["closure_rules"]]
    check(
        [r for r in succ["closure_rules"] if r in v1["closure_rules"]] == kept,
        "P2 kept @1 closure rules keep @1 order",
    )
    for key, value in v1["global_rules"].items():
        check(succ["global_rules"].get(key) == value, f"P2 global rule {key}")
    replaced = (
        "duplicate_semantic_requirements_may_be_canonicalized_without_losing_provenance"
    )
    for rule in v1["closure_rules"]:
        if rule == replaced:
            check(rule not in succ["closure_rules"], "P2 @1 closure rule :73 replaced")
        else:
            check(rule in succ["closure_rules"], f"P2 closure rule {rule}")
    check(
        set(v1["requirement_entry_contract"]["hardness_domain"])
        == set(succ["requirement_entry_contract"]["hardness_domain"]),
        "P2 hardness domain unchanged",
    )

    def roles(contract: dict) -> dict[str, str]:
        out = {k: "required" for k in contract.get("required", [])}
        out.update({k: "optional" for k in contract.get("optional", [])})
        return out

    before_roles = roles(v1["requirement_entry_contract"])
    after_roles = roles(succ["requirement_entry_contract"])
    delta = {
        k: (before_roles.get(k, "absent"), after_roles.get(k, "dropped"))
        for k in sorted(set(before_roles) | set(after_roles))
        if before_roles.get(k) != after_roles.get(k)
    }
    stated = {
        "satisfaction_semantics": ("required", "dropped"),
        "satisfaction_criterion_binding": ("absent", "required"),
        "evidence_requirement": ("optional", "dropped"),
        "owner": ("optional", "required"),
        "applicability_conditions": ("absent", "optional"),
    }
    check(
        delta == stated,
        "P2 entry-contract delta is exactly the stated delta",
        str(delta),
    )
    check(succ["successor_of"] == v1["artifact_id"], "P2 successor_of names @1")
    check(succ["artifact_id"] == "l9.requirement-model/global@2", "P2 artifact id")

    # P3
    contracts = load(ROOT / "semantics/contracts.yaml")
    resolution = load(ROOT / "semantics/resolution_model.yaml")
    outcomes = contract_outcomes(contracts)
    for cid in succ["governed_by"]["contracts"]:
        check(cid in outcomes, f"P3 governed_by {cid} defined")
    for cid in v1["governed_by"]["contracts"]:
        check(cid in succ["governed_by"]["contracts"], f"P3 @1 contract {cid} kept")

    def resolve_outcome(coord: str, key: str | None = None) -> bool:
        cid, _, frag = coord.partition("#")
        if cid not in outcomes or not frag.startswith("outcomes"):
            return False
        return key is None or key in outcomes[cid]

    srcs = {
        "requirement_identity.conflict_outcome_source": (
            succ["requirement_identity"]["conflict_outcome_source"],
            "ambiguous",
        ),
        "evidence_obligation.obligation_outcome_source": (
            succ["evidence_obligation"]["obligation_outcome_source"],
            None,
        ),
        "acceptance_aggregation.outcome_source": (
            succ["acceptance_aggregation"]["outcome_source"],
            None,
        ),
        "satisfaction_evaluation_record.outcome_source": (
            succ["satisfaction_evaluation_record"]["outcome_source"],
            None,
        ),
    }
    for label, (coord, key) in srcs.items():
        check(resolve_outcome(coord, key), f"P3 {label} resolves", coord)
    hard = next(
        c for c in contracts["contracts"] if c["id"] == "l9.contract/hard-constraint@1"
    )
    for ref in succ["acceptance_aggregation"]["basis"]:
        if "hard-constraint@1." in ref:
            section, _, item = ref.split("@1.", 1)[1].partition(".")
            check(item in hard[section], f"P3 aggregation basis {section}.{item}")
    clines = (
        (ROOT / "semantics/contracts.yaml").read_text(encoding="utf-8").splitlines()
    )
    owner_of_line: dict[int, str | None] = {}
    current = None
    for n, text in enumerate(clines, 1):
        if text.startswith("- id: "):
            current = text[len("- id: ") :]
        owner_of_line[n] = current
    governing = set(succ["governed_by"]["contracts"])
    agg = succ["acceptance_aggregation"]
    for case in agg["cases"]:
        refs = [
            r for r in case.get("decided_by", []) if r.startswith("contracts.yaml:")
        ]
        for ref in refs:
            lo, _, hi = ref.split(":", 1)[1].partition("-")
            for n in range(int(lo), int(hi or lo) + 1):
                check(
                    owner_of_line.get(n) in governing,
                    f"P3 aggregation case {case['case'][:40]} cites contracts.yaml:{n} "
                    "inside a governed_by contract",
                    str(owner_of_line.get(n)),
                )
        if case["result"] == "UNKNOWN":
            check(
                bool(case.get("result_owner")) and bool(case.get("undecided_because")),
                f"P3 UNKNOWN aggregation case {case['case'][:40]} names owner and reason",
            )
        else:
            check(
                bool(case.get("decided_by")),
                f"P3 decided aggregation case {case['case'][:40]} cites its basis",
            )
    for rule in agg["rules"]:
        ok = (rule.get("status") == "derived" and bool(rule.get("decided_by"))) or (
            rule.get("status") == "proposed"
            and bool(rule.get("source"))
            and bool(rule.get("result_owner"))
        )
        check(
            ok,
            f"P3 aggregation rule {rule['rule'][:40]} is derived with a basis "
            "or proposed with a source and owner",
        )
    for case in agg["cases"]:
        if case["result"] == "UNKNOWN":
            check(
                bool(case.get("conservative_reason"))
                and bool(case.get("consistent_with")),
                f"P3 UNKNOWN case {case['case'][:40]} states a conservative reason "
                "and the admitted line it is consistent with",
            )
    facts = agg["facts"]
    hard = [c for c in agg["cases"] if c["result"] != "does_not_change_the_hard_result"]

    def matches(cond, world):
        for fact, want in cond.items():
            if fact == "any_of":
                if not any(world[f] for f in want):
                    return False
            elif world[fact] is not want:
                return False
        return True

    unknown_facts = {
        f
        for c in hard
        for k, v in c.get("condition", {}).items()
        for f in (v if k == "any_of" else [k])
        if f not in facts
    }
    check(
        all("condition" in c for c in hard) and not unknown_facts,
        f"P3 every hard case states a condition over the declared facts {sorted(unknown_facts)}",
    )
    bad = []
    for bits in itertools.product([False, True], repeat=len(facts)):
        world = dict(zip(facts, bits, strict=True))
        if not world["some_hard_requirement_applicable"] and (
            world["unsupported"] or world["unverified"]
        ):
            continue  # unsupported/unverified are facts about applicable requirements
        hits = [c["case"] for c in hard if matches(c.get("condition", {}), world)]
        if len(hits) != 1:
            bad.append((world, hits))
    check(
        not bad,
        f"P3 hard aggregation cases partition every closure: exactly one case each {bad[:2]}",
    )
    check(
        all(
            "same_identity_conflict" in c["case"]
            and (
                "same_identity_conflict" in c["condition"]
                or "same_identity_conflict" in c["condition"].get("any_of", [])
            )
            for c in hard
            if "condition" in c
        ),
        "P3 every hard case names and conditions on same_identity_conflict (E1-1)",
    )
    check(
        "admitted law only" not in CANDIDATE.read_text(encoding="utf-8").lower(),
        "P3 candidate makes no blanket derived-only claim",
    )
    check(
        {c["result"] for c in agg["cases"]}
        - {"UNKNOWN", "does_not_change_the_hard_result"}
        == set(outcomes["l9.contract/hard-constraint@1"]),
        "P3 aggregation results are exactly hard-constraint@1 outcomes",
    )
    check(
        set(outcomes["l9.contract/hard-constraint@1"])
        == {"admissible", "inadmissible", "unresolved"},
        "P3 aggregation domain is hard-constraint@1 admissible/inadmissible/unresolved",
    )
    check(
        resolution["global_rules"].get("all_resolvers_share_one_result_algebra")
        is True,
        "P3 resolution_model all_resolvers_share_one_result_algebra",
    )
    assurance = outcomes["l9.contract/assurance-and-verification@1"]
    check(
        set(assurance) == {"supported", "unsupported", "unverified"},
        "P3 assurance outcomes are the establish/refute/insufficient triple",
        str(sorted(assurance)),
    )
    check(
        "conflict_refs" in resolution["resolution_record"]["optional"],
        "P3 resolution_record.conflict_refs exists",
    )
    families = {
        f["family_id"]
        for f in (load(ROOT / "semantics/receipt_catalog.yaml")["receipts"]).values()
    }
    check(
        "l9.receipt/conformance@1" in families
        and "l9.receipt/validation@1" in families,
        "P3 receipt families the obligations reference exist",
        str(sorted(families)),
    )

    # P4
    needles = (
        "requirement_model_v2",
        "l9.requirement-model/global@2",
        "l9.source/requirement-model@2",
    )
    for path in sorted((ROOT / "semantics").glob("*.yaml")):
        text = path.read_text(encoding="utf-8")
        hits = [n for n in needles if n in text]
        check(not hits, f"P4 {path.name} names no successor coordinate", str(hits))

    # P5, P6
    with tempfile.TemporaryDirectory() as tmp:
        dst = Path(tmp) / "repo"
        shutil.copytree(
            ROOT,
            dst,
            ignore=shutil.ignore_patterns(".git", ".l9", ".cursor*", "__pycache__"),
            symlinks=True,
        )
        before = {p.name: p.read_bytes() for p in (dst / "semantics").glob("*.yaml")}

        (dst / cand["proposed_path"]).write_text(
            yaml.safe_dump(succ, sort_keys=False, width=110), encoding="utf-8"
        )
        reg = cand["proposed_registration"]["canonical_sources"]
        cs = dst / "semantics/canonical_sources.yaml"
        text = cs.read_text(encoding="utf-8")
        anchor = (
            "- id: l9.source/requirement-model@1\n"
            "  path: semantics/requirement_model.yaml\n"
            "  format: yaml\n"
            "  canonical: true\n"
            "  projection_allowed: true\n"
            "  derivation_allowed: true\n"
        )
        check(text.count(anchor) == 1, "P5 canonical_sources anchor unique")
        entry = (
            f"- id: {reg['id']}\n  path: {reg['path']}\n  format: yaml\n"
            "  canonical: true\n  projection_allowed: true\n  derivation_allowed: true\n"
        )
        cs.write_text(text.replace(anchor, anchor + entry), encoding="utf-8")
        gm = dst / "semantics/generic_compiler_manifest.yaml"
        text = gm.read_text(encoding="utf-8")
        line = "  - requirement_model.yaml\n"
        check(text.count(line) == 1, "P5 generic_compiler_manifest anchor unique")
        gm.write_text(
            text.replace(line, line + "  - requirement_model_v2.yaml\n"),
            encoding="utf-8",
        )

        base = dst / "docs/semantic-foundation"
        latest = max(
            (p for p in base.iterdir() if p.is_dir()),
            key=lambda p: [int(n) for n in re.findall(r"\d+", p.name)],
        )
        rel = base / REHEARSAL_RELEASE
        rel.mkdir()
        sem = sorted(f"semantics/{p.name}" for p in (dst / "semantics").glob("*.yaml"))
        adrs = sorted((dst / "docs/adr").glob("ADR-*.md"))
        (rel / "MANIFEST.md").write_text(
            f"# Rehearsal release (not a release; copy of {latest.name} plus the candidate)\n\n"
            f"This release contains **{len(sem)}** canonical semantic YAML files and "
            f"contains **{len(adrs)}** accepted ADRs.\n\n"
            + "".join(f"- `{p}`\n" for p in sem),
            encoding="utf-8",
        )
        (rel / "README.md").write_text("Status: rehearsal only\n", encoding="utf-8")
        (rel / "RELEASE_VALIDATION.md").write_text("rehearsal\n", encoding="utf-8")
        inv = [f"./{p}" for p in sem]
        inv += [f"./docs/adr/{p.name}" for p in adrs] + ["./docs/adr/README.md"]
        lines = [
            f"{hashlib.sha256((dst / p[2:]).read_bytes()).hexdigest()}  {p}"
            for p in inv
        ]
        lines += [
            f"{hashlib.sha256((rel / n).read_bytes()).hexdigest()}  ./{n}"
            for n in ("MANIFEST.md", "README.md", "RELEASE_VALIDATION.md")
        ]
        lines.sort(key=lambda s: s.split()[1].encode())
        (rel / "HASHES.sha256").write_text("\n".join(lines) + "\n", encoding="utf-8")

        run = subprocess.run(
            [sys.executable, str(dst / "scripts/validate-semantics.py")],
            cwd=dst,
            capture_output=True,
            text=True,
            check=False,
        )
        fails = [ln for ln in run.stdout.splitlines() if ln.startswith("FAIL")]
        for ln in fails[:20]:
            print("  " + ln)
        check(not fails, "P5 validate-semantics on the rehearsal", f"{len(fails)} FAIL")
        check(
            "RC-006" in run.stdout and not any("RC-006" in f for f in fails),
            "P5 RC-006 (registry == semantic_catalogs) passes with @2 registered",
        )

        after = {p.name: p.read_bytes() for p in (dst / "semantics").glob("*.yaml")}
        changed = sorted(n for n in before if before[n] != after.get(n))
        added = sorted(set(after) - set(before))
        check(
            changed == ["canonical_sources.yaml", "generic_compiler_manifest.yaml"],
            "P6 rehearsal changes exactly the two registration files",
            str(changed),
        )
        check(added == ["requirement_model_v2.yaml"], "P6 one new file", str(added))
        consumers = sorted(
            n
            for n, data in before.items()
            if re.search(
                rb"requirement_model\.yaml|requirement-model@1|resolution_model\.yaml|"
                rb"resolution-model@1|requirement-resolution@1|\brequirement_model\b",
                data,
            )
        )
        untouched = [n for n in consumers if n not in changed]
        print(
            f"INFO P6 consumers of @1 coordinates: {len(consumers)}: {', '.join(consumers)}"
        )
        # Independent of the copy: compare against the committed blobs at HEAD, so
        # the check is not true by construction and holds on the current base.
        for n in untouched:
            committed = git_show("HEAD", f"semantics/{n}")
            check(
                after[n] == committed,
                f"P6 consumer {n} byte-identical to HEAD after rehearsal",
            )
        # Historical provenance: the inherited sources still carry authority_revision's
        # bytes; other consumers' drift belongs to the integration base, not the branch.
        for n in INHERITED:
            check(
                git_show("HEAD", f"semantics/{n}") == git_show(rev, f"semantics/{n}"),
                f"P6 inherited source {n} unchanged since authority_revision",
            )
        drifted = [
            n
            for n in untouched
            if n not in INHERITED
            and git_show("HEAD", f"semantics/{n}") != git_show(rev, f"semantics/{n}")
        ]
        if drifted:
            print(
                "INFO P6 consumers the integration base changed since "
                f"authority_revision (not this branch): {', '.join(drifted)}"
            )
        # The base is a caller-supplied ref: resolve it to a commit SHA first, never
        # letting it reach git as an option.
        base_ref = args.base
        resolved = (
            git("rev-parse", "--verify", "--end-of-options", f"{base_ref}^{{commit}}")
            if not base_ref.startswith("-")
            else None
        )
        base_commit = (
            resolved.stdout.strip() if resolved and resolved.returncode == 0 else ""
        )
        merge_base = (
            git("merge-base", base_commit, "HEAD")
            if re.fullmatch(r"[0-9a-f]{40,64}", base_commit)
            else None
        )
        if merge_base is None or merge_base.returncode != 0:
            check(
                False,
                "P6 this branch's diff is measurable",
                f"no merge base with {base_ref!r}",
            )
        else:
            base_sha = merge_base.stdout.strip()
            tracked = git(
                "diff",
                "--name-only",
                base_sha,
                "HEAD",
                "--",
                "semantics",
                "scripts",
                "generated",
                ".github/workflows",
            )
            changed_paths = tracked.stdout.split()
            check(
                tracked.returncode == 0 and not changed_paths,
                "P6 this branch changes nothing under semantics/scripts/generated/workflows",
                f"since merge base {base_sha[:12]} with {args.base}: {changed_paths}",
            )

    print(f"RESULT {'PASS' if not failures else 'FAIL'} ({len(failures)} failing)")
    return 0 if not failures else 1


if __name__ == "__main__":
    sys.exit(main())
