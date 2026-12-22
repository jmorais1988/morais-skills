# Claude Code Playbook

Orchestrator + Executor recipes for Claude Code using `opusplan` (T1), `.claude/agents/*.md` worktree-isolated subagents (T2), Agent Teams (T3), and headless `claude -p` pipelines (T4).

Model stack & effort note (from [`subagent-models`](../../subagent-models/SKILL.md), checked **`2026-12-22`**):
- **Core stack:** `claude-opus-5-6` ($4/$20) + `claude-sonnet-5-6` ($2/$10). In Claude Code, the aliases `opus`, `sonnet`, and `haiku` resolve to `claude-opus-5-6`, `claude-sonnet-5-6`, and `claude-haiku-5-5` respectively (`claude-fable-5-2` is obsolete — use `claude-opus-5-6` for all frontier planning, review, and ceiling sign-off).
- **Anthropic API & Claude Code Scout tier:** `claude-haiku-5-5` ($0.10/$0.50) is the fast Scout / trivial-nit tier (20x cheaper than Sonnet).
- **Effort levels & harness mismatch:** `--effort low | medium | high | xhigh | max` works natively on **all three** active models (`claude-opus-5-6`, `claude-sonnet-5-6`, `claude-haiku-5-5`) in Claude Code and the Anthropic API (all default to `medium`). By contrast, **Antigravity caps Claude at `high`** (no `xhigh`/`max`) and omits `claude-haiku-5-5`.
- **Always-on adaptive thinking:** across Opus 5.6, Sonnet 5.6, and Haiku 5.5, thinking is always on and rejects `disabled`.

---

## 1. T1: Two-Phase `opusplan` / Plan Mode

- Run Plan Mode on `claude-opus-5-6` (`effort: high`, or `xhigh` for the hardest design/security plans).
- Switch to `claude-sonnet-5-6` (`effort: high`) for execution (`medium` for mechanical slices, `xhigh` for tricky slices in Claude Code / API).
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

*(Cap Scout at `medium`; on Antigravity where `claude-haiku-5-5` is unavailable, use `claude-sonnet-5-6` at `low`/`medium`.)*

### `.claude/agents/slice-executor.md`

```markdown
---
name: slice-executor
description: Executes one bounded implementation slice inside an isolated git worktree and runs its verification commands.
model: claude-sonnet-5-6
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

*(Use `effort: medium` for mechanical slices and `effort: xhigh` for tricky concurrency/state-machine slices on Anthropic API / Claude Code; Antigravity caps Claude at `high`.)*

### `.claude/agents/verifier.md`

```markdown
---
name: verifier
description: Fresh-context high-stakes verifier that audits git diffs and reruns deterministic checks independently.
model: claude-opus-5-6
effort: xhigh
tools: [Read, Grep, Glob, Bash]
---
You are an independent Verifier. Never trust Executor summaries.
1. Inspect `git diff` line by line against the Slice Brief invariants and `owned_paths`.
2. Execute the verification commands directly and verify exit codes.
3. Return a Pass/Fail verdict listing exact `file:line` defects if anything fails or violates scope.
```

*(Use `effort: medium` for routine UI/tooling reviews, `effort: high` for standard reviews, and `effort: xhigh` — or `max` on Anthropic API / Claude Code — for highest-stakes ceiling sign-off. On Antigravity, cap `claude-opus-5-6` at `high`.)*

### `.claude/agents/fixer.md`

```markdown
---
name: fixer
description: Targeted defect fixer for verifier or gate failures inside an isolated git worktree.
model: claude-opus-5-6
effort: high
isolation: worktree
tools: [Read, Edit, Write, Bash, Grep, Glob]
---
You are a targeted Fixer handling verified defects from a review or gate failure.
1. Fix ONLY the listed defects (exact file:line / repro) without broadening scope.
2. Re-run the affected verification commands and report exact exit codes.
3. Stop and escalate to the Orchestrator if fixing requires architectural changes outside the failing invariant.
```

*(Escalate to `effort: xhigh` for subtle concurrency/security bugs on Claude Code / API. For trivial lint/formatting/typo nits only, spawn a lightweight fixer on `claude-haiku-5-5` at `effort: low` in Claude Code / API, or `claude-sonnet-5-6` at `effort: low` on Antigravity.)*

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

# Read-only Scout
claude -p \
  --model claude-haiku-5-5 \
  --effort low \
  --output-format json \
  "Locate all files, symbols, and test commands relevant to briefs/auth-refresh.json. Do not edit files."

# Isolated Executor slice (use --effort xhigh for tricky slices, or --effort medium for mechanical work)
claude -p \
  --worktree slice-auth-refresh \
  --model claude-sonnet-5-6 \
  --effort high \
  --output-format json \
  --json-schema "$SLICE_SCHEMA" \
  "Execute this Slice Brief strictly and return JSON: $(cat briefs/auth-refresh.json)"

# Independent Verifier on merged integration branch (read-only audit + tests)
# Escalate to --effort max for highest-stakes ceiling sign-off if needed.
claude -p \
  --model claude-opus-5-6 \
  --effort xhigh \
  --output-format json \
  "Audit git diff main..HEAD against briefs/auth-refresh.json and run its verification commands."

# Targeted Fixer on real defects (use --effort xhigh for subtle bugs)
claude -p \
  --worktree fix-auth-refresh \
  --model claude-opus-5-6 \
  --effort high \
  --output-format json \
  "Fix ONLY these verified defects and re-run affected checks: $(cat out/defects.json)"

# Trivial lint/typo nit Fixer (Claude Code / API) — use claude-sonnet-5-6 --effort low on Antigravity
claude -p \
  --worktree fix-auth-nits \
  --model claude-haiku-5-5 \
  --effort low \
  --output-format json \
  "Apply ONLY these lint/typo fixes and re-run lint: $(cat out/nits.json)"
```
