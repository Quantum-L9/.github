"""Candidate-only (PENDING ADMISSION) compiler rehearsal of the v3.55.0 cumulative subject.

Mirrors check_admission_closure.downstream() exactly (two _produce runs, verify_outputs on
run-1, compare_runs) with one change: every gated projection subcommand
(projection-coordinates, project, compose, verify-projection) is invoked with the
sanctioned --pending-admission-gate value. The authority and compiler are not modified;
the wrap is in-memory. Output is labelled pending admission and claims no admission.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

AUTH = Path(sys.argv[1]).resolve()
ENG = Path(sys.argv[2]).resolve()
OUT = Path(sys.argv[3]).resolve()
SUBJECT = AUTH / "docs/candidates/v3.55.0-cumulative-admission/subject.json"
GATE = "l9.semantic-compiler.gate/membership-closure-pending-foundation-admission@1"
GATED = {"projection-coordinates", "project", "compose", "verify-projection"}

sys.path.insert(0, str(AUTH / ".claude/skills/l9-projection-admission/scripts"))
import check_admission_closure as cac
import verify_admission_evidence as evidence

_orig = cac._compiler
CALLS: list[dict] = []
PHASE = {"name": "setup"}


def _gated_compiler(compiler_src, args):
    argv = list(args)
    if argv and argv[0] in GATED:
        argv += ["--pending-admission-gate", GATE]
    done = _orig(compiler_src, argv)
    n = len(CALLS)
    logdir = OUT / "logs" / PHASE["name"]
    logdir.mkdir(parents=True, exist_ok=True)
    stem = f"{n:03d}-{argv[0]}"
    (logdir / f"{stem}.stdout.yaml").write_text(done.stdout, encoding="utf-8")
    (logdir / f"{stem}.stderr.txt").write_text(done.stderr, encoding="utf-8")
    CALLS.append(
        {
            "phase": PHASE["name"],
            "n": n,
            "argv": ["python", "-m", "l9_semantic_compiler", *argv],
            "exit": done.returncode,
            "stdout_log": str((logdir / f"{stem}.stdout.yaml").relative_to(OUT)),
        }
    )
    return done


cac._compiler = _gated_compiler


def raw(argv):
    """Direct CLI call (no gate injection) for CLI-level negative controls."""
    import os

    env = dict(os.environ, PYTHONPATH=str(ENG / "src"))
    return subprocess.run(
        [sys.executable, "-m", "l9_semantic_compiler", *argv],
        capture_output=True,
        text=True,
        env=env,
        check=False,
    )


def main() -> int:
    subject = cac.load_subject(SUBJECT)
    revision = cac.git_out(AUTH, "rev-parse", "HEAD")
    sem_tree = cac.git_out(AUTH, "rev-parse", "HEAD:semantics")
    compiler = cac.compiler_identity(ENG, None)
    auth_dirty = cac.git_out(AUTH, "status", "--porcelain", "--untracked-files=no")
    for run in ("run-1", "run-2"):
        if (OUT / run).exists():
            shutil.rmtree(OUT / run)
    PHASE["name"] = "run-1"
    first = cac._produce(AUTH, ENG, OUT / "run-1", subject, revision)
    PHASE["name"] = "run-2"
    second = cac._produce(AUTH, ENG, OUT / "run-2", subject, revision)
    PHASE["name"] = "verify-run-1"
    try:
        verification = evidence.verify_outputs(
            cac.Tree(AUTH), revision, ENG, subject, first
        )
    except Exception as exc:  # recorded, not hidden
        verification = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
    PHASE["name"] = "verify-run-2"
    try:
        verification2 = evidence.verify_outputs(
            cac.Tree(AUTH), revision, ENG, subject, second
        )
    except Exception as exc:
        verification2 = {"status": "error", "error": f"{type(exc).__name__}: {exc}"}
    replay = evidence.compare_runs(OUT / "run-1", OUT / "run-2")

    # Compiler-side verify-projection (gated) over every run-1 artifact.
    PHASE["name"] = "compiler-verify"
    compiler_verify = {}
    arts = [a for o in first["projections"].values() for a in o.get("artifacts", [])]
    arts += [a for o in first["compositions"].values() for a in o.get("artifacts", [])]
    for a in arts:
        if a.get("path"):
            d = cac._compiler(
                ENG,
                [
                    "verify-projection",
                    "--authority-root",
                    str(AUTH),
                    "--revision",
                    revision,
                    "--repository",
                    cac.REPOSITORY,
                    "--artifact",
                    a["path"],
                ],
            )
            compiler_verify[a["ref"]] = {
                "exit": d.returncode,
                "result": (cac._mapping(d.stdout, "verify") or {}).get("result")
                if d.stdout.strip()
                else None,
            }

    # CLI-level negative controls (direct, no wrap).
    neg = {}
    negdir = OUT / "logs" / "negative-controls"
    negdir.mkdir(parents=True, exist_ok=True)

    def ctl(name, argv, expect):
        d = raw(argv)
        (negdir / f"{name}.stdout.yaml").write_text(d.stdout, encoding="utf-8")
        (negdir / f"{name}.stderr.txt").write_text(d.stderr, encoding="utf-8")
        text = d.stdout + d.stderr
        code = None
        for line in d.stdout.splitlines():
            s = line.strip()
            if s.startswith("error_code:") or s.startswith("typed_failure:"):
                code = s.split(":", 1)[1].strip()
                break
        neg[name] = {
            "argv": ["python", "-m", "l9_semantic_compiler", *argv],
            "exit": d.returncode,
            "error_code": code,
            "expected": expect,
            "rejected": d.returncode != 0 and (expect in text),
        }

    base = [
        "--authority-root",
        str(AUTH),
        "--revision",
        revision,
        "--repository",
        cac.REPOSITORY,
    ]
    for ref in subject["projection_profiles"]:
        short = ref.split("/")[-1].replace("@", "_v")
        ctl(
            f"no-gate-coordinates-{short}",
            ["projection-coordinates", *base, "--profile", ref],
            "UNKNOWN_SEMANTIC_OPERATOR",
        )
        ctl(
            f"wrong-gate-value-{short}",
            [
                "projection-coordinates",
                *base,
                "--profile",
                ref,
                "--pending-admission-gate",
                "l9.semantic-compiler.gate/not-a-gate@1",
            ],
            "",
        )
        req = (
            OUT
            / "run-1"
            / "requests"
            / (ref.replace("/", "_").replace("@", "_") + ".project.yaml")
        )
        reqs = sorted((OUT / "run-1" / "requests").glob("*.project.yaml"))
        match = [r for r in reqs if short.split("_v")[0] in r.name and "_2." in r.name]
        if match:
            ctl(
                f"no-gate-project-{short}",
                ["project", str(match[0])],
                "UNKNOWN_SEMANTIC_OPERATOR",
            )
    for a in arts[:]:
        if a.get("path") and "#" in a["ref"] and "compose" not in a["ref"]:
            ctl(
                "no-gate-verify-projection-first-artifact",
                ["verify-projection", *base, "--artifact", a["path"]],
                "UNKNOWN_SEMANTIC_OPERATOR",
            )
            # tampered artifact (copy, payload scalar altered, not resealed)
            doc = json.loads(Path(a["path"]).read_text())
            evidence._alter_first_scalar(doc.get("payload"))
            tp = negdir / "tampered-artifact.json"
            tp.write_text(json.dumps(doc, sort_keys=True, indent=2))
            ctl(
                "tampered-artifact-verify-projection-gated",
                [
                    "verify-projection",
                    *base,
                    "--artifact",
                    str(tp),
                    "--pending-admission-gate",
                    GATE,
                ],
                "",
            )
            break
    # Wrong gate value is "rejected" when exit != 0 (any typed refusal).
    for k, v in neg.items():
        if v["expected"] == "":
            v["expected"] = "non-zero exit (typed refusal or fail)"
            v["rejected"] = v["exit"] != 0

    summary = {
        "label": "PENDING ADMISSION - candidate-only rehearsal; not admission, not qualification",
        "gate": GATE,
        "authority": {
            "repository": cac.REPOSITORY,
            "root": str(AUTH),
            "revision": revision,
            "semantics_tree": sem_tree,
            "tracked_changes": bool(auth_dirty),
        },
        "compiler": compiler,
        "subject": subject,
        "run_1": first,
        "run_2_status": second["status"],
        "run_2": second,
        "verification_run_1": verification,
        "verification_run_2": verification2,
        "deterministic_replay": replay,
        "compiler_verify_projection": compiler_verify,
        "cli_negative_controls": neg,
        "calls": CALLS,
    }
    (OUT / "rehearsal.json").write_text(
        json.dumps(summary, indent=2, sort_keys=True, default=str) + "\n"
    )
    print(json.dumps({k: summary[k] for k in ("run_2_status",)}, indent=1))
    print(
        "run1",
        first["status"],
        "verify",
        verification.get("status"),
        "replay",
        replay["status"],
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
