---
name: "code-design-refactoring"
description: Refactoring and design-pattern knowledge base - code smells, behavior-preserving refactorings, SOLID and modern design principles, classic and modern patterns, characterization tests, and incremental migrations. Use when refactoring or cleaning up code, reviewing structure, untangling legacy or hard-to-test code, decoupling, adding test seams, paying down tech debt, planning expand-contract API/schema migrations, auditing LLM-generated code, or choosing a pattern or principle. Not for formatting/linting-only changes, standalone bug fixes, or hot-path data-oriented game-engine optimization.
---

# Code Design & Refactoring

Practical guidance for making code easier to read, change, and extend in any language.

## Reply rules

**Stay invisible.** Never mention this skill or cite its rule numbers, step numbers, headings, or file names ("per ground rule 10"). State the reasoning directly; naming public smells, refactorings, patterns, and principles is fine.

**Be more rigorous, not longer.** Skip catalog recitations and unrequested lectures. Focus on the few issues driving the user's pressure. Brevity applies to prose, never verification: test runs, failure-path walks, and preserved quirks are the substance of the answer.

## Mental model

| Layer | Role |
|---|---|
| **Code smells** | Diagnosis: observable symptoms telling you *where* to look |
| **Refactoring techniques** | Treatment: small, behavior-preserving moves |
| **Design principles** | Judgment: *why* structures age well and *how far* to go |
| **Design patterns** | Destination: collaborations to refactor *toward* when justified |

Patterns are blueprints and shared vocabulary, not copy-paste snippets.

## Ground rules

Refactoring improves structure **without changing observable behavior**.

1. **Separate refactoring from behavior changes.** Never mix features or bug fixes into a refactoring step. When a poor interface is part of the problem, add the better one alongside the old: migrate internal/in-scope callers and drop the old signature; keep a thin deprecated wrapper only for published, external, or out-of-scope callers.
2. **Small steps, verified each time.** Lean on type checkers and exhaustive matching so missing cases fail at compile time.
3. **Keep code working at every step.** Signature change: add new, delegate old to new, migrate callers, then drop (or deprecate if external).
4. **Check overrides/inheritance** before changing a method; update parent/child together or reassess.
5. **Least risky first:** private helpers before public methods; methods before fields when pushing down or extracting out; fields first when pulling up into a parent.
6. **Git safety:** Check `git status` before editing and never discard pre-existing user changes. Do not commit unless the user asks (for multi-step refactors, ask upfront whether to commit per green step on a working branch; otherwise keep steps small/reversible and list logical commit boundaries). Keep structural and behavioral changes apart.
7. **Revert if uglier.** Some compromises (e.g., parallel hierarchies) are the lesser evil.
8. **Complexity and I/O matter; call overhead does not.** Function-call overhead is negligible; **asymptotic complexity and I/O count are not**. Never turn $O(n)$ into $O(n^2)$, repeat DB/ORM/HTTP calls inside a loop (N+1), copy a collection per iteration, or eagerly evaluate a short-circuited branch.
9. **No tests? Pin behavior first.** Use [references/characterization-testing.md](references/characterization-testing.md): capture current behavior (quirks and exact boundaries), run on unmodified code, break the original once or twice to prove tests fail (mutation check), then refactor. If unrunnable, supply tests and keep moves mechanical.
10. **Preserve suspicious behavior, and flag it.** Do not quietly fix off-by-ones, ordering quirks, or silent fallbacks; pin them with a test and list them for the user to decide.

## Workflow

### 1. Understand the pressure
Identify what hurts (readability, change cost, testability, an upcoming feature) and make the smallest change that relieves it.

- **User-decided choices:** For an explicitly locked decision (Singleton, rewrite, framework), include zero prose caveats and build mitigations (validation, immutability, test reset hooks) silently into the requested shape. For an unexamined risky choice, give at most one brief sentence of concern, then follow their call.
- **Review ≠ rewrite:** Return ranked findings with named fixes and offer to apply them.
- **Legacy & scale:** For untestable code, hundreds of call sites, multiple services, or data stores, read [references/legacy-and-large-scale.md](references/legacy-and-large-scale.md) and plan an incremental migration. When ongoing feature work cannot pause during the migration, write new features as new, tested code invoked from the old code (Sprout/Wrap).
- **Routing:** For multi-module refactors (≥ 3 modules or high blast radius), pair with `orchestrator-executor` (Scout → isolated-worktree Executor → independent Verifier); on large legacy files, map symbols/outlines first and read only the needed reference group.

