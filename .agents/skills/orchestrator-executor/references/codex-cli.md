# OpenAI Codex CLI Playbook

Orchestrator + Executor recipes for OpenAI's Codex CLI (`codex exec`) combining `.codex/config.toml` defaults, per-role runtime `-c` overrides, strict sandbox boundaries (`-s`), and parallel `git worktree` fan-out.

Reasoning safeguard (from [`subagent-models`](../../subagent-models/SKILL.md)): `gpt-6.2-astra`, `gpt-6.2-sol`, and `gpt-6-astra` reject `model_reasoning_effort=none` with HTTP 400. Always set `low` as the floor.

---

## 1. Base Project Config (`.codex/config.toml`)

Keep the project default on the high-throughput coding workhorse (`gpt-6.2-sol`, 61.5% on Terminal-Bench 4.1 at ~1/5th Astra's run cost) and override model, sandbox, and reasoning effort per role on the CLI:

```toml
# .codex/config.toml (or ~/.codex/config.toml)
model = "gpt-6.2-sol"
model_reasoning_effort = "high"
approval_policy = "on-request"
sandbox_mode = "workspace-write"
web_search = "cached"
```

---

## 2. Role Invocations via `codex exec`

Use `-s read-only` for Scouts and Orchestrators so they cannot mutate files, and `-s workspace-write` inside dedicated `git worktree` directories for Executors and integration Verifiers.

### Scout (fast discovery, read-only)

```bash
codex exec \
  -m gpt-6-luna \
  -c model_reasoning_effort=low \
  -s read-only \
  --json \
  --output-schema schemas/scout.schema.json \
  "Locate all files, symbols, and existing test commands relevant to: <GOAL>."
```

### Orchestrator (frontier decomposition, read-only)

```bash
codex exec \
  -m gpt-6.2-astra \
  -c model_reasoning_effort=high \
  -s read-only \
  --json \
  --output-schema schemas/plan.schema.json \
  "Produce disjoint Slice Briefs with owned_paths, verification_commands, and replan_if triggers from this scout map: $(cat out/scout.json)"
```

### Executor (isolated `git worktree`, workhorse model)

```bash
SLICE_ID="auth-token-refresh"
WT=".worktrees/${SLICE_ID}"

git worktree add -B "slice/${SLICE_ID}" "$WT" HEAD

codex exec \
  -C "$WT" \
  -m gpt-6.2-sol \
  -c model_reasoning_effort=high \
  -s workspace-write \
  --json \
  --output-schema schemas/slice-return.schema.json \
  "Execute this Slice Brief strictly inside your worktree. Edit only owned_paths; on a 2nd verification failure or broken invariant return status='replan_needed'. Brief: $(cat briefs/${SLICE_ID}.json)"
```

### Independent Verifier (clean integration worktree, frontier `xhigh`)

```bash
git worktree add --detach .worktrees/verify HEAD
# Merge or cherry-pick completed slice branches into .worktrees/verify first, then verify:

codex exec \
  -C .worktrees/verify \
  -m gpt-6.2-astra \
  -c model_reasoning_effort=xhigh \
  -s workspace-write \
  --json \
  --output-schema schemas/verdict.schema.json \
  "Inspect git diff main..HEAD against the Slice Briefs and run every verification command directly. Return pass/fail with exact file:line defects."
```

---

## 3. Parallel Worktree Fan-Out Pattern (PowerShell & Bash)

### PowerShell (Windows)

```powershell
$slices = Get-Content "out/slices.json" | ConvertFrom-Json
$jobs = foreach ($s in $slices) {
    $id = $s.slice_id
    $wt = ".worktrees/$id"
    git worktree add -B "slice/$id" $wt HEAD | Out-Null
    $brief = $s | ConvertTo-Json -Depth 10 -Compress
    Start-Job -ScriptBlock {
        param($wtPath, $briefJson, $outPath)
        codex exec -C $wtPath -m gpt-6.2-sol -c model_reasoning_effort=high `
            -s workspace-write --json --output-schema schemas/slice-return.schema.json `
            "Execute this Slice Brief strictly and return JSON: $briefJson" |
            Set-Content -Path $outPath -Encoding UTF8
    } -ArgumentList $wt, $brief, "out/return-$id.json"
}
$jobs | Wait-Job | Receive-Job
$jobs | Remove-Job
```

### Cleanup rule

Never remove a slice worktree until the Verifier passes and the branch is merged (or the diff is archived):

```bash
git worktree remove .worktrees/verify
git worktree remove ".worktrees/${SLICE_ID}"
git branch -d "slice/${SLICE_ID}"
```
