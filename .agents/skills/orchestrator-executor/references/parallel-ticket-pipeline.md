# Wave-Based Parallel Ticket Pipeline

End-to-end orchestration pattern for implementing a spec's dependency-ordered
tickets in parallel git worktrees, with **one merge-time two-axis review running
beside the repo's verification gate**, and **serialized landing onto `main` one
branch at a time**.

Use this when a repo has an automated verification gate (typecheck + unit + e2e
or CI script), shared build/test resource contention, and multiple independent
tickets organized into dependency waves.

---

## 1. Pre-Flight & Wave Planning

Before creating worktrees or spawning Wave 1:

1. **Read repo rules** (coding standards, parallel/worktree conventions, ticket-brief rules).
2. **Fetch the spec and all target issues** and partition them into waves by dependency edges:
   - **Concurrency cap:** run at most **3–4 builders concurrently** when builds/tests share a machine or lock; more causes lock starvation.
   - Start next-wave tickets as soon as their blockers land on `main`.
3. **Human approval gate:** stop and ask the user before spawning any ticket that has:
   - Unapproved UI strings / copy (across all required locales).
   - Open design questions left unsettled by the spec/ADRs.

---

## 2. Worktree Isolation & Builder Contract

Create one branch and git worktree per ticket (`<kind>/<issue>-<slug>`). Spawn
each builder in headless CLI mode with its `cwd` pinned to that worktree:

- **Strict isolation:** read/write only inside its own worktree; never touch the main checkout or sibling worktrees.
- **TDD:** red-green at the ticket's seams.
- **Serialized heavy commands:** if the repo uses a shared build/test lock, route *every* test, build, and typecheck command through it.
- **Clean branch discipline:** commit small, coherent steps on its own branch; never run the full repo gate, rebase, push, touch `main`, or close issues.
- **Structured report:** what was built, acceptance criteria met/unmet, test/typecheck/lint counts with log paths, new copy/open questions, and `git log --oneline main..HEAD` with a clean `git status --short`.

---

## 3. Single Merge-Time Review + Gate (1 Branch at a Time)

Avoid redundant pre-merge + post-merge reviews by combining rebasing, gating,
and review at merge time — one landing candidate at a time:

1. **Rebase onto `main`** in the ticket's worktree and resolve any conflicts. Record `<rebased-sha>`.
2. **Start the repo verification gate** in that worktree (routing output outside any folder the gate empties/stamps). **Freeze the worktree** while the gate runs — no edits, commits, checkouts, or resumed builders.
   - If high E2E parallelism causes unrelated timeout flakes, retry the gate with reduced worker concurrency (e.g., half workers).
3. **In parallel with the gate, run one two-axis read-only review** via a fresh headless CLI invocation:
   - **Axis 1 — Standards:** check against the repo's coding standards.
   - **Axis 2 — Spec:** check against the GitHub issue / acceptance criteria and conflict resolution quality.
   - **Read from git only:** inspect `git diff main...<rebased-sha>` via git commands; never edit the worktree and never pass the builder's prose summary.
4. **If review finds blockers or the gate fails on a ticket regression:**
   - Dispatch the findings (broken behaviour + repro) to a **fresh builder** on that branch.
   - Re-rebase onto `main`, re-run the gate, and run a narrow re-review of the fix.

---

## 4. Multi-Provider Builder & Risk-Tiered Reviewer Routing

Use same-family routing by default from [`subagent-models`](../../subagent-models/SKILL.md) (or decorrelate the Verifier/Reviewer onto a second configured frontier family when opt-in cross-family verification is active):

| Runtime (Headless CLI) | Default Builder | Tricky Builder (state-machine / concurrency / security) | Routine Reviewer (UI / settings / tooling) | Standard Reviewer (core / multi-module / cross-cutting) | High-Risk Reviewer (security / concurrency / data-loss / sync) |
| --- | --- | --- | --- | --- | --- |
| **Antigravity (`agy ... -p`)** | `--model gemini-4-hydrogen-high --print-timeout 0` | `--model gemini-4-hydrogen-xhigh --print-timeout 0` | `--model gemini-4-neon-medium --mode plan` | `--model gemini-4-neon-high --mode plan` | `--model gemini-4-neon-xhigh --mode plan` *(or `gemini-4-carbon-high`)* |
| **Claude Code (`claude -p`)** | `--model claude-sonnet-5-5 --effort high` | `--model claude-opus-5-5 --effort high` | `--model claude-sonnet-5-5 --effort medium` | `--model claude-fable-5-2 --effort high` | `--model claude-fable-5-2 --effort xhigh` |
| **Codex CLI (`codex exec`)** | `-m gpt-6.2-sol -c model_reasoning_effort=high -s workspace-write` | `-m gpt-6.2-astra -c model_reasoning_effort=high -s workspace-write` | `-m gpt-6.2-sol -c model_reasoning_effort=medium -s read-only` | `-m gpt-6.2-astra -c model_reasoning_effort=high -s read-only` | `-m gpt-6.2-astra -c model_reasoning_effort=xhigh -s read-only` |
| **OpenCode (`opencode run`)** | `-m <family-workhorse> --variant high` | `-m <family-frontier> --variant high` | `-m <family-frontier> --variant medium` | `-m <family-frontier> --variant high` | `-m <family-frontier> --variant xhigh` *(or `high`/`max` per vendor cap)* |

- In `agy`, put all flags **before** `-p "<prompt>"` (`-p` takes the next argument as the prompt), and pass `--print-timeout 0` (wait until completion) for builders that contend on a shared build/test lock (`--mode auto` is account-gated; omit it unless available).
- Remember vendor effort ceilings from [`subagent-models`](../../subagent-models/SKILL.md) (`gemini-4-carbon` caps at `high`; `gpt-6.2-*` and `gemini-4-*` reject `none`).

---

## 5. Serialized Landing onto `main` (1 at a Time)

Once both the verification gate and the two-axis merge review are clean:

1. **Squash onto the gate's base** — **never `git reset --soft main` directly** (if `main` moved meanwhile, squashing onto `main` silently reverts commits landed in between):
   ```bash
   git reset --soft "$(git merge-base HEAD main)"
   git commit -m "<concise summary naming #<issue>>"
   ```
2. **Verify landing invariants** (any repo pre-merge / stamp verification script must exit `0`).
3. **Fast-forward land onto `main`** via the repo's landing script (or `git merge --ff-only`), then **push `main`** outside any build/test lock.
4. **Close the issue** referencing the landed SHA and **remove the worktree & branch** from outside the worktree directory.
5. **Unblock the next wave:** immediately spawn any queued tickets whose blockers are now on `main`.
