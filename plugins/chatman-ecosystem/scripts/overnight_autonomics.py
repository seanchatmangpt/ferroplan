#!/usr/bin/env python3
"""Bounded overnight autonomics loop: ferroplan/ggen produce real evidence,
wasm4pm mines it.

Real, verified state as of tonight's exploration (not assumed):

- ferroplan, ggen: clean working trees, real builds/agents verified tonight.
  Real evidence *producers* -- ferroplan's dogfood ledger (`loop.py`) and
  MuStar/Gemma agent runs already emit real OCEL 2.0 logs
  (`plugins/chatman-ecosystem/logs/*.ocel.json`); ggen's self-play engine
  emits real BLAKE3-receipted reports.
- wasm4pm: clean tree, `cargo check --workspace` passes, and -- confirmed by
  direct test tonight, not assumed -- its real `wpm mining discover --algo
  ocdfg` command genuinely parses OCEL 2.0 JSON and discovers a real
  directly-follows graph (tested against tonight's own
  `mustar-21947.ocel.json`: correctly recovered
  `loop_started -> plan_generated -> execute_attempt -> loop_finished`).
  This is the one repo mature and generic enough to be a real *evidence
  consumer* tonight -- exactly the boundary ggen's own README draws
  ("ggen emits process evidence... conformance/discovery belongs to
  wasm4pm"), closed for real instead of just documented.
- unibit: previously targeted `~/unibit-overnight-worktree`, which does not
  currently exist on disk and conflicts with zero-worktree trunk-only doctrine.
  The loop must fail closed (standing `BLOCKED`, exit non-zero) rather than
  silently skipping missing repos or binaries.
- dteam (dirty tree, depends on sibling ../unibit crates directly), mfw
  (workspace does not currently build -- missing external
  `/Users/sac/bcinr/...` sibling dependency -- and is mid-aggregation of
  multiple agent branches): substantial real in-flight work that is not
  this session's, or a build that's already broken for reasons unrelated to
  this loop. Read-only diagnostics only here -- no build, no test, no
  generation, nothing that could collide with that work or misattribute a
  pre-existing failure to this loop.

Every cycle:
1. A real, cheap, read-only health snapshot for every repo (git status,
   git log -1) -- safe everywhere, mutates nothing.
2. Evidence production: ferroplan runs a real single-planner benchmark
   (`planner_benchmark.py run --sample-size 3`) -- real `solve` calls over
   real corpus problems, scored by real independent VAL verification, not a
   self-report -- and ggen runs a real `self-play doctor`. Both are real;
   neither writes back to the repos beyond the OCEL/receipt logs they
   already produce. A `produce`-role repo with a dirty tree is an ANDON
   stop (loud, non-zero exit), not a silent skip -- see andon logic in
   `run_cycle`.
3. Evidence consumption (wasm4pm, the only real "import" target tonight):
   `wpm mining discover --algo ocdfg` against every OCEL log produced so
   far, writing the real discovered directly-follows graph to this cycle's
   report -- genuine process-mining self-observability over the agent
   loop's own operational history, not a synthetic exercise.

Nothing here commits or pushes to any of the six repos. Bounded by
`--max-cycles` and `--max-hours`, whichever comes first. Writes one
timestamped Markdown report per cycle plus a running summary.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SCRIPTS_DIR = Path(__file__).resolve().parent
REPORT_DIR = SCRIPTS_DIR.parent / "logs" / "overnight"

REPOS: dict[str, dict[str, Any]] = {
    "ferroplan": {"path": Path.home() / "ferroplan", "role": "produce"},
    "ggen": {"path": Path.home() / "ggen", "role": "produce"},
    "wasm4pm": {"path": Path.home() / "wasm4pm", "role": "consume"},
    "unibit": {"path": Path.home() / "unibit-overnight-worktree", "role": "finish"},
    "dteam": {"path": Path.home() / "dteam", "role": "observe"},
    "mfw": {"path": Path.home() / "mfw", "role": "observe"},
}

OCEL_LOG_DIR = REPOS["ferroplan"]["path"] / "plugins" / "chatman-ecosystem" / "logs"
WPM_BIN = REPOS["wasm4pm"]["path"] / "target" / "debug" / "wpm"


def run(cmd: list[str], *, cwd: Path, timeout: int) -> dict[str, Any]:
    try:
        result = subprocess.run(
            cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout
        )
        return {
            "cmd": " ".join(cmd),
            "ok": result.returncode == 0,
            "returncode": result.returncode,
            "stdout": result.stdout[-4000:],
            "stderr": result.stderr[-2000:],
            "timed_out": False,
        }
    except subprocess.TimeoutExpired:
        return {
            "cmd": " ".join(cmd),
            "ok": False,
            "timed_out": True,
            "returncode": None,
            "error": f"timed out after {timeout}s",
            "stdout": "",
            "stderr": "",
        }
    except OSError as error:
        return {
            "cmd": " ".join(cmd),
            "ok": False,
            "timed_out": False,
            "error": str(error),
            "returncode": None,
            "stdout": "",
            "stderr": "",
        }


def snapshot(name: str, path: Path) -> dict[str, Any]:
    if not path.exists():
        return {"repo": name, "exists": False, "dirty": None, "porcelain_ok": False}
    git_status = run(["git", "status", "--short"], cwd=path, timeout=30)
    git_log = run(["git", "log", "-1", "--oneline"], cwd=path, timeout=15)
    porcelain = run(["git", "status", "--porcelain"], cwd=path, timeout=30)
    porcelain_ok = bool(porcelain.get("ok"))
    dirty: bool | None = (
        bool(porcelain.get("stdout", "").strip()) if porcelain_ok else None
    )
    return {
        "repo": name,
        "exists": True,
        "git_status": git_status,
        "git_log": git_log,
        "git_porcelain": _truncate(porcelain),
        "porcelain_ok": porcelain_ok,
        "dirty": dirty,
    }


def produce_ferroplan(path: Path, cycle_dir: Path) -> dict[str, Any]:
    """ferroplan's real "produce" substance: a single-planner benchmark run
    scored by real, independent VAL verification (plugins/chatman-ecosystem/
    scripts/planner_benchmark.py), not a synthetic one-off Python function
    task. Replaces the earlier MuStar-ledger-summary busywork -- this is what
    actually gives the produce role something real to do every cycle."""
    ocel_path = cycle_dir / "planner_benchmark.ocel.json"
    result = run(
        [
            sys.executable, str(SCRIPTS_DIR / "planner_benchmark.py"), "run",
            "--sample-size", "3", "--ocel", str(ocel_path),
        ],
        cwd=path, timeout=240,
    )
    ok = bool(result.get("ok"))
    if ok:
        (cycle_dir / "planner_benchmark_output.json").write_text(result.get("stdout", ""))
    return {
        "action": "planner_benchmark.py run --sample-size 3 (real VAL-scored solve)",
        "ok": ok,
        "standing": "UNKNOWN" if ok else "BUILD_BROKEN",
        "ocel_log": str(ocel_path),
        "result_summary": _truncate(result),
    }


def produce_ggen(path: Path, cycle_dir: Path) -> dict[str, Any]:
    bin_path = path / "crates" / "ggen-architecture" / "target" / "debug" / "ggen-architecture"
    if not bin_path.exists():
        return {
            "action": "ggen-architecture self-play doctor",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"binary not found: {bin_path}",
        }
    result = run([str(bin_path), "self-play", "doctor", "--json"], cwd=path, timeout=60)
    ok = bool(result.get("ok"))
    if ok:
        (cycle_dir / "self_play_doctor.json").write_text(result.get("stdout", ""))
    return {
        "action": "ggen-architecture self-play doctor",
        "ok": ok,
        "standing": "UNKNOWN" if ok else "BUILD_BROKEN",
        "result_summary": _truncate(result),
    }


def finish_unibit(cycle_dir: Path) -> dict[str, Any]:
    """Let Gemma actually diagnose and fix unibit's build for real, one
    bounded cycle at a time -- see finish_unibit.py's own module docstring."""
    result = run(
        [sys.executable, str(SCRIPTS_DIR / "finish_unibit.py"), "cycle", "--max-attempts", "2"],
        cwd=SCRIPTS_DIR, timeout=450,
    )
    ok = bool(result.get("ok"))
    if ok:
        (cycle_dir / "finish_unibit.json").write_text(result.get("stdout", ""))
    return {
        "action": "finish_unibit.py cycle --max-attempts 2",
        "ok": ok,
        "standing": "UNKNOWN" if ok else "BUILD_BROKEN",
        "result_summary": _truncate(result),
    }


