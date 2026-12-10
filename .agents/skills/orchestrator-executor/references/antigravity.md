# Antigravity Playbook

Orchestrator + Executor recipes across Antigravity's five surfaces: `plan_execute_protocol` (T1), `run_workflow` Python DAGs (T2), `/swarm` (T3), headless `agy -p` subprocesses (T4), and the `google-antigravity` Python SDK.

Model tier note (from [`subagent-models`](../../subagent-models/SKILL.md)): Antigravity's `invoke_subagent` and `run_workflow` `model` argument accepts the fixed enum `flash_lite | flash | pro | inherit` (not raw API model IDs). In two-phase Plan/Execute mode (`plan_execute_protocol`), `exit_plan_mode` steps the execution turn down one rung from `Model Selection`:

| Session `Model Selection` | Planning turn | Execution turn | `Model: "inherit"` (from execution) | `Model: "pro"` (from execution) |
|---|---|---|---|---|
| **Gemini 4 Carbon** | Gemini 4 Carbon | **Gemini 4 Neon** | **Gemini 4 Neon** (use for Judgment / High-stakes) | **Gemini 4 Hydrogen** (steps down!) |
| **Gemini 4 Neon** | Gemini 4 Neon | **Gemini 4 Hydrogen** | **Gemini 4 Hydrogen** | **Gemini 4 Hydrogen** |

Verify the resolved model on the first spawn of a session or phase by reading the `model` field of the first `PLANNER_RESPONSE` line in the subagent's `transcript.jsonl`. If a session's execution turn sits below the model the user requested, inform the user to raise `Model Selection` instead of passing `model="pro"`.

---

## 1. T1: Two-Phase Turn Hand-off (`plan_execute_protocol`)

In Antigravity's built-in Plan/Execute mode, the planning turn runs on the frontier model (e.g. Gemini 4 Carbon) and `exit_plan_mode` hands off to a faster execution model.

- **Orchestrator turn checklist:**
  - Read all relevant files and run read-only checks yourself (or via `research` subagents).
  - Write the `exit_plan_mode(plan=...)` payload as a **self-contained contract**: exact absolute paths, symbol names, code/edit specs, exact shell commands + expected outputs, and a concrete **`Re-plan if:`** section.
  - Assume nothing outside the conversation or plan text survives into the execution turn.
- **Executor turn checklist:**
  - Follow the plan in order without inventing parallel designs.
  - First failure on a step: diagnose and fix locally.
  - Second failure, missing assumption, or any `Re-plan if:` condition: stop immediately and call `enter_plan_mode(reason=...)` with observed outputs and options.

---

## 2. T2: Programmatic DAG with `run_workflow`

Use `run_workflow` when fanning out over 3–50 independent slices or running staged pipelines (`Scout → Plan → Parallel Execute → Persistent Verifier`).

### Key `run_workflow` mechanics to respect
- **`parallel()` is fail-fast:** if one child raises (or ends without calling `finish`), `parallel()` cancels all sibling agents. To avoid cancelling 9 healthy slices when 1 slice hits a blocker, put `"status": "completed" | "blocked" | "replan_needed"` in the Executor's `schema` so blocked slices return cleanly instead of failing the call.
- **Workspace isolation:** pass `workspace="branch"` for concurrent mutating Executors; keep `workspace="inherit"` for read-only Scouts and Verifiers.
- **Persistent Verifier:** assign `verifier = agent(...)` without awaiting it, then call `await verifier(prompt, schema)` across multiple check-and-recheck turns, and release with `del verifier`.

### Reusable DAG template

