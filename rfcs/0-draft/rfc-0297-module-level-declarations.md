---
id: rfc-0297
title: "Module-Level Declarations"
date: '2026-12-17'
status: draft
bucket: core
---

> **Draft (language owner, 2026-12-17).** Split out of RFC-0294 section 3, so that cyclic imports do not carry the
> design of global state. Mutable global state (RFC-0145's `static`) needs shared cells (RFC-0281), which need brands
> (RFC-0076) and existential types, and lazy values (RFC-0199); none of that is part of this RFC. It keeps only what
> module-level constants need.

> **Stage (language owner, 2026-12-17).** Joins v0.18.0's stage Lang items and metadata with RFC-0294, since std's
> import cycle needs both (v0.18.0 review, findings 5 and 6). Until comptime evaluation (RFC-0132) lands in v0.19.0,
> a module-level `let` initializer is a constant expression (section 1).

## Summary

Module-level items are declarations, and statements belong to functions, as in Zig, Rust and Go. A module-level `let`
declares a named constant, computed at compile time and usable wherever a compile-time value is. There is no
module-level `var`: mutable global state waits for RFC-0145's `static`. No module has statements; `fun main()` is the
entry point.

```metel
let WIDTH: u64 := 4;
let NAMES: List<String> := default_names();     // computed at compile time, kept as read-only data

fun row(cells: [u8; 2 * WIDTH]) { .. }          // a module-level `let` is comptime-known

fun main() { println(NAMES[0]); }
```

---

## Motivation

1. **Fewer special cases.** Before RFC-0294 a module `let` was computed at run time, in an order RFC-0031 gave, and was
   not comptime-known; a module-level `comptime let` existed beside it; the root module's statements were the program's
   body; and modules in an import cycle had no order to initialize in. Each needed its own rule.
2. **Cyclic imports need no initialization order.** If nothing at module level runs at run time, an import cycle never
   has to decide which module initializes first (RFC-0294).
3. **Mutable globals are unsound without cells.** `var N := 0; fun bump() { N += 1; }` lets `bump()` write `N` while a
   caller holds `&var N`, and two fibers can call `bump` with no shared reference in sight; checking borrows one
   function at a time cannot see it (adversarial review, 2026-12-17). Rust confines `static mut` to `unsafe` and
   denies references to it; safe global mutation goes through a `static` holding a `Sync` cell. Metel has neither
   `unsafe` nor cells yet, so this RFC has no mutable globals.

---

## Proposal

### 1. A module-level `let` is a constant

- **Computed at compile time** by the compile-time evaluator (RFC-0132), on demand (RFC-0294 section 2).
  **Until RFC-0132 is integrated (v0.19.0), the initializer is a constant expression:** literals, operators, other
  module-level constants, and constructors of structs and enums whose arguments are constant expressions. Calls arrive
  with comptime evaluation, as Rust 1.0 limited `const` initializers and added `const fn` later. *(v0.18.0 review, language owner, 2026-12-17.)* A reference to
  it is comptime-known (RFC-0132 section 1.1, rule 8), so it serves as an array length, a generic argument or an
  attribute argument.
- **A value, not a place.** Its address is not observable, and a use may read a copy, as Rust's `const`. Once
  interior mutability exists (RFC-0281), a module-level `let` whose type contains it is an error suggesting RFC-0145's
  `static`: a cell copied at each use would be a fresh cell each time, the mistake Rust lints for in `const`.
- **Order is not observable.** Compile-time evaluation performs no I/O and no effect outside the compiler, so computing
  constants on demand gives the same result in any order (RFC-0294 section 4).
- **A value that needs the run time** (a file, the environment, the clock) is computed in `main` and passed where it is
  needed. A lazily initialized global is RFC-0145's and RFC-0199's.

### 2. Allocated constants

A constant may be built with allocation (`List<String>`, `String`), once calls are allowed in initializers (v0.19.0). Each allocation reachable from the result is
emitted as a **static block**: read-only data that is never freed. A constant is read through `&`, so nothing mutates
it; copying it out (`NAMES.clone()`) gives an ordinary owned value. D places values built at compile time in static
data in the same way, and Rust's design for heap allocation in `const` promotes such allocations to static memory.
C++20's transient-only allocation would forbid `let NAMES: List<String>`.

An opaque host type (RFC-0249 section 3) may appear in a constant only if its host descriptor gives a static form: how
a static instance is represented, with no host destructor run on it. Any other is rejected at the constant, naming the
type. *(Adversarial review, 2026-12-17, finding 3: an owned run-time copy of an allocated value is not needed while
there are no mutable globals.)*

### 3. No module-level `var`

A module-level `var` is an error: "a module-level variable needs a shared cell; mutable global state is not yet
supported (RFC-0145)". Shared mutable state is passed explicitly, or kept in `main` and lent. RFC-0145 adds it back as
`static`, a place holding a `Sync` cell.

### 4. No statements at module level; `main` is the entry point

No module has statements, the root included. `fun main()` is the entry point, as in Zig, Rust and Go. A statement at
module level is an error suggesting a function, or `fun main()` in the root module. A root file of statements is
migrated mechanically by wrapping them in `fun main() { .. }`.

### 5. One spelling for a constant

`comptime let` is for local bindings. At module level it is an error with a fix-it to `let`, which already means it.
RFC-0132 section 2's `pub comptime let` is written `pub let`.

---

## In Metel-Core

Module-level constants are values in the Core program, computed by the compiler; Core has no initialization step.
Until RFC-0132's general evaluator lands, the implementation reports a constant it cannot yet compute as unsupported,
naming it (an implementation limit, not a language rule).

---

## Alternatives considered

| Alternative | Why not |
|---|---|
| A module-level `var` as a global variable (Zig, Go) | Unsound with borrow checking and fibers (Motivation 3); Zig and Go check neither. |
| Swift's run-time exclusivity checks on globals | A check and a trap on every access, for a construct cells express statically. |
| `static` and cells in this RFC | Pulls in RFC-0281, RFC-0076, existential types and RFC-0199; RFC-0145 takes them on its own schedule. |
| Run-time initializers in dependency order | Needs an order across import cycles, and can miss a dependency through a function value (RFC-0294). |
| Keeping root-module statements | A second entry form beside `main`, and code that runs in an order of its own. |

---

## Interactions

- **RFC-0294.** Cyclic imports rely on this RFC's rule that nothing at module level runs at run time; evaluation cycles
  among constants are its section 4.
- **RFC-0132.** Constants are computed by its evaluator; rule 8 of its section 1.1; its section 2's `pub comptime let`
  becomes `pub let`.
- **RFC-0145.** `static`, the mutable and lazily initialized global state this RFC leaves out.
- **RFC-0249.** Host descriptors give a static form for opaque types in constants.
- **RFC-0296.** Generated types are bound by module-level `let` declarations of type `type`.

---

## What changes in the spec

- `reference/spec/modules.md`: module-level declarations; no module-level statements; `main` as the entry point.
- `reference/spec/declarations/variables`: module-level `let` as a compile-time constant; module-level `var` and
  `comptime let` as errors.
- `reference/error-codes.md`: errors for a module-level `var`, statement and `comptime let`.
- Every example and fixture whose root file has statements is wrapped in `fun main()`; fixtures with module-level `var`
  are rewritten.

---

## Open questions

None yet.

---

## Decision

**Outcome:** *(pending)*