def consume_wasm4pm(cycle_dir: Path) -> dict[str, Any]:
    """The real integration point: process-mine every real OCEL log
    produced so far (by ferroplan's dogfood loop and MuStar/Gemma runs)
    with wasm4pm's real `wpm mining discover --algo ocdfg` -- genuine
    self-observability over the agent loop's own operational history."""
    if not WPM_BIN.exists():
        return {
            "action": "wpm mining discover",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"wpm binary not built at {WPM_BIN} (cargo build -p wasm4pm-cli)",
            "discoveries": [],
        }
    if not OCEL_LOG_DIR.exists():
        return {
            "action": "wpm mining discover",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"OCEL log directory missing: {OCEL_LOG_DIR}",
            "discoveries": [],
        }

    logs = sorted(OCEL_LOG_DIR.glob("*.ocel.json"))
    if not logs:
        return {
            "action": "wpm mining discover",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"no *.ocel.json logs found in {OCEL_LOG_DIR}",
            "logs_analyzed": 0,
            "failed_logs": [],
            "discoveries": [],
        }
    discoveries = []
    failed_logs = []
    for log_path in logs:
        result = run([str(WPM_BIN), "mining", "discover", str(log_path), "--algo", "ocdfg"], cwd=OCEL_LOG_DIR, timeout=30)
        entry_ok = bool(result.get("ok"))
        if not entry_ok:
            failed_logs.append(log_path.name)
        discoveries.append({
            "log": log_path.name,
            "ok": entry_ok,
            "returncode": result.get("returncode"),
            "timed_out": result.get("timed_out", False),
            "error": result.get("error"),
            "dfg": result.get("stdout", "").strip() if entry_ok else "",
        })

    (cycle_dir / "discovered_dfgs.json").write_text(json.dumps(discoveries, indent=2))
    overall_ok = bool(logs) and not failed_logs
    return {
        "action": "wpm mining discover --algo ocdfg",
        "ok": overall_ok,
        "standing": "UNKNOWN" if overall_ok else "BUILD_BROKEN",
        "logs_analyzed": len(logs),
        "failed_logs": failed_logs,
        "discoveries": discoveries,
    }