### 2. Diagnose
Scan the quick lookup below and name each smell explicitly. Full catalog: [references/code-smells.md](references/code-smells.md).

### 3. Pick the smallest effective move
Prefer local moves (rename, extract, move) over structural ones (types, hierarchies, patterns). Mechanics and caveats: [references/refactoring-techniques.md](references/refactoring-techniques.md).

### 4. Apply, verifying as you go
Present ordered, named steps so the user can review, stop, or reorder.

- Check `git status` and capture baseline test/typecheck results *before* editing.
- Use LSP/semantic references, type hierarchy, compiler errors, or AST/CST codemods (`ast-grep`, `ts-morph`, `LibCST`, `jscodeshift`) rather than raw regex for renames, moves, and overrides.
- Run fast targeted tests + typecheck per step, broader suite + linter at the end (run characterization tests on unmodified code first, then refactor in place rather than leaving env-var toggles).
- Audit the full `git diff` before finishing.

### 5. Check for overshoot

| Too little | Too much |
|---|---|
| Long Method | Fragmented single-use micro-helpers obscuring a linear flow |
| Large Class / Divergent Change | Shotgun Surgery, Lazy Class |
| Message Chains | Middle Man |
| Duplicate Code | Over-parameterized function full of flags |
| Primitive Obsession / Long Param List | Behaviorless Data Class, whole-object coupling |
| Rigid hard-coded design | Speculative Generality |

### 6. The axis-of-change check (before polymorphism)

| Structure | Add operation | Add variant |
|---|---|---|
| Data table (variants differ only in *values*) | Cheap: read field | Cheap: add row |
| Closed-set branching (switch / exhaustive match) | Cheap: new function | Expensive: edit every site |
| Polymorphism (interface/trait per variant) | Expensive: edit every impl | Cheap: new type |
| Visitor | Cheap: new visitor | Expensive: edit every visitor |

If variants differ only in values, use a data table. Otherwise pick by what changes in this repo: new variants → polymorphism; new operations over a stable set → keep branching (or Visitor without sum types). Exhaustive compiler-checked matching without wildcards avoids most switch-scattering risk; distinct operations matching the same type are not duplication, copy-pasted decisions are.

### 7. Reach for a pattern only when the shape fits
Two rarely changing variants need a conditional, not a hierarchy. Use [references/pattern-selection.md](references/pattern-selection.md) (selector, look-alikes, modern counterparts), then read [references/patterns-creational.md](references/patterns-creational.md), [references/patterns-structural.md](references/patterns-structural.md), or [references/patterns-behavioral.md](references/patterns-behavioral.md).

## Quick smell lookup

