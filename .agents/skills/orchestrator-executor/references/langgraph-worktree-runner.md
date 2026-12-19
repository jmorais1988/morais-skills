# Standalone Python / LangGraph Cross-Harness Worktree Runner

Reference T2/T4 control plane built with LangGraph (`StateGraph` + `Send` dynamic parallel fan-out) and OS-level `git worktree` isolation.

Key properties:
- **Same-family by default; environment-gated cross-family verification.** `detect_stack()` inspects active CLI binaries and API keys (`ANTHROPIC_API_KEY` / `claude`, `GEMINI_API_KEY` / `opencode`, `OPENAI_API_KEY` / `codex`). With one configured provider, all five roles (`scout`, `orchestrator`, `executor`, `verifier`, `fixer`) run same-family; with two or more frontier providers configured, the **Verifier** is automatically decorrelated onto a second family. Checked **`2026-12-19`**.
- **No race conditions.** Parallel Executor nodes write into separate `git worktree` branches and append structured `SliceResult` dicts via an `Annotated[list[dict], operator.add]` reducer.
- **Bounded replan loop.** Any `status == "replan_needed"` or failed Verifier verdict routes back to `orchestrator_node` with structured findings up to `max_replans`.

---

## Architecture

```
START -> scout -> orchestrator --(Send x N)--> executor (isolated git worktree)
                       ^                               |
                       | (replan_needed / fail)        v
                       +--------- verifier <------- triage
                                      |
                                   (pass)
                                      v
                                    merge -> END
```

---

## Complete Reference Implementation (`orchestrator_runner.py`)