def _check_quality_regression(ocel_path: Path) -> str | None:
    """Extends Phase 0's andon-on-defect from git-tree hygiene to actual
    verification-quality hygiene: planner_benchmark.py already records
    determinism_verified and VAL validity per trial in its OCEL log -- this
    is the first place anything reads those flags and acts on them, rather
    than leaving them to sit unread in a log file."""
    if not ocel_path.exists():
        return f"ANDON: expected OCEL log missing: {ocel_path}"
    try:
        data = json.loads(ocel_path.read_text())
    except (json.JSONDecodeError, OSError) as error:
        return f"ANDON: failed to read/parse OCEL log {ocel_path.name}: {error}"

    if not isinstance(data, dict):
        return f"ANDON: OCEL log {ocel_path.name} root is not a JSON object"
    events = data.get("events")
    if not isinstance(events, list):
        return f"ANDON: OCEL log {ocel_path.name} missing or non-list 'events' field"

    trial_count = 0
    for event in events:
        if not isinstance(event, dict):
            return f"ANDON: OCEL log {ocel_path.name} contains non-object event entry"
        if event.get("type") != "trial":
            continue
        trial_count += 1
        raw_attrs = event.get("attributes", [])
        if not isinstance(raw_attrs, list):
            return f"ANDON: OCEL log {ocel_path.name} trial event has non-list attributes"
        attrs: dict[str, Any] = {}
        for attr in raw_attrs:
            if not isinstance(attr, dict) or "name" not in attr or "value" not in attr:
                return f"ANDON: OCEL log {ocel_path.name} trial event has malformed attribute entry"
            attrs[attr["name"]] = attr["value"]
        if attrs.get("outcome") == "solved":
            if attrs.get("determinism_verified") is not True:
                return (
                    f"ANDON: planner_benchmark trial in {ocel_path.name} reported outcome=solved "
                    f"with determinism_verified={attrs.get('determinism_verified')!r} -- "
                    "halting the loop instead of accepting unverified/non-deterministic output"
                )
            if attrs.get("val_valid") is not True:
                return (
                    f"ANDON: planner_benchmark trial in {ocel_path.name} reported outcome=solved "
                    f"with val_valid={attrs.get('val_valid')!r} -- "
                    "halting the loop instead of accepting a VAL-invalid or unvalidated plan"
                )
    if trial_count == 0:
        return f"ANDON: OCEL log {ocel_path.name} contains zero 'trial' events"
    return None