| Group | Smell | Sign | First moves |
|---|---|---|---|
| Bloaters | Long Method | Multiple abstraction levels, deep nesting, or distinct sub-goals | Extract Method, Decompose Conditional, Replace Temp with Query |
| | Large Class | Many fields/methods, several "hats" | Extract Class, Extract Subclass, Extract Interface |
| | Primitive Obsession | Raw strings/ints for concepts or type codes | Replace Data Value with Object, Replace Type Code |
| | Long Parameter List | > 3–4 params | Parameter Object, Preserve Whole Object, Param→Method Call |
| | Data Clumps | Same values travel together | Extract Class, Introduce Parameter Object |
| OO Abusers | Switch Statements | Same type-branch repeated across sites | Axis-of-change check above; Polymorphism, State/Strategy |
| | Temporary Field | Field used only in one algorithm | Extract Class (method object), Null Object |
| | Refused Bequest | Subclass ignores/disables inherited members | Replace Inheritance with Delegation, Extract Superclass |
| | Alt Classes, Diff Interfaces | Same job, different APIs | Rename/Move Method, Extract Superclass |
| Change Preventers | Divergent Change | One type edited for unrelated reasons | Extract Class |
| | Shotgun Surgery | One change hits many types | Move Method/Field, Inline Class |
| | Parallel Hierarchies | Subclass here forces subclass there | Reference one from other, Move Method/Field |
| Dispensables | Comments (deodorant) | Explain *what* instead of *why* | Extract Variable/Method, Rename, Assertion |
| | Duplicate Code | Same logic in multiple places | Extract Method, Pull Up, Template Method, Extract Class |
| | Lazy Class | Type does almost nothing | Inline Class, Collapse Hierarchy |
| | Data Class | Fields and accessors only | Encapsulate Field/Collection, Move Method in |
| | Dead Code | Unused code/exports | Verify zero runtime/export bindings, then delete |
| | Speculative Generality | Hooks "for later" | Collapse Hierarchy, Inline, Remove Parameter |
| Couplers | Feature Envy | Uses another object's data most | Move Method, Extract Method |
| | Inappropriate Intimacy | Types reach into internals | Move Method/Field, Extract Class, Hide Delegate |
| | Message Chains | `a.b().c().d()` | Hide Delegate, Extract + Move Method |
| | Middle Man | Only forwards calls | Remove Middle Man |
| Other | Incomplete Library Class | Third-party type lacks needed op | Foreign Method, Local Extension |
| Modern & LLM | Async / Concurrency | Unawaited promises, locks across `await`, unsafe `Promise.all`/`gather`, dropped cancellation | Keep sequencing, narrow locks, pass cancellation tokens |
| | Hidden N+1 / Boundary Leaks | DB/ORM/HTTP in loops; ORM/DTO shapes in core logic | Batch outside loops; parse into domain types at boundary |
| | Brittle / Over-mocked Tests | Private-helper mocks, loosened asserts, snapshot churn | Pin observable behavior; use fakes/core tests |
| | LLM Duplication / Shallow Wrappers | Re-implemented sibling helpers, single-use pass-throughs, single-impl interfaces | Consolidate (AHA), inline wrappers, drop unused seams |

See [references/code-smells.md](references/code-smells.md) for full details and exceptions.

## Hunting for LLM pitfalls

Active checks for AI-generated code (details: [references/code-smells.md](references/code-smells.md)):

