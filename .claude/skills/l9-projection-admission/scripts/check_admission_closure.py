"""Admission-closure gate for new Quantum-L9/.github semantics.

Walks one subject (new invariants, vocabulary terms, contracts, canonical sources, source
classes, projection profiles, composition profiles, payload schemas, compiler artifacts) up
a fixed ladder and
reports the highest rung every lower rung supports:

  INCOMPLETE          a subject item is missing from a registration surface at HEAD, a
                      registry is ambiguous (duplicate source id or path, duplicate output
                      schema id), a type-specific admission rule fails, or an admitted profile
                      version was edited in place
  REGISTERED          registered at HEAD, but a qualification gate fails or is unresolved:
                      targeted local validation (the native validator, once,
                      `make check`); the full suite (`make test`), which this script never
                      runs and accepts only as CI evidence bound to HEAD's commit and tree
                      (for a pull-request run, a merge of exactly current main and HEAD), the
                      required workflow path at a commit on its main, the required job, step
                      and full test scope, and one run id and attempt (`ci_verification`).
                      A run whose test phase Core left to its nightly ran no `make test`:
                      it is accepted for setup, validate and check only (CI_DEFERRED_PHASE);
                      the highest release record
                      (subject coverage and the complete SC-008 inventory); the release
                      sequence; or the subject's closure against the admitted base (an omitted
                      affected identity, an undeclared revision, an unadmitted dependency)
  RELEASED_CANDIDATE  every gate above passes, but no admitted release covers the subject
  ADMITTED            the commit that admitted a release is on main, its release record is
                      unedited since and its full inventory verifies there, its ADR existed and
                      was accepted at that commit and is unedited since, the ADR binds the
                      approved `semantics/` tree, the release, the target class, a decision
                      reference and every identity that release introduced, and the subject's
                      records are identical at admission, on main and at HEAD
  DOWNSTREAM_USABLE   ADMITTED, the subject names at least one profile, HEAD is main, and the
                      real compiler at an exact clean revision projects and composes every
                      subject profile to PASS with empty unresolved criteria, twice with
                      byte-identical output, and every emitted artifact and receipt verifies
                      independently (digests, provenance, exact coverage, payload schema),
                      with negative controls rejected
  OPERATIONALLY_ACTIVATED  the producer rungs above hold (DOWNSTREAM_USABLE, or ADMITTED for
                      a subject with no profile) and every consumer named with --consumer
                      reports, through its own reconcile entry point and its own verifiers,
                      that it is bound to the newest evidence-ready release with nothing
                      pending above it, every committed bundle current there, and every mode
                      loadable. Producer qualification is not consumer activation.

With --consumer and a verdict below ADMITTED, `consumer_impact` reports what the candidate
HEAD would invalidate in each consumer (a rehearsal: no authority). An impact that cannot be
read keeps the verdict at REGISTERED; a known impact is reported for the owner's decision.

UNRESOLVED (exit 2) means an input, a git read, the compiler's output or a required tool could
not be read or was malformed; it is never reported as a rung. Exit 2 is also returned, with
the full report, when the --require rung was not reached and an obligation is unresolved
(`unresolved_obligations`, e.g. CI evidence that is missing, incomplete, expired or running).

The gate is evidence. It never admits anything and never writes canonical files.

Usage:
  python3 check_admission_closure.py --checkout REPO --subject SUBJECT.json
      [--require registered|released|admitted|downstream|activated]
      [--consumer NAME=CHECKOUT ...]
      [--compiler-src ENGINE_CHECKOUT --output-root DIR [--compiler-revision SHA]]
      [--main-ref origin/main]
      [--ci-evidence CI.json [--ci-workflow-blob SHA] [--ci-workflow-repository O/R]
       [--ci-workflow-path P] [--ci-job NAME] [--ci-step NAME]]

Exit codes: 0 the verdict reached --require, 1 it did not, 2 UNRESOLVED (including a rung
not reached while an obligation is unresolved).
"""

from __future__ import annotations

import argparse
import base64
import contextlib
import copy
import functools
import hashlib
import io
import json
import os
import re
import shlex
import shutil
import struct
import subprocess
import sys
import tarfile
import tempfile
import zipfile
import zlib
from collections.abc import Callable, Iterator
from contextvars import ContextVar
from pathlib import Path
from typing import Any
from xml.etree import ElementTree

import admission_runtime as runtime
import yaml

# The error types are shared with the frozen legacy grammar; the decision-prose grammar and
# the hand-written selector mirror live only under legacy/ (FND-L7 W4, delta §5) and are
# re-exported here for this gate's existing checks and callers.
from admission_errors import InputError, SelectorError
from legacy.selector_mirror import (
    REFERENCE_CLOSURE_MODEL,
    REFERENCE_CLOSURE_SELECTOR,
    parse_selector,
    resolve_selector,
    select_payload,
)
from legacy.status_grammar import (
    STATUS_LINE,
    accepted_adr,
    classify_status_line,
)

SUBJECT_SCHEMA = "l9.projection-admission-subject/v1"
REPORT_SCHEMA = "l9.projection-admission-closure/v1"
REPOSITORY = "Quantum-L9/.github"
LADDER = [
    "INCOMPLETE",
    "REGISTERED",
    "RELEASED_CANDIDATE",
    "ADMITTED",
    "DOWNSTREAM_USABLE",
    "OPERATIONALLY_ACTIVATED",
]
# A consumer owns its bundles, its verifiers and its reconciliation
# (references/downstream-confirmation.md, "Consumer side"). This gate only runs the
# consumer's declared entry point and reads its report; it holds no consumer logic.
CONSUMER_ENTRYPOINT = "tools/authority/reconcile_projection_bundles.py"
CONSUMER_REPORT_SCHEMA = "l9.projection-reconcile-report/v1"
CONSUMER_TIMEOUT_S = 1800
REQUIRE = {
    "registered": "REGISTERED",
    "released": "RELEASED_CANDIDATE",
    "admitted": "ADMITTED",
    "downstream": "DOWNSTREAM_USABLE",
    "activated": "OPERATIONALLY_ACTIVATED",
}
ITEM_KINDS = (
    "invariants",
    "vocabulary_terms",
    "contracts",
    "canonical_sources",
    "source_classes",
    "projection_profiles",
    "composition_profiles",
    "schemas",
    "compiler_artifacts",
)
# The ledger file that holds each kind of item; a release must cover it at current bytes.
KIND_LEDGER = {
    "invariants": "invariants.yaml",
    "vocabulary_terms": "vocabulary.yaml",
    "contracts": "contracts.yaml",
    "canonical_sources": "canonical_sources.yaml",
    "source_classes": "projection_profiles.yaml",
    "projection_profiles": "projection_profiles.yaml",
    "composition_profiles": "composition_profiles.yaml",
    "schemas": "generic_compiler_manifest.yaml",
    "compiler_artifacts": "generic_compiler_manifest.yaml",
}
# Compiler artifacts: the canonical compiler catalogs and contracts the generic compiler
# manifest registers (`requires.compiler_catalogs`, `requires.contracts`), plus the manifest
# itself. Each is identified by the `artifact_id` its file declares. They are not canonical
# sources (no projection), so a file the source registry already holds is left to that kind.
COMPILER_MANIFEST = "generic_compiler_manifest.yaml"
COMPILER_REGISTRY_LISTS = ("compiler_catalogs", "contracts")
# Collections a compiler artifact hosts as identities of other kinds, or as registrations;
# they are removed from its record so registering an identity does not redefine its host.
COMPILER_ARTIFACT_HOSTED = {
    "composition_profiles.yaml": (("profiles",),),
    COMPILER_MANIFEST: (
        ("requires", "semantic_catalogs"),
        ("requires", "artifact_schemas"),
        ("requires", "compiler_catalogs"),
        ("requires", "contracts"),
    ),
}
# A successor keeps its predecessor's identity family and raises its version.
ARTIFACT_VERSION = re.compile(r"^(?P<family>[^@\s]+)@(?P<version>[1-9]\d*)$")
RELEASES = "docs/semantic-foundation"
VERSION_DIR = re.compile(r"^v(\d+)\.(\d+)\.(\d+)$")
# The release-README status grammar (STATUS_LINE ... NOT_ADMITTED) is legacy/status_grammar.
# Targeted local validation: the gates this script runs itself. `make test`, the full
# suite, is not among them: it is CI's, and is proven by CI evidence (see CI_*) only for
# a run that executed it. A run whose test phase Core left to its nightly never did
# (CI_DEFERRED_PHASE).
# `make validate` is not either (M-DIR-FND-315 F02): it re-runs validate-semantics.py,
# which ``run_validator`` already ran once (and, under GITHUB_ACTIONS, this skill's
# suite, #405). Its SHA-pin audit is CI's `validate` phase (CI_REQUIRED_PHASES),
# proven by the same evidence.
MAKE_GATES = ("check",)
# The full suite, as a separate obligation: never executed here, only verified from the
# records of a CI run bound to the exact candidate (ci_verification). A satisfied run
# executed it only when its log's PASS line lists `test` (CI_DEFERRED_PHASE).
CI_SUITE_TARGET = "test"
CI_EVIDENCE_SCHEMA = "l9.projection-admission-ci-evidence/v1"
# The required run on this repository's pull requests: an organization ruleset (30371789,
# as read on 2026-12-24) requires the check `Analyze (central Core)` from
# Core's org-ci.yml at refs/heads/main. Its step `Run repository verification contract` runs
# `make setup validate check`, and `make test` only on an event whose test phase Core does
# not leave to its nightly (CI_DEFERRED_PHASE below: today no pull request, merge group or
# push runs it). It logs the coordinates it ran at (CORE_SHA, REVISION) and the phases it
# passed. A workflow blob, when the operator names one, must match too.
CI_DEFAULT_REQUIREMENT: dict[str, Any] = {
    "workflow_repository": "Quantum-L9/l9-ci-core",
    "workflow_path": ".github/workflows/org-ci.yml",
    "workflow_blob": None,
    "job": "Analyze (central Core)",
    "step": "Run repository verification contract",
    "log_scope": "core-repository-verification",
}
# The phases the run must have passed, read from the Core verification line (`test` may be
# absent only as CI_DEFERRED_PHASE allows).
CI_REQUIRED_PHASES = ("setup", "validate", "check", "test")
# Since 2026-12-21 Core runs no test phase on a pull request, merge group or push and leaves
# `make test` to its nightly (l9-ci-core docs/test-phase-nightly.md, TEST-NIGHTLY). `test` may
# be absent only when Core's own log says so for the run's event. The obligation then attests
# setup, validate and check; every suite in CI_SUITES is still proven by Core's receipt.
CI_DEFERRED_PHASE = "test"
CORE_TEST_DEFERRED = re.compile(
    r"^TEST-NIGHTLY: no test phase on (?P<event>[a-z_]+); the nightly full suite runs it$"
)
# Since 2026-12-26 Core runs no `make validate` on those events either (l9-ci-core#801,
# founder decision). `validate` may be absent under the same rule: Core's own log says so for
# the run's event. The suites in CI_SUITES ran in that phase, so no Core receipt can prove
# them then; the admission run (ADMISSION_RUN) does.
CI_NIGHTLY_PHASES = {
    CI_DEFERRED_PHASE: CORE_TEST_DEFERRED,
    "validate": re.compile(
        r"^make validate does not run on (?P<event>[a-z_]+): the nightly full suite runs it "
        r"\(docs/test-phase-nightly\.md\)$"
    ),
}
# This repository's own run of the Foundation validation and the admission suite, on a pull
# request that changes either. It is judged by ci_verification like any run, against the
# candidate, and its report by admission_run_verdict.
ADMISSION_RUN: dict[str, Any] = {
    "workflow_repository": REPOSITORY,
    "workflow_path": ".github/workflows/projection-admission-tests.yml",
    "job": "admission-suite",
    "step": "Run the projection-admission suite",
    "log_scope": "workflow-step",
}
ADMISSION_RUNNER = (
    ".claude/skills/l9-projection-admission/scripts/run_admission_suite.py"
)
# What produces the admission run's report. A candidate that changes either would write its
# own evidence, so they must be main's.
ADMISSION_PRODUCERS = (ADMISSION_RUN["workflow_path"], ADMISSION_RUNNER)
ADMISSION_REPORT_ARTIFACT = "l9-projection-admission-suite-"
# Core's record of whether the scope base was proven passed (l9-ci-core
# run-repository-verification `_summarise_base_proof`). It says nothing about which tests
# ran ("record only"), so it never narrows the scope. Every other `pr-test-scope:` line
# without the words `full test phase` does: a subset, a skip, a delta.
CORE_SCOPE_BASE_RECORD = re.compile(
    r"^pr-test-scope: base (?:[0-9a-f]{1,40}|unknown) "
    r"(?:proven by merge_group run \S+ \([^()]*\)|unproven \(.*\)); record only$"
)
CI_FAILED = frozenset({"failure", "timed_out", "startup_failure"})
CI_MERGE_EVENTS = frozenset({"pull_request", "pull_request_target", "merge_group"})
CI_RECEIPT_TYPE = "l9.receipt/validation@1"
# Suites whose full-suite obligation is separate from the CI run's own scope. A satisfied run
# attests only what it executed: `make test` runs the candidate's repo-test recipe (Repo.mk),
# `make validate` its repo-validate recipe when Core left the test phase to its nightly,
# or an in-repository workflow runs its step's `run:` text. A suite that neither that text nor
# a script it names refers to was not executed in CI and stays unresolved.
CI_SUITES: dict[str, str] = {
    "l9-projection-admission": ".claude/skills/l9-projection-admission/tests",
}
CI_NOT_EXECUTED = "not executed in any CI"
#: Marks a reason whose accounts of one suite execution disagree. A contradiction is
#: never overridden by a Core receipt: it stays unresolved.
CI_CONTRADICTORY = "(contradictory)"
# The typed reason every full-suite claim carries until a test-id universe from outside
# the result report is trusted (Core#447): the claim can then never be satisfied.
CI_COLLECTION_UNVERIFIED = (
    "collection completeness unverified: no trusted test-id universe outside the "
    "result report (pending Core#447)"
)
# Core's Analyze receipt (l9-ci-core docs/analyze-receipt.md, CORE-RECEIPT #447): one per
# Analyze job, uploaded as `l9-core-analyze-receipt-<run_id>-<run_attempt>-<matrix_id>`. It is
# the trusted test-id universe CI_COLLECTION_UNVERIFIED waits for: Core derives the expected
# tests from the tested revision under the repository's declared `test_roots`, which the run
# cannot narrow. Foundation consumes it; it never re-derives or redefines it.
# v4 (l9-ci-core#521, merged 6581cdad, CCVC L3) is what Core emits now. A receipt is read under
# the schema its own core_sha wrote, so v3 receipts of runs before #521 (#449, 2ec62578) stay
# readable under v3's own rule; nothing else differs between the two versions here.
CORE_RECEIPT_SCHEMA = "l9.core-analyze-receipt/v4"
# The completeness status that marks a whole full run, per receipt schema. v3: `complete`.
# v4: a full run is `unscoped`, complete only when whole (nothing missing, every declared root
# holding tests collected, not partial). v4's `complete_scoped` is complete only against its own
# scoped or empty selection (Core clears uncovered_roots for it, and requires scope scoped or
# none), so it never attests the full suite this consumer requires; `omitted`, v3 `incomplete`
# and `unknown` are never complete. `complete` must still be true and scope `full`.
CORE_FULL_RUN_COMPLETENESS = {
    "l9.core-analyze-receipt/v3": "complete",
    CORE_RECEIPT_SCHEMA: "unscoped",
}
CORE_EXPECTED_SCHEMA = "l9.analyze-expected-tests/v1"
CORE_RECEIPT_ARTIFACT = "l9-core-analyze-receipt-"
CORE_RECEIPT_FILE = "l9-core-analyze-receipt.json"
CORE_OBLIGATIONS = (
    "revision_bound",
    "scope_recorded",
    "expected_derived",
    "collection_complete",
    "tests_passed",
)
# A repository script named in a recipe or a run step (one level is read).
CI_SCRIPT = re.compile(r"(?:[\w.-]+/)+[\w.-]+\.(?:sh|py|js|mjs)")
# pytest's own result lines, as a CI job log carries them (timestamps already stripped).
PYTEST_OUTCOMES = "PASSED|FAILED|ERROR|SKIPPED|XFAIL|XPASS"
PYTEST_VERBOSE = re.compile(
    rf"^(?P<node>\S+)\s+(?P<outcome>{PYTEST_OUTCOMES})(?:\s+\[\s*\d+%\])?$"
)
PYTEST_SHORT = re.compile(
    rf"^(?P<outcome>{PYTEST_OUTCOMES})\s+(?P<node>\S+)(?:\s+-\s.*)?$"
)
PYTEST_PROGRESS = re.compile(
    r"^(?P<node>\S+\.py)\s+(?P<chars>[.FEsxX]+)(?:\s+\[\s*\d+%\])?$"
)
PYTEST_PROGRESS_CHAR = {
    ".": "PASSED",
    "F": "FAILED",
    "E": "ERROR",
    "s": "SKIPPED",
    "x": "XFAIL",
    "X": "XPASS",
}
PYTEST_FAILED = ("FAILED", "ERROR")
PYTEST_JSON_OUTCOME = {
    "PASSED": "passed",
    "FAILED": "failed",
    "ERROR": "error",
    "SKIPPED": "skipped",
    "XFAIL": "xfailed",
    "XPASS": "xpassed",
}
# A structured result artifact: its digest (sha256 of the zip GitHub serves), the totals a
# complete JUnit <testsuite> declares, and a bound on what one archive may unpack to.
# pytest-json summary keys that count failed or errored tests.
PYTEST_JSON_FAILED = ("failed", "error", "errors")
ARTIFACT_DIGEST = re.compile(r"^sha256:[0-9a-f]{64}$")
# A source class registered by records inline in projection_profiles.yaml rather than by a
# canonical artifact (shape: `canonical_owner` + this list). Each record is keyed by its id.
INLINE_RECORDS_KEY = "admitted_profiles"
INLINE_RECORD_FIELDS = ("id", "digest", "distribution_path")
JUNIT_TOTALS = ("tests", "failures", "errors", "skipped")
ARTIFACT_MAX_BYTES = 64 * 1024 * 1024
PYTEST_SUMMARY = re.compile(
    r"^=*\s*(?P<body>\d+ (?:passed|failed|errors?|skipped|deselected|xfailed|xpassed"
    r"|warnings?|subtests? passed)(?:, \d+ [a-z ]+?)*) in [\d.]+s(?: \([^)]*\))?\s*=*$"
)
# A GitHub job log line is "<RFC 3339 timestamp>Z <text>".
LOG_LINE = re.compile(r"^\ufeff?\d{4}-\d\d-\d\dT[\d:.]+Z ?(?P<text>.*)$")
CORE_PASS = re.compile(
    r"^repository verification: PASS \((?P<mode>[a-z]+); (?P<contract>v\d+); "
    r"(?P<phases>[^();]*)(?P<notes>(?:; .*)?)\)$"
)
# Since 2026-12-29 Core starts `make validate` on a judged event and stops it at its ceiling
# (l9-ci-core run.py `ceiling_sentence`). Its PASS line then lists the phase and says so here.
# The phase did not pass: it is read as left to the nightly. Any other note is not understood.
CORE_STOPPED = (
    r"; make {} stopped at its(?: \d+ s)? ceiling; the nightly full suite runs it "
    r"\(not a failure, and not a pass\)"
)
SHA1 = re.compile(r"^[0-9a-f]{40}$")
# The ADR acceptance grammar (NOT_ACCEPTED, QUOTED) is legacy/status_grammar.

# Identity shapes for new subject items (all ids on main at 9488d8f conform).
PROJECTION_ID = re.compile(r"^l9\.projection/[a-z0-9][a-z0-9.-]*@([1-9]\d*)$")
COMPOSITION_ID = re.compile(r"^l9\.compose/[a-z0-9][a-z0-9.-]*@([1-9]\d*)$")
CONTRACT_ID = re.compile(r"^l9\.contract/[a-z0-9][a-z0-9.-]*@[1-9]\d*$")
SCHEMA_DEFINITION = "l9.schema-definition/v1"
# A registered payload schema of the source-class dispatch protocol (compiler 0.10.0,
# l9_semantic_compiler/passes/payload_validation.py). Its identity is its own `schema_id`,
# never a `properties.schema.const` marker, and it carries one descriptor per source class.
SOURCE_CLASS_SCHEMA = "l9.source-class-payload-schema/v1"
SOURCE_CLASS_DISPATCH = {"protocol": "l9.payload-validation/source-class-dispatch@1"}
SOURCE_CLASS_KINDS = {
    "projection": "projection_payload_schema",
    "composition": "composition_payload_schema",
}
# Keys of the legacy union grammar a source-class registration must not carry.
LEGACY_GRAMMAR_KEYS = {
    "type",
    "properties",
    "fields",
    "required",
    "items",
    "const",
    "enum",
}
# Profile fields compiler 0.10.0 evaluates mechanically, and fields it can only report as
# unresolved (l9_semantic_compiler/passes/projection.py _PROJECTION_*, _COMPOSITION_*).
PROJECTION_FIELDS = {
    "id",
    "class",
    "consumer",
    "purpose",
    "sources",
    "output",
    "successor_of",
    "breaking_changes",
    "payload_validation",
    "forbidden",
    "rules",
}
COMPOSITION_FIELDS = {
    "id",
    "purpose",
    "accepts",
    "composes",
    "merge_strategy",
    "conflict_result",
    "output",
    "payload_validation",
    "required_provenance",
}
NAMESPACED_MERGE = {
    "placement": "source_class_namespace",
    "source_coverage": "exact",
    "duplicate_source": "conflict",
    "semantic_identity_collision": "require_equivalence",
}
DEEP_MERGE = {
    "mappings": "deep_merge_if_disjoint",
    "sequences": "preserve_source_order",
    "scalar_collision": "conflict",
    "semantic_identity_collision": "require_equivalence",
}


# --------------------------------------------------------------------------- git and trees


# Reuse of committed reads is bounded by one invocation (`reuse_scope`). Inside a scope a
# committed blob, a committed directory listing, and a committed absence are reused for the
# same resolved repository, commit, and path; outside any scope nothing is reused, so an
# independent evaluation or test always reads git afresh. Working-copy reads are never
# stored, a read failure is never stored, and an absence is stored only once the commit's
# own tree has been read and names no such entry. The store holds bytes, never verdicts.
class ReuseStore:
    """Immutable committed results produced inside one invocation."""

    def __init__(self) -> None:
        self.reads: dict[tuple[str, str, str], bytes | None] = {}
        self.listings: dict[tuple[str, str, str], tuple[str, ...]] = {}
        # Owner-named tables for other immutable results of the same invocation
        # (admission_runtime: legacy evidence and digest-checked pin bytes).
        self.tables: dict[str, dict[Any, Any]] = {}

    def table(self, name: str) -> dict[Any, Any]:
        return self.tables.setdefault(name, {})


_REUSE: ContextVar[ReuseStore | None] = ContextVar("l9_admission_reuse", default=None)
_MISSING = object()


def current_reuse() -> ReuseStore | None:
    """The active invocation's store, or None when no invocation scope is open."""
    return _REUSE.get()


@contextlib.contextmanager
def reuse_scope() -> Iterator[ReuseStore]:
    """Open one invocation's reuse scope; a nested call joins the scope already open."""
    active = _REUSE.get()
    if active is not None:
        yield active
        return
    store = ReuseStore()
    token = _REUSE.set(store)
    try:
        yield store
    finally:
        _REUSE.reset(token)


def reuse_invocation(fn: Callable[..., Any]) -> Callable[..., Any]:
    """Run *fn* as one invocation: its committed reads share one scope, then are dropped."""

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        with reuse_scope():
            return fn(*args, **kwargs)

    return wrapper


def run_git(repo: Path, *args: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        ["git", "-C", str(repo), *args], capture_output=True, text=True, check=False
    )


def git_out(repo: Path, *args: str) -> str:
    """Stdout of a git command that must succeed; any failure is UNRESOLVED."""
    done = run_git(repo, *args)
    if done.returncode != 0:
        raise InputError(f"git {' '.join(args)} failed: {done.stderr.strip()[:200]}")
    return done.stdout.strip()


def resolve_commit(repo: Path, ref: str) -> str:
    done = run_git(repo, "rev-parse", "--verify", f"{ref}^{{commit}}")
    if done.returncode != 0:
        raise InputError(f"{ref} does not resolve to a commit; fetch it first")
    return done.stdout.strip()


