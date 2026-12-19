# Per-Provider Five-Role Delegation (checked `2026-12-19`)

Model IDs, effort levels, and API gotchas for mapping the five [`orchestrator-executor`](../SKILL.md) roles (**Orchestrator**, **Scout**, **Executor / Implementer**, **Verifier / Reviewer**, **Fixer**) across all **17 verified provider families** (plus 2 watchlist candidates). Keep [`subagent-models`](../../subagent-models/SKILL.md) as the single source of truth for full rankings and cross-vendor benchmarks.

---

## 1. Frontier Big 3

| Family | Orchestrator | Scout | Executor / Implementer | Verifier / Reviewer | Fixer |
|---|---|---|---|---|---|
| **Google Gemini (Antigravity)** | `gemini-4-neon` (`high`; `xhigh` hard; `gemini-4-carbon` `high` ceiling) | `gemini-helium` (`low`–`medium`) | `gemini-helium` (`high`; `medium` mech / `xhigh` tricky) | `gemini-4-neon` (`medium` / `high` / `xhigh`; `gemini-4-carbon` `high` optional) | `gemini-4-neon` (`medium`–`xhigh`; `gemini-helium` `low`–`medium` nits) |
| **Google Gemini (Direct API)** | `gemini-4-neon` (`high`; `xhigh` hard; `gemini-4-carbon` `high` ceiling) | `gemini-3.5-flash-lite` (`low` bulk) or `gemini-helium` (`minimal`–`medium`) | `gemini-helium` (`high`; `medium` mech / `xhigh` tricky) | `gemini-4-neon` (`medium` / `high` / `xhigh`; `gemini-4-carbon` `high` optional) | `gemini-4-neon` (`medium`–`xhigh`; `gemini-helium` `minimal`–`medium` nits) |
| **Anthropic Claude (Antigravity)** | `claude-opus-5-5` (`high`) | `claude-sonnet-5-5` (`low`–`medium`) | `claude-sonnet-5-5` (`high`; `medium` mech) | `claude-opus-5-5` (`medium` / `high`) | `claude-opus-5-5` (`medium`–`high`; `claude-sonnet-5-5` `low` nits) |
| **Anthropic Claude (API / Claude Code)** | `claude-opus-5-5` (`high`; `xhigh` hard; `claude-fable-5-2` `high`–`xhigh` ceiling) | `claude-haiku-5-5` (`low`–`medium`) | `claude-sonnet-5-5` (`high`; `medium` mech / `xhigh` tricky) | `claude-opus-5-5` (`medium` / `high` / `xhigh`; `claude-fable-5-2` `xhigh` ceiling) | `claude-opus-5-5` (`medium`–`xhigh`; `claude-haiku-5-5` `low` nits) |
| **OpenAI (API / Codex)** | `gpt-6.3-astra` (`high`; `xhigh` hard) | `gpt-6-luna` (`low` / no reasoning) | `gpt-6.2-sol` (`high`; `medium` mech / `xhigh` tricky) | `gpt-6.3-astra` (`medium` / `high` / `xhigh`) | `gpt-6.3-astra` (`medium`–`xhigh`; `gpt-6.2-sol` `low` or `gpt-6-luna` nits) |

### API gotchas (Frontier Big 3)
- **Google Gemini:**
  - The replacement for `gemini-4-hydrogen` is **`gemini-helium`** — **NOT** `gemini-4-helium` (Google dropped the `4` prefix).
  - `gemini-helium` accepts `thinking_level`: `minimal`, `low`, `medium`, `high`, `xhigh` (default `high`) on the direct API; Antigravity exposes `{low, medium, high, xhigh}` only (floors at `low`).
  - `gemini-4-neon` and `gemini-4-hydrogen` reject `minimal` with HTTP 400. `gemini-4-carbon` ($4/$20 after intro pricing ended) **caps at `high`** (`xhigh` and `minimal` return HTTP 400; default `medium`). Legacy numeric `thinking_budget` returns HTTP 400 `INVALID_ARGUMENT` on Gemini 4.
  - `gemini-3.5-flash-lite` ($0.30/$2.50 vs `gemini-helium` $1.50/$7.50) is the cost-efficient choice for bulk read-only API scouting.