- **Duplicated logic across files/handlers** — grep sibling modules/utils by concept, keyword, or return type before writing and in review; consolidate when sharing a reason to change (AHA / Rule of Three).
- **Shallow single-use helpers & pass-through wrappers** — audit extracted helpers in the diff; inline if the interface rivals the 3-line body.
- **Speculative single-implementation abstractions** — count callers/impls on new interfaces, factories, or config hooks; collapse unless a real test/IO seam.
- **Re-inventing existing or stdlib utilities** — search `utils/`, `lib/`, and imports before keeping custom parsing/retry/formatting code.
- **Defensive re-validation & tolerant fallbacks** — scan for repeated internal null/type guards (Parse, Don't Validate) and quiet `?.`/`.get()` defaults masking failures.
- **Over-mocked tests & weak assertions** — review test diffs separately for private-helper mocks, loosened assertions, or rubber-stamped snapshots.

## Principles in one breath

- **Module & boundary shape:** **Deep Modules** (simple interface hiding real complexity) over shallow wrappers; **Parse, don't validate** at boundaries so illegal states are unrepresentable; **Functional Core / Imperative Shell** (pure logic, thin I/O shell).
- **Reuse & change:** **Locality of Behavior / AHA** (Rule of Three before unifying coincidental shapes), encapsulate what varies, composition over inheritance, data with its behavior.
- **SOLID & separation:** SRP (one reason to change), OCP (extend without editing tested code), LSP (substitutable subtypes), ISP (narrow interfaces), DIP (policy owns contract), CQS (query ≠ modifier).
- **Pragmatism over dogma:** abstractions cost complexity. Full guide + classic-to-modern term glossary: [references/design-principles.md](references/design-principles.md).

## Making it language-agnostic

Translate concepts to target-language idioms (classic-OOP-to-modern glossary: [references/design-principles.md](references/design-principles.md)):

- **Functions are lightweight objects:** Strategy = callback; Command = closure; Template Method = HOF; Observer = emitter; simple Factory = function. Use objects only when state, multiple ops, or a name pays off.
- **Use built-ins first** (generators, decorators, module singletons, pattern matching) and name the pattern they embody.
- **Sum types shift polymorphism:** exhaustive pattern matching is a first-class alternative to subclassing (see the axis-of-change check above).
- **Match error idioms:** no exceptions in `Result` codebases, no ignorable magic returns, no exceptions for normal checkable conditions.
- **Without inheritance**, pull up/push down become shared functions, modules, mixins, or embedded structs.
- **Dynamic languages** lack enforced privacy/immutability; rely on conventions, frozen values, and tests.
- **Thresholds are heuristics** (method length, param count), not rules.

## Self-check before you answer

- **Failure equivalence:** walk every failure exit. Catch *merged errors* (flattened checks relabelling distinct failures) and *tolerant rewrites* (`o["k"]`→`o.get("k")`, `?.`, silent defaults).
- **Side-effect ordering:** verify logs, writes, and sends didn't cross a throw, early return, or malformed-input crash; test a malformed case.
- **Runtime-bound symbols & wire/persisted contracts:** before deleting, hiding, renaming, or extracting fields, check reflection, DI, decorators/routes, dynamic imports, exports, and JSON/RPC/ORM/DB/cache-key shapes.
- **No test tampering:** never relax assertions, widen tolerances, or update snapshots to make a failing refactor pass — revert first. If tests break only from over-mocking private internals, pin outer observable behavior first.
- **Async / concurrency & complexity equivalence:** never parallelize sequential `await`s (`Promise.all`/`gather`), move mutations across `await` cancellation points, hold locks across `await`/I/O, or introduce $O(n^2)$ / N+1 regressions.
- **Characterization proof:** confirm tests ran on the *original* as well as the refactored code, plus mutation-check evidence.
- **Computed values only:** never invent counts, outputs, or float artifacts.
- **Guarantees match claims:** interfaces enforce methods, not registry entries (test every code resolves). Trace consequences line by line.
- **New code bar:** probe edges and partial-failure state. File writers others read must write to a temp file, rename on success, and clean up on failure.
- **Internal consistency:** trace criticized paths end to end so findings never contradict.
- **`git diff` hygiene:** check for unrelated formatting churn, scope creep, zombie internal wrappers, and leftover scaffolding.
- **Reviews go beyond structure:** error handling, shared mutable state / concurrency, money/time types, resource cleanup.

## Presenting the work

- Name smell, move/pattern, and payoff in 1–2 sentences. Skip lectures.
- Show before/after in the user's language and naming style; list ordered steps and test checkpoints for multi-step moves.
- State trade-offs and **where you stopped and why**.
- List preserved suspicious behaviors (one line each); report genuine defects as separate proposed *behavior changes*.
- Report verification precisely (original + refactored tests, mutation check, typecheck/lint) and state what was *not* verified.
- Say "leave it alone" when warranted. Keep *why* comments.

## Reference files

Read only what the task needs.

| File | Read when |
|---|---|
| [references/design-principles.md](references/design-principles.md) | Judging design, LSP/inheritance, deep modules, classic-to-modern glossary |
| [references/code-smells.md](references/code-smells.md) | Diagnosing; full smell catalog (classic, modern boundary/async, and LLM pitfalls) |
| [references/refactoring-techniques.md](references/refactoring-techniques.md) | Preconditions, mechanics, and caveats (classic & Fowler 2e techniques in 6 groups, with TOC line ranges) |
| [references/worked-examples.md](references/worked-examples.md) | Before/after walkthroughs (guards, naming, params, type codes, chains, pattern weights, error-preserving Result pipeline, split phase) |
| [references/characterization-testing.md](references/characterization-testing.md) | Untested code: pinning, old-vs-new harness, mutation checks, non-determinism |
| [references/legacy-and-large-scale.md](references/legacy-and-large-scale.md) | Tangles or big migrations: seams, sprout/wrap, parallel change, strangler, Mikado, data/wire |
| [references/patterns-creational.md](references/patterns-creational.md) | Factory Method, Abstract Factory, Builder, Prototype, Singleton |
| [references/patterns-structural.md](references/patterns-structural.md) | Adapter, Bridge, Composite, Decorator, Facade, Flyweight, Proxy |
| [references/patterns-behavioral.md](references/patterns-behavioral.md) | Chain, Command, Iterator, Mediator, Memento, Observer, State, Strategy, Template Method, Visitor |
| [references/pattern-selection.md](references/pattern-selection.md) | Pattern selector, look-alikes, modern counterparts, combining/evolving patterns |
