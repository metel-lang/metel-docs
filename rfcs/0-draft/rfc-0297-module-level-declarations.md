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
> import cycle needs both (v0.18.0 review, findings 5 and 6). A module-level `let` initializer is a constant expression
> (section 1). Widening it to comptime expressions, and allocated constants, belong to RFC-0132, which takes them over
> (split 2026-12-17, PROCESS.md's split rule: they wait on RFC-0132).

## Summary

Module-level items are declarations, and statements belong to functions, as in Zig, Rust and Go. A module-level `let`
declares a named constant, computed at compile time and usable wherever a compile-time value is. There is no
module-level `var`: mutable global state waits for RFC-0145's `static`. No module has statements; `fun main()` is the
entry point.

```metel
let WIDTH: u64 := 4;
let ORIGIN: Point := Point(x = 0, y = 0);       // a constructor with constant arguments

fun row(cells: [u8; 2 * WIDTH]) { .. }          // a module-level `let` is comptime-known

fun main() { println(ORIGIN.x); }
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

- **The initializer is a constant expression**, typed against the declared type. A constant expression is:
  - a literal, except a string literal with interpolation (`"${x}"` calls code);
  - a unary or binary operator whose operands are constant expressions of primitive scalar type: arithmetic, comparison, logical and bitwise operators on
    the integer, float, `boolean` and `char` types; operators on other types are calls (stage Operators through
    aspects);
  - a reference to a module-level constant;
  - a constructor of a struct, enum variant, tuple, record or array, recognized by the resolved declaration's kind,
    whose arguments are constant expressions. A variant written by its short name (`None`) resolves through the
    expected type (RFC-0294 section 2, step 4).

  `as` is not a constant expression, since the spec dispatches it through `From::from`, and neither is any call.
  **Evaluation follows the ordinary dynamic semantics**, short-circuiting included, so `false && Y` does not evaluate
  `Y`. What would panic at run time (`R0007`: integer overflow, integer division or remainder by zero) is a
  compile-time error at the constant, as Rust reports it in `const` evaluation; float arithmetic follows IEEE 754, so
  `1.0 / 0.0` is `inf`. **A constant expression runs no code**: no call, and no drop that runs a destructor. An expression
  that discards a value is an error at the constant if dropping it would run a `Deinit` or a host destructor anywhere
  in it, through its fields, its elements and its active variant: `[S(x = 0); 0]` and `[("x", 1); 0]` (whose `String`
  field would be freed) are both rejected, as Rust's E0493 looks through the whole drop. *(Fourth and fifth stage
  reviews, language owner, 2026-12-17.)* RFC-0132 widens the rule to comptime expressions, taking it over, as Rust 1.0 limited `const`
  initializers and added `const fn` later. RFC-0095 section 8 uses the same definition for attribute arguments.
  *(v0.18.0 review, language owner, 2026-12-17; the operator list, typing and errors, stage review, 2026-12-17.)*
- **`pub let`** declares a public constant, imported and exported as any declaration; the spec's module visibility
  rule is amended to allow it. *(Stage review, language owner, 2026-12-17.)*
- **Array lengths and repeat counts** are constant expressions of type `u64`: `[u8; 2 * WIDTH]`, `[0; N]`. A repeat
  count's evaluated value decides the zero-, one- and many-element rules of the spec's repeat arrays (fifth stage
  review). An array type's length is the evaluated
  value, so `[u8; 1 + 1]` is `[u8; 2]` (fourth stage review). The spec's literal-only array-length
  grammar is widened to them; generic value parameters (`comptime N`) stay RFC-0132's. *(Stage review, language owner, 2026-12-17.)*
- **A reference to a module-level constant is comptime-known** (RFC-0132 section 1.1, rule 8), so it serves as an
  array length, a generic argument or an attribute argument.
- **A value, not a place.** Its address is not observable. **At compile time a constant's value is data the compiler
  owns**: evaluating another constant (`let B: String := A;`) or an attribute argument (`@doc(A)`) reads that data
  directly, and runs nothing, as rustc's const evaluator works on its own memory. **At each use in run-time code** the
  use is a fresh value of the constant, as each use of Rust's `const` is, **materialized** from the constant's static
  data structurally: a struct, tuple, record, array or enum materializes its fields, its elements or its active
  variant, and each leaf by its descriptor (RFC-0249 section 3). *(Sixth stage review, language owner, 2026-12-17.)*
- **Which types a constant may have**, decided on the type, exhaustively. Every part must be either bit-copyable with
  no host destructor (every scalar; its bits are its intrinsic static form) or an opaque type whose descriptor gives a
  *materialize* operation (`String`, a copy of the bytes). **A constant's type contains no view or reference** (`[T]`,
  `&T`) in v0.18.0, so `let WORDS: [String] := ["x"];`, which would coerce an array to a view of storage with no
  lifetime, is rejected at the type, whatever coercion produced it. Any other part is an error at the constant naming
  the type. *(Sixth stage review, language owner, 2026-12-17.)*
- **Borrowing a constant** (`&C`) borrows a fresh temporary, materialized and dropped as any temporary. It may borrow
  the static data instead when that cannot be observed: when dropping the value would run no `Deinit`, and every host
  destructor in it only releases memory (its descriptor says so; `String`'s does), since memory never allocated cannot
  be observed being freed. Rust promotes `&CONST` only when there is no drop glue at all; this is as strict for what
  is observable and still promotes `String`. *(Fifth and sixth stage reviews, language owner, 2026-12-17.)* If the Storage contract stage makes string literals `&str`
  (#2113), a constant of that type is a plain copy, as in Rust. *(Stage reviews, 2026-12-17; structural, fourth stage
  review.)* Once
  interior mutability exists (RFC-0281), a module-level `let` whose type contains it is an error suggesting RFC-0145's
  `static`: a cell copied at each use would be a fresh cell each time, the mistake Rust lints for in `const`.
- **Order is not observable.** Compile-time evaluation performs no I/O and no effect outside the compiler, so computing
  constants on demand gives the same result in any order (RFC-0294 section 4).
- **A value that needs the run time** (a file, the environment, the clock) is computed in `main` and passed where it is
  needed. A lazily initialized global is RFC-0145's and RFC-0199's.

### 2. Allocated constants

Moved to RFC-0132 (2026-12-17): a constant built with allocation needs calls in its initializer, which RFC-0132 adds.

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
- `reference/spec/modules.md` (visibility): `pub let` at module level.
- `reference/spec/types/arrays.md` and the grammar (`BracketArrayType`, `RepeatArray`): array lengths and repeat
  counts are constant expressions of type `u64`.
- `reference/error-codes.md`: errors for a module-level `var`, statement and `comptime let`, and for overflow or
  division by zero in a constant expression.
- **Root files and the entry point**, changed together with the root grammar and single-file programs: a root file
  with statements and no `fun main` has them wrapped in `fun main() { .. }`; a root file with statements and a
  `fun main` is an error asking to move the statements into it, since the spec allows exactly one `main` (functions,
  declarations). Fixtures with module-level `var` are rewritten. *(Stage review, language owner, 2026-12-17.)*

---

## Open questions

None yet.

---

## Decision

**Outcome:** *(pending)*
