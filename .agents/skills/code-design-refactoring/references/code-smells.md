# Code Smells Catalog

A smell is a surface symptom suggesting a deeper structural problem. Smells accumulate gradually, usually because adding to what exists feels cheaper than creating something new. Left alone they compound until change becomes paralyzingly expensive, so treat them while small. A smell is a prompt to look, not proof of a defect: each entry lists when leaving it is the right call.

Technique names in **bold** are detailed in `refactoring-techniques.md`.

## Contents
- Bloaters: Long Method, Large Class, Primitive Obsession, Long Parameter List, Data Clumps, Boolean / Flag Argument
- Object-Orientation Abusers: Switch Statements, Temporary Field, Refused Bequest, Alternative Classes with Different Interfaces
- Change Preventers: Divergent Change, Shotgun Surgery, Parallel Inheritance Hierarchies
- Dispensables: Mysterious Name, Comments, Duplicate Code, Lazy Class, Data Class, Dead Code, Speculative Generality
- Couplers: Feature Envy, Inappropriate Intimacy, Message Chains, Middle Man
- Shared & Mutable State: Global Data, Mutable Data
- Modern Runtime, Boundary & LLM-Generated Smells: Async & Concurrency, Boundary / Data / Error, LLM-Generated Pitfalls
- Other: Incomplete Library Class

---

## Bloaters
Code that has grown too big to handle comfortably. Growth is incremental; nobody decides to write a 300-line function.

### Long Method
- **Signs**: Multiple levels of abstraction mixed together, deep nesting, or several distinct sub-goals in one body. Inline comments acting as section headings are a strong signal. Line count alone is *not* a smell.
- **Cause**: It is mentally cheaper to add two lines to an existing function than to create a new one; repeat for years.
- **Treatment**:
  - **Extract Method** for cohesive sub-goals that deserve a clear name.
  - If sequential stages mix parsing/planning and execution: **Split Phase**.
  - If locals and parameters get in the way: **Replace Temp with Query**, **Introduce Parameter Object**, **Preserve Whole Object**.
  - If locals are hopelessly tangled: **Replace Function with Command** (Method Object).
  - Conditionals: **Decompose Conditional**. Loops: **Replace Loop with Pipeline**, **Split Loop**, or extract the loop/body into its own function.
- **Payoff**: Functions organized around one level of abstraction are easier to verify and reuse, and expose hidden duplication.
- **Ignore when**: the function is flat, linear, and cohesive; extracting single-use micro-helpers only adds indirection (shallow modules).
- **Note**: Function-call overhead is negligible in nearly all cases; *asymptotic complexity and I/O count are not* (watch repeated queries or $O(n^2)$ work when extracting).

### Large Class
- **Signs**: Many fields, many methods, many lines; the type plays several roles.
- **Cause**: Same economics as Long Method, at type level.
- **Treatment**:
  - **Extract Class** when a subset of behavior forms its own component.
  - **Extract Subclass** when some behavior applies only in certain cases or comes in variants.
  - **Extract Interface** when it helps to spell out the operations particular clients use.
  - UI type holding domain data and logic: move those to a domain object; keep them separated (see **Duplicate Observed Data** for classic stateful UIs).
- **Payoff**: Less to hold in your head; splitting often exposes duplication.

### Primitive Obsession
- **Signs**: Built-in types standing in for domain concepts (money, ranges, phone numbers, identifiers); numeric or string constants encoding categories (`ROLE_ADMIN = 1`); string constants used as keys to simulate fields in a generic map or array.
- **Cause**: One more primitive field is always easier than a new type. Type codes appear when a concept is modeled as "a set of allowed numbers/strings".
- **Treatment**:
  - Group related primitives into their own type and move their behavior in: **Replace Data Value with Object**.
  - Primitives passed around as parameters: **Introduce Parameter Object** or **Preserve Whole Object**.
  - Type codes: native enum / sum type / literal union, or **Replace Type Code with Class** (no behavioral effect), **with Subclasses**, or **with State/Strategy** (affects behavior).
  - Positional arrays/raw dicts as records: **Encapsulate Record** or **Replace Array with Object**.
