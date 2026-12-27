#!/usr/bin/env python3
"""Runs the candidate semantics of ADR-061 against the compiled Advertising-Bot products.

    qualify.py <Advertising-Bot folder> <compiled folder> [--baseline <compiled folder>] [--output evidence.yaml]

<compiled folder> is what Advertising-Bot/compile.sh writes with a compiler whose authority pins name this
candidate. Everything is computed from those files, the semantics of this repository and the reference checks
(RC-036, RC-053, RC-054, RC-056). It writes nothing but --output and calls no network.

This qualifies the candidate. It is no compiler realization, no runtime receipt and no admission.
"""

from __future__ import annotations

import argparse
import asyncio
import contextlib
import copy
import hashlib
import importlib
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any

import yaml

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
sys.dont_write_bytecode = True
sys.path[:0] = [str(ROOT / "scripts"), str(HERE)]
import behavior_contract as bc  # noqa: E402
import compositional_realization as cr  # noqa: E402
import datastore_capability_compatibility as dcc  # noqa: E402
import http_service_witness as http  # noqa: E402
import topology_provider_inputs as tpi  # noqa: E402
from fixture_conformance_ir import semantic_digest  # noqa: E402

DECISIONS = "urn:l9:advertising-bot-service:port:decisions:1.0"
IDENTITY = "urn:l9:advertising-bot-service:port:identity:1.0"
LEDGER = "urn:l9:advertising-bot-service:port:ledger:1.0"
SERVICE_BINDING = "l9.binding/python-http-service@1"
POSTGRESQL = "l9.binding/provider/postgresql@1"


def load(path: Path) -> Any:
    return yaml.safe_load(path.read_text(encoding="utf-8"))


def documents(folder: Path) -> dict[str, dict]:
    found = {}
    schema = bc.load_schema(ROOT / cr.SCHEMA)
    for path in sorted(folder.glob("*.yaml")):
        document = load(path)
        problems = bc.problems(document, schema, generable=True)
        if problems:
            raise SystemExit(f"{path}: {problems[0]}")
        found[document["contract"]["ref"]] = document
    return found


# --- B16: the adapter --------------------------------------------------------------------
def core_package(product: Path, compiled: Path) -> dict[str, Any]:
    manifest = load(compiled / "core/package/evidence/artifact-manifest.yaml")
    emission = manifest["emission"]
    (record,) = load(
        compiled / "service-rehearsal/package/evidence/artifact-manifest.yaml"
    )["consumed_packages"]
    return {
        "product_ref": manifest["product_ref"],
        "version": emission["installable_artifact"]["fields"]["version_declaration"][
            "value"
        ],
        "manifest": manifest,
        # What the compiler recorded when it compiled the service against this package.
        "manifest_digest": record["manifest_digest"],
        "documents": documents(product / "spec/product/behavior"),
    }


def compose_input(product: Path, compiled: Path) -> dict[str, Any]:
    topology = load(product / "spec/service/product-topology.yaml")
    repository = load(product / "spec/service/repository-spec.yaml")
    (adapter,) = topology["adapters"]["outbound"]
    adapter = {k: v for k, v in adapter.items() if k != "implementation_ref"}
    adapter["composition"] = load(HERE / "advertising-bot.composition.yaml")
    package = core_package(product, compiled)
    pins = {}
    for line in repository["packaging"]["runtime_dependencies"]:
        name, _, version = line.partition("==")
        if name == package["product_ref"].removeprefix("l9."):
            pins[package["product_ref"]] = version
    return {
        "adapter": adapter,
        "group": "outbound",
        "outbound_ports": [p["port_ref"] for p in topology["ports"]["outbound"]],
        "products": topology["relationships"]["products"],
        "pins": pins,
        "consumers": list(documents(product / "spec/service/behavior").values()),
        "packages": [package],
    }


def compose(given: dict[str, Any]) -> dict[str, Any]:
    given = dict(given)
    return cr.compose(given.pop("adapter"), **given)