class Tree:
    """Read files from the working tree (ref None) or from a resolved git commit.

    A path that does not exist reads as None; any other read failure is UNRESOLVED.

    At a commit, absence is decided only by the commit's own tree (``_entry``). A path git
    cannot look up in that tree at all -- one that leaves the repository (``../outside``),
    an absolute path (``/etc/passwd``), a submodule (gitlink) entry whose object is not
    a readable blob, or the empty path ``""`` given to ``listdir`` -- is therefore
    UNRESOLVED (``InputError``), not absent or empty. This is a
    deliberate fail-closed change from the earlier ``cat-file -e`` probe, which reported
    such paths as absent; it never turns a refusal into a pass.
    """

    def __init__(self, repo: Path, ref: str | None = None) -> None:
        self.repo = repo
        self.ref = resolve_commit(repo, ref) if ref is not None else None

    def label(self) -> str:
        return self.ref[:12] if self.ref else "WORKTREE"

    def _entry(self, rel: str) -> str | None:
        """The object type the commit's tree names at *rel*, or None when it names nothing.

        Only the commit's tree objects are read, so an entry whose own object is unavailable
        is still reported. A tree that cannot be read is UNRESOLVED, never an absence.
        """
        target = rel.rstrip("/")
        done = subprocess.run(
            [
                "git",
                "--literal-pathspecs",
                "-C",
                str(self.repo),
                "ls-tree",
                "-z",
                self.ref,
                "--",
                target,
            ],
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            raise InputError(
                f"git ls-tree {self.label()} -- {target} failed: "
                f"{done.stderr.decode(errors='replace').strip()[:200]}"
            )
        for record in done.stdout.split(b"\0"):
            meta, sep, name = record.partition(b"\t")
            if sep and name.decode("utf-8", errors="surrogateescape") == target:
                return meta.split()[1].decode()
        return None

    def read(self, rel: str) -> bytes | None:
        if self.ref is None:
            path = self.repo / rel
            if not path.is_file():
                return None
            try:
                return path.read_bytes()
            except OSError as exc:
                raise InputError(f"cannot read {rel}: {exc}") from exc
        store = current_reuse()
        key = (str(Path(self.repo).resolve()), self.ref, rel)
        if store is not None:
            cached = store.reads.get(key, _MISSING)
            if cached is not _MISSING:
                return None if cached is None else bytes(cached)  # type: ignore[arg-type]
        # A successful show proves the committed path. After a failed show the commit's
        # tree decides: no entry is a genuine absence; an entry whose object cannot be
        # read is UNRESOLVED and is never stored, so a later read retries.
        # The trailing "--" is load-bearing: without it, git show retries an
        # unresolvable "<commit>:<rel>" whose rel holds a glob character (* ? [) as a
        # pathspec and exits 0 with empty output, so an absent path would read as an
        # empty file (and be stored as one). With "--" the argument is a revision only:
        # an absent path fails and falls through to the tree check below, while a
        # genuinely empty committed file still reads as b"".
        done = subprocess.run(
            ["git", "-C", str(self.repo), "show", f"{self.ref}:{rel}", "--"],
            capture_output=True,
            check=False,
        )
        if done.returncode != 0:
            if self._entry(rel) is None:
                if store is not None:
                    store.reads[key] = None
                return None
            raise InputError(
                f"git show {self.label()}:{rel} failed: the committed object is unavailable"
            )
        data = bytes(done.stdout)
        if store is not None:
            store.reads[key] = data
        return bytes(data)

    def is_dir(self, rel: str) -> bool:
        if self.ref is None:
            return (self.repo / rel).is_dir()
        done = run_git(self.repo, "cat-file", "-t", f"{self.ref}:{rel}")
        return done.returncode == 0 and done.stdout.strip() == "tree"

    def listdir(self, rel: str) -> list[str]:
        if self.ref is None:
            path = self.repo / rel
            return sorted(p.name for p in path.iterdir()) if path.is_dir() else []
        store = current_reuse()
        key = (str(Path(self.repo).resolve()), self.ref, rel)
        if store is not None:
            cached = store.listings.get(key)
            if cached is not None:
                return list(cached)
        if self._entry(rel) is None:
            if store is not None:
                store.listings[key] = ()
            return []
        listed = tuple(
            sorted(
                git_out(
                    self.repo, "ls-tree", "--name-only", f"{self.ref}:{rel}"
                ).split()
            )
        )
        if store is not None:
            store.listings[key] = listed
        return list(listed)

    def yaml(self, rel: str) -> dict[str, Any]:
        data = self.read(rel)
        if data is None:
            raise InputError(f"{self.label()}:{rel} is missing")
        return parse_yaml_mapping(data, f"{self.label()}:{rel}")

    def yaml_or_empty(self, rel: str) -> dict[str, Any]:
        """A ledger that may be absent (an empty base): absent reads as {}."""
        data = self.read(rel)
        return {} if data is None else parse_yaml_mapping(data, f"{self.label()}:{rel}")


class _UniqueKeyLoader(yaml.SafeLoader):
    """SafeLoader that refuses a repeated mapping key instead of keeping the last one."""


class _FastUniqueKeyLoader(getattr(yaml, "CSafeLoader", yaml.SafeLoader)):
    """The same on libyaml's parser, where PyYAML has it. ``_read_yaml`` decides when."""


#: Text libyaml reads otherwise than PyYAML's own parser, which decides what is valid here.
#: Most of it libyaml accepts and PyYAML refuses: a tab as separation space, ``?`` in a flow
#: collection, ``#`` right after a block scalar header or a directive. The rest it reads as
#: another value: a byte order mark inside the text, a bare ``!`` tag.
_PURE_PARSER_ONLY = re.compile(
    "[\x00-\x09\x0b-\x1f\x7f-\x9f\u2028\u2029\ud800-\udfff\ufeff\ufffe\uffff?]"
    r"|^%|(?:^|[\s,\[\]{}\-:])!|[|>][-+0-9]*#",
    re.MULTILINE,
)


def _unique_mapping(loader: Any, node: Any, deep: bool = False) -> Any:
    loader.flatten_mapping(node)
    seen: set[Any] = set()
    for key_node, _ in node.value:
        key = loader.construct_object(key_node, deep=deep)
        if key in seen:
            raise yaml.constructor.ConstructorError(
                None, None, f"duplicate mapping key {key!r}", key_node.start_mark
            )
        seen.add(key)
    return loader.construct_mapping(node, deep=deep)


for _loader in (_UniqueKeyLoader, _FastUniqueKeyLoader):
    _loader.add_constructor(
        yaml.resolver.BaseResolver.DEFAULT_MAPPING_TAG, _unique_mapping
    )


def _read_yaml(data: bytes | str) -> Any:
    """What ``_UniqueKeyLoader`` reads in *data*, by libyaml where the two agree.

    libyaml only ever answers with a value. What it refuses is read again, so every
    refusal and its message is the pure parser's.
    """
    try:
        text = data.decode("utf-8") if isinstance(data, bytes) else data
        if _PURE_PARSER_ONLY.search(text) is None:
            # SafeLoader subclass: no arbitrary objects
            return yaml.load(text, Loader=_FastUniqueKeyLoader)
    except (yaml.YAMLError, ValueError, TypeError):
        pass  # the pure parser below decides, and says why
    # SafeLoader subclass: no arbitrary objects
    return yaml.load(data, Loader=_UniqueKeyLoader)


def load_yaml(data: bytes | str) -> Any:
    """Parse YAML; a duplicated key raises yaml.YAMLError rather than silently collapsing.

    Inside one invocation the same bytes are parsed once: a release's evaluation reads the
    same ledgers at many revisions. Each caller gets its own copy, and a failure is not kept.
    """
    store = current_reuse()
    parsed = store.table("yaml") if store is not None else {}
    if data not in parsed:
        parsed[data] = _read_yaml(data)
    return copy.deepcopy(parsed[data]) if store is not None else parsed[data]


def parse_yaml_mapping(data: bytes, label: str) -> dict[str, Any]:
    try:
        value = load_yaml(data)
    except yaml.YAMLError as exc:
        raise InputError(f"{label} is not YAML: {exc}") from exc
    if not isinstance(value, dict):
        raise InputError(f"{label} is not a mapping")
    return value


def digest(value: Any) -> str:
    """The compiler's canonical-JSON digest (engine/canonical.py)."""
    data = json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=False)
    return "sha256:" + hashlib.sha256(data.encode("utf-8")).hexdigest()


def sha_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def version_key(name: str) -> tuple[int, ...]:
    match = VERSION_DIR.match(name)
    if match is None:
        raise InputError(f"{name} is not a release version")
    return tuple(int(x) for x in match.groups())


# --------------------------------------------------------------------------- subject


def load_subject(path: Path) -> dict[str, list[str]]:
    """The declared subject: one list per kind, plus `revisions` (`<kind>:<id>` entries).

    A revision names an identity that already exists in the admitted base and whose meaning
    this admission changes on purpose. A changed identity left undeclared is a silent
    reinterpretation and fails the subject's closure.
    """
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise InputError(f"unreadable subject {path}: {exc}") from exc
    if not isinstance(raw, dict) or raw.get("schema") != SUBJECT_SCHEMA:
        raise InputError(f"subject must declare schema {SUBJECT_SCHEMA}")
    unknown = sorted(set(raw) - {"schema", "description", "revisions", *ITEM_KINDS})
    if unknown:
        raise InputError(f"subject has unknown keys {unknown}")
    subject: dict[str, list[str]] = {}
    for kind in (*ITEM_KINDS, "revisions"):
        items = raw.get(kind, [])
        if not isinstance(items, list) or not all(
            isinstance(i, str) and i for i in items
        ):
            raise InputError(f"subject.{kind} must be a list of non-empty strings")
        if len(set(items)) != len(items):
            raise InputError(f"subject.{kind} repeats an item")
        subject[kind] = items
    if not any(subject[k] for k in ITEM_KINDS):
        raise InputError("subject names no items")
    for entry in subject["revisions"]:
        kind, _, ident = entry.partition(":")
        if kind not in ITEM_KINDS or not ident:
            raise InputError(f"subject.revisions entry {entry} is not <kind>:<id>")
        if ident not in subject[kind]:
            raise InputError(
                f"subject.revisions entry {entry} is not also listed in subject.{kind}"
            )
    return subject


# --------------------------------------------------------------------------- registries


def source_registry(tree: Tree) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """Unique canonical sources by id, and every ambiguity in the registry.

    A duplicated id or path is never resolved by position: the duplicated id is left out of
    the returned map, so every lookup of it fails, and the ambiguity is reported.
    """
    doc = tree.yaml_or_empty("semantics/canonical_sources.yaml")
    entries = [e for e in doc.get("sources") or [] if isinstance(e, dict)]
    problems: list[str] = []
    by_id: dict[str, list[dict[str, Any]]] = {}
    by_path: dict[str, list[str]] = {}
    for entry in entries:
        ident = entry.get("id")
        if not isinstance(ident, str) or not ident:
            problems.append("canonical source registry: an entry has no id")
            continue
        by_id.setdefault(ident, []).append(entry)
        if isinstance(entry.get("path"), str):
            by_path.setdefault(entry["path"], []).append(ident)
    for ident, found in sorted(by_id.items()):
        if len(found) > 1:
            problems.append(
                f"canonical source registry: id {ident} is registered {len(found)} times"
            )
    for path, ids in sorted(by_path.items()):
        if len(ids) > 1:
            problems.append(
                f"canonical source registry: path {path} is registered by {sorted(ids)}"
            )
    unique = {i: f[0] for i, f in by_id.items() if len(f) == 1}
    return unique, problems


def _sources(tree: Tree) -> dict[str, dict[str, Any]]:
    return source_registry(tree)[0]


def schema_registry(tree: Tree) -> dict[str, Any]:
    """Registered payload/envelope schemas: files, their documents, and const -> files."""
    requires = (
        tree.yaml_or_empty("semantics/generic_compiler_manifest.yaml").get("requires")
        or {}
    )
    files = list(requires.get("artifact_schemas") or [])
    problems: list[str] = []
    for name in sorted({f for f in files if files.count(f) > 1}):
        problems.append(f"artifact_schemas lists {name} {files.count(name)} times")
    docs: dict[str, dict[str, Any]] = {}
    consts: dict[str, list[str]] = {}
    for name in dict.fromkeys(files):
        data = tree.read(f"semantics/{name}")
        if data is None:
            continue
        try:
            doc = load_yaml(data)
        except yaml.YAMLError as exc:
            raise InputError(
                f"{tree.label()}:semantics/{name} is not YAML: {exc}"
            ) from exc
        if not isinstance(doc, dict):
            raise InputError(f"{tree.label()}:semantics/{name} is not a mapping")
        docs[name] = doc
        const = schema_identity(doc)
        if const is not None:
            consts.setdefault(const, []).append(name)
    for const, names in sorted(consts.items()):
        if len(names) > 1:
            problems.append(
                f"output schema identity {const} is declared by {len(names)} registered "
                f"schemas {sorted(names)}"
            )
    return {
        "files": files,
        "docs": docs,
        "consts": consts,
        "catalogs": set(requires.get("semantic_catalogs") or []),
        "problems": problems,
    }


def schema_identity(doc: Any) -> str | None:
    """The output-schema identity a registered payload schema declares.

    A source-class registration names itself with `schema_id`; a schema-definition
    document is identified by its `properties.schema.const` marker.
    """
    if not isinstance(doc, dict):
        return None
    if doc.get("schema") == SOURCE_CLASS_SCHEMA:
        sid = doc.get("schema_id")
        return sid if isinstance(sid, str) and sid.strip() else None
    const = ((doc.get("properties") or {}).get("schema") or {}).get("const")
    return const if isinstance(const, str) else None


def _schema_consts(tree: Tree, artifact_schemas: list[str]) -> dict[str, str]:
    """output.schema value -> the one registered schema declaring it (ambiguous ones omitted)."""
    del artifact_schemas  # the registry is read whole so a duplicate cannot hide
    reg = schema_registry(tree)
    return {c: names[0] for c, names in reg["consts"].items() if len(names) == 1}


def _class_artifacts(tree: Tree) -> dict[str, str]:
    classes = (
        tree.yaml_or_empty("semantics/projection_profiles.yaml").get("source_classes")
        or {}
    )
    return {
        cls: f"semantics/{decl['canonical_artifact']}"
        for cls, decl in classes.items()
        if isinstance(decl, dict) and isinstance(decl.get("canonical_artifact"), str)
    }


def strip_paths(
    document: dict[str, Any], paths: tuple[tuple[str, ...], ...]
) -> dict[str, Any]:
    """A copy of `document` with each nested key path removed."""
    doc = copy.deepcopy(document)
    for path in paths:
        node: Any = doc
        for key in path[:-1]:
            node = node.get(key) if isinstance(node, dict) else None
        if isinstance(node, dict):
            node.pop(path[-1], None)
    return doc


def compiler_artifact_record(name: str, doc: dict[str, Any]) -> dict[str, Any]:
    """What a compiler artifact means: its document without the identities it hosts."""
    return strip_paths(doc, COMPILER_ARTIFACT_HOSTED.get(name, ()))


def compiler_artifact_registry(tree: Tree) -> dict[str, Any]:
    """Compiler artifacts by declared `artifact_id`, and every ambiguity in the registry.

    The registry is the manifest itself (when it declares an artifact_id) and every file in
    its `requires.compiler_catalogs` and `requires.contracts`. A file listed twice, listed
    but absent, or declaring no artifact_id, and an id two files declare, are problems; an
    ambiguous id is left out of `files`, so every lookup of it fails.
    """
    manifest = tree.yaml_or_empty(f"semantics/{COMPILER_MANIFEST}")
    requires = manifest.get("requires") or {}
    sources = {
        e.get("path") for e in source_registry(tree)[0].values() if isinstance(e, dict)
    }
    listed: list[str] = []
    for key in COMPILER_REGISTRY_LISTS:
        listed += [n for n in requires.get(key) or [] if isinstance(n, str)]
    problems = [
        f"compiler artifact registry: {n} is listed {listed.count(n)} times"
        for n in sorted({n for n in listed if listed.count(n) > 1})
    ]
    docs: dict[str, dict[str, Any]] = {}
    ids: dict[str, list[str]] = {}
    if isinstance(manifest.get("artifact_id"), str):
        docs[COMPILER_MANIFEST] = manifest
        ids.setdefault(manifest["artifact_id"], []).append(COMPILER_MANIFEST)
    for name in dict.fromkeys(listed):
        rel = f"semantics/{name}"
        if rel in sources or name == COMPILER_MANIFEST:
            continue
        data = tree.read(rel)
        if data is None:
            problems.append(f"compiler artifact registry: {rel} is listed but absent")
            continue
        doc = parse_yaml_mapping(data, f"{tree.label()}:{rel}")
        ident = doc.get("artifact_id")
        if not _nonempty_str(ident):
            problems.append(
                f"compiler artifact registry: {rel} declares no artifact_id"
            )
            continue
        docs[name] = doc
        ids.setdefault(ident, []).append(name)
    for ident, names in sorted(ids.items()):
        if len(names) > 1:
            problems.append(
                f"compiler artifact registry: artifact_id {ident} is declared by "
                f"{sorted(names)}"
            )
    return {
        "files": {i: n[0] for i, n in ids.items() if len(n) == 1},
        "docs": docs,
        "problems": problems,
    }


def artifact_inputs(doc: Any) -> list[str]:
    """Every `*.yaml` file a compiler artifact names under its `inputs`, in order."""
    found: list[str] = []

    def walk(value: Any) -> None:
        if isinstance(value, dict):
            for child in value.values():
                walk(child)
        elif isinstance(value, list):
            for child in value:
                walk(child)
        elif isinstance(value, str) and value.endswith(".yaml"):
            found.append(value)

    walk((doc or {}).get("inputs") if isinstance(doc, dict) else None)
    return list(dict.fromkeys(found))


def uses_reference_closure(profile: Any) -> bool:
    """A profile selecting with the l9.selector/v2 reference_closure triple."""
    sources = profile.get("sources") if isinstance(profile, dict) else None
    return any(
        selector == REFERENCE_CLOSURE_SELECTOR
        for spec in (sources or {}).values()
        if isinstance(spec, dict)
        for selector in spec.get("selectors") or []
    )


def subject_files(tree: Tree, subject: dict[str, list[str]]) -> list[str]:
    """Every semantics/ file whose bytes carry a subject item."""
    files = {f"semantics/{KIND_LEDGER[k]}" for k in ITEM_KINDS if subject.get(k)}
    files |= {f"semantics/{name}" for name in subject["schemas"]}
    sources = _sources(tree)
    for ref in subject["canonical_sources"]:
        if ref in sources and isinstance(sources[ref].get("path"), str):
            files.add(sources[ref]["path"])
    artifacts = _class_artifacts(tree)
    files |= {artifacts[c] for c in subject["source_classes"] if c in artifacts}
    if subject.get("compiler_artifacts"):
        compilers = compiler_artifact_registry(tree)["files"]
        files |= {
            f"semantics/{compilers[i]}"
            for i in subject["compiler_artifacts"]
            if i in compilers
        }
    return sorted(files)


# --------------------------------------------------------------------------- registration


def _ids(entries: Any) -> list[str]:
    return [e.get("id") for e in entries or [] if isinstance(e, dict)]


def _nonempty_str(value: Any) -> bool:
    return isinstance(value, str) and bool(value.strip())