- **Anthropic Claude:**
  - All 4 public models (`claude-fable-5-2`, `claude-opus-5-5`, `claude-sonnet-5-5`, `claude-haiku-5-5`) accept `output_config.effort` (API) / `--effort` (Claude Code): `low`, `medium`, `high`, `xhigh`, `max`. Defaults: `fable-5-2` = `high`, `opus-5-5` = `medium`, `sonnet-5-5` = `high`, `haiku-5-5` = `medium`.
  - **Harness mismatch:** Antigravity only exposes `claude-opus-5-5` and `claude-sonnet-5-5`, **capped at `high`**, and omits `claude-fable-5-2` and `claude-haiku-5-5` (`Mythos 5.2` remains org-gated). Adaptive thinking is always on across the 5.5 / Fable 5.2 family and cannot be disabled.
  - Use `claude-haiku-5-5` (API/CC) or `claude-sonnet-5-5` (`low`, Antigravity) for trivial Claude Fixer nits.
- **OpenAI:**
  - `gpt-6.3-astra` (and 2x-priced `gpt-6.3-astra-fast`) supersedes `gpt-6.2-astra` at $8/$40; `gpt-6.2-sol` and `gpt-6-luna` remain current.
  - `gpt-6.3-astra` accepts `reasoning.effort` / `reasoning_effort`: `low`, `medium`, `high`, `xhigh`, `max` (default `high`); `none` and `minimal` return **HTTP 400**. Avoid `none` on `gpt-6.2-sol`. `gpt-6-luna` is a non-reasoning fast model.
  - **Persistent Mode** (up to 24h long-running Responses API requests on `gpt-6.3-astra`): omit `reasoning.effort`.

---

## 2. Chinese Open-Weight & Coding Leaders

| Family | Orchestrator | Scout | Executor / Implementer | Verifier / Reviewer | Fixer |
|---|---|---|---|---|---|
| **DeepSeek** | `deepseek-flash` (`high`; `max` hard re-plans) | `deepseek-flash` (`low`; `none` pure extraction) | `deepseek-flash` (`high`; `max` tricky) | `deepseek-flash` (`max`) | `deepseek-flash` (`high`–`max`; `low` nits) |
| **GLM (Z.ai / Zhipu)** | `glm-5.4` (`high` / `max`) | `glm-5.3-flash` (`low`; `glm-4.7-flash` Free only for zero-cost trivial) | `glm-5.3-flashx` or `glm-5.4` (`high` / `max`) | `glm-5.4` (`max`) | `glm-5.4` (`high`–`max`; `glm-5.3-flash` `low` nits) |
| **Qwen (Alibaba)** | `qwen4-max` (`high` / `xhigh`) | `qwen4-35b-a3b` (`low` / `none`) | `qwen4-max` (`high` / `xhigh`) or `qwen4-35b-a3b` (simple / fan-out) | `qwen4-max` (`xhigh`) | `qwen4-max` (`high`–`xhigh`; `qwen4-35b-a3b` `low` nits) |
| **MiniMax** | `MiniMax-M4` or `MiniMax-M4-Highspeed` (`high` / `xhigh`) | `MiniMax-M3.1-Flash` (`low`) | `MiniMax-M4-Highspeed` or `MiniMax-M4` (`high`; `medium` mech / `xhigh` tricky) | `MiniMax-M4` (`xhigh`) | `MiniMax-M4` / `MiniMax-M4-Highspeed` (`medium`–`xhigh`; `MiniMax-M3.1-Flash` `low` nits) |
| **Kimi (Moonshot)** | `kimi-k3.1-pro` (`high` / `max`) | `kimi-k3.1-pro-highspeed` (`low`) | `kimi-k3.1-pro-highspeed` (`high` / `max`) | `kimi-k3.1-pro` (`max`) | `kimi-k3.1-pro-highspeed` / `kimi-k3.1-pro` (`high`–`max`; `low` nits) |

