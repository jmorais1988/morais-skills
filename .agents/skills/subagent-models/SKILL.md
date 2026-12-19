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

Use your own family's row, whatever model you are running as. Every family now delegates across submodels by tier: use the **Frontier** pick for **Judgment** and **High-stakes**, and the **Workhorse / Fast** pick for **Trivial** and **Simple**. Single-model families (Grok, DeepSeek, Kimi) keep one model across tiers and vary effort instead. Then hold every pick to your session ceiling.

For 5-role multi-agent workflows (Orchestrator, Scout, Executor, Verifier, Fixer), see [orchestrator-executor](../orchestrator-executor/SKILL.md) and its per-provider stacks and watchlist in [provider-delegation.md](../orchestrator-executor/references/provider-delegation.md).

| Family | Ranking (best → worst) | Frontier (Judgment / High-stakes) | Workhorse / Fast (Trivial / Simple) | Checked |
|---|---|---|---|---|
| Claude (Anthropic) | Fable 5.2 > Opus 5.5 > Sonnet 5.5 > Haiku 5.5 (Mythos 5.2 org-gated) | `claude-fable-5-2` (API/CC ceiling) / `claude-opus-5-5` (everyday & Antigravity) | `claude-sonnet-5-5` (Simple) / `claude-haiku-5-5` (Trivial, API/CC) | 2026-12-19 |
| OpenAI | GPT-6.3 Astra > GPT-6.2 Astra > GPT-6.2 Sol > GPT-6.1 Sol > GPT-6 Astra > GPT-6.1 Terra > GPT-6 Sol > GPT-5.6 Sol > GPT-5.6 Terra > GPT-5.5 > GPT-6 Luna / GPT-5.6 Luna | `gpt-6.3-astra` (`gpt-6.3-astra-fast` priority) | `gpt-6.2-sol` (Simple) / `gpt-6-luna` (Trivial) | 2026-12-19 |
| Gemini (Google) | 4 Carbon >= 4 Neon > Helium > 4 Hydrogen > 4 Argon > 3.8 Flash > 3.7 Flash > 3.1 Pro (preview) > 3.6 Flash > 3.5 Flash > 3.5 Flash-Lite > 3.1 Flash-Lite > Gemma 4 | `gemini-4-neon` (default; `gemini-4-carbon` `high` ceiling) | `gemini-helium` (NOT `gemini-4-helium`; `gemini-3.5-flash-lite` for bulk API sweeps) | 2026-12-19 |
| Grok (xAI) | Grok 4.7 > 4.6 > 4.5 > Grok Build 0.1 / Grok Code Fast 1 > 4.3 > 4.20 / 4.1 Fast | `grok-4.7` (`grok-4.8` has no public API ID yet) | `grok-4.7` (`low`–`medium`) | 2026-12-19 |
| MiniMax | MiniMax-M4 / MiniMax-M4-Highspeed > MiniMax-M3.1-Flash > MiniMax-M3 > M2.7 > M2.5 | `MiniMax-M4` (`MiniMax-M4-Highspeed` for 2–3x speed) | `MiniMax-M3.1-Flash` | 2026-12-19 |
| Qwen (Alibaba) | Qwen4-Max > Qwen3.8-Max > Qwen4-35B-A3B > Qwen3.7-Max > Qwen3.8-27B > Qwen3.8-Flash > Qwen3.6 / 3.5 | `qwen4-max` | `qwen4-35b-a3b` | 2026-12-19 |
| DeepSeek | V4.1-Flash-1214 > V4.1-Flash-1017 (superseded) > V4-Pro-0813 | `deepseek-flash` (serves `DeepSeek-V4.1-Flash-1214`, native parallel tools; `deepseek-chat`/`deepseek-reasoner` retired) | `deepseek-flash` (`low` / `none`) | 2026-12-19 |
| Kimi (Moonshot) | K3.1 Pro > K3 > K2.7 Code > K2.6 > K2 Thinking | `kimi-k3.1-pro` (`kimi-k3.1-pro-highspeed` 2–3x faster) | `kimi-k3.1-pro-highspeed` (`low`) | 2026-12-19 |
| GLM (Z.ai) | GLM-5.4 > GLM-5.3 > GLM-5.3-Flash / FlashX > GLM-5.2 > GLM-5 > GLM-4.7 > GLM-4.7-Flash > GLM-4.5 / 4.5-Air > GLM-4-Flash (legacy) | `glm-5.4` | `glm-5.3-flash` / `glm-5.3-flashx` (`glm-4.7-flash` Free tier only for zero-cost trivial) | 2026-12-19 |
| Mistral | Mistral 5 Flash > Mistral 5 Nano (NemoChonk Nano) > Mistral Large 4 > Mistral Medium 3.5 (dep) > Devstral 2 (dep) > Mistral Small 4 / Large 3 (dep) / Codestral | `mistral-5-flash` (`mistral-5-0-flash`; fallback `mistral-large-4`) | `mistralai/NemoChonk-Nano-95B-A7B-Preview` or `mistral-5-flash` (`low`) | 2026-12-19 |
| Meta | Muse Wonder Full (no API) > Muse Wonder 1.0 > Muse Spark 1.3 > Muse Ember 1.1 > Muse Ember 1.0 > Muse Glimmer 30B > Llama 4 | `muse-wonder-1.0` | `muse-spark-1.3` (Simple) / `muse-ember-1.1` (Trivial/high-volume) | 2026-12-19 |
| StepFun | Step 5 > Step 5 Preview > Step 3.7 Flash > Step 3.5 Flash | `step-5` | `step-3.7-flash` | 2026-12-19 |
| Seed / Doubao (ByteDance) | Seed 2.1 Pro (Evolving) > Seed 2.2 Turbo > Seed 2.1 Lite > Seed 2.1 Turbo > Seed 2.0 Pro > Doubao-Seed-Code | `seed-2-1-pro` (BytePlus) / `doubao-seed-2-1-pro-260915` (`doubao-seed-evolving` rolling) | `doubao-seed-2-2-turbo-261215` / `bytedance-seed/seed-2-2-turbo` | 2026-12-19 |
| MiMo (Xiaomi) | MiMo-V2.6-Pro > MiMo-V2.6-Flash > MiMo-V2.5 (retired) | `mimo-v2.6-pro` (`mimo-v2.6-pro-ultraspeed`) | `mimo-v2.6-flash` | 2026-12-19 |
| Nova (Amazon) | Nova 2 Pro (preview) > Amazon Ergo 1.0 / Nova 2 Omni (preview) > Nova 2 Lite > Nova Premier > Nova Pro | `amazon.nova-2-pro-preview` (GA fallback: `amazon.ergo-1.0`; add `us.` or `global.` on Bedrock) | `amazon.nova-2-lite-v1:0` (Trivial) / `amazon.ergo-1.0` (Simple) | 2026-12-19 |
| Nemotron (NVIDIA) | Nemotron 3 Ultra > Nemotron 3.5 Super VL (120B-A12B) > Nemotron 3 Super / Nano *(plus `nemotron-3.5-decision-8b` non-generative router)* | `nvidia/nemotron-3-ultra-550b-a55b` | `nvidia/nemotron-3.5-super-vl-120b-a12b` (+ `nvidia/nemotron-3.5-decision-8b` triage) | 2026-12-19 |
| Command (Cohere) | North Mini Code 1.0 (coding) / Command A+ (general & multimodal) > Command A Reasoning > Command A > Command R+ | `command-a-plus-05-2026` (general/orchestrator) / `north-mini-code-1.0` (coding) | `north-mini-code-1.0` / `command-a-plus-05-2026` (`disabled`) | 2026-12-19 |