def _expression(value: dict) -> str:
    ((kind, body),) = value.items()
    if kind == "record":
        members = ", ".join(f"{k!r}: {_expression(v)}" for k, v in body.items())
        return f"_present({{{members}}})"
    return body if kind == "parameter" else repr(body)


def render_adapter(composed: dict, operations: dict, attests: dict) -> str:
    """python-http-service@1 maps.generated_outbound_adapter, as one Python module."""
    module = {a["exported_as"].split(":")[0] for a in attests.values()}
    (package,) = module
    lines = [
        f'"""Generated outbound adapter for {composed["product_ref"]}',
        f'({composed["package_manifest_digest"]})."""',
        "",
        "from __future__ import annotations",
        "",
        "from typing import Any",
        "",
        f"import {package}",
        "",
        "_ABSENT: Any = object()",
        "",
        "",
        "def _present(values: dict[str, Any]) -> dict[str, Any]:",
        "    return {k: v for k, v in values.items() if v is not _ABSENT}",
        "",
        "",
        "def _member(value: Any, *path: str) -> Any:",
        "    for name in path:",
        "        if not isinstance(value, dict) or name not in value:",
        "            return _ABSENT",
        "        value = value[name]",
        "    return value",
        "",
        "",
        "class Adapter:",
    ]
    for operation in composed["operations"]:
        name = operation["operation"]
        parameters = "".join(
            f", {p}: Any" + (" = _ABSENT" if slot.optional else "")
            for p, slot in operations[name]["parameters"].items()
        )
        exported = attests[operation["surface"]]["exported_as"].split(":")[1]
        lines += [
            f"    async def {name}(self, *{parameters}) -> tuple[str, dict[str, Any]]:",
            f"        given = {package}.{exported}(request={_expression(operation['request'])})",
        ]
        for entry in operation["outcomes"]:
            fields = ", ".join(
                f"{f!r}: "
                + (
                    repr(v["const"])
                    if "const" in v
                    else f"_member(given.value, {', '.join(map(repr, v['member']))})"
                )
                for f, v in entry.get("fields", {}).items()
            )
            lines += [
                f"        if given.outcome in {tuple(entry['provider_outcomes'])!r}:",
                f"            return {entry['outcome']!r}, _present({{{fields}}})",
            ]
        lines += ["        raise LookupError(given.outcome)", ""]
    return "\n".join(lines)


def assemble(product: Path, compiled: Path, target: Path, adapter: str | None) -> None:
    """The folder Advertising-Bot/verify.sh tests, with the generated adapter when one is given."""
    shutil.copytree(compiled / "core/package/src", target, dirs_exist_ok=True)
    shutil.copy(
        product / "spec/product/src/advertising_bot/api.py", target / "advertising_bot"
    )
    shutil.copytree(
        compiled / "service-rehearsal/package/src", target, dirs_exist_ok=True
    )
    service = target / "advertising_bot_service"
    if adapter is None:
        shutil.copytree(product / "spec/service/src", target, dirs_exist_ok=True)
    else:
        (service / "generated_adapter.py").write_text(adapter, encoding="utf-8")
        # The witnesses import the adapter under its handwritten name.
        (service / "decisions_adapter.py").write_text(
            "from .generated_adapter import Adapter as CoreDecisions\n",
            encoding="utf-8",
        )


OVER_HTTP = """
import runpy, sys
sys.path[:0] = [{here!r}, {scripts!r}]
import qualify
sys.argv = ["witnesses.py", *{arguments!r}]
sys.path[:0] = ["."]
source = open("witnesses.py").read()
head, entry = source.split('if __name__ == "__main__":')
exec(compile(head, "witnesses.py", "exec"), globals())
ask = qualify.ask_over_http(service)
exec(compile("if True:" + entry, "witnesses.py", "exec"), globals())
"""


