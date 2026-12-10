---
name: orchestrator-executor
description: Four-role Orchestrator + Executor multi-agent architectures (Scout, Orchestrator, Executor, Verifier) - topology selection, self-contained slice briefs, Re-plan escalation triggers, git worktree isolation, parallel ticket wave pipelines with merge-time review and gate, cross-family verification, and harness playbooks for Antigravity, Claude Code, Codex CLI, OpenCode, and LangGraph. Use when designing, running, or reviewing multi-agent coding pipelines, parallel ticket waves, plan-then-execute workflows, parallel fan-out migrations, or agent swarms.
---

Separate planning, scouting, execution, and verification so frontier intelligence governs architecture and sign-off while high-throughput workhorses run isolated edit-and-test loops. Keep [`subagent-models`](../subagent-models/SKILL.md) as the single source of truth for per-vendor model rankings, published API model IDs, effort parameter names, and always-thinking HTTP-400 guardrails.

## When to escalate beyond a single subagent

- **Single subagent ([`subagent-models`](../subagent-models/SKILL.md)).** One bounded lookup, command check, doc read, or isolated sub-problem on one branch.
- **Orchestrator + Executor (this skill).** Multi-file features or migrations ($\ge 3$ files or modules), parallel fan-out work, multi-turn builds where frontier planning + workhorse execution saves cost and latency, or high-blast-radius edits that require independent verification.

## The four roles

Never collapse **Verifier** into **Executor**. An agent that wrote a diff is anchored to its own assumptions and misses bugs it just rationalised.

| Role | Tier | Permissions & Workspace | Model Selection | Effort |
|---|---|---|---|---|
| **Scout** | Trivial – Simple | Read-only (`read`, search, read-only shell), `workspace="inherit"` | Family's fast/flash rung (`claude-haiku-5-5`, `gemini-3.5-flash-lite` / `flash_lite`, `gpt-6-luna`, `deepseek-flash`) | `low` – `medium` |
| **Orchestrator** | Judgment – High-stakes | Read-only + task graph / spawn tools (**no direct code edits** on multi-slice work) | Family's top pick from [`subagent-models`](../subagent-models/SKILL.md) (`claude-fable-5-2`, `gemini-4-carbon`, `gpt-6.2-astra`, `MiniMax-M4`) held to session ceiling | `high` – `xhigh` |
| **Executor** | Simple – Judgment (per slice) | Full write + local test runner inside an **isolated workspace** (`git worktree`, `workspace="branch"`, or pre-validated disjoint `owned_paths`) | Family's coding workhorse (`claude-sonnet-5-5` or `claude-opus-5-5`, `gpt-6.2-sol`, `gemini-4-neon` or `gemini-4-hydrogen`, `MiniMax-M4`, `deepseek-flash`, `qwen4-max`) | `medium` – `high` |
| **Verifier** | High-stakes | Read-only + clean integration test runner in a **fresh context** | At or above Orchestrator rank | `xhigh` (or vendor ceiling: `high` on Carbon/Argon/Mistral/Nova/MiMo/Nemotron; `max` on DeepSeek/Kimi/GLM) |

- **Scout** gathers ground truth (files, symbols, stack traces, schemas) before planning so raw search noise never bloats the Orchestrator's context.
- **Orchestrator** owns decomposition, invariants, ownership boundaries, and replanning.
- **Executor** implements one bounded slice, runs its verification commands, and returns structured evidence or trips a `Re-plan if:` trigger.
- **Verifier** inspects the real `git diff` and executes deterministic build/test checks itself; it never trusts Executor prose.

## Cross-family routing policy

- **Same-family by default.** Run all four roles on the active session's model family using [`subagent-models`](../subagent-models/SKILL.md).
- **Environment-gated multi-provider upgrade.** Route across families *only* when multiple provider CLIs or API keys are already active and configured in the environment (or when the user explicitly requests it).
- **Decorrelate the Verifier first.** When two or more frontier families are configured, assign a different family to the **Verifier** before mixing Executor families (for example, `gemini-4-carbon` verifying Claude or Codex diffs, or `claude-fable-5-2` verifying Gemini or Codex diffs). Decorrelating review catches correlated blind spots without splitting tool conventions across parallel Executors.