- **Payoff**: Validation and operations live with the data; the type system starts catching mistakes; duplication becomes visible.

### Long Parameter List
- **Signs**: More than three or four parameters.
- **Cause**: Several algorithms merged into one function with parameters selecting among them; or an effort to decouple by making the caller create and pass in everything.
- **Treatment**:
  - Argument is just the result of calling something the function could call itself: **Replace Parameter with Method Call**.
  - Several arguments are all read off one object: **Preserve Whole Object**.
  - Arguments come from different sources but belong together: **Introduce Parameter Object**.
- **Ignore when**: Removing the parameters would create an unwanted dependency between types or hide I/O. Coupling is worse than a long list.

### Data Clumps
- **Signs**: The same few values show up together as fields in several types or as parameters in several signatures (host/port/user/password; start/end; x/y/z).
- **Test**: Delete one of the values mentally. If the rest no longer make sense, they are a single concept.
- **Treatment**: Fields: **Extract Class**. Parameters: **Introduce Parameter Object**, then **Preserve Whole Object** at call sites. Then look for behavior that should move into the new type.
- **Ignore when**: Passing the whole object would couple two types that are otherwise independent.

### Boolean / Flag Argument
- **Signs**: A boolean (or mode enum) parameter steers a function down unrelated code paths, forcing readers of call sites to guess what `render(doc, true, false)` means.
- **Treatment**: **Replace Parameter with Explicit Methods** (one clearly named function per path), or extract the shared core and wrap it with two callers. If several options genuinely combine, use an options record (**Introduce Parameter Object**).
- **Ignore when**: The flag is stored/forwarded as genuine data (e.g., `setEnabled(flag)` or a single-purpose config field) rather than switching algorithms.

---

## Object-Orientation Abusers
Incomplete or incorrect use of polymorphism, encapsulation, and inheritance.

### Switch Statements
- **Signs**: A large `switch`/`match` or if-else ladder keyed on a type or mode, especially when the same branching appears in several places, so that adding a variant means hunting them all down.
- **Treatment**:
  - Isolate the conditional with **Extract Method**, put it where the data lives with **Move Method**.
  - Keyed on a type code: prefer sum types + exhaustive match or a data table where idiomatic; otherwise **Replace Type Code with Subclasses** or **with State/Strategy**, then **Replace Conditional with Polymorphism**.
  - Few branches, all calling the same function with different arguments: **Replace Parameter with Explicit Methods** is enough.
  - One branch handles "nothing there": **Introduce Special Case** (or `Option`/nullable types).
- **First ask**: do new *variants* or new *operations* arrive more often? Polymorphism makes variants cheap and operations costly; branching does the reverse (see the axis-of-change check). Only proceed if variants are the axis that changes, or if nothing reports a forgotten branch.
- **Ignore when**: The switch does simple things and lives in one place; or it sits inside a factory choosing which implementation to create (one such switch is expected and fine). In languages with sum types and exhaustiveness checking, matching is often idiomatic; the smell is the *duplication* of the same match across the codebase.

### Temporary Field
- **Signs**: Fields that are populated only while one algorithm runs and are empty otherwise.
- **Cause**: Avoiding a long parameter list by parking algorithm inputs in fields.
- **Treatment**: Move the fields and the code using them into their own type (**Extract Class**, effectively a command object via **Replace Function with Command**). Use **Introduce Special Case** to remove "is it set?" checks.

### Refused Bequest
- **Signs**: A subclass uses only a little of what it inherits; inherited methods are left unused or overridden to throw.
- **Cause**: Inheritance used purely to grab some code, between types that are not really related.
- **Treatment**: No genuine is-a relationship: **Replace Inheritance with Delegation**. Relationship is sound but the parent is too broad: move what the subclass needs into a new common parent with **Extract Superclass**.