def run_witnesses(
    product: Path, folder: Path, *, over_http: bool = False
) -> dict[str, Any]:
    arguments = [str(product / "authoring"), str(folder)]
    command = (
        [
            sys.executable,
            "-c",
            OVER_HTTP.format(
                here=str(HERE), scripts=str(ROOT / "scripts"), arguments=arguments
            ),
        ]
        if over_http
        else [sys.executable, "witnesses.py", *arguments]
    )
    done = subprocess.run(
        command,
        cwd=product / "witnesses",
        capture_output=True,
        text=True,
        env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
    )
    out = done.stdout.splitlines()
    return {
        "passed": sum(line.startswith("pass ") for line in out),
        "failed": sum(line.startswith("FAIL") for line in out),
        "broken_requirements_noticed": sum(line.startswith("noticed") for line in out),
        "not_noticed": sum(line.startswith("NOT NOTICED") for line in out),
        "exit_status": done.returncode,
        **({"stderr": done.stderr[-600:]} if done.returncode else {}),
    }


def same_answers(
    product: Path, folder: Path, handwritten: Path, declared: dict
) -> dict[str, int]:
    """Both adapters on every request of the core's fixture cases, over the fields the port declares."""
    sys.path.insert(0, str(folder))
    generated = importlib.import_module("advertising_bot_service.generated_adapter")
    spec = importlib.util.spec_from_file_location(
        "handwritten",
        product / "spec/service/src/advertising_bot_service/decisions_adapter.py",
    )
    by_hand = importlib.util.module_from_spec(spec)
    sys.modules["handwritten"] = by_hand
    spec.loader.exec_module(by_hand)
    cases = load(product / "spec/product/conformance/fixture-cases.yaml")
    compared = different = 0
    for case in cases["fixture_cases"]:
        for step in case["when"]["steps"]:
            answers = []
            for adapter in (generated.Adapter(), by_hand.CoreDecisions()):
                outcome, fields = asyncio.run(
                    getattr(adapter, step["operation"])(
                        request=copy.deepcopy(step["request"])
                    )
                )
                slots = declared[step["operation"]]["outcomes"][outcome][1]
                answers.append((outcome, {k: fields[k] for k in slots if k in fields}))
            compared += 1
            different += json.dumps(answers[0]) != json.dumps(answers[1])
    return {"requests_compared": compared, "answers_that_differ": different}


# --- B07: the service over HTTP -------------------------------------------------------------
def service_binding() -> dict:
    catalog = load(ROOT / "semantics/binding_catalog.yaml")
    (binding,) = [b for b in catalog["bindings"] if b["id"] == SERVICE_BINDING]
    return binding


def ask_over_http(service: Any) -> Any:
    """witnesses.ask through the ASGI application, checked against the outcome the behavior returned."""
    statuses = service_binding()["maps"]["http"]["status_of_outcome_class"]
    surfaces = {name: getattr(service, name) for name, *_ in service.GENERATED_BEHAVIOR}

    async def ask(world: Any, operation: str, request: Any) -> Any:
        application = http.Application(
            surfaces=surfaces, ports=world.ports, statuses=statuses, identity={}
        )
        seen: list[Any] = []
        status, value = await exchange(
            application, "POST", f"/{operation}", request, observer=seen.append
        )
        (outcome,) = seen
        assert status == statuses[outcome.outcome_class], (status, outcome)
        assert value == json.loads(json.dumps(outcome.value)), "the body is the value"
        return outcome

    return lambda world, operation, request: ask(world, operation, request)


async def exchange(
    application: Any,
    method: str,
    path: str,
    request: Any = None,
    *,
    raw: bytes | None = None,
    media: bytes = b"application/json",
    observer: Any = None,
) -> tuple[int, Any]:
    body = json.dumps(request).encode() if raw is None else raw
    sent: list[dict] = []

    async def receive() -> dict:
        return {"type": "http.request", "body": body, "more_body": False}

    async def send(message: dict) -> None:
        sent.append(message)

    await application(
        {
            "type": "http",
            "method": method,
            "path": path,
            "headers": [(b"content-type", media)],
            "qualification.observer": observer,
        },
        receive,
        send,
    )
    return sent[0]["status"], json.loads(sent[1]["body"])