```python
import json

SLICE_PLAN_SCHEMA = {
    "type": "object",
    "properties": {
        "slices": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {
                    "slice_id": {"type": "string"},
                    "goal": {"type": "string"},
                    "owned_paths": {"type": "array", "items": {"type": "string"}},
                    "verification_commands": {"type": "array", "items": {"type": "string"}},
                    "replan_if": {"type": "array", "items": {"type": "string"}},
                },
                "required": ["slice_id", "goal", "owned_paths", "verification_commands", "replan_if"],
            },
        }
    },
    "required": ["slices"],
}

SLICE_RETURN_SCHEMA = {
    "type": "object",
    "properties": {
        "slice_id": {"type": "string"},
        "status": {"type": "string", "enum": ["completed", "blocked", "replan_needed"]},
        "changed_files": {"type": "array", "items": {"type": "string"}},
        "verification_summary": {"type": "string"},
        "triggered_replan_rule": {"type": ["string", "null"]},
    },
    "required": ["slice_id", "status", "changed_files", "verification_summary", "triggered_replan_rule"],
}

VERDICT_SCHEMA = {
    "type": "object",
    "properties": {
        "passed": {"type": "boolean"},
        "defects": {"type": "array", "items": {"type": "string"}},
    },
    "required": ["passed", "defects"],
}

# Phase 1: Scout (read-only, fast tier)
phase("Scout")
target_map = await agent(
    f"Locate all modules impacted by: {args['goal']}. Return file paths, symbols, and existing test commands.",
    schema={"type": "string"},
    role="Codebase scout",
    type_name="research",
    workspace="inherit",
    model="flash_lite",
)

# Phase 2: Orchestrator decomposes into disjoint slices (frontier via inherit)
phase("Plan")
plan = await agent(
    f"Decompose this goal into disjoint slices with explicit owned_paths and verification_commands.\n"
    f"Goal: {args['goal']}\nScout findings:\n{target_map}",
    schema=SLICE_PLAN_SCHEMA,
    role="Slice orchestrator",
    workspace="inherit",
    model="inherit",
)

# Phase 3: Parallel isolated Executors (workhorse tier, branch workspace per slice)
phase("Execute")
def run_slice(s):
    brief = json.dumps(s, indent=2)
    return agent(
        f"Execute ONLY this slice inside your branched workspace. "
        f"Do not edit outside owned_paths. On a 2nd verification failure or assumption break, "
        f"return status='replan_needed' instead of failing.\n\nBrief:\n{brief}",
        schema=SLICE_RETURN_SCHEMA,
        role=f"Executor: {s['slice_id']}",
        workspace="branch",
        model="flash",
    )

results = await parallel(plan["slices"], run_slice)
replan_needed = [r for r in results if r["status"] != "completed"]
log(f"Executed {len(results)} slices; {len(replan_needed)} need replan.")

# Phase 4: Persistent fresh-context Verifier (frontier via inherit)
phase("Verify")
verifier = agent(
    "You are an independent high-stakes code verifier. Inspect actual git diffs and run verification commands directly. Never trust executor prose.",
    role="Independent verifier",
    workspace="inherit",
    model="inherit",
)
verdict = await verifier(
    f"Audit slice results and report pass/fail with exact file:line defects:\n{json.dumps(results, indent=2)}",
    VERDICT_SCHEMA,
)
del verifier

print(json.dumps({"results": results, "verdict": verdict}, indent=2))
```

---

## 3. T3: Persistent Peer Swarm (`/swarm`)

Use `/swarm` only when the user invokes `/swarm` or a swarm is already active.

- **Workspace rule:** give concurrent authors `workspace="share"` (shared repo storage, separate working copy) or `workspace="branch"` (isolated clone). Keep read-only Scouts and Verifiers on `workspace="inherit"`.
- **Sharded workers:** pass `tasks=[...]` on `swarm(action="add", name="exec", tasks=[...], workspace="share", brief=...)` to spawn homogeneous `<name>-1..k` workers with one slice brief each.
- **Model pinning:** leave `model` unset to inherit the coordinator's model, or call `swarm(action="models")` to pick a lower workhorse tier for Executors while keeping the coordinator and Verifier on the frontier model. Use `swarm(action="model", ...)` only on quota/capacity exhaustion or explicit user request — never `kill` and `add` to switch models.
- **Mandatory landing rule:** **merge or land every worker's edits/branch before calling `swarm(action="kill")`**, because `kill` permanently deletes `share` and `branch` workspaces.

---

## 4. T4: Headless `agy -p` Subprocesses (Exact Model + Effort Pinning)