class Registration:
    """Every subject item registered on every surface it needs, in one tree.

    ``records`` captures what admission must keep identical: each item's record and the bytes
    of each file that is itself a subject item (model ledgers, schemas). ``unresolvable``
    lists declarations compiler 0.10.0 can only report as unresolved: they do not block
    registration, but they keep a profile's downstream result `unknown`, never PASS.
    """

    def __init__(self, tree: Tree, subject: dict[str, list[str]]) -> None:
        self.tree = tree
        self.subject = subject
        self.gaps: list[str] = []
        self.records: dict[str, Any] = {}
        self.unresolvable: list[str] = []
        self.invariants = [
            e
            for e in tree.yaml_or_empty("semantics/invariants.yaml").get("invariants")
            or []
            if isinstance(e, dict)
        ]
        self.terms = tree.yaml_or_empty("semantics/vocabulary.yaml").get("terms") or {}
        self.contracts = [
            e
            for e in tree.yaml_or_empty("semantics/contracts.yaml").get("contracts")
            or []
            if isinstance(e, dict)
        ]
        self.sources, source_problems = source_registry(tree)
        self.profiles_doc = tree.yaml_or_empty("semantics/projection_profiles.yaml")
        self.classes = self.profiles_doc.get("source_classes") or {}
        self.projections = [
            p
            for p in self.profiles_doc.get("projection_profiles") or []
            if isinstance(p, dict)
        ]
        self.compositions = [
            p
            for p in tree.yaml_or_empty("semantics/composition_profiles.yaml").get(
                "profiles"
            )
            or []
            if isinstance(p, dict)
        ]
        self.schemas = schema_registry(tree)
        self.ir_ids = {
            e.get("id")
            for e in tree.yaml_or_empty("semantics/ir_catalog.yaml").get("irs") or []
            if isinstance(e, dict) and _nonempty_str(e.get("id"))
        }
        forbidden = self.profiles_doc.get("forbidden_constraints") or {}
        self.forbidden_defs = set((forbidden.get("definitions") or {}).keys())
        # Registry ambiguity blocks every subject: resolution by position is not resolution.
        self.gaps += source_problems + self.schemas["problems"]

    @property
    def compilers(self) -> dict[str, Any]:
        """The compiler artifact registry, read on first use only."""
        if not hasattr(self, "_compilers"):
            self._compilers = compiler_artifact_registry(self.tree)
        return self._compilers

    # ------------------------------------------------------------------ helpers

    def unique(
        self, kind: str, ident: str, entries: list[Any]
    ) -> dict[str, Any] | None:
        found = [e for e in entries if e.get("id") == ident]
        if len(found) != 1:
            self.gaps.append(f"{kind} {ident}: defined {len(found)} times")
            return None
        self.records[f"{kind}:{ident}"] = found[0]
        return found[0]

    def dependency_file(self, rel: str) -> None:
        data = self.tree.read(rel)
        self.records[f"dep:file:{rel}"] = None if data is None else sha_bytes(data)

    def projection_dependencies(self, profile: dict[str, Any]) -> None:
        """Bytes a projection's meaning depends on: its sources, schema and criteria."""
        for cls in profile.get("sources") or {}:
            artifact = (self.classes.get(cls) or {}).get("canonical_artifact")
            if isinstance(artifact, str):
                self.dependency_file(f"semantics/{artifact}")
        schema_id = (profile.get("output") or {}).get("schema")
        names = (
            self.schemas["consts"].get(schema_id)
            if isinstance(schema_id, str)
            else None
        )
        for name in names or []:
            self.dependency_file(f"semantics/{name}")
        definitions = (self.profiles_doc.get("forbidden_constraints") or {}).get(
            "definitions"
        ) or {}
        for token in profile.get("forbidden") or []:
            self.records[f"dep:forbidden:{token}"] = definitions.get(token)

    def file_record(self, key: str, rel: str) -> bool:
        data = self.tree.read(rel)
        if data is None:
            return False
        self.records[key] = sha_bytes(data)
        return True

    def projectable_source(self, rel: str, who: str) -> dict[str, Any] | None:
        """The one registered source at `rel`, canonical, projectable and in the catalogs."""
        found = [e for e in self.sources.values() if e.get("path") == rel]
        if len(found) != 1:
            self.gaps.append(
                f"{who}: {rel} is bound to {len(found)} registered sources, not exactly one"
            )
            return None
        entry = found[0]
        if entry.get("canonical") is not True:
            self.gaps.append(f"{who}: source {entry['id']} is not canonical: true")
        if entry.get("projection_allowed") is not True:
            self.gaps.append(f"{who}: source {entry['id']} is not projection_allowed")
        if Path(rel).name not in self.schemas["catalogs"]:
            self.gaps.append(f"{who}: {Path(rel).name} is not in semantic_catalogs")
        return entry

    def output_schema(self, who: str, profile: dict[str, Any]) -> str | None:
        schema = (profile.get("output") or {}).get("schema")
        names = self.schemas["consts"].get(schema) if isinstance(schema, str) else None
        if not names:
            self.gaps.append(f"{who}: no registered schema declares {schema}")
            return None
        if len(names) > 1:
            return None  # already reported as a registry ambiguity
        doc = self.schemas["docs"][names[0]]
        governed = doc.get("governed_by")
        if isinstance(governed, dict) and profile.get("id") not in governed.values():
            self.gaps.append(
                f"{who}: schema {names[0]} is governed_by {governed}, not this profile"
            )
        return names[0]

    # ------------------------------------------------------------------ kinds

    def invariant(self, ident: str) -> None:
        entry = self.unique("invariant", ident, self.invariants)
        if entry is None:
            return
        if not _nonempty_str(entry.get("statement")):
            self.gaps.append(f"invariant {ident}: no statement")
        if entry.get("scope") != "global":
            self.gaps.append(f"invariant {ident}: scope is not global")
        if not _nonempty_str(entry.get("owner")):
            self.gaps.append(f"invariant {ident}: no owner")
        statement = " ".join(str(entry.get("statement", "")).split()).lower()
        twins = [
            e.get("id")
            for e in self.invariants
            if e is not entry
            and statement
            and " ".join(str(e.get("statement", "")).split()).lower() == statement
        ]
        if twins:
            self.gaps.append(
                f"invariant {ident}: duplicates the governing statement of {twins}"
            )

    def term(self, term: str) -> None:
        record = self.terms.get(term)
        if not isinstance(record, dict):
            self.gaps.append(
                f"vocabulary term {term}: absent from vocabulary.yaml terms"
            )
            return
        self.records[f"term:{term}"] = record
        if isinstance(record.get("subtype_of"), str):
            self.records[f"dep:term:{record['subtype_of']}"] = self.terms.get(
                record["subtype_of"]
            )
        if isinstance(record.get("detailed_model"), str):
            self.dependency_file(f"semantics/{record['detailed_model']}")
        if not _nonempty_str(record.get("definition")):
            self.gaps.append(f"vocabulary term {term}: no definition")
        if not _nonempty_str(record.get("semantic_class")):
            self.gaps.append(f"vocabulary term {term}: no semantic_class")
        parent = record.get("subtype_of")
        if parent is not None and parent not in self.terms:
            self.gaps.append(
                f"vocabulary term {term}: subtype_of {parent} is not a term"
            )
        model = record.get("detailed_model")
        if model is not None and not any(
            e.get("path") == f"semantics/{model}" for e in self.sources.values()
        ):
            self.gaps.append(
                f"vocabulary term {term}: detailed_model {model} is not a registered source"
            )

    def contract(self, ident: str) -> None:
        entry = self.unique("contract", ident, self.contracts)
        if entry is None:
            return
        if not CONTRACT_ID.match(ident):
            self.gaps.append(f"contract {ident}: id is not l9.contract/<name>@<N>")
        for field in ("purpose", "scope", "owner"):
            if not _nonempty_str(entry.get(field)):
                self.gaps.append(f"contract {ident}: no {field}")
        refs = entry.get("source_invariants")
        if not isinstance(refs, list) or not refs:
            self.gaps.append(f"contract {ident}: no source_invariants")
            return
        known = set(_ids(self.invariants))
        for ref in refs:
            found = [e for e in self.invariants if e.get("id") == ref]
            self.records[f"dep:invariant:{ref}"] = found[0] if len(found) == 1 else None
        for ref in refs:
            if ref not in known:
                self.gaps.append(
                    f"contract {ident}: source invariant {ref} is not defined"
                )

    def canonical_source(self, ref: str) -> None:
        entry = self.sources.get(ref)
        if entry is None:
            self.gaps.append(
                f"canonical source {ref}: not registered exactly once in canonical_sources.yaml"
            )
            return
        self.records[f"source:{ref}"] = entry
        path = entry.get("path")
        if not isinstance(path, str) or not self.file_record(
            f"source_file:{ref}", path
        ):
            self.gaps.append(f"canonical source {ref}: path {path} does not exist")
            return
        self.projectable_source(path, f"canonical source {ref}")

    def source_class(self, cls: str) -> None:
        decl = self.classes.get(cls)
        # A non-mapping declaration declares nothing: the same gap as an absent one.
        artifact = decl.get("canonical_artifact") if isinstance(decl, dict) else None
        if not artifact and isinstance(decl, dict) and INLINE_RECORDS_KEY in decl:
            self.inline_source_class(cls, decl)
            return
        if not artifact:
            self.gaps.append(
                f"source class {cls}: not declared in projection_profiles source_classes"
            )
            return
        self.records[f"source_class:{cls}"] = decl
        rel = f"semantics/{artifact}"
        if self.projectable_source(rel, f"source class {cls}") is None:
            return
        if not self.file_record(f"source_class_file:{cls}", rel):
            self.gaps.append(f"source class {cls}: {rel} does not exist")

    def inline_source_class(self, cls: str, decl: dict[str, Any]) -> None:
        """A class whose records live in the ledger itself: `canonical_owner` + `admitted_profiles`.

        Such a class has no canonical artifact to hash. Its subject is the declaration and
        each inline record, keyed by the record id, so a change to any record (digest or
        distribution path) is a change to the subject. A record set that cannot be keyed
        exactly is a gap, never a partial registration.
        """
        who = f"source class {cls}"
        start = len(self.gaps)
        if not _nonempty_str(decl.get("canonical_owner")):
            self.gaps.append(
                f"{who}: inline {INLINE_RECORDS_KEY} without a canonical_owner"
            )
        records = decl.get(INLINE_RECORDS_KEY)
        if not isinstance(records, list) or not records:
            self.gaps.append(f"{who}: {INLINE_RECORDS_KEY} is not a non-empty list")
            records = []
        keyed: dict[str, dict[str, Any]] = {}
        for i, entry in enumerate(records):
            where = f"{who}: {INLINE_RECORDS_KEY}[{i}]"
            if not isinstance(entry, dict):
                self.gaps.append(f"{where} is not a mapping")
                continue
            missing = [
                f for f in INLINE_RECORD_FIELDS if not _nonempty_str(entry.get(f))
            ]
            if missing:
                self.gaps.append(f"{where}: missing or empty {missing}")
                continue
            if not ARTIFACT_DIGEST.match(entry["digest"]):
                self.gaps.append(
                    f"{where}: digest {entry['digest']!r} is not sha256:<64 hex>"
                )
            ident = entry["id"]
            if ident in keyed:
                self.gaps.append(
                    f"{who}: {INLINE_RECORDS_KEY} id {ident} appears twice"
                )
            keyed[ident] = entry
        if len(self.gaps) != start:
            return
        self.records[f"source_class:{cls}"] = decl
        for ident, entry in keyed.items():
            self.records[f"source_class_record:{cls}:{ident}"] = entry

    def projection_profile(self, ref: str) -> None:
        profile = self.unique("projection profile", ref, self.projections)
        if profile is None:
            return
        who = f"projection profile {ref}"
        if not PROJECTION_ID.match(ref):
            self.gaps.append(f"{who}: id is not l9.projection/<name>@<N>")
        unknown = sorted(set(profile) - PROJECTION_FIELDS)
        if unknown:
            self.gaps.append(f"{who}: fields {unknown} are refused by the compiler")
        if profile.get("class") not in (self.profiles_doc.get("profile_classes") or {}):
            self.gaps.append(
                f"{who}: class {profile.get('class')} is not a profile class"
            )
        if profile.get("class") == "consumer" and not _nonempty_str(
            profile.get("consumer")
        ):
            self.gaps.append(f"{who}: a consumer-class profile names no consumer")
        if not _nonempty_str(profile.get("purpose")):
            self.gaps.append(f"{who}: no purpose")
        sources = profile.get("sources")
        if not isinstance(sources, dict) or not sources:
            self.gaps.append(f"{who}: selects no source class")
            sources = {}
        for cls, spec in sources.items():
            self._profile_source(who, cls, spec, sources)
        if uses_reference_closure(profile):
            self.reference_closure_model(who)
        self.payload_validation(
            who, profile, "projection", self.output_schema(who, profile)
        )
        self.projection_dependencies(profile)
        for token in profile.get("forbidden") or []:
            if token not in self.forbidden_defs:
                self.unresolvable.append(
                    f"{who}: forbidden category {token} has no criterion in "
                    "forbidden_constraints.definitions (PROJECTION-016: unresolved)"
                )
        for rule in profile.get("rules") or []:
            self.unresolvable.append(f"{who}: declared rule {rule} has no criterion")
        for key in sorted(k for k in profile.get("output") or {} if k != "schema"):
            self.unresolvable.append(
                f"{who}: output.{key} is not realized by projection"
            )
        predecessor = profile.get("successor_of")
        if predecessor is not None:
            prior = [p for p in self.projections if p.get("id") == predecessor]
            if len(prior) != 1:
                self.gaps.append(
                    f"{who}: successor_of {predecessor} is not one profile"
                )
            elif (prior[0].get("class"), prior[0].get("consumer")) != (
                profile.get("class"),
                profile.get("consumer"),
            ):
                self.gaps.append(
                    f"{who}: a successor keeps its predecessor's class and consumer "
                    "(PROJECTION-014)"
                )

    def reference_closure_model(self, who: str) -> None:
        """A reference_closure selector depends on the registered l9.selector/v2 model."""
        name = Path(REFERENCE_CLOSURE_MODEL).name
        found = [i for i, n in self.compilers["files"].items() if n == name]
        if len(found) != 1:
            self.gaps.append(
                f"{who}: selects with reference_closure, but {name} is not one registered "
                "compiler artifact (generic_compiler_manifest.yaml compiler_catalogs)"
            )
            return
        self.records[f"dep:compiler_artifact:{found[0]}"] = compiler_artifact_record(
            name, self.compilers["docs"][name]
        )

    def compiler_artifact(self, ident: str) -> None:
        """A compiler catalog or contract the generic compiler manifest registers."""
        who = f"compiler artifact {ident}"
        files, docs = self.compilers["files"], self.compilers["docs"]
        name = files.get(ident)
        if name is None:
            self.gaps.append(
                f"{who}: not declared by exactly one file the generic compiler manifest "
                "registers (itself, requires.compiler_catalogs, requires.contracts)"
            )
            return
        doc = docs[name]
        self.records[f"compiler_artifact:{ident}"] = compiler_artifact_record(name, doc)
        if doc.get("canonical") is not True:
            self.gaps.append(f"{who}: {name} is not canonical: true")
        if (doc.get("authority") or {}).get("owner") != REPOSITORY:
            self.gaps.append(f"{who}: {name} authority.owner is not {REPOSITORY}")
        predecessor = doc.get("successor_of")
        if predecessor is not None:
            prior = files.get(predecessor) if isinstance(predecessor, str) else None
            mine = ARTIFACT_VERSION.match(ident)
            theirs = ARTIFACT_VERSION.match(predecessor) if prior else None
            if prior is None:
                self.gaps.append(
                    f"{who}: successor_of {predecessor} is not one registered compiler "
                    "artifact"
                )
            else:
                self.records[f"dep:compiler_artifact:{predecessor}"] = (
                    compiler_artifact_record(prior, docs[prior])
                )
                if not (
                    mine
                    and theirs
                    and mine["family"] == theirs["family"]
                    and int(mine["version"]) > int(theirs["version"])
                ):
                    self.gaps.append(
                        f"{who}: a successor keeps the identity family of "
                        f"{predecessor} and raises its version"
                    )
        by_name = {n: i for i, n in files.items()}
        for ref in artifact_inputs(doc):
            rel = f"semantics/{ref}"
            if ref in by_name:
                self.records[f"dep:compiler_artifact:{by_name[ref]}"] = (
                    compiler_artifact_record(ref, docs[ref])
                )
            elif any(e.get("path") == rel for e in self.sources.values()) or (
                ref == "canonical_sources.yaml"
            ):
                self.dependency_file(rel)
            else:
                self.gaps.append(
                    f"{who}: input {ref} is neither a registered compiler artifact nor a "
                    "registered canonical source"
                )

    def _profile_source(
        self, who: str, cls: str, spec: Any, sources: dict[str, Any] | None = None
    ) -> None:
        decl = self.classes.get(cls)
        artifact = (decl or {}).get("canonical_artifact")
        if not artifact:
            self.gaps.append(f"{who}: source class {cls} undeclared")
            return
        rel = f"semantics/{artifact}"
        if self.projectable_source(rel, f"{who}: source class {cls}") is None:
            return
        selectors = (spec or {}).get("selectors") if isinstance(spec, dict) else None
        if not isinstance(selectors, list) or not selectors:
            self.gaps.append(f"{who}: source class {cls} declares no selectors")
            return
        data = self.tree.read(rel)
        if data is None:
            self.gaps.append(f"{who}: source class {cls}: {rel} does not exist")
            return
        document = parse_yaml_mapping(data, f"{self.tree.label()}:{rel}")
        for selector in selectors:
            if selector == REFERENCE_CLOSURE_SELECTOR:
                self._reference_closure(who, cls, document, sources or {})
                continue
            try:
                resolved = resolve_selector(document, parse_selector(selector))
            except SelectorError as exc:
                self.gaps.append(f"{who}: selector {selector} on {cls}: {exc}")
                continue
            if not resolved:
                self.gaps.append(
                    f"{who}: selector {selector} selects nothing in {rel} "
                    "(missing_required_selector_result_is_invalid)"
                )

    def _reference_closure(
        self, who: str, cls: str, invariants: Any, sources: dict[str, Any]
    ) -> None:
        """The one reference triple l9.selector/v2 admits (semantics/selector_model_v2.yaml).

        Roots are the contracts the same profile's contracts source selects; the result is the
        invariants their source_invariants name, one hop. A missing contracts source, an
        unresolvable root selector, or a cited entry that is not a declared global invariant
        owned by Quantum-L9/.github is a gap (L9-UNKNOWN-001), never a partial result.
        """
        where = f"{who}: selector {REFERENCE_CLOSURE_SELECTOR} on {cls}"
        if cls != "invariants":
            self.gaps.append(
                f"{where}: reference_closure is admitted only on invariants"
            )
            return
        if self.tree.read(REFERENCE_CLOSURE_MODEL) is None:
            self.gaps.append(f"{where}: {REFERENCE_CLOSURE_MODEL} is not registered")
            return
        spec = sources.get("contracts")
        roots_sel = spec.get("selectors") if isinstance(spec, dict) else None
        if not isinstance(roots_sel, list) or not roots_sel:
            self.gaps.append(
                f"{where}: the profile has no contracts source to root the closure"
            )
            return
        contracts = self.tree.yaml_or_empty("semantics/contracts.yaml")
        try:
            selected = select_payload(contracts, roots_sel)
        except SelectorError as exc:
            self.gaps.append(f"{where}: roots unresolved: {exc}")
            return
        roots = selected.get("contracts") if isinstance(selected, dict) else None
        declared = {
            i.get("id"): i
            for i in (invariants or {}).get("invariants") or []
            if isinstance(i, dict)
        }
        reached = 0
        for record in roots if isinstance(roots, list) else []:
            cid = record.get("id") if isinstance(record, dict) else None
            full = [
                c
                for c in contracts.get("contracts") or []
                if isinstance(c, dict) and c.get("id") == cid
            ]
            cited = full[0].get("source_invariants") if len(full) == 1 else None
            if not isinstance(cited, list):
                self.gaps.append(f"{where}: root {cid} has no source_invariants list")
                continue
            for entry in cited:
                target = declared.get(entry) if isinstance(entry, str) else None
                if target is None:
                    self.gaps.append(f"{where}: root {cid} cites undeclared {entry!r}")
                elif (target.get("scope"), target.get("owner")) != (
                    "global",
                    "Quantum-L9/.github",
                ):
                    self.gaps.append(
                        f"{where}: root {cid} reaches non-global invariant {entry}"
                    )
                else:
                    reached += 1
        if not reached:
            self.gaps.append(
                f"{where}: selects nothing (missing_required_selector_result_is_invalid)"
            )

    def composition_profile(self, ref: str) -> None:
        profile = self.unique("composition profile", ref, self.compositions)
        if profile is None:
            return
        who = f"composition profile {ref}"
        if not COMPOSITION_ID.match(ref):
            self.gaps.append(f"{who}: id is not l9.compose/<name>@<N>")
        unknown = sorted(set(profile) - COMPOSITION_FIELDS)
        if unknown:
            self.gaps.append(f"{who}: fields {unknown} are refused by the compiler")
        if profile.get("accepts") != ["projection_artifact"]:
            self.gaps.append(f"{who}: accepts is not [projection_artifact]")
        if profile.get("conflict_result") != "invalid":
            self.gaps.append(f"{who}: conflict_result is not invalid")
        strategy = profile.get("merge_strategy")
        composes = (profile.get("composes") or {}).get("projection_profile")
        if strategy == NAMESPACED_MERGE:
            if composes is None:
                self.gaps.append(f"{who}: a namespaced composition names no profile")
        elif strategy != DEEP_MERGE:
            self.gaps.append(f"{who}: merge_strategy is not a supported exact strategy")
        if composes is not None and _ids(self.projections).count(composes) != 1:
            self.gaps.append(f"{who}: composes unknown profile {composes}")
        elif composes is not None:
            composed = next(p for p in self.projections if p.get("id") == composes)
            self.records[f"dep:projection profile:{composes}"] = composed
            self.projection_dependencies(composed)
        self.payload_validation(
            who, profile, "composition", self.output_schema(who, profile)
        )
        for value in profile.get("required_provenance") or []:
            self.unresolvable.append(
                f"{who}: required_provenance {value} has no criterion in compiler 0.10.0"
            )

    def payload_validation(
        self, who: str, profile: dict[str, Any], kind: str, name: str | None
    ) -> None:
        """Source-class dispatch is declared exactly when the output schema realizes it."""
        declared = profile.get("payload_validation")
        doc = self.schemas["docs"].get(name) if name else None
        realizes = isinstance(doc, dict) and doc.get("schema") == SOURCE_CLASS_SCHEMA
        if declared is None:
            if realizes:
                self.gaps.append(
                    f"{who}: output schema {name} is a source-class registration, but the "
                    "profile declares no payload_validation"
                )
            return
        if declared != SOURCE_CLASS_DISPATCH:
            self.gaps.append(
                f"{who}: payload_validation {declared} is not a protocol compiler 0.10.0 "
                f"realizes ({SOURCE_CLASS_DISPATCH})"
            )
            return
        if doc is None:
            return  # the unresolved output schema is already a gap
        if not realizes:
            self.gaps.append(
                f"{who}: declares source-class dispatch, but its output schema {name} is "
                f"not a {SOURCE_CLASS_SCHEMA} registration"
            )
            return
        if doc.get("document_kind") != SOURCE_CLASS_KINDS[kind]:
            self.gaps.append(
                f"{who}: output schema {name} is a {doc.get('document_kind')}, not a "
                f"{SOURCE_CLASS_KINDS[kind]}"
            )
        target = profile
        if kind == "composition":
            composes = (profile.get("composes") or {}).get("projection_profile")
            found = [p for p in self.projections if p.get("id") == composes]
            if len(found) != 1:
                return  # already reported by the composition check
            target = found[0]
            if target.get("payload_validation") != SOURCE_CLASS_DISPATCH:
                self.gaps.append(
                    f"{who}: composes {composes}, which does not declare the same "
                    "payload_validation protocol"
                )
        shapes = [s for s in doc.get("source_shapes") or [] if isinstance(s, dict)]
        classes = list(target.get("sources") or {})
        if [s.get("source_class") for s in shapes] != classes:
            self.gaps.append(
                f"{who}: output schema {name} covers source classes "
                f"{[s.get('source_class') for s in shapes]}, not exactly {classes} in order"
            )
            return
        for shape in shapes:
            artifact = (self.classes.get(shape["source_class"]) or {}).get(
                "canonical_artifact"
            )
            owners = [
                e.get("id")
                for e in self.sources.values()
                if e.get("path") == f"semantics/{artifact}"
            ]
            if owners != [shape.get("source_ref")]:
                self.gaps.append(
                    f"{who}: output schema {name} binds source class "
                    f"{shape['source_class']} to {shape.get('source_ref')}, not the "
                    f"registered source {owners}"
                )

    def _source_class_schema(self, name: str, doc: dict[str, Any]) -> None:
        legacy = sorted(set(doc) & LEGACY_GRAMMAR_KEYS)
        if legacy:
            self.gaps.append(
                f"schema {name}: a source-class registration carries the legacy union "
                f"grammar keys {legacy}"
            )
        if doc.get("payload_validation") != SOURCE_CLASS_DISPATCH:
            self.gaps.append(
                f"schema {name}: payload_validation is not {SOURCE_CLASS_DISPATCH}"
            )
        if doc.get("document_kind") not in SOURCE_CLASS_KINDS.values():
            self.gaps.append(
                f"schema {name}: document_kind {doc.get('document_kind')} is not one of "
                f"{sorted(SOURCE_CLASS_KINDS.values())}"
            )
        governed = doc.get("governed_by")
        if not isinstance(governed, dict) or len(governed) != 1:
            self.gaps.append(
                f"schema {name}: governed_by must name exactly one profile"
            )
        if not _nonempty_str(doc.get("descriptor_dialect")):
            self.gaps.append(f"schema {name}: no descriptor_dialect")
        shapes = doc.get("source_shapes")
        if not isinstance(shapes, list) or not shapes:
            self.gaps.append(f"schema {name}: source_shapes is not a non-empty list")
            return
        seen: set[Any] = set()
        for index, shape in enumerate(shapes):
            if (
                not isinstance(shape, dict)
                or set(shape) != {"source_class", "source_ref", "descriptor"}
                or not _nonempty_str(shape.get("source_class"))
                or not _nonempty_str(shape.get("source_ref"))
                or not isinstance(shape.get("descriptor"), dict)
            ):
                self.gaps.append(f"schema {name}: source_shapes[{index}] is malformed")
                continue
            if shape["source_class"] in seen:
                self.gaps.append(
                    f"schema {name}: source class {shape['source_class']} appears twice"
                )
            seen.add(shape["source_class"])

    def schema(self, name: str) -> None:
        files = self.schemas["files"]
        if name not in files:
            self.gaps.append(
                f"schema {name}: not in generic_compiler_manifest artifact_schemas"
            )
        if not self.file_record(f"schema:{name}", f"semantics/{name}"):
            self.gaps.append(f"schema {name}: semantics/{name} does not exist")
            return
        doc = self.schemas["docs"].get(name)
        if doc is None:
            return
        if doc.get("schema") == SOURCE_CLASS_SCHEMA:
            self._source_class_schema(name, doc)
        elif doc.get("schema") != SCHEMA_DEFINITION:
            self.gaps.append(f"schema {name}: schema is not {SCHEMA_DEFINITION}")
        if not _nonempty_str(doc.get("artifact_id")):
            self.gaps.append(f"schema {name}: no artifact_id")
        const = schema_identity(doc)
        if const is None:
            self.gaps.append(
                f"schema {name}: no schema_id declared"
                if doc.get("schema") == SOURCE_CLASS_SCHEMA
                else f"schema {name}: no properties.schema.const declared"
            )
            return
        outputs = [
            p.get("id")
            for p in self.projections + self.compositions
            if (p.get("output") or {}).get("schema") == const
        ]
        if const in self.ir_ids and doc.get("schema") == SCHEMA_DEFINITION:
            self._ir_schema(name, doc, const, outputs)
            return
        if len(outputs) != 1:
            self.gaps.append(
                f"schema {name}: {const} is the output of {len(outputs)} profiles, "
                "not exactly one"
            )

    def _ir_schema(
        self, name: str, doc: dict[str, Any], const: str, outputs: list[Any]
    ) -> None:
        """An IR structural schema: its const is an ir_catalog IR id and no profile governs it.

        The precedent is ADR-027 (`l9.schema/implementation-ir@1`). It registers through
        `governed_by.contracts` alone. A const that is also a profile output is ambiguous,
        and a schema that names a governing profile is not an IR schema.
        """
        if outputs:
            self.gaps.append(
                f"schema {name}: {const} is an ir_catalog IR id and also the output of "
                f"{len(outputs)} profile(s); IR schema identity is ambiguous"
            )
        governed = doc.get("governed_by")
        governed = governed if isinstance(governed, dict) else {}
        profile_refs = sorted(
            k
            for k in ("projection_profile_ref", "composition_profile_ref")
            if k in governed
        )
        if profile_refs:
            self.gaps.append(
                f"schema {name}: IR schema for {const} names governing profile "
                f"field(s) {profile_refs}"
            )
        contracts = governed.get("contracts")
        if (
            not isinstance(contracts, list)
            or not contracts
            or not all(_nonempty_str(c) for c in contracts)
        ):
            self.gaps.append(
                f"schema {name}: IR schema for {const} declares no governed_by.contracts"
            )
            return
        defined = _ids(self.contracts)
        for ref in contracts:
            if defined.count(ref) != 1:
                self.gaps.append(
                    f"schema {name}: governed_by contract {ref} is not defined exactly once"
                )

    def run(self) -> dict[str, Any]:
        for ident in self.subject["invariants"]:
            self.invariant(ident)
        for term in self.subject["vocabulary_terms"]:
            self.term(term)
        for ident in self.subject["contracts"]:
            self.contract(ident)
        for ref in self.subject["canonical_sources"]:
            self.canonical_source(ref)
        for cls in self.subject["source_classes"]:
            self.source_class(cls)
        for ref in self.subject["projection_profiles"]:
            self.projection_profile(ref)
        for ref in self.subject["composition_profiles"]:
            self.composition_profile(ref)
        for name in self.subject["schemas"]:
            self.schema(name)
        if self.subject.get("compiler_artifacts"):
            # An ambiguous registry blocks every compiler artifact: no resolution by position.
            self.gaps += self.compilers["problems"]
            for ident in self.subject["compiler_artifacts"]:
                self.compiler_artifact(ident)
        return {
            "status": "pass" if not self.gaps else "fail",
            "gaps": self.gaps,
            "records": self.records,
            "unresolvable_declarations": self.unresolvable,
        }


