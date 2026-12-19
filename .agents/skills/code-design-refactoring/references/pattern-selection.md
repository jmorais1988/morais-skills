# Choosing, Distinguishing, and Combining Patterns

Many patterns share a structure (one object holding another and delegating to it) yet solve different problems. **A pattern is defined by its intent, not by its class diagram.** Naming the pattern also tells other developers which problem you were solving, so pick the name that matches the problem.

## Contents
- Quick pattern selector
1. Before reaching for a pattern
2. Look-alikes, disentangled
3. From smell or refactoring to pattern
4. Principles and the patterns that embody them
5. Modern counterparts outside the 22 GoF
6. Patterns that work well together
7. How designs evolve

---

## Quick pattern selector

| If the problem is... | Consider |
|---|---|
| Creation code is coupled to concrete types; a framework user must substitute their own component | Factory Method *(or DI / factory function)* |
| Objects come in matching families (themes, platforms, vendors) that must not be mixed | Abstract Factory |
| Constructor with many optional parameters; same build process, different representations | Builder *(or options record / functional options)* |
| Need copies of objects without knowing their concrete type; many preset configurations | Prototype |
| Exactly one shared instance with controlled access (use sparingly) | Singleton *(prefer composition root)* |
| Useful existing/third-party type has the wrong interface | Adapter |
| A type varies along two independent dimensions and subclasses are multiplying | Bridge |
| Tree of parts and containers that clients should treat uniformly | Composite |
| Optional behaviors that must be stackable and combinable at runtime | Decorator |
| A complex subsystem needs a simple entry point | Facade |
| Huge number of similar objects exhausts memory | Flyweight |
| Need lazy loading, access control, caching, logging, or remoting in front of an object, same interface | Proxy *(explicit errors/timeouts if remote)* |
| A request must pass through a configurable sequence of handlers, any of which may stop it | Chain of Responsibility *(or `Result` pipeline)* |
| Operations must be queued, scheduled, logged, undone, or bound to UI triggers | Command |
| Traverse a collection without exposing its internal structure | Iterator |
| Many components talk to each other in a tangled web | Mediator |
| Snapshot and restore an object's state without breaking encapsulation | Memento |
| Objects must react to another object's events; the set of listeners changes at runtime | Observer |
| Behavior depends on a current state, with big state-machine conditionals | State *(or ADT + match)* |
| Several interchangeable algorithms for one job, chosen at runtime | Strategy *(or pass a function)* |
| Several near-identical algorithms differ only in certain steps | Template Method *(or HOF / trait defaults)* |
| New operations needed across a stable hierarchy of element types without editing them | Visitor *(or sum type + exhaustive match)* |

---

## 1. Before reaching for a pattern

Ask in this order:
1. **Is there real pressure?** A concrete change that is hard to make, duplication that keeps biting, a test seam that is needed now. If the pressure is hypothetical, wait (Speculative Generality).
2. **Would a simple refactoring do?** Extract Method, Extract Class, or a parameter often relieves the pressure with far less machinery.
3. **Does the language already provide it?** Iterators, first-class functions, decorators, events, module-level instances, pattern matching.
4. **Does the problem have the pattern's shape?** Check the entry's "Use when" list. If you have to squint, it is the wrong pattern.
5. **What does it cost?** Every pattern adds types and indirection. Recurring warnings from the catalog: two rarely changing algorithms do not need Strategy; a small, stable state machine does not need State; simple collections do not need a custom Iterator; a cohesive type does not need Bridge; Flyweight is only for a measured memory problem; Singleton is a last resort.

**Catalog scope.** Two deliberate boundaries:
- GoF #23 (**Interpreter**) is omitted—a **Composite** AST evaluated via functions/Visitor (or a dedicated parser library) covers it more cleanly.
- Distributed/resilience patterns (**Timeout**, **Retry + Backoff**, **Circuit Breaker**, **Outbox**) are separate boundary concerns, not local GoF wrappers.

## 2. Look-alikes, disentangled

### The wrappers: Adapter vs. Decorator vs. Proxy vs. Facade

| Pattern | Interface seen by the client | Purpose | Wraps |
|---|---|---|---|
| Adapter | A **different** one | Make an incompatible type usable | Usually one object |
| Decorator | The **same** | Add responsibilities; stackable recursively | One object, which may itself be a decorator |
| Proxy | The **same** | Control access: lazy loading, caching, permissions, logging, remoting | One object, whose lifecycle it usually manages itself |
| Facade | A **new, simplified** one | Hide the complexity of a whole subsystem | Many objects |