### Benchmark ordering split (Chinese models)
Different independent boards rank the top 4 Chinese coding models in slightly different orders — pick based on your workload:
- **Vals Index v2.3:** `MiniMax-M4` (61.90%) > `DeepSeek-V4.1-Flash-1214` (61.46%) > `Kimi K3.1 Pro` (61.15%) > `GLM-5.4` (56.09%).
- **`tbench.ai` TB 4.1:** `Kimi K3.1 Pro` (59.7% ± 4.2%, Claude Code) > `DeepSeek-V4.1-Flash-1214` (57.0% ± 3.6%, Claude Code) > `Qwen4-Max` (45.2% ± 3.5%, `mini-swe-agent`).
- **AA Coding Agent Index:** `DeepSeek-V4.1-Flash-1214` = `Kimi K3.1 Pro` = **49**.

### API gotchas (Chinese leaders)
- **DeepSeek:** `deepseek-flash` now serves **`DeepSeek-V4.1-Flash-1214`** (native **parallel tool calling**, 1M ctx); `deepseek-v4-pro` (`DeepSeek-V4-Pro-0813`) is unchanged. Legacy `deepseek-chat` and `deepseek-reasoner` are permanently **retired** — do not use. **NOT always-thinking:** `reasoning_effort` accepts `none`, `low`, `high`, `max` (or int `1`–`100`), default `high`.
- **GLM (Z.ai):** `glm-5.4`, `glm-5.3`, `glm-5.3-flash`, and `glm-5.3-flashx` are **forced-thinking** (reject `thinking.type: "disabled"`), accept **only** `low`, `high`, `max` (default `max`), and require **`thinking.clear_thinking: false`** plus echoing `reasoning_content`. **GLM-4.x legacy status:** superseded for all primary coding/agent roles by `glm-5.3-flash` ($0.15/$0.50, 1M ctx) and `glm-5.4`; only `glm-4.7-flash` (Free tier on Z.ai) remains useful for zero-cost throwaway/trivial scouting (`glm-4.7` self-hosted vLLM/SGLang can pass `chat_template_kwargs: {"enable_thinking": false}`).
- **Qwen (Alibaba):** `qwen4-max-preview` is retired/auto-routes; legacy Qwen-Plus/Flash/Coder snapshots retire **2027-03-01**. **NOT always-thinking:** `reasoning_effort` accepts `none`, `low`, `high`, `xhigh` (`max` maps to `xhigh`), default `high`. **Critical:** passing `reasoning_effort` and `thinking_budget` together triggers an API error. `max_tokens` caps thinking + output combined.
- **MiniMax:** `MiniMax-M4-Highspeed` (launched 2026-12-14) uses the same weights as `MiniMax-M4` at >200 tok/s (PAYG only). Endpoints: `https://api.minimax.io` / US ZDR `https://api-us.minimax.io`. **Always-thinking:** HTTP 400 on `thinking: {"type": "disabled"}` or `none`; accepts `low`, `medium`, `high`, `xhigh`, `max` (default `max`). Must echo full `reasoning_content` / `thinking` blocks across tool loops.
- **Kimi (Moonshot):** `kimi-k3.1-pro` and `kimi-k3.1-pro-highspeed` (`https://api.moonshot.ai/v1`) are **always-thinking**: HTTP 400 on `none`/`off`/`disabled`; accepts `low`, `high`, `max` (default `max`). **Critical conflict:** do NOT send `extra_body={"thinking": {"type": "enabled"}}` alongside `reasoning_effort` (validation error).

---

## 3. Western & Enterprise Providers