class _Ports:
    """An object that has every operation and answers none."""

    def __init__(self, operations: set[str]) -> None:
        for operation in operations:
            setattr(self, operation, self._unanswered)

    async def _unanswered(self, **_: Any) -> Any:
        raise ConnectionError


async def _lifespan(application: Any, *messages: str) -> list[str]:
    queue, sent = list(messages), []

    async def receive() -> dict:
        if not queue:  # a server would wait here
            raise EOFError
        return {"type": f"lifespan.{queue.pop(0)}"}

    async def send(message: dict) -> None:
        sent.append(message["type"].removeprefix("lifespan."))

    with contextlib.suppress(EOFError):
        await application({"type": "lifespan"}, receive, send)
    return sent


class _Startup:
    async def startup(self) -> None: ...

    async def shutdown(self) -> None: ...


def service_checks(product: Path, folder: Path) -> dict[str, Any]:
    binding = service_binding()
    statuses = binding["maps"]["http"]["status_of_outcome_class"]
    topology = load(product / "spec/service/product-topology.yaml")
    behavior = documents(product / "spec/service/behavior")
    contracts = {
        p["port_ref"]: p["contract_refs"] for p in topology["ports"]["outbound"]
    }
    declared = topology["security"].get("authentication_contract_refs") or []
    as_specified = {
        code
        for d in behavior.values()
        for code in cr.boundary_problems(d, contracts, declared)
    }
    with_contract = {
        ref: cr.boundary_problems(d, contracts, [IDENTITY])
        for ref, d in behavior.items()
    }
    calls: dict[str, set[str]] = {}
    for document in behavior.values():
        for port in document["ports"]:
            calls.setdefault(port["port_ref"], set()).update(
                o["operation"] for o in port["operations"]
            )
    service = importlib.import_module("advertising_bot_service")
    generated = importlib.import_module("advertising_bot_service.generated_adapter")
    surfaces = {name: getattr(service, name) for name, *_ in service.GENERATED_BEHAVIOR}
    declared_surfaces = topology["interfaces"]["public_programmatic_surfaces"]
    runtime = topology["identity"]["dimensions"]["runtime"]["identity_ref"]
    identity = {
        "product_ref": topology["product"]["id"],
        "runtime_identity_ref": runtime,
        "version": load(product / "spec/service/repository-spec.yaml")["packaging"].get(
            "version", "0.0.0"
        ),
    }
    create_app = http.composition_root(
        surfaces=surfaces,
        calls=calls,
        generated={DECISIONS: generated.Adapter},
        statuses=statuses,
        identity=identity,
        startup=(_Startup(),),
    )
    given = {ref: _Ports(ops) for ref, ops in calls.items() if ref != DECISIONS}

    def refused(ports: dict) -> bool:
        try:
            create_app(ports)
        except TypeError:
            return True
        return False

    async def talk() -> dict[str, Any]:
        application = create_app(given)
        before = await exchange(application, "GET", "/ready")
        life = await _lifespan(application, "startup")
        malformed = [await exchange(application, "POST", f"/{s}", {}) for s in surfaces]
        return {
            "ready_before_startup": before[0],
            "lifespan": life,
            "ready_after_startup": (await exchange(application, "GET", "/ready"))[0],
            "lifespan_end": await _lifespan(application, "shutdown"),
            "ready_after_shutdown": (await exchange(application, "GET", "/ready"))[0],
            "health": list(await exchange(application, "GET", "/health")),
            "routes_that_answer_a_malformed_request_with_422": sum(
                status == 422 for status, _ in malformed
            ),
            "unknown_path": (await exchange(application, "POST", "/none", {}))[0],
            "other_method": (await exchange(application, "GET", "/claim"))[0],
            "other_media_type": (
                await exchange(application, "POST", "/claim", {}, media=b"text/plain")
            )[0],
            "not_json": (await exchange(application, "POST", "/claim", raw=b"{"))[0],
            "too_large": (
                await exchange(application, "POST", "/claim", raw=b" " * 1048577)
            )[0],
        }

    # The witness application and every module of both packages, the generated adapter with them.
    modules = [Path(http.__file__), *sorted(folder.rglob("*.py"))]
    text = "\n".join(path.read_text(encoding="utf-8") for path in modules)
    return {
        "binding": SERVICE_BINDING,
        "target": binding["target"],
        "routed_surfaces": len(surfaces),
        "declared_surfaces": len(declared_surfaces),
        "specification_as_it_stands": sorted(as_specified),
        "surfaces_with_a_closed_boundary_once_the_identity_contract_is_named": sum(
            not p for p in with_contract.values()
        ),
        "modules_searched_for_gate_or_sdk_imports": len(modules),
        "gate_or_sdk_imports": len(
            re.findall(r"^\s*(?:import|from)\s+\S*(?:gate|constellation)", text, re.M)
        ),
        "app_without_a_port_refused": refused(
            {k: v for k, v in given.items() if k != LEDGER}
        ),
        "app_with_an_extra_port_refused": refused({**given, DECISIONS: object()}),
        "app_with_an_incomplete_port_refused": refused({**given, LEDGER: object()}),
        "http": asyncio.run(talk()),
    }