def consume_pm4py(cycle_dir: Path, wasm4pm_discoveries: list[dict[str, Any]]) -> dict[str, Any]:
    """Real conformance checking via already-installed pm4py (no new
    install, no MCP server) -- closes the gap consume_wasm4pm alone leaves
    open: discovery without ever scoring conformance/fitness against a
    model. Also cross-checks wasm4pm's and pm4py's independently-discovered
    directly-follows relations on the same logs -- a real two-engine
    agreement signal, not hardcoded. Agreement is checked by simple string
    containment of pm4py's own "src->dst" pairs in wasm4pm's raw DFG text
    output -- an honest, approximate check (wasm4pm's own output format is
    not a stable structured contract here), not a formal graph diff."""
    if not OCEL_LOG_DIR.exists():
        return {
            "action": "conformance_check.py (pm4py, real discovery + conformance)",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"OCEL log directory missing: {OCEL_LOG_DIR}",
            "results": [],
        }

    logs = sorted(OCEL_LOG_DIR.glob("*.ocel.json"))
    if not logs:
        return {
            "action": "conformance_check.py (pm4py, real discovery + conformance)",
            "ok": False,
            "standing": "BLOCKED",
            "error": f"no *.ocel.json logs found in {OCEL_LOG_DIR}",
            "logs_analyzed": 0,
            "failed_logs": [],
            "results": [],
        }
    wasm4pm_by_log = {
        entry["log"]: entry.get("dfg", "")
        for entry in wasm4pm_discoveries
        if entry.get("ok")
    }

    results = []
    failed_logs = []
    for log_path in logs:
        result = run(
            [sys.executable, str(SCRIPTS_DIR / "conformance_check.py"), "check", str(log_path)],
            cwd=SCRIPTS_DIR, timeout=60,
        )
        if not result.get("ok"):
            failed_logs.append(log_path.name)
            results.append({
                "log": log_path.name,
                "ok": False,
                "returncode": result.get("returncode"),
                "timed_out": result.get("timed_out", False),
                "error": result.get("error") or "conformance_check.py exited non-zero",
                "stderr": (result.get("stderr") or "")[-500:],
                "dfg_agreement": None,
            })
            continue
        try:
            conformance = json.loads(result.get("stdout") or "")
        except json.JSONDecodeError:
            failed_logs.append(log_path.name)
            results.append({
                "log": log_path.name,
                "ok": False,
                "error": "conformance_check.py did not return valid JSON",
                "stderr": (result.get("stderr") or "")[-500:],
                "dfg_agreement": None,
            })
            continue
        if not isinstance(conformance, dict):
            failed_logs.append(log_path.name)
            results.append({
                "log": log_path.name,
                "ok": False,
                "error": "conformance_check.py returned non-object JSON",
                "dfg_agreement": None,
            })
            continue

        pairs = [
            pair
            for edges in conformance.get("directly_follows_by_object_type", {}).values()
            for pair in edges
        ]
        wasm4pm_text = wasm4pm_by_log.get(log_path.name)
        dfg_agreement = (
            all(pair.replace("->", " ").lower() in wasm4pm_text.lower() for pair in pairs)
            if (pairs and wasm4pm_text is not None)
            else None
        )

        results.append({
            "log": log_path.name,
            "ok": True,
            "fitness": conformance.get("conformance_diagnostics", {}).get("fitness"),
            "directly_follows_pairs": pairs,
            "dfg_agreement": dfg_agreement,
        })

    (cycle_dir / "pm4py_conformance.json").write_text(json.dumps(results, indent=2))
    overall_ok = bool(logs) and not failed_logs
    return {
        "action": "conformance_check.py (pm4py, real discovery + conformance)",
        "ok": overall_ok,
        "standing": "UNKNOWN" if overall_ok else "BUILD_BROKEN",
        "logs_analyzed": len(logs),
        "failed_logs": failed_logs,
        "results": results,
    }


