# Design Principles

Principles explain *why* some structures survive change better than others. Patterns are mostly these principles applied to a specific recurring problem. Terminology here is class-based; translate concepts, not syntax, to your language:

| Classic term | What it really means | Equivalents across languages |
|---|---|---|
| Class | A unit bundling data with the behavior that owns it | struct + functions, module, record with associated functions, closure over state |
| Interface / abstract class | A contract a caller depends on | protocol, trait, type class, structural/duck typing, function signature |
| Subclass + override | Selecting behavior by variant | trait impls, sum types + pattern matching, dispatch tables, passing functions |
| Method | Function with privileged access to some data | any function; "move method" = move the function next to the data it uses most |
| Private / encapsulation | Limiting who can touch internals | module-private names, unexported identifiers, closures, naming conventions |
| Getter/setter | A controlled access point | properties, accessor functions, immutable records with "with" copies |
| Exception | Out-of-band error path | Result/Either types, error return values where idiomatic, panics only for bugs |
| Null object | A do-nothing stand-in to avoid null checks | Option/Maybe types, default implementations, empty collections |
| Static factory method | A named function that returns an instance | constructor functions, `new_*`/`from_*` functions, companion objects |

## Contents
1. What good design optimizes for
2. Foundations: abstraction, encapsulation, inheritance, polymorphism
3. Relationships between objects (weakest to strongest)
4. Three core principles
5. SOLID
6. Supporting heuristics
7. Pragmatism

---

## 1. What good design optimizes for

**Reuse.** Reusing code cuts cost and time, but only if the code can survive a new context. Tight coupling, dependence on concrete types, and hard-coded operations all block reuse. There are three levels of reuse: individual types and libraries (lowest level, lowest risk), frameworks (highest level, big investment, "don't call us, we'll call you"), and patterns in between, which reuse *design ideas* rather than code and carry far less risk than building a framework.

**Extensibility.** Change is the one certainty. It arrives for three reasons: you understand the problem better once you have built a first version; the environment shifts underneath you (platforms, dependencies, regulations); and success moves the goalposts because users now see what else is possible. Design so that likely changes are cheap, without trying to predict every change.

**Deep vs. shallow modules (Ousterhout).** Favor *deep* modules—a small, simple interface hiding substantial complexity or decisions—over *shallow* wrappers and tiny pass-through helpers. Do not split a cohesive block if the resulting interface is nearly as complex as the body, or forces readers to jump between files to hold both halves in their head.

Both goals are bought with added complexity. The craft is spending that complexity only where change or reuse is actually expected.

## 2. Foundations

- **Abstraction**: a model of a real thing limited to one context, accurate about what matters there and silent about everything else. The same real-world entity is modeled differently in different applications.
- **Encapsulation**: hiding state and behavior behind a limited public surface. Callers depend on the surface; internals stay free to change. Interfaces/protocols are the formal version: a contract about behavior only.
- **Inheritance**: building a new type on an existing one. Main benefit is reuse. Main cost: the subtype is locked into the parent's entire interface and must honor all of it, including abstract members that may not suit it. Most languages allow one parent but many interfaces.
- **Polymorphism**: calling an operation through a general type and having the actual variant's implementation run, without the caller knowing which variant it holds. This replaces type-checking conditionals when the variant set is *open* (extensible by callers or plugins). For a *closed* set of variants with growing operations, sum types with exhaustive matching are often cleaner; when variants differ only by data values, prefer a data table.

## 3. Relationships between objects

From weakest to strongest coupling. Each level includes the ones above it.

| Relation | Meaning | Typical form |
|---|---|---|
| **Dependency** | A change to B's definition may force a change in A | A mentions B's name: parameter types, constructor calls |
| **Association** | A has lasting access to B and interacts with it | A holds B in a field (or a method always returns it) |
| **Aggregation** | A is a container/whole for Bs, but B can exist independently and belong to several containers | collection fields |
| **Composition** | A is made of Bs and controls their life cycle; B has no meaning outside A | owned parts created/destroyed by A |
| **Implementation** | A fulfills contract B; an A can be used wherever a B is expected | implements/conforms |
| **Inheritance** | A takes on B's interface *and* implementation and may extend it | extends |

Practical uses of this ladder:
- Depending on an interface instead of a concrete type *weakens* a dependency.
- "Composition over inheritance" in everyday speech covers both composition and aggregation: any "has-a" delegation.
- Bidirectional associations are legitimate but costly: both sides must be kept in sync, neither can be reused alone, and in some runtimes mutual references complicate memory reclamation. Prefer one-way links unless the reverse lookup is genuinely needed and expensive to compute.

