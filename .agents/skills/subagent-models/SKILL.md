---
name: subagent-models
description: Model and reasoning effort for a subagent. Use before spawning any subagent (Agent tool, workflow agent, swarm worker, another CLI's subagent, or SDK subagent), and when a vendor releases a model or a ranking row needs re-checking.
---

Every subagent gets a tier, and the tier gives its model and its effort. Name both on every spawn: a spawn without a model inherits the session's model, and a spawn without an effort takes the vendor's default (often `high`, `max` or `disabled`).

## Tier

Pick the lowest tier the task clearly fits; when in doubt, go one tier up.

- **Trivial.** One known target, no interpretation: read a named file or symbol and return it, run a given command and report its output, run a linter or formatter, or apply an edit you have already written out verbatim.
- **Simple.** No judgment calls, but some breadth: codebase searches and exploration, doc lookups, summarising what existing code does, running tests and extracting failures, or mechanical multi-site edits that follow a spec you have already written.
- **Judgment.** Planning, design, debugging, writing new logic or edge-case tests, refactoring without a step-by-step recipe, and any task you can't confidently call simple.
- **High-stakes.** Judgment where a mistake is costly, subtle or hard to reverse: code or security review, verifying another agent's work, concurrency or data-loss debugging, schema and API migrations.

## Model

Use your own family's row, whatever model you are running as. Claude runs trivial tasks on `claude-haiku-5-5`, simple ones on `claude-sonnet-5-5`, and judgment and high-stakes ones on `claude-fable-5-2`. Every other family runs single subagents across all four tiers on its one pick: rank alone decides, never cost (see *Harness surface* below for tier-enum tools and high-fan-out batches). Then hold the pick to your ceiling.

| Family | Ranking (best → worst) | Subagent model | Checked |
|---|---|---|---|
| Claude (Anthropic) | Fable 5.2 > Opus 5.5 > Sonnet 5.5 > Haiku 5.5 | `claude-fable-5-2`, `claude-sonnet-5-5`, `claude-haiku-5-5` by tier (Mythos 5.2 is org-gated) | 2026-12-08 |
| OpenAI | GPT-6.2 Astra > GPT-6.2 Sol > GPT-6.1 Sol > GPT-6 Astra > GPT-6.1 Terra > GPT-6 Sol > GPT-5.6 Sol > GPT-5.6 Terra > GPT-5.5 > GPT-6 Luna / GPT-5.6 Luna | `gpt-6.2-astra` | 2026-12-08 |
| Gemini (Google) | 4 Carbon > 4 Neon > 4 Hydrogen > 4 Argon > 3.8 Flash > 3.7 Flash > 3.1 Pro (preview) > 3.6 Flash > 3.5 Flash > 3.5 Flash-Lite > 3.1 Flash-Lite > Gemma 4 (31B / 26B) | `gemini-4-carbon` | 2026-12-08 |
| Grok (xAI) | Grok 4.7 > 4.6 > 4.5 > Grok Build 0.1 > 4.3 > 4.20 | `grok-4.7` (`grok-4.8` has no public API ID yet) | 2026-12-08 |
| MiniMax | MiniMax-M4 > MiniMax-M3.1-Flash > MiniMax-M3 > M2.7 > M2.5 | `MiniMax-M4` | 2026-12-08 |
| Qwen (Alibaba) | Qwen4-Max > Qwen3.8-Max > Qwen4-35B-A3B > Qwen3.7-Max > Qwen3.8-27B > Qwen3.8-Flash > Qwen3.6 / 3.5 open models | `qwen4-max` | 2026-12-08 |
| DeepSeek | V4.1-Flash > V4-Pro | `deepseek-flash` (serves `DeepSeek-V4.1-Flash-1017`; `deepseek-v4-pro` is text-only and ranks lower on coding/agent boards) | 2026-12-08 |
| Kimi (Moonshot) | K3.1 Pro > K3 > K2.7 Code > K2.6 > K2 Thinking | `kimi-k3.1-pro` (`kimi-k3.1-pro-highspeed` serves the same model faster) | 2026-12-08 |
| GLM (Z.ai) | GLM-5.4 > GLM-5.3 > GLM-5.3-Flash / FlashX > GLM-5.2 > GLM-5 | `glm-5.4` | 2026-12-08 |
| Mistral | Mistral Large 4 > Mistral Medium 3.5 (deprecated) > Devstral 2 (deprecated) > Devstral Small 2 > Mistral Small 4 / Large 3 / Codestral | `mistral-large-4` (`mistral-large-4-0` is the same model) | 2026-12-08 |
| Meta | Muse Wonder Full > Muse Wonder > Muse Spark 1.3 > Muse Glimmer 30B > Llama 4 | `muse-wonder-1.0` (preview). Wonder Full runs only inside Muse Code and has no API | 2026-12-08 |
| StepFun | Step 5 > Step 5 Preview > Step 3.7 Flash > Step 3.5 Flash | `step-5` | 2026-12-08 |
| Seed / Doubao (ByteDance) | Seed 2.1 Pro (Evolving) > Seed 2.1 Lite > Seed 2.1 Turbo > Seed 2.0 Pro > Doubao-Seed-Code | `seed-2-1-pro` (BytePlus) / `doubao-seed-2-1-pro-260915` (`doubao-seed-evolving` tracks latest Pro on Volcengine) | 2026-12-08 |
| MiMo (Xiaomi) | MiMo-V2.6-Pro > MiMo-V2.6-Flash > MiMo-V2.5 | `mimo-v2.6-pro` | 2026-12-08 |
| Nova (Amazon) | Nova 2 Pro (preview) > Amazon Ergo 1.0 / Nova 2 Omni > Nova 2 Lite > Nova Premier > Nova Pro | `amazon.nova-2-pro-preview` (`amazon.nova-2-lite-v1:0` when preview is unavailable; add `us.` or `global.` on Bedrock) | 2026-12-08 |
| Nemotron (NVIDIA) | Nemotron 3.5 Super VL (120B-A12B) > Nemotron 3 Ultra > Nemotron 3 Super / Nano | `nvidia/nemotron-3.5-super-vl-120b-a12b` | 2026-12-08 |
| Command (Cohere) | Command A Reasoning > Command A > Command R+ | `command-a-reasoning-08-2025` | 2026-12-08 |

### Harness surface

- **Raw model-ID tools** (SDKs, Codex, OpenCode, direct API): pass the table's exact model ID, adding the router's `<vendor>/` or cloud profile prefix (OpenRouter, OpenCode, Bedrock, Vertex) only when that endpoint requires one.
- **Tier-enum tools** (harnesses whose subagent call takes fixed slots instead of a raw ID):
  - Antigravity `invoke_subagent` and `run_workflow` (`flash_lite`, `flash`, `pro`, `inherit`): run Trivial on `flash_lite`, Simple on `flash`, and Judgment and High-stakes on `inherit` (passing `pro` steps down to **Gemini 4 Hydrogen**). Under two-phase Plan/Execute mode, `exit_plan_mode` already steps the execution turn down one rung (**Gemini 4 Carbon** session → **Gemini 4 Neon** execution, so `inherit` spawns **Gemini 4 Neon**; **Gemini 4 Neon** session → **Gemini 4 Hydrogen** execution). Verify the first spawn's resolved `model` in its `transcript.jsonl`.
  - Claude Code aliases (`haiku`, `sonnet`, `opus`, or full ID): on a Fable 5.2 session, pass `claude-fable-5-2` or `inherit` for Judgment and High-stakes — passing `opus` silently steps down to Opus 5.5.
  - Gemini CLI subagents default to `inherit` unless overridden in agent configuration.
- **High-fan-out batches** (5 or more parallel workers in `run_workflow` or a batch script): in one-pick families, Trivial and Simple workers may step down to the family's fast workhorse (`gpt-6.2-sol` or `gpt-6-luna`, `gemini-4-hydrogen` or `gemini-3.5-flash-lite`, `MiniMax-M3.1-Flash`, `glm-5.3-flash`) to avoid rate-limit and latency bottlenecks.
- **Harness ensembles** (such as GitHub Copilot's `Copilot Fusion`) route internally across vendor models and have no standalone API model ID, so they are not family rows.

### Ceiling

Your own model is the ceiling: a subagent runs on a model ranked at or below yours. Rank comes from your family's Ranking column, where models sharing a rung (`/`) count as equal, and a model the row doesn't list yet, such as a newer version or a snapshot, ranks where its vendor's announcement places it. When the tier's pick ranks above you, run the subagent on your own model, at the tier's effort.

So for Claude, a Fable 5.2 session takes the picks as they stand; an Opus 5.5 session runs judgment and high-stakes on `claude-opus-5-5`; a Sonnet 5.5 session runs everything but trivial on `claude-sonnet-5-5`; a Haiku 5.5 session runs everything on `claude-haiku-5-5`. In a one-pick family, a session ranked below the pick, such as GPT-6.2 Sol under `gpt-6.2-astra` or Gemini 4 Neon under `gemini-4-carbon`, runs every subagent on its own model. A model from another family counts as above you.

In a two-phase plan/execute harness where a higher-ranked planning model handed off to you on a lower-ranked execution model, your execution model is still the ceiling for Trivial and Simple helpers you spawn — when a surprise calls for Judgment re-planning or High-stakes recovery above your ceiling, hand back to the planning model rather than improvising on the execution model.

Only the user raises the ceiling, by naming a higher model for that spawn or for the session.

## Effort

An effort the user set, for the session or for one task, goes to every subagent unchanged. When the session's effort is auto, the tier sets it. `max` is the user's to ask for, except where the table shows it as a vendor's own step above `high`.

| Family | Parameter | Trivial | Simple | Judgment | High-stakes |
|---|---|---|---|---|---|
| Claude | `effort` (`output_config.effort` on API) | `low` | `medium` | `high` | `xhigh` |
| OpenAI | `reasoning_effort` (`reasoning.effort` on Responses) | `low` | `medium` | `high` | `xhigh` |
| Gemini | `thinking_level` (`generation_config`) | `low` | `medium` | `high` | `high` |
| Grok | `reasoning_effort` | `low` | `medium` | `high` | `xhigh` |
| MiniMax | `reasoning_effort` (`output_config.effort` on Anthropic API) | `low` | `medium` | `high` | `xhigh` |
| Qwen | `reasoning_effort`, thinking enabled | `low` | `medium` | `high` | `xhigh` |
| DeepSeek | `reasoning_effort`, thinking enabled | `low` | `high` | `high` | `max` |
| Kimi | `reasoning_effort` | `low` | `high` | `high` | `max` |
| GLM | `reasoning_effort` | `low` | `high` | `high` | `max` |
| Mistral | `reasoning_effort` | `low` | `medium` | `high` | `high` |
| Meta | `reasoning_effort` | `low` | `medium` | `high` | `xhigh` |
| StepFun | `reasoning_effort` (`output_config.effort` on Messages) | `low` | `medium` | `high` | `xhigh` |
| Seed / Doubao | `reasoning_effort`, thinking enabled | `low` | `medium` | `high` | `xhigh` |
| MiMo | `reasoning_effort` | `low` | `medium` | `high` | `high` |
| Nova | `maxReasoningEffort`, `reasoningConfig.type="enabled"` | `low` | `medium` | `high` | `high` |
| Nemotron | `reasoning_effort` | `low` | `high` | `high` | `high` |
| Command | `thinking` (`ClientV2`) | `disabled` | `enabled` (`token_budget: 2048`) | `enabled` | `enabled` |

Each cell is the vendor's level of the same name as Claude's, or the next level up where the vendor has none. On Gemini, `gemini-4-carbon` and `gemini-4-argon` cap at `high`, whereas `gemini-4-neon` and `gemini-4-hydrogen` accept `xhigh` (use `xhigh` for High-stakes when your ceiling lands on Neon or Hydrogen).

- **Send the parameter on every call.** When omitted, Kimi, GLM, Meta and MiniMax default to `max`; Claude Fable 5.2, Grok, Qwen, DeepSeek, Mistral, Gemini 4 Neon/Hydrogen, Nemotron and Command default to `high`; and Amazon Nova 2 defaults to `disabled`.
- **Never send `none` or `disabled` to always-thinking flagships.** `gpt-6.2-astra`, `gpt-6.2-sol`, `gpt-6-astra`, `gemini-4-*`, `mistral-large-4`, `kimi-k3.1-pro`, `glm-5.4` and `MiniMax-M4` reject `none` with HTTP 400 (and Gemini 4 rejects `minimal`). Use `low` for Trivial.
- **Do not throttle effort with `max_output_tokens` / `max_tokens`.** Where thinking and visible output share one token cap, shrinking the output limit cuts answers off mid-thought while still billing for the thought tokens; lower the effort level instead, and raise the output cap on `high`, `xhigh` and `max`.

## Re-checking a row

Re-check a row when its vendor releases, deprecates or retires a model. The row is done when all four hold:

1. **Ranking** follows agentic coding and long-horizon agent results, from the vendor's announcement and at least one independent board that carries the models being compared (`tbench.ai` Terminal-Bench, Vals AI Index, Artificial Analysis Intelligence/Coding Agent Index). Where they disagree, the independent board decides.
2. **Subagent model** is the highest-ranked model with a published API model ID, copied from the vendor's own model page.
3. **Effort row** lists only levels the vendor's reasoning docs accept for that model.
4. **Checked** carries today's date.