### Harness surface

- **Raw model-ID tools** (SDKs, Codex, OpenCode, direct API): pass the table's exact model ID, adding the router's `<vendor>/` or cloud profile prefix (OpenRouter, OpenCode, Bedrock, Vertex) only when that endpoint requires one.
- **Tier-enum tools and harness aliases** (harnesses whose subagent call takes fixed slots or exposes explicit model+effort IDs):
  - **Antigravity** supports BOTH tier enums (`flash_lite | flash | pro | inherit` in `invoke_subagent` / `run_workflow`) AND explicit model+effort IDs in `invoke_subagent`, `/swarm`, and `agy models`:
    - Explicit IDs: `gemini-4-neon-{low,medium,high,xhigh}`, `gemini-4-carbon-{low,medium,high}`, `gemini-helium-{low,medium,high,xhigh}` (NOT `gemini-4-helium`), `gemini-4-hydrogen-{low,medium,high,xhigh}`, `claude-opus-5-5-{low,medium,high}`, `claude-sonnet-5-5-{low,medium,high}`, `gemini-pro-orchestrator-neon`, `gemini-pro-orchestrator`.
    - Tier enums: run Trivial on `flash_lite`, Simple on `flash`, and Judgment and High-stakes on `inherit` (passing `pro` steps down to **Gemini 4 Hydrogen**). Custom Planner/Executor Orchestrator settings pair a planning model with an execution model; under two-phase Plan/Execute mode, `exit_plan_mode` steps the execution turn down one rung (**Gemini 4 Carbon** session → **Gemini 4 Neon** execution, so `inherit` spawns **Gemini 4 Neon**; **Gemini 4 Neon** session → **Gemini 4 Hydrogen** execution). Verify the first spawn's resolved `model` in its `transcript.jsonl`.
  - **Claude Code** aliases (`haiku`, `sonnet`, `opus`, or full ID): `opus` resolves to `claude-opus-5-5`, so on a Fable 5.2 session pin `claude-fable-5-2` or `inherit` for Judgment and High-stakes — passing `opus` silently steps down. All four Claude models (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`) accept `low`–`max` on Claude Code and the Anthropic API, whereas Antigravity caps Claude at `high` and omits Fable 5.2 and Haiku 5.5.
  - **Gemini CLI** subagents default to `inherit` unless overridden in agent configuration.
- **High-fan-out batches** (5 or more parallel workers in `run_workflow` or a batch script): route Trivial and Simple workers to the family's fast workhorse (`gpt-6.2-sol` / `gpt-6-luna`, `gemini-helium` / `gemini-3.5-flash-lite`, `MiniMax-M3.1-Flash`, `glm-5.3-flash`, `muse-ember-1.1`) to avoid rate-limit and latency bottlenecks.
- **Harness ensembles** (such as `Copilot Fusion`, `Devin Fusion CLI`, and `Sakana Fugu`) route internally across vendor models and have no standalone API model ID, so they are excluded from the family table.

### Ceiling

Your own model is the ceiling: a subagent runs on a model ranked at or below yours. Rank comes from your family's Ranking column, where models sharing a rung (`/`) count as equal, and a model the row doesn't list yet, such as a newer version or a snapshot, ranks where its vendor's announcement places it. When the tier's pick ranks above you, run the subagent on your own model, at the tier's effort.

- **Claude:** a `claude-fable-5-2` session takes the picks as they stand; a `claude-opus-5-5` session runs Judgment and High-stakes on `claude-opus-5-5` (and Simple on `claude-sonnet-5-5`, Trivial on `claude-haiku-5-5` on API/CC or `claude-sonnet-5-5` `low` on Antigravity); a `claude-sonnet-5-5` session runs everything but Trivial on `claude-sonnet-5-5`; a `claude-haiku-5-5` session runs everything on `claude-haiku-5-5`.
- **OpenAI:** a `gpt-6.3-astra` session takes the picks as they stand; a `gpt-6.2-sol` session runs Judgment and High-stakes on `gpt-6.2-sol` (and Trivial on `gpt-6-luna`).
- **Gemini:** a `gemini-4-carbon` session can escalate ultra-hard Judgment/High-stakes to `gemini-4-carbon` (`high`) or default to `gemini-4-neon`; a `gemini-4-neon` session takes `gemini-4-neon` for Judgment/High-stakes and `gemini-helium` (or `gemini-3.5-flash-lite` on bulk API sweeps) for Trivial/Simple; a `gemini-helium` session runs every tier on `gemini-helium` (or `gemini-3.5-flash-lite` for bulk read-only sweeps).
- **Other families:** a session ranked below its family's Frontier pick runs Judgment and High-stakes on its own model and still uses the Workhorse / Fast pick when ranked below it. A model from another family counts as above you.

In a two-phase plan/execute harness where a higher-ranked planning model handed off to you on a lower-ranked execution model, your execution model is still the ceiling for Trivial and Simple helpers you spawn — when a surprise calls for Judgment re-planning or High-stakes recovery above your ceiling, hand back to the planning model rather than improvising on the execution model.

Only the user raises the ceiling, by naming a higher model for that spawn or for the session.

## Effort

An effort the user set, for the session or for one task, goes to every subagent unchanged. When the session's effort is auto, the tier sets it. `max` is the user's to ask for, except where the table shows it as a vendor's own step above `high`.

| Family | Parameter | Trivial | Simple | Judgment | High-stakes |
|---|---|---|---|---|---|
| Claude | `output_config.effort` (`--effort` / `/effort` on CC) | `low` | `medium` | `high` | `xhigh` |
| OpenAI | `reasoning_effort` (`reasoning.effort` on Responses) | `low` | `medium` | `high` | `xhigh` |
| Gemini | `thinking_level` (`thinking_config` / `generation_config`) | `low` | `medium` | `high` | `xhigh` |
| Grok | `reasoning_effort` (`reasoning.effort` on Responses) | `low` | `medium` | `high` | `xhigh` |
| MiniMax | `reasoning_effort` (`output_config.effort` on Anthropic API) | `low` | `medium` | `high` | `xhigh` |
| Qwen | `reasoning_effort`, thinking enabled | `low` | `high` | `high` | `xhigh` |
| DeepSeek | `reasoning_effort`, thinking enabled | `low` (or `none` for pure extraction) | `high` | `high` | `max` |
| Kimi | `reasoning_effort` | `low` | `high` | `high` | `max` |
| GLM | `reasoning_effort` (+ `thinking.clear_thinking`) | `low` | `high` | `high` | `max` |
| Mistral | `reasoning_effort` | `low` | `medium` | `high` | `high` |
| Meta | `reasoning_effort` | `low` | `medium` | `high` | `xhigh` |
| StepFun | `reasoning_effort` (`output_config.effort` on Messages) | `low` | `medium` | `high` | `xhigh` |
| Seed / Doubao | `reasoning_effort`, thinking enabled | `low` | `medium` | `high` | `xhigh` |
| MiMo | `reasoning_effort` (`thinking.type` native) | `low` | `medium` | `high` | `high` |
| Nova | `maxReasoningEffort`, `reasoningConfig.type="enabled"` | `low` | `medium` | `high` | `high` |
| Nemotron | `reasoning_effort` | `low` | `high` | `high` | `high` |
| Command | `thinking` (`ClientV2`) | `disabled` | `enabled` (`token_budget: 2048`) | `enabled` | `enabled` |

Each cell is the vendor's level of the same name as Claude's, or the next level up where the vendor has none. Always send the parameter explicitly so you do not fall onto a surprising default, and note these per-family constraints:

- **Gemini:** `gemini-4-carbon` and `gemini-4-argon` cap at `high` (`xhigh` → HTTP 400). `gemini-helium` accepts `minimal` on the direct API while Antigravity floors at `low`; `gemini-4-neon`, `gemini-4-hydrogen`, and `gemini-4-carbon` reject `minimal` with HTTP 400. Legacy numeric `thinking_budget` fails with HTTP 400 on Gemini 4. Defaults: `gemini-helium`/`neon`/`hydrogen` `high`, `gemini-4-carbon` `medium`.
- **Claude:** all four models accept `low`–`max` on the API and Claude Code; defaults are Fable/Sonnet `high`, Opus/Haiku `medium`. Adaptive thinking is always on and rejects `thinking: {"type": "disabled"}` with HTTP 400. Antigravity caps Claude at `high` and omits Fable 5.2 and Haiku 5.5.
- **OpenAI:** `gpt-6.3-astra` supports `low`–`max` (default `high`), rejects `none`/`minimal` with HTTP 400, and requires omitting `reasoning.effort` in Persistent Mode. `gpt-6.2-sol` is a reasoning model (avoid `none`); `gpt-6-luna` is non-reasoning.
- **DeepSeek:** NOT always-thinking — accepts `none`, `low`, `high`, `max`, plus integer `1`–`100` (default `high`).
- **GLM:** `glm-5.4`, `glm-5.3`, `glm-5.3-flash`, and `glm-5.3-flashx` are forced-thinking (reject `thinking.type: "disabled"`), accept **only** `low`, `high`, `max` (default `max`); keep `clear_thinking: false` and echo `reasoning_content`.
- **StepFun:** `step-5` accepts `none`–`max` (default `medium`) and rejects `minimal` with HTTP 400; `step-5-preview` caps at `high`.
- **Mistral:** `mistral-large-4` (default `high`) rejects `none`/`disabled` with HTTP 400; `mistral-5-flash` supports `low`–`high` and `max` where exposed.
- **Meta:** `muse-wonder-1.0` defaults to `max`, `muse-spark-1.3` to `high`; Wonder, Spark, and Ember reject `none` with HTTP 400 (accept `minimal`–`max`).
- **Grok:** `grok-4.7` (default `high`) rejects `none`/`minimal` with HTTP 400; echo `reasoning.encrypted_content` on Responses API multi-turn calls.
- **Qwen:** NOT always-thinking (`none` works); `medium` maps to `high` (default `high`). Never pass `reasoning_effort` AND `thinking_budget` together (triggers an API error).
- **Kimi:** always-thinking — HTTP 400 on `none`/`off`/`disabled` (default `max`). Never pass `thinking` AND `reasoning_effort` together (API validation error).
- **MiniMax:** always-thinking — HTTP 400 on `none`/`disabled` (default `max`). Echo full `reasoning_content`/`thinking` blocks across tool loops.
- **MiMo:** `xhigh`/`max` map down to `high`. Native `thinking.type` is `"enabled"` by default. Must echo full `reasoning_content` across tool loops (HTTP 400 otherwise), and `temperature=1.0`, `top_p=0.95` are locked when thinking is enabled.
- **Nova:** Bedrock `additionalModelRequestFields.reasoningConfig.type="enabled"` is required (defaults to `"disabled"`); `maxReasoningEffort` supports `low`, `medium`, `high` (no `xhigh`/`max`).
- **Nemotron:** does NOT reject `none`; accepts `none`, `low`, `high` (default `high`).
- **Command:** default `enabled`; OpenAI-compatible endpoints map `reasoning_effort` to `none`/`high`; parse `content.type == "thinking"` vs `"text"` separately.
- **Do not throttle effort with `max_output_tokens` / `max_tokens`.** Where thinking and visible output share one token cap, shrinking the output limit cuts answers off mid-thought while still billing for the thought tokens; lower the effort level instead, and raise the output cap on `high`, `xhigh` and `max`.

## Re-checking a row

Re-check a row when its vendor releases, deprecates or retires a model. The row is done when all four hold:

1. **Ranking** follows agentic coding and long-horizon agent results, from the vendor's announcement and at least one independent board that carries the models being compared (`tbench.ai` Terminal-Bench, Vals AI Index, Artificial Analysis Intelligence/Coding Agent Index). Where they disagree, the independent board decides.
2. **Frontier** is the highest-ranked model with a published API model ID, copied from the vendor's own model page; **Workhorse / Fast** is its lower-latency/cost sibling (or lower-effort mode of the same model for single-model families).
3. **Effort row** lists only levels the vendor's reasoning docs accept for that model.
4. **Checked** carries today's date.
