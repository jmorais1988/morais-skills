# Claude Code Playbook

Orchestrator + Executor recipes for Claude Code using `opusplan` (T1), `.claude/agents/*.md` worktree-isolated subagents (T2), Agent Teams (T3), and headless `claude -p` pipelines (T4).

Model alias warning (from [`subagent-models`](../../subagent-models/SKILL.md)): in Claude Code, the alias `opus` resolves to **`claude-opus-5-5`**, not `claude-fable-5-2`. On a Fable 5.2 session, pin `model: claude-fable-5-2` (or omit/inherit) for Orchestrator and Verifier agents so they do not silently downgrade.

---

## 1. T1: Two-Phase `opusplan` / Plan Mode

- Run Plan Mode on `claude-fable-5-2` (`effort: high` or `xhigh`) to inspect the repo and author the slice plan + `Re-plan if:` triggers.
- Switch to `claude-sonnet-5-5` (`effort: high`) or `claude-opus-5-5` (`effort: high`) for execution.
- Set `CLAUDE_CODE_SUBAGENT_EFFORT` when you want a default effort floor/cap for spawned subagents that omit frontmatter `effort`.

---

## 2. Role Definitions in `.claude/agents/*.md`

Store project-scoped role agents under `.claude/agents/` (or global ones in `~/.claude/agents/`). Setting `isolation: worktree` on mutating Executors automatically gives each concurrent spawn its own temporary Git worktree under `.claude/worktrees/`.

### `.claude/agents/scout.md`

```markdown
---
name: scout
description: Read-only codebase scout. Use before planning to locate target files, symbols, call sites, and test commands.
model: claude-haiku-5-5
effort: low
tools: [Read, Grep, Glob]
---
Locate the exact files, line ranges, symbols, and existing test commands relevant to the request.
Return a concise structured map with zero code edits and zero speculation.
```

### `.claude/agents/slice-executor.md`

```markdown
---
name: slice-executor
description: Executes one bounded implementation slice inside an isolated git worktree and runs its verification commands.
model: claude-sonnet-5-5
effort: high
isolation: worktree
tools: [Read, Edit, Write, Bash, Grep, Glob]
---
You are a bounded Slice Executor. Follow the provided Slice Brief strictly:
1. Modify ONLY files listed in `owned_paths`.
2. Run every command in `verification_commands` and capture exact exit codes and key output.
3. If a check fails, make at most one targeted local fix attempt.
4. On a second verification failure, a needed edit outside `owned_paths`, or any broken invariant, stop immediately and return `status: "replan_needed"` naming the triggered rule and observed output.
```

### `.claude/agents/verifier.md`

```markdown
---
name: verifier
description: Fresh-context high-stakes verifier that audits git diffs and reruns deterministic checks independently.
model: claude-fable-5-2
effort: xhigh
tools: [Read, Grep, Glob, Bash]
---
You are an independent Verifier. Never trust Executor summaries.
1. Inspect `git diff` line by line against the Slice Brief invariants and `owned_paths`.
2. Execute the verification commands directly and verify exit codes.
3. Return a Pass/Fail verdict listing exact `file:line` defects if anything fails or violates scope.
```

---

## 3. T3: Persistent Peer Swarm via Agent Teams

Enable experimental Agent Teams in `~/.claude/settings.json` for interactive multi-subsystem builds where teammates need a shared task list and direct peer mailboxes:

```json
{
  "env": {
    "CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS": "1"
  }
}
```

Operational rules:
- **Interactive sessions only:** headless `claude -p` falls back to standard hierarchical subagents even when `CLAUDE_CODE_EXPERIMENTAL_AGENT_TEAMS=1` is set.
- Give the Lead (Orchestrator) read/coordinate responsibility and assign each Teammate a disjoint module + `isolation: worktree`.
- Require a final fresh-context `verifier` run on the merged integration branch before closing the task list.

---

## 4. T4: Headless `claude -p` + `--worktree` + `--json-schema`

For external orchestrators (shell scripts, CI, or the LangGraph runner in [`references/langgraph-worktree-runner.md`](langgraph-worktree-runner.md)), invoke Claude Code non-interactively with strict JSON schema output and worktree isolation:

```bash
SLICE_SCHEMA='{
  "type": "object",
  "properties": {
    "slice_id": { "type": "string" },
    "status": { "type": "string", "enum": ["completed", "blocked", "replan_needed"] },
    "changed_files": { "type": "array", "items": { "type": "string" } },
    "verification_summary": { "type": "string" },
    "triggered_replan_rule": { "type": ["string", "null"] }
  },
  "required": ["slice_id", "status", "changed_files", "verification_summary", "triggered_replan_rule"]
}'

# Isolated Executor slice
claude -p \
  --worktree slice-auth-refresh \
  --model claude-sonnet-5-5 \
  --output-format json \
  --json-schema "$SLICE_SCHEMA" \
  "Execute this Slice Brief strictly and return JSON: $(cat briefs/auth-refresh.json)"

# Independent Verifier on merged integration branch (read-only audit + tests)
claude -p \
  --model claude-fable-5-2 \
  --output-format json \
  "Audit git diff main..HEAD against briefs/auth-refresh.json and run its verification commands."
```
