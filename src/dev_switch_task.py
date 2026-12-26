#!/usr/bin/env python3
"""Development-only, ordered coding-agent fallback controller v2 (Python 3.11+)."""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest

ENGINES = ("opencode", "kilo")
MAX_ROUTES = 32
# Exact IDs confirmed by the user's installed CLI model lists.
PRESET = [
    ("opencode", "opencode/deepseek-v4.1-flash-free"),
    ("opencode", "opencode/flint-v1.1-free"),
    ("kilo", "kilo/nvidia/nemotron-3-ultra-550b-a55b:free"),
    ("opencode", "opencode/mimo-v2.6-flash-free"),
    ("opencode", "lmstudio/qwen/qwen3-coder-30b"),
]

def allowance_group(route):
    # Conservative grouping: different model IDs are not evidence of separate quotas.
    model = route["model"]
    provider = model.split("/", 1)[0]
    return "local" if provider == "lmstudio" else provider

MODEL_ID = re.compile(r"[A-Za-z0-9_.:@+/-]+/[A-Za-z0-9_.:@+/-]+\Z")
TASK = "DEV_SWITCH_TASK.md"
DONE = "DEV_SWITCH_DONE"
BLOCKED = "DEV_SWITCH_BLOCKED"
LIMIT = re.compile(r"\b(?:rate.limit(?:ed| exceeded)?|too many requests|insufficient.quota|quota (?:exceeded|exhausted|limit)|(?:usage|monthly|weekly|daily|credit|spending|token) limit (?:reached|exceeded|exhausted)|(?:reached|exceeded|hit) (?:your |the )?(?:monthly |weekly |daily )?(?:usage|rate|credit|token) limit|out of credits|resource.exhausted|(?:http|status(?: code)?)\s*[:=]?\s*429)\b", re.I)
OTHER = re.compile(r"permission denied|unauthori[sz]ed|invalid api key|authentication failed|approval required|context length|context window|context.limit", re.I)
DEFAULT_TASK = """# Approved task

REPLACE THIS TEMPLATE with the currently approved phase and its acceptance criteria.

Do not start a new milestone without approval. Preserve all frozen tests,
verified backups, user data, security boundaries and existing release gates.
"""
PROMPT = (
    "Read DEV_SWITCH_TASK.md and AGENTS.md and PROGRESS.md first. "
    "Use the applicable roadmap and test documentation only as needed. "
    "Perform only the explicitly approved task. Check the current working state "
    "and reconcile unfinished changes before editing. Do not repeat completed work "
    "or blindly replay any operation. Preserve all existing tests and approval gates. "
    "Protect user data and credentials. Do not read or transmit private databases or secrets. "
    "Never overwrite backups or start detached processes. Do not incur extra costs. "
    "Use targeted reads and tests and save detailed logs locally. "
    "Keep PROGRESS.md current after every completed atomic step. "
    "Do not modify DEV_SWITCH_TASK.md. "
    "Stop on approval needs or unresolved failures. "
    "As the last line of your final response write DEV_SWITCH_DONE only if the "
    "approved task is complete and required verification actually passed. "
    "Otherwise write DEV_SWITCH_BLOCKED."
)
HANDOFF = (
    " The preceding approved coding agent exited with a provider quota error. "
    "Partial edits may remain. Inspect the current progress and changed files before "
    "continuing. Do not automatically replay side effects or undo unrelated user changes."
)