### Reference stacks (checked `2026-12-08`)

| Preset | Scout | Orchestrator | Executor | Verifier |
|---|---|---|---|---|
| **Anthropic Native** | `claude-haiku-5-5` (`low`) | `claude-fable-5-2` (`high` / `xhigh`) | `claude-sonnet-5-5` (`medium` / `high`) or `claude-opus-5-5` (`high`) | `claude-fable-5-2` (`xhigh`) |
| **Google / Antigravity Native** | `gemini-3.5-flash-lite` or `flash_lite` (`low`) | `gemini-4-carbon` (`high`) | `gemini-4-neon` (`high`) or `gemini-4-hydrogen` (`medium` / `high`) | `gemini-4-carbon` (`high`) or `gemini-4-neon` (`xhigh`) |
| **OpenAI / Codex Native** | `gpt-6-luna` (`low`) | `gpt-6.2-astra` (`high` / `xhigh`) | `gpt-6.2-sol` (`medium` / `high`) | `gpt-6.2-astra` (`xhigh`) |
| **High-Efficiency Open-Weight API** | `deepseek-flash` (`low`) | `MiniMax-M4` (`xhigh`) or `kimi-k3.1-pro` (`high`) | `deepseek-flash` (`high`), `MiniMax-M4` (`medium` / `high`), or `qwen4-max` (`high`) | `MiniMax-M4` (`xhigh`) or `glm-5.4` (`max`) |
| **Multi-Provider Decorrelated** *(opt-in when multiple CLIs/keys are active)* | `claude-haiku-5-5` or `gemini-3.5-flash-lite` (`low`) | `claude-fable-5-2` (`high`) or `gemini-4-carbon` (`high`) | `gpt-6.2-sol`, `claude-sonnet-5-5`, or `gemini-4-neon` (`high`) | Opposite frontier family from Executor (`gemini-4-carbon` `high` or `claude-fable-5-2` `xhigh`) |

Apply every API effort safeguard from [`subagent-models`](../subagent-models/SKILL.md): always send effort explicitly, never send `none` to always-thinking flagships (`gpt-6.2-*`, `gemini-4-*`, `mistral-large-4`, `kimi-k3.1-pro`, `glm-5.4`, `MiniMax-M4`), and never throttle thinking by shrinking `max_output_tokens` / `max_tokens`.

## Topology selection

Pick the simplest topology whose isolation and coordination guarantees match the job:

| Topology | Harnesses | Isolation & Concurrency | Use when | Primary failure mode |
|---|---|---|---|---|
| **T1: Two-Phase Turn Hand-off** | Antigravity `plan_execute_protocol`, Claude Code `opusplan`, OpenCode `plan`→`build` | Single branch, sequential turns | 1–5 tightly coupled files where parallel edits would collide | Executor improvising past a broken assumption instead of handing back |
| **T2: Programmatic DAG / Map-Reduce** | Antigravity `run_workflow`, LangGraph `StateGraph` + `Send`, Python `asyncio` SDKs | 5–50 concurrent slices; isolated branch/worktree per mutating slice | Repo-wide migrations, multi-module refactors, fan-out audits, multi-angle reviews | Schema drift, fail-fast batch cancellation, or shared working-tree races |
| **T3: Persistent Peer Swarm + Board** | Antigravity `/swarm`, Claude Code Agent Teams | 2–8 persistent named workers in `share`/`branch` workspaces | Multi-hour cross-subsystem builds (backend + frontend + tests) whose interfaces co-evolve | Stalled hand-offs, diverging contracts, or unmerged branches deleted on kill |
| **T4: Cross-Harness Worktree Control Plane** | External Python/LangGraph supervisor driving `claude -p`, `codex exec`, `agy`, `opencode run` | OS-level `git worktree` per slice across multiple vendors | Cross-family decorrelated verification, quota resilience, CI/batch factories | Merge conflicts on long-lived worktrees and CLI flag/auth drift |

## Handoff contracts & escalation

### Slice Brief (Orchestrator → Executor)

Compile a **self-contained brief** per slice. Never forward the Orchestrator's raw chat transcript.

