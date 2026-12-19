# Characterization Testing Recipe

A characterization test asserts what the code **does today**, not what it *should* do. Its only job is to make any change in behavior visible while you restructure. Write these before refactoring code that has no tests ("build the safety net first").

## The recipe

1. **Pick the boundary.** Test through the entry points your refactoring will *not* change (the public function, the HTTP handler, the CLI). Everything behind that boundary stays free to move. Tests that reach into private helpers will block the very restructuring they are meant to protect.

2. **Inventory every observable effect**, not just the return value:
   - return values and raised errors
   - mutations of the arguments passed in
   - calls made to collaborators (database, mailer, logger, HTTP), including their **order** and arguments
   - writes to globals, files, environment
   - dependence on time, randomness, generated IDs, locale

3. **Replace collaborators with recording fakes.** Small hand-written fakes that append each call to a list are better than a mocking framework here: they record everything in order, and they do not encode expectations about structure.

4. **Let the code tell you the answer.** Write the call with a deliberately wrong assertion, run it, read the actual value from the failure, and paste it in. You are documenting, not judging. If the value looks wrong, keep it and flag it (step 9).

5. **Choose inputs by reading the branches.** One case per branch, plus for every comparison: exactly at the boundary, just below, just above. Add the awkward ones: empty, null or missing, zero, negative, an unknown enum or type-code value, duplicates. Include at least one *malformed* input that makes the code crash (a missing key or field): a crash is behavior too, and what matters is which side effects happened before it. A coverage tool shows which branches your cases never reached.

6. **Pin failure paths and their partial effects.** When the operation fails halfway, which side effects had already happened? (Was the log written, the balance reduced, the email sent?) These are the behaviors most likely to be reordered by accident during a refactoring, typically by hoisting a computation that can fail above a side effect that used to precede it.

7. **Assert exactly.** Exact equality, even for floating-point results and formatted strings. Tolerances hide precisely the kind of change you are trying to detect, such as a reordered arithmetic expression. Loosen later, deliberately.

8. **Run the same suite against old and new.** In a live repo, prefer running characterization tests against unmodified `HEAD` first and refactoring in place — reserve an env-var, parameter, or build-tag implementation switch for parallel shadow runs so dead `USE_NEW_*` toggles do not leak into the diff. "Same tests, green on both" is the evidence that this was a refactoring.

9. **Label quirks.** Name or comment tests that pin suspicious behavior (`quirk: discount logged even when payment fails`). When someone later fixes the bug, the failing test tells them it was known and intentional to change.

10. **Tame non-determinism** (with explicit teardown):
    - **Clocks, timezones & monotonic timers:** pin wall clock and `TZ`/UTC; inject monotonic timers rather than measuring elapsed time.
    - **RNG & UUIDs:** seed the PRNG or inject an ID generator.
    - **Unordered collections:** sort keys/elements or compare as sets before asserting (Go maps, Python sets/`PYTHONHASHSEED`, JSON object keys).
    - **Stack-trace line numbers:** match error type, message, and frame names instead of raw line numbers or memory addresses.
    - **Env vars, CWD & temp paths:** snapshot and restore env vars/CWD and remove temp directories in teardown.
    - **Async timers:** use fake/virtual clocks — never `sleep()`.

## Variations

- **Golden master / approval testing.** For large outputs (reports, generated files, rendered markup), run combinatorial input sweeps, scrub volatile fields (timestamps, UUIDs, memory addresses, OS paths), and diff against the approved output. Cheap to build; noisy to maintain; ideal as temporary scaffolding.
- **Property-based & stateful differential testing.** Use shrinking generators (`Hypothesis`, `fast-check`, `proptest`) to verify algebraic invariants (round-trip, idempotence). For differential testing, keep the old implementation callable as an oracle, run random or recorded inputs, and compare `(result, error_type, recorded_effects)` tuples — not just return values. Delete the oracle when done.
- **Consumer / contract tests.** For boundary refactors (APIs, events, shared libraries), pin JSON schema snapshots, OpenAPI/Pact contracts, or downstream test suites alongside your own tests.
- **Shadow comparison in production.** At system scale, run old and new side by side on live traffic, serve the old result, and log mismatches. See `legacy-and-large-scale.md`.

## Sanity checks

- **Break it on purpose + mutation testing.** Flip a condition or change a constant in the original and confirm a test fails. Pair branch coverage with targeted mutation tools (`mutmut`, `Stryker`, `cargo-mutants`) on changed lines — a suite that cannot fail protects nothing.
- **Watch for over-specification.** If a harmless internal reordering breaks a test, that test was pinned below the boundary; move it up.

## When existing tests resist refactoring

- **No test tampering.** Never loosen assertions, add skips, or rubber-stamp changed snapshots to make a refactor go green — revert the last edit first and find out why behavior moved.
- **Pin outer behavior before replacing brittle tests.** When over-mocked or private-internal tests fail on a behavior-preserving move, add characterization tests at an outer public boundary (green on the original code) *before* replacing or deleting those brittle tests.
- **Isolate shared state first.** Decouple shared mutable fixtures and fix flaky time/order-dependent tests before relying on the suite as a safety net.

## Afterwards

Characterization tests are scaffolding. Once the structure is clean, replace the valuable ones with intention-revealing unit tests of the newly extracted pieces (pure functions are now easy to test directly), keep a few end-to-end ones as regression cover, and delete those that only pin accidental detail.

## When you cannot test at all

Shrink the steps and lean on other nets: the compiler and type checker, automated IDE or tool-driven refactorings (far safer than hand edits), copying signatures exactly rather than retyping them, reviewing each diff in isolation, and recording save points on green (commit only when the user asks; otherwise list logical commit boundaries). Say clearly to the user that verification was limited to these.