def registration(tree: Tree, subject: dict[str, list[str]]) -> dict[str, Any]:
    return Registration(tree, subject).run()


# --------------------------------------------------------------------------- releases


def release_versions(tree: Tree) -> list[str]:
    names = [n for n in tree.listdir(RELEASES) if VERSION_DIR.match(n)]
    return sorted(names, key=version_key)


def successor(version: str) -> bool:
    """Whether *version* is above the cutover, where only its decision packet admits it."""
    try:
        return runtime.is_successor(version)
    except runtime.RuntimeInputError:
        return False  # not a release version: no release reads it either way


def successor_verdict(tree: Tree, version: str) -> runtime.Verdict:
    """The packet runtime's verdict for a successor release, read at *tree*'s revision.

    Every acceptance decision for a release above the cutover comes from here: its decision
    packet, the owner record bound to its digest, and the evidenced merge. No prose is read.
    """
    if not successor(version):
        raise InputError(f"{version} is at or below the cutover: not a packet release")
    # One main: the packet and the admitted predecessor are both read at *tree*'s revision,
    # never the packet here and the predecessor at whatever origin/main the checkout holds.
    verdict = runtime.evaluate_release(
        tree.repo,
        version,
        github=runtime.default_github(checkout=tree.repo),
        main_ref=tree.ref,
        ref=tree.ref,
    )
    if verdict.status == runtime.UNRESOLVED:
        # F07/F08: evidence that could not be read is never a candidate, never admitted.
        # Every entry point reports it as UNRESOLVED, with the typed failure and the reason.
        raise InputError(
            f"UNRESOLVED {version} ({verdict.failure}): " + "; ".join(verdict.reasons)
        )
    return verdict


def admitted_head(repo: Path, main: str, *, strict: bool = False) -> dict[str, Any]:
    """The newest evidence-ready admitted release on *main* and what waits above it.

    ``runtime.admitted_head`` for consumers: ``{release, commit, subject_commit,
    activation_pending}``. A release whose decision packet main carries while its admission
    evidence is pending delivery is listed in ``activation_pending``, never admitted and
    never passed over silently; any other unresolved release, or any with *strict*, raises
    ``InputError`` as ``successor_verdict`` does.
    """
    try:
        return runtime.admitted_head(
            repo,
            github=runtime.default_github(checkout=repo),
            main_ref=main,
            strict=strict,
        )
    except runtime.EvidenceUnavailable as exc:
        raise InputError(f"UNRESOLVED admitted head ({exc.failure}): {exc}") from exc
    except runtime.RuntimeInputError as exc:
        raise InputError(f"UNRESOLVED admitted head: {exc}") from exc


def release_decision(tree: Tree, version: str) -> str | None:
    """The record that decides *version*: its packet above the cutover, else its ADR.

    At or below the cutover this is the frozen ADR grammar (``legacy.status_grammar``).
    Above it, the decision packet the runtime admitted; prose never decides a successor.
    """
    if successor(version):
        verdict = successor_verdict(tree, version)
        return verdict.packet if verdict.status == runtime.ADMITTED else None
    return accepted_adr(tree, version)


def release_status(tree: Tree, version: str) -> str:
    data = tree.read(f"{RELEASES}/{version}/README.md")
    if data is None:
        return "MISSING"
    if successor(version):
        # Above the cutover the README's status line is documentation: ADMITTED only on the
        # runtime's verdict, and an unadmitted successor is a candidate.
        verdict = successor_verdict(tree, version)
        return "ADMITTED" if verdict.status == runtime.ADMITTED else "CANDIDATE"
    where = f"{tree.label()}:{RELEASES}/{version}/README.md"
    for line in data.decode("utf-8", "replace").splitlines():
        if STATUS_LINE.match(line):
            return classify_status_line(line, where)
    raise InputError(f"UNRESOLVED release status: {where} has no status line")


def _hash_lines(raw: bytes, version: str) -> tuple[dict[str, str], list[str]]:
    hashes: dict[str, str] = {}
    gaps: list[str] = []
    for number, line in enumerate(raw.decode("utf-8", "replace").splitlines(), 1):
        if not line.strip():
            continue
        parts = line.split()
        if len(parts) != 2 or not re.fullmatch(r"[0-9a-f]{64}", parts[0]):
            gaps.append(f"{version}: HASHES.sha256 line {number} is malformed")
            continue
        if parts[1] in hashes:
            gaps.append(f"{version}: HASHES.sha256 lists {parts[1]} twice")
        hashes[parts[1]] = parts[0]
    return hashes, gaps


def release_coverage(tree: Tree, version: str, files: list[str]) -> dict[str, Any]:
    """The release record covers each subject file at its current bytes."""
    gaps: list[str] = []
    manifest_raw = tree.read(f"{RELEASES}/{version}/MANIFEST.md")
    hashes_raw = tree.read(f"{RELEASES}/{version}/HASHES.sha256")
    if manifest_raw is None or hashes_raw is None:
        return {
            "status": "fail",
            "gaps": [f"{version}: MANIFEST.md or HASHES.sha256 missing"],
        }
    manifest = manifest_raw.decode("utf-8", "replace")
    raw_hashes, _ = _hash_lines(hashes_raw, version)
    hashes = {k.removeprefix("./"): v for k, v in raw_hashes.items()}
    for rel in files:
        if f"`{rel}`" not in manifest:
            gaps.append(f"{version}: MANIFEST.md does not list `{rel}`")
        data = tree.read(rel)
        if rel not in hashes:
            gaps.append(f"{version}: HASHES.sha256 has no entry for {rel}")
        elif data is None or sha_bytes(data) != hashes[rel]:
            gaps.append(f"{version}: {rel} bytes differ from the release hash")
    return {"status": "pass" if not gaps else "fail", "gaps": gaps}


def release_inventory(tree: Tree, version: str) -> dict[str, Any]:
    """SC-008 at any tree: the release record covers the complete canonical inventory.

    Every `semantics/*.yaml` is listed and counted, every ADR is counted, and every file of
    the expected inventory (semantics, ADRs, the ADR index, the release's own Markdown) is
    hashed at its bytes in this tree; no recorded entry is dangling or stale.
    """
    base = f"{RELEASES}/{version}"
    manifest_raw = tree.read(f"{base}/MANIFEST.md")
    hashes_raw = tree.read(f"{base}/HASHES.sha256")
    if manifest_raw is None or hashes_raw is None:
        return {
            "status": "fail",
            "gaps": [f"{version}: MANIFEST.md or HASHES.sha256 missing"],
        }
    manifest = manifest_raw.decode("utf-8", "replace")
    recorded, gaps = _hash_lines(hashes_raw, version)
    semantics = sorted(
        f"semantics/{n}" for n in tree.listdir("semantics") if n.endswith(".yaml")
    )
    listed = set(re.findall(r"`(semantics/[^`]+\.yaml)`", manifest))
    gaps += [f"{version}: MANIFEST.md omits {p}" for p in semantics if p not in listed]
    gaps += [
        f"{version}: MANIFEST.md lists {p}, which does not exist"
        for p in sorted(listed - set(semantics))
    ]
    count = re.search(r"contains \*\*(\d+)\*\* canonical semantic YAML files", manifest)
    if count is None or int(count.group(1)) != len(semantics):
        gaps.append(
            f"{version}: MANIFEST.md canonical file count is not {len(semantics)}"
        )
    adrs = [
        n
        for n in tree.listdir("docs/adr")
        if n.startswith("ADR-") and n.endswith(".md")
    ]
    adr_count = re.search(r"contains \*\*(\d+)\*\* accepted ADRs", manifest)
    if adr_count is None or int(adr_count.group(1)) != len(adrs):
        gaps.append(f"{version}: MANIFEST.md accepted ADR count is not {len(adrs)}")
    expected = {f"./{p}" for p in semantics}
    expected |= {f"./docs/adr/{n}" for n in adrs}
    expected.add("./docs/adr/README.md")
    expected |= {f"./{n}" for n in tree.listdir(base) if n.endswith(".md")}
    gaps += [
        f"{version}: HASHES.sha256 omits {e}" for e in sorted(expected - set(recorded))
    ]
    for entry, value in sorted(recorded.items()):
        rel = entry.removeprefix("./")
        target = rel if rel.startswith(("semantics/", "docs/")) else f"{base}/{rel}"
        data = tree.read(target)
        if data is None:
            gaps.append(
                f"{version}: HASHES.sha256 hashes {entry}, which does not exist"
            )
        elif sha_bytes(data) != value:
            gaps.append(f"{version}: {entry} bytes differ from the release hash")
    return {
        "status": "pass" if not gaps else "fail",
        "gaps": gaps,
        "semantic_files": len(semantics),
        "hashed_files": len(recorded),
    }


def _release_files(tree: Tree, version: str) -> dict[str, str | None]:
    base = f"{RELEASES}/{version}"
    files: dict[str, str | None] = {}
    for name in tree.listdir(base):
        data = tree.read(f"{base}/{name}")
        files[name] = None if data is None else sha_bytes(data)
    return files


EVIDENCE_ENVELOPE = re.compile(r"^v\d+\.\d+\.\d+\.json$")


def _evidence_sequence(head: Tree, main: Tree, entry: str) -> list[str]:
    """The evidence entry is exempt only as a directory of v<semver>.json envelopes.

    Envelopes on main are append-only, like releases: each survives at HEAD byte for
    byte. A new envelope may appear at HEAD (the runtime commits the captured envelope
    on the candidate before it reaches main).
    """
    ev = runtime.EVIDENCE_DIR
    gaps: list[str] = []
    for tree, where in ((main, "main"), (head, "HEAD")):
        if entry not in tree.listdir(RELEASES):
            continue
        if not tree.is_dir(ev):
            gaps.append(f"{ev} on {where} is not a directory")
            continue
        odd = [n for n in tree.listdir(ev) if not EVIDENCE_ENVELOPE.match(n)]
        odd += [
            n
            for n in tree.listdir(ev)
            if EVIDENCE_ENVELOPE.match(n) and tree.is_dir(f"{ev}/{n}")
        ]
        if odd:
            gaps.append(f"{ev} on {where} holds non-envelope entries {sorted(odd)}")
    if not main.is_dir(ev):
        return gaps
    for name in main.listdir(ev):
        if not EVIDENCE_ENVELOPE.match(name):
            continue
        on_main = main.read(f"{ev}/{name}")
        at_head = head.read(f"{ev}/{name}")
        if at_head is None:
            gaps.append(f"admission evidence {name} exists on main but not at HEAD")
        elif on_main is not None and sha_bytes(at_head) != sha_bytes(on_main):
            gaps.append(
                f"admission evidence {name} is immutable on main but differs at HEAD"
            )
    return gaps


def release_sequence(head: Tree, main: Tree) -> dict[str, Any]:
    """Release history is append-only and a new release is the next one in sequence.

    Every release directory on main survives at HEAD, an admitted one byte for byte; only
    the highest unadmitted candidate on main may still change (it is folded into, with the
    owner). At most one new directory exists at HEAD, numbered above every release on main.
    """
    gaps: list[str] = []
    on_main = release_versions(main)
    at_head = release_versions(head)
    open_candidate = (
        on_main[-1]
        if on_main and release_status(main, on_main[-1]) != "ADMITTED"
        else None
    )
    for version in on_main:
        if version not in at_head:
            gaps.append(f"release {version} exists on main but not at HEAD")
            continue
        if version == open_candidate:
            continue
        if _release_files(main, version) != _release_files(head, version):
            gaps.append(f"release {version} is immutable on main but differs at HEAD")
    # The admission runtime keeps captured evidence beside the releases
    # (runtime.EVIDENCE_DIR); that one directory is not a release entry.
    evidence_entry = runtime.EVIDENCE_DIR.rsplit("/", 1)[-1]
    for tree, where in ((main, "main"), (head, "HEAD")):
        odd = [
            n
            for n in tree.listdir(RELEASES)
            if not VERSION_DIR.match(n) and n != evidence_entry
        ]
        if odd:
            gaps.append(f"{RELEASES} on {where} holds non-version entries {odd}")
    gaps.extend(_evidence_sequence(head, main, evidence_entry))
    new = [v for v in at_head if v not in on_main]
    if len(new) > 1:
        gaps.append(
            f"HEAD cuts {len(new)} new releases {new}; cut exactly one successor"
        )
    if on_main and new and version_key(new[0]) <= version_key(on_main[-1]):
        gaps.append(f"new release {new[0]} does not follow {on_main[-1]}")
    return {
        "status": "pass" if not gaps else "fail",
        "gaps": gaps,
        "new_releases": new,
        "open_candidate_on_main": open_candidate,
    }


def admission_commit(repo: Path, main: str, version: str) -> str | None:
    """The oldest commit on main's mainline whose release README is ADMITTED.

    Mainline is the first-parent history: what `main` itself recorded, one commit per
    landing. A pull request's own commits were never on `main`; its admission takes
    effect at the commit that lands it, whether that is a squash or a merge commit.

    Above the cutover it is the merge commit of the admission pull request the runtime
    verified, never a README status flip.
    """
    if successor(version):
        verdict = successor_verdict(Tree(repo, main), version)
        return verdict.merge_commit if verdict.status == runtime.ADMITTED else None
    log = git_out(
        repo,
        "log",
        "--first-parent",
        "--format=%H",
        "--reverse",
        main,
        "--",
        f"{RELEASES}/{version}/README.md",
    )
    for commit in log.split():
        if release_status(Tree(repo, commit), version) == "ADMITTED":
            return commit
    return None


def _drift(admitted: dict[str, Any], other: dict[str, Any]) -> list[str]:
    return sorted(k for k, v in admitted.items() if digest(other.get(k)) != digest(v))


def admission(
    repo: Path,
    main_ref: str,
    subject: dict[str, list[str]],
    head_records: dict[str, Any],
) -> dict[str, Any]:
    """Highest admitted release on main that covered the subject, and currentness.

    An admitted status line and an accepted ADR only nominate a release. Admission is
    established by `verify_admission_evidence.release_admission` (history and decision
    binding) and `verify_admission_evidence.decision_scope` (the ADR names what that
    release introduced), then the subject's records must be unchanged since.
    """
    import verify_admission_evidence as evidence  # local: it imports this module

    main = Tree(repo, main_ref)
    main_reg = registration(main, subject)
    tried: list[dict[str, Any]] = []
    for version in reversed(release_versions(main)):
        status = release_status(main, version)
        adr = release_decision(main, version)
        entry: dict[str, Any] = {
            "release": version,
            "release_status": status,
            "adr": adr,
        }
        tried.append(entry)
        if status != "ADMITTED" or adr is None:
            continue
        proof = evidence.release_admission(repo, main, version)
        entry["admission_commit"] = proof.get("admission_commit")
        entry["evidence"] = proof
        if proof["status"] != "pass":
            entry["reason"] = "; ".join(proof["gaps"])
            continue
        commit = proof["admission_commit"]
        at_release = Tree(repo, commit)
        reg = registration(at_release, subject)
        if reg["status"] != "pass":
            entry["registered_at_admission"] = False
            entry["reason"] = "subject not registered at the admission commit"
            continue
        untouched = evidence.subject_untouched(repo, proof, subject)
        if untouched:
            entry["reason"] = "; ".join(untouched)
            continue
        # The release record hashes the approved tree. When a successor candidate landed
        # first, the admission commit's semantics/ carries it too, so coverage is judged on
        # the subject tree (semantics/ of the subject commit, the rest at admission).
        subject_commit = proof.get("subject_commit")
        covered = (
            evidence._SubjectTree(repo, commit, subject_commit)
            if subject_commit and subject_commit != commit
            else at_release
        )
        coverage = release_coverage(covered, version, subject_files(covered, subject))
        entry["release_coverage"] = coverage
        if coverage["status"] != "pass":
            entry["reason"] = "the admitted release did not cover the subject"
            continue
        scope = evidence.decision_scope(
            repo, main, version, proof, subject, reg["records"]
        )
        entry["decision_scope"] = scope
        if scope["status"] != "pass":
            entry["reason"] = "; ".join(scope["gaps"])
            continue
        entry["subject_digest"] = digest(reg["records"])
        entry["changed_on_main_since_admission"] = _drift(
            reg["records"], main_reg["records"]
        )
        entry["changed_at_head_since_admission"] = _drift(reg["records"], head_records)
        current = (
            main_reg["status"] == "pass"
            and not entry["changed_on_main_since_admission"]
            and not entry["changed_at_head_since_admission"]
        )
        entry["current"] = current
        return {"status": "pass" if current else "fail", **entry, "tried": tried}
    return {
        "status": "fail",
        "reason": "no admitted release on main covers the subject",
        "tried": tried,
    }


# --------------------------------------------------------------------------- downstream