# --- B10: the workflow ------------------------------------------------------------------------
def workflow_checks(product: Path, compiled: Path) -> dict[str, Any]:
    transitions = load(product / "spec/service/workflow-spec.yaml")["transitions"]
    own = list(documents(product / "spec/service/behavior").values())
    package = core_package(product, compiled)
    attested = {
        g["behavior_contract_ref"]: package["documents"][g["behavior_contract_ref"]]
        for g in cr.attested_surfaces(package["manifest"]).values()
        if bc.document_digest(package["documents"][g["behavior_contract_ref"]])
        == g["behavior_contract_digest"]
    }
    result = cr.decided_guards(transitions, own, [attested])
    residuals = load(
        compiled / "service-rehearsal/implementation/implementation-residuals.yaml"
    )
    text = yaml.safe_dump(residuals)
    # Every event in every state, through the generated decision, against the workflow.
    core = importlib.import_module("advertising_bot")
    cases = load(product / "spec/product/conformance/fixture-cases.yaml")
    ref = "l9.advertising-bot.behavior/advance-effect@1"
    taken, wrong, kept = set(), [], 0
    for case in cases["fixture_cases"]:
        for step in case["when"]["steps"]:
            if step["operation"] != "advance_effect":
                continue
            given = core.advance_effect(request=step["request"])
            state, event = step["request"].get("state"), step["request"].get("event")
            if not isinstance(state, str) or not isinstance(event, str):
                continue
            guard = f"{state}.{event}"
            after = cr.advance(
                transitions,
                state,
                guard,
                {
                    "behavior": ref,
                    "state": state,
                    "guard": guard,
                    "outcome": given.outcome,
                    "outcome_class": given.outcome_class,
                },
            )
            expected = given.value.get("state", state)
            if after != expected:
                wrong.append([case["id"], state, event, after, expected])
            elif after != state:
                taken.add(guard)
            else:
                kept += 1
    return {
        "transitions": len(transitions),
        "guard_predicate_residuals_of_the_unchanged_compiler": len(
            re.findall(r"^\s*(?:- )?kind: guard_predicate$", text, re.M)
        ),
        "discharged": len(result["discharged"]),
        "residual": len(result["residual"]),
        "codes": sorted({r["code"] for r in result["refusals"] + result["unresolved"]}),
        # decided_by does not say how the request states the state and the event: this harness does.
        "request_of_the_decision_built_by": "the product's own fixture cases",
        "transitions_taken_by_the_generated_decision": len(taken),
        "events_that_kept_the_state": kept,
        "state_differs_from_the_decision": wrong[:3],
    }


