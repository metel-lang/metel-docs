---
id: rfc-0297
title: "Module-Level Declarations"
date: '2026-12-17'
coverage:
  "1": { spec: "spec.declarations.variables.constants.legality-1" }
  "2": { kind: untestable, reason: "Moved to RFC-0132 section 2.1; the section states no rule here." }
  "3": { spec: "spec.modules.module-level-declarations.legality-1" }
  "4": { spec: "spec.modules.module-level-declarations.dynamics-1" }
  "5": { spec: "spec.modules.module-level-declarations.legality-1" }
status: integrated
bucket: core
updated: '2026-12-17'
tracking: 'https://github.com/metel-lang/metel-core/issues/2565'
impl_tracking: 'https://github.com/metel-lang/metel-core/issues/2568'
impl_status: not-started
---

> **Draft (language owner, 2026-12-17).** Split out of RFC-0294 section 3, so that cyclic imports do not carry the
> design of global state. Mutable global state (RFC-0145's `static`) needs shared cells (RFC-0281), which need brands
> (RFC-0076) and existential types, and lazy values (RFC-0199); none of that is part of this RFC. It keeps only what
> module-level constants need.

> **Stage (language owner, 2026-12-17).** Joins v0.18.0's stage Lang items and metadata with RFC-0294, since std's
> import cycle needs both (v0.18.0 review, findings 5 and 6). A module-level constant's initializer calls nothing,
> and only constants of `Copy` types can be used at run time (section 1). Calls in initializers and run-time uses of constants of other types belong to RFC-0132,
> which takes them over (split 2026-12-17, PROCESS.md's split rule: they wait on RFC-0132).

> **Status — under review (2026-12-17).** reviewed with the stage Lang items and metadata on PR #935

> **Status — accepted (2026-12-17).** stage Lang items and metadata: last confirmation review found no blocker or high finding

> **Status — integrated (2026-12-17).** spec text landed in reference/spec (stage Lang items and metadata); implementation tracked by metel-core#2568

## Summary

Module-level items are declarations, and statements belong to functions, as in Zig, Rust and Go. A module-level `let`
declares a named constant, computed at compile time and usable wherever a compile-time value is. There is no
module-level `var`: mutable global state waits for RFC-0145's `static`. No module has statements; `fun main()` is the
entry point.

```metel
let WIDTH: u64 := 4;
let ORIGIN: Point := Point(x = 0, y = 0);       // `copy struct Point`: usable at run time
let TEXT: String := "a constant";               // read at compile time; run-time uses wait for RFC-0132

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

*(Rewritten after the stage's review rounds, language owner, 2026-12-17. Constants of every type pulled the Storage
contract stage's questions into this stage: owning host values, views, promotion, destructors. Cyclic imports need only
that nothing at module level runs at run time, and std declares no module-level constant. This section keeps the
constants that raise none of those questions and gives the rest to RFC-0132 section 2.1.)*

- **A constant may have any type**; what is restricted is taking it into run time. At compile time a constant's value
  is data the compiler owns, which has no host destructor to run, so `let TEXT: String := "text";` is a constant that
  other constants and attribute arguments read (`@doc(TEXT)`). **A use in run-time code materializes the constant**,
  and in v0.18.0 only a type that is `Copy` and contains no view or reference (`[T]`, `&T`) can be materialized, as a
  bit copy. Using a constant of any other type in run-time code (`println(TEXT)`) is an error, "`TEXT` cannot be used
  at run time until RFC-0132 section 2.1", which adds materialization for other types. Zig draws the same line: a
  comptime value of a comptime-only type is held and computed with at compile time, and using it at run time is an
  error. *(Seventh stage review, language owner, 2026-12-17.)*
- **The type is written.** A module-level `let` has a type annotation, as Rust's `const` does, so checking one
  constant never needs another's initializer and `let X: boolean := false && Y; let Y: boolean := X;` has no type
  cycle. Module-level declarations are visible throughout the module, in any order, as functions are; the spec's
  sequential scope for `let` applies to statements only. **This can change an existing program**: a bare variant written
  before a module-level `let` of the same name (`let FIRST: Mode := Red;` above `let Red: Mode := Mode::Blue;`) now
  names the constant, as a function named `Red` would. Migration qualifies the variant (`Mode::Red`); the change is
  listed in "What changes in the spec", and metel-core#2564's warning covers it. *(Eleventh stage review, 2026-12-17.)*
- **The initializer is evaluated by the ordinary dynamic semantics**, typed against the declared type, on data the
  compiler owns, as rustc's const evaluator works on its own memory. Short-circuiting applies, so `false && Y` does not
  evaluate `Y`. What would panic at run time (`R0007`: integer overflow, integer division or remainder by zero) is a
  compile-time error at the constant, as Rust reports it; float arithmetic follows IEEE 754, so `1.0 / 0.0` is `inf`.
  Evaluation consumes none of RFC-0132 section 4.2's quota, which counts backward branches and calls as Zig's
  `@setEvalBranchQuota` does: v0.18.0 evaluation has neither, so whether a constant is accepted never depends on a
  budget, in either release. Running out of memory is an implementation limit. *(Ninth stage review, 2026-12-17.)*
- **What evaluation may do.** The restriction is on the operations the elaborated initializer performs, not on its
  syntax, as Rust's const checker works on the elaborated program and RFC-0132 section 4 restricts "what the evaluator
  actually runs". In v0.18.0 evaluation may:
  - produce a literal;
  - apply an operator to primitive scalars (the integer, float, `boolean` and `char` types), an intrinsic operation at
    every stage, not a call, whatever impl Operators through aspects declares for it (RFC-0249 section 3 lists them;
    `as` is not one);
  - read a module-level constant;
  - construct a struct, enum variant, tuple, record or array, repeat arrays included.

  Any other operation is an error at the constant naming it: a call (an `as` conversion, an interpolated string, an
  operator on a non-scalar type are calls), a coercion to a view, or a drop that would run a `Deinit` (`[S(x = 0); 0]`
  where `S` has one; compiler data has no host destructor, so `[("x", 1); 0]` runs nothing). A variant written by its short name (`None`) resolves through the expected
  type (RFC-0294 section 2). RFC-0132 widens what evaluation may do, by its subset principle (RFC-0132 section 2.1).
  *(Design review of the stage's findings, language owner, 2026-12-17.)*
- **Attribute arguments** are evaluated the same way (RFC-0095 section 8). The compiler reads them and never
  materializes them, so `@deprecated("old")` and its `Option<String>` default need no rule of their own.
- **`pub let`** declares a public constant, imported and exported as any declaration; the spec's module visibility
  rule is amended to allow it. Its type is a public signature: the spec's check that a public signature names no
  private type or field (modules, visibility) applies to it *(at integration, 2026-12-17: the spec's check covers private fields and opaque residual tails, not private types, for functions and constants alike; whether public signatures may name private types is a question for all of them, not for constants alone)*, so `pub let EMPTY: [Ticket.{ .secret }; 0] := [];` is
  rejected as a public function returning that type would be. *(Ninth stage review, 2026-12-17.)* *(Stage review, language owner, 2026-12-17.)*
- **Array lengths and repeat counts** are constant expressions of type `u64`: `[u8; 2 * WIDTH]`, `[0; N]`. A literal
  length beyond `u64`'s range (`[(); 18446744073709551616]`), accepted by today's wording, becomes an error: a
  compatibility change listed below, since no such array can exist. *(Twelfth stage review, 2026-12-17.)* An array
  type's length is the evaluated value, so `[u8; 1 + 1]` is `[u8; 2]`, and a repeat count's value decides the zero-,
  one- and many-element rules of the spec's repeat arrays. The spec's literal-only grammar for both is widened; generic
  value parameters (`comptime N`) stay RFC-0132's. *(Stage reviews, language owner, 2026-12-17.)*
- **A reference to a module-level constant is comptime-known** (RFC-0132 section 1.1, rule 8), so it serves as an
  array length, a generic argument or an attribute argument.
- **A value, not a place.** Its address is not observable. Each use is a fresh value of the constant, as each use of
  Rust's `const` is: in run-time code a bit copy (v0.18.0), in the evaluator a copy in its own memory (RFC-0132 section
  2.1). `&C` in run-time code borrows the static data, which is unobservable for a `Copy` value. A constant is immutable as
  any `let` is: `&var C`, `&var C.field` and assignment to it are errors (Zig's constants are immutable the same way;
  Rust only lints `&mut CONST`). *(Ninth stage review, 2026-12-17.)* Once interior
  mutability exists (RFC-0281), a module-level `let` whose type contains it is an error suggesting RFC-0145's `static`:
  a cell copied at each use would be a fresh cell each time, the mistake Rust lints for in `const`.
- **Order is not observable.** Evaluation performs no I/O and no effect outside the compiler, so computing constants on
  demand gives the same result in any order (RFC-0294 section 4).
- **A value that needs the run time** (a file, the environment, the clock) is computed in `main` and passed where it is
  needed. A lazily initialized global is RFC-0145's and RFC-0199's.

### 2. Run-time uses of constants of other types

Moved to RFC-0132 section 2.1 (2026-12-17): using a constant of a type that is not `Copy` (`String`, `List<String>`) in
run-time code needs materialization from static data and rules for borrowing and dropping it, which come with the
evaluator.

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
- **RFC-0249.** A `Copy` opaque type is bit-copyable with no host destructor, which is what makes a run-time use a bit copy.
- **RFC-0296.** Generated types are bound by module-level `let` declarations of type `type`.

---

## What changes in the spec

- `reference/spec/modules/index.md`: module-level declarations; no module-level statements; `main` as the entry point.
- `reference/spec/declarations/variables/scoping-and-shadowing.md`: module-level declarations visible in any order; a
  bare variant written before a same-named module-level `let` now names the constant (a migration note).
- `reference/spec/declarations/variables`: module-level `let` as a compile-time constant; module-level `var` and
  `comptime let` as errors.
- `reference/spec/modules/index.md` (visibility): `pub let` at module level.
- `reference/spec/declarations/variables`: the operations a module-level constant's initializer may perform; run-time
  uses of constants whose type is not `Copy` with no view are an error.
- `reference/spec/types/arrays.md` and the grammar (`BracketArrayType`, `RepeatArray`): array lengths and repeat
  counts are constant expressions of type `u64`; a literal length must fit `u64`.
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

**Outcome:** accepted, 2026-12-17 (language owner), after the stage reviews of v0.18.0's Lang items and metadata
(metel-docs PR #935, tracking metel-core#2565).

- No module-level statements; `main` is the entry point. A module-level `let` is a constant with a written type,
  visible throughout its module, immutable; `pub let` is a public signature.
- A constant may have any type. Its initializer is evaluated on compiler data, with no call, no `Deinit` and no
  coercion to a view, and consumes no evaluation quota; operators on primitive scalars are intrinsic. In v0.18.0 only
  a `Copy` constant with no view can be used at run time (Zig's comptime-only line); RFC-0132 section 2.1 extends
  both, keeping every v0.18.0 constant's meaning.
- Array lengths and repeat counts are constant `u64` expressions. The compatibility changes are listed in "What changes
  in the spec".
