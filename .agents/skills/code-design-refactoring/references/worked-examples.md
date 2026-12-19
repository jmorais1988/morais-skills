# Worked Examples

Eight before/after sketches of the moves that come up most. The pseudocode is deliberately bland so it does not suggest any particular language's style: **always translate into the user's language and idioms** (named arguments, pattern matching, error values, pipelines, comprehensions) rather than mirroring this shape.

## Contents
1. Flattening nested conditionals (guard clauses, control flag, split variable)
2. Comments become names (Extract Method, Extract Variable)
3. A data clump becomes a type that attracts behavior (Introduce Parameter Object)
4. A type code, three ways (data table, polymorphism, leave the match)
5. Reaching through objects (Message Chains, Tell-Don't-Ask)
6. One pattern at three weights (Strategy as function, as object, not at all)
7. Error-preserving `Result` pipeline
8. Split Phase + Replace Loop with Pipeline

---

## 1. Flattening nested conditionals

**Before**: the happy path is buried; `ok` exists only to reach one exit; `r` means two things.
```
function withdraw(account, amount):
    ok = false
    r = 0
    if account != null:
        if not account.frozen:
            r = account.balance - amount
            if r >= 0:
                account.balance = r
                r = fee(amount)            # r reused for something unrelated
                account.balance = account.balance - r
                ok = true
    return ok
```
**After**: *Replace Nested Conditional with Guard Clauses*, *Remove Control Flag*, *Split Temporary Variable*.
```
function withdraw(account, amount):
    if account == null:       return false
    if account.frozen:        return false

    remaining = account.balance - amount
    if not (remaining >= 0):  return false  # NaN-safe: NaN < 0 is false, which would mutate balance to NaN and return true

    account.balance = remaining
    feeAmount = fee(amount)
    account.balance = account.balance - feeAmount
    return true
```
Check while doing it: every early exit must return what the flag would have held at that point, and no side effect may move across a guard *or across anything that can fail* (a lookup that may throw, a call that may error). Keeping the two-step balance update before `fee(amount)` preserves what `account.balance` holds if `fee` throws or reads `account.balance`; only collapse them once `fee` is proven pure and infallible. Also confirm that each early exit still reports *its own* error: when several checks are flattened into one pipeline with a shared fallback, distinct failures easily collapse into a single message.

## 2. Comments become names

**Before**
```
function invoiceTotal(order):
    # sum the lines
    t = 0
    for line in order.lines:
        t = t + line.price * line.qty
    # loyalty customers with big orders get 5% off
    if order.customer.years > 2 and t > 1000 and not order.customer.suspended:
        t = t * 0.95
    return t
```
**After**: *Extract Method* using the comment as the name; *Extract Variable* (or a query) for the compound condition; *Replace Magic Number*.
```
function invoiceTotal(order):
    subtotal = linesSubtotal(order.lines)
    if qualifiesForLoyaltyDiscount(order.customer, subtotal):
        return subtotal * (1 - LOYALTY_DISCOUNT)
    return subtotal

function qualifiesForLoyaltyDiscount(customer, subtotal):
    return customer.years > LOYALTY_YEARS
       and subtotal > LOYALTY_THRESHOLD
       and not customer.suspended
```
The surviving comment, if any, should say *why* the rule exists, not what the line does.

## 3. A data clump becomes a type that attracts behavior

**Before**: `start, end` travel together everywhere, and every caller re-implements the overlap logic.
```
function bookingsBetween(bookings, start, end): ...
function isAvailable(room, start, end):
    for b in room.bookings:
        if b.start < end and start < b.end:      # duplicated in four places
            return false
    return true
```
**After**: *Introduce Parameter Object*, then *Move Method* into it.
```
type DateRange(start, end):                       # immutable value
    function overlaps(other):  return this.start < other.end and other.start < this.end
    function contains(date):   return this.start <= date and date < this.end   # example helper from an existing caller; half-open [start, end)

function isAvailable(room, period):
    return none(room.bookings, b -> b.period.overlaps(period))
```
The payoff is not the shorter parameter list; it is that the overlap rule now has one home, and validation (`start <= end`) has somewhere to live. If no behavior ever moves in, you have only made a Data Class, which is still usually an improvement.

## 4. A type code, three ways

**Before**: the same branching on `kind` in two functions.
```
function shippingCost(parcel):
    if parcel.kind == "standard": return 5
    if parcel.kind == "express":  return 12
    if parcel.kind == "freight":  return 40 + parcel.weight * 0.5

function etaDays(parcel):
    if parcel.kind == "standard": return 5
    if parcel.kind == "express":  return 1
    if parcel.kind == "freight":  return 9
```
**Option A, data table.** When variants differ only in *values*, this is the right weight. Do not build a hierarchy for it.
```
SERVICES = { "standard": {base: 5,  perKg: 0,   eta: 5},
             "express":  {base: 12, perKg: 0,   eta: 1},
             "freight":  {base: 40, perKg: 0.5, eta: 9} }

function shippingCost(parcel):
    if parcel.kind not in SERVICES: return null   # preserve unknown-kind fall-through quirk
    s = SERVICES[parcel.kind]
    return s.base if s.perKg == 0 else s.base + parcel.weight * s.perKg
```
Skipping `parcel.weight * s.perKg` when `s.perKg == 0` avoids crashing on missing/`null` `weight`, turning `Infinity * 0` into `NaN`, and promoting `int` to `float`.
**Option B, polymorphism.** When variants differ in *rules*, and new variants keep arriving. One lookup remains, in the factory.
```
interface ShippingService:  cost(parcel), etaDays(parcel)
type Freight implements ShippingService:
    cost(parcel):    return 40 + parcel.weight * 0.5 + customsFee(parcel)
    etaDays(parcel): return 9 + (2 if parcel.international else 0)

function serviceFor(kind): return REGISTRY[kind]       # the one remaining lookup
```
The compiler now catches a forgotten method, but not a forgotten registry entry. Add a test that every known `kind` resolves.
**Option C, keep the branching.** When the set of variants is closed and stable, new *operations* keep arriving, and the language checks exhaustiveness. Make `kind` a proper enum or sum type, remove any catch-all default so that a new variant fails to compile everywhere it matters, and leave the matches alone.

Choosing between B and C is the axis-of-change check.

## 5. Reaching through objects

**Before**: the caller knows the whole path and makes a decision that belongs to someone else.
```
if order.customer.account.creditLimit - order.customer.account.owed >= order.total:
    approve(order)
```
**After**: *Extract Method* on what the caller actually wants, then *Move Method* to where the data lives (Tell, Don't Ask).
```
if order.customer.canAfford(order.total):
    approve(order)

# in Customer:   canAfford(amount): return this.account.availableCredit() >= amount
# in Account:    availableCredit(): return this.creditLimit - this.owed
```
Do not answer a chain by mechanically adding one forwarding method per hop; that produces a Middle Man. Ask what the caller *wanted*, and put that one question on the nearest object. Fluent builders and stream pipelines are not this smell: each step returns the same abstraction, not a deeper internal.

## 6. One pattern at three weights

The need: export a report in one of several formats.

**Not at all.** Two formats, stable for years: a conditional is fine. Stop here.
```
function export(report, format):
    if format == "csv": return toCsv(report)
    return toJson(report)
```
**As a function.** Formats multiply or callers supply their own, and each is a single stateless operation: pass the function.
```
function export(report, formatter):  return formatter(report)
export(report, toCsv)
```
**As an object.** Each variant needs configuration or state, or several related operations, or a name worth having in the design.
```
interface Exporter:  contentType(), fileExtension(), write(report, stream)
type PdfExporter(pageSize, fonts) implements Exporter: ...
```
The same ladder applies to Command (closure, then object once you need undo or serialization), Observer (callback list, then interface), Template Method (higher-order function with step callbacks, then base type), and Factory (function, then hierarchy). Climb a rung only when the current one hurts.

## 7. Error-preserving `Result` pipeline

**Before**: nested checks that return *distinct* errors and write an audit entry mid-way.
```
function placeOrder(raw, repo, audit):
    if raw != null:
        parsed = parseOrder(raw)
        if parsed.isOk():
            order = parsed.value
            audit.record("parsed", order.id)
            if order.total > 0:
                return repo.save(order)
            else:
                return Err("non_positive_total")
        else:
            return Err("bad_format")
    else:
        return Err("missing_order")
```
**After**: flatten with early return / `Result` chaining while keeping every failure variant and the exact side-effect point.
```
function placeOrder(raw, repo, audit):
    if raw == null:
        return Err("missing_order")
    order = parseOrder(raw).mapErr(_ -> "bad_format")?
    audit.record("parsed", order.id)
    if not (order.total > 0):
        return Err("non_positive_total")
    return repo.save(order)
```
Two common traps: merging distinct variants into a single `"invalid_order"` breaks callers that branch on error codes; rewriting strict field access (`order.total`) into tolerant `.get()` / `?.` silently turns a missing-field error into a default branch.

## 8. Split Phase + Replace Loop with Pipeline

**Before**: parsing, filtering, and pricing live in one loop.
```
function quoteLines(rawLines, taxRate):
    total = 0
    for line in rawLines:
        parts = line.split(":")
        qty = parseInt(parts[1])
        price = parseFloat(parts[2])
        if qty > 0:
            total = total + qty * price * (1 + taxRate)
    return total
```
**After**: separate parsing and pricing into pure functions over plain data; keep a thin deprecated wrapper only while external callers remain.
```
function parseLine(line):
    parts = line.split(":")
    return { qty: parseInt(parts[1]), price: parseFloat(parts[2]) }

function priceItems(items, taxRate):
    return items
        .filter(item -> item.qty > 0)
        .map(item -> item.qty * item.price * (1 + taxRate))
        .fold(0, (acc, x) -> acc + x)

function quoteTotal(rawLines, taxRate):
    return priceItems(rawLines.map(parseLine), taxRate)

# Deprecated wrapper for external callers only; drop once all callers are in scope
function quoteLines(rawLines, taxRate):
    return quoteTotal(rawLines, taxRate)
```
Left-to-right `fold` preserves floating-point addition order; if parsing or pricing has side effects or can fail before later items are read, keep the pipeline lazy rather than eagerly collecting between phases. Migrate internal callers directly to `quoteTotal` and drop the wrapper when all callers are in scope.