# --- B11 and B17: stage results and providers -------------------------------------------------
def ledgers() -> dict[str, dict]:
    return {name: load(ROOT / path) for name, path in tpi.LEDGERS.items()}


def with_postgresql(topology: dict, **entry: Any) -> dict:
    topology = copy.deepcopy(topology)
    adapter = "urn:l9:advertising-bot-service:adapter:Ledger:1.0"
    topology["adapters"]["provider"] = [
        {"adapter_ref": adapter, "realizes_port": LEDGER, "provider": "postgresql"}
    ]
    topology["providers"]["allowed"] = [{"provider": "postgresql", "role": "ledger"}]
    topology.setdefault("bindings", {})["provider_bindings"] = [
        {
            "adapter_ref": adapter,
            "provider_binding_ref": POSTGRESQL,
            "deployment_profile": "standalone",
            "server_version": "16.4",
            **entry,
        }
    ]
    return topology


def searched(topology: dict) -> bool:
    """Whether every place that can state a provider obligation was given in a form the check reads."""
    adapters, ports = topology.get("adapters"), topology.get("ports")
    bindings = topology.get("bindings", {})
    return (
        isinstance(adapters, dict)
        and isinstance(ports, dict)
        and isinstance(bindings, dict)
        and all(isinstance(group, list) for group in adapters.values())
        and all(isinstance(group, list) for group in ports.values())
        and isinstance(bindings.get("provider_bindings", []), list)
    )


def provider_stage(topology: dict) -> dict[str, Any]:
    """The provider compatibility stage of one topology, as validation_result_semantics states it."""
    got = tpi.check(topology, ledgers())
    obligations = [
        {
            "applicability": "applicable",
            "outcome": {
                "semantically_compatible": "satisfied",
                "runtime_qualified": "satisfied",
                "incompatible": "violated",
            }.get(entry["result"], "unevaluated"),
        }
        for entry in got["entries"]
    ]
    obligations += [
        {"applicability": "applicable", "outcome": "unevaluated"}
        for _ in got["port_capabilities_unjudged"]
    ]
    return {
        "result": cr.stage_result(
            {
                "refused": bool(got["refusals"]),
                "search_complete": searched(topology),
                "obligations": obligations,
            }
        ),
        "obligations": len(obligations),
        "codes": sorted(
            {r["code"] for r in got["refusals"]}
            | {c for e in got["entries"] for c in e["unresolved"]}
            | (
                {"port_capabilities_unjudged"}
                if got["port_capabilities_unjudged"]
                else set()
            )
        ),
        **({"required": got["entries"][0]["required"]} if got["entries"] else {}),
    }


def provider_checks(product: Path) -> dict[str, Any]:
    service = load(product / "spec/service/product-topology.yaml")
    core = load(product / "spec/product/product-topology.yaml")
    chosen = with_postgresql(service)
    prohibited = copy.deepcopy(chosen)
    prohibited["providers"]["prohibited"] = ["postgresql"]
    more = copy.deepcopy(chosen)
    for port in more["ports"]["outbound"]:
        if port["port_ref"] == LEDGER:
            port["required_capabilities"] = [
                *port["required_capabilities"],
                "serializable_isolation",
            ]
    return {
        "core_without_a_provider": provider_stage(core),
        "core_with_its_adapters_left_out": provider_stage(
            {k: v for k, v in core.items() if k != "adapters"}
        ),
        "service_as_specified": provider_stage(service),
        "service_on_postgresql_16": provider_stage(chosen),
        "service_on_a_prohibited_provider": provider_stage(prohibited),
        "service_on_postgresql_14": provider_stage(
            with_postgresql(service, server_version="14.12")
        ),
        "service_on_an_unstated_version": provider_stage(
            with_postgresql(service, server_version="unknown")
        ),
        "service_on_an_uncovered_deployment": provider_stage(
            with_postgresql(service, deployment_profile="replica_set")
        ),
        "service_that_asks_for_an_unclaimed_capability": provider_stage(more),
    }