def _compiler(compiler_src: Path, args: list[str]) -> subprocess.CompletedProcess[str]:
    env = dict(os.environ, PYTHONPATH=str(compiler_src / "src"))
    return subprocess.run(
        [sys.executable, "-m", "l9_semantic_compiler", *args],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def _mapping(stdout: str, what: str) -> dict[str, Any]:
    try:
        doc = yaml.safe_load(stdout)
    except yaml.YAMLError as exc:
        raise InputError(f"compiler {what} output is not YAML: {exc}") from exc
    if not isinstance(doc, dict):
        raise InputError(f"compiler {what} output is not a mapping")
    return doc


def _artifacts(doc: dict[str, Any], what: str) -> list[dict[str, Any]]:
    arts = doc.get("artifacts")
    if not isinstance(arts, list) or not all(isinstance(a, dict) for a in arts):
        raise InputError(f"compiler {what} output has no artifacts list")
    out = []
    for a in arts:
        unresolved = a.get("unresolved_criteria")
        if unresolved is not None and not isinstance(unresolved, list):
            raise InputError(f"compiler {what} unresolved_criteria is not a list")
        out.append(
            {
                "ref": a.get("ref"),
                "result": a.get("result"),
                "path": a.get("path"),
                "digest": a.get("digest"),
                "content_digest": a.get("content_digest"),
                "receipt_path": a.get("receipt_path"),
                "receipt_digest": a.get("receipt_digest"),
                # Absent is not empty: a PASS must state its empty unresolved list.
                "unresolved": unresolved,
            }
        )
    return out


def _artifact_passes(art: dict[str, Any]) -> bool:
    return art["result"] == "pass" and art["unresolved"] == []


def _request_path(output_root: Path, ref: str, kind: str) -> Path:
    path = (
        output_root
        / "requests"
        / (re.sub(r"[^A-Za-z0-9_.-]", "_", ref) + f".{kind}.yaml")
    )
    path.parent.mkdir(parents=True, exist_ok=True)
    return path


def compiler_identity(compiler_src: Path, expected: str | None) -> dict[str, Any]:
    """The exact producer revision; a dirty or unidentifiable checkout is not exact."""
    if not (compiler_src / "src" / "l9_semantic_compiler").is_dir():
        raise InputError(
            f"{compiler_src} is not an l9-semantic-compiler-engine checkout"
        )
    top = run_git(compiler_src, "rev-parse", "--show-toplevel")
    if (
        top.returncode != 0
        or Path(top.stdout.strip()).resolve() != compiler_src.resolve()
    ):
        raise InputError(
            f"{compiler_src} is not a git checkout; its revision is unknown"
        )
    revision = git_out(compiler_src, "rev-parse", "HEAD")
    # Untracked files count: an untracked module under src/ would shadow an import.
    dirty = bool(
        git_out(compiler_src, "status", "--porcelain", "--untracked-files=all")
    )
    gaps = []
    if dirty:
        gaps.append(
            "compiler checkout has tracked or untracked changes; it is not an exact revision"
        )
    if expected is not None and resolve_commit(compiler_src, expected) != revision:
        gaps.append(f"compiler HEAD {revision[:12]} is not the required {expected}")
    return {"revision": revision, "dirty": dirty, "gaps": gaps}


def _produce(
    repo: Path,
    compiler_src: Path,
    output_root: Path,
    subject: dict[str, list[str]],
    revision: str,
) -> dict[str, Any]:
    """One producer run: coordinates, project, compose. Returns stdout facts per profile."""
    authority = {"repository": REPOSITORY, "root": str(repo), "revision": revision}
    output_root.mkdir(parents=True, exist_ok=True)
    results: dict[str, Any] = {"projections": {}, "compositions": {}}
    produced: dict[str, list[dict[str, Any]]] = {}
    failed = False
    for ref in subject["projection_profiles"]:
        coords = _compiler(
            compiler_src,
            ["projection-coordinates", "--authority-root", str(repo), "--revision", revision,
             "--repository", REPOSITORY, "--profile", ref],
        )  # fmt: skip
        if coords.returncode != 0:
            results["projections"][ref] = {
                "result": "coordinates_failed",
                "stderr": coords.stderr[-400:],
            }
            failed = True
            continue
        pins = _mapping(coords.stdout, "projection-coordinates")
        if not isinstance(pins.get("projection_profile"), dict) or not isinstance(
            pins.get("sources"), list
        ):
            raise InputError(
                "projection-coordinates output lacks projection_profile or sources"
            )
        request = {
            "schema": "l9.semantic-projection-request/v1",
            "authority": authority,
            "projection_profile": pins["projection_profile"],
            "sources": pins["sources"],
            "output_root": str(output_root),
        }
        path = _request_path(output_root, ref, "project")
        path.write_text(yaml.safe_dump(request), encoding="utf-8")
        done = _compiler(compiler_src, ["project", str(path)])
        doc = _mapping(done.stdout, "project")
        arts = _artifacts(doc, "project")
        expected = sorted(
            f"{ref}#{s.get('ref')}" for s in pins["sources"] if isinstance(s, dict)
        )
        covered = sorted(a["ref"] for a in arts) == expected
        ok = (
            done.returncode == 0
            and doc.get("result") == "pass"
            and covered
            and all(_artifact_passes(a) for a in arts)
        )
        failed |= not ok
        produced[ref] = arts
        results["projections"][ref] = {
            "exit": done.returncode,
            "result": doc.get("result"),
            "covers_pinned_sources": covered,
            "pins": pins,
            "artifacts": arts,
        }
    compositions = (
        Tree(repo).yaml("semantics/composition_profiles.yaml").get("profiles") or []
    )
    for ref in subject["composition_profiles"]:
        record = next(
            (p for p in compositions if isinstance(p, dict) and p.get("id") == ref),
            None,
        )
        composes = ((record or {}).get("composes") or {}).get("projection_profile")
        components = [a["path"] for a in produced.get(composes or "", []) if a["path"]]
        if record is None or not components:
            results["compositions"][ref] = {
                "result": "not_composable",
                "reason": f"its projection profile {composes} was not projected in this run",
            }
            failed = True
            continue
        request = {
            "schema": "l9.semantic-composition-request/v1",
            "authority": authority,
            "composition_profile": {"ref": ref, "digest": digest(record)},
            "components": sorted(components),
            "output_root": str(output_root),
        }
        path = _request_path(output_root, ref, "compose")
        path.write_text(yaml.safe_dump(request), encoding="utf-8")
        done = _compiler(compiler_src, ["compose", str(path)])
        doc = _mapping(done.stdout, "compose")
        arts = _artifacts(doc, "compose")
        ok = (
            done.returncode == 0
            and doc.get("result") == "pass"
            and len(arts) == 1
            and _artifact_passes(arts[0])
        )
        failed |= not ok
        results["compositions"][ref] = {
            "exit": done.returncode,
            "result": doc.get("result"),
            "composes": composes,
            "artifacts": arts,
        }
    results["status"] = "fail" if failed else "pass"
    return results


def downstream(
    repo: Path,
    compiler_src: Path,
    output_root: Path,
    subject: dict[str, list[str]],
    compiler_revision: str | None = None,
) -> dict[str, Any]:
    """Run the real compiler twice at the checkout's HEAD and verify what it emitted.

    PASS needs: an exact clean compiler revision; every artifact `result: pass` with an
    explicitly empty `unresolved_criteria`; exact coverage of the profile's registered
    sources; every artifact and receipt verified from its bytes; both runs byte-identical;
    and every negative control rejected by the verifier.
    """
    import verify_admission_evidence as evidence  # local: it imports this module

    if not subject["projection_profiles"] and not subject["composition_profiles"]:
        return {
            "status": "not_applicable",
            "reason": "the subject names no profile to compile",
        }
    compiler = compiler_identity(compiler_src, compiler_revision)
    if git_out(repo, "status", "--porcelain", "--untracked-files=no"):
        return {
            "status": "fail",
            "reason": "checkout has tracked changes; compile a clean revision",
            "compiler": compiler,
        }
    revision = git_out(repo, "rev-parse", "HEAD")
    for run in ("run-1", "run-2"):
        if (output_root / run).exists():
            shutil.rmtree(output_root / run)
    first = _produce(repo, compiler_src, output_root / "run-1", subject, revision)
    second = _produce(repo, compiler_src, output_root / "run-2", subject, revision)
    verification = evidence.verify_outputs(
        Tree(repo), revision, compiler_src, subject, first
    )
    replay = evidence.compare_runs(output_root / "run-1", output_root / "run-2")
    failed = (
        bool(compiler["gaps"])
        or first["status"] != "pass"
        or second["status"] != "pass"
        or verification["status"] != "pass"
        or replay["status"] != "pass"
    )
    return {
        "status": "fail" if failed else "pass",
        "revision": revision,
        "compiler": compiler,
        "projections": first["projections"],
        "compositions": first["compositions"],
        "second_run_status": second["status"],
        "verification": verification,
        "deterministic_replay": replay,
    }


# --------------------------------------------------------------------------- qualification


def run_validator(repo: Path) -> dict[str, Any]:
    script = repo / "scripts" / "validate-semantics.py"
    if not script.is_file():
        raise InputError("scripts/validate-semantics.py is missing from the checkout")
    done = subprocess.run(
        [sys.executable, str(script)],
        cwd=repo,
        capture_output=True,
        text=True,
        check=False,
    )
    fails = [ln for ln in done.stdout.splitlines() if ln.startswith("FAIL")]
    return {
        "status": "pass" if done.returncode == 0 else "fail",
        "exit": done.returncode,
        "fail_lines": fails[:20],
    }


def run_make_gates(repo: Path) -> dict[str, Any]:
    """Targeted local validation: `make check` (MAKE_GATES); the validator runs once, apart.

    `make test`, the full suite, is never run here: it is a separate obligation, proven by
    CI evidence bound to the candidate only when that run executed it (ci_verification).
    """
    if shutil.which("make") is None:
        raise InputError("make is not installed; the repository gates cannot run")
    if not (repo / "Makefile").is_file():
        raise InputError("the checkout has no Makefile; its gates cannot run")
    results: dict[str, Any] = {}
    for target in MAKE_GATES:
        done = subprocess.run(
            ["make", "--no-print-directory", target],
            cwd=repo,
            capture_output=True,
            text=True,
            check=False,
        )
        results[target] = {
            "exit": done.returncode,
            "tail": (done.stdout + done.stderr).strip().splitlines()[-5:],
        }
    status = "pass" if all(r["exit"] == 0 for r in results.values()) else "fail"
    return {"status": status, **results}


def load_ci_evidence(path: Path) -> dict[str, Any]:
    """Read a CI evidence file: GitHub's own records of one workflow run attempt.

    The envelope (CI_EVIDENCE_SCHEMA) only groups GitHub REST bodies as GitHub returns them:
      run                  GET /repos/{o}/{r}/actions/runs/{id}/attempts/{attempt}
      jobs                 GET /repos/{o}/{r}/actions/runs/{id}/attempts/{attempt}/jobs
      job_log              {"job_id": id, "text": GET /repos/{o}/{r}/actions/jobs/{id}/logs};
                           absent when GitHub no longer serves the log (expired)
      workflow_definition  {"repository": "owner/name", "ref": <workflow commit sha>,
                            "content": GET /repos/{o}/{r}/contents/{path}?ref=<that sha>}
      workflow_ancestry    GET /repos/{workflow repo}/compare/{workflow sha}...main
                           (only for a workflow outside this repository)
      tested_revision      GET /repos/{o}/{r}/git/commits/{revision the run tested}
                           (only for a pull_request or merge_group run)
      admission_run        the same records of this repository's admission run (ADMISSION_RUN),
                           with its report artifact; only when Core's log says `make validate`
                           was left to the nightly
    `recorded` labels data captured earlier rather than fetched for this evaluation.
    An unreadable or non-envelope file is UNRESOLVED (InputError). A readable file whose
    records are incomplete is judged by ci_verification, where it stays unresolved.
    """
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise InputError(f"CI evidence {path} is unreadable: {exc}") from exc
    if not isinstance(doc, dict) or doc.get("schema") != CI_EVIDENCE_SCHEMA:
        raise InputError(f"CI evidence {path} is not a {CI_EVIDENCE_SCHEMA} object")
    return doc


def _ci_field(doc: Any, *keys: str) -> Any:
    for key in keys:
        if not isinstance(doc, dict):
            return None
        doc = doc.get(key)
    return doc


def _log_lines(text: str) -> list[str]:
    """The text of each GitHub job-log line, without its timestamp."""
    out = []
    for raw in text.splitlines():
        match = LOG_LINE.match(raw)
        out.append((match.group("text") if match else raw).rstrip())
    return out


def _log_entries(lines: list[str], name: str) -> list[str]:
    """The value of every `  NAME: value` environment line the runner echoed, in order."""
    prefix = f"{name}: "
    return [
        ln.strip()[len(prefix) :].strip()
        for ln in lines
        if ln.strip().startswith(prefix)
    ]


def _log_values(lines: list[str], name: str) -> set[str]:
    """The distinct values of `  NAME: value` lines."""
    return set(_log_entries(lines, name))


def _core_scope(
    lines: list[str], event: str
) -> tuple[dict[str, Any] | None, list[str]]:
    """The scope Core's verification step reports it ran, and why it is narrower if it is.

    `test_phase: nightly` marks a run whose test phase Core left to its nightly, and
    `validate_phase: nightly` one whose `make validate` it left there, unstarted or stopped
    at Core's ceiling."""
    passes = [m for m in (CORE_PASS.match(ln.strip()) for ln in lines) if m]
    if len(passes) != 1:
        return None, [f"{len(passes)} Core verification PASS lines in the job log"]
    found = passes[0]
    phases = [p.strip() for p in found.group("phases").split("+") if p.strip()]
    notes, stopped = found.group("notes"), []
    for phase in CI_NIGHTLY_PHASES:
        notes, count = re.subn(CORE_STOPPED.format(phase), "", notes)
        if count:
            stopped.append(phase)
    if notes:
        return None, [
            f"the Core PASS line holds a note that is not understood: {notes}"
        ]
    phases = [p for p in phases if p not in stopped]
    scope = {
        "mode": found.group("mode"),
        "contract": found.group("contract"),
        "phases": phases,
    }
    narrower = []
    if scope["mode"] != "required":
        narrower.append(f"verification mode is {scope['mode']}, not required")
    unexplained = []
    for phase in (p for p in CI_REQUIRED_PHASES if p not in phases):
        stated = CI_NIGHTLY_PHASES.get(phase)
        found_in = [stated.match(ln.strip()) for ln in lines] if stated else []
        if phase in stopped or {m["event"] for m in found_in if m} == {event}:
            scope[f"{phase}_phase"] = "nightly"
        else:
            unexplained.append(phase)
    if unexplained:
        narrower.append("phases not run: " + ", ".join(unexplained))
    for ln in lines:
        text = ln.strip()
        if (
            text.startswith("pr-test-scope:")
            and "full test phase" not in text
            and not CORE_SCOPE_BASE_RECORD.match(text)
        ):
            narrower.append(f"the test phase was scoped ({text})")
        if text.startswith("phase test skipped"):
            narrower.append(f"the test phase was skipped ({text})")
    return scope, narrower


def _test_deferred(binding: dict[str, Any] | None) -> bool:
    """Whether the bound run left its test phase to Core's nightly."""
    return _ci_field(binding, "test_scope", "test_phase") == "nightly"


def _validate_deferred(binding: dict[str, Any] | None) -> bool:
    """Whether the bound run left `make validate` to Core's nightly."""
    return _ci_field(binding, "test_scope", "validate_phase") == "nightly"


def _attested_target(binding: dict[str, Any] | None) -> str:
    """The make target whose recipe a satisfied Core run attests."""
    if _validate_deferred(binding):
        return "check"
    return "validate" if _test_deferred(binding) else CI_SUITE_TARGET


def ci_verification(
    repo: Path,
    evidence: dict[str, Any] | None,
    requirement: dict[str, Any] | None = None,
    main_revision: str | None = None,
) -> dict[str, Any]:
    """The full-suite obligation: CI evidence bound to the exact candidate.

    Observational only: it reads the supplied records and local git, and runs no test.
    Satisfied only when one completed run attempt binds all four coordinates:
      subject      run.head_sha is HEAD and head_commit.tree_id is HEAD's tree; a push run
                   tested HEAD; a pull_request or merge_group run tested a merge whose parents
                   are exactly [current main, HEAD] and whose tree is git's merge of the two;
      workflow     run.path and the definition's repository and path are the required ones,
                   at a 40-hex workflow commit (the run's own CORE_SHA for a Core workflow)
                   that is on the workflow repository's main, or HEAD for a workflow in this
                   repository; a named blob must match, and an in-repository blob is HEAD's;
      scope        exactly one required job, completed, whose required step ran and, for
                   Core's step, whose log reports PASS in required mode for setup, validate,
                   check and test with no scoped or skipped test phase, or without test or
                   validate when that log says Core left it to the nightly for the run's
                   event;
      coordinates  every job and the log carry the run's id, attempt and head SHA.
    Outcomes: satisfied; not_satisfied (another or superseded revision, a stale base,
    another workflow, a workflow commit off main, a narrower scope); failed (the run, job or
    step failed); unresolved (missing, incomplete, expired log, running, cancelled, partial).
    Pre-merge readiness needs only the candidate's own run: no post-merge run is asked for.
    """
    req = dict(CI_DEFAULT_REQUIREMENT)
    req.update({k: v for k, v in (requirement or {}).items() if v is not None})
    head = git_out(repo, "rev-parse", "HEAD")
    tree = git_out(repo, "rev-parse", "HEAD^{tree}")
    result: dict[str, Any] = {
        "obligation": f"make {CI_SUITE_TARGET} (full suite) in CI",
        "requirement": req,
        "subject": {"commit": head, "tree": tree, "main_revision": main_revision},
        "recorded": bool(_ci_field(evidence, "recorded")),
        "binding": None,
        "reasons": [],
    }

    def outcome(status: str, *reasons: str) -> dict[str, Any]:
        result["status"] = status
        result["reasons"].extend(reasons)
        result["receipt"] = _ci_receipt(result)
        return result

    if evidence is None:
        return outcome("unresolved", "no CI evidence was supplied (--ci-evidence)")
    run = evidence.get("run")
    jobs_doc = evidence.get("jobs")
    definition = evidence.get("workflow_definition")
    content = _ci_field(definition, "content")
    missing = [
        name
        for name, value in (
            ("run.id", _ci_field(run, "id")),
            ("run.run_attempt", _ci_field(run, "run_attempt")),
            ("run.head_sha", _ci_field(run, "head_sha")),
            ("run.event", _ci_field(run, "event")),
            ("run.path", _ci_field(run, "path")),
            ("run.status", _ci_field(run, "status")),
            ("run.repository.full_name", _ci_field(run, "repository", "full_name")),
            ("run.head_commit.tree_id", _ci_field(run, "head_commit", "tree_id")),
            ("jobs.jobs", _ci_field(jobs_doc, "jobs")),
            ("jobs.total_count", _ci_field(jobs_doc, "total_count")),
            ("workflow_definition.repository", _ci_field(definition, "repository")),
            ("workflow_definition.ref", _ci_field(definition, "ref")),
            ("workflow_definition.content.path", _ci_field(content, "path")),
            ("workflow_definition.content.sha", _ci_field(content, "sha")),
        )
        if value is None
    ]
    if missing:
        return outcome(
            "unresolved", "the CI evidence is incomplete: " + ", ".join(missing)
        )
    run_id, attempt = run["id"], run["run_attempt"]
    jobs = jobs_doc["jobs"]
    if (
        isinstance(run_id, bool)
        or not isinstance(run_id, int)
        or isinstance(attempt, bool)
        or not isinstance(attempt, int)
        or attempt < 1
        or not isinstance(run["head_sha"], str)
        or not SHA1.match(run["head_sha"])
        or not isinstance(definition["ref"], str)
        or not SHA1.match(definition["ref"])
        or not isinstance(jobs, list)
        or not all(isinstance(job, dict) for job in jobs)
        or _ci_field(content, "type") not in (None, "file")
    ):
        return outcome("unresolved", "the CI evidence is malformed")
    binding: dict[str, Any] = {
        "run_id": run_id,
        "run_attempt": attempt,
        "head_sha": run["head_sha"],
        "tree": run["head_commit"]["tree_id"],
        "event": run["event"],
        "workflow_repository": definition["repository"],
        "workflow_path": content["path"],
        "workflow_sha": definition["ref"],
        "workflow_blob": content["sha"],
    }
    result["binding"] = binding
    if jobs_doc["total_count"] != len(jobs):
        return outcome(
            "unresolved",
            f"the jobs record lists {len(jobs)} of {jobs_doc['total_count']} jobs; "
            "the attempt's scope is incomplete",
        )
    incoherent = [
        str(job.get("name"))
        for job in jobs
        if job.get("run_id") != run_id
        or job.get("run_attempt") != attempt
        or job.get("head_sha") != run["head_sha"]
    ]
    if incoherent:
        return outcome(
            "unresolved",
            "jobs not bound to run "
            f"{run_id} attempt {attempt} at {run['head_sha']}: "
            + ", ".join(incoherent),
        )
    if run["repository"]["full_name"] != REPOSITORY:
        return outcome(
            "not_satisfied",
            f"the run is in {run['repository']['full_name']}, not {REPOSITORY}",
        )
    if run["head_sha"] != head:
        return outcome(
            "not_satisfied",
            f"the run is for {run['head_sha']}, not the candidate {head}: "
            "a superseded or unrelated revision",
        )
    if run["head_commit"]["tree_id"] != tree:
        return outcome(
            "not_satisfied",
            f"the run's tree {run['head_commit']['tree_id']} is not the candidate tree {tree}",
        )
    in_repo = req["workflow_repository"] == REPOSITORY
    wrong = [
        f"{what} {got!r}, required {want!r}"
        for what, got, want in (
            ("run.path", run["path"], req["workflow_path"]),
            ("definition path", content["path"], req["workflow_path"]),
            (
                "definition repository",
                definition["repository"],
                req["workflow_repository"],
            ),
        )
        if got != want
    ]
    if req.get("workflow_blob") and content["sha"] != req["workflow_blob"]:
        wrong.append(
            f"definition blob {content['sha']!r}, required {req['workflow_blob']!r}"
        )
    if not wrong and in_repo:
        # A workflow in this repository is the candidate's own bytes.
        if definition["ref"] != head:
            wrong.append(
                f"definition ref {definition['ref']!r} is not the candidate {head}"
            )
        local = run_git(repo, "rev-parse", f"HEAD:{req['workflow_path']}")
        local_blob = local.stdout.strip() if local.returncode == 0 else None
        if local_blob != content["sha"]:
            wrong.append(
                f"candidate blob of {req['workflow_path']} {local_blob!r}, "
                f"definition blob {content['sha']!r}"
            )
    if wrong:
        return outcome(
            "not_satisfied", "the run is from a different workflow: " + "; ".join(wrong)
        )
    if not in_repo:
        ancestry = evidence.get("workflow_ancestry")
        base = _ci_field(ancestry, "base_commit", "sha")
        state = _ci_field(ancestry, "status")
        if base is None or state is None:
            return outcome(
                "unresolved",
                f"no record that workflow commit {definition['ref']} is on "
                f"{req['workflow_repository']} main (workflow_ancestry)",
            )
        if base != definition["ref"]:
            return outcome(
                "unresolved",
                f"the workflow_ancestry record compares {base}, not {definition['ref']}",
            )
        if state not in ("ahead", "identical"):
            return outcome(
                "not_satisfied",
                f"workflow commit {definition['ref']} is not on "
                f"{req['workflow_repository']} main (compare status {state})",
            )
    if run["status"] != "completed":
        return outcome("unresolved", f"run {run_id} is {run['status']}, not completed")
    named = [job for job in jobs if job.get("name") == req["job"]]
    if len(named) != 1:
        return outcome(
            "unresolved",
            f"{len(named)} jobs named {req['job']!r} in run {run_id} attempt {attempt}; "
            "the required test scope is not covered exactly once",
        )
    job = named[0]
    binding["job_id"] = job.get("id")
    if job.get("status") != "completed":
        return outcome("unresolved", f"job {req['job']!r} is {job.get('status')}")
    steps = [
        s
        for s in job.get("steps") or []
        if isinstance(s, dict) and s.get("name") == req["step"]
    ]
    if len(steps) != 1:
        return outcome(
            "unresolved",
            f"{len(steps)} steps named {req['step']!r} in job {req['job']!r}; "
            "the required test scope is not covered exactly once",
        )
    step = steps[0]
    conclusions = {
        "run": run.get("conclusion"),
        "job": job.get("conclusion"),
        "step": step.get("conclusion"),
    }
    binding["conclusions"] = conclusions
    failed = [k for k, v in conclusions.items() if v in CI_FAILED]
    if failed:
        return outcome(
            "failed", "; ".join(f"{k} concluded {conclusions[k]}" for k in failed)
        )
    if conclusions["step"] == "skipped":
        return outcome(
            "unresolved",
            f"step {req['step']!r} was skipped: the suite did not run (partial scope)",
        )
    if step.get("status") != "completed":
        return outcome("unresolved", f"step {req['step']!r} is {step.get('status')}")
    pending = [k for k, v in conclusions.items() if v != "success"]
    if pending:
        return outcome(
            "unresolved", "; ".join(f"{k} concluded {conclusions[k]}" for k in pending)
        )
    log = evidence.get("job_log")
    text = _ci_field(log, "text")
    if not isinstance(text, str) or not text.strip():
        return outcome(
            "unresolved",
            f"the log of job {job.get('id')} is not in the evidence (expired or unavailable); "
            "its coordinates and scope cannot be read",
        )
    if _ci_field(log, "job_id") != job.get("id"):
        return outcome(
            "unresolved",
            f"the log is for job {_ci_field(log, 'job_id')}, not job {job.get('id')}",
        )
    binding["log_sha256"] = "sha256:" + hashlib.sha256(text.encode("utf-8")).hexdigest()
    lines = _log_lines(text)
    if not in_repo:
        core = _log_values(lines, "CORE_SHA")
        if core != {definition["ref"]}:
            return outcome(
                "unresolved" if not core else "not_satisfied",
                f"the job log names workflow commit(s) {sorted(core)}, "
                f"the definition names {definition['ref']}",
            )
    revision_lines = _log_entries(lines, "REVISION")
    revisions = set(revision_lines)
    if len(revisions) > 1:
        return outcome(
            "unresolved", f"the job log names {len(revisions)} tested revisions"
        )
    if run["event"] in CI_MERGE_EVENTS:
        tested = evidence.get("tested_revision")
        tested_sha = _ci_field(tested, "sha")
        parents = [_ci_field(p, "sha") for p in _ci_field(tested, "parents") or []]
        tested_tree = _ci_field(tested, "tree", "sha")
        if tested_sha is None or tested_tree is None or not parents:
            return outcome(
                "unresolved",
                f"a {run['event']} run tests a merge; its commit record (tested_revision) "
                "is incomplete",
            )
        # The merge record is the run's own claim only through the log. Core echoes
        # REVISION once per env block, so every echo must name the recorded merge, and
        # there must be at least one. None, or any other commit, leaves what was tested
        # unknown.
        if not revision_lines or set(revision_lines) != {tested_sha}:
            return outcome(
                "unresolved",
                f"a {run['event']} run's log must name REVISION {tested_sha} (the merge "
                f"record) in every REVISION line, and at least one; it names "
                f"{revision_lines}",
            )
        if main_revision is None:
            return outcome("unresolved", "the current main revision is unknown")
        if parents != [main_revision, head]:
            return outcome(
                "not_satisfied",
                f"the run tested {tested_sha} with parents {parents}, not "
                f"[current main {main_revision}, candidate {head}]: a stale or unrelated base",
            )
        merged = run_git(repo, "merge-tree", "--write-tree", main_revision, head)
        merged_tree = (
            merged.stdout.split("\n", 1)[0].strip() if merged.returncode == 0 else None
        )
        if merged_tree != tested_tree:
            return outcome(
                "not_satisfied" if merged_tree else "unresolved",
                f"the tested tree {tested_tree} is not the merge of main and the candidate "
                f"({merged_tree})",
            )
        binding["tested_revision"] = tested_sha
        binding["tested_tree"] = tested_tree
        binding["base_revision"] = main_revision
    else:
        if revisions and revisions != {head}:
            return outcome(
                "not_satisfied",
                f"the {run['event']} run tested {sorted(revisions)}, not the candidate {head}",
            )
        binding["tested_revision"] = head
        binding["tested_tree"] = tree
    if req.get("log_scope") == "core-repository-verification":
        scope, narrower = _core_scope(lines, run["event"])
        binding["test_scope"] = scope
        if scope is None:
            return outcome("unresolved", *narrower)
        if narrower:
            return outcome(
                "not_satisfied", "the test scope is narrower: " + "; ".join(narrower)
            )
        left = [p for p in CI_NIGHTLY_PHASES if scope.get(f"{p}_phase") == "nightly"]
        if left:
            result["obligation"] = (
                f"make {' '.join(scope['phases'])} in CI "
                f"(left to Core's nightly: make {' and make '.join(left)})"
            )
    else:
        binding["test_scope"] = {"job": req["job"], "step": req["step"]}
    binding["test_scope_digest"] = digest(
        {
            "requirement": {
                k: req[k] for k in ("job", "step", "log_scope") if k in req
            },
            "observed": binding["test_scope"],
        }
    )
    binding["executed_scope"] = executed_scope(
        repo,
        head,
        req,
        definition,
        in_repo,
        _attested_target(binding),
    )
    return outcome("satisfied")


def _logical_lines(text: str) -> list[str]:
    """Shell lines with backslash continuations joined; blank and comment lines dropped."""
    out: list[str] = []
    pending = ""
    for raw in text.splitlines():
        line = pending + raw.strip()
        if line.endswith("\\"):
            pending = line[:-1] + " "
            continue
        pending = ""
        if line and not line.startswith("#"):
            out.append(line)
    if pending.strip():
        out.append(pending.strip())
    return out


def _argv(line: str) -> list[str] | None:
    """The words of one executed shell or recipe line, comments stripped.

    A make recipe prefix (`@`, `-`, `+`) is dropped. A line shlex cannot split is None:
    it is not read as executing anything.
    """
    try:
        return shlex.split(line.lstrip("@-+"), comments=True, posix=True)
    except ValueError:
        return None


def _repo_path(word: str) -> str:
    return word.removeprefix("./")


def executed_scope(
    repo: Path,
    head: str,
    req: dict[str, Any],
    definition: dict[str, Any],
    in_repo: bool,
    target: str = CI_SUITE_TARGET,
) -> dict[str, Any]:
    """What the CI run executed, read from the candidate at HEAD (no test runs).

    Core's step runs `make test`, which the make-v1 facade sends to the candidate's
    repo-test recipe in Repo.mk (`target` names the recipe a run that left phases to the
    nightly attests, _attested_target); an in-repository workflow runs its step's `run:` text.
    `commands` is that recipe or run text with comments stripped, `argv` the words of each
    command, and `scripts` the repository scripts a command invokes (a word, never free
    text). A source that cannot be read leaves the scope unknown (`commands` None).
    It is text, not a trace: a command under a shell condition is named whether or not the
    run reached it, so no entry here proves that a command, or a suite, ran.
    """
    commands: list[str] | None = None
    if not in_repo:
        source = f"Repo.mk repo-{target} (make {target})"
        text = run_git(repo, "show", f"{head}:Repo.mk")
        if text.returncode == 0:
            lines = text.stdout.splitlines()
            for i, line in enumerate(lines):
                if re.match(rf"^repo-{target}\s*:", line):
                    body = []
                    for rest in lines[i + 1 :]:
                        if not rest.startswith("\t"):
                            break
                        body.append(rest)
                    commands = _logical_lines("\n".join(body))
                    break
    else:
        source = f"{definition.get('path')} step {req['step']!r}"
        text = run_git(repo, "show", f"{head}:{definition.get('path')}")
        if text.returncode == 0:
            try:
                doc = yaml.safe_load(text.stdout) or {}
            except yaml.YAMLError:
                doc = {}
            runs = [
                str(step.get("run"))
                for job in (doc.get("jobs") or {}).values()
                if isinstance(job, dict)
                for step in job.get("steps") or []
                if isinstance(step, dict)
                and step.get("name") == req["step"]
                and step.get("run")
            ]
            if len(runs) == 1:
                commands = _logical_lines(runs[0])
    argv = [_argv(c) or [] for c in commands or []]
    scripts = sorted(
        {
            _repo_path(w.rstrip(";"))
            for words in argv
            for w in words
            if CI_SCRIPT.fullmatch(_repo_path(w.rstrip(";")))
        }
    )
    return {"source": source, "commands": commands, "argv": argv, "scripts": scripts}


def _suite_node(node: str, path: str) -> bool:
    """A pytest node id or file (`a/b.py::T::t`, `./a/b.py`) under the suite path."""
    file = node.split("::", 1)[0].removeprefix("./")
    return file.startswith(f"{path}/")


def suite_run_evidence(lines: list[str], path: str) -> dict[str, Any]:
    """The test runner's own result lines for one suite, read from the bound job log.

    Counts pytest's per-test lines (`<node> PASSED`, `-v`), its short-summary lines
    (`FAILED <node> - ...`) and its progress lines (`<file> ..F. [ 40%]`, `-q`), for nodes
    under `path`, and the final summary lines (`N passed, M failed in 1.2s`) that follow
    them. `nodes` maps each node id a per-test line names to its outcome. Log text is
    forgeable: this only describes a run or narrows a result, never satisfies one.
    """
    outcomes: dict[str, int] = {}
    nodes: dict[str, str] = {}
    last_result = -1
    summaries: list[str] = []
    for index, text in enumerate(lines):
        text = text.strip()
        match = PYTEST_SUMMARY.match(text)
        if match:
            if last_result >= 0:
                summaries.append(match.group("body"))
            continue
        hits: list[str] = []
        for pattern in (PYTEST_VERBOSE, PYTEST_SHORT):
            found = pattern.match(text)
            if found and _suite_node(found.group("node"), path):
                hits.append(found.group("outcome"))
                node = found.group("node").removeprefix("./")
                if "::" in node:
                    nodes[node] = PYTEST_JSON_OUTCOME.get(found.group("outcome"), "?")
                break
        else:
            found = PYTEST_PROGRESS.match(text)
            if found and _suite_node(found.group("node"), path):
                hits.extend(PYTEST_PROGRESS_CHAR[c] for c in found.group("chars"))
        for outcome in hits:
            outcomes[outcome] = outcomes.get(outcome, 0) + 1
            last_result = index
    return {"results": outcomes, "nodes": nodes, "summaries": summaries}


def _under(node: str, path: str) -> bool:
    return node.removeprefix("./").startswith(f"{path}/")


def _parse_junit(text: str) -> dict[str, Any]:
    """A JUnit-XML report: its testcases, or the problem that makes it incomplete.

    Every <testsuite> must declare tests, failures, errors and skipped as counts that equal
    what its <testcase> children show (a report written to the end, consistent with
    itself). `declared_failed` sums the failures and errors the report declares, kept
    even when the report is rejected: a declared failure is a failure. JUnit carries no
    collection record, so it cannot prove completeness.
    """
    report: dict[str, Any] = {
        "kind": "junit",
        "cases": {},
        "collected": None,
        "declared_failed": 0,
    }
    try:
        root = ElementTree.fromstring(text)
    except ElementTree.ParseError as exc:
        report["problem"] = f"not well-formed XML, or truncated ({exc})"
        return report
    suites = [root] if root.tag == "testsuite" else list(root.iter("testsuite"))
    if root.tag not in ("testsuite", "testsuites") or not suites:
        report["problem"] = "not a JUnit report (no <testsuite>)"
        return report
    for suite in suites:
        declared = {}
        for key in JUNIT_TOTALS:
            raw = suite.get(key)
            if raw is None or not raw.isdigit():
                report["problem"] = f"a <testsuite> does not declare {key} as a count"
                return report
            declared[key] = int(raw)
        report["declared_failed"] += declared["failures"] + declared["errors"]
        counted = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
        for case in suite.findall("testcase"):
            counted["tests"] += 1
            if case.find("failure") is not None:
                outcome = "failed"
                counted["failures"] += 1
            elif case.find("error") is not None:
                outcome = "error"
                counted["errors"] += 1
            elif case.find("skipped") is not None:
                outcome = "skipped"
                counted["skipped"] += 1
            else:
                outcome = "passed"
            where = case.get("file") or (case.get("classname") or "").replace(".", "/")
            report["cases"][f"{where}::{case.get('name') or ''}"] = outcome
        if declared != counted:
            report["problem"] = (
                f"a <testsuite> declares {declared} but its testcases show {counted} "
                "(incomplete or contradictory)"
            )
            return report
    return report


def _parse_pytest_json(text: str) -> dict[str, Any]:
    """A pytest-json report: its tests, its collection record, or why it is incomplete.

    `summary.total` must equal its tests and each outcome count must equal the tests that
    have it. `collectors` is the collection record (the collected items, deselected ones
    marked); `collected` is None when the report has no collectors (`--json-report-summary`).
    Every declared count must equal its derived count: `summary.total` and each outcome
    count against the tests, `summary.deselected` against the deselected collected items.
    `declared_failed` is the failed and error counts the summary declares.
    """
    report: dict[str, Any] = {
        "kind": "pytest-json",
        "cases": {},
        "collected": None,
        "declared_failed": 0,
    }
    try:
        doc = json.loads(text)
    except ValueError as exc:
        report["problem"] = f"not JSON, or truncated ({exc})"
        return report
    summary = doc.get("summary") if isinstance(doc, dict) else None
    tests = doc.get("tests") if isinstance(doc, dict) else None
    if not isinstance(summary, dict) or not isinstance(tests, list):
        report["problem"] = "not a pytest-json report (no summary and tests)"
        return report
    report["exitcode"] = doc.get("exitcode")
    report["deselected"] = summary.get("deselected", 0)
    report["declared_failed"] = sum(
        v for k, v in summary.items() if k in PYTEST_JSON_FAILED and isinstance(v, int)
    )
    counts: dict[str, int] = {}
    for test in tests:
        if not isinstance(test, dict) or not isinstance(test.get("nodeid"), str):
            report["problem"] = "a test entry has no nodeid"
            return report
        outcome = str(test.get("outcome"))
        report["cases"][test["nodeid"].removeprefix("./")] = outcome
        counts[outcome] = counts.get(outcome, 0) + 1
    if summary.get("total") != len(tests) or len(report["cases"]) != len(tests):
        report["problem"] = (
            f"summary.total {summary.get('total')!r} does not equal its "
            f"{len(tests)} tests (incomplete or contradictory)"
        )
        return report
    declared = {
        k: v
        for k, v in summary.items()
        if k not in ("total", "collected", "deselected") and isinstance(v, int)
    }
    if declared != counts:
        report["problem"] = (
            f"summary outcomes {declared} disagree with its tests {counts} "
            "(contradictory)"
        )
        return report
    collectors = doc.get("collectors")
    if isinstance(collectors, list):
        ids = {c.get("nodeid") for c in collectors if isinstance(c, dict)}
        items: dict[str, bool] = {}
        failed_collectors = []
        for collector in collectors:
            if not isinstance(collector, dict):
                continue
            if collector.get("outcome") != "passed":
                failed_collectors.append(str(collector.get("nodeid")))
            for node in collector.get("result") or []:
                nodeid = node.get("nodeid") if isinstance(node, dict) else None
                if isinstance(nodeid, str) and nodeid not in ids:
                    items[nodeid.removeprefix("./")] = bool(node.get("deselected"))
        marked = sum(items.values())
        if report["deselected"] != marked:
            report["problem"] = (
                f"summary.deselected {report['deselected']!r} disagrees with its "
                f"{marked} deselected collected items (contradictory)"
            )
            return report
        report["collected"] = items
        report["collector_modules"] = sorted(
            n.removeprefix("./")
            for n in ids
            if isinstance(n, str) and n.endswith(".py")
        )
        report["failed_collectors"] = failed_collectors
    return report


def _artifact_reports(
    record: Any, run: dict[str, Any]
) -> tuple[dict[str, Any], list[tuple[str, str]], str | None]:
    """Verify one Actions artifact against the bound run and return its report files.

    The artifact must be of the bound run (`workflow_run` id, head and repository id equal
    to the run's), created inside the attempt's window (`run_started_at` .. `updated_at`,
    which binds the attempt), not expired, and its archive bytes must hash to its digest.
    An artifact that fails the binding (another run, head, repository or attempt) is
    marked `unrelated`; any other rejection is a defect of the bound run's evidence.

    Reading the archive (open, list, read, decompress) is one boundary: every exception
    it raises, named or not, rejects the artifact with the exception's type and message.
    Nothing from the archive's content escapes as an exception.
    """
    meta = _ci_field(record, "artifact")
    info: dict[str, Any] = {
        "id": _ci_field(meta, "id"),
        "name": _ci_field(meta, "name"),
        "digest": _ci_field(meta, "digest"),
    }
    if not isinstance(meta, dict):
        return info, [], "the artifact record is missing"
    info["unrelated"] = True
    wrun = meta.get("workflow_run") or {}
    if wrun.get("id") != run.get("id") or wrun.get("head_sha") != run.get("head_sha"):
        return (
            info,
            [],
            (
                f"artifact {info['id']} belongs to run {wrun.get('id')} at "
                f"{wrun.get('head_sha')}, not the bound run {run.get('id')}"
            ),
        )
    repo_id = _ci_field(run, "repository", "id")
    if repo_id is None or wrun.get("repository_id") != repo_id:
        return (
            info,
            [],
            (
                f"artifact {info['id']} names repository {wrun.get('repository_id')}, "
                f"the bound run's repository is {repo_id}"
            ),
        )
    started, ended, created = (
        run.get("run_started_at"),
        run.get("updated_at"),
        meta.get("created_at"),
    )
    if not all(isinstance(t, str) for t in (started, ended, created)):
        return info, [], "the attempt window or the artifact's creation time is unknown"
    if not started <= created <= ended:
        return (
            info,
            [],
            (
                f"artifact {info['id']} was created at {created}, outside attempt "
                f"{run.get('run_attempt')} ({started} .. {ended})"
            ),
        )
    info["unrelated"] = False
    if meta.get("expired") is not False:
        return info, [], f"artifact {info['id']} is expired or its state is unknown"
    digest = meta.get("digest")
    if not isinstance(digest, str) or not ARTIFACT_DIGEST.match(digest):
        return info, [], f"artifact {info['id']} has no sha256 digest"
    encoded = _ci_field(record, "archive_base64")
    try:
        archive = base64.b64decode(encoded, validate=True)
    except (TypeError, ValueError):
        return info, [], f"the archive of artifact {info['id']} is not in the evidence"
    actual = "sha256:" + hashlib.sha256(archive).hexdigest()
    if actual != digest:
        return info, [], f"the archive hashes to {actual}, the artifact names {digest}"
    files: list[tuple[str, str]] = []
    try:
        with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
            members = [m for m in zipped.infolist() if not m.is_dir()]
            if sum(m.file_size for m in members) > ARTIFACT_MAX_BYTES:
                return info, [], f"artifact {info['id']} unpacks beyond the size bound"
            for member in members:
                if member.filename.endswith((".xml", ".json", ".jsonl")):
                    files.append(
                        (
                            member.filename,
                            zipped.read(member).decode("utf-8", "replace"),
                        )
                    )
    except zipfile.BadZipFile as exc:
        return info, [], f"the archive of artifact {info['id']} is not a zip ({exc})"
    except (zlib.error, EOFError) as exc:
        # A corrupt or cut-off compressed member.
        return info, [], f"the archive of artifact {info['id']} is corrupt {_exc(exc)}"
    except NotImplementedError as exc:
        # Caught before RuntimeError, its base class: an unsupported compression
        # method or strong encryption.
        return (
            info,
            [],
            f"the archive of artifact {info['id']} is unsupported {_exc(exc)}",
        )
    except RuntimeError as exc:
        # zipfile raises this for an encrypted member read without a password.
        return (
            info,
            [],
            f"the archive of artifact {info['id']} is unreadable {_exc(exc)}",
        )
    except (ValueError, OSError, OverflowError, struct.error) as exc:
        # A corrupt header or directory: a negative seek, a bad offset or size.
        return info, [], f"the archive of artifact {info['id']} is corrupt {_exc(exc)}"
    except Exception as exc:  # noqa: BLE001 - the archive boundary lets no content error out
        return (
            info,
            [],
            f"the archive of artifact {info['id']} is unreadable {_exc(exc)}",
        )
    info["files"] = [name for name, _ in files]
    return info, files, None


def _exc(exc: BaseException) -> str:
    """An exception as evidence: its type and message."""
    return f"({type(exc).__name__}: {exc})"


def suite_artifact_evidence(
    evidence: dict[str, Any] | None, path: str
) -> dict[str, Any]:
    """Structured reports for one suite, from verified artifacts of the bound run only.

    `reports` holds each report that parsed and has testcases under the suite, reduced to
    the suite: its cases, its collected items (None for JUnit, or pytest-json without
    collectors) and its exit code and deselected count. `declared_failures` names each
    report with cases under the suite that declares a failure or error, whether or not its
    testcases show one. `defects` names every defective piece of the bound run's evidence:
    an artifact of the bound run rejected for anything but its binding (expired, digest,
    unreadable archive), and every report in an accepted artifact that is malformed,
    truncated, incomplete or contradicts itself. A defect is kept as evidence, never
    dropped.
    """
    run = _ci_field(evidence, "run") or {}
    artifacts: list[dict[str, Any]] = []
    reports: list[dict[str, Any]] = []
    declared_failures: list[str] = []
    defects: list[str] = []
    core_receipts: list[dict[str, Any]] = []
    for record in _ci_field(evidence, "test_artifacts") or []:
        info, files, problem = _artifact_reports(record, run)
        info["rejected"] = problem
        info["reports"] = []
        artifacts.append(info)
        if problem:
            if not info.get("unrelated"):
                defects.append(problem)
            continue
        if str(info.get("name") or "").startswith(CORE_RECEIPT_ARTIFACT):
            # Core's receipt is judged against the run binding (core_receipt_verdict),
            # never parsed as a result report.
            core_receipts.append({"artifact": info, "files": dict(files)})
            continue
        for name, text in files:
            if name.endswith(".jsonl"):
                continue
            parse = _parse_junit if name.endswith(".xml") else _parse_pytest_json
            try:
                report = parse(text)
            except Exception as exc:  # noqa: BLE001 - a report that cannot be read is a defect
                report = {
                    "kind": "junit" if name.endswith(".xml") else "pytest-json",
                    "cases": {},
                    "collected": None,
                    "declared_failed": 0,
                    "problem": f"the report cannot be read {_exc(exc)}",
                }
            cases = {n: o for n, o in report["cases"].items() if _under(n, path)}
            collected = report["collected"]
            row = {
                "file": name,
                "kind": report["kind"],
                "rejected": report.get("problem"),
                "cases_under_suite": len(cases),
            }
            info["reports"].append(row)
            if cases and report["declared_failed"]:
                declared_failures.append(
                    f"artifact {info['id']}:{name} declares "
                    f"{report['declared_failed']} failure(s) or error(s)"
                )
            if report.get("problem"):
                defects.append(f"artifact {info['id']}:{name}: {report['problem']}")
                continue
            if not (cases or collected):
                continue
            reports.append(
                {
                    "source": f"artifact {info['id']}:{name}",
                    "kind": report["kind"],
                    "cases": cases,
                    "collected": None
                    if collected is None
                    else {n: d for n, d in collected.items() if _under(n, path)},
                    "collector_modules": [
                        m
                        for m in report.get("collector_modules", [])
                        if _under(m, path)
                    ],
                    "failed_collectors": [
                        c
                        for c in report.get("failed_collectors", [])
                        if _under(c, path) or c == ""
                    ],
                    "exitcode": report.get("exitcode"),
                    "deselected": report.get("deselected", 0),
                }
            )
    return {
        "artifacts": artifacts,
        "reports": reports,
        "declared_failures": declared_failures,
        "defects": defects,
        "core_receipts": core_receipts,
    }


def _suite_files(repo: Path, head: str, path: str) -> list[str] | None:
    """The suite's test modules at the candidate (pytest's default `test_*.py`)."""
    listed = run_git(repo, "ls-tree", "-r", "--name-only", head, "--", path)
    if listed.returncode != 0:
        return None
    return sorted(
        f
        for f in listed.stdout.splitlines()
        if Path(f).name.startswith("test_") and f.endswith(".py")
    )


def _suite_verdict(
    path: str,
    found: dict[str, Any],
    log: dict[str, Any] | None,
    files: list[str] | None,
) -> tuple[str, list[str]]:
    """Judge one suite from verified reports, narrowed by the bound log.

    A failure or error anywhere is not_satisfied; any defective, missing, partial,
    filtered, skipped or contradictory evidence is unresolved. Evidence that clears all
    of that (a pytest-json report whose collectors list the suite's items, none
    deselected, every candidate test module collected, every collected item run and
    passed, exit code 0, every other account agreeing) is still unresolved with
    CI_COLLECTION_UNVERIFIED (A35): its collected set is the report's own, so a run
    that collected only the passing functions would look complete. Satisfied needs a
    trusted test-id universe from outside the report (Core#447), and none exists yet.
    """
    reports = found["reports"]
    rejected = [a["rejected"] for a in found["artifacts"] if a["rejected"]] + [
        f"{r['file']}: {r['rejected']}"
        for a in found["artifacts"]
        for r in a["reports"]
        if r["rejected"]
    ]
    failed = sorted(
        {
            f"{r['source']} {n}"
            for r in reports
            for n, o in r["cases"].items()
            if o in ("failed", "error")
        }
    )
    broken = sorted(
        {f"{r['source']} {c}" for r in reports for c in r["failed_collectors"]}
    )
    log_failed = sorted(
        n for n, o in (log or {}).get("nodes", {}).items() if o in ("failed", "error")
    )
    failed += found.get("declared_failures", [])
    if (
        failed
        or broken
        or log_failed
        or any((log or {}).get("results", {}).get(o) for o in PYTEST_FAILED)
    ):
        return "not_satisfied", [
            (
                f"tests under {path} failed, errored or did not collect in CI: "
                f"{failed + broken + log_failed or 'per the bound job log'}"
            )
        ]
    if not any(r["cases"] for r in reports):
        return "unresolved", [CI_NOT_EXECUTED, *rejected]
    # N4: a defective report of the bound run is evidence; it leaves the whole suite
    # unresolved whatever the other reports say.
    if found.get("defects"):
        return "unresolved", [
            f"the bound run supplied defective evidence for {path}: {d}"
            for d in found["defects"]
        ]
    # N4: every account of the suite must agree, node for node.
    accounts = [r["cases"] for r in reports if r["cases"]]
    if any(a != accounts[0] for a in accounts[1:]):
        return "unresolved", [
            (
                f"the result reports disagree on the tests or outcomes under {path} "
                f"{CI_CONTRADICTORY}"
            )
        ]
    cases = accounts[0]
    log_nodes = (log or {}).get("nodes") or {}
    disagree = sorted(n for n, o in log_nodes.items() if cases.get(n) != o)
    if disagree:
        return "unresolved", [
            (
                f"the bound job log and the result artifact disagree on {disagree[:5]} "
                f"{CI_CONTRADICTORY}"
            )
        ]
    # N1/N2: completeness needs a collection reference.
    references = [r for r in reports if r["collected"] is not None]
    if not references:
        return "unresolved", [
            (
                f"no collection record for {path} (JUnit, or pytest-json without "
                "collectors): the complete collected set is unknown, so partial execution "
                "cannot be ruled out"
            )
        ]
    problems: list[str] = []
    for ref in references:
        collected = ref["collected"]
        deselected = sorted(n for n, d in collected.items() if d)
        if deselected or ref["deselected"]:
            problems.append(
                f"{ref['source']} deselected tests ({ref['deselected']}; "
                f"{deselected[:5]}): the run was filtered"
            )
        selected = {n for n, d in collected.items() if not d}
        missing = sorted(selected - set(cases))
        extra = sorted(set(cases) - selected)
        if missing:
            problems.append(
                f"{ref['source']} ran {len(cases)} of {len(selected)} collected tests "
                f"under {path} (partial); not run: {missing[:5]}"
            )
        if extra:
            problems.append(
                f"{ref['source']} reports tests it did not collect: {extra[:5]}"
            )
        if files is None:
            problems.append(
                f"the candidate's test modules under {path} cannot be listed"
            )
        else:
            absent = sorted(set(files) - set(ref["collector_modules"]))
            if absent:
                problems.append(
                    f"{ref['source']} did not collect candidate test modules {absent[:5]}"
                )
        if ref["exitcode"] != 0:
            problems.append(f"{ref['source']} exit code is {ref['exitcode']!r}, not 0")
    skipped = sorted(n for n, o in cases.items() if o != "passed")
    if skipped:
        problems.append(
            f"{len(skipped)} test(s) under {path} did not pass (skipped or other): "
            f"{skipped[:5]}"
        )
    if problems:
        return "unresolved", problems
    # A35 interim, fail closed: everything above is the report agreeing with itself and
    # with the candidate's module list. The collected set it checks against is still the
    # report's own, so a run collecting only the passing functions of every module looks
    # complete. Completeness needs a test-id universe from outside the report, and none
    # is trusted yet (Core#447). Foundation does not collect tests itself.
    return "unresolved", [
        CI_COLLECTION_UNVERIFIED,
        (
            f"{references[0]['source']} ran and passed all {len(cases)} tests its own "
            f"collection lists under {path}, none deselected or skipped; that collection "
            "is not checked against a trusted universe"
        ),
    ]


def _sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def _root_id(root: Any, test_id: str) -> str:
    """A receipt test id (relative to the session rootdir) as a repository path id."""
    prefix = "" if root in (None, "", ".") else f"{str(root).strip('/')}/"
    return f"{prefix}{test_id}"


_SHA256_HEX = re.compile(r"^[0-9a-f]{64}$")
#: Every top-level key Core's receipt schema requires (.l9/core-analyze-receipt.schema.json).
CORE_RECEIPT_KEYS = (
    "schema", "repository", "run_id", "run_attempt", "job", "matrix_id", "event",
    "tested_revision", "requested_revision", "base", "core_sha", "workflow_path",
    "workflow_blob", "class", "mode", "selected_suite", "phases", "phases_reason",
    "completeness", "obligations", "verdict", "raw_report", "errors",
)  # fmt: skip
CORE_PHASE_STATUSES = ("pass", "fail", "not_run", "unknown")
#: ``nightly``: the event ran no test phase and Core's nightly runs it (l9-ci-core#748).
CORE_SUITE_ACTIONS = ("full", "scoped", "none", "nightly", "not_run", "unknown")
CORE_RAW_REPORT_KEYS = ("phases", "test_scope", "expected_tests")
CORE_COUNT_FIELDS = (
    "collected",
    "executed",
    "passed",
    "failed",
    "errored",
    "skipped",
    "deselected",
)


def _is_count(value: Any) -> bool:
    return isinstance(value, int) and not isinstance(value, bool) and value >= 0


def _is_str_list(value: Any) -> bool:
    return isinstance(value, list) and all(isinstance(v, str) for v in value)


def _attachment_defects(where: str, attachment: Any) -> list[str]:
    if attachment is None:
        return []
    if not isinstance(attachment, dict):
        return [f"{where} is not an attachment object"]
    out = []
    if not isinstance(attachment.get("file"), str) or not attachment["file"]:
        out.append(f"{where}.file is not a file name")
    if not isinstance(attachment.get("sha256"), str) or not _SHA256_HEX.match(
        attachment["sha256"]
    ):
        out.append(f"{where}.sha256 is not a sha256")
    if not _is_count(attachment.get("bytes")):
        out.append(f"{where}.bytes is not a byte count")
    return out


def _counts_defects(where: str, counts: Any) -> list[str]:
    if not isinstance(counts, dict):
        return [f"{where} is not an object"]
    missing = [k for k in ("status", "partial", *CORE_COUNT_FIELDS) if k not in counts]
    if missing:
        return [f"{where} lacks {missing}"]
    if counts["status"] == "unknown":
        return []
    if counts["status"] != "known":
        return [f"{where}.status {counts['status']!r} is neither known nor unknown"]
    out = [
        f"{where}.{k} is not a count"
        for k in CORE_COUNT_FIELDS
        if not _is_count(counts[k])
    ]
    if not isinstance(counts["partial"], bool):
        out.append(f"{where}.partial is not a boolean")
    return out


def core_receipt_structure_defects(receipt: dict[str, Any]) -> list[str]:
    """The receipt's shape, as Core's schema fixes it, for every field this consumer reads.

    A field of the wrong type is a defect here, before any value is trusted: nothing
    downstream calls a method on, or reads truthiness of, a value this did not type."""
    out = [f"lacks {k}" for k in CORE_RECEIPT_KEYS if k not in receipt]
    if out:
        return out
    for key in ("repository", "event", "tested_revision", "core_sha", "workflow_path",
                "workflow_blob", "matrix_id"):  # fmt: skip
        if not isinstance(receipt[key], str):
            out.append(f"{key} is not a string")
    for key in ("run_id", "run_attempt"):
        if not _is_count(receipt[key]):
            out.append(f"{key} is not a positive integer")
    if receipt["base"] is not None and not isinstance(receipt["base"], dict):
        out.append("base is neither an object nor null")
    if not _is_str_list(receipt["errors"]):
        out.append("errors is not a list of strings")
    suite = receipt["selected_suite"]
    if not isinstance(suite, dict) or suite.get("action") not in CORE_SUITE_ACTIONS:
        out.append(f"selected_suite.action is not one of {list(CORE_SUITE_ACTIONS)}")
    raw = receipt["raw_report"]
    if not isinstance(raw, dict):
        out.append("raw_report is not an object")
    elif sorted(raw) != sorted(CORE_RAW_REPORT_KEYS):
        out.append(
            f"raw_report has members {sorted(raw)}, not {list(CORE_RAW_REPORT_KEYS)}"
        )
    else:
        for key, attachment in raw.items():
            out += _attachment_defects(f"raw_report.{key}", attachment)
    phases = receipt["phases"]
    if not isinstance(phases, list):
        out.append("phases is not a list")
    else:
        for n, phase in enumerate(phases):
            if not isinstance(phase, dict) or not isinstance(phase.get("phase"), str):
                out.append(f"phases[{n}] is not a named phase")
                continue
            if phase.get("status") not in CORE_PHASE_STATUSES:
                out.append(
                    f"phases[{n}].status {phase.get('status')!r} is not one of "
                    f"{list(CORE_PHASE_STATUSES)}"
                )
            if phase.get("report") is not None and not isinstance(
                phase.get("report"), str
            ):
                out.append(f"phases[{n}].report is neither a file name nor null")
            out += _counts_defects(f"phases[{n}].counts", phase.get("counts"))
            out += _attachment_defects(
                f"phases[{n}].raw_report", phase.get("raw_report")
            )
    obligations = receipt["obligations"]
    if not isinstance(obligations, list) or not all(
        isinstance(o, dict)
        and isinstance(o.get("id"), str)
        and isinstance(o.get("status"), str)
        and isinstance(o.get("detail"), str)
        for o in obligations
    ):
        out.append("obligations are not a list of {id, status, detail} strings")
    verdict = receipt["verdict"]
    if not isinstance(verdict, dict) or not isinstance(verdict.get("result"), str):
        out.append("verdict.result is not a string")
    elif verdict.get("job_status") is not None and not isinstance(
        verdict.get("job_status"), str
    ):
        out.append("verdict.job_status is neither a string nor null")
    completeness = receipt["completeness"]
    if not isinstance(completeness, dict):
        out.append("completeness is not an object")
    else:
        for key in ("status", "phase", "scope", "complete", "partial", "expected",
                    "collected", "missing", "declared_roots", "uncovered_roots"):  # fmt: skip
            if key not in completeness:
                out.append(f"completeness lacks {key}")
        if completeness.get("complete") is True:
            for key in ("expected", "collected", "missing"):
                if not _is_count(completeness.get(key)):
                    out.append(f"completeness.{key} is not a count")
            for key in ("declared_roots", "uncovered_roots"):
                value = completeness.get(key)
                if value is not None and not _is_str_list(value):
                    out.append(
                        f"completeness.{key} is neither a list of strings nor null"
                    )
            if not isinstance(completeness.get("phase"), str):
                out.append("completeness.phase is not a phase name")
    return out


def _expected_defects(expected: dict[str, Any]) -> list[str]:
    out = []
    for key in ("files", "tests", "missing"):
        if not _is_str_list(expected.get(key)):
            out.append(f"{key} is not a list of strings")
    if not isinstance(expected.get("revision"), str):
        out.append("revision is not a string")
    if expected.get("root") is not None and not isinstance(expected.get("root"), str):
        out.append("root is neither a path nor null")
    return out


def core_receipt_verdict(
    entry: dict[str, Any],
    ci: dict[str, Any],
    path: str,
    files: list[str] | None,
) -> tuple[str, list[str]]:
    """Judge one suite from one verified Core Analyze receipt artifact of the bound run.

    The artifact itself was already bound to the run, attempt, repository and digest
    (_artifact_reports). The receipt must then name the same run and attempt, the same
    tested revision, Core commit, workflow path and blob as the CI binding, carry the
    pull-request base the binding verified, pass every one of Core's five obligations, and
    prove collection complete (Core's expected set derived from the tested revision under
    declared roots that the run cannot narrow). The suite must lie inside that expected set:
    every candidate test module under `path` is an expected file and at least one expected
    test is under `path`. A test phase with any skipped, failed or errored test, or partial
    or deselected counts, never satisfies. Every attachment the receipt names must hash to
    the bytes the archive carries.
    Outcomes: satisfied; not_satisfied (the receipt is for another subject, or the suite
    failed); unresolved (anything malformed, missing, incomplete or unknown).
    """
    binding = ci.get("binding") or {}
    contents: dict[str, str] = entry["files"]
    name = str(entry["artifact"].get("name") or "")
    prefix = (
        f"{CORE_RECEIPT_ARTIFACT}{binding.get('run_id')}-{binding.get('run_attempt')}-"
    )
    if not name.startswith(prefix):
        return "not_satisfied", [
            (
                f"Core receipt artifact {name!r} is not of run {binding.get('run_id')} "
                f"attempt {binding.get('run_attempt')}"
            )
        ]
    raw = contents.get(CORE_RECEIPT_FILE)
    if raw is None:
        return "unresolved", [f"artifact {name!r} carries no {CORE_RECEIPT_FILE}"]
    try:
        receipt = json.loads(raw)
    except json.JSONDecodeError as exc:
        return "unresolved", [f"{CORE_RECEIPT_FILE} is not JSON {_exc(exc)}"]
    # Type before membership: an unhashable schema value ([] or {}) must be rejected, not raise.
    if (
        not isinstance(receipt, dict)
        or not isinstance(receipt.get("schema"), str)
        or receipt["schema"] not in CORE_FULL_RUN_COMPLETENESS
    ):
        return "unresolved", [
            (
                f"{CORE_RECEIPT_FILE} is not a {' or '.join(CORE_FULL_RUN_COMPLETENESS)} "
                f"receipt (schema {_ci_field(receipt, 'schema')!r})"
            )
        ]
    shape = core_receipt_structure_defects(receipt)
    if shape:
        return "unresolved", [
            f"{CORE_RECEIPT_FILE} does not have Core's receipt structure: "
            + "; ".join(shape[:8])
        ]
    # Subject and coordinates: the receipt must describe exactly the bound run.
    expected_coordinates = (
        ("repository", REPOSITORY),
        ("run_id", binding.get("run_id")),
        ("run_attempt", binding.get("run_attempt")),
        ("event", binding.get("event")),
        ("tested_revision", binding.get("tested_revision")),
        ("core_sha", binding.get("workflow_sha")),
        ("workflow_blob", binding.get("workflow_blob")),
    )
    wrong = [
        f"{key} {receipt.get(key)!r}, bound {want!r}"
        for key, want in expected_coordinates
        if want is None or receipt.get(key) != want
    ]
    workflow_path = receipt.get("workflow_path")
    if not isinstance(workflow_path, str) or not (
        workflow_path == binding.get("workflow_path")
        or workflow_path.endswith(f"/{binding.get('workflow_path')}")
    ):
        wrong.append(
            f"workflow_path {workflow_path!r}, bound {binding.get('workflow_path')!r}"
        )
    if binding.get("base_revision") is not None:
        base = _ci_field(receipt, "base", "sha")
        if base != binding["base_revision"]:
            wrong.append(f"base.sha {base!r}, bound {binding['base_revision']!r}")
    if not name.endswith(f"-{receipt.get('matrix_id')}"):
        wrong.append(f"matrix_id {receipt.get('matrix_id')!r} is not the artifact's")
    if wrong:
        return "not_satisfied", [
            "the Core receipt does not describe the bound run: " + "; ".join(wrong)
        ]
    # Attachments: each named raw report must be in the archive and hash to its digest.
    attachments = [
        a
        for a in [
            *receipt["raw_report"].values(),
            *(p.get("raw_report") for p in receipt["phases"]),
        ]
        if a is not None
    ]
    for attachment in attachments:
        if not isinstance(attachment, dict):
            return "unresolved", ["the Core receipt names a malformed attachment"]
        member = attachment.get("file")
        text = contents.get(str(member))
        if text is None:
            return "unresolved", [
                f"the Core receipt's attachment {member!r} is not in the artifact"
            ]
        if (
            _sha256_text(text) != attachment["sha256"]
            or len(text.encode("utf-8")) != attachment["bytes"]
        ):
            return "unresolved", [
                f"the Core receipt's attachment {member!r} does not hash to its sha256 and size"
            ]
    # Verdict and obligations: Core's own judgement, every obligation satisfied.
    result = _ci_field(receipt, "verdict", "result")
    obligations = receipt.get("obligations")
    if not isinstance(obligations, list) or [
        _ci_field(o, "id") for o in obligations
    ] != list(CORE_OBLIGATIONS):
        return "unresolved", [
            "the Core receipt's obligations are not Core's five, in order"
        ]
    open_obligations = [
        f"{o['id']} {o.get('status')}: {o.get('detail')}"
        for o in obligations
        if o.get("status") != "satisfied"
    ]
    job_status = _ci_field(receipt, "verdict", "job_status")
    if job_status == "failure":
        return "not_satisfied", [
            f"Core's receipt reports the job failed (job_status {job_status!r})"
        ]
    if job_status != "success":
        return "unresolved", [
            f"Core's receipt reports job_status {job_status!r}, not 'success'"
        ]
    if result == "fail" or any(
        o["id"] == "tests_passed" and o.get("status") == "unsatisfied"
        for o in obligations
    ):
        return "not_satisfied", [
            f"Core's receipt reports the run failed ({result}): "
            + "; ".join(open_obligations)
        ]
    # A run that left its test phase to the nightly never reads pass: Core reports
    # tests_passed unknown and the verdict incomplete (l9-ci-core#748). That one open
    # obligation is about the phase that did not run. The suite's own phase is judged
    # below from its status, counts and completeness, as strictly as in any other run.
    deferred = _ci_field(receipt, "selected_suite", "action") == "nightly"
    if deferred:
        still_open = [o["id"] for o in obligations if o.get("status") != "satisfied"]
        accepted = result == "incomplete" and still_open == ["tests_passed"]
    else:
        accepted = result == "pass" and not open_obligations
    if not accepted:
        return "unresolved", [
            f"Core's receipt verdict is {result!r}: "
            + ("; ".join(open_obligations) or "")
        ]
    # Completeness: Core proved the full run collected every expected test (v3 `complete`,
    # v4 `unscoped`, each with complete true; v4 `complete_scoped` never attests the full suite).
    completeness = receipt.get("completeness") or {}
    if (
        completeness.get("complete") is not True
        or completeness.get("status") != CORE_FULL_RUN_COMPLETENESS[receipt["schema"]]
        or completeness.get("missing") != 0
        or completeness.get("partial") is not False
        or completeness.get("scope") != "full"
        or completeness.get("uncovered_roots")
        or not completeness.get("declared_roots")
    ):
        return "unresolved", [
            (
                "Core's receipt does not prove collection complete: "
                f"{completeness.get('status')!r} ({completeness.get('reason')})"
            )
        ]
    test_phase = completeness.get("phase")
    named = [p for p in receipt["phases"] if p["phase"] == test_phase]
    if len(named) != 1:
        return "unresolved", [
            f"Core's receipt records phase {test_phase!r} {len(named)} time(s), not once"
        ]
    phase = named[0]
    # Core's tests_passed: the measured phase and the final phase must both pass
    # (l9-ci-core tools/analyze_receipt.py _tests_passed).
    final = receipt["phases"][-1]
    for role, judged in (("measured", phase), ("final", final)):
        if judged["status"] == "fail":
            return "not_satisfied", [
                f"Core's receipt reports the {role} phase {judged['phase']!r} failed"
            ]
    for role, judged in (("measured", phase), ("final", final)):
        if judged["status"] != "pass":
            return "unresolved", [
                (
                    f"Core's receipt reports the {role} phase {judged['phase']!r} "
                    f"{judged['status']!r}, not 'pass'"
                )
            ]
    # Core's scope decides only the final phase; an earlier phase always runs whole.
    # A measured final phase must therefore have been selected in full.
    suite = receipt["selected_suite"]
    if (suite["action"] == "nightly") != _test_deferred(binding):
        return "unresolved", [
            (
                f"Core's receipt says the test phase was {suite['action']!r}, and the bound "
                f"log says {'nightly' if _test_deferred(binding) else 'it ran'}"
            )
        ]
    if phase is final and suite["action"] != "full":
        return "unresolved", [
            (
                f"Core's receipt measured the final phase {test_phase!r}, which ran a "
                f"{suite['action']!r} selection, not the full suite"
            )
        ]
    if phase.get("report") is None or phase.get("raw_report") is None:
        return "unresolved", [
            (
                f"phase {test_phase!r} attaches no measuring report: its counts "
                "cannot be checked against the bytes they came from"
            )
        ]
    counts = _ci_field(phase, "counts")
    if not isinstance(counts, dict) or counts.get("status") != "known":
        return "unresolved", [f"the counts of phase {test_phase!r} are not known"]
    if counts["failed"] != 0 or counts["errored"] != 0:
        return "not_satisfied", [
            (
                f"phase {test_phase!r} failed {counts.get('failed')} and errored "
                f"{counts.get('errored')} test(s)"
            )
        ]
    if (
        counts["partial"] is not False
        or counts["skipped"] != 0
        or counts["deselected"] != 0
    ):
        return "unresolved", [
            (
                f"phase {test_phase!r} is partial ({counts.get('partial')}), skipped "
                f"{counts.get('skipped')} and deselected {counts.get('deselected')} test(s): "
                "not every expected test executed and passed"
            )
        ]
    contradictions = []
    if completeness["collected"] != completeness["expected"] - completeness["missing"]:
        contradictions.append(
            f"completeness collected {completeness['collected']} is not expected "
            f"{completeness['expected']} minus missing {completeness['missing']}"
        )
    # completeness.collected counts expected identities found; the phase's collected
    # counts session items, which may hold more (parametrized or extra tests), never
    # fewer.
    if counts["collected"] < completeness["collected"]:
        contradictions.append(
            f"phase collected {counts['collected']} item(s), fewer than the "
            f"{completeness['collected']} expected tests completeness says it collected"
        )
    if counts["executed"] != counts["passed"]:
        contradictions.append(
            f"phase executed {counts['executed']} but passed {counts['passed']} with no "
            "failure, error or skip"
        )
    if counts["passed"] < completeness["collected"]:
        contradictions.append(
            f"phase passed {counts['passed']} test(s), fewer than the "
            f"{completeness['collected']} it is said to have collected"
        )
    if contradictions:
        return "unresolved", [
            "Core's receipt contradicts itself: " + "; ".join(contradictions)
        ]
    # The suite inside Core's expected universe.
    expected_text = contents.get(
        str(_ci_field(receipt, "raw_report", "expected_tests", "file"))
    )
    try:
        expected = json.loads(expected_text) if expected_text is not None else None
    except json.JSONDecodeError:
        expected = None
    if not isinstance(expected, dict) or expected.get("schema") != CORE_EXPECTED_SCHEMA:
        return "unresolved", [
            f"no readable {CORE_EXPECTED_SCHEMA} record in the artifact"
        ]
    expected_shape = _expected_defects(expected)
    if expected_shape:
        return "unresolved", [
            f"the {CORE_EXPECTED_SCHEMA} record is malformed: "
            + "; ".join(expected_shape)
        ]
    if len(set(expected["tests"])) != completeness["expected"]:
        return "unresolved", [
            (
                f"Core's expected set holds {len(set(expected['tests']))} test(s), but the "
                f"receipt says {completeness['expected']}"
            )
        ]
    if expected.get("revision") != binding.get("tested_revision"):
        return "not_satisfied", [
            (
                f"Core's expected set is for {expected.get('revision')!r}, "
                f"not the tested revision {binding.get('tested_revision')!r}"
            )
        ]
    if expected.get("missing"):
        return "unresolved", [
            f"Core's expected set lists missing tests {expected['missing'][:5]}"
        ]
    root = expected.get("root")
    expected_files = {_root_id(root, f) for f in expected["files"]}
    under = sorted(
        t for t in (_root_id(root, t) for t in expected["tests"]) if _under(t, path)
    )
    if not under:
        return "unresolved", [
            (
                f"Core's expected set holds no test under {path}: the suite is outside "
                f"the declared test roots {completeness.get('declared_roots')}"
            )
        ]
    if files is None:
        return "unresolved", [
            f"the candidate's test modules under {path} cannot be listed"
        ]
    outside = sorted(set(files) - expected_files)
    if outside:
        return "unresolved", [
            (
                f"candidate test modules under {path} are outside Core's expected set: "
                f"{outside[:5]}"
            )
        ]
    return "satisfied", [
        (
            f"Core receipt {name} proves the {test_phase} phase collected every one of "
            f"{completeness.get('expected')} expected tests under declared roots "
            f"{completeness.get('declared_roots')} and passed them, {len(under)} under "
            f"{path}, at {binding.get('tested_revision')}"
        )
    ]


def _combine_suite_verdicts(
    report_verdict: tuple[str, list[str]],
    receipt_verdicts: list[tuple[str, list[str]]],
    defects: list[str],
) -> tuple[str, list[str]]:
    """A failure anywhere wins; a defect or a contradicting receipt leaves it unresolved;
    satisfied needs exactly one Core receipt that proves it and nothing against it."""
    every = [report_verdict, *receipt_verdicts]
    failed = [
        r for status, reasons in every if status == "not_satisfied" for r in reasons
    ]
    if failed:
        return "not_satisfied", failed
    if defects:
        return "unresolved", [
            f"the bound run supplied defective evidence: {d}" for d in defects
        ]
    # Absent or merely incomplete legacy reports do not weigh against a receipt; accounts
    # that contradict each other or the bound log do.
    contradictions = [r for r in report_verdict[1] if r.endswith(CI_CONTRADICTORY)]
    if contradictions:
        return "unresolved", contradictions
    satisfied = [v for v in receipt_verdicts if v[0] == "satisfied"]
    if len(receipt_verdicts) == 1 and satisfied:
        return satisfied[0]
    if len(receipt_verdicts) > 1:
        return "unresolved", [
            (
                f"{len(receipt_verdicts)} Core receipts for one run attempt: "
                "the run is not one unambiguous record"
            )
        ]
    reasons = list(report_verdict[1])
    for _, why in receipt_verdicts:
        reasons.extend(why)
    return "unresolved", reasons


def expected_suite_ids(repo: Path, tree: str) -> set[str]:
    """The ids of every test the suite holds at *tree*, listed from that tree's own files.

    This is the test-id universe from outside the report: the tree is unpacked and its
    runner lists the suite (``run_admission_suite.py --list``); no test runs. The caller has
    checked that the runner is main's. Anything that prevents the listing is an InputError.
    """
    packed = subprocess.run(
        ["git", "-C", str(repo), "archive", "--format=tar", tree],
        capture_output=True,
        check=False,
    )
    if packed.returncode != 0:
        raise InputError(
            f"tree {tree} cannot be read: {packed.stderr.decode().strip()}"
        )
    with tempfile.TemporaryDirectory() as tmp:
        try:
            with tarfile.open(fileobj=io.BytesIO(packed.stdout)) as tar:
                tar.extractall(tmp, filter="data")
            done = subprocess.run(
                [sys.executable, str(Path(tmp) / ADMISSION_RUNNER), "--list"],
                cwd=tmp,
                capture_output=True,
                text=True,
                check=False,
                timeout=120,
            )
            ids = json.loads(done.stdout) if done.returncode == 0 else None
        except (
            tarfile.TarError,
            OSError,
            ValueError,
            subprocess.TimeoutExpired,
        ) as exc:
            raise InputError(
                f"the suite at {tree} cannot be listed {_exc(exc)}"
            ) from exc
    if not _is_str_list(ids) or not ids:
        raise InputError(
            f"the suite at {tree} cannot be listed: exit {done.returncode} "
            f"{done.stderr.strip()[-300:]}"
        )
    return set(ids)


def admission_run_verdict(
    repo: Path,
    evidence: dict[str, Any] | None,
    path: str,
    main_revision: str | None,
) -> tuple[str, list[str], dict[str, Any] | None]:
    """Judge one suite from this repository's admission run, when Core's left it out.

    The run is bound to the exact candidate by ci_verification, as Core's is: the tested
    merge of current main and HEAD, the workflow HEAD holds, the one job and step, all green.
    What produced the report must be main's at the tested tree (ADMISSION_PRODUCERS). The
    report must name that revision and tree, and must hold exactly the tests listed from
    that tree (expected_suite_ids), every one passed. So a run that left tests out, or ran
    others, never satisfies.
    Outcomes: satisfied; not_satisfied (a failed test, or another subject); unresolved
    (anything missing, malformed or incomplete).
    """
    import run_admission_suite as runner  # local: a release verdict never needs it

    run_evidence = _ci_field(evidence, "admission_run")
    if not isinstance(run_evidence, dict):
        return (
            "unresolved",
            [
                (
                    "Core left `make validate` to its nightly, and the evidence holds no "
                    f"admission_run ({ADMISSION_RUN['workflow_path']})"
                )
            ],
            None,
        )
    ci = ci_verification(repo, run_evidence, ADMISSION_RUN, main_revision)
    binding = ci.get("binding") or {}
    judged = {k: ci[k] for k in ("status", "reasons", "binding", "requirement")}
    if ci["status"] != "satisfied":
        status = "not_satisfied" if ci["status"] == "failed" else ci["status"]
        return status, [f"the admission run: {r}" for r in ci["reasons"]], judged
    tested, tree = binding["tested_revision"], binding["tested_tree"]
    if binding.get("base_revision") is None:
        return (
            "unresolved",
            ["the admission run did not test the candidate merged with main"],
            judged,
        )
    for producer in ADMISSION_PRODUCERS:
        blobs = [
            run_git(repo, "rev-parse", "--verify", "--quiet", f"{at}:{producer}")
            for at in (main_revision, tree)
        ]
        if any(b.returncode for b in blobs) or blobs[0].stdout != blobs[1].stdout:
            return (
                "unresolved",
                [
                    (
                        f"the candidate changes {producer}, which writes this evidence; land "
                        "that change on its own first"
                    )
                ],
                judged,
            )
    name = f"{ADMISSION_REPORT_ARTIFACT}{binding['run_id']}-{binding['run_attempt']}"
    records = [
        r
        for r in run_evidence.get("test_artifacts") or []
        if _ci_field(r, "artifact", "name") == name
    ]
    if len(records) != 1:
        return (
            "unresolved",
            [
                f"{CI_NOT_EXECUTED}: the admission run has {len(records)} artifacts {name!r}"
            ],
            judged,
        )
    _, files, problem = _artifact_reports(records[0], run_evidence["run"])
    if problem:
        return "unresolved", [problem], judged
    try:
        report = json.loads(dict(files).get(runner.REPORT_FILE, ""))
    except json.JSONDecodeError as exc:
        return (
            "unresolved",
            [f"artifact {name!r} has no readable {runner.REPORT_FILE} {_exc(exc)}"],
            judged,
        )
    tests = _ci_field(report, "tests")
    if (
        _ci_field(report, "schema") != runner.SCHEMA
        or not isinstance(tests, dict)
        or not all(isinstance(v, str) for v in tests.values())
    ):
        return "unresolved", [f"{runner.REPORT_FILE} is not a {runner.SCHEMA}"], judged
    wrong = [
        f"{key} {report.get(key)!r}, tested {want!r}"
        for key, want in (("suite", path), ("revision", tested), ("tree", tree))
        if report.get(key) != want
    ]
    if wrong:
        return "not_satisfied", ["the report is for " + "; ".join(wrong)], judged
    failed = sorted(t for t, o in tests.items() if o not in runner.GOOD)
    if failed:
        return (
            "not_satisfied",
            [f"tests failed in the admission run: {failed[:5]}"],
            judged,
        )
    try:
        expected = expected_suite_ids(repo, tree)
    except InputError as exc:
        return "unresolved", [str(exc)], judged
    missing, extra = sorted(expected - set(tests)), sorted(set(tests) - expected)
    other = sorted(t for t, o in tests.items() if o != "passed")
    problems = [
        f"{len(ids)} test(s) {what}: {ids[:5]}"
        for what, ids in (
            ("of the suite are not in the report", missing),
            ("in the report are not in the suite", extra),
            ("did not pass (skipped or expected to fail)", other),
        )
        if ids
    ]
    if problems:
        return "unresolved", problems, judged
    return (
        "satisfied",
        [
            (
                f"admission run {binding['run_id']} attempt {binding['run_attempt']} passed "
                f"every one of the {len(expected)} tests listed under {path} at {tested}"
            )
        ],
        judged,
    )


def ci_suite_obligations(
    repo: Path, ci: dict[str, Any], evidence: dict[str, Any] | None = None
) -> dict[str, dict[str, Any]]:
    """One obligation per suite in CI_SUITES that exists in the candidate.

    A suite ran and completed only when a structured result artifact of the bound run
    proves it (see _artifact_reports and _suite_verdict). Log text (`log_evidence`) and
    the static `executed_scope` only describe the run or narrow the result; they never
    satisfy it. When Core left `make validate`, where the suite ran, to its nightly, the
    proof is this repository's admission run (admission_run_verdict); a failure or a defect
    in Core's run still counts.
    """
    head = ci["subject"]["commit"]
    scope = (ci.get("binding") or {}).get("executed_scope")
    lines: list[str] | None = None
    if ci["status"] == "satisfied":
        text = _ci_field(evidence, "job_log", "text")
        lines = _log_lines(text) if isinstance(text, str) else None
    out: dict[str, dict[str, Any]] = {}
    for name, path in CI_SUITES.items():
        if run_git(repo, "cat-file", "-e", f"{head}:{path}").returncode != 0:
            continue
        found: dict[str, Any] | None = None
        log: dict[str, Any] | None = None
        admission_run: dict[str, Any] | None = None
        if ci["status"] != "satisfied":
            status, reasons = "unresolved", [f"the CI obligation is {ci['status']}"]
        else:
            found = suite_artifact_evidence(evidence, path)
            log = suite_run_evidence(lines, path) if lines else None
            suite_files = _suite_files(repo, head, path)
            receipts = [
                core_receipt_verdict(entry, ci, path, suite_files)
                for entry in found["core_receipts"]
            ]
            found["core_receipt_verdicts"] = [
                {"artifact": e["artifact"].get("name"), "status": v[0], "reasons": v[1]}
                for e, v in zip(found["core_receipts"], receipts, strict=True)
            ]
            found["core_receipts"] = [e["artifact"] for e in found["core_receipts"]]
            if receipts:
                status, reasons = _combine_suite_verdicts(
                    _suite_verdict(path, found, log, suite_files),
                    receipts,
                    found["defects"],
                )
            else:
                status, reasons = _suite_verdict(path, found, log, suite_files)
            if (
                _validate_deferred(ci["binding"])
                and status == "unresolved"
                and not found["defects"]
                and not any(r.endswith(CI_CONTRADICTORY) for r in reasons)
            ):
                status, reasons, admission_run = admission_run_verdict(
                    repo, evidence, path, ci["subject"]["main_revision"]
                )
        out[name] = {
            "suite": path,
            "status": status,
            "reasons": reasons,
            "artifact_evidence": found,
            "log_evidence": log,
            "executed_scope": scope,
            "admission_run": admission_run,
        }
    return out


def _ci_receipt(result: dict[str, Any]) -> dict[str, Any]:
    """The outcome in the l9.receipt/validation@1 shape (semantics/receipt_catalog.yaml).

    Evidence only: it grants no authority, and a verifier re-derives it from the records.
    """
    binding = result.get("binding") or {}
    status = result["status"]
    req = result["requirement"]
    receipt: dict[str, Any] = {
        "receipt_type": CI_RECEIPT_TYPE,
        "receipt_identity": (
            f"ci:{REPOSITORY}/run/{binding['run_id']}/attempt/{binding['run_attempt']}"
            f"/job/{binding.get('job_id')}"
            if binding
            else None
        ),
        "exact_subject_ref": {
            "candidate_commit": result["subject"]["commit"],
            "candidate_tree": result["subject"]["tree"],
            "tested_revision": binding.get("tested_revision"),
            "tested_tree": binding.get("tested_tree"),
            "base_revision": binding.get("base_revision"),
            "event": binding.get("event"),
        },
        # The commands are recipe or step text (executed_scope): the claim is that the run
        # passed, never that each named command ran.
        "claim": (
            "the CI run passed for the exact candidate; the text it ran through (a command "
            "under a shell condition may not have run, and no suite is proven by it): "
            f"{(binding.get('executed_scope') or {}).get('commands')}"
        ),
        "governing_coordinates": {
            "workflow_repository": binding.get("workflow_repository"),
            "workflow_path": binding.get("workflow_path"),
            "workflow_sha": binding.get("workflow_sha"),
            "workflow_blob": binding.get("workflow_blob"),
            "required_job": req["job"],
            "required_step": req["step"],
            "test_scope": binding.get("test_scope"),
            "test_scope_digest": binding.get("test_scope_digest"),
            "executed_scope": binding.get("executed_scope"),
        },
        "observation_or_outcome": {"obligation": status, "reasons": result["reasons"]},
        "verification_basis": {
            "run_id": binding.get("run_id"),
            "run_attempt": binding.get("run_attempt"),
            "job_id": binding.get("job_id"),
            "conclusions": binding.get("conclusions"),
            "log_sha256": binding.get("log_sha256"),
            "recorded": result["recorded"],
        },
        "producer_identity": "check_admission_closure.py ci_verification",
        "candidate_ref": result["subject"]["commit"],
        "candidate_digest": result["subject"]["tree"],
        "validator_or_solver_ref": binding.get("workflow_path"),
        "validator_or_solver_version": binding.get("workflow_sha"),
        "validation_profile_or_ruleset_digest": digest(req),
        "applicable_constraint_refs": [f"make {_attested_target(binding)}"],
        # error_taxonomy.result_domains.validation; evidence for another subject or workflow
        # is no evaluation of this candidate, so it stays UNKNOWN.
        "result": {"satisfied": "PASS", "failed": "FAIL"}.get(status, "UNKNOWN"),
        "evidence": result["reasons"],
    }
    receipt["receipt_digest"] = digest(receipt)
    return receipt


def version_integrity(
    head: Tree, base: Tree | None, subject: dict[str, list[str]]
) -> list[str]:
    """An admitted profile version is immutable (PROJECTION-013): a change needs `@N+1`."""
    if base is None:
        return []
    gaps: list[str] = []
    for kind, ledger, key in (
        ("projection_profiles", "projection_profiles.yaml", "projection_profiles"),
        ("composition_profiles", "composition_profiles.yaml", "profiles"),
    ):
        admitted = {
            p.get("id"): p
            for p in base.yaml_or_empty(f"semantics/{ledger}").get(key) or []
            if isinstance(p, dict)
        }
        current = {
            p.get("id"): p
            for p in head.yaml_or_empty(f"semantics/{ledger}").get(key) or []
            if isinstance(p, dict)
        }
        for ref in subject[kind]:
            if (
                ref in admitted
                and ref in current
                and digest(admitted[ref]) != digest(current[ref])
            ):
                gaps.append(
                    f"{kind} {ref}: admitted at {base.label()} and edited in place; "
                    "an existing version is immutable (PROJECTION-013), register @N+1"
                )
    return gaps


def evaluate(
    repo: Path,
    subject: dict[str, list[str]],
    main_ref: str,
    compiler_src: Path | None = None,
    output_root: Path | None = None,
    compiler_revision: str | None = None,
    admitted_base_version: str | None = None,
    ci_evidence: dict[str, Any] | None = None,
    ci_requirement: dict[str, Any] | None = None,
) -> dict[str, Any]:
    import discover_admission_subject as discover  # local: it imports this module

    head = Tree(repo)
    main_tree = Tree(repo, main_ref)
    main_revision = main_tree.ref
    report: dict[str, Any] = {
        "schema": REPORT_SCHEMA,
        "repository": REPOSITORY,
        "head": git_out(repo, "rev-parse", "HEAD"),
        "main_ref": main_ref,
        "main_revision": main_revision,
        "subject": subject,
    }
    base = (
        discover.named_admitted_base(repo, main_tree, admitted_base_version)
        if admitted_base_version is not None
        else discover.admitted_base(repo, main_tree)
    )
    report["admitted_base"] = {k: v for k, v in base.items() if k != "tree"}
    reg = registration(head, subject)
    reg["gaps"] += version_integrity(head, base.get("tree"), subject)
    reg["status"] = "pass" if not reg["gaps"] else "fail"
    report["registration"] = {
        "status": reg["status"],
        "gaps": reg["gaps"],
        "unresolvable_declarations": reg["unresolvable_declarations"],
    }
    verdict = "INCOMPLETE"
    if reg["status"] == "pass":
        verdict = "REGISTERED"
        # Two separate obligations, each reported on its own: targeted local validation
        # (run here) and the full suite (verified from CI evidence, never run here).
        report["validator"] = run_validator(repo)
        report["make"] = run_make_gates(repo)
        report["local_validation"] = {
            "status": "pass"
            if report["validator"]["status"] == "pass"
            and report["make"]["status"] == "pass"
            else "fail",
            "gates": ["validate-semantics.py", *(f"make {t}" for t in MAKE_GATES)],
        }
        report["ci_verification"] = ci_verification(
            repo, ci_evidence, ci_requirement, main_revision
        )
        versions = release_versions(head)
        if not versions:
            raise InputError(f"no release directory under {RELEASES}")
        highest = versions[-1]
        coverage = release_coverage(head, highest, subject_files(head, subject))
        inventory = release_inventory(head, highest)
        sequence = release_sequence(head, main_tree)
        report["release"] = {
            "version": highest,
            "release_status": release_status(head, highest),
            "status": "pass"
            if all(x["status"] == "pass" for x in (coverage, inventory, sequence))
            else "fail",
            "gaps": coverage["gaps"] + inventory["gaps"] + sequence["gaps"],
            "inventory": {k: v for k, v in inventory.items() if k != "gaps"},
            "sequence": {k: v for k, v in sequence.items() if k != "gaps"},
        }
        report["ci_suite_obligations"] = ci_suite_obligations(
            repo, report["ci_verification"], ci_evidence
        )
        qualified = (
            report["local_validation"]["status"] == "pass"
            and report["ci_verification"]["status"] == "satisfied"
            and all(
                s["status"] == "satisfied"
                for s in report["ci_suite_obligations"].values()
            )
            and report["release"]["status"] == "pass"
        )
        report["unresolved_obligations"] = [
            name
            for name in ("ci_verification",)
            if report[name]["status"] == "unresolved"
        ] + [
            f"ci_suite:{name}"
            for name, s in report["ci_suite_obligations"].items()
            if s["status"] == "unresolved"
        ]
        report["admission"] = admission(repo, main_ref, subject, reg["records"])
        if qualified and report["admission"]["status"] == "pass":
            verdict = "ADMITTED"
        elif qualified:
            # Not admitted: the subject must be the complete, closed change since the
            # admitted base before an owner can be asked to decide it.
            report["scope"] = discover.scope_check(
                discover.discover(repo, base.get("tree"), head), subject
            )
            if report["scope"]["status"] == "pass":
                verdict = "RELEASED_CANDIDATE"
    if compiler_src is not None:
        if output_root is None:
            raise InputError("--compiler-src needs --output-root")
        report["downstream"] = downstream(
            repo, compiler_src, output_root, subject, compiler_revision
        )
        report["downstream"]["head_is_main"] = report["head"] == main_revision
        if (
            verdict == "ADMITTED"
            and report["downstream"]["status"] == "pass"
            and report["downstream"]["head_is_main"]
        ):
            verdict = "DOWNSTREAM_USABLE"
    report["verdict"] = verdict
    return report


def consumer_report(root: Path, checkout: Path, extra: list[str]) -> dict[str, Any]:
    """Run one consumer's own reconcile entry point (read-only) and return its report.

    The consumer's interpreter when it carries one (``.venv``), else this one. Anything but
    one JSON report of the consumer schema is ``{"status": "UNRESOLVED", "reason": ...}``:
    an unreadable consumer is Unknown, never current.
    """
    entry = root / CONSUMER_ENTRYPOINT
    if not entry.is_file():
        return {"status": "UNRESOLVED", "reason": f"{entry} is absent"}
    python = root / ".venv" / "bin" / "python"
    command = [
        str(python) if python.is_file() else sys.executable,
        str(entry),
        "--authority-root",
        str(checkout),
        *extra,
    ]
    try:
        done = subprocess.run(
            command,
            capture_output=True,
            text=True,
            check=False,
            timeout=CONSUMER_TIMEOUT_S,
            cwd=root,
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return {"status": "UNRESOLVED", "reason": f"{type(exc).__name__}: {exc}"}
    try:
        report = json.loads(done.stdout)
    except ValueError:
        report = None
    if not isinstance(report, dict) or report.get("schema") != CONSUMER_REPORT_SCHEMA:
        return {
            "status": "UNRESOLVED",
            "reason": f"exit {done.returncode}: no {CONSUMER_REPORT_SCHEMA} report",
        }
    return report


def _consumer_gaps(name: str, found: dict[str, Any], head: dict[str, Any]) -> list[str]:
    """Why consumer *name* is not activated on the admitted *head*; empty when it is."""
    if found.get("status") in ("UNRESOLVED", "REFUSED"):
        return [f"{name}: {found['status']}: {found.get('reason')}"]
    target = found.get("target") if isinstance(found.get("target"), dict) else {}
    bundles = found.get("bundles") if isinstance(found.get("bundles"), list) else None
    activation = (
        found.get("activation") if isinstance(found.get("activation"), dict) else {}
    )
    modes, bindings = activation.get("modes"), activation.get("bindings")
    if bundles is None or not isinstance(modes, dict) or not isinstance(bindings, dict):
        return [f"{name}: the report carries no bundles or no activation section"]
    gaps: list[str] = []
    if target.get("admitted_release") != head["release"] or not target.get(
        "is_admitted_head"
    ):
        gaps.append(
            f"{name}: bound to {target.get('admitted_release')}, not the admitted "
            f"head {head['release']}"
        )
    pending = sorted(
        {*head.get("activation_pending", []), *(target.get("activation_pending") or [])}
    )
    if pending:
        gaps.append(f"{name}: activation pending for {', '.join(pending)}")
    gaps += [
        f"{name}: {b.get('output')} is {b.get('status')}"
        for b in bundles
        if not isinstance(b, dict) or b.get("status") != "CURRENT"
    ]
    gaps += [
        f"{name}: binding {ref} is {(v or {}).get('status')}"
        for ref, v in sorted(bindings.items())
        if not isinstance(v, dict) or v.get("status") != "ADMITTED_AND_CURRENT"
    ]
    gaps += [
        f"{name}: mode {mode} cannot load"
        for mode, v in sorted(modes.items())
        if not isinstance(v, dict) or v.get("loadable") is not True
    ]
    return gaps


def apply_consumers(
    report: dict[str, Any],
    consumers: dict[str, Path],
    repo: Path,
    main_ref: str,
    *,
    run: Callable[[Path, Path, list[str]], dict[str, Any]] = consumer_report,
    head_of: Callable[[Path, str], dict[str, Any]] | None = None,
) -> dict[str, Any]:
    """Fold each consumer's own verdict into *report*. Observational: nothing is repaired.

    Below ADMITTED this is the pre-admission impact report at the candidate HEAD. At the
    producer's top rung it is the activation rung: the verdict becomes
    OPERATIONALLY_ACTIVATED only when no consumer reports a gap.
    """
    verdict = report["verdict"]
    if LADDER.index(verdict) < LADDER.index("ADMITTED"):
        impact: dict[str, Any] = {}
        for name, root in sorted(consumers.items()):
            found = run(root, repo, ["--candidate", "--target", report["head"]])
            bundles = (
                found.get("bundles") if isinstance(found.get("bundles"), list) else []
            )
            unknown = found.get("status") in ("UNRESOLVED", "REFUSED") or any(
                b.get("status") == "UNRESOLVED" for b in bundles if isinstance(b, dict)
            )
            impact[name] = {
                "status": "unresolved" if unknown else "reported",
                "authority": "none: a rehearsal against an unadmitted HEAD",
                "reason": found.get("reason"),
                "not_current": {
                    b["output"]: {
                        "status": b["status"],
                        "reasons": b.get("reasons", []),
                    }
                    for b in bundles
                    if isinstance(b, dict) and b.get("status") != "CURRENT"
                },
                "affected_modes": found.get("affected_modes", {}),
            }
            if unknown:
                report.setdefault("unresolved_obligations", []).append(
                    f"consumer_impact:{name}"
                )
                if LADDER.index(report["verdict"]) > LADDER.index("REGISTERED"):
                    report["verdict"] = "REGISTERED"
        report["consumer_impact"] = impact
        return report
    downstream_status = (report.get("downstream") or {}).get("status")
    qualified = verdict == "DOWNSTREAM_USABLE" or (
        verdict == "ADMITTED" and downstream_status == "not_applicable"
    )
    head = (head_of or admitted_head)(repo, main_ref)
    gaps: list[str] = []
    reports: dict[str, Any] = {}
    for name, root in sorted(consumers.items()):
        found = run(root, repo, ["--verify"])
        found_gaps = _consumer_gaps(name, found, head)
        reports[name] = {
            "status": "activated" if not found_gaps else "not_activated",
            "target": found.get("target"),
            "modes": (found.get("activation") or {}).get("modes"),
        }
        gaps += found_gaps
    report["consumer_activation"] = {
        "status": "pass" if not gaps else "fail",
        "admitted_head": head,
        "producer_qualified": qualified,
        "consumers": reports,
        "gaps": gaps,
    }
    if qualified and not gaps and consumers:
        report["verdict"] = "OPERATIONALLY_ACTIVATED"
    return report


def _consumers(values: list[str]) -> dict[str, Path]:
    parsed: dict[str, Path] = {}
    for value in values:
        name, sep, root = value.partition("=")
        if not sep or not name or not root or name in parsed:
            raise InputError(
                f"--consumer takes one NAME=CHECKOUT per consumer, got {value!r}"
            )
        parsed[name] = Path(root).resolve()
    return parsed


@reuse_invocation
def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--subject", type=Path, required=True)
    parser.add_argument("--require", choices=sorted(REQUIRE), default="admitted")
    parser.add_argument("--main-ref", default="origin/main")
    parser.add_argument("--compiler-src", type=Path)
    parser.add_argument("--output-root", type=Path)
    parser.add_argument("--compiler-revision")
    parser.add_argument(
        "--ci-evidence",
        type=Path,
        metavar="FILE",
        help=f"{CI_EVIDENCE_SCHEMA}: GitHub's records of the full-suite run for HEAD",
    )
    parser.add_argument(
        "--ci-workflow-repository",
        help="repository of the required workflow (default "
        f"{CI_DEFAULT_REQUIREMENT['workflow_repository']})",
    )
    parser.add_argument(
        "--ci-workflow-path",
        help=f"required workflow path (default {CI_DEFAULT_REQUIREMENT['workflow_path']})",
    )
    parser.add_argument(
        "--ci-workflow-blob", help="git blob SHA of the required workflow definition"
    )
    parser.add_argument(
        "--ci-job",
        help=f"required job name (default {CI_DEFAULT_REQUIREMENT['job']!r})",
    )
    parser.add_argument(
        "--ci-step",
        help=f"required step name (default {CI_DEFAULT_REQUIREMENT['step']!r})",
    )
    parser.add_argument(
        "--admitted-base",
        metavar="VERSION",
        help="measure scope from this ADMITTED release; its evidence gaps are reported",
    )
    parser.add_argument(
        "--consumer",
        action="append",
        default=[],
        metavar="NAME=CHECKOUT",
        help=f"a consumer checkout whose {CONSUMER_ENTRYPOINT} reports impact and activation",
    )
    args = parser.parse_args(argv)
    try:
        if args.require == "downstream" and args.compiler_src is None:
            raise InputError("--require downstream needs --compiler-src")
        consumers = _consumers(args.consumer)
        if args.require == "activated" and not consumers:
            raise InputError("--require activated needs at least one --consumer")
        repo = args.checkout.resolve()
        top = run_git(repo, "rev-parse", "--show-toplevel")
        if top.returncode != 0 or top.stdout.strip() != str(repo):
            raise InputError(f"{repo} is not the top of a git checkout")
        report = evaluate(
            repo,
            load_subject(args.subject),
            args.main_ref,
            args.compiler_src.resolve() if args.compiler_src else None,
            args.output_root.resolve() if args.output_root else None,
            args.compiler_revision,
            args.admitted_base,
            load_ci_evidence(args.ci_evidence) if args.ci_evidence else None,
            {
                "workflow_repository": args.ci_workflow_repository,
                "workflow_path": args.ci_workflow_path,
                "workflow_blob": args.ci_workflow_blob,
                "job": args.ci_job,
                "step": args.ci_step,
            },
        )
        if consumers:
            report = apply_consumers(report, consumers, repo, args.main_ref)
    except InputError as exc:
        print(
            json.dumps(
                {"schema": REPORT_SCHEMA, "verdict": "UNRESOLVED", "reason": str(exc)}
            )
        )
        return 2
    print(json.dumps(report, indent=2, sort_keys=True))
    reached = LADDER.index(report["verdict"]) >= LADDER.index(REQUIRE[args.require])
    if (
        args.require == "downstream"
        and report["verdict"] == "OPERATIONALLY_ACTIVATED"
        and (report.get("downstream") or {}).get("status") != "pass"
    ):
        # A subject with no profile reaches activation without a producer run; that never
        # satisfies a request for the producer rung itself.
        reached = False
    if reached:
        return 0
    # The rung was not reached because an obligation is unknown, not because it failed:
    # that is UNRESOLVED (exit 2), never a definite "not reached" and never a pass.
    return 2 if report.get("unresolved_obligations") else 1


if __name__ == "__main__":
    # discover_admission_subject and verify_admission_evidence import this module by name.
    # Run as a script, that import would load a second copy whose InputError is a different
    # class, which `except InputError` in main() would miss (F-284-1). Register this
    # __main__ module under its import name so they share one InputError.
    sys.modules.setdefault("check_admission_closure", sys.modules[__name__])
    sys.exit(main())