### Alternative Classes with Different Interfaces
- **Signs**: Two types do the same job with differently named operations.
- **Cause**: Someone did not know the first one existed.
- **Treatment**: Converge the interfaces with **Change Function Declaration** (**Rename Method**, **Add Parameter**), **Move Method**, **Parameterize Method**. If only part overlaps, **Extract Superclass**. Then delete the redundant type if possible.
- **Ignore when**: The two types live in separate libraries you do not control. (An Adapter can still give them a common face.)

---

## Change Preventers
A change in one place forces changes in many others, making development progressively more expensive.

### Divergent Change
- **Signs**: One type gets edited for many unrelated reasons (adding a product type means touching its finding, displaying, *and* ordering code).
- **Treatment**: **Extract Class** along the lines of change, or **Split Phase** for sequential concerns. Shared behavior across resulting types: **Extract Superclass** / **Extract Subclass**.
- Mirror image of Shotgun Surgery: here *many kinds of change hit one type*.

### Shotgun Surgery
- **Signs**: One logical change requires small edits across many types.
- **Cause**: One responsibility smeared across many places, sometimes the result of splitting too eagerly.
- **Treatment**: Gather the behavior with **Move Method** and **Move Field** into one type (create one if none fits), or **Combine Functions into Class / Transform**. Emptied-out types: **Inline Class**.

### Parallel Inheritance Hierarchies
- **Signs**: Every new subclass in one hierarchy requires a matching subclass in another.
- **Treatment**: Make instances of one hierarchy hold references to the other, then fold one hierarchy away using **Move Method** and **Move Field**.
- **Ignore when**: De-duplicating produces something uglier. Parallel hierarchies are sometimes the price of avoiding a worse mess; revert and live with it.

---

## Dispensables
Things whose removal would make the code cleaner and easier to understand.

### Mysterious Name
- **Signs**: Functions, variables, types, or fields whose names hide what they do, describe *how* instead of *what*, or have drifted from their current behavior.
- **Treatment**: **Change Function Declaration**, rename the variable/field/type. If a crisp, honest name won't come, that usually signals a deeper design problem (mixed responsibilities or missing concept) — untangle that first.
- **Ignore when**: Short conventional names in a tiny scope (`i` in a loop, `x`/`y` in math, `err`/`ok` in idiomatic Go).

### Comments
- **Signs**: A function dense with explanatory comments narrating *what* the next lines do.
- **Cause**: The author sensed the code was not self-explanatory and masked it rather than fixing it.
- **Treatment**: Complex expression: **Extract Variable**. Commented section: **Extract Method**, often using the comment text as the name. Still unclear: **Change Function Declaration** (rename). Comment states a required condition: **Introduce Assertion**.
- **Keep when**: The comment explains *why* something is done a particular way, documents a subtle invariant/workaround, or summarizes a genuinely complex algorithm after simplification has been exhausted.

### Duplicate Code
- **Signs**: Fragments that look alike, or that look different but do the same job (subtler, harder to spot).
- **Cause**: Parallel work by people unaware of each other; copy-paste under deadline.
- **Treatment by location**:
  - Same type: **Extract Method**, call from both places.
  - Sibling subclasses: **Extract Method** in both, then **Pull Up Method** (and **Pull Up Field** for what it uses). In constructors: **Pull Up Constructor Body**. Similar but not identical: **Slide Statements** first, then **Form Template Method** (or pass varying steps as functions). Same result by different algorithms: pick the better one, **Substitute Algorithm**.
  - Unrelated types: extract a shared helper/module, **Combine Functions into Class / Transform**, or **Extract Superclass** / **Extract Class** with delegation.
  - Many conditions leading to the same action: **Consolidate Conditional Expression**, then extract the combined test.
  - Same statements in every branch: **Consolidate Duplicate Conditional Fragments**.
- **Ignore when**: Two fragments merely *look* alike across unrelated domains with different reasons to change (coincidental duplication); merging them couples independent axes of change (Rule of Three / AHA).

### Lazy Class
- **Signs**: A type that does too little to justify the cost of understanding it. Often a leftover after refactoring, or scaffolding for plans that never happened.
- **Treatment**: **Inline Class**; for thin subclasses, **Collapse Hierarchy**.
- **Ignore when**: It deliberately marks out a concept for imminent development or forms a clean module boundary. Balance clarity against simplicity.