### Beyond class diagrams: Connascence
Static UML arrows miss coupling hidden inside signatures, conventions, and runtime ordering. From weakest (static, easiest to change) to strongest (dynamic, hardest to spot):
- **Name / Type**: agreeing on a symbol name or static type signature. Preferred across module boundaries.
- **Position**: agreeing on argument or tuple order. Weaken to named fields or an options record.
- **Meaning / Value**: agreeing on magic numbers, string codes, or mirrored invariants. Weaken to enums, typed constants, or a single source of truth.
- **Execution order / Timing**: requiring hidden call sequences (`init()` before `run()`) or timing windows. Weaken with construction-time/typestate guarantees, explicit dataflow, or idempotent operations.
- **Rule of thumb**: weaken dynamic/positional coupling toward static/named coupling, shrink degree (number of coupled sites), and keep strong connascence strictly local.

## 4. Three core principles

### Encapsulate what varies
Find the aspects likely to change and wall them off from the stable parts. Think watertight compartments in a ship: damage floods one compartment, not the hull.

- *At function level*: pull the volatile calculation (say, a tax or pricing rule) out of the larger routine into its own function. The caller states *what* it wants; the *how* lives in one place.
- *At type level*: when the volatile logic grows its own helpers and data, move it to its own type and have the original delegate to it.

This is the motive behind Extract Method, Extract Class, Strategy, State, Bridge, and most other patterns.

### Program to an interface, not an implementation
Depend on abstractions rather than concrete types. A design is flexible if it can be extended without breaking existing code.

Procedure for loosening a collaboration between two types:
1. Work out exactly which operations the client needs from the other object.
2. Declare those in a new interface.
3. Have the concrete dependency implement it.
4. Make the client depend on the interface only.

The immediate result is *more* code and no visible benefit. Do it where an extension point is plausible (others will plug in variants, or you expect alternative implementations, or you need a test seam), not everywhere. The remaining coupling is usually object *creation*: start with **Dependency Injection** (pass collaborators or a creation function in from a single **composition root**), move to a simple factory function or options record if construction varies, and escalate to GoF Factory Method only when an existing class hierarchy needs an overridable subclass hook.

### Favor composition over inheritance
Inheritance is the most obvious reuse tool and the one with the most delayed costs:

- A subclass cannot shrink the parent's interface; it must implement everything, relevant or not.
- Overrides must stay behavior-compatible with the parent, because subclass instances flow into code written for the parent.
- The subclass sees parent internals, weakening encapsulation (and parents sometimes start accommodating children).
- Subclasses are tightly coupled to the parent: any parent change can break them.
- Inheritance varies along one axis only. With two or more independent axes (e.g. vehicle kind x engine kind x control kind) you get a combinatorial explosion of subclasses and parallel hierarchies.

Composition fixes this: give the object a reference to a helper for each axis and delegate. Each axis gets its own small hierarchy, combinations are assembled rather than subclassed, and a helper can be swapped at runtime. Inheritance says "is a"; composition says "has a".

Inheritance remains appropriate when the subtype truly is a behavioral extension of the parent and passes the substitution checklist below.

## 5. SOLID

### S - Single Responsibility
*A unit should have one reason to change.*

Goal: manage complexity. Small programs do not need this; growing ones do. When a type does several things, you must touch it whenever any one of them changes, and risk breaking the others each time. Symptom: you cannot keep the type in your head, or edits for unrelated reasons keep landing in it (Divergent Change). Remedy: Extract Class along the line between reasons (e.g. separate "managing employee data" from "formatting timesheet reports").

### O - Open/Closed
*Open for extension, closed for modification.*

Goal: adding features should not break code that already works. "Closed" means its interface is stable and others rely on it; "open" means new behavior can still be attached (subtype, plug in a strategy, register a handler). Typical move: for an *open* variant set, replace a hard-coded branch with an interface plus one implementation per variant so a new variant is a new file, not an edit; for a *closed* set with growing operations, use a sum type with exhaustive matching; when variants differ only by values, use a data table.

Limit: this is about new features. If the existing code has a bug, fix it in place; do not paper over it in a subclass.

### L - Liskov Substitution
*Anything that works with the parent type must keep working when handed a subtype.*

Critical for libraries and frameworks, where you cannot see or fix the client code. Unlike the other principles, this one has a concrete checklist for an overriding method:

1. **Parameters**: accept the same types or *more general* ones, never narrower.
2. **Return value**: return the same type or a *more specific* one, never broader (in dynamic languages: never a different kind of value).
3. **Errors**: raise—or return in a `Result`/error union—only the error types/variants the parent contract declares (or subtypes of them); callers' handlers and matches are written for those.
4. **Preconditions**: do not strengthen. If the parent accepts negative numbers, so must you.
5. **Postconditions**: do not weaken. If the parent guarantees it closes its connections, so must you.
6. **Invariants**: preserve everything that must always be true of the parent. This is the easiest to break because invariants are often implicit (living in tests or client assumptions). Safest extension style: *add* fields and methods; avoid altering inherited ones.
7. **Parent's private state**: do not modify it, even where reflection or lack of enforcement makes that possible.