When you need exact model and reasoning-effort pinning per worker (for example, `gemini-4-hydrogen-high` builders and risk-tiered `gemini-4-neon-{medium,high,xhigh}` reviewers) instead of `invoke_subagent`'s fixed `flash_lite | flash | pro | inherit` enum, spawn headless `agy` subprocesses directly in each slice's `git worktree`:

- `agy` uses the subprocess working directory (`cwd`) as its workspace — run each builder with `cwd` set to its worktree.
- **Flag ordering matters:** `-p` takes the immediately following argument as its prompt, so put all flags (`--model`, `--mode`, `--print-timeout`, `--add-dir`, etc.) **before** `-p "<prompt>"` (never `agy -p --model ...`).
- Run `agy models` to verify exact model+effort IDs available in the active account (e.g., `gemini-4-hydrogen-high`, `gemini-4-hydrogen-xhigh`, `gemini-4-neon-medium`, `gemini-4-neon-high`, `gemini-4-neon-xhigh`, `gemini-4-carbon-high`, `claude-sonnet-5-5-high`, `claude-opus-5-5-high`).
- Pass `--print-timeout 0` (wait until the turn completes; avoid short timeouts like `20m` when parallel builders contend on a shared build/test lock, since queue waits can push healthy builders past the deadline). Omit `--mode auto` unless confirmed available on the account (it warns and falls back to default mode otherwise); add `--dangerously-skip-permissions` when unattended lock/test commands require auto-approval, and `--output-format json --json-schema ...` when structured return JSON is needed.

### Isolated Builder (inside worktree `cwd`)

```bash
agy \
  --model gemini-4-hydrogen-high \
  --print-timeout 0 \
  --dangerously-skip-permissions \
  -p "Execute this ticket brief strictly inside your worktree, using TDD and committing small steps on your branch..."
```

Use `--model gemini-4-hydrogen-xhigh` for tricky state-machine, concurrency, or security tickets.

### Read-Only Merge Reviewer (inspecting git diff from outside or without touching the frozen worktree)

```bash
agy \
  --model gemini-4-neon-high \
  --mode plan \
  --print-timeout 15m \
  -p "Run a two-axis review (Standards + Spec) of git diff main...${REBASED_SHA} from git only. Do not edit any files."
```

Pick `gemini-4-neon-medium` for routine UI/tooling, `gemini-4-neon-high` for core/multi-module logic, and `gemini-4-neon-xhigh` (or `gemini-4-carbon-high`) for security, concurrency, or data-loss changes.

---

## 5. Google Antigravity Python SDK (`google-antigravity`)

For custom Python Orchestrator + Executor applications built on the SDK:

```python
from google.antigravity import Agent, LocalAgentConfig, types

scout = types.SubagentConfig(
    name="scout",
    description="Read-only codebase explorer returning file and symbol maps.",
    model="gemini-3.5-flash-lite",
    capabilities=types.SubagentCapabilities(
        enabled_tools=[types.BuiltinTools.VIEW_FILE, types.BuiltinTools.GREP_SEARCH],
    ),
)

executor = types.SubagentConfig(
    name="executor",
    description="Implements a single bounded slice and runs its verification tests.",
    model="gemini-4-neon",
    capabilities=types.SubagentCapabilities(
        enabled_tools=[
            types.BuiltinTools.VIEW_FILE,
            types.BuiltinTools.WRITE_FILE,
            types.BuiltinTools.EDIT_FILE,
            types.BuiltinTools.RUN_COMMAND,
        ],
    ),
)

verifier = types.SubagentConfig(
    name="verifier",
    description="Fresh-context high-stakes auditor checking git diff and test exit codes.",
    model="gemini-4-carbon",
    capabilities=types.SubagentCapabilities(
        enabled_tools=[types.BuiltinTools.VIEW_FILE, types.BuiltinTools.RUN_COMMAND],
    ),
)

orchestrator_config = LocalAgentConfig(
    model="gemini-4-carbon",
    subagents=[scout, executor, verifier],
    capabilities=types.CapabilitiesConfig(
        enable_subagents=True,
        max_subagent_depth=2,
        allowed_subagents=["scout", "executor", "verifier"],
    ),
)
```
