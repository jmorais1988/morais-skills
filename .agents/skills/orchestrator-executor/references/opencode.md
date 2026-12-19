# OpenCode Playbook

Orchestrator + Executor recipes for OpenCode using `opencode.json`, `.opencode/agents/*.md`, reasoning variants, and headless `opencode run`.

Effort inheritance warning: in OpenCode, pinning `model` on a subagent can drop the parent session's reasoning variant unless `variant` or `reasoningEffort` is set explicitly on that subagent. Always declare effort explicitly on every role agent.

---

## 1. Same-Family Default (`opencode.json`)

Default to one active provider family across all roles (`anthropic/*`, `openai/*`, or `google/*`). Example using the everyday Anthropic stack (`claude-opus-5-5` + `claude-sonnet-5-5` + `claude-haiku-5-5`, checked **`2026-12-19`**; swap `claude-opus-5-5` → `claude-fable-5-2` for the highest-stakes ceiling, or swap provider/model IDs from [`subagent-models`](../../subagent-models/SKILL.md) for other families):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "agent": {
    "plan": {
      "description": "Frontier Orchestrator: decomposes work into disjoint Slice Briefs without editing code.",
      "mode": "primary",
      "model": "anthropic/claude-opus-5-5",
      "reasoningEffort": "high",
      "tools": { "write": false, "edit": false }
    },
    "build": {
      "description": "Workhorse Executor: implements approved slices and runs verification commands.",
      "mode": "primary",
      "model": "anthropic/claude-sonnet-5-5",
      "reasoningEffort": "high"
    },
    "scout": {
      "description": "Fast read-only codebase explorer returning file and symbol maps.",
      "mode": "subagent",
      "model": "anthropic/claude-haiku-5-5",
      "reasoningEffort": "low",
      "tools": { "write": false, "edit": false, "bash": false }
    },
    "slice-executor": {
      "description": "Bounded slice worker editing only owned_paths and returning structured test output.",
      "mode": "subagent",
      "model": "anthropic/claude-sonnet-5-5",
      "reasoningEffort": "high"
    },
    "verifier": {
      "description": "Fresh-context high-stakes auditor inspecting git diff and rerunning tests directly.",
      "mode": "subagent",
      "model": "anthropic/claude-opus-5-5",
      "reasoningEffort": "xhigh",
      "tools": { "write": false, "edit": false }
    },
    "fixer": {
      "description": "Targeted defect fixer for verifier or gate failures (route trivial lint/typo nits to haiku-5-5 at low).",
      "mode": "subagent",
      "model": "anthropic/claude-opus-5-5",
      "reasoningEffort": "high"
    }
  }
}
```

---

## 2. Opt-In Multi-Provider Decorrelated Preset

Use cross-family routing **only when multiple provider keys are already active and configured** (here `ANTHROPIC_API_KEY`, `OPENAI_API_KEY`, and `GEMINI_API_KEY`). Decorrelate the `verifier` from the `slice-executor` first (`google/gemini-3.5-flash-lite` at `low` is also a lower-cost option for bulk read-only scouting):

```json
{
  "$schema": "https://opencode.ai/config.json",
  "agent": {
    "plan": {
      "mode": "primary",
      "model": "openai/gpt-6.3-astra",
      "reasoningEffort": "high",
      "tools": { "write": false, "edit": false }
    },
    "scout": {
      "mode": "subagent",
      "model": "google/gemini-helium",
      "reasoningEffort": "low",
      "tools": { "write": false, "edit": false, "bash": false }
    },
    "slice-executor": {
      "mode": "subagent",
      "model": "openai/gpt-6.2-sol",
      "reasoningEffort": "high"
    },
    "verifier": {
      "mode": "subagent",
      "model": "google/gemini-4-neon",
      "reasoningEffort": "xhigh",
      "tools": { "write": false, "edit": false }
    },
    "fixer": {
      "mode": "subagent",
      "model": "openai/gpt-6.3-astra",
      "reasoningEffort": "high"
    }
  }
}
```

Note on Gemini IDs & effort caps: use **`google/gemini-helium`** (**NOT** `google/gemini-4-helium`). Both `google/gemini-4-neon` and `google/gemini-helium` accept `xhigh`, while `google/gemini-4-carbon` caps at `high` (do not pass `xhigh`). Note also `openai/gpt-6.3-astra` rejects `none` and `minimal`.

---

## 3. Markdown Role Agents (`.opencode/agents/*.md`)

OpenCode auto-discovers role prompts placed in `.opencode/agents/`:

### `.opencode/agents/verifier.md`

```markdown
---
description: Fresh-context high-stakes code verifier inspecting git diff and test exit codes
mode: subagent
model: anthropic/claude-opus-5-5
variant: xhigh
---
You are an independent Verifier. Never trust Executor summaries.
Inspect `git diff` against the Slice Brief invariants and owned_paths, run every verification command directly, and report Pass or exact `file:line` defects.
```

*(Pin `anthropic/claude-fable-5-2` at `variant: xhigh` for highest-stakes ceiling sign-off.)*

### `.opencode/agents/slice-executor.md`

```markdown
---
description: Bounded slice executor operating inside owned_paths with strict Re-plan escalation
mode: subagent
model: anthropic/claude-sonnet-5-5
variant: high
---
Execute ONLY the assigned Slice Brief.
1. Edit only files in `owned_paths`.
2. Run every command in `verification_commands`.
3. Allow at most one local fix attempt on failure; on a second failure, broken invariant, or unowned-file dependency, stop and return `status: "replan_needed"`.
```

### `.opencode/agents/fixer.md`

```markdown
---
description: Targeted defect fixer resolving verifier or gate failures without broadening scope
mode: subagent
model: anthropic/claude-opus-5-5
variant: high
---
Fix ONLY the verified defects listed (exact file:line and repro) without touching unrelated files.
Re-run the affected verification commands and report exact exit codes.
Escalate to `variant: xhigh` (or `anthropic/claude-fable-5-2`) for subtle bugs; route trivial lint/typo nits to `anthropic/claude-haiku-5-5` at `variant: low`.
```

---

## 4. Headless CLI Fan-Out (`opencode run`)

Run each slice inside its own `git worktree` and pass `-m` and `--variant` explicitly so effort never drifts:

```bash
SLICE_ID="billing-retries"
git worktree add -B "slice/${SLICE_ID}" ".worktrees/${SLICE_ID}" HEAD

(
  cd ".worktrees/${SLICE_ID}"
  opencode run \
    -m openai/gpt-6.2-sol \
    --variant high \
    "Execute this Slice Brief strictly and output JSON matching Slice Return: $(cat ../../briefs/${SLICE_ID}.json)"
)

# Independent fresh-context verification after merging into .worktrees/verify
# Alternative ceiling: -m google/gemini-4-carbon --variant high
(
  cd ".worktrees/verify"
  opencode run \
    -m google/gemini-4-neon \
    --variant xhigh \
    "Audit git diff main..HEAD against ../../briefs/${SLICE_ID}.json and run all verification commands."
)
```