Classic violation: a subtype that overrides an operation to throw "not supported" (a read-only document that cannot save). Clients must then type-check before calling, which also breaks Open/Closed. Fix by inverting the hierarchy (make the *less capable* type the base and let the more capable one extend it) or splitting into narrow capability traits/interfaces (ISP), e.g. `Readable` and `Writable`.

### I - Interface Segregation
*Clients should not be forced to depend on methods they do not use.*

Split "fat" interfaces into narrow, role-based ones. Implementers then provide only what makes sense for them (no stub methods), and a change to one role does not ripple to clients of another. A single type can implement several narrow interfaces. Classic trigger: an interface designed around one full-featured provider that later providers can only partially satisfy.

Limit: do not shred an already-focused interface. More interfaces means more complexity.

### D - Dependency Inversion
*High-level policy should not depend on low-level detail; both depend on abstractions, and details depend on abstractions.*

Low-level: disk, network, database, third-party APIs. High-level: business logic that orchestrates them. Building bottom-up tends to make business logic depend on primitives. To invert:
1. Describe the low-level operations the business logic needs as an interface **in business terms** (`openReport(file)`, not `openFile / readBytes / closeFile`). This interface belongs to the high level.
2. Make the high-level code depend on that interface.
3. Make low-level code implement it. The dependency arrow now points from detail to policy.

Payoff: swap or upgrade infrastructure without touching business logic; pairs naturally with Open/Closed.

**Functional Core, Imperative Shell.** Before inventing `IClock`/`IRepo` mock interfaces, lift I/O (clock, network, database, randomness) to a thin imperative shell and pass plain immutable values into pure, deterministic core functions. Reserve DIP interfaces for boundaries where the core must genuinely drive interchangeable effects.

## 6. Supporting heuristics

These recur throughout the smell and technique catalogs:

- **Things that change together belong together.** Put data next to the functions that use it; put a field where most of its users are.
- **Tell, don't ask.** For *encapsulated mutable state*, ask the object to perform the transition rather than querying its fields and mutating it from outside—this is what polymorphism and Move Method accomplish. For plain immutable data, passing values through pure functions is idiomatic and avoids unnecessary methods.
- **Command-query separation.** A function should either return information or change visible state, not both. Queries without side effects can be called freely, reordered, and used in conditions. Invisible caching inside a query does not count as a side effect. Exception: operations where the result of the command is naturally needed (e.g. "rows deleted").
- **One variable, one purpose.** Reusing a variable or reassigning a parameter for different meanings hides bugs and blocks extraction.
- **The best comment is a good name.** Reserve comments for *why* and irreducibly complex algorithms. When a block is a cohesive unit whose contract is meaningfully simpler than its body, extract it and use the comment as the name; do not extract shallow single-use helpers that merely hide a few lines behind a name just as detailed as the code.
- **Least knowledge.** A client that navigates `a.b().c()` depends on the whole path. Hide the navigation, but not so aggressively that every type becomes a forwarding shell.
- **Values vs. references (default to immutability).** *Reference objects* stand for one real-world entity and must be unique (customer, order); *value objects* are defined by their content, should be immutable, and may be freely duplicated (date, money, range). Default to immutable data and explicit state transitions `(State, Event) -> State`—values are far easier to reason about, test, and share across concurrent or distributed code.
- **Parse, don't validate (make illegal states unrepresentable).** Parse untrusted input once at the boundary into narrow, valid types (e.g., non-empty IDs, tagged state unions carrying only each state's valid fields) so internal code cannot represent or re-check impossible states.
- **Make assumptions executable.** Where code silently assumes a condition, state it as an assertion: living documentation that fails fast. Use real error handling, not assertions, for conditions that users or the environment can cause.
- **Separate domain from presentation.** Business data and rules must not live inside UI code; otherwise a second interface means duplication.
- **Locality of behavior & AHA (Rule of Three).** Prefer keeping related logic readable in one place over chasing tiny cross-file indirections. Wait for a third real use before extracting a shared abstraction, and never merge coincidental shapes from unrelated domains into a flag-riddled helper.
- **YAGNI.** Parameters, hooks, and abstract layers added "just in case" are a smell (Speculative Generality). Add them when the need is real. Exception: frameworks and libraries legitimately ship extension points they do not use themselves.

## 7. Pragmatism

Applied mechanically, these principles do more harm than good. Each one trades simplicity for flexibility; no successful product applies all of them everywhere. Use them as lenses when something already hurts or a specific change is foreseeable, keep a balance between clarity and flexibility, and be ready to reverse an abstraction that did not pay off (Inline Class, Collapse Hierarchy, Remove Middle Man exist for exactly that).