- Decorator vs. Proxy: the structure is nearly identical. A proxy typically creates and manages its service on its own; a decorator's composition is always decided by the client.
- Adapter vs. Facade: an adapter makes an *existing* interface usable; a facade defines a *new* one. Adapters usually wrap a single object; facades front an entire subsystem.
- Facade vs. Proxy: both buffer a complex entity and may initialize it, but a proxy shares its service's interface and is interchangeable with it.
- Adapter does not support recursive composition; Decorator does.

### Bridge vs. Adapter
Bridge is designed **up front**, so that parts of an application can be developed independently. Adapter is applied **after the fact**, to make existing incompatible types cooperate.

### Bridge vs. State vs. Strategy (and, to a degree, Adapter)
All are composition and delegation.
- **Strategy**: interchangeable ways of doing *one job*. Strategies are independent and unaware of each other; the client chooses.
- **State**: an extension of Strategy in which the helper objects represent *states*, may know about one another, and may *trigger transitions* in the context.
- **Bridge**: a structural split of *two whole hierarchies* (high-level abstraction and platform-level implementation). Being able to swap the implementation at runtime is a side effect, not the point.

### Strategy vs. Template Method
- Template Method relies on **inheritance**: it varies parts of an algorithm by overriding steps. It is static and operates at the type level.
- Strategy relies on **composition**: it swaps whole behaviors by supplying a different object. It is dynamic and operates at the object level.
Prefer Strategy when you need runtime switching or want to avoid coupling to a hierarchy. For a fixed skeleton with a few varying steps, prefer a higher-order function or trait default methods before inheritance-based Template Method.

### Strategy vs. Command
Both parameterize an object with some action.
- **Command** converts *any operation* into an object whose fields are its arguments, so that it can be deferred, queued, stored in a history, sent elsewhere, or undone.
- **Strategy** describes *different ways of doing the same thing* and swaps them inside one context.

### Decorator vs. Strategy
A decorator changes the **skin** of an object: behavior is wrapped around the outside. A strategy changes the **guts**: behavior is replaced on the inside.

### Decorator vs. Composite
Both rely on recursive composition. A decorator has exactly **one** child and *adds responsibilities* to it. A composite has **many** children and *aggregates* their results. They cooperate well: a decorator can extend a specific node within a composite tree.

### Decorator vs. Chain of Responsibility
The class structure is nearly the same. CoR handlers perform arbitrary, mutually independent operations and **may stop the request** (short-circuiting middleware: auth, rate-limit, cache — also a Proxy concern when fronting one service). Decorators extend behavior while staying consistent with the base interface and **do not break the flow** (pass-through middleware: logging, compression, metrics).

### Four ways to connect senders and receivers

| Pattern | Connection |
|---|---|
| Chain of Responsibility | The request travels down a runtime-assembled line of candidate receivers, stopping when one of them takes it |
| Command | A unidirectional link from sender to receiver, with the request itself reified as an object |
| Mediator | No direct links at all; every component talks to a central mediator |
| Observer | Receivers subscribe and unsubscribe dynamically |

### Mediator vs. Observer
The goals differ. Mediator **eliminates mutual dependencies** among a set of components by making them all depend on one object. Observer **establishes dynamic one-way connections** in which some objects act as subordinates of others. A popular Mediator *implementation* uses Observer (the mediator publishes events and the components subscribe), which makes the two look alike. A mediator that is permanently wired to its components is still a Mediator. If *every* component becomes a publisher, there is no central mediator left, only a distributed web of observers.

### Facade vs. Mediator
Both organize collaboration among many tightly coupled types. A facade adds **no new functionality**; the subsystem is unaware of it, and its objects still talk to each other directly. A mediator **centralizes** communication; components know only the mediator and do not talk directly.

### Abstract Factory vs. Builder
Abstract Factory produces **families** of related objects and returns each product **immediately**. Builder assembles **one complex object step by step**, allowing extra construction steps before the product is fetched.

### Abstract Factory vs. Facade
When all you need to hide from client code is *how subsystem objects get created*, use a factory function or composition root for a single family, and reserve Abstract Factory strictly for *multiple interchangeable families*.

### Factory Method vs. Prototype
Factory Method is based on inheritance (one creator subclass per product) but needs no initialization step. Prototype avoids inheritance and its drawbacks but requires the possibly complicated initialization, or copying, of the clone.

### Factory Method vs. Template Method
Factory Method is a specialization of Template Method, where the overridable step is "create the object". A factory method frequently appears as one step inside a larger template method.

### Flyweight vs. Singleton
A singleton has exactly one instance and may be mutable. Flyweights come in many instances, one per distinct intrinsic state, and must be immutable.