### Data Class
- **Signs**: Only fields and accessors; all logic about that data lives in its clients.
- **Treatment**: **Encapsulate Field** (or **Encapsulate Record**) for mutable public data; **Encapsulate Collection** for collections. Then study the clients: behavior that belongs with the data moves in via **Extract Method** + **Move Method**. Tighten access with **Remove Setting Method** and **Hide Method**.
- **Note**: A plain record is a normal starting point, and immutable data carriers (DTOs, messages, config, ADT variants) are legitimate in many architectures. The smell is behavior about that data being duplicated across its clients.

### Dead Code
- **Signs**: A variable, parameter, field, function, type, or conditional branch that is never used or reached.
- **Treatment**: Delete it; version control remembers. Tooling (IDE, linters, coverage) finds it fastest. Unneeded types: **Inline Class** / **Collapse Hierarchy**. Unneeded parameters: **Change Function Declaration** (**Remove Parameter**).
- **Ignore / Verify**: Before deleting, check for runtime or boundary bindings that static search misses — reflection, DI containers, decorators/routes/CLI command registration, dynamic imports, ORM/serializer hooks, test fixtures, and public package exports (`__all__`, `index.ts`, exported Go/Rust/Java symbols).

### Speculative Generality
- **Signs**: Abstractions, hooks, parameters, or types created for a future that has not arrived.
- **Treatment**: Unused abstract parents: **Collapse Hierarchy**. Pointless delegation: **Inline Class**. Unused functions: **Inline Method** or delete. Unused parameters: **Change Function Declaration** (**Remove Parameter**). Unused fields: delete.
- **Ignore when**: You are writing a framework or library whose users need those extension points, or the element is an active test seam. Before deleting, confirm it is not used by tests or runtime bindings.

---

## Couplers
Excessive coupling between types, or what happens when coupling is replaced by excessive delegation.

### Feature Envy
- **Signs**: A function reaches into another object's data more than it uses its own.
- **Cause**: Often appears right after data was moved out to a data class while the operations stayed behind.
- **Treatment**: Whole function belongs elsewhere: **Move Method**. Only part of it: **Extract Method**, then move that part. Uses several objects: place it with the one whose data it uses most, or split it.
- **Ignore when**: Behavior is intentionally held apart from data so it can vary independently (Strategy, Visitor, data-oriented/functional modules).

### Inappropriate Intimacy
- **Signs**: One type uses another's internal fields and methods. Good types know as little about each other as possible.
- **Treatment**: **Move Method** / **Move Field** to where the parts are actually used (only if the original owner truly does not need them). Or make the relationship official: **Extract Class** + **Hide Delegate**. Mutual dependence: **Change Bidirectional Association to Unidirectional**. Between subclass and parent: consider **Replace Delegation with Inheritance** (or the reverse if the inheritance is the problem).

### Message Chains
- **Signs**: `a.getB().getC().getD()`. The client is coupled to the whole navigation path; any change along it breaks the client.
- **Treatment**: **Hide Delegate**. Better, ask what the client ultimately wants, **Extract Method** for that, and **Move Method** it to the start of the chain.
- **Ignore when**: Hiding would turn intermediate types into Middle Men and obscure where the work happens. Fluent builders and query/stream pipelines that return the same abstraction at each step are not this smell.

### Middle Man
- **Signs**: Most of a type's methods just forward to another object.
- **Cause**: Over-enthusiastic Hide Delegate, or a type whose real work has gradually migrated elsewhere.
- **Treatment**: **Remove Middle Man**: let clients talk to the delegate directly.
- **Ignore when**: The indirection exists on purpose: to break a dependency, or as a Proxy, Decorator, Facade, or Adapter.

---

## Shared & Mutable State
Classic state smells elevated in Fowler's 2nd edition because they defeat local reasoning, refactoring safety, and concurrency.