| Family | Orchestrator | Scout | Executor / Implementer | Verifier / Reviewer | Fixer |
|---|---|---|---|---|---|
| **Grok (xAI)** | `grok-4.7` (`high`–`xhigh`) | `grok-4.7` (`low`–`medium`) | `grok-4.7` (`medium`–`high`) | `grok-4.7` (`xhigh`) | `grok-4.7` (`medium`–`high`; `xhigh` subtle) |
| **Mistral** | `mistral-5-0-flash` / `mistral/mistral-5-flash` (`high`; fallback `mistral-large-4` `high`) | `mistralai/NemoChonk-Nano-95B-A7B-Preview` (`low`–`medium`) or `mistral-5-0-flash` (`low`) | `mistral-5-0-flash` (`medium`–`high`) or Nano (`high` fan-out) | `mistral-5-0-flash` (`high` / `max`) | `mistral-5-0-flash` (`medium`–`high`) |
| **Meta (Muse)** | `muse-wonder-1.0` (`high`–`xhigh`) | `muse-ember-1.1` (`low`–`medium`) | `muse-spark-1.3` (`medium`–`high`) or `muse-ember-1.1` (`high`–`max` high-volume) | `muse-wonder-1.0` (`xhigh`) | `muse-wonder-1.0` (`medium`–`high`; `muse-ember-1.1` `low`–`medium` nits) |
| **Amazon Nova (Bedrock)** | `us.amazon.nova-2-pro-preview` (or GA `us.amazon.ergo-1.0`) (`high`) | `us.amazon.nova-2-lite-v1:0` (`low`–`medium`) | `us.amazon.ergo-1.0` (`medium`–`high`) | `us.amazon.nova-2-pro-preview` / `us.amazon.ergo-1.0` (`high`) | `us.amazon.ergo-1.0` (`medium`–`high`; `us.amazon.nova-2-lite-v1:0` `low` nits) |
| **NVIDIA Nemotron** | `nvidia/nemotron-3-ultra-550b-a55b` (`high`) | `nvidia/nemotron-3.5-decision-8b` (router) + `nvidia/nemotron-3.5-super-vl-120b-a12b` (`none`–`low`) | `nvidia/nemotron-3-ultra-550b-a55b` (`high`) or `nvidia/nemotron-3.5-super-vl-120b-a12b` (`high` UI/vision) | `nvidia/nemotron-3-ultra-550b-a55b` (`high`) | `nvidia/nemotron-3-ultra-550b-a55b` (`high`) |
| **Cohere Command** | `command-a-plus-05-2026` (`enabled`) | `command-a-plus-05-2026` (`disabled`) or `north-mini-code-1.0` | `north-mini-code-1.0` (code) or `command-a-plus-05-2026` (`enabled`, UI/vision/multilingual) | `command-a-plus-05-2026` (`enabled`) | `north-mini-code-1.0` or `command-a-plus-05-2026` (`enabled`) |

### API gotchas (Western & Enterprise)
- **Grok (xAI):** `grok-4.8` has **no public API ID**; `grok-build` is a CLI/TUI agent, not a flagship API model. `grok-4.7` accepts `low`, `medium`, `high`, `xhigh` (default `high`) and returns **HTTP 400** on `none`/`minimal`. Pass **`reasoning.encrypted_content`** back on Responses API (`/v1/responses`) multi-turn calls.
- **Mistral:** Mistral 5 Flash (`mistral-5-0-flash` / router `mistral/mistral-5-flash` — verify exact La Plateforme GA slug) and Nano (`mistralai/NemoChonk-Nano-95B-A7B-Preview`) launched 2026-12-17 and outperform `mistral-large-4` (fallback; rejects `none`/`disabled` with HTTP 400, accepts `low`/`medium`/`high`). **Deprecations:** `mistral-large-2512` and `mistral-medium-3-5` retire **2027-04-30**; `Devstral 2` and `Devstral Medium 1.0` are deprecated.
- **Meta (Muse):** `muse-ember-1.1` ($0.07/$0.35, 1M ctx) launched 2026-12-08; `muse-wonder-full` has no public API. `reasoning_effort` accepts `minimal`, `low`, `medium`, `high`, `xhigh`, `max` (default `max` on `muse-wonder-1.0`, `high` on `muse-spark-1.3`); `none` returns **HTTP 400**.
- **Amazon Nova (Bedrock):** `us.amazon.nova-2-pro-preview` remains preview; **`us.amazon.ergo-1.0`** (GA) and **`us.amazon.nova-2-lite-v1:0`** (GA) are safe production fallbacks (swap `us.` for `global.` as needed). `additionalModelRequestFields.reasoningConfig` **defaults to `"disabled"`** — explicitly set `type: "enabled"` and `maxReasoningEffort`: `low`, `medium`, or `high` (no `xhigh`/`max`).
- **NVIDIA Nemotron:** Independent **AA Intelligence Index** ranks **`nvidia/nemotron-3-ultra-550b-a55b` (~47.7)** far above **`nvidia/nemotron-3.5-super-vl-120b-a12b` (~26)** — do not invert them. `nvidia/nemotron-3.5-decision-8b` (launched 2026-12-15) is a **non-generative router/classifier**, not a chat/coding model. `reasoning_effort` accepts `none`, `low`, `high` (default `high`).
- **Cohere Command:** `command-a-plus-05-2026` (multimodal/orchestrator) and `north-mini-code-1.0` (coding specialist) supersede `command-a-reasoning-08-2025`. On **`ClientV2`**, pass `thinking: {"type": "enabled"}` (default), `{"type": "disabled"}`, or `{"token_budget": <int>}`, and parse `content.type == "thinking"` vs `"text"` blocks separately (OpenAI-compat maps `reasoning_effort`: `none`/`high`).