### Flyweight vs. Facade
Flyweight is about making **lots of small objects**; Facade is about making **one object that stands for an entire subsystem**.

### Memento vs. Prototype
For undo, cloning the whole object with Prototype can be a simpler alternative to Memento, provided the object is fairly simple and has no links to external resources, or those links are easy to re-establish.

### Visitor vs. Command
Command reifies **one invocation** (receiver, method, arguments) for queuing, scheduling, or undo. Visitor adds **type-dispatched operations** across a closed hierarchy of element types without modifying those types.

### Polymorphism vs. branching vs. Visitor: which axis changes?
With several variants and several operations, every structure makes one axis cheap and the other costly. Branching over a closed set (switch, or pattern matching on a sum type) makes new *operations* cheap and new *variants* costly. Polymorphism makes new *variants* cheap and new *operations* costly, since every implementation must gain the method. Visitor buys the branching trade-off (cheap operations, costly variants) in languages that cannot express a closed set of variants natively, at the price of an `accept` method per element and double dispatch. So in a language with sum types and exhaustiveness checking, reaching for Visitor usually recreates what `match` already provides; a visitor-like trait remains useful there mainly for sharing one *traversal* across many operations. Decide from the codebase's real history of change, and revisit if that history shifts. An open set of variants (third-party plugins) always requires the polymorphic form.

## 3. From smell or refactoring to pattern

| Smell or situation | Refactoring route | Pattern it arrives at |
|---|---|---|
| Switch on a type code repeated in several places | Replace Type Code with Subclasses / State-Strategy, then Replace Conditional with Polymorphism (for open sets) | Data table / Sum type + exhaustive match; State, Strategy |
| State-machine conditionals in every method | Extract the code for each state | State |
| Massive conditional selecting a variant of one algorithm | Extract each variant behind a common interface | Strategy |
| Subclasses with the same steps but different details | Form Template Method | Template Method |
| Subclass explosion across two dimensions; Parallel Inheritance Hierarchies | Replace Inheritance with Delegation, extracting one dimension | Bridge, Strategy |
| Subclass explosion from optional, combinable features | Turn each feature into a wrapper | Decorator |
| Refused Bequest; inheritance used purely for reuse | Replace Inheritance with Delegation | Strategy-like delegate |
| Null checks scattered everywhere | Parse to non-nullable at boundary; use `Option`/`Maybe` before Null Object | `Option` / Null Object (do-nothing Strategy) |
| Sequential failable validations or pipeline steps | Early-return / bind chaining | `Result`/`Either` pipeline; Chain of Responsibility |
| Constructor must choose a subtype or return a cached instance | Replace Constructor with Factory Method | Factory Method, static creation method |
| Telescoping constructor; very long parameter list for construction | Introduce Parameter Object; extract the construction logic | Builder |
| Cluster of creation methods obscuring a type's purpose | Extract Class (factory/composition root for one family) | Abstract Factory *(multiple interchangeable families only)* |
| Incomplete Library Class; Alternative Classes with Different Interfaces in code you do not own | Introduce Local Extension (wrapper) | Adapter, Decorator |
| Domain data trapped inside UI classes | Duplicate Observed Data | Observer |
| Inappropriate Intimacy among many peers | Extract the interaction logic into one place | Mediator |
| Client coupled to a subsystem's internals; Message Chains into a library | Hide Delegate at subsystem scale | Facade |
| Feature Envy deliberately kept separate from the data | (leave as is; it is intentional) | Strategy, Visitor |
| Auxiliary operations cluttering a stable hierarchy | Move each behavior out into an external operation type | Visitor |
| Traversal code duplicated or tangled with business logic | Extract the traversal | Iterator |
| Undo that reaches into private state | Let the owner of the state produce the snapshot | Memento (+ Command) |
| Middle Man | Check first: is it a deliberate Proxy, Decorator, Facade, or Adapter? | If so, keep it |

## 4. Principles and the patterns that embody them

| Principle | Patterns that apply it most directly |
|---|---|
| Encapsulate what varies | Strategy, State, Bridge, Factory Method, Template Method, Iterator |
| Program to an interface | Every pattern; most visibly Factory Method, Abstract Factory, Adapter, Observer |
| Composition over inheritance | Strategy, State, Bridge, Decorator, Composite, Proxy, Adapter (object form) |
| Single Responsibility | Builder, Facade, Iterator, Command, Mediator, Visitor, Adapter. *Counter-example*: Singleton does two jobs |
| Open/Closed | Strategy, State, Decorator, Observer, Chain of Responsibility, Command, Visitor (for new operations), Factory Method and Abstract Factory (for new products and variants) |
| Liskov Substitution | At risk in Template Method when a subtype suppresses a default step; must be preserved by any Decorator or Proxy for it to remain interchangeable |
| Interface Segregation | Knowingly bent by Composite when child-management methods sit on the shared component interface |
| Dependency Inversion | Bridge, Abstract Factory, Strategy, Observer |