# --- negative witnesses on the real artifacts ----------------------------------------------------
def negative_checks(given: dict[str, Any]) -> dict[str, list[str]]:
    def codes(change: Any) -> list[str]:
        case = copy.deepcopy(given)
        change(case)
        result = compose(case)
        assert result["composition"] is None
        return sorted({r["code"] for r in result["refusals"] + result["unresolved"]})

    def mapping(case: dict) -> list[dict]:
        return case["adapter"]["composition"]["operations"]

    def core(case: dict, ref: str) -> dict:
        return case["packages"][0]["documents"][ref]

    advance = "l9.advertising-bot.behavior/advance-effect@1"
    return {
        "dependency mapping missing": codes(lambda c: mapping(c).pop()),
        "dependency mapping ambiguous": codes(
            lambda c: mapping(c).append(copy.deepcopy(mapping(c)[0]))
        ),
        "package digest mismatch": codes(
            lambda c: c["packages"][0]["manifest"].update(added="x")
        ),
        "behavior document digest mismatch": codes(
            lambda c: core(c, advance)["contract"].update(statement="Another.")
        ),
        "another package version": codes(
            lambda c: c["packages"][0].update(version="0.3.0")
        ),
        "no compiled package": codes(lambda c: c["packages"].clear()),
        "incompatible contract": codes(
            lambda c: mapping(c)[3]["outcomes"][0]["fields"].update(
                reserved_minor={"member": ["next_step"]}
            )
        ),
        "provider outcome not mapped": codes(
            lambda c: mapping(c)[3]["outcomes"][0]["provider_outcomes"].pop()
        ),
        "provider outcome the package does not have": codes(
            lambda c: mapping(c)[3]["outcomes"][0]["provider_outcomes"].append("won")
        ),
        "request member the package does not read": codes(
            lambda c: mapping(c)[3].update(request={"record": {"typo": {"const": 1}}})
        ),
        "a product that is invoked remotely": codes(
            lambda c: c["products"][0].update(relation="invoke")
        ),
        "handwritten code beside the composition": codes(
            lambda c: c["adapter"].update(implementation_ref="src/x.py::X")
        ),
    }


def boundary_negatives(product: Path) -> dict[str, list[str]]:
    """The first behavior of the service with its verdict or its credential taken out."""
    contract = "the identity contract"
    claim = documents(product / "spec/service/behavior")[
        "l9.advertising-bot-service.behavior/claim@1"
    ]
    unchecked, constant = copy.deepcopy(claim), copy.deepcopy(claim)
    first = next(i for i, step in enumerate(claim["steps"]) if "read" in step)
    del unchecked["steps"][first + 1]
    arguments = constant["steps"][first]["read"]["arguments"]
    for name in arguments:
        arguments[name] = {"const": "anyone"}
    return {
        name: cr.boundary_problems(document, {IDENTITY: [contract]}, refs)
        for name, document, refs in (
            ("missing authentication contract", claim, []),
            ("authentication verdict never checked", unchecked, [contract]),
            ("credential not taken from the request", constant, [contract]),
        )
    }


def guard_negatives(product: Path) -> dict[str, Any]:
    transitions = load(product / "spec/service/workflow-spec.yaml")["transitions"]
    core = list(documents(product / "spec/product/behavior").values())
    name = "reserved.send_started"

    def codes(**decided: str) -> list[str]:
        changed = copy.deepcopy(transitions)
        changed[name]["decided_by"].update(decided)
        result = cr.decided_guards(changed, core)
        return sorted({r["code"] for r in result["refusals"] + result["unresolved"]})

    return {
        "unknown workflow outcome": codes(outcome="to_the_moon"),
        "refusal as the deciding outcome": codes(outcome="request_malformed"),
        "unknown behavior": codes(behavior="l9.advertising-bot.behavior/guess@1"),
    }