### Global Data
- **Signs**: Mutable global variables, module-level singletons, or process-wide registries read and written from anywhere — changing one site silently breaks distant code and tests leak state into each other.
- **Treatment**: **Encapsulate Variable** to control access and locate every writer; then narrow scope by passing explicitly, injecting at the composition root, or moving into an owning instance.
- **Ignore when**: Data is truly immutable (compile-time constants, frozen config loaded once at startup) or an explicit process singleton wired at the boundary.

### Mutable Data
- **Signs**: Shared objects, arrays, or records mutated in place from multiple places; derived values stored alongside source fields and drifting out of sync; temporal bugs that depend on call order.
- **Treatment**: **Encapsulate Variable**, **Split Temporary Variable**, **Separate Query from Modifier**, **Remove Setting Method**, **Combine Functions into Transform** (or immutable value objects via **Change Reference to Value**). Compute derived values on demand where cheap.
- **Ignore when**: Localized mutation inside a single function with no escaping references, or a measured hot path / stateful simulation engine with clear ownership.

---

## Modern Runtime, Boundary & LLM-Generated Smells
Symptoms from concurrent runtimes, service/storage boundaries, and AI-assisted edits that the classic 1999 OOP catalog did not cover.

### Async & Concurrency Smells
- **Lock Held Across `await` / I/O**: Holding a mutex or critical section while awaiting network/disk work stalls unrelated tasks and invites deadlocks. Copy the minimum state under the lock, release, `await`, then re-acquire and re-check invariants.
- **Fire-and-Forget Tasks**: Unawaited promises, detached goroutines, or background tasks lose errors, outlive request scopes, and break graceful shutdown. `await` them, run under structured concurrency / a supervised task group, or attach error logging and shutdown draining.
- **Missing Cancellation Propagation**: Ignoring or dropping `AbortSignal` / `context.Context` / cancellation tokens across async layers leaks work after timeouts or client disconnects. Thread cancellation down to every I/O call and long loop.
- **Accidental `await` Parallelization / Suspension-Point Races**: Wrapping sequential `await`s in `Promise.all` / `asyncio.gather` when order, rate limits, or shared state matter; or reading state before an `await` and writing derived state after it without re-checking (interleaving TOCTOU). Keep dependent steps sequential and guard shared state across suspension points.
- **Unnecessary Async Coloring**: Marking pure CPU/transformation functions `async` "just in case", forcing callers to `await` and introducing needless suspension points. Keep pure logic synchronous (Functional Core).

### Boundary, Data & Error Smells
- **Hidden N+1 Queries**: Issuing a DB, ORM lazy-load, or HTTP call per loop iteration — often hidden behind a property getter, **Move Method**, or **Replace Parameter with Method Call**. Batch/prefetch outside the loop and pass loaded data in.
- **Temporal Coupling**: Objects requiring an undocumented call order (`init()` → `configure()` → `start()` → `run()`), crashing or corrupting state when misused. Require dependencies at construction (factory / typestate / returned handle) so invalid states are unrepresentable.
- **Combinatorial Boolean / Stringly-Typed State Machines**: Parallel flags (`isLoading`, `isError`, `hasData`) or unchecked status strings permitting impossible combinations. Replace with a discriminated union / sum type / explicit state transitions.
- **Ambient Globals / Env / Clock Reads**: Calling `os.environ`, `process.env`, `Date.now()`, RNG, or filesystem APIs deep inside domain logic makes tests flaky and hides dependencies. Read at the boundary and pass values or a narrow dependency in.
- **Broad `catch` / Swallowed Errors**: `except Exception: pass`, empty `catch {}`, or returning `null`/`[]`/`false` on failure hides real faults and turns crashes into silent corruption. Catch only errors you can meaningfully handle, preserve cause/context, or let them propagate.
- **Resource Leaks**: Files, sockets, DB connections, locks, timers, or listeners left unclosed on early return or throw paths. Tie cleanup to scope (`with`, `using`, `defer`, `try`/`finally`, RAII).
- **Leaky ORM / DTO-Domain Coupling**: Passing ORM entities, lazy proxies, or raw JSON/protobuf wire structs throughout domain logic couples internal refactors to DB schemas and wire formats. Map through explicit DTO adapters / anti-corruption layers at the boundary.
- **Circular Module Imports**: Mutual imports between packages/modules cause Go compile errors, Python `ImportError`, or JS/TS `undefined` bindings at load time. Extract shared types into a leaf module, invert via callback/interface, or merge co-changing units.

