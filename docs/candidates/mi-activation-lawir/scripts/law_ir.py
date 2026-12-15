#!/usr/bin/env python3
"""Candidate validator for l9.law-ir/v1 (MI-ACTIVATION Lane B, B1). Not admitted.

Read-only and deterministic. Shape is checked with the repository's own
l9.schema-definition/v1 interpreter (``scripts/fixture_conformance_ir.py``,
``schema_violations``), reused unchanged. Every document-decidable semantic rule
of ``semantics/law_ir.schema.yaml`` (this candidate pack) is checked here and
reported as ``(rule, location, message)``, where ``rule`` is the exact
``semantic_rules`` string, so a negative fixture names the rule it falsifies.

This validator is a structural and typing checker. It decides no query, runs no
solver and never reports SAT, UNSAT, PASS or FAIL for a query: those belong to
the provider bound for ``logic-sat/v1`` (solver_catalog.yaml), which this pack
does not supply.

Usage:
  law_ir.py suite  --fixtures <dir> --schema <law_ir.schema.yaml>
  law_ir.py digest <law-ir.yaml>                    # print the normalized digest
  law_ir.py record-digest <yaml> <list-key> <id>    # semantic digest of one owner record
  law_ir.py mapping-digest <yaml> <key>             # semantic digest of one top-level mapping
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path
from typing import Any

import yaml

REPO_ROOT = Path(__file__).resolve().parents[4]
sys.path.insert(0, str(REPO_ROOT / "scripts"))
from fixture_conformance_ir import schema_violations, semantic_digest

STRUCTURAL = "structural"
Violation = tuple[str, str, str]

# --- rule strings (law_ir.schema.yaml#semantic_rules) -------------------------
R_DIGEST = "law_ir_digest_is_the_semantic_digest_of_the_normalized_document_without_law_ir_digest"
R_SOURCE = "law_source_names_owner_artifact_locator_full_revision_and_semantic_digest"
R_NAMES = "sort_variable_invariant_transition_branch_query_and_unresolved_ids_are_unique_within_their_scope"
R_SORT = "every_variable_names_a_builtin_or_declared_sort_and_every_enum_sort_declares_at_least_one_unique_value"
R_BOUNDS = "every_int_variable_declares_integer_bounds_min_le_max_and_no_bool_or_enum_variable_declares_bounds"
R_NODE = "every_expression_node_is_exactly_one_of_const_sym_var_or_op"
R_UNDECL = "every_var_node_names_a_declared_variable"
R_SYM = "every_sym_node_names_a_declared_enum_sort_and_one_of_its_values"
R_FRAGMENT = "every_operator_is_a_qf_lia_operator_and_anything_outside_the_fragment_is_listed_in_unresolved_never_encoded"
R_TYPE = "every_operator_receives_operands_of_its_declared_sorts_and_arity"
R_LINEAR = "scale_takes_an_integer_literal_coefficient_so_every_term_is_linear"
R_CONTEXT = "state_variables_carry_at_pre_or_post_only_in_step_contexts_and_input_and_observation_variables_never_carry_at"
R_READS = "guards_updates_and_observation_values_read_only_pre_state_and_input_and_invariants_read_only_their_declared_context"
R_BOOL = "initial_invariants_and_guards_are_boolean"
R_TRANS = "every_branch_and_otherwise_assigns_every_state_variable_exactly_once_by_update_or_frame_and_updates_target_only_state_variables"
R_OBS = "every_branch_and_otherwise_observes_every_observation_variable_exactly_once_with_orders_1_to_n"
R_VACUOUS = "no_initial_invariant_or_guard_normalizes_to_a_constant_and_no_branch_guard_repeats_an_earlier_guard_of_its_transition"
R_QUERY = "every_query_names_a_declared_kind_existing_subjects_and_its_kind_specific_parameters_and_carries_no_sat_or_unsat_meaning_of_its_own"
R_BOUNDED_K = "bounded_reachability_declares_an_explicit_integer_k_of_at_least_1"
R_REFINE = "refinement_names_distinct_concrete_and_abstract_transitions"
R_OBLIG = "every_law_obligation_is_realized_by_existing_model_elements_or_names_an_unresolved_entry"
R_UNRES = (
    "every_unresolved_entry_names_a_declared_reason_and_an_obligation_or_source_locator"
)
R_PROV = "provenance_names_the_ir_transition_from_the_catalog_and_its_operations"

BUILTIN_SORTS = {"bool", "int"}
OPS: dict[str, dict[str, Any]] = {
    "and": {"args": "bool+", "result": "bool"},
    "or": {"args": "bool+", "result": "bool"},
    "not": {"args": ["bool"], "result": "bool"},
    "implies": {"args": ["bool", "bool"], "result": "bool"},
    "iff": {"args": ["bool", "bool"], "result": "bool"},
    "eq": {"args": "same2", "result": "bool"},
    "ne": {"args": "same2", "result": "bool"},
    "lt": {"args": ["int", "int"], "result": "bool"},
    "le": {"args": ["int", "int"], "result": "bool"},
    "gt": {"args": ["int", "int"], "result": "bool"},
    "ge": {"args": ["int", "int"], "result": "bool"},
    "add": {"args": "int+", "result": "int"},
    "sub": {"args": ["int", "int"], "result": "int"},
    "neg": {"args": ["int"], "result": "int"},
    "scale": {"args": ["int"], "result": "int"},
    "ite": {"args": "ite", "result": "ite"},
}
COMMUTATIVE = {"and", "or", "add", "eq", "ne", "iff"}
QUERY_KINDS = {
    "consistency",
    "initial_invariant",
    "inductive_preservation",
    "bounded_reachability",
    "refinement",
}
UNRESOLVED_REASONS = {
    "outside_fragment",
    "unbounded_domain",
    "external_time_authority",
    "identity_semantics",
    "other_owner_law",
    "not_modelled_in_this_revision",
}
ID_RE = re.compile(r"^[a-z][a-z0-9_.]*$")
REV_RE = re.compile(r"^[0-9a-f]{40}$")


# --- normalization and digest -------------------------------------------------
def _canon(value: Any) -> str:
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def normalize_expr(node: Any) -> Any:
    if not isinstance(node, dict) or "op" not in node:
        return node
    out = dict(node)
    args = [normalize_expr(a) for a in node.get("args") or []]
    if node["op"] in ("and", "or"):
        flat: list[Any] = []
        for a in args:
            if isinstance(a, dict) and a.get("op") == node["op"]:
                flat.extend(a["args"])
            else:
                flat.append(a)
        args = flat
    if node["op"] in COMMUTATIVE:
        args = sorted(args, key=_canon)
    out["args"] = args
    return out


def _norm_branch(branch: dict) -> dict:
    b = dict(branch)
    if "guard" in b:
        b["guard"] = normalize_expr(b["guard"])
    # Entries are normalized only when they are mappings; a malformed entry is kept
    # as it is (the shape check rejects it) so normalization never raises.
    # Sorting by canonical JSON is deterministic for any entry; updates and
    # observations keep their target and order fields, so nothing is lost.
    for key in ("updates", "observations"):
        entries = b.get(key)
        if isinstance(entries, list):
            b[key] = sorted(
                (
                    {**e, "value": normalize_expr(e.get("value"))}
                    if isinstance(e, dict)
                    else e
                    for e in entries
                ),
                key=_canon,
            )
    if isinstance(b.get("frame"), list):
        b["frame"] = sorted(b["frame"], key=_canon)
    return b


def normalize(doc: dict) -> dict:
    """Deterministic normal form: declarations sorted by id, commutative operands
    sorted, nested and/or flattened. Branch order is semantic and is kept."""
    d = json.loads(json.dumps(doc))
    d.pop("law_ir_digest", None)
    for key in ("sorts", "variables", "invariants", "queries", "unresolved"):
        if isinstance(d.get(key), list):
            d[key] = sorted(
                d[key],
                key=lambda e: (
                    str(e.get("id", e.get("name", ""))) if isinstance(e, dict) else ""
                ),
            )
    if isinstance(d.get("initial"), dict):
        d["initial"] = normalize_expr(d["initial"])
    for inv in d.get("invariants") or []:
        if isinstance(inv, dict):
            inv["expr"] = normalize_expr(inv.get("expr"))
    for t in d.get("transitions") or []:
        if not isinstance(t, dict):
            continue
        t["branches"] = [
            _norm_branch(b) for b in t.get("branches") or [] if isinstance(b, dict)
        ]
        if isinstance(t.get("otherwise"), dict):
            t["otherwise"] = _norm_branch(t["otherwise"])
    if isinstance(d.get("transitions"), list):
        d["transitions"] = sorted(
            d["transitions"],
            key=lambda t: str(t.get("id", "")) if isinstance(t, dict) else "",
        )
    return d


def law_ir_digest(doc: dict) -> str:
    return semantic_digest(normalize(doc))


# --- expression checking ------------------------------------------------------
class Ctx:
    """Which variables an expression may read, and whether state reads carry at."""

    def __init__(
        self,
        name: str,
        step: bool,
        allow_post: bool,
        allow_input: bool,
        allow_obs: bool,
    ):
        self.name, self.step = name, step
        self.allow_post, self.allow_input, self.allow_obs = (
            allow_post,
            allow_input,
            allow_obs,
        )


def _const_fold(node: Any) -> Any:
    """Return a Python bool/int when the node folds to a constant, else None."""
    if not isinstance(node, dict):
        return None
    if "const" in node:
        return node["const"]
    if "op" not in node:
        return None
    vals = [_const_fold(a) for a in node.get("args") or []]
    op = node["op"]
    if op == "and":
        if any(v is False for v in vals):
            return False
        return True if all(v is True for v in vals) else None
    if op == "or":
        if any(v is True for v in vals):
            return True
        return False if all(v is False for v in vals) else None
    if any(v is None for v in vals):
        # x == x and x != x fold even over variables
        if (
            op in ("eq", "ne")
            and len(vals) == 2
            and _canon(node["args"][0]) == _canon(node["args"][1])
        ):
            return op == "eq"
        return None
    try:
        if op == "not":
            return not vals[0]
        if op == "implies":
            return (not vals[0]) or vals[1]
        if op in ("iff", "eq"):
            return vals[0] == vals[1]
        if op == "ne":
            return vals[0] != vals[1]
        if op in ("lt", "le", "gt", "ge"):
            a, b = vals
            return {"lt": a < b, "le": a <= b, "gt": a > b, "ge": a >= b}[op]
        if op == "add":
            return sum(vals)
        if op == "sub":
            return vals[0] - vals[1]
        if op == "neg":
            return -vals[0]
        if op == "scale":
            return node["k"] * vals[0]
        if op == "ite":
            return vals[1] if vals[0] else vals[2]
    except (TypeError, IndexError, KeyError):
        return None
    return None


def check_expr(
    node: Any, ctx: Ctx, env: dict, loc: str, out: list[Violation]
) -> str | None:
    """Type-check one expression node; return its sort or None after a violation."""
    variables, sorts = env["variables"], env["sorts"]
    if not isinstance(node, dict):
        out.append((R_NODE, loc, "expression node is not a mapping"))
        return None
    kinds = [k for k in ("const", "sym", "var", "op") if k in node]
    if len(kinds) != 1:
        out.append((R_NODE, loc, f"node has {kinds or 'no'} kind keys"))
        return None
    kind = kinds[0]
    if kind == "const":
        v = node["const"]
        if isinstance(v, bool):
            return "bool"
        if isinstance(v, int):
            return "int"
        out.append((R_NODE, loc, "const is neither boolean nor integer"))
        return None
    if kind == "sym":
        sort = node.get("sort")
        if (
            sort not in sorts
            or sorts[sort].get("kind") != "enum"
            or node["sym"] not in (sorts[sort].get("values") or [])
        ):
            out.append(
                (
                    R_SYM,
                    loc,
                    f"sym {node.get('sym')!r} is not a value of enum sort {sort!r}",
                )
            )
            return None
        return sort
    if kind == "var":
        name = node["var"]
        if name not in variables:
            out.append((R_UNDECL, loc, f"undeclared variable {name!r}"))
            return None
        var = variables[name]
        role = var.get("role")
        at = node.get("at")
        if role == "state":
            if ctx.step and at not in ("pre", "post"):
                out.append(
                    (
                        R_CONTEXT,
                        loc,
                        f"state variable {name!r} needs at: pre|post in {ctx.name}",
                    )
                )
                return None
            if not ctx.step and at is not None:
                out.append(
                    (
                        R_CONTEXT,
                        loc,
                        f"state variable {name!r} carries at in single-state {ctx.name}",
                    )
                )
                return None
            if at == "post" and not ctx.allow_post:
                out.append((R_READS, loc, f"{ctx.name} reads post-state {name!r}"))
                return None
        else:
            if at is not None:
                out.append((R_CONTEXT, loc, f"{role} variable {name!r} carries at"))
                return None
            if role == "input" and not ctx.allow_input:
                out.append((R_READS, loc, f"{ctx.name} reads input {name!r}"))
                return None
            if role == "observation" and not ctx.allow_obs:
                out.append((R_READS, loc, f"{ctx.name} reads observation {name!r}"))
                return None
        return var.get("sort")
    op = node["op"]
    if op not in OPS:
        out.append((R_FRAGMENT, loc, f"operator {op!r} is outside QF_LIA"))
        return None
    args = node.get("args")
    if not isinstance(args, list):
        out.append((R_TYPE, loc, f"operator {op!r} has no args list"))
        return None
    got = [check_expr(a, ctx, env, f"{loc}.args[{i}]", out) for i, a in enumerate(args)]
    if any(g is None for g in got):
        return None
    spec = OPS[op]["args"]
    if op == "scale":
        k = node.get("k")
        if not (isinstance(k, int) and not isinstance(k, bool)):
            out.append((R_LINEAR, loc, "scale coefficient k is not an integer literal"))
            return None
    if spec == "bool+":
        ok = len(got) >= 2 and all(g == "bool" for g in got)
    elif spec == "int+":
        ok = len(got) >= 2 and all(g == "int" for g in got)
    elif spec == "same2":
        ok = len(got) == 2 and got[0] == got[1]
    elif spec == "ite":
        ok = len(got) == 3 and got[0] == "bool" and got[1] == got[2]
        if ok:
            return got[1]
    else:
        ok = got == spec
    if not ok:
        out.append((R_TYPE, loc, f"operator {op!r} got operands {got}"))
        return None
    return OPS[op]["result"]


def _expect_bool(
    node: Any, ctx: Ctx, env: dict, loc: str, out: list[Violation]
) -> None:
    sort = check_expr(node, ctx, env, loc, out)
    if sort is not None and sort != "bool":
        out.append((R_BOOL, loc, f"{ctx.name} has sort {sort}, not bool"))
        return
    if sort == "bool" and _const_fold(node) is not None:
        out.append(
            (
                R_VACUOUS,
                loc,
                f"{ctx.name} normalizes to the constant {_const_fold(node)}",
            )
        )


# --- document rules -----------------------------------------------------------
def _unique(items: Any, key: str, scope: str, out: list[Violation]) -> dict:
    seen: dict = {}
    for i, item in enumerate(items or []):
        ident = item.get(key) if isinstance(item, dict) else None
        if not isinstance(ident, str) or not ID_RE.match(ident) or ident in seen:
            out.append(
                (
                    R_NAMES,
                    f"$.{scope}[{i}]",
                    f"missing, malformed or duplicate {key} {ident!r}",
                )
            )
            continue
        seen[ident] = item
    return seen


def _is_name(value: Any) -> bool:
    return isinstance(value, str) and bool(value)


def _names(value: Any) -> list[str] | None:
    """A list of non-empty strings, or None when it is anything else."""
    if isinstance(value, list) and all(_is_name(v) for v in value):
        return list(value)
    return None


def _check_branch(
    branch: dict, loc: str, env: dict, out: list[Violation], guarded: bool
) -> None:
    variables = env["variables"]
    if guarded:
        _expect_bool(
            branch.get("guard"),
            Ctx("guard", True, False, True, False),
            env,
            f"{loc}.guard",
            out,
        )
    elif "guard" in branch:
        out.append((R_TRANS, loc, "otherwise carries a guard"))
    state_vars = {n for n, v in variables.items() if v.get("role") == "state"}
    obs_vars = {n for n, v in variables.items() if v.get("role") == "observation"}
    assigned: list[str] = []
    for j, upd in enumerate(branch.get("updates") or []):
        target = upd.get("target") if isinstance(upd, dict) else None
        if not _is_name(target) or target not in state_vars:
            out.append(
                (
                    R_TRANS,
                    f"{loc}.updates[{j}]",
                    f"update target {target!r} is not a state variable",
                )
            )
            continue
        assigned.append(target)
        sort = check_expr(
            upd.get("value"),
            Ctx("update", True, False, True, False),
            env,
            f"{loc}.updates[{j}].value",
            out,
        )
        if sort is not None and sort != variables[target].get("sort"):
            out.append(
                (R_TYPE, f"{loc}.updates[{j}]", f"update of {target!r} has sort {sort}")
            )
    for name in branch.get("frame") or []:
        if not _is_name(name) or name not in state_vars:
            out.append((R_TRANS, f"{loc}.frame", f"frame names non-state {name!r}"))
            continue
        assigned.append(name)
    if sorted(assigned) != sorted(state_vars):
        out.append(
            (
                R_TRANS,
                loc,
                f"state variables not assigned exactly once: assigned {sorted(assigned)}",
            )
        )
    observed: list[str] = []
    orders: list[Any] = []
    for j, obs in enumerate(branch.get("observations") or []):
        if not isinstance(obs, dict):
            obs = {}
        target = obs.get("target")
        orders.append(obs.get("order"))
        if not _is_name(target) or target not in obs_vars:
            out.append(
                (
                    R_OBS,
                    f"{loc}.observations[{j}]",
                    f"observation target {target!r} is not an observation variable",
                )
            )
            continue
        observed.append(target)
        sort = check_expr(
            obs.get("value"),
            Ctx("observation", True, False, True, False),
            env,
            f"{loc}.observations[{j}].value",
            out,
        )
        if sort is not None and sort != variables[target].get("sort"):
            out.append(
                (
                    R_TYPE,
                    f"{loc}.observations[{j}]",
                    f"observation {target!r} has sort {sort}",
                )
            )
    int_orders = sorted(
        o for o in orders if isinstance(o, int) and not isinstance(o, bool)
    )
    if sorted(observed) != sorted(obs_vars) or int_orders != list(
        range(1, len(orders) + 1)
    ):
        out.append(
            (
                R_OBS,
                loc,
                f"observations {observed} orders {orders} do not cover {sorted(obs_vars)} as 1..n",
            )
        )


def law_ir_violations(doc: dict, schema: dict) -> list[Violation]:
    descriptor = {
        k: schema[k] for k in ("type", "required", "properties") if k in schema
    }
    shape = [(STRUCTURAL, "$", m) for m in schema_violations(doc, descriptor)]
    if shape:
        return shape
    out: list[Violation] = []

    # identity, source, provenance
    law = doc["law"]
    src = law["source"]
    if not (
        REV_RE.match(str(src.get("revision", "")))
        and str(src.get("digest", "")).startswith("sha256:")
        and law.get("owner")
        and src.get("artifact")
        and src.get("locator")
    ):
        out.append(
            (
                R_SOURCE,
                "$.law.source",
                "owner, artifact, locator, 40-hex revision or semantic digest missing",
            )
        )
    for i, sup in enumerate(law.get("supporting") or []):
        if not (
            REV_RE.match(str(sup.get("revision", "")))
            and str(sup.get("digest", "")).startswith("sha256:")
        ):
            out.append(
                (
                    R_SOURCE,
                    f"$.law.supporting[{i}]",
                    "supporting source lacks revision or digest",
                )
            )
    prov = doc["provenance"]
    if prov.get("ir_transition") != {
        "from": "l9.contract-ir/v1",
        "to": "l9.law-ir/v1",
    } or sorted(prov.get("operations") or []) != ["derivation", "formalization"]:
        out.append(
            (
                R_PROV,
                "$.provenance",
                "ir_transition/operations do not match ir_catalog contract-ir -> law-ir",
            )
        )

    # declarations
    sorts: dict[str, dict] = {"bool": {"kind": "bool"}, "int": {"kind": "int"}}
    for sid, s in _unique(doc.get("sorts"), "id", "sorts", out).items():
        values = s.get("values") or []
        if (
            sid in BUILTIN_SORTS
            or s.get("kind") != "enum"
            or not values
            or len(set(values)) != len(values)
        ):
            out.append(
                (
                    R_SORT,
                    f"$.sorts[{sid}]",
                    "enum sort needs a non-builtin id and unique values",
                )
            )
        sorts[sid] = s
    variables = _unique(doc.get("variables"), "name", "variables", out)
    for name, v in variables.items():
        if v.get("sort") not in sorts:
            out.append(
                (R_SORT, f"$.variables[{name}]", f"unknown sort {v.get('sort')!r}")
            )
            continue
        bounds = v.get("bounds")
        if v["sort"] == "int":
            lo, hi = (bounds or {}).get("min"), (bounds or {}).get("max")
            if (
                not all(
                    isinstance(x, int) and not isinstance(x, bool) for x in (lo, hi)
                )
                or lo > hi
            ):
                out.append(
                    (
                        R_BOUNDS,
                        f"$.variables[{name}]",
                        "int variable needs integer bounds min <= max",
                    )
                )
        elif bounds is not None:
            out.append(
                (R_BOUNDS, f"$.variables[{name}]", "non-int variable declares bounds")
            )
    env = {"variables": variables, "sorts": sorts}

    # initial and invariants
    _expect_bool(
        doc["initial"],
        Ctx("initial", False, False, False, False),
        env,
        "$.initial",
        out,
    )
    invariants = _unique(doc.get("invariants"), "id", "invariants", out)
    for iid, inv in invariants.items():
        step = inv.get("kind") == "step"
        _expect_bool(
            inv.get("expr"),
            Ctx(f"{inv.get('kind')} invariant", step, step, step, step),
            env,
            f"$.invariants[{iid}]",
            out,
        )

    # transitions
    transitions = _unique(doc.get("transitions"), "id", "transitions", out)
    for tid, t in transitions.items():
        branches = _unique(t.get("branches"), "id", f"transitions[{tid}].branches", out)
        if not branches or not isinstance(t.get("otherwise"), dict):
            out.append(
                (
                    R_TRANS,
                    f"$.transitions[{tid}]",
                    "transition needs at least one branch and an otherwise",
                )
            )
            continue
        seen_guards: set[str] = set()
        for bid, b in branches.items():
            _check_branch(
                b, f"$.transitions[{tid}].branches[{bid}]", env, out, guarded=True
            )
            g = _canon(normalize_expr(b.get("guard")))
            if g in seen_guards:
                out.append(
                    (
                        R_VACUOUS,
                        f"$.transitions[{tid}].branches[{bid}]",
                        "guard repeats an earlier branch guard",
                    )
                )
            seen_guards.add(g)
        _check_branch(
            t["otherwise"], f"$.transitions[{tid}].otherwise", env, out, guarded=False
        )

    # queries
    queries = _unique(doc.get("queries"), "id", "queries", out)
    for qid, q in queries.items():
        loc = f"$.queries[{qid}]"
        kind = q.get("kind")
        if kind not in QUERY_KINDS or any(
            k in q for k in ("sat_means", "unsat_means", "meaning")
        ):
            out.append(
                (R_QUERY, loc, f"undeclared kind {kind!r} or instance-authored meaning")
            )
            continue
        targets = _names(q.get("invariants", []))
        assume = _names(q.get("assume", []))
        if targets is None or assume is None:
            out.append(
                (R_QUERY, loc, "invariants and assume must be lists of invariant ids")
            )
            continue
        # assumptions are checked for every kind, refinement included
        for ref in targets + assume:
            if ref not in invariants:
                out.append((R_QUERY, loc, f"unknown invariant {ref!r}"))
        if any(invariants[r].get("kind") != "state" for r in assume if r in invariants):
            out.append((R_QUERY, loc, "assume names a step invariant"))
        if kind == "refinement":
            c, a = q.get("concrete"), q.get("abstract")
            if (
                not _is_name(c)
                or not _is_name(a)
                or c not in transitions
                or a not in transitions
                or c == a
            ):
                out.append(
                    (
                        R_REFINE,
                        loc,
                        "refinement needs distinct declared concrete and abstract transitions",
                    )
                )
            if targets:
                out.append((R_QUERY, loc, "refinement takes no target invariants"))
            continue
        transition = q.get("transition")
        if kind != "initial_invariant" and (
            not _is_name(transition) or transition not in transitions
        ):
            out.append((R_QUERY, loc, f"unknown transition {transition!r}"))
        if kind != "consistency" and not targets:
            out.append((R_QUERY, loc, "query names no target invariant"))
        if kind == "initial_invariant" and any(
            invariants[r].get("kind") != "state" for r in targets if r in invariants
        ):
            out.append((R_QUERY, loc, "initial_invariant targets a step invariant"))
        if kind == "bounded_reachability":
            k = q.get("k")
            if not (isinstance(k, int) and not isinstance(k, bool) and k >= 1):
                out.append(
                    (R_BOUNDED_K, loc, f"k {k!r} is not an explicit integer >= 1")
                )

    # unresolved and obligations
    unresolved = _unique(doc.get("unresolved"), "id", "unresolved", out)
    for uid, u in unresolved.items():
        if u.get("reason") not in UNRESOLVED_REASONS or not (
            u.get("locator") or u.get("obligation")
        ):
            out.append(
                (
                    R_UNRES,
                    f"$.unresolved[{uid}]",
                    "undeclared reason or no locator/obligation",
                )
            )
    elements = (
        {f"invariant:{i}" for i in invariants}
        | {f"transition:{t}" for t in transitions}
        | {f"query:{q}" for q in queries}
        | {f"variable:{v}" for v in variables}
        | {f"unresolved:{u}" for u in unresolved}
        | {
            f"transition:{t}/branch:{b.get('id')}"
            for t, tr in transitions.items()
            for b in tr.get("branches") or []
            if isinstance(b, dict)
        }
        | {f"transition:{t}/otherwise" for t in transitions}
    )
    for i, ob in enumerate(law.get("obligations") or []):
        refs = ob.get("realized_by") or []
        if not refs or any(r not in elements for r in refs):
            out.append(
                (
                    R_OBLIG,
                    f"$.law.obligations[{i}]",
                    f"unrealized or dangling refs {refs}",
                )
            )

    if doc.get("law_ir_digest") != law_ir_digest(doc):
        out.append((R_DIGEST, "$.law_ir_digest", f"expected {law_ir_digest(doc)}"))
    return out


# --- suite --------------------------------------------------------------------
def _load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def _apply(base: Any, mutations: list[dict]) -> Any:
    doc = json.loads(json.dumps(base))
    for m in mutations:
        *parents, last = m["path"]
        node = doc
        for key in parents:
            node = node[key]
        if m["op"] == "set":
            node[last] = m["value"]
        elif m["op"] == "delete":
            del node[last]
        elif m["op"] == "append":
            node[last].append(m["value"])
        else:
            raise ValueError(f"unknown mutation op {m['op']}")
    return doc


def run_suite(fixtures: Path, schema_path: Path) -> tuple[list[str], list[str]]:
    schema = _load(schema_path)
    passes: list[str] = []
    failures: list[str] = []
    positives: dict[str, dict] = {}
    for path in sorted((fixtures / "positive").glob("*.law_ir.yaml")):
        doc = _load(path)
        positives[path.name.removesuffix(".law_ir.yaml")] = doc
        found = law_ir_violations(doc, schema)
        (failures if found else passes).append(
            f"positive {path.name}" + (f" {found}" if found else "")
        )
        # the normalized digest is independent of declaration order
        shuffled = json.loads(json.dumps(doc))
        for key in (
            "variables",
            "sorts",
            "invariants",
            "queries",
            "unresolved",
            "transitions",
        ):
            if isinstance(shuffled.get(key), list):
                shuffled[key] = list(reversed(shuffled[key]))
        same = law_ir_digest(shuffled) == doc.get("law_ir_digest")
        (passes if same else failures).append(f"digest-order-independence {path.name}")
    declared = set(schema.get("semantic_rules") or []) | {STRUCTURAL}
    code_rules = {v for k, v in globals().items() if k.startswith("R_")}
    missing = sorted(declared - {STRUCTURAL} - code_rules)
    extra = sorted(code_rules - declared)
    (failures if missing or extra else passes).append(
        f"rule-catalog parity (schema-only {missing}, code-only {extra})"
    )
    for path in sorted((fixtures / "negative").glob("*.yaml")):
        group = _load(path)
        # a file is one case, or {document, cases: [{id, violates, mutation, redigest?}]}
        cases = group.get("cases", [group])
        ids: set[str] = set()
        for spec in cases:
            name = f"{path.name}#{spec.get('id', '')}"
            if spec.get("id") in ids:
                failures.append(f"negative {name}: duplicate case id")
                continue
            ids.add(spec.get("id"))
            rule = spec["violates"]
            if rule not in declared:
                failures.append(
                    f"negative {name}: violates names undeclared rule {rule}"
                )
                continue
            doc = _apply(
                positives[spec.get("document", group.get("document"))], spec["mutation"]
            )
            if spec.get("redigest", True) and isinstance(doc, dict):
                doc["law_ir_digest"] = law_ir_digest(doc)
            found = law_ir_violations(doc, schema)
            rules = {f[0] for f in found}
            if rule in rules:
                passes.append(f"negative {name} rejected under {rule}")
            else:
                failures.append(
                    f"negative {name}: expected {rule}, got {sorted(rules) or 'no violation'}"
                )
    covered = {
        spec["violates"]
        for path in sorted((fixtures / "negative").glob("*.yaml"))
        for spec in (_load(path).get("cases") or [_load(path)])
    }
    uncovered = sorted(declared - {STRUCTURAL} - covered)
    (failures if uncovered else passes).append(
        f"every semantic rule has a negative case (uncovered {uncovered})"
    )
    return passes, failures


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    sub = parser.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("suite")
    s.add_argument("--fixtures", type=Path, required=True)
    s.add_argument("--schema", type=Path, required=True)
    d = sub.add_parser("digest")
    d.add_argument("path", type=Path)
    r = sub.add_parser("record-digest")
    r.add_argument("path", type=Path)
    r.add_argument("list_key")
    r.add_argument("record_id")
    m = sub.add_parser("mapping-digest")
    m.add_argument("path", type=Path)
    m.add_argument("key")
    args = parser.parse_args(argv)
    if args.cmd == "digest":
        print(law_ir_digest(_load(args.path)))
        return 0
    if args.cmd == "record-digest":
        records = [
            x for x in _load(args.path)[args.list_key] if x.get("id") == args.record_id
        ]
        if len(records) != 1:
            print(f"UNKNOWN: {len(records)} records with id {args.record_id}")
            return 1
        print(semantic_digest(records[0]))
        return 0
    if args.cmd == "mapping-digest":
        print(semantic_digest(_load(args.path)[args.key]))
        return 0
    passes, failures = run_suite(args.fixtures, args.schema)
    for line in passes:
        print("PASS", line)
    for line in failures:
        print("FAIL", line)
    print(f"{len(passes)} passed, {len(failures)} failed")
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