## 5. Modern counterparts outside the 22 GoF

| Pattern | When it beats a classic GoF pattern | Watch out for |
|---|---|---|
| **DI / Composition Root** | Wiring dependencies once at startup; replaces Singleton and most Factory Method boilerplate | Over-configured DI containers hiding simple constructor calls |
| **Options Object / Functional Options / Typestate Builder** | Replaces telescoping constructors and Java-style Builders in TS/Py, Go, and Rust/TS | Unvalidated option bags without boundary checks |
| **`Result`/`Either` Pipeline** | Composes sequential failable steps cleanly instead of deep `try/catch` or CoR chains | Mixing exceptions and `Result` in the same layer |
| **ADT + Exhaustive Match** | Models closed variant sets and state machines with compiler-checked completeness (vs. State/Visitor) | Closed types block external extension when the axis is open |
| **Ports & Adapters + Anti-Corruption Layer** | Isolates domain policy from third-party APIs/schemas (generalizes Adapter + Facade + DIP) | Translating unnecessarily when the external model is already clean |
| **Repository / Unit of Work** | Encapsulates persistence queries and transaction boundaries for a rich domain model | **Anti-pattern:** wrapping an ORM in a leaky generic `IRepository<T>` pass-through |
| **Specification** | Composable predicates (`and`/`or`/`not`) for reusable filtering or business rules | Hard to translate arbitrary in-memory predicates efficiently to SQL |
| **Pub-Sub / Event Bus vs. Observer** | Brokered/async decoupling across modules or processes (vs. direct sync in-process Observer) | Hidden control flow, ordering bugs, harder debugging/tracing |

## 6. Patterns that work well together

- **Abstract Factory** is frequently built from **Factory Methods**; its methods can alternatively be composed using **Prototype**.
- **Abstract Factory + Bridge**: when certain abstractions only work with certain implementations, the factory encapsulates those pairings and hides them from client code.
- **Builder + Composite**: building steps can run recursively to assemble a tree.
- **Builder + Bridge**: the director plays the abstraction role, and the builders act as implementations.
- **Composite + Iterator**: traverse the tree. **Composite + Visitor**: run an operation over the whole tree. **Composite + Flyweight**: share leaf nodes to save memory. **Composite + Chain of Responsibility**: a leaf passes a request up through its chain of parents. **Composite or Decorator + Prototype**: clone complex structures instead of rebuilding them.
- **Command + Memento**: undo, where the command performs the operation and the memento holds the state from just before. **Command + Prototype**: keep copies of commands in the history.
- **Chain of Responsibility + Command**: handlers implemented as commands, executing different operations over the same context; or the request itself is a command executed in a series of different contexts.
- **Iterator + Factory Method**: collection subtypes return their own compatible iterator types. **Iterator + Memento**: capture the iteration state and roll it back. **Iterator + Visitor**: traverse a complex structure and apply an operation to elements of differing types.
- **Mediator implemented via Observer**: see *Mediator vs. Observer* above.
- **Shared stateless collaborators at the composition root**: create one shared stateless instance (Facade, Abstract Factory, Prototype registry) at the **composition root** and inject it; never share a stateful Builder across concurrent callers.
- **Proxy + a creation method**: a factory decides whether the client receives the proxy or the real service.

## 7. How designs evolve

- Creation logic tends to start with **DI + Composition Root** (passing collaborators or a creation function in), moves to a **simple factory function or options record**, and escalates to GoF (**Factory Method**, **Abstract Factory**, **Prototype**, or **Builder**) only as concrete flexibility demands appear.
- Variation tends to start as a **conditional**, becomes a **Strategy** or **State** when the variants multiply or change often, and becomes a **Bridge** once a second independent dimension appears.
- Cross-object notification tends to start as **direct calls**, becomes **Observer** once the set of listeners varies, and becomes **Mediator** when the interactions among peers turn into a web.
- Evolution also runs **backwards**. When the variants die off, fold the pattern away again: Inline Class, Collapse Hierarchy, Replace Subclass with Fields, Remove Middle Man. Removing a pattern that no longer earns its keep is as legitimate a refactoring as introducing one.