---

## 4. Additional Providers

| Family | Orchestrator | Scout | Executor / Implementer | Verifier / Reviewer | Fixer |
|---|---|---|---|---|---|
| **StepFun** | `step-5` (`high`–`xhigh`) | `step-3.7-flash` (`low`–`medium`) or `step-5` (`low`) | `step-5` (`medium`–`high`; `step-3.7-flash` mechanical fan-out) | `step-5` (`xhigh`; `max` highest-risk) | `step-5` (`medium`–`xhigh`; `step-3.7-flash` / `step-5` `low` nits) |
| **Seed / Doubao (ByteDance)** | `doubao-seed-2-1-pro-260915` / `seed-2-1-pro` (`high`–`xhigh`) | `doubao-seed-2-2-turbo-261215` / `bytedance-seed/seed-2-2-turbo` (`low`–`medium`) | `doubao-seed-2-2-turbo-261215` (`medium`–`high`; escalate hard slices to Pro) | `doubao-seed-2-1-pro-260915` / `seed-2-1-pro` (`high`–`xhigh`) | `doubao-seed-2-1-pro-260915` (`medium`–`xhigh`; `2.2-turbo` `low` nits) |
| **MiMo (Xiaomi)** | `mimo-v2.6-pro` (`high`) | `mimo-v2.6-flash` (`low`–`medium`) | `mimo-v2.6-pro` (`medium`–`high`; `mimo-v2.6-flash` simple / fan-out) | `mimo-v2.6-pro` (`high`) | `mimo-v2.6-pro` (`medium`–`high`; `mimo-v2.6-flash` `low` nits) |

### API gotchas (Additional Providers)
- **StepFun:** `step-5` accepts `reasoning_effort` (`output_config.effort` on Messages): **`none`, `low`, `medium`, `high`, `xhigh`, `max`** (default `medium`), rejects `minimal` with HTTP 400. `step-5-preview` caps at `high`.
- **Seed / Doubao (ByteDance):** `doubao-seed-2-2-turbo-261215` (router slug `bytedance-seed/seed-2-2-turbo`) launched 2026-12-16 (1M ctx, 262K out; independent AA/TB 4.1/Vals listings pending). `reasoning_effort` accepts `low`, `medium`, `high`, `xhigh` (default `high`). Also published on BytePlus as `seed-2-1-pro` / `dola-seed-2-1-pro`.
- **MiMo (Xiaomi):** `MiMo-V2.5` (`mimo-v2.5-pro`, `mimo-v2.5`) is **retired** — use `mimo-v2.6-pro`, `mimo-v2.6-flash`, or `mimo-v2.6-pro-ultraspeed`. Native `thinking.type` accepts `"enabled"` (default) / `"disabled"`; Responses API `reasoning.effort` accepts `none`–`high` (`xhigh`/`max` map down to `high`). **Critical:** must echo full `reasoning_content` (HTTP 400 otherwise), and **`temperature=1.0` / `top_p=0.95` are locked** when thinking is enabled.

---

## 5. Watchlist (pending independent TB 4.1 / Vals listings)

Hold these out of default production stacks until independent `tbench.ai` TB 4.1 and Vals Index listings confirm rankings:

- **Meituan `LongCat-2.5`** — Endpoint `https://api.longcat.chat/openai/v1` (1M ctx, multimodal). **Ignores `reasoning_effort`**; control reasoning with `"thinking": {"type": "enabled" | "disabled"}`.
- **LG `K-EXAONE 2.5`** — Model ID `k-exaone_v2.5` (router `lgai/k-exaone-2.5`, 524K ctx). **Always-thinking:** `reasoning_effort` accepts **only** `low`, `high`, `max` (default `max`); rejects `medium`, `none`, and `minimal` with **HTTP 400**.