def atomic_json(path: Path, data: dict) -> None:
    fd, name = tempfile.mkstemp(dir=path.parent, prefix=".pending-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
            f.write("\n")
        os.replace(name, path)
    finally:
        if os.path.exists(name):
            os.unlink(name)


def state_dir(project: Path) -> Path:
    key = hashlib.sha256(str(project).encode()).hexdigest()[:16]
    return Path.home() / ".local-mcp-dev-switch" / key


def cli_path(engine: str) -> str | None:
    if engine not in ENGINES:
        raise ValueError("Unsupported engine")
    candidate = shutil.which(engine + ".cmd") if os.name == "nt" else None
    candidate = candidate or shutil.which(engine)
    if not candidate and os.name == "nt" and os.getenv("APPDATA"):
        p = Path(os.environ["APPDATA"]) / "npm" / (engine + ".cmd")
        if p.is_file():
            candidate = str(p)
    return str(Path(candidate).resolve()) if candidate else None


def checked_route(route: dict) -> dict:
    if route.get("engine") not in ENGINES:
        raise ValueError("Engine must be opencode or kilo.")
    if not isinstance(route.get("model"), str) or not MODEL_ID.fullmatch(route["model"]):
        raise ValueError("Use the exact provider/model ID from the CLI model list.")
    agent = route.get("agent", "build" if route["engine"] == "opencode" else "code")
    if not isinstance(agent, str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,64}", agent):
        raise ValueError("Invalid agent name. Use the exact CLI agent ID.")
    if route.get("approved_no_extra_cost") is not True:
        raise ValueError("Every route must be explicitly approved as no-extra-cost.")
    return route


def command_for(route: dict, handoff: bool = False) -> list[str]:
    checked_route(route)
    path = cli_path(route["engine"])
    if not path:
        raise FileNotFoundError(f"{route['engine']} is not installed or on PATH.")
    # npm's Windows .cmd shims are batch files. Never pass arbitrary task text
    # as shell arguments. Model IDs are validated and all other arguments fixed.
    if os.name == "nt" and any(c in path for c in '%!"^&|<>\r\n'):
        raise ValueError("Unsupported character in Windows CLI path.")
    return [path, "run", "--format", "json", "--agent", route.get("agent", "build" if route["engine"] == "opencode" else "code"), "--model",
            route["model"], PROMPT + (HANDOFF if handoff else "")]


class Evidence:
    def __init__(self):
        self.error_kinds = []
        self.last_text = ""
        self.session_id = None
        self.model_only = []

    def ingest(self, line: str) -> None:
        try:
            obj = json.loads(line)
        except (ValueError, TypeError):
            return
        if not isinstance(obj, dict):
            return
        if isinstance(obj.get("sessionID"), str):
            self.session_id = obj["sessionID"]
        if obj.get("type") in ("error", "session.error"):
            payload = obj.get("error", obj.get("properties", obj.get("part", obj)))
            s = json.dumps(payload, ensure_ascii=True)
            # Structured 429 or recognizable quota error. Ordinary model text
            # and shell tool stdout are deliberately never treated as quota errors.
            structured_429 = bool(re.search(r'"(?:statusCode|status|status_code)"\s*:\s*"?429\b', s, re.I))
            self.error_kinds.append("quota" if not OTHER.search(s) and
                                    (structured_429 or LIMIT.search(s)) else "other")
            # Only an explicit model-specific limit permits another model in
            # the same allowance group. Generic 429s are treated as shared.
            if self.error_kinds[-1] == "quota":
                self.model_only.append(bool(re.search(
                    r"(?:per.model rate limit|model.specific (?:rate|usage|quota) limit|rate limit for (?:this|the requested) model)", s, re.I))
                    and not re.search(r"account|monthly|weekly|daily|provider.wide|global|spending|credit", s, re.I))
        elif obj.get("type") == "text":
            part = obj.get("part")
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                self.last_text = part["text"].strip()

    def outcome(self, code: int) -> str:
        if self.error_kinds:
            return "quota" if all(x == "quota" for x in self.error_kinds) else "error"
        if code != 0:
            return "error"
        if self.last_text.splitlines() and self.last_text.splitlines()[-1].strip() == DONE:
            return "agent_done"
        return "blocked_or_unconfirmed"


def run_cli(route: dict, project: Path, log_dir: Path, handoff: bool) -> dict:
    args = command_for(route, handoff)
    log_dir.mkdir(parents=True, exist_ok=False)
    ev = Evidence()
    print(f"Starting {route['engine']} / {route['model']}", flush=True)
    print(f"Local logs: {log_dir}", flush=True)
    proc = subprocess.Popen(args, cwd=project, stdin=subprocess.DEVNULL,
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                            text=True, encoding="utf-8", errors="replace", bufsize=1)
    # A thread drains stderr to prevent the pipe from blocking the agent.
    def drain():
        with (log_dir / "stderr.log").open("w", encoding="utf-8") as f:
            for line in proc.stderr:
                f.write(line)
                f.flush()
    t = threading.Thread(target=drain, daemon=True)
    t.start()
    with (log_dir / "events.jsonl").open("w", encoding="utf-8") as f:
        for line in proc.stdout:
            f.write(line)
            f.flush()
            ev.ingest(line)
            try:
                event = json.loads(line)
                if isinstance(event, dict) and event.get("type") == "tool_use":
                    part = event.get("part", {})
                    if isinstance(part, dict):
                        tool = part.get("tool")
                        if isinstance(tool, str):
                            print("  Tool:", tool, flush=True)
                elif isinstance(event, dict) and event.get("type") in ("error", "session.error"):
                    print("  Agent reported an error; see local log.", flush=True)
            except ValueError:
                pass
    code = proc.wait()
    t.join()
    proc.stdout.close()
    proc.stderr.close()
    return {"outcome": ev.outcome(code), "exit_code": code,
            "session_id": ev.session_id, "logs": str(log_dir),
            "quota_scope": "model" if ev.model_only and all(ev.model_only) else "shared_or_unknown",
            "engine": route["engine"], "model": route["model"]}


def file_hash(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def dispatch(routes, runner, task_unchanged, checkpoint):
    """Exactly one attempt per approved route; only structured quota triggers fallback."""
    exhausted = set()
    for i, route in enumerate(routes):
        if not task_unchanged():
            checkpoint({"outcome": "task_changed", "attempt": i + 1})
            return "task_changed"
        group = allowance_group(route) if isinstance(route, dict) else str(route)
        if group in exhausted:
            checkpoint({"outcome": "skipped_shared_limit", "attempt": i + 1, "route": route})
            continue
        result = runner(route, i)
        checkpoint(result)
        if not task_unchanged():
            checkpoint({"outcome": "task_changed", "attempt": i + 1})
            return "task_changed"
        if result["outcome"] != "quota":
            return result["outcome"]
        if result.get("quota_scope") != "model":
            exhausted.add(group)
        if i + 1 < len(routes):
            print("Quota error confirmed. Checking next approved route after exit.", flush=True)
    return "all_routes_limited"


def load_config(state):
    c = json.loads((state / "config.json").read_text(encoding="utf-8"))
    validate_config(c)
    return c


def validate_config(c):
    routes = c["routes"]
    if not isinstance(routes, list) or not 1 <= len(routes) <= MAX_ROUTES:
        raise ValueError(f"Configure between one and {MAX_ROUTES} routes.")
    seen = set()
    for r in routes:
        checked_route(r)
        key = (r["engine"], r["model"])
        if key in seen:
            raise ValueError("Duplicate route: " + str(key))
        seen.add(key)
    if len(routes) > 1 and c.get("independent_allowances_confirmed") is not True:
        raise ValueError("Confirm permitted fallback allowances during setup.")


def upgrade(project, state):
    if (state / "active.lock").exists():
        raise ValueError("A run lock exists. Do not reconfigure during development.")
    c = load_config(state)
    routes = c["routes"][:]
    # Insert DeepSeek before the original fallback; retain all existing routes.
    for engine, model in PRESET:
        if any(r["engine"] == engine and r["model"] == model for r in routes):
            continue
        print(f"Optional route: {engine} / {model}")
        if input("Add this route? Confirm available, permitted and no extra charges (YES / Enter to skip): ").strip() != "YES":
            continue
        if not cli_path(engine):
            raise ValueError(f"Missing CLI: {engine}")
        r = {"engine": engine, "model": model, "agent": "build" if engine == "opencode" else "code", "approved_no_extra_cost": True}
        if model == PRESET[0][1]:
            routes.insert(1, r)
        else:
            routes.append(r)
    c["routes"] = routes
    c["independent_allowances_confirmed"] = True
    validate_config(c)
    print("Proposed route order:")
    for i, r in enumerate(routes, 1):
        print(f"  {i}. {r['engine']} / {r['model']} (group: {allowance_group(r)})")
    print("Shared or unknown quota errors skip remaining routes in that allowance group.")
    if input("Save upgraded configuration? Type YES: ").strip() != "YES":
        print("Cancelled; existing configuration unchanged.")
        return
    backup = state / ("config.before-v2-" + str(time.time_ns()) + ".json")
    shutil.copy2(state / "config.json", backup)
    atomic_json(state / "config.json", c)
    print("Upgrade saved. Previous config backed up:", backup)
    print("Task and verifier unchanged. Run dry-run before starting.")


def setup(project, state):
    if (state / "active.lock").exists():
        raise ValueError("A run lock exists. Do not reconfigure during development.")
    print("Project:", project)
    print("List exact IDs in another terminal: opencode.cmd models and kilo.cmd models")
    print("Choose only connected subscription/free/local routes. Do not choose paid API routes.")
    routes = []
    for i in range(MAX_ROUTES):
        label, default = ("Primary", "opencode") if i == 0 else (f"Fallback {i} (Enter to skip model)", "kilo")
        engine = input(f"{label} engine [{default}]: ").strip().lower() or default
        model = input(f"{label} exact provider/model ID: ").strip()
        if not model and routes:
            break
        default_agent = "build" if engine == "opencode" else "code"
        agent = input(f"Agent name from CLI agent list [{default_agent}]: ").strip() or default_agent
        r = {"engine": engine, "model": model, "agent": agent,
             "approved_no_extra_cost": input("Confirmed this route has no additional charges? Type YES: ").strip() == "YES"}
        checked_route(r)
        if not cli_path(engine):
            raise ValueError(f"{engine} CLI is not installed. Install it and sign in first.")
        routes.append(r)
    independent = len(routes) < 2 or input(
        "Confirmed all fallbacks use permitted available allowances or local models (shared limits will be skipped)? Type YES: "
    ).strip() == "YES"
    if not independent:
        raise ValueError("Fallback approval not confirmed; no config saved.")
    validate_config({"routes": routes, "independent_allowances_confirmed": independent})
    print("An optional isolated Python regression runner can be selected.")
    verifier = input("Project-relative verifier script (Enter = manual verification): ").strip()
    if verifier:
        verifier_path(project, verifier)
    if (state / "config.json").exists() and input("Replace existing config? Type YES: ").strip() != "YES":
        return
    atomic_json(state / "config.json", {"routes": routes, "independent_allowances_confirmed": independent,
                                       "verifier": verifier})
    task = project / TASK
    if not task.exists():
        with task.open("x", encoding="utf-8") as f:
            f.write(DEFAULT_TASK)
    print("Setup saved. Edit", task, "with the approved task before running.")


def verifier_path(project: Path, value: str) -> Path:
    if Path(value).is_absolute():
        raise ValueError("Verifier must be a project-relative .py file.")
    p = (project / value).resolve()
    if not p.is_relative_to(project) or p.suffix.lower() != ".py" or not p.is_file():
        raise ValueError("Verifier must be an existing Python script inside the project.")
    return p


def execute(project, state, dry_run):
    cfg = load_config(state)
    task = project / TASK
    if not task.is_file() or "REPLACE THIS TEMPLATE" in task.read_text(encoding="utf-8-sig"):
        raise ValueError("Edit DEV_SWITCH_TASK.md to specify the approved task first.")
    if not (project / "AGENTS.md").is_file() or not (project / "PROGRESS.md").is_file():
        raise ValueError("Project must contain AGENTS.md and PROGRESS.md.")
    for r in cfg["routes"]:
        command_for(r)
        print(f"Approved route: {r['engine']} / {r['model']}")
    if cfg.get("verifier"):
        verifier_path(project, cfg["verifier"])
    print("Project:", project)
    print("Task:", task)
    print("Verification:", cfg.get("verifier") or "manual review required")
    print("No auto-approval flags are enabled. No additional providers are selected automatically.")
    if dry_run:
        print("Dry run finished. No AI request or project edits made.")
        return 0
    if input("All configured agents may read local source code. Close other coding sessions. Type RUN to start: ").strip() != "RUN":
        print("Cancelled.")
        return 1
    lock = state / "active.lock"
    try:
        lock.mkdir()
    except FileExistsError:
        raise ValueError(f"Run lock exists: {lock}. Check that no agent or verifier is active; never remove it while one is running.")
    run_id = time.strftime("%Y%m%d-%H%M%S") + "-" + str(time.time_ns() % 1_000_000)
    run_dir = state / "runs" / run_id
    safe_to_unlock = False
    try:
        run_dir.mkdir(parents=True)
        digest = file_hash(task)
        atomic_json(lock / "owner.json", {"pid": os.getpid(), "run": run_id})
        history = []
        def checkpoint(r):
            history.append(r)
            atomic_json(state / "status.json", {"run": run_id, "history": history, "latest": r})
        checkpoint({"outcome": "starting"})
        outcome = dispatch(cfg["routes"],
            lambda route, i: run_cli(route, project, run_dir / f"attempt-{i+1}", i > 0),
            lambda: task.is_file() and file_hash(task) == digest, checkpoint)
        if outcome == "agent_done" and cfg.get("verifier"):
            verifier = verifier_path(project, cfg["verifier"])
            venv = project / "Scripts" / "python.exe"
            python = str(venv) if venv.is_file() else sys.executable
            print("Running configured verifier. This is local execution, not an AI model call.", flush=True)
            with (run_dir / "verification.log").open("w", encoding="utf-8") as log:
                result = subprocess.run([python, "-B", "-X", "utf8", str(verifier)], cwd=project,
                                        stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT)
            outcome = "verifier_exit_zero_review_required" if result.returncode == 0 else "verification_failed"
            checkpoint({"outcome": outcome, "exit_code": result.returncode,
                        "log": str(run_dir / "verification.log")})
        else:
            checkpoint({"outcome": outcome})
        safe_to_unlock = True
        print("Final controller status:", outcome)
        print("Review PROGRESS.md, TEST_RESULTS.md and local logs before approving a release.")
        return 0 if outcome in ("agent_done", "verifier_exit_zero_review_required") else 2
    finally:
        # If interrupted or an unexpected crash occurs, retain the lock. The
        # CLI or its child tools may still be running; require manual inspection.
        if safe_to_unlock:
            shutil.rmtree(lock)
        else:
            print(f"Run interrupted or failed unexpectedly. Lock retained: {lock}", file=sys.stderr)


class SelfTests(unittest.TestCase):
    def test_structured_quota(self):
        e = Evidence()
        e.ingest('{"type":"error","error":{"data":{"statusCode":429}}}')
        self.assertEqual(e.outcome(0), "quota")
    def test_quota_message(self):
        e = Evidence()
        e.ingest('{"type":"error","error":{"message":"You have reached your monthly usage limit"}}')
        self.assertEqual(e.outcome(1), "quota")
    def test_tool_output_not_quota(self):
        e = Evidence()
        e.ingest('{"type":"tool_use","part":{"state":{"output":"HTTP 429 quota exceeded"}}}')
        self.assertEqual(e.outcome(1), "error")
    def test_auth_not_quota(self):
        e = Evidence()
        e.ingest('{"type":"error","error":{"message":"Unauthorized HTTP 429"}}')
        self.assertEqual(e.outcome(1), "error")
    def test_mixed_errors_stop(self):
        e = Evidence()
        e.ingest('{"type":"error","error":{"statusCode":429}}')
        e.ingest('{"type":"error","error":{"message":"permission denied"}}')
        self.assertEqual(e.outcome(0), "error")
    def test_exit_zero_not_success(self):
        self.assertEqual(Evidence().outcome(0), "blocked_or_unconfirmed")
    def test_done(self):
        e = Evidence()
        e.ingest('{"type":"text","part":{"text":"Complete\\nDEV_SWITCH_DONE"}}')
        self.assertEqual(e.outcome(0), "agent_done")
        self.assertEqual(e.outcome(1), "error")
    def test_switch_once(self):
        attempts = []
        def run(route, i):
            attempts.append(route)
            return {"outcome": "quota" if i == 0 else "agent_done"}
        self.assertEqual(dispatch(["primary", "backup"], run, lambda: True, lambda r: None), "agent_done")
        self.assertEqual(attempts, ["primary", "backup"])
    def test_no_fallback_on_error_or_blocked(self):
        for outcome in ("error", "blocked_or_unconfirmed", "agent_done"):
            attempts = []
            def run(route, i):
                attempts.append(route)
                return {"outcome": outcome}
            self.assertEqual(dispatch(["primary", "backup"], run, lambda: True, lambda r: None), outcome)
            self.assertEqual(attempts, ["primary"])
    def test_exhaustion_no_loop(self):
        attempts = []
        def run(route, i):
            attempts.append(route)
            return {"outcome": "quota"}
        self.assertEqual(dispatch(["primary", "backup"], run, lambda: True, lambda r: None), "all_routes_limited")
        self.assertEqual(len(attempts), 2)
    def test_task_changed_blocks_switch(self):
        calls = iter([True, False])
        self.assertEqual(dispatch(["primary", "backup"], lambda r, i: {"outcome": "quota"},
                                  lambda: next(calls), lambda r: None), "task_changed")
    def test_invalid_route(self):
        for model in ("missing_provider", "p/m & echo bad", 'p/m"'):
            with self.assertRaises(ValueError):
                checked_route({"engine": "opencode", "model": model, "approved_no_extra_cost": True})
    def test_multiroute_shared_limit(self):
        routes = [{"engine": "opencode", "model": "openai/a"},
                  {"engine": "opencode", "model": "opencode/a"},
                  {"engine": "kilo", "model": "kilo/free"},
                  {"engine": "opencode", "model": "opencode/b"},
                  {"engine": "opencode", "model": "lmstudio/local"}]
        seen = []
        def run(r, i):
            seen.append(i)
            return {"outcome": "quota" if i < 4 else "agent_done"}
        self.assertEqual(dispatch(routes, run, lambda: True, lambda r: None), "agent_done")
        self.assertEqual(seen, [0, 1, 2, 4])
    def test_model_only_limit(self):
        routes = [{"model": "opencode/a"}, {"model": "opencode/b"}]
        seen = []
        def run(r, i):
            seen.append(i)
            return {"outcome": "quota", "quota_scope": "model"}
        self.assertEqual(dispatch(routes, run, lambda: True, lambda r: None), "all_routes_limited")
        self.assertEqual(seen, [0, 1])
    def test_scope_detection(self):
        e = Evidence()
        e.ingest('{"type":"error","error":{"message":"Per-model rate limit exceeded"}}')
        self.assertEqual(e.outcome(1), "quota")
        self.assertEqual(e.model_only, [True])
        e.ingest('{"type":"error","error":{"message":"Monthly usage limit reached"}}')
        self.assertEqual(e.model_only, [True, False])
    def test_duplicate_and_many_routes(self):
        routes = [{"engine": "opencode", "model": f"opencode/m{i}", "approved_no_extra_cost": True} for i in range(7)]
        c = {"routes": routes, "independent_allowances_confirmed": True}
        validate_config(c)
        routes.append(routes[0])
        with self.assertRaises(ValueError):
            validate_config(c)
    def test_verifier_path(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d)
            (p / "runner.py").write_text("pass")
            self.assertEqual(verifier_path(p, "runner.py"), p / "runner.py")
            with self.assertRaises(ValueError):
                verifier_path(p, "../outside.py")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["setup", "upgrade", "run", "dry-run", "status", "self-test"])
    parser.add_argument("--project", type=Path, default=Path.home() / "local-mcp")
    args = parser.parse_args()
    if args.action == "self-test":
        return 0 if unittest.TextTestRunner(verbosity=2).run(
            unittest.defaultTestLoader.loadTestsFromTestCase(SelfTests)).wasSuccessful() else 1
    project = args.project.resolve()
    if not project.is_dir():
        raise ValueError(f"Project directory missing: {project}")
    state = state_dir(project)
    state.mkdir(parents=True, exist_ok=True)
    if args.action == "setup":
        setup(project, state)
        return 0
    if args.action == "upgrade":
        upgrade(project, state)
        return 0
    if args.action == "status":
        print("State folder:", state)
        print("Active or stale run lock:", (state / "active.lock").exists())
        status = state / "status.json"
        print(status.read_text(encoding="utf-8") if status.exists() else "No runs yet.")
        return 0
    return execute(project, state, args.action == "dry-run")


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (OSError, ValueError, KeyError, TypeError) as e:
        print(f"Stopped: {e}", file=sys.stderr)
        sys.exit(2)
    except KeyboardInterrupt:
        print("Interrupted. Do not start another agent until all previous processes have stopped.", file=sys.stderr)
        sys.exit(130)