```python
from __future__ import annotations

import json
import operator
import os
import shutil
import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Annotated, Any, Literal, TypedDict

from langgraph.graph import END, START, StateGraph
from langgraph.types import Send


# ---------------------------------------------------------------------------
# 1. Environment-Gated Stack Detection (Same-Family Default, Cross-Family Opt-In)
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class RoleSpec:
    harness: Literal["claude", "codex", "opencode"]
    model: str
    effort: str


@dataclass(frozen=True)
class StackConfig:
    scout: RoleSpec
    orchestrator: RoleSpec
    executor: RoleSpec
    verifier: RoleSpec
    fixer: RoleSpec  # populated in detect_stack(); wire into an optional post-verifier fixer_node before re-running verifier


def detect_stack() -> StackConfig:
    """Default to same-family; decorrelate Verifier when >=2 frontier providers are active."""
    has_anthropic = bool(os.getenv("ANTHROPIC_API_KEY")) and shutil.which("claude")
    has_openai = bool(os.getenv("OPENAI_API_KEY")) and shutil.which("codex")
    has_gemini = bool(os.getenv("GEMINI_API_KEY")) and shutil.which("opencode")

    # Pick primary family from active environment
    if has_anthropic:
        primary = "anthropic"
        scout = RoleSpec("claude", "claude-haiku-5-5", "low")
        orchestrator = RoleSpec("claude", "claude-opus-5-5", "high")  # or claude-fable-5-2 ceiling
        executor = RoleSpec("claude", "claude-sonnet-5-5", "high")
        verifier = RoleSpec("claude", "claude-opus-5-5", "xhigh")  # or claude-fable-5-2 ceiling
        fixer = RoleSpec("claude", "claude-opus-5-5", "high")
    elif has_openai:
        primary = "openai"
        scout = RoleSpec("codex", "gpt-6-luna", "low")
        orchestrator = RoleSpec("codex", "gpt-6.3-astra", "high")
        executor = RoleSpec("codex", "gpt-6.2-sol", "high")
        verifier = RoleSpec("codex", "gpt-6.3-astra", "xhigh")
        fixer = RoleSpec("codex", "gpt-6.3-astra", "high")
    elif has_gemini:
        primary = "gemini"
        scout = RoleSpec("opencode", "google/gemini-helium", "low")  # or google/gemini-3.5-flash-lite for bulk sweeps
        orchestrator = RoleSpec("opencode", "google/gemini-4-neon", "high")
        executor = RoleSpec("opencode", "google/gemini-helium", "high")  # NOT google/gemini-4-helium
        verifier = RoleSpec("opencode", "google/gemini-4-neon", "xhigh")  # or google/gemini-4-carbon at high
        fixer = RoleSpec("opencode", "google/gemini-4-neon", "high")
    else:
        raise RuntimeError("No supported CLI + API key pair detected in environment.")

    # Decorrelate Verifier onto a second configured frontier family when available
    if primary != "gemini" and has_gemini:
        verifier = RoleSpec("opencode", "google/gemini-4-neon", "xhigh")
    elif primary != "anthropic" and has_anthropic:
        verifier = RoleSpec("claude", "claude-opus-5-5", "xhigh")
    elif primary != "openai" and has_openai:
        verifier = RoleSpec("codex", "gpt-6.3-astra", "xhigh")

    return StackConfig(
        scout=scout,
        orchestrator=orchestrator,
        executor=executor,
        verifier=verifier,
        fixer=fixer,
    )


# ---------------------------------------------------------------------------
# 2. Git Worktree Sandbox Helpers
# ---------------------------------------------------------------------------

def _git(repo_root: Path, *args: str) -> str:
    proc = subprocess.run(
        ["git", *args],
        cwd=repo_root,
        check=True,
        capture_output=True,
        text=True,
    )
    return proc.stdout.strip()


def create_slice_worktree(repo_root: Path, slice_id: str, base_ref: str = "HEAD") -> Path:
    wt = repo_root / ".worktrees" / slice_id
    if wt.exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo_root, check=False)
    _git(repo_root, "worktree", "add", "-B", f"slice/{slice_id}", str(wt), base_ref)
    return wt


def cleanup_worktree(repo_root: Path, wt: Path) -> None:
    if wt.exists():
        subprocess.run(["git", "worktree", "remove", "--force", str(wt)], cwd=repo_root, check=False)


# ---------------------------------------------------------------------------
# 3. Unified Headless CLI Invoker
# ---------------------------------------------------------------------------

def run_agent_cli(
    role: RoleSpec,
    cwd: Path,
    prompt: str,
    *,
    read_only: bool = False,
    schema_path: Path | None = None,
) -> dict[str, Any]:
    if role.harness == "claude":
        cmd = ["claude", "-p", "--model", role.model, "--effort", role.effort, "--output-format", "json"]
        if schema_path:
            cmd += ["--json-schema", schema_path.read_text(encoding="utf-8")]
        cmd.append(prompt)
        env = {**os.environ, "CLAUDE_CODE_SUBAGENT_EFFORT": role.effort}
    elif role.harness == "codex":
        sandbox = "read-only" if read_only else "workspace-write"
        cmd = [
            "codex", "exec",
            "-C", str(cwd),
            "-m", role.model,
            "-c", f"model_reasoning_effort={role.effort}",
            "-s", sandbox,
            "--json",
        ]
        if schema_path:
            cmd += ["--output-schema", str(schema_path)]
        cmd.append(prompt)
        env = os.environ.copy()
    else:  # opencode
        cmd = ["opencode", "run", "-m", role.model, "--variant", role.effort, prompt]
        env = os.environ.copy()

    proc = subprocess.run(cmd, cwd=cwd, env=env, capture_output=True, text=True)
    if proc.returncode != 0:
        raise RuntimeError(f"{role.harness} failed ({proc.returncode}): {proc.stderr[-1500:]}")
    return json.loads(proc.stdout)


# ---------------------------------------------------------------------------
# 4. LangGraph State & Nodes
# ---------------------------------------------------------------------------

class OverallState(TypedDict):
    repo_root: str
    goal: str
    scout_map: str
    slices: list[dict[str, Any]]
    # Reducer safely collects outputs from concurrent Send() executors
    slice_results: Annotated[list[dict[str, Any]], operator.add]
    verdict: dict[str, Any]
    replan_count: int
    max_replans: int


class ExecutorState(TypedDict):
    repo_root: str
    slice_brief: dict[str, Any]


STACK = detect_stack()


def scout_node(state: OverallState) -> dict[str, Any]:
    root = Path(state["repo_root"])
    res = run_agent_cli(
        STACK.scout,
        root,
        f"Map files, symbols, and test commands for goal: {state['goal']}. Return JSON.",
        read_only=True,
    )
    return {"scout_map": json.dumps(res)}


def orchestrator_node(state: OverallState) -> dict[str, Any]:
    root = Path(state["repo_root"])
    prior = state.get("slice_results", [])
    verdict = state.get("verdict", {})
    prompt = (
        f"Produce disjoint Slice Briefs (slice_id, goal, owned_paths, readonly_refs, invariants, "
        f"verification_commands, expected_output, replan_if) for:\n{state['goal']}\n\n"
        f"Scout map:\n{state['scout_map']}\n\n"
        f"Prior slice returns (if replanning):\n{json.dumps(prior)}\n\n"
        f"Prior verifier verdict:\n{json.dumps(verdict)}"
    )
    plan = run_agent_cli(STACK.orchestrator, root, prompt, read_only=True)
    return {"slices": plan["slices"], "replan_count": state["replan_count"] + 1}


def fan_out_slices(state: OverallState) -> list[Send]:
    return [
        Send("executor", {"repo_root": state["repo_root"], "slice_brief": s})
        for s in state["slices"]
    ]


def executor_node(state: ExecutorState) -> dict[str, Any]:
    root = Path(state["repo_root"])
    brief = state["slice_brief"]
    wt = create_slice_worktree(root, brief["slice_id"])
    prompt = (
        "Execute ONLY this Slice Brief inside your isolated git worktree. "
        "Edit only owned_paths; allow at most one local fix attempt on failure. "
        "On a second failure, broken invariant, or unowned-file dependency, stop and return "
        "status='replan_needed'. Commit your verified slice edits before finishing.\n\n"
        f"{json.dumps(brief, indent=2)}"
    )
    result = run_agent_cli(STACK.executor, wt, prompt, read_only=False)
    result["worktree"] = str(wt)
    result["branch"] = f"slice/{brief['slice_id']}"
    return {"slice_results": [result]}


def triage_route(state: OverallState) -> Literal["orchestrator", "verifier", "__end__"]:
    needs_replan = [r for r in state["slice_results"] if r.get("status") != "completed"]
    if needs_replan:
        if state["replan_count"] < state["max_replans"]:
            return "orchestrator"
        return END
    return "verifier"


def verifier_node(state: OverallState) -> dict[str, Any]:
    root = Path(state["repo_root"])
    verify_wt = create_slice_worktree(root, "verify-integration")
    try:
        for res in state["slice_results"]:
            _git(verify_wt, "merge", "--no-ff", "--no-edit", res["branch"])
        prompt = (
            "You are a fresh-context independent Verifier. Inspect `git diff HEAD~1..HEAD` "
            "(and full diff against main) against all Slice Brief invariants and run every "
            "verification command directly. Return JSON: {\"passed\": bool, \"defects\": [str]}.\n\n"
            f"Slice Briefs:\n{json.dumps(state['slices'], indent=2)}"
        )
        verdict = run_agent_cli(STACK.verifier, verify_wt, prompt, read_only=False)
        return {"verdict": verdict}
    finally:
        cleanup_worktree(root, verify_wt)


def verdict_route(state: OverallState) -> Literal["orchestrator", "merge", "__end__"]:
    if state["verdict"].get("passed"):
        return "merge"
    if state["replan_count"] < state["max_replans"]:
        return "orchestrator"
    return END


def merge_node(state: OverallState) -> dict[str, Any]:
    root = Path(state["repo_root"])
    for res in state["slice_results"]:
        _git(root, "merge", "--no-ff", "--no-edit", res["branch"])
        cleanup_worktree(root, Path(res["worktree"]))
        _git(root, "branch", "-d", res["branch"])
    return {}


def build_graph():
    g = StateGraph(OverallState)
    g.add_node("scout", scout_node)
    g.add_node("orchestrator", orchestrator_node)
    g.add_node("executor", executor_node)
    g.add_node("verifier", verifier_node)
    g.add_node("merge", merge_node)

    g.add_edge(START, "scout")
    g.add_edge("scout", "orchestrator")
    g.add_conditional_edges("orchestrator", fan_out_slices, ["executor"])
    g.add_conditional_edges("executor", triage_route, {"orchestrator": "orchestrator", "verifier": "verifier", END: END})
    g.add_conditional_edges("verifier", verdict_route, {"orchestrator": "orchestrator", "merge": "merge", END: END})
    g.add_edge("merge", END)
    return g.compile()
```

---

## Operational Notes

- **Dependencies:** `pip install langgraph` plus whichever CLIs (`claude`, `codex`, `opencode`) are installed on `PATH`.
- **Clean replanning state:** On a real production runner, clear or partition `slice_results` per replan generation (e.g., store a dict keyed by `(replan_count, slice_id)` via a custom reducer) so stale slice branches from round 1 are cleaned up before round 2 merges.
- **Checkpointing:** Pass `checkpointer=SqliteSaver.from_conn_string("runs.sqlite")` to `g.compile(...)` for resumable multi-hour runs and trajectory replay.