def _truncate(result: dict[str, Any]) -> dict[str, Any]:
    return {
        "ok": bool(result.get("ok")),
        "returncode": result.get("returncode"),
        "timed_out": result.get("timed_out", False),
        "error": result.get("error"),
        "stdout_tail": (result.get("stdout") or "")[-800:],
        "stderr_tail": (result.get("stderr") or "")[-500:],
    }


def run_cycle(cycle_number: int) -> dict[str, Any]:
    timestamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    cycle: dict[str, Any] = {"cycle": cycle_number, "timestamp": timestamp, "repos": {}, "failures": []}

    for name, config in REPOS.items():
        entry: dict[str, Any] = {"snapshot": snapshot(name, config["path"])}
        role = config["role"]
        exists = entry["snapshot"].get("exists")
        cycle_dir = REPORT_DIR / name / f"cycle-{cycle_number:03d}-{timestamp}"
        cycle_dir.mkdir(parents=True, exist_ok=True)

        if not exists:
            reason = f"repo missing: {config['path']}"
            entry["generative"] = {
                "action": "blocked",
                "ok": False,
                "standing": "BLOCKED",
                "reason": reason,
            }
            if role != "observe":
                cycle["failures"].append(f"{name}: {reason}")
        elif role == "produce" and entry["snapshot"].get("dirty") is not False:
            # Andon, not a skip: a produce-role repo that is dirty or whose git
            # status failed must stop the line loudly.
            dirty_state = entry["snapshot"].get("dirty")
            detail = (
                "git status --porcelain failed (cannot prove clean tree)"
                if dirty_state is None
                else "its tree is dirty"
            )
            message = (
                f"ANDON: {name} is a produce-role repo but {detail} -- "
                "halting the loop instead of silently skipping"
            )
            entry["generative"] = {
                "action": "andon_stop",
                "ok": False,
                "standing": "BLOCKED",
                "reason": message,
            }
            cycle["failures"].append(f"{name}: {message}")
            cycle["ok"] = False
            cycle["standing"] = "BLOCKED"
            cycle["repos"][name] = entry
            print(f"[overnight] {message}", file=sys.stderr, flush=True)
            cycle_json_path = REPORT_DIR / f"cycle-{cycle_number:03d}.json"
            cycle_json_path.write_text(json.dumps(cycle, indent=2, default=str))
            sys.exit(1)
        elif role == "produce" and name == "ferroplan":
            res = produce_ferroplan(config["path"], cycle_dir)
            entry["generative"] = res
            if not res.get("ok"):
                cycle["failures"].append(f"{name}: produce_ferroplan failed")
            else:
                quality_message = _check_quality_regression(Path(res.get("ocel_log", "")))
                if quality_message:
                    entry["generative"]["andon"] = quality_message
                    entry["generative"]["ok"] = False
                    entry["generative"]["standing"] = "BLOCKED"
                    cycle["failures"].append(f"{name}: {quality_message}")
                    cycle["ok"] = False
                    cycle["standing"] = "BLOCKED"
                    cycle["repos"][name] = entry
                    print(f"[overnight] {quality_message}", file=sys.stderr, flush=True)
                    cycle_json_path = REPORT_DIR / f"cycle-{cycle_number:03d}.json"
                    cycle_json_path.write_text(json.dumps(cycle, indent=2, default=str))
                    sys.exit(1)
        elif role == "produce" and name == "ggen":
            res = produce_ggen(config["path"], cycle_dir)
            entry["generative"] = res
            if not res.get("ok"):
                cycle["failures"].append(f"{name}: {res.get('error') or 'produce_ggen failed'}")
        elif role == "consume" and name == "wasm4pm":
            res = consume_wasm4pm(cycle_dir)
            pm4py_res = consume_pm4py(cycle_dir, res.get("discoveries", []))
            res["pm4py"] = pm4py_res
            entry["generative"] = res
            if not res.get("ok"):
                cycle["failures"].append(f"{name}: {res.get('error') or 'consume_wasm4pm failed'}")
            if not pm4py_res.get("ok"):
                cycle["failures"].append(f"{name}: {pm4py_res.get('error') or 'consume_pm4py failed'}")
        elif role == "finish" and name == "unibit":
            res = finish_unibit(cycle_dir)
            entry["generative"] = res
            if not res.get("ok"):
                cycle["failures"].append(f"{name}: finish_unibit failed")
        else:
            entry["generative"] = {
                "action": "skipped",
                "ok": True,
                "standing": "UNKNOWN",
                "reason": "observe-only role (see module docstring)",
            }
        cycle["repos"][name] = entry

    cycle["ok"] = len(cycle["failures"]) == 0
    cycle["standing"] = "UNKNOWN" if cycle["ok"] else "BLOCKED"
    return cycle