# --- regression: the same products under the admitted authority ---------------------------------
def regression(baseline: Path, compiled: Path) -> dict[str, Any]:
    """Every file of the two built packages, once the authority revision and the digests are left out."""
    moved = re.compile(
        r"sha256:[0-9a-f]{64}|(?<![0-9a-f])(?:[0-9a-f]{64}|[0-9a-f]{40})(?![0-9a-f])"
    )
    compared, differ = 0, []
    for product in ("core", "service-rehearsal"):
        roots = [side / product / "package" for side in (baseline, compiled)]
        names = [
            {str(p.relative_to(root)) for p in root.rglob("*") if p.is_file()}
            for root in roots
        ]
        for name in sorted(names[0] | names[1]):
            compared += 1
            texts = [
                moved.sub("*", " ".join((root / name).read_text("utf-8").split()))
                if name in found
                else None
                for root, found in zip(roots, names, strict=True)
            ]
            if texts[0] != texts[1]:
                differ.append(f"{product}/{name}")
    return {
        "files_compared": compared,
        "differ_beyond_revision_and_digests": differ,
    }


def main(argv: list[str]) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product", type=Path)
    parser.add_argument("compiled", type=Path)
    parser.add_argument("--baseline", type=Path, help="compiled under the admitted pins")
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    product, compiled = args.product.resolve(), args.compiled.resolve()

    given = compose_input(product, compiled)
    result = compose(given)
    if result["composition"] is None:
        raise SystemExit(f"the composition does not resolve: {result}")
    operations = {
        name: operation
        for document in given["consumers"]
        for name, operation in cr.port_operations(document, DECISIONS).items()
    }
    attests = cr.attested_surfaces(given["packages"][0]["manifest"])
    text = render_adapter(result["composition"], operations, attests)
    with tempfile.TemporaryDirectory() as scratch:
        folder, by_hand = Path(scratch, "generated"), Path(scratch, "handwritten")
        assemble(product, compiled, folder, text)
        assemble(product, compiled, by_hand, None)
        runs = [(by_hand, False), (folder, False), (folder, True)]


        with ThreadPoolExecutor(3) as pool:
            handwritten, direct, over_http = pool.map(
                lambda run: run_witnesses(product, run[0], over_http=run[1]), runs
            )
        evidence = {
            "schema": "l9.evidence/compositional-realization-qualification/v1",
            "claim": "candidate qualification; no compiler realization, runtime receipt or admission",
            "semantics": {
                name: "sha256:"
                + hashlib.sha256((ROOT / "semantics" / name).read_bytes()).hexdigest()
                for name in (
                    "binding_catalog.yaml",
                    "compilation_profiles.yaml",
                    "implementation_ir_v4.schema.yaml",
                    "product_topology.schema.yaml",
                    "technology_capabilities.yaml",
                    "workflow_calculus.yaml",
                    "workflow_spec.schema.yaml",
                )
            },
            "consumed_package": {
                k: given["packages"][0][k]
                for k in ("product_ref", "version", "manifest_digest")
            },
            "B16": {
                "operations_composed": len(result["composition"]["operations"]),
                "codes": result["refusals"] + result["unresolved"],
                "generated_adapter_sha256": hashlib.sha256(text.encode()).hexdigest(),
                **same_answers(product, folder, by_hand, operations),
                "witnesses_with_the_handwritten_adapter": handwritten,
                "witnesses_with_the_generated_adapter": direct,
            },
            "B07": {
                **service_checks(product, folder),
                "witnesses_over_http_with_the_generated_adapter": over_http,
            },
            "B10": workflow_checks(product, compiled),
            "B11_and_B17": provider_checks(product),
            **(
                {"regression": regression(args.baseline.resolve(), compiled)}
                if args.baseline
                else {}
            ),
            "negative_witnesses": {
                **negative_checks(given),
                **guard_negatives(product),
                **boundary_negatives(product),
                "missing required validation evidence": cr.stage_result({}),
            },
        }
    out = yaml.safe_dump(evidence, sort_keys=False, width=110)
    if args.output:
        args.output.write_text(
            "# Written by qualify.py. Do not edit.\n" + out, encoding="utf-8"
        )
    print(out)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