### LLM-Generated Pitfalls & How to Look for Them
AI edits pass happy-path tests while silently degrading structure or weakening guarantees. Scan diffs specifically for these seven patterns:

- **Parallel / Duplicated Logic Across Files & Handlers**
  - **How to look for it**: Grep sibling modules, `utils/`, and `git diff` by domain keyword, verb, regex/format pattern, or return type for repeated parsing, validation, retry, or error-mapping blocks.
  - **Treatment**: Consolidate into one shared helper when they share the same reason to change.
  - **Ignore when**: Similarity is coincidental across unrelated domains with independent change axes (AHA / Rule of Three).
- **Shallow Single-Use Micro-Helpers & Pass-Through Wrappers**
  - **How to look for it**: Check reference counts (LSP/grep) for every newly added function or class in the diff; flag any with 1 caller whose body is a few trivial lines or whose signature rivals its implementation.
  - **Treatment**: Inline back (**Inline Method** / **Inline Class**) so callers read linearly.
  - **Ignore when**: It isolates a distinct sub-goal, tricky invariant, recursion/closure scope, or intentional public API seam.
- **Speculative Abstractions & Single-Implementation Interfaces**
  - **How to look for it**: Check implementation and caller counts for new interfaces, abstract base classes, factories, registries, or feature flags introduced by the diff.
  - **Treatment**: Collapse to the concrete function/type until a second real implementation exists.
  - **Ignore when**: It is an explicit I/O or test seam, or a documented public extension point for a library/plugin.
- **Re-invented Codebase / Stdlib Utilities**
  - **How to look for it**: For every new date, path, retry, slug, formatting, or collection helper in the diff, search repo helpers, existing imports, and the language stdlib for equivalents.
  - **Treatment**: Delete the bespoke copy and reuse the existing repo or stdlib utility.
  - **Ignore when**: The existing utility has a proven bug/incompatibility or a hard constraint (zero-dep, bundle size, allocation budget) forbids it.
- **Tolerant Rewrites & Swallowed Failure Paths**
  - **How to look for it**: Inspect every new `?.`, `??`, `.get(..., default)`, `|| default`, and `catch`/`except` in `git diff` side-by-side with the original failure exits.
  - **Treatment**: Restore explicit failure propagation and narrow catches so bad inputs/errors still fail where they used to.
  - **Ignore when**: Handling genuinely optional external input at a trust boundary with a specified default.
- **Defensive Re-validation Inside Internal Layers**
  - **How to look for it**: Scan internal functions in the diff for null/type/shape/range guards that repeat checks already guaranteed by callers or the type signature.
  - **Treatment**: Move checks to the entry boundary (*Parse, Don't Validate*) and rely on typed invariants internally.
  - **Ignore when**: Crossing a public API, plugin, FFI, or deserialization boundary, or reading mutable shared state whose invariant may have been invalidated.
- **Brittle Over-Mocked Tests & Test Tampering**
  - **How to look for it**: Review test diffs separately (`git diff -- '*test*' '*spec*'`) for patched private internals, loosened assertions (`toBeTruthy`/`assert x`), deleted/skipped tests, or blind snapshot updates.
  - **Treatment**: Revert weakened assertions immediately; pin outer observable behavior with characterization or integration tests instead of mocking internals.
  - **Ignore when**: The user explicitly asked to change observable behavior, and the updated expectation reflects that requested change.

---

## Other

### Incomplete Library Class
- **Signs**: A third-party type lacks something you need and you cannot change it.
- **Treatment**: One or two additions: **Introduce Foreign Method**. Many: **Introduce Local Extension** (subclass or wrapper). Where the language offers extension methods, traits, or similar, use them.
- **Cost**: Your extension must track library changes.