def render_markdown(cycle: dict[str, Any]) -> str:
    lines = [
        f"# Overnight autonomics — cycle {cycle['cycle']} ({cycle['timestamp']})",
        f"- standing: `{cycle.get('standing', 'UNKNOWN')}`",
        "",
    ]
    if cycle.get("failures"):
        lines.append("## Failures")
        for failure in cycle["failures"]:
            lines.append(f"- {failure}")
        lines.append("")
    for name, entry in cycle["repos"].items():
        snap = entry["snapshot"]
        lines.append(f"## {name}")
        if not snap.get("exists"):
            lines.append("- repo not found on disk")
            gen = entry.get("generative", {})
            if gen.get("standing"):
                lines.append(f"- standing: `{gen['standing']}`")
            if gen.get("reason"):
                lines.append(f"- {gen['reason']}")
            lines.append("")
            continue
        dirty_flag = snap.get("dirty")
        dirty = "unknown (git status failed)" if dirty_flag is None else ("dirty" if dirty_flag else "clean")
        last_commit = snap.get("git_log", {}).get("stdout", "").strip()
        lines.append(f"- tree: **{dirty}**")
        lines.append(f"- last commit: `{last_commit}`")
        gen = entry.get("generative", {})
        lines.append(f"- generative action: `{gen.get('action')}`")
        if gen.get("standing"):
            lines.append(f"- standing: `{gen['standing']}`")
        if gen.get("reason"):
            lines.append(f"  - {gen['reason']}")
        if gen.get("error"):
            lines.append(f"  - error: {gen['error']}")
        if gen.get("result_summary"):
            summary = gen["result_summary"]
            lines.append(f"  - returncode={summary.get('returncode')} timed_out={summary.get('timed_out')}")
        lines.append("")
    return "\n".join(lines)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--max-cycles", type=int, default=20)
    parser.add_argument("--max-hours", type=float, default=8.0)
    parser.add_argument("--cycle-pause-seconds", type=int, default=120)
    args = parser.parse_args()
    if args.max_cycles < 1:
        parser.error("--max-cycles must be >= 1")
    if args.max_hours <= 0:
        parser.error("--max-hours must be > 0")
    if args.cycle_pause_seconds < 0:
        parser.error("--cycle-pause-seconds must be >= 0")

    REPORT_DIR.mkdir(parents=True, exist_ok=True)
    deadline = time.time() + args.max_hours * 3600
    summary_path = REPORT_DIR / "SUMMARY.md"
    summary_lines = [f"# Overnight autonomics run — started {datetime.now(timezone.utc).isoformat()}", ""]
    summary_path.write_text("\n".join(summary_lines))

    cycle_number = 0
    while cycle_number < args.max_cycles and time.time() < deadline:
        cycle_number += 1
        print(f"[overnight] cycle {cycle_number} starting", flush=True)
        cycle = run_cycle(cycle_number)

        cycle_json_path = REPORT_DIR / f"cycle-{cycle_number:03d}.json"
        cycle_json_path.write_text(json.dumps(cycle, indent=2, default=str))

        cycle_md = render_markdown(cycle)
        (REPORT_DIR / f"cycle-{cycle_number:03d}.md").write_text(cycle_md)

        with summary_path.open("a") as handle:
            handle.write(f"\n---\n\n{cycle_md}")

        if not cycle.get("ok"):
            print(
                f"[overnight] cycle {cycle_number} failed ({len(cycle.get('failures', []))} failure(s)); "
                f"report: {REPORT_DIR / f'cycle-{cycle_number:03d}.md'}",
                file=sys.stderr,
                flush=True,
            )
            sys.exit(1)

        print(f"[overnight] cycle {cycle_number} done, report: {REPORT_DIR / f'cycle-{cycle_number:03d}.md'}", flush=True)

        if time.time() + args.cycle_pause_seconds < deadline and cycle_number < args.max_cycles:
            time.sleep(args.cycle_pause_seconds)

    print(f"[overnight] stopped after {cycle_number} cycles. Summary: {summary_path}", flush=True)


if __name__ == "__main__":
    main()