```json
{
  "slice_id": "auth-token-refresh",
  "goal": "Implement sliding refresh token rotation without breaking existing session cookies.",
  "owned_paths": ["src/auth/refresh.ts", "tests/auth/refresh.test.ts"],
  "readonly_refs": ["src/auth/types.ts", "docs/session-spec.md"],
  "invariants": [
    "Existing Bearer token header contract stays backward compatible",
    "No new runtime dependencies"
  ],
  "verification_commands": [
    "npm test -- tests/auth/refresh.test.ts",
    "npm run typecheck"
  ],
  "expected_output": "All refresh tests pass and typecheck exits 0 with zero errors.",
  "replan_if": [
    "Verification fails twice after one local fix attempt",
    "Fix requires editing files outside owned_paths",
    "Observed code or schema contradicts readonly_refs or invariants"
  ],
  "budget": { "max_turns": 25, "max_retries": 1 }
}
```

### Slice Return (Executor → Orchestrator / Verifier)

```json
{
  "slice_id": "auth-token-refresh",
  "status": "completed | blocked | replan_needed",
  "changed_files": ["src/auth/refresh.ts", "tests/auth/refresh.test.ts"],
  "verification_runs": [
    { "command": "npm test -- tests/auth/refresh.test.ts", "exit_code": 0, "summary": "14 passed" }
  ],
  "triggered_replan_rule": null,
  "surprises": []
}
```

### Escalation rule (inverted ceiling)

Because Executors run below the Orchestrator's rank, they cannot silently absorb architectural surprises:

1. **First local failure:** Executor diagnoses and attempts one targeted fix inside `owned_paths`.
2. **Second failure, unowned file edit, or broken invariant:** Executor stops immediately and returns `status: "replan_needed"` with `triggered_replan_rule` and exact observed output.
3. **Orchestrator response:** Split the slice, tighten the spec, reassign `owned_paths`, or promote *only* that hard slice to a frontier Executor model. Never burn retries by re-running the identical prompt at the same tier.

## Five hard anti-patterns

1. **Transcript dumping.** Passing full Orchestrator history poisons Executor context with rejected hypotheses and causes context rot.
2. **Shared mutable working tree under parallelism.** Never dispatch concurrent mutating Executors onto `workspace="inherit"` unless `owned_paths` are statically disjoint and verified before spawn; prefer `git worktree` or `workspace="branch"`.
3. **Silent improvisation past a broken contract.** An Executor that rewrites unowned files or relaxes tests to make a check pass invalidates every sibling slice.
4. **Trusting Executor prose during verification.** Verifier must inspect `git diff` and execute deterministic build/test commands in a clean integration worktree.
5. **Unbounded same-tier retry loops.** Cap local retries at 1 and Orchestrator re-dispatches per slice at 2 before escalating model tier or stopping to report the block.

## Harness playbooks

Read the reference matching your active runtime before writing configs, workflows, or supervisor scripts:

| Playbook | When to read |
|---|---|
| [`references/parallel-ticket-pipeline.md`](references/parallel-ticket-pipeline.md) | Running wave-based parallel ticket implementation across git worktrees with single merge-time review + gate, risk-tiered reviewer models, and serialized landing |
| [`references/antigravity.md`](references/antigravity.md) | Running `plan_execute_protocol`, `run_workflow` Python DAGs, `/swarm` boards, headless `agy -p` subprocesses, or the `google-antigravity` SDK |
| [`references/claude-code.md`](references/claude-code.md) | Configuring `.claude/agents/*.md`, `opusplan`, Agent Teams, or headless `claude -p --worktree` pipelines |
| [`references/codex-cli.md`](references/codex-cli.md) | Setting up `.codex/config.toml` and `git worktree` fan-out via `codex exec` |
| [`references/opencode.md`](references/opencode.md) | Configuring `opencode.json`, `.opencode/agents/*.md`, reasoning variants, and `opencode run` |
| [`references/langgraph-worktree-runner.md`](references/langgraph-worktree-runner.md) | Building a standalone Python / LangGraph `StateGraph` + `Send` cross-harness `git worktree` supervisor |
